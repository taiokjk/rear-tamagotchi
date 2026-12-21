"""Previews for the hand-drawn 162x96 devil_walkway_02 (the Underworld Town ground hedge).

    python3 tools/remake/devil_walkway_02/preview.py
writes _comp.png:
  1. the new tile over the town backdrop (house/devil_town_01.png), 5x, with the original 96x96 tile over the
     same backdrop above it for comparison (placed at x 51 where the game drew it before the widening);
  2. two tiles side by side (324 px) over two backdrops, 4x, so the 161|0 wrap seam can be judged while
     "scrolling";
  3. 12x crops (rows 56..95) of the three seams: x 50|51 and x 146|147 on the single tile, and 161|0 on the pair.
     A white tick under each crop marks the column just right of the seam.
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
orig = Image.open(os.path.join(ROOT, 'tools/widen/originals/devil_walkway_02.png')).convert('RGBA')
new = Image.open(os.path.join(ROOT, 'Tamaweb/resources/img/misc/devil_walkway_02.png')).convert('RGBA')
bg = Image.open(os.path.join(ROOT, 'Tamaweb/resources/img/background/house/devil_town_01.png')).convert('RGBA')
BLACK = (0, 0, 0, 255)

before = bg.copy()
before.alpha_composite(orig, (51, 0))
after = bg.copy()
after.alpha_composite(new)
pair = Image.new('RGBA', (324, 96))
for i in (0, 1):
    pair.paste(bg, (162 * i, 0))
    pair.alpha_composite(new, (162 * i, 0))

S, P = 5, 4
Z, Y0, Y1 = 12, 56, 96
crops = [(after, 35, 67), (after, 130, 162), (pair, 146, 178)]
seam_at = [51, 147, 162]
crop_w = sum(b - a for _, a, b in crops) * Z + Z * 2 * (len(crops) - 1)
crop_h = (Y1 - Y0) * Z + Z

W = max(162 * S, 324 * P, crop_w)
H = 96 * S * 2 + S * 2 + Z + 96 * P + Z + crop_h
sheet = Image.new('RGBA', (W, H), BLACK)
y = 0
sheet.paste(before.resize((162 * S, 96 * S), Image.NEAREST), (0, y)); y += 96 * S + S * 2
sheet.paste(after.resize((162 * S, 96 * S), Image.NEAREST), (0, y)); y += 96 * S + Z
sheet.paste(pair.resize((324 * P, 96 * P), Image.NEAREST), (0, y)); y += 96 * P + Z
d = ImageDraw.Draw(sheet)
x = 0
for (src, a, b), seam in zip(crops, seam_at):
    sheet.paste(src.crop((a, Y0, b, Y1)).resize(((b - a) * Z, (Y1 - Y0) * Z), Image.NEAREST), (x, y))
    sx = x + (seam - a) * Z
    d.rectangle((sx, y + (Y1 - Y0) * Z + 2, sx + Z - 1, y + (Y1 - Y0) * Z + Z - 2), fill=(255, 255, 255, 255))
    x += (b - a) * Z + Z * 2
sheet.save(os.path.join(HERE, '_comp.png'))
print('wrote', os.path.join(HERE, '_comp.png'), new.size, new.mode)
