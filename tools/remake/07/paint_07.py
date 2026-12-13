"""Hand-composed 162x96 wooden room (house/07.png) and its empty variant (furnishable/07.png).

Layout (x): side wall 0..9, corner 10, back wall of wooden boards 11..161. The original floor-to-ceiling
window (two panes, trees outside) stands at 30..92, a low console under it carries the router and radio,
the sofa stands against the panelled wall on the right (88..161) with the wall objects above it, and the
original bookcase is rebuilt full width in the corner behind the lens. Wall/floor joint stays at y 60.
    python3 tools/remake/07/paint_07.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/07.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-07.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/07.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/07.png')

W, H = 162, 96
FLOOR_Y = 60


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


WALL, SEAM, SEAM_HI = hx('9e4b18'), hx('7f3c13'), hx('a75418')
CEIL0, CEIL1 = hx('52270c'), hx('66300f')
BASE, BASE_DK = hx('57270f'), hx('451f0c')
JOINT, FLOOR, PLANK = hx('8d4415'), hx('b0551b'), hx('9e4b18')
RING, RING_IN, RING_OUT = hx('5a2c00'), hx('332000'), hx('412500')
OUTL, FRAME, PANEL, DARK, HI = hx('351c14'), hx('5e3324'), hx('6b3a2a'), hx('432319'), hx('864835')
RUGGISH = {hx(c) for c in ('5a2c00', '332000', '412500', 'a75418', 'b25919', '9c4e16', '482300', '341d00')}
VP = (86, 30)
WIN_DX = 20  # original window columns 10..68 land on 30..88


def dark(c, f=0.75):
    return (round(c[0] * f), round(c[1] * f), round(c[2] * f), 255)


def wall_px(x, y):
    if y == 0:
        return CEIL0
    if y <= 2:
        return CEIL1
    if y == 3:
        return SEAM
    if y == 55:
        return SEAM
    if 56 <= y <= 58:
        return BASE
    if y == 59:
        return BASE_DK
    k = (x - 11) % 9
    if k == 0:
        return SEAM
    if k == 1:
        return SEAM_HI
    return WALL


def floor_px(x, y):
    if y == FLOOR_Y:
        return JOINT
    t = (y - VP[1]) / (95 - VP[1])
    lane = None
    for i, x95 in enumerate(range(-64, 260, 16)):
        sx = VP[0] + (x95 - VP[0]) * t
        if abs(x - sx) < 0.5 + 0.35 * abs(x95 - VP[0]) / 95:
            return PLANK
        if sx > x and lane is None:
            lane = i
    # Board ends: short joints across a lane at staggered rows.
    if lane is not None and ((y * 7 + lane * 13) % 23 == 0) and y > 62:
        return PLANK
    return FLOOR


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()

    for y in range(H):
        for x in range(W):
            px[x, y] = floor_px(x, y) if y >= FLOOR_Y else wall_px(x, y)

    # Side wall, corner, its baseboard and the floor strip in front of it: the original's left columns,
    # with the original rug's edge replaced by bare floor.
    for y in range(H):
        for x in range(0, 13):
            c = of.getpixel((x, y))
            if y >= FLOOR_Y + 1 and c in RUGGISH and x > 1:
                c = FLOOR
            if y < FLOOR_Y and x > 10:
                continue
            px[x, y] = c

    # Window (frame, glass with see-through alpha, trees, sill) from the empty original, closed with a frame.
    for y in range(0, FLOOR_Y):
        for x in range(10, 69):
            px[x + WIN_DX, y] = of.getpixel((x, y))
        for i, sx in enumerate((13, 12, 11, 10)):
            px[89 + i, y] = of.getpixel((sx, y))

    # Rug: the original's dark ring and woven centre, wider, in front of the sofa.
    cx, cy, rx, ry, irx, iry = 112, 80, 54, 17, 41, 12
    for y in range(FLOOR_Y + 3, H):
        for x in range(13, W):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            di = ((x - cx) / irx) ** 2 + ((y - cy) / iry) ** 2
            if d > 1:
                continue
            if di <= 1:
                c = of.getpixel((40 + (x - 13) % 44, 72 + (y - 63) % 18)) if di < 0.86 else (RING_IN if (x + y) % 2 else RING)
                if c in (RING, RING_IN, RING_OUT, hx('482300')):
                    c = RING if di >= 0.86 else hx('a75418')
                px[x, y] = c
            else:
                px[x, y] = RING_OUT if (d > 0.93 and (x * 3 + y) % 4 == 0) else RING

    if furnished:
        # Bookcase: the original's (cut off at its right edge) rebuilt full width in the corner.
        for y in range(14, 67):
            row = [o.getpixel((x, y)) for x in range(79, 96)] + [o.getpixel((80, y)), o.getpixel((79, y))]
            for i, c in enumerate(row):
                px[11 + i, y] = c
        for x in range(12, 30):
            px[x, 67] = dark(px[x, 67])

        # Console under the window: router and radio stand on it.
        X0, X1, TOP = 53, 87, 50
        for y in range(TOP, 64):
            for x in range(X0, X1 + 1):
                if y == TOP or y == 53 or y == 63 or x in (X0, X1):
                    c = OUTL
                elif y == TOP + 1:
                    c = HI
                elif y == TOP + 2:
                    c = FRAME
                else:
                    c = PANEL
                    for dx0, dx1 in ((X0 + 3, 69), (71, X1 - 3)):
                        if dx0 <= x <= dx1 and 55 <= y <= 61:
                            c = DARK if (x in (dx0, dx1) or y in (55, 61)) else FRAME
                            if y == 58 and x in ((dx1 - 2) if dx0 == X0 + 3 else dx0 + 2,):
                                c = HI
                px[x, y] = c
        for y in (64, 65):
            for x in (X0 + 1, X0 + 2, X1 - 2, X1 - 1):
                px[x, y] = OUTL
        for x in range(X0, X1 + 1):
            if px[x, 64] != OUTL:
                px[x, 64] = dark(px[x, 64])

        # Sofa: the original's sprite moved against the right-hand wall, legs kept, its shadow repainted.
        DX = 83
        sofa_cols = {o.getpixel((x, y)) for y in range(44, 59) for x in range(11, 70)}
        sofa_cols = {c for c in sofa_cols if c[3] == 255 and c[0] > c[1]}
        for y in range(36, 67):
            for x in range(5, 79):
                c = o.getpixel((x, y))
                if c == of.getpixel((x, y)):
                    continue
                if y <= 61 and c in sofa_cols:
                    px[x + DX, y] = c
                elif y >= 62 and c in (OUTL, hx('391f15')):
                    px[x + DX, y] = c
        for y in (62, 63):
            for x in range(6 + DX, min(W, 77 + DX)):
                if px[x, y] not in (OUTL, hx('391f15')):
                    px[x, y] = dark(px[x, y])

    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
    print('wrote', OUT, OUT_F)
