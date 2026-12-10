"""Rearranges house/02.png into a believable bedroom: the bed leaves the doorway and stands under the window,
the plant moves from the removed nightstand to the window sill. Every bed and plant pixel is copied from the
source art (only slid, never reshaped); the wall, corner and skirting behind them come from the empty room
(furnishable/02.png) in this room's palette. Reads originals/02_wide_before_arrange.png."""
import os
from PIL import Image
HERE = os.path.dirname(__file__)
HOUSE = os.path.join(HERE, '..', '..', 'Tamaweb', 'resources', 'img', 'background', 'house')
SRC = os.path.join(HERE, 'originals', '02_wide_before_arrange.png')
EMPTY = os.path.join(HOUSE, 'furnishable', '02.png')
DST = os.path.join(HOUSE, '02.png')
WHITE = (255, 255, 255, 255)
SHADOW = (210, 199, 199, 255)
BOX = (56, 30, 146, 67)             # everything the old bed, its stray headboard line and the nightstand touched
BED = (56, 32, 107, 66)             # old bed, symmetric about x = 81.5
BED_SHIFT = 38                      # mattress 94..145, headboard under the window
PLANT = (131, 42, 143, 53)          # plant and pot on the old nightstand
PLANT_TO = (111, 14)                # pot stands on the window's bottom rail, left pane

im = Image.open(SRC).convert('RGBA')
empty = Image.open(EMPTY).convert('RGBA')
inbox = lambda x, y: BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3]

# The empty room uses slightly different blues; learn its colour -> this room's colour outside the box.
votes = {}
for y in range(96):
    for x in range(162):
        if not inbox(x, y):
            votes.setdefault(empty.getpixel((x, y)), {}).setdefault(im.getpixel((x, y)), 0)
            votes[empty.getpixel((x, y))][im.getpixel((x, y))] += 1
pal = {k: max(v, key=v.get) for k, v in votes.items()}

# Right half of the bed stands on bare wall, so "not wall, not floor shadow" is exactly the bed there;
# the left half (in front of the door and the corner) takes the mirrored mask but its own pixels.
mid2 = BED[0] + BED[2]
def is_bed(x, y):
    rx = x if x * 2 > mid2 else mid2 - x
    return im.getpixel((rx, y)) not in (WHITE, SHADOW)
bed = {(x, y): im.getpixel((x, y)) for y in range(BED[1], BED[3] + 1) for x in range(BED[0], BED[2] + 1) if is_bed(x, y)}
shadow = [(x, y) for y in range(BED[1], BED[3] + 1) for x in range(BED[0], BED[2] + 1)
          if (x, y) not in bed and im.getpixel((x, y)) == SHADOW and x > 63]
plant = {(x, y): im.getpixel((x, y)) for y in range(PLANT[1], PLANT[3] + 1) for x in range(PLANT[0], PLANT[2] + 1)
         if im.getpixel((x, y)) != WHITE}

out = im.copy()
for y in range(BOX[1], BOX[3] + 1):
    for x in range(BOX[0], BOX[2] + 1):
        out.putpixel((x, y), pal[empty.getpixel((x, y))])
for (x, y) in shadow:
    if out.getpixel((x + BED_SHIFT, y)) == WHITE:
        out.putpixel((x + BED_SHIFT, y), SHADOW)
for (x, y), p in bed.items():
    out.putpixel((x + BED_SHIFT, y), p)
for (x, y), p in plant.items():
    out.putpixel((x - PLANT[0] + PLANT_TO[0], y - PLANT[1] + PLANT_TO[1]), p)
out.save(DST)
rows = {}
for (x, y) in bed:
    rows.setdefault(y, []).append(x + BED_SHIFT)
print('bed rows:', {y: (min(v), max(v)) for y, v in sorted(rows.items())})
print('palette:', {k: (v, votes[k]) for k, v in pal.items() if len(votes[k]) > 1})
