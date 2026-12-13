"""Hand-composed 162x96 rainbow room (house/06.png) and its empty variant (furnishable/06.png).

Layout (x): side wall with the door 0..43, corner 44, back wall 45..161 with the diagonal rainbow mural.
Wall/floor line stays at y 57 like the 96px original. Window, sofa and chest of drawers are the original's
sprites moved into place; side table, cushions, poster, rugs and mural are authored here.
    python3 tools/remake/06/paint_06.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/06.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-06.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/06.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/06.png')

W, H = 162, 96
CORNER = 44
WALL_BOTTOM = 57


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


CREAM, CREAM2 = hx('f4ebd4'), hx('f2ebd4')
LAV, MINT, BLUE, PINK, PEACH, YELLOW = hx('abb1f9'), hx('d3f6e3'), hx('7ec6e9'), hx('fc8998'), hx('fcd4b8'), hx('f4dfab')
MINT_LIGHT, PEACH_LIGHT = hx('daf4e0'), hx('f6e4cb')
LINE = hx('a2aaff')          # corner, baseboard, door outline
SIDE = hx('f4dfab')          # side wall
DOOR = hx('b2baff')
FLOOR, FLOOR_EDGE = hx('f5f1e6'), hx('f4edda')
RUG_SHADOW = hx('c4c1b8')
OUT_LAV, SOFA_HI, SOFA_MID = hx('7e84c6'), hx('d7daff'), hx('bec4ff')
FURN_SHADOW = hx('c6c3ba')
WHITE = hx('ffffff')


def dark(c, f=0.8):
    return (round(c[0] * f), round(c[1] * f), round(c[2] * f), 255)


# Mural bands along d = x - y: (start, end, colour, pinstripe offset from start or None, light sub-band).
BANDS = [
    (-14, 5, LAV, 4, (10, 14, MINT_LIGHT)),
    (14, 29, MINT, None, None),
    (37, 52, BLUE, 11, None),
    (61, 77, PINK, 5, None),
    (86, 100, PEACH, None, (93, 97, PEACH_LIGHT)),
    (108, 123, YELLOW, 10, None),
    (132, 147, LAV, None, None),
    (155, 170, MINT, 4, None),
]
# Painted-on flicks: (row of the tip, band end the flick grows from, length, rows) - brush strokes that spill
# out of a band into the cream gap like the original's torn triangles.
FLICKS = [(15, 5, 6, 6), (40, 29, 5, 5), (22, 52, 6, 5), (8, 77, 5, 4), (34, 100, 6, 6), (18, 123, 5, 5), (44, 147, 5, 4)]


def mural(x, y):
    d = x - y
    for s, e, c, pin, sub in BANDS:
        if s <= d < e:
            if pin is not None and s + pin <= d < s + pin + 2:
                return CREAM
            if sub and s + sub[0] <= d < s + sub[1]:
                return sub[2]
            return c
    for ty, end, ln, rows in FLICKS:
        for k in range(rows):
            if y == ty + k and end <= d < end + max(1, ln - k):
                return [b for b in BANDS if b[1] == end][0][2]
    # A slightly warmer cream in every other gap, as in the original.
    gi = sum(1 for b in BANDS if b[1] <= d)
    return CREAM2 if gi % 2 else CREAM


def floor_line_x(y):
    return CORNER - (y - WALL_BOTTOM)


def door_top(x):
    return 2 + (39 - x) // 4


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()

    for y in range(H):
        for x in range(W):
            fx = floor_line_x(y)
            if y >= WALL_BOTTOM and x <= fx:
                px[x, y] = LINE if x == fx else SIDE
            elif y > WALL_BOTTOM:
                px[x, y] = FLOOR_EDGE if x == fx + 1 else FLOOR
            elif x < CORNER:
                px[x, y] = SIDE
            elif x == CORNER or y == WALL_BOTTOM:
                px[x, y] = LINE
            else:
                px[x, y] = mural(x, y)

    # Door on the side wall (hinge at the corner side, handle on the left like the original).
    for x in range(23, 40):
        top = door_top(x)
        for y in range(top, H):
            if y >= WALL_BOTTOM + (CORNER - x):
                px[x, y] = LINE
                break
            px[x, y] = LINE if (x == 23 or x == 39 or y == top) else DOOR
    for y in range(37, 40):
        for x in (25, 26):
            px[x, y] = WHITE

    # Window: the original's frame and see-through glass, casting the same 1px shadow right and below.
    WX = 70
    for y in range(0, 10):
        for x in range(51, 86):
            px[WX + x - 51, y] = o.getpixel((x, y))
    for y in range(0, 10):
        px[WX + 35, y] = dark(px[WX + 35, y])
    for x in range(WX, WX + 36):
        px[x, 10] = dark(px[x, 10])

    # Rugs (diamonds with a 1px floor shadow to the lower left, like the original).
    def rug(tx, ty, hw, hh, col):
        for dx, dy, c in ((-1, 1, RUG_SHADOW), (0, 0, col)):
            for k in range(2 * hh + 1):
                y = ty + dy + k
                half = round((k if k <= hh else 2 * hh - k) * hw / hh)
                for x in range(tx + dx - half, tx + dx + half + 1):
                    if 0 <= x < W and WALL_BOTTOM < y < H and x > floor_line_x(y) + 1:
                        px[x, y] = c

    rug(42, 70, 8, 4, hx('f4dfab'))
    rug(84, 72, 15, 8, hx('fe7d91'))
    rug(124, 77, 26, 10, OUT_LAV)
    rug(63, 85, 26, 8, hx('6fc2ec'))

    if furnished:
        # Small rainbow poster on the side wall, drawn in the wall's perspective (1 px down every 4 left).
        for x in range(4, 17):
            sk = (17 - x) // 4
            for y in range(14 + sk, 32 + sk):
                edge = x in (4, 16) or y in (14 + sk, 31 + sk)
                if edge:
                    px[x, y] = OUT_LAV
                else:
                    r = y - sk - 15
                    px[x, y] = [PINK, PEACH, YELLOW, MINT, BLUE, LAV][r // 3] if r < 18 else WHITE

        # Sofa: the original's sprite (pixels that differ from the empty room), moved under the window.
        for y in range(40, 67):
            for x in range(8, 82):
                if o.getpixel((x, y)) != of.getpixel((x, y)):
                    px[x + 44, y] = o.getpixel((x, y))

        # Cushions leaning on the sofa back.
        def cushion(x0, fill, hi):
            ol = dark(fill)
            for y in range(44, 53):
                for x in range(x0, x0 + 10):
                    corner = (x in (x0, x0 + 9)) and (y in (44, 52))
                    if corner:
                        continue
                    edge = x in (x0, x0 + 9) or y in (44, 52) or ((x in (x0 + 1, x0 + 8)) and (y in (44, 52)))
                    px[x, y] = ol if edge else (hi if (y == 45 and x0 + 2 <= x <= x0 + 6) else fill)
        cushion(62, hx('fe7d91'), PINK)
        cushion(106, hx('a8e6c4'), MINT)

        # Lavender side table with a drawer, router stands on it.
        TX0, TX1 = 126, 143
        for y in range(48, 60):
            for x in range(TX0, TX1 + 1):
                if y in (48, 50, 59) or x in (TX0, TX1):
                    c = OUT_LAV
                elif y == 49:
                    c = SOFA_HI
                elif 52 <= y <= 56 and 129 <= x <= 140:
                    c = OUT_LAV if (y in (52, 56) or x in (129, 140)) else SOFA_HI
                    if y == 54 and x in (134, 135):
                        c = OUT_LAV
                else:
                    c = SOFA_MID
                px[x, y] = c
        for y in range(60, 63):
            for x in (127, 128, 141, 142):
                px[x, y] = OUT_LAV
        for x in range(127, 144):
            if px[x, 63] == FLOOR:
                px[x, 63] = FURN_SHADOW
        for x in range(129, 141):
            px[x, 60] = FURN_SHADOW

        # Chest of drawers: the original's (cut off at its right edge) rebuilt full width, knobs centred.
        DX = 146
        for y in range(31, 67):
            row = [o.getpixel((x, y)) for x in range(84, 96)]
            if y == 66:
                for i in range(16):
                    px[DX + i, y] = FURN_SHADOW
                continue
            body = row[1]
            knob = row[6:8] if row[6] != body else [body, body]
            new = [row[0]] + [body] * 6 + knob + [body] * 6 + [row[0]]
            for i, c in enumerate(new):
                px[DX + i, y] = c

    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
    print('wrote', OUT, OUT_F)
