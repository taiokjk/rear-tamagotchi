"""Hand-composed 162x96 warm orange kitchen (house/kitchen_02.png).

The original 96x96 room is a box: left side wall with a door (x 0..12), striped back wall (x 13..82, floor
line y 57) holding fridge, stove and range hood, right side wall (x 83..95) whose floor edge runs down at 45
degrees, pink floor with the round table on a rug. It sits at x 51 of the wide canvas (table must not move).

The wide room keeps that box but makes the back wall longer: the left side wall + door move to the canvas
edge (x 0..13), and the new back wall stretch x 14..64 is painted fresh with a counter run (drawers, cabinet
doors, inset sink with tap, utensil crock, fruit bowl), a curtained window above the sink, an open shelf with
jars, and a small mat in front of the sink. The right side wall continues past x 146 with its 45-degree
floor edge, a window drawn in the wall's perspective and a potted plant on the floor below it.
    python3 tools/remake/kitchen_02/paint_kitchen_02.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/kitchen_02.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_02.png')

W, H = 162, 96
OX = 51
FLOOR_Y = 57


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


WALL_LINE = hx('b36e2c')
STRIPE_D, STRIPE_L = hx('e4a665'), hx('ffb977')
OUT_C = hx('a86a30')
BODY, BODY_HI, BODY_SH = hx('ffbf84'), hx('ffcea1'), hx('cc9869')
PANEL, PANEL_HI = hx('c47c38'), hx('d29b68')
DARK = hx('945d2a')
SIDE = hx('ffa149')
SIDE_SH = hx('ff8d37')
SIDE_SH2 = hx('ff842f')
FLOOR, FLOOR_HI, FLOOR_SH = hx('ff8176'), hx('ff8b9c'), hx('cc675e')
GLASS_W, GLASS_L, GLASS = hx('fafffc'), hx('dafff0'), hx('96ffd5')
NAVY, TEAL, TEAL_L = hx('0d2a35'), hx('1e5d75'), hx('297fa1')
RED, RED2 = hx('a5304a'), hx('a53030')
RUG_O, RUG, RUG_SH, RUG_IN = hx('865426'), hx('d8a472'), hx('ad835b'), hx('e08a33')
WOOD_D, WOOD, WOOD_HI = hx('7c4e30'), hx('9b5526'), hx('f99d68')
CREAM = hx('eabb8a')
CURT, CURT_HI, CURT_SH = hx('ff8b9c'), hx('ffa2c1') if False else hx('f99d68'), hx('cc675e')


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def rect(px, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(px, x, y, c)


def box(px, x0, y0, x1, y1, fill, line=OUT_C):
    rect(px, x0, y0, x1, y1, line)
    rect(px, x0 + 1, y0 + 1, x1 - 1, y1 - 1, fill)


def sprite(px, x0, y0, rows, cmap):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                put(px, x0 + i, y0 + j, cmap[ch])


def stripe(y):
    if y == 56:
        return STRIPE_L
    return STRIPE_D if y % 4 in (0, 1) else STRIPE_L


def paint():
    o = Image.open(ORIG).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()

    # Original room, minus its left side wall which becomes part of the longer back wall.
    im.paste(o.crop((14, 0, 96, 96)), (OX + 14, 0))
    # Left side wall with the door, moved to the canvas edge (same perspective, same corner geometry).
    im.paste(o.crop((0, 0, 14, 96)), (0, 0))

    # New back wall stretch and the floor in front of it.
    for x in range(14, OX + 14):
        for y in range(H):
            if y < FLOOR_Y:
                c = stripe(y)
            elif y == FLOOR_Y:
                c = WALL_LINE
            else:
                c = FLOOR
            # keep the left side wall's floor edge where it reaches past the corner
            if x == 14 and y == 58:
                c = FLOOR_HI
            px[x, y] = c

    # ---- window with curtains above the sink ----
    wx0, wx1, wy0, wy1 = 33, 55, 7, 29
    box(px, wx0, wy0, wx1, wy1, BODY)
    rect(px, wx0 + 1, wy0 + 1, wx1 - 1, wy0 + 1, BODY_HI)
    gx0, gx1, gy0, gy1 = wx0 + 3, wx1 - 3, wy0 + 3, wy1 - 3
    rect(px, gx0 - 1, gy0 - 1, gx1 + 1, gy1 + 1, OUT_C)
    for y in range(gy0, gy1 + 1):
        for x in range(gx0, gx1 + 1):
            d = (x - gx0) + (y - gy0)
            if d % 11 in (3, 4):
                c = GLASS_W
            elif d % 11 in (2, 5, 6):
                c = GLASS_L
            else:
                c = GLASS
            px[x, y] = c
    mx = (gx0 + gx1) // 2
    my = (gy0 + gy1) // 2
    rect(px, mx, gy0, mx, gy1, BODY)
    rect(px, gx0, my, gx1, my, BODY)
    rect(px, mx + 1, gy0, mx + 1, gy1, BODY_SH)
    rect(px, gx0, my + 1, gx1, my + 1, BODY_SH)
    rect(px, mx, my, mx, my, BODY_HI)
    # sill
    rect(px, wx0 - 2, wy1 + 1, wx1 + 2, wy1 + 1, OUT_C)
    rect(px, wx0 - 1, wy1 + 1, wx1 + 1, wy1 + 1, BODY_HI)
    rect(px, wx0 - 2, wy1 + 2, wx1 + 2, wy1 + 2, OUT_C)
    rect(px, wx0 - 1, wy1 + 3, wx1 + 1, wy1 + 3, STRIPE_D if stripe(wy1 + 3) == STRIPE_D else hx('ff9337'))
    # curtain rod
    rect(px, wx0 - 4, wy0 - 3, wx1 + 4, wy0 - 3, DARK)
    put(px, wx0 - 5, wy0 - 3, OUT_C)
    put(px, wx1 + 5, wy0 - 3, OUT_C)
    for x in (wx0 - 3, wx1 + 3):
        put(px, x, wy0 - 2, OUT_C)
    # curtains: gathered panels hanging from the rod, tied back halfway
    def curtain(xa, xb, tie_side):
        for y in range(wy0 - 2, wy1 - 1):
            t = (y - (wy0 - 2))
            if tie_side == 'L':
                left, right = xa, xb
                if wy0 + 9 <= y <= wy0 + 12:
                    right = xb - 2
                elif y > wy0 + 12:
                    right = xb - 1 + min(2, (y - wy0 - 12) // 2)
            else:
                left, right = xa, xb
                if wy0 + 9 <= y <= wy0 + 12:
                    left = xa + 2
                elif y > wy0 + 12:
                    left = xa + 1 - min(2, (y - wy0 - 12) // 2)
            for x in range(left, right + 1):
                if x == left or x == right:
                    c = CURT_SH
                elif (x - left) % 3 == 1:
                    c = CURT_HI
                else:
                    c = CURT
                put(px, x, y, c)
            if t == 0:
                for x in range(left, right + 1, 2):
                    put(px, x, y, CURT_SH)
        for x in range(xa, xb + 1):
            put(px, x, wy1 - 1, CURT_SH)
        # tie-back band
        ty = wy0 + 10
        bx0, bx1 = (xa, xb - 2) if tie_side == 'L' else (xa + 2, xb)
        rect(px, bx0, ty, bx1, ty, RED)
    curtain(wx0 - 4, wx0 + 3, 'L')
    curtain(wx1 - 3, wx1 + 4, 'R')

    # ---- open shelf with jars, left of the window ----
    sx0, sx1, sy = 15, 28, 20
    rect(px, sx0, sy, sx1, sy, OUT_C)
    rect(px, sx0 + 1, sy + 1, sx1 - 1, sy + 1, BODY)
    put(px, sx0, sy + 1, OUT_C)
    put(px, sx1, sy + 1, OUT_C)
    rect(px, sx0, sy + 2, sx1, sy + 2, OUT_C)
    # triangular brackets under the plank
    for bx in (sx0 + 2, sx1 - 3):
        sprite(px, bx, sy + 3, ["cc",
                                "c.",
                                "c."], {'c': OUT_C})
    # three storage jars: glass with lentils, red-lidded jam, cream flour crock
    sprite(px, sx0 + 1, sy - 7, [".pp.",
                                 "cccc",
                                 "cGgc",
                                 "cgyc",
                                 "cyyc",
                                 "cyyc",
                                 "cccc"], {'c': OUT_C, 'p': PANEL, 'g': GLASS, 'G': GLASS_W, 'y': hx('e08a33')})
    sprite(px, sx0 + 6, sy - 5, [".r.",
                                 "ccc",
                                 "cbc",
                                 "cbc",
                                 "ccc"], {'c': OUT_C, 'r': RED2, 'b': RED})
    sprite(px, sx0 + 9, sy - 6, ["..c..",
                                 ".ccc.",
                                 "cdddc",
                                 "cdhdc",
                                 "cdddc",
                                 "ccccc"], {'c': OUT_C, 'd': CREAM, 'h': BODY_HI})

    # ---- counter run: countertop, drawers, cabinet doors ----
    cx0, cx1 = 15, OX + 16
    top = 38
    rect(px, cx0, top, cx1, top, OUT_C)
    rect(px, cx0 + 1, top + 1, cx1, top + 1, BODY_HI)
    rect(px, cx0 + 1, top + 2, cx1, top + 2, BODY)
    rect(px, cx0, top + 3, cx1, top + 3, OUT_C)
    put(px, cx0, top + 1, OUT_C)
    put(px, cx0, top + 2, OUT_C)
    # cabinet body
    rect(px, cx0 + 1, top + 4, cx1, 59, BODY)
    rect(px, cx0 + 1, top + 4, cx0 + 1, 59, OUT_C)
    rect(px, cx0 + 1, 60, cx1, 60, OUT_C)
    rect(px, cx0 + 2, 59, cx1, 59, BODY_SH)
    rect(px, cx0 + 2, top + 4, cx1, top + 4, BODY_SH)
    # floor shadow under the plinth, like the fridge's
    rect(px, cx0 + 2, 61, cx1, 61, FLOOR_SH)
    # cabinet units (x ranges are the door frames)
    units = [(18, 33), (35, 52), (54, 66)]
    for ux0, ux1 in units:
        # drawer
        box(px, ux0, top + 6, ux1, top + 9, PANEL)
        rect(px, ux0 + 1, top + 7, ux1 - 1, top + 7, PANEL_HI)
        hmid = (ux0 + ux1) // 2
        rect(px, hmid - 2, top + 8, hmid + 2, top + 8, BODY_SH)
        # door(s)
        if ux1 - ux0 > 14:
            mid = (ux0 + ux1) // 2
            box(px, ux0, top + 11, mid, 57, PANEL)
            box(px, mid + 1, top + 11, ux1, 57, PANEL)
            for dx0, dx1 in ((ux0, mid), (mid + 1, ux1)):
                rect(px, dx0 + 1, top + 12, dx1 - 1, top + 12, PANEL_HI)
                rect(px, dx0 + 2, top + 14, dx1 - 2, 55, BODY_SH)
                rect(px, dx0 + 3, top + 15, dx1 - 3, 54, PANEL)
            put(px, mid - 1, top + 16, BODY_HI)
            put(px, mid + 2, top + 16, BODY_HI)
            put(px, mid - 1, top + 17, OUT_C)
            put(px, mid + 2, top + 17, OUT_C)
        else:
            box(px, ux0, top + 11, ux1, 57, PANEL)
            rect(px, ux0 + 1, top + 12, ux1 - 1, top + 12, PANEL_HI)
            rect(px, ux0 + 2, top + 14, ux1 - 2, 55, BODY_SH)
            rect(px, ux0 + 3, top + 15, ux1 - 3, 54, PANEL)
            put(px, ux1 - 2, top + 16, BODY_HI)
            put(px, ux1 - 2, top + 17, OUT_C)

    # ---- inset sink under the window, with a tap ----
    kx0, kx1 = 37, 51
    rect(px, kx0, top + 1, kx1, top + 2, OUT_C)
    rect(px, kx0 + 1, top + 1, kx1 - 1, top + 1, TEAL)
    rect(px, kx0 + 1, top + 2, kx1 - 1, top + 2, TEAL_L)
    put(px, kx0 + 3, top + 2, GLASS_L)
    put(px, kx0 + 4, top + 2, GLASS_L)
    # tap: goose-neck from the back edge of the counter
    tx = (kx0 + kx1) // 2
    sprite(px, tx - 1, top - 7, [".cc..",
                                 "chhc.",
                                 "ch.cc",
                                 "ch..d",
                                 "ch...",
                                 "ch...",
                                 "ccc.."], {'c': OUT_C, 'h': BODY_HI, 'd': DARK})
    put(px, tx - 3, top - 1, RED)
    put(px, tx - 3, top - 2, OUT_C)
    put(px, tx + 3, top - 1, TEAL_L)
    put(px, tx + 3, top - 2, OUT_C)

    # ---- utensil crock with wooden spoons, on the counter (left) ----
    sprite(px, 19, top - 11, [".hh..w",
                              ".hh.ww",
                              "..d.d.",
                              "..d.d.",
                              "..d.d.",
                              ".cccccc",
                              ".cpppc.",
                              ".cpqpc.",
                              ".cpppc.",
                              ".cpppc.",
                              "..ccc.."], {'h': WOOD_HI, 'w': WOOD, 'd': WOOD_D, 'c': OUT_C, 'p': PANEL,
                                         'q': PANEL_HI})
    # ---- fruit bowl on the counter (right of the sink) ----
    sprite(px, 56, top - 5, ["..r.o..",
                             ".rRoOo.",
                             "cccccccc",
                             ".cbbbbc",
                             "..cccc."], {'r': RED, 'R': hx('ff8b9c'), 'o': hx('e08a33'), 'O': hx('ffa149'),
                                         'c': OUT_C, 'b': CREAM})

    # ---- small mat in front of the sink (trapezoid in floor perspective) ----
    my0, my1 = 64, 69
    for y in range(my0, my1 + 1):
        k = y - my0
        xa, xb = 33 - k // 2, 55 + k // 2
        for x in range(xa, xb + 1):
            if y in (my0, my1) or x in (xa, xb):
                c = RUG_O
            elif y == my0 + 1 or x in (xa + 1, xb - 1):
                c = RUG
            else:
                c = RUG_IN if (x + y) % 4 else RUG
            put(px, x, y, c)
    rect(px, 33 - (my1 - my0) // 2 + 1, my1 + 1, 55 + (my1 - my0) // 2 - 1, my1 + 1, FLOOR_SH)

    # ---- right side wall continues past the original edge ----
    for x in range(OX + 96, W):
        edge = x - 76  # 45-degree floor edge, y = x - 76 on this canvas
        for y in range(H):
            if y < edge:
                c = SIDE
            elif y == edge:
                c = WALL_LINE
            else:
                c = FLOOR
            if y == edge and False:
                pass
            px[x, y] = c
        put(px, x - 1, edge, FLOOR_HI)
    for x in range(OX + 96, W):
        put(px, x, x - 76, WALL_LINE)

    # Window on the right side wall, drawn in that wall's perspective (top edge rises, bottom edge falls
    # toward the viewer). Vertical posts stay vertical.
    def wall_y(base, x, slope):
        return base + int(round((x - 150) * slope))
    rx0, rx1 = 149, 159
    for x in range(rx0, rx1 + 1):
        yt = wall_y(12, x, -0.25)
        yb = wall_y(37, x, 0.45)
        for y in range(yt, yb + 1):
            if x in (rx0, rx1) or y in (yt, yb):
                c = OUT_C
            elif x in (rx0 + 1, rx1 - 1) or y in (yt + 1, yb - 1):
                c = BODY
            else:
                d = (x - rx0) + (y - yt)
                c = GLASS_W if d % 9 in (4,) else GLASS_L if d % 9 in (3, 5) else GLASS
            put(px, x, y, c)
        put(px, x, yb + 1, OUT_C)
        put(px, x, yb + 2, SIDE_SH)
    # mullion (vertical) and transom following the wall's perspective
    mxr = (rx0 + rx1) // 2
    for y in range(wall_y(12, mxr, -0.25) + 1, wall_y(37, mxr, 0.45)):
        put(px, mxr, y, BODY)
    for x in range(rx0 + 1, rx1):
        put(px, x, wall_y(24, x, 0.1), BODY)
        put(px, x, wall_y(24, x, 0.1) + 1, BODY_SH)
    # ---- wooden crate of onions and potatoes on the floor below the right window ----
    sprite(px, 148, 80, ["...o.r.o.....",
                         "..oOrRoOp.p..",
                         ".pPoOpoOpPpP.",
                         "ccccccccccccc",
                         "cwwwwwwwwwwwc",
                         "cWWWWWWWWWWWc",
                         "ccccccccccccc",
                         "cwwwwwwwwwwwc",
                         "cWWWWWWWWWWWc",
                         "ccccccccccccc"], {'o': hx('e08a33'), 'O': hx('ffa149'), 'r': RED, 'R': hx('ff8b9c'),
                                           'p': hx('b87450'), 'P': hx('d8a472'), 'c': WOOD_D, 'w': WOOD_HI,
                                           'W': WOOD})
    rect(px, 149, 90, 161, 90, FLOOR_SH)

    return im


if __name__ == '__main__':
    im = paint()
    assert im.size == (W, H)
    im.save(OUT)
    print('wrote', OUT, im.size, im.mode)
