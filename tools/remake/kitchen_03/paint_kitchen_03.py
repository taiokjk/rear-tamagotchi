"""Hand-composed 162x96 default kitchen (house/kitchen_03.png).

The original 96x96 room (fridge, base cabinets + oven, window with range hood, round table on a rug) is placed
untouched at x 51..146 so the table keeps its position. Everything else is drawn here with the original palette:
  left (x 0..54): a run of base cabinets that butts against the fridge (drawer stack, sink base with double
  doors, drawer + door unit), a sink slot in the pink countertop with a gooseneck faucet, a small window with
  rod and tied-back curtains over the sink, an upper cabinet next to the fridge, a dish rack with plates,
  two canisters, a two-tier wall shelf with jars and stacked bowls, and a small mat in front of the sink.
  right (x 146..161): an end cabinet beside the oven with a kettle on it and a rail with two hanging mugs.
Wall stripes, baseboard, floor and drop shadows use the same colours and rules as the original.
    python3 tools/remake/kitchen_03/paint_kitchen_03.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/kitchen_03.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_03.png')

W, H = 162, 96
OX = 51


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


TRIM = hx('dfaa24')
WL, WD = hx('f6fcf8'), hx('dcdacb')          # wall stripes
WL_SH, WD_SH = hx('f1faf4'), hx('c9c6af')    # same stripes in shadow
BASE = hx('6c7181')                          # baseboard, also used as steel outline
FL, FL_SH = hx('9dd3d8'), hx('7da8ac')
B = hx('a86a30')                             # wood outline
WOOD, WOOD_DK = hx('c47c38'), hx('9c632c')
P, PH, PS, PQ = hx('ffbf84'), hx('ffcea1'), hx('cc9869'), hx('e4a665')
PINK = hx('f2b8d2')
RED = hx('a5304a')
ROSE, ROSE2, ROSE_DK = hx('bb8f90'), hx('af6465'), hx('894e4f')
MINT, MINT_HI = hx('96ffd5'), hx('dafff0')
GLASS = (0, 0, 0, 0)
GLINT = (255, 255, 255, 25)

SHADE = {WL: WL_SH, WD: WD_SH, FL: FL_SH}


def wall(y):
    if y < 2:
        return TRIM
    if y == 56:
        return WL
    if y == 57:
        return BASE
    if y >= 58:
        return FL
    return WL if (y - 2) % 4 < 2 else WD


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def rect(px, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(px, x, y, c)


def box(px, x0, y0, x1, y1, fill, line=B):
    rect(px, x0, y0, x1, y1, line)
    if x1 - x0 > 1 and y1 - y0 > 1:
        rect(px, x0 + 1, y0 + 1, x1 - 1, y1 - 1, fill)


def shade(px, x, y):
    if 0 <= x < W and 0 <= y < H and px[x, y] in SHADE:
        px[x, y] = SHADE[px[x, y]]


def sprite(px, x0, y0, rows, cmap):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                put(px, x0 + i, y0 + j, cmap[ch])


def base_cabinets(px, x0, x1):
    """Countertop + carcass outline in the original's style (rows 41..60, top rows 42-43 pink)."""
    rect(px, x0, 41, x1, 41, B)
    rect(px, x0, 42, x1, 43, PINK)
    rect(px, x0, 44, x1, 44, B)
    rect(px, x0, 45, x1, 59, P)
    rect(px, x0, 60, x1, 60, B)
    for y in range(41, 61):
        put(px, x0, y, B)
        put(px, x1, y, B)
    for x in range(x0 + 1, x1 + 1):
        shade(px, x, 61)


def drawer(px, x0, x1, y0, y1):
    """Drawer front: outline box, highlight top row, short handle centred."""
    box(px, x0, y0, x1, y1, P)
    rect(px, x0 + 1, y0 + 1, x1 - 1, y0 + 1, PH)
    cx = (x0 + x1) // 2
    hy = (y0 + y1 + 1) // 2
    rect(px, cx - 2, hy, cx + 2, hy, B)
    rect(px, cx - 2, hy + 1, cx + 2, hy + 1, PS)


def door(px, x0, x1, y0, y1, knob_x, knob_y=None):
    box(px, x0, y0, x1, y1, P)
    rect(px, x0 + 1, y0 + 1, x1 - 1, y0 + 1, PH)
    rect(px, x0 + 2, y0 + 3, x0 + 2, y1 - 2, PQ)   # inset panel edge
    rect(px, x0 + 2, y1 - 2, x1 - 2, y1 - 2, PQ)
    ky = y0 + 4 if knob_y is None else knob_y
    rect(px, knob_x, ky, knob_x, ky + 1, B)


def paint():
    o = Image.open(ORIG).convert('RGBA')
    assert o.size == (96, 96)
    for y in range(0, 62):
        assert o.getpixel((0, y)) == wall(y), y
    im = Image.new('RGBA', (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            px[x, y] = wall(y)
    im.paste(o, (OX, 0))

    # ---------------- left: window with curtains over the sink ----------------
    wx0, wx1, wy0, wy1 = 14, 36, 10, 30
    box(px, wx0, wy0, wx1, wy1, GLASS)
    mx = (wx0 + wx1) // 2          # 25
    rect(px, mx - 1, wy0 + 1, mx + 1, wy1 - 1, B)
    rect(px, mx, wy0 + 1, mx, wy1 - 1, PINK)
    rect(px, wx0 + 1, 19, wx1 - 1, 21, B)
    rect(px, wx0 + 1, 20, wx1 - 1, 20, PINK)
    put(px, mx, 20, PINK)
    for x, y in ((16, 17), (17, 16), (18, 15), (19, 14), (16, 28), (17, 27), (18, 26),
                 (28, 17), (29, 16), (30, 15), (31, 14), (32, 13), (29, 28), (30, 27), (31, 26), (32, 25)):
        put(px, x, y, GLINT)
    # sill
    rect(px, wx0 - 2, 31, wx1 + 2, 31, B)
    rect(px, wx0 - 1, 32, wx1 + 1, 32, PH)
    rect(px, wx0 - 2, 33, wx1 + 2, 33, B)
    put(px, wx0 - 2, 32, B)
    put(px, wx1 + 2, 32, B)
    for x in range(wx0 - 1, wx1 + 4):
        shade(px, x, 34)
    for y in range(wy0 + 1, 34):
        shade(px, wx1 + 3, y)
    # rod with finials
    rect(px, wx0 - 4, 8, wx1 + 4, 8, B)
    rect(px, wx0 - 5, 7, wx0 - 4, 9, PQ)
    rect(px, wx1 + 4, 7, wx1 + 5, 9, PQ)
    put(px, wx0 - 5, 9, B)
    put(px, wx1 + 5, 9, B)
    # curtains: gathered at the rod, tied back at y 21, flaring below
    left = [(10, 18), (10, 18), (10, 17), (10, 17), (10, 16), (10, 16), (10, 15), (10, 15), (10, 14),
            (10, 14), (10, 13), (11, 13), (11, 13), (11, 14), (10, 14), (10, 15), (10, 15), (10, 16),
            (10, 16), (10, 17), (10, 17)]
    for j, (a, b) in enumerate(left):
        y = 9 + j
        for x in range(a, b + 1):
            put(px, x, y, PINK)
        put(px, a, y, ROSE)
        put(px, b, y, ROSE)
        for fx in range(a + 2, b, 3):
            put(px, fx, y, ROSE if y not in (20, 21) else PINK)
        mirror_a, mirror_b = wx0 + wx1 - b, wx0 + wx1 - a
        for x in range(mirror_a, mirror_b + 1):
            put(px, x, y, PINK)
        put(px, mirror_a, y, ROSE)
        put(px, mirror_b, y, ROSE)
        for fx in range(mirror_b - 2, mirror_a, -3):
            put(px, fx, y, ROSE if y not in (20, 21) else PINK)
    # tie-backs
    rect(px, 10, 20, 13, 20, ROSE2)
    rect(px, 37, 20, 40, 20, ROSE2)
    # bottom hems
    rect(px, 10, 29, 17, 29, ROSE)
    rect(px, 33, 29, 40, 29, ROSE)

    # ---------------- left: base cabinet run (butts against the fridge) ----------------
    cx0, cx1 = 2, 54
    base_cabinets(px, cx0, cx1)
    # unit A: drawer stack
    ax0, ax1 = 2, 16
    drawer(px, ax0, ax1, 44, 49)
    drawer(px, ax0, ax1, 49, 54)
    drawer(px, ax0, ax1, 54, 60)
    # unit B: sink base, false front + double doors
    bx0, bx1 = 16, 34
    box(px, bx0, 44, bx1, 48, P)
    rect(px, bx0 + 1, 45, bx1 - 1, 45, PH)
    rect(px, bx0 + 2, 47, bx1 - 2, 47, PS)
    door(px, bx0, 25, 48, 60, 23)
    door(px, 25, bx1, 48, 60, 27)
    # unit C: drawer over door
    kx0, kx1 = 34, 54
    drawer(px, kx0, kx1, 44, 48)
    door(px, kx0, kx1, 48, 60, kx1 - 3)
    # sink slot in the countertop
    rect(px, 18, 42, 32, 42, BASE)
    rect(px, 19, 43, 31, 43, FL_SH)
    put(px, 18, 43, BASE)
    put(px, 32, 43, BASE)
    rect(px, 20, 43, 22, 43, FL)
    # faucet (gooseneck), base on the back edge of the counter
    sprite(px, 22, 34, [
        "  kkkk  ",
        " kwwwwk ",
        " kwkkwk ",
        " kwk kwk",
        " kwk kkk",
        " kwk    ",
        " kwk    ",
        "kkwwk   ",
    ], {'k': BASE, 'w': WL})
    # canisters on the counter
    sprite(px, 4, 33, [
        "     kk  ",
        " kk kRRk ",
        "kRRkkkkkk",
        "kkkkkqqqk",
        "kPPkkqqqk",
        "kPPkkPPPk",
        "kHPkkHPPk",
        "kPPkkPPPk",
    ], {'k': B, 'R': ROSE2, 'P': P, 'H': PH, 'q': PQ})
    # dish rack with plates
    # plates stand on edge (rounded tops), wire rack in front of their lower halves
    sprite(px, 40, 31, [
        "  m   m   m ",
        " mwm mwm mwm",
        "mwwmmwwmmwwm",
        "mwsmmwsmmwsm",
        "mwsmmwsmmwsm",
        "mwsmmwsmmwsm",
        "kkkkkkkkkkkk",
        "k k k k k kk",
        "kkkkkkkkkkkk",
        "k          k",
    ], {'k': BASE, 'w': WL, 's': WD, 'm': FL_SH})
    for y in range(32, 40):
        shade(px, 52, y)

    # ---------------- left: upper cabinet beside the fridge ----------------
    ux0, ux1, uy0, uy1 = 43, 54, 4, 27
    # crown: one pixel proud of the carcass
    rect(px, ux0 - 1, uy0, ux1, uy0, B)
    rect(px, ux0, uy0 + 1, ux1 - 1, uy0 + 1, PH)
    rect(px, ux0 - 1, uy0 + 2, ux1, uy0 + 2, B)
    put(px, ux0 - 1, uy0 + 1, B)
    box(px, ux0, uy0 + 2, ux1, uy1, P)
    door(px, ux0 + 1, ux1 - 1, uy0 + 3, uy1 - 2, ux0 + 3, uy1 - 7)
    rect(px, ux0 + 1, uy1 - 1, ux1 - 1, uy1 - 1, PS)
    for x in range(ux0 + 1, ux1 + 1):
        shade(px, x, uy1 + 1)
        if x % 2:
            shade(px, x, uy1 + 2)

    # ---------------- left: two-tier wall shelf ----------------
    sx0, sx1 = 1, 10
    for sy in (18, 28):
        rect(px, sx0, sy, sx1, sy, P)
        rect(px, sx0, sy + 1, sx1, sy + 1, B)
        put(px, sx0 + 1, sy + 2, B)
        put(px, sx1 - 1, sy + 2, B)
        for x in range(sx0 + 1, sx1 + 2):
            shade(px, x, sy + 2)
    # jars (top tier)
    sprite(px, 1, 11, [
        " RR      ",
        "kkkk  qq ",
        "kmmk kkkk",
        "kMmk kRRk",
        "kmmk kRRk",
        "kmmk kRRk",
        "kkkk kkkk",
    ], {'k': BASE, 'R': RED, 'q': PQ, 'm': MINT, 'M': MINT_HI})
    # bowls + mug (bottom tier)
    sprite(px, 1, 23, [
        "  kkkkk  ",
        " kPPPPPk ",
        "  kkkkk  ",
        " kHPPPk  ",
        "  kkkk   ",
    ], {'k': B, 'P': P, 'H': PH})
    sprite(px, 7, 24, [
        "kkk ",
        "kWkk",
        "kWkk",
        "kkk ",
    ], {'k': BASE, 'W': WL})

    # mat in front of the sink
    # mat on the floor in front of the sink, trapezoid for the floor perspective
    mat = [(17, 33), (16, 34), (16, 34), (15, 35), (15, 35), (14, 36)]
    for j, (a, b) in enumerate(mat):
        y = 64 + j
        for x in range(a, b + 1):
            put(px, x, y, ROSE2 if j in (1, 4) else ROSE)
        put(px, a, y, ROSE_DK)
        put(px, b, y, ROSE_DK)
    rect(px, 15, 70, 35, 70, ROSE_DK)
    for x in range(14, 37, 2):
        put(px, x, 71, ROSE)        # fringe
    for x in range(15, 37, 2):
        shade(px, x, 71)

    # ---------------- right: end cabinet beside the oven ----------------
    rx0, rx1 = 146, 160
    rect(px, rx0 + 1, 41, rx1, 41, B)
    rect(px, rx0 + 1, 42, rx1 - 1, 43, PINK)
    rect(px, rx0 + 1, 44, rx1, 44, B)
    for y in range(41, 61):
        put(px, rx1, y, B)
    drawer(px, rx0, rx1, 44, 48)
    door(px, rx0, rx1, 48, 60, rx0 + 3)
    for x in range(rx0 + 1, rx1 + 1):
        shade(px, x, 61)
    shade(px, 161, 61)
    for y in range(41, 61):
        shade(px, 161, y)
    # kettle
    sprite(px, 149, 32, [
        "   kk    ",
        "  kkkk   ",
        " kPPPPk  ",
        " kHPPPkk ",
        "kHPPPPPkk",
        "kHPPPPPk ",
        "kPPPPPPk ",
        "kqqqqqqk ",
        " kkkkkk  ",
    ], {'k': B, 'P': PINK, 'H': WL, 'q': ROSE})
    # mug rail with two mugs
    rect(px, 148, 23, 159, 23, B)
    put(px, 148, 22, B)
    put(px, 159, 22, B)
    for x in range(149, 161):
        shade(px, x, 24)
    for mx0, body in ((150, WL), (155, PINK)):
        sprite(px, mx0, 24, [
            " k  ",
            "kkkk",
            "kbbkk",
            "kbbk k",
            "kbbkk",
            "kkkk",
        ], {'k': BASE if body == WL else ROSE2, 'b': body})

    im.save(OUT)
    return im


if __name__ == '__main__':
    out = paint()
    print(out.size, out.mode)
