"""Hand-composed 162x96 astra (space lounge) room (house/cc_01.png) and its empty variant (furnishable/cc_01.png).

The original is a lounge whose upper wall is open to space: a starfield over navy wainscot panels, a toy rocket
hanging by the left side wall, a pale blue sofa, a dark side table with a cactus and a diamond-lattice rug on a
wooden floor. The wide room keeps the side wall + rocket at the far left (lens strip), the starfield behind it as
a left window, then a solid navy bulkhead (x 56..121) that carries the wall objects, a right window with a ringed
planet, and an open white shelf unit at the right edge holding the radio and router. The sofa (shortened by six
straight columns) stands under the bulkhead with the rug centred in front of it; the cactus side table sits by
the left window, leaving bare wainscot by the bulkhead edge for the light switch.
The furnishable variant keeps architecture, rocket and planet, without sofa, side table, shelf unit or rug.
    python3 tools/remake/cc_01/paint_cc_01.py
"""
import os
import random
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_01.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_01.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_01.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_01.png')

W, H = 162, 96


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


INK, SPACE = hx('182027'), hx('182027')
STAR, STAR_DIM = hx('eaf4ff'), hx('3b444b')
PANEL, PANEL_LINE, PANEL_HI = hx('3e556a'), hx('314355'), hx('5c7b8d')
RAIL = hx('eaf4ff')
FLOOR, FLOOR_SPECK = hx('6d4b35'), hx('6a4534')
RUG, RUG_LINE, RUG_EDGE = hx('c7c6c1'), hx('8f9598'), hx('6b7173')
WHITE, LIGHT, MID, SHADOW = hx('fefefe'), hx('e5e7e7'), hx('d4dce5'), hx('a7afb9')
GREY, DARK, DARK2 = hx('868d95'), hx('3b3d40'), hx('494b4f')
ORANGE, YELLOW, RED = hx('f5a22e'), hx('ffd861'), hx('d2421b')
FLOOR_SH, FLOOR_SH2 = hx('583c2b'), hx('553a2d')

BULK0, BULK1 = 56, 127          # solid wall section between the two windows
SHELF0, SHELF1 = 142, 161       # open shelf unit at the right edge
RUG_DX = 60                     # rug centre moves from x 47.5 to 107.5 (under the sofa)


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H), SPACE)
    px = im.load()

    # Floor: wooden boards, same speckle as the original.
    rnd = random.Random(7)
    for y in range(57, H):
        for x in range(W):
            px[x, y] = FLOOR_SPECK if rnd.random() < 0.18 else FLOOR

    # Back wall: rail + wainscot. The empty original already has it for x 16..95; panels repeat every 14 px.
    for y in range(31, 58):
        for x in range(16, W):
            sx = x if x < 96 else 27 + (x - 27) % 14
            px[x, y] = of.getpixel((sx, y))

    # Space: left window keeps the original's stars where they were; the right window gets the original's
    # right-hand stars moved over.
    for y in range(0, 31):
        for x in range(21, 96):
            px[x, y] = of.getpixel((x, y))
        for x in range(56, 96):
            px[x + 66, y] = of.getpixel((x, y))

    # Side wall, rocket and the floor next to them: the original's far-left columns, unchanged.
    for y in range(0, 73):
        for x in range(0, 21):
            c = of.getpixel((x, y))
            if y >= 57 and c in (FLOOR, FLOOR_SPECK, RUG, RUG_LINE, RUG_EDGE):
                continue
            px[x, y] = c

    bulkhead(px)
    planet(px)

    rug(px, o)
    if furnished:
        # Furniture = pixels that differ between the original and its empty variant.
        diff = {}
        for y in range(30, 67):
            for x in range(0, 96):
                c = o.getpixel((x, y))
                if c != of.getpixel((x, y)):
                    diff[x, y] = c
        sofa = {k: v for k, v in diff.items() if k[0] <= 72 or (k[0] <= 74 and 51 <= k[1] <= 61)}
        table = {k: v for k, v in diff.items() if k not in sofa}
        for (x, y), c in table.items():
            px[x - 37, y] = c
        for (x, y), c in sofa.items():
            if 25 <= x <= 30:
                continue
            px[x + (71 if x < 25 else 65), y] = c
        shelf_unit(px)
        books(px)
        telescope(px)

    im.save(OUT if furnished else OUT_F)


def bulkhead(px):
    """Solid navy wall section between the windows, framed like the wainscot, rail running under it."""
    for y in range(0, 31):
        for x in range(BULK0, BULK1 + 1):
            px[x, y] = PANEL
        px[BULK0, y] = RAIL
        px[BULK0 + 1, y] = PANEL_LINE
        px[BULK1 - 1, y] = PANEL_LINE
        px[BULK1, y] = RAIL
    # Two inset panels with a lit top/left edge, like the wainscot's.
    for x0, x1 in ((BULK0 + 4, 89), (94, BULK1 - 4)):
        for x in range(x0, x1 + 1):
            px[x, 3] = PANEL_LINE
            px[x, 28] = PANEL_LINE
            px[x, 4] = PANEL_HI
        for y in range(3, 29):
            px[x0, y] = PANEL_LINE
            px[x1, y] = PANEL_LINE
            if 4 <= y <= 27:
                px[x0 + 1, y] = PANEL_HI
    for x, y in ((BULK0 + 2, 1), (BULK1 - 2, 1), (BULK0 + 2, 29), (BULK1 - 2, 29), (91, 1), (92, 1), (91, 29), (92, 29)):
        px[x, y] = PANEL_HI


def planet(px):
    """Small ringed planet seen through the right window, plus a shooting star."""
    import math
    cx, cy, r = 137, 11, 5
    inside = set()
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 1:
                inside.add((x, y))
                t = (x - cx) + (y - cy)
                px[x, y] = YELLOW if t < -3 else (RED if t > 3 else ORANGE)
    px[cx - 2, cy - 3] = WHITE
    a, b = 9, 2
    for x in range(cx - a, cx + a + 1):
        dy = round(b * math.sqrt(max(0.0, 1 - ((x - cx) / a) ** 2)))
        c = MID if abs(x - cx) < a - 1 else SHADOW
        if (x, cy - dy) not in inside:
            px[x, cy - dy] = c
        px[x, cy + dy] = c
    for i in range(6):
        px[157 - i, 22 + i // 2] = STAR if i < 2 else STAR_DIM


def rug(px, o):
    """The original rug moved to sit centred under the sofa; corners outside the original frame continue the lattice."""
    def left(y):
        return 16 - (y - 66) + RUG_DX

    def right(y):
        return 79 + (y - 66) + RUG_DX

    period = {83: 29, 84: 30, 85: 29, 86: 30, 87: 30, 88: 31, 89: 31, 90: 31, 91: 31, 92: 31, 93: 32, 94: 32, 95: 32}
    for y in range(66, H):
        L, R = left(y), right(y)
        row = {}
        for x in range(0, 96):
            c = o.getpixel((x, y))
            if (y == 66 and 16 <= x <= 79) or c in (RUG, RUG_LINE, RUG_EDGE) and (y > 66):
                row[x + RUG_DX] = c
        for x in range(max(0, L), min(W, R + 1)):
            if x in row:
                px[x, y] = row[x]
        P = period.get(y)
        if P:
            for x in range(max(0, L), RUG_DX):
                px[x, y] = row.get(x + P, RUG)
            for x in range(96 + RUG_DX, min(W, R + 1)):
                px[x, y] = row.get(x - P, px[x - P, y])
            for x in (L, R):
                if 0 <= x < W:
                    px[x, y] = RUG_EDGE


def shelf_unit(px):
    """Open white shelf unit with a dark back, top board y 27, shelves y 46 and y 62, standing on the floor."""
    x0, x1 = SHELF0, SHELF1
    top, base = 26, 66
    for y in range(top, base + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = DARK
        px[x0, y] = INK
        px[x0 + 1, y] = LIGHT
        px[x0 + 2, y] = SHADOW
        px[x1, y] = LIGHT
    for x in range(x0, x1 + 1):
        px[x, top] = INK
        px[x, top + 1] = WHITE
        px[x, top + 2] = MID
        px[x, top + 3] = SHADOW
    # Back panel gets a soft vertical seam so it reads as a cabinet back, not a hole.
    for y in range(top + 4, base - 3):
        if px[152, y] == DARK:
            px[152, y] = DARK2
    for sy in (46, 62):
        for x in range(x0 + 1, x1 + 1):
            px[x, sy] = WHITE
            px[x, sy + 1] = MID
            px[x, sy + 2] = SHADOW
        px[x0, sy] = INK
    # Plinth and floor shadow.
    for x in range(x0, x1 + 1):
        px[x, base - 1] = GREY
        px[x, base] = INK
        px[x, base + 1] = FLOOR_SH
        px[x, base + 2] = FLOOR_SH2
    px[x0 - 1, base + 1] = FLOOR_SH2


def books(px):
    """Books and a little globe standing on top of the shelf unit (top board y 26)."""
    x = 145
    for h, c in ((11, hx('1270b8')), (9, hx('e6303d')), (12, LIGHT), (10, hx('28b2de')), (8, ORANGE)):
        for y in range(26 - h, 26):
            px[x, y] = INK
            px[x + 1, y] = c
        px[x + 1, 26 - h] = INK
        x += 2
    for dx, dy in ((0, 0), (1, 0), (2, 0), (-1, 1), (3, 1), (-1, 2), (3, 2), (0, 3), (1, 3), (2, 3)):
        px[154 + dx, 19 + dy] = INK
    for dx, dy, c in ((0, 1, hx('28b2de')), (1, 1, hx('009400')), (2, 1, hx('28b2de')), (0, 2, hx('009400')), (1, 2, hx('28b2de')), (2, 2, hx('1270b8'))):
        px[154 + dx, 19 + dy] = c
    for y in (23, 24):
        px[155, y] = GREY
    for x in range(153, 158):
        px[x, 25] = DARK


def telescope(px):
    """Brass-and-white telescope on a tripod by the left window, pointing at the stars."""
    # Tube: 3 px thick diagonal rising to the upper left.
    for i in range(14):
        x, y = 30 - i, 50 - i // 2
        px[x, y - 1] = INK
        px[x, y] = WHITE if i < 10 else ORANGE
        px[x, y + 1] = SHADOW if i < 10 else RED
        px[x, y + 2] = INK
    for y in range(42, 46):
        px[16, y] = INK
        px[17, y] = YELLOW
    px[17, 42] = INK
    px[31, 49] = INK; px[31, 50] = GREY; px[31, 51] = INK
    # Mount and tripod.
    for y in (51, 52):
        for x in (25, 26, 27):
            px[x, y] = DARK
    px[26, 53] = INK
    for k in range(12):
        y = 54 + k
        px[26, y] = DARK
        px[26 - (k + 1) // 2, y] = INK
        px[26 + (k + 1) // 2, y] = INK
    for x in range(19, 35):
        if px[x, 66] in (FLOOR, FLOOR_SPECK):
            px[x, 66] = FLOOR_SH


if __name__ == '__main__':
    paint(True)
    paint(False)
    print('wrote', OUT, OUT_F)
