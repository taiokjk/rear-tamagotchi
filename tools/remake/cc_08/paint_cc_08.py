"""Hand-composed 162x96 mushroom house (house/cc_08.png) and its empty variant (furnishable/cc_08.png).

The original (96x96) is the inside of a mushroom stem: a domed brown wall whose grain lines converge to the top,
a round window with string lights, a toadstool sofa between a toadstool floor lamp and a potted mushroom plant,
plank floor curving up into the walls at both corners and a mossy oval rug.
The wide room repaints the wall grain as one wider dome (centre x 81) and lays the room out again:
  lens strip  x 0..64    toadstool lamp, sofa and round window with the string lights (moved 8 left)
  centre      x 66..120  round hobbit door (x 68..92) with the light switch right of it, the mushroom plant
  right       x 122..161 toadstool-knob dresser against the right corner (candle, figurines; router + radio on it)
Corner junctions come from the original; the rug is a wider oval with the original's moss texture.
Furnishable variant: wall, window, string lights, door and rug only.
    python3 tools/remake/cc_08/paint_cc_08.py
"""
import math
import os
import random
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_08.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_08.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_08.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_08.png')

W, H = 162, 96
CX = 81  # dome centre


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


WALL, GRAIN, GRAIN_LT = hx('844439'), hx('612722'), hx('70332d')
JUNC, JUNC2 = hx('401e1d'), hx('411e21')
PLANK, PLANK_LN = hx('924832'), hx('672b1c')
RUG_OUT, RUG_BAND, RUG = hx('553817'), hx('593e18'), hx('5e4618')
INK, RED, WHITE, PINK = hx('2e222f'), hx('ae2334'), hx('ffffff'), hx('d69199')
WOOD_LT, WOOD, WOOD_DK, WOOD_DD = hx('cd683d'), hx('9e4539'), hx('67341f'), hx('4f231d')
FR_OUT, FR, FR_IN = hx('50170c'), hx('752a17'), hx('401e1d')
GOLD, GLOW, GLOW_HI = hx('f3b046'), hx('f9b77a'), hx('f5c996')
SHADOW, CREAM = hx('33150e'), hx('f5c996')
CLEAR = (0, 0, 0, 0)
WALL_SET = {WALL, GRAIN, GRAIN_LT}
FLOOR_SET = {PLANK, PLANK_LN}


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def is_floor(of, x, y):
    """Floor or wall at (x, y) of the wide room; the two curved corners follow the original."""
    if y >= 70:
        return True
    if y < 58:
        return False
    if 26 <= x <= 145:
        return y >= 59
    sx = x if x < 26 else x - 66
    return of.getpixel((sx, y)) in FLOOR_SET


def wall(px):
    for y in range(H):
        for x in range(W):
            px[x, y] = WALL
    rng = random.Random(8)
    x0 = -4
    while x0 < W + 6:
        side = -1 if x0 < CX else 1
        bend = (CX - x0) * rng.uniform(0.12, 0.26)
        y = 72
        jog = 0
        while y >= 0:
            seg = rng.randint(5, 13)
            for yy in range(y, max(-1, y - seg), -1):
                t = max(0.0, (57 - yy) / 57.0)
                x = int(round(x0 + bend * t ** 1.4)) + jog
                put(px, x, yy, GRAIN)
                if side > 0 and yy % 7 not in (0, 1):
                    put(px, x + 1, yy, GRAIN_LT)
                elif side < 0 and yy % 9 == 3:
                    put(px, x, yy, GRAIN_LT)
            y -= seg + rng.choice((0, 0, 1, 3))
            jog = rng.choice((-1, 0, 0, 1)) if abs(x0 - CX) > 8 else 0
        x0 += rng.randint(8, 12)


def floor(px, of):
    vy = -157
    period = 6.0 / (59 - vy)
    for x in range(W):
        for y in range(58, H):
            if not is_floor(of, x, y):
                continue
            u0 = (x - 0.5 - CX) / (y - vy) / period
            u1 = (x + 0.5 - CX) / (y - vy) / period
            px[x, y] = PLANK_LN if math.floor(u0) != math.floor(u1) else PLANK
    for x in range(26, 146):
        px[x, 58] = JUNC
    # Corner junction lines (the floor curving up into the round walls) from the original.
    for x in list(range(0, 26)) + list(range(146, W)):
        sx = x if x < 26 else x - 66
        for y in range(58, 70):
            c = of.getpixel((sx, y))
            if c in (JUNC, JUNC2):
                px[x, y] = c


def rug(px, of):
    ecx, ecy, rx, ry = 81, 118, 112, 46
    for y in range(70, H):
        for x in range(W):
            def inside(a, b, dx=0, dy=0):
                return ((a - ecx) / (rx - dx)) ** 2 + ((b - ecy) / (ry - dy)) ** 2 <= 1
            if not inside(x, y):
                continue
            if not (inside(x - 1, y) and inside(x + 1, y) and inside(x, y - 1)):
                px[x, y] = RUG_OUT
            elif not inside(x, y, 7, 3):
                px[x, y] = RUG_BAND
            else:
                sx = 2 + ((x + 37 * (y // 8)) % 92)
                px[x, y] = of.getpixel((sx, 88 + y % 8))


def copy_mask(px, src, mask_fn, x0, x1, y0, y1, dx, dy):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if mask_fn(x, y):
                put(px, x + dx, y + dy, src.getpixel((x, y)))


def window_and_lights(px, of):
    """Round window (glass stays transparent) and string lights, moved 8 left; lights end at the window's right."""
    def m(x, y):
        c = of.getpixel((x, y))
        return y < 58 and x <= 66 and c not in WALL_SET
    copy_mask(px, of, m, 0, 66, 0, 57, -8, 0)


def door(px):
    X0, X1, AY, CY = 68, 92, 20, 32
    cx = (X0 + X1) / 2

    def inside(x, y, s):
        if y > 57:
            return False
        if y >= CY:
            return X0 + s <= x <= X1 - s
        return (x - cx) ** 2 + (y - CY) ** 2 <= (12.6 - s) ** 2

    for y in range(AY, 58):
        for x in range(X0, X1 + 1):
            if not inside(x, y, 0):
                continue
            if not inside(x, y, 1):
                c = FR_OUT
            elif not inside(x, y, 3):
                c = FR
            elif not inside(x, y, 4):
                c = FR_IN
            else:
                c = WOOD_DK if (x - X0 - 4) % 4 == 0 else WOOD
                if (x - X0 - 4) % 4 == 1 and c == WOOD:
                    c = hx('b55526') if y % 6 else WOOD
            px[x, y] = c
    for y in (36, 37, 50, 51):  # iron hinge straps
        for x in range(X0 + 4, X0 + 13):
            px[x, y] = INK if y in (36, 50) else hx('808080')
    # Round porthole with warm light.
    for y in range(22, 35):
        for x in range(73, 88):
            d = (x - 80) ** 2 + (y - 28) ** 2
            if d <= 4.6 ** 2:
                px[x, y] = INK
            if d <= 3.4 ** 2:
                px[x, y] = GLOW
    for x, y in ((78, 26), (79, 26), (78, 27)):
        px[x, y] = GLOW_HI
    for x in range(77, 84):
        put(px, x, 28, FR_IN)
    for y in range(25, 32):
        put(px, 80, y, FR_IN)
    # Knob.
    for x, y, c in ((86, 43, GOLD), (87, 43, GOLD), (86, 44, hx('eb922c')), (87, 44, INK)):
        px[x, y] = c
    # Threshold step.
    for x in range(X0 - 1, X1 + 2):
        px[x, 58] = FR_OUT
        px[x, 57] = FR if X0 <= x <= X1 else px[x, 57]
    for x in range(X0, X1 + 1):
        px[x, 59] = SHADOW


def mushroom(px, x, y, big=False):
    """Tiny toadstool, (x, y) = cap top-left."""
    rows = ['.ooo.', 'orwro', 'ooooo', '.scs.', '.scs.'] if big else ['.oo.', 'orwo', '.cs.']
    cm = {'o': INK, 'r': RED, 'w': WHITE, 'c': CREAM, 's': PINK}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cm:
                put(px, x + i, y + j, cm[ch])


def dresser(px):
    X0 = 122
    for x in range(X0, W):
        px[x, 45] = INK
        px[x, 46] = WOOD_LT
        px[x, 47] = WOOD_LT if x % 5 else WOOD
        px[x, 48] = WOOD
        px[x, 49] = INK
        for y in range(50, 66):
            px[x, y] = WOOD
        px[x, 66] = INK
    for y in range(45, 67):
        px[X0, y] = INK
    for y in range(50, 66):
        px[X0 + 1, y] = WOOD_LT
    for x in range(X0 + 2, W):
        px[x, 65] = WOOD_DK
        for y in (55, 60):
            px[x, y] = WOOD_DK
    for y in range(50, 65):
        px[141, y] = WOOD_DK
        px[142, y] = WOOD_LT
    for x in list(range(X0 + 2, 141)) + list(range(143, W)):
        for y in (50, 56, 61):
            if px[x, y] == WOOD:
                px[x, y] = hx('b55526')
    # Toadstool knobs.
    for kx in (130, 150):
        for ky in (52, 57, 62):
            for i, c in enumerate((INK, RED, WHITE, RED, INK)):
                put(px, kx - 2 + i, ky, c)
            put(px, kx - 1, ky - 1, INK)
            put(px, kx, ky - 1, RED)
            put(px, kx + 1, ky - 1, INK)
            put(px, kx, ky + 1, CREAM)
    for x in (X0 + 1, X0 + 2, 158, 159, 160):
        for y in (67, 68):
            put(px, x, y, WOOD_DD)
    for x in range(X0 + 1, W):
        if px[x, 67] != WOOD_DD:
            px[x, 67] = SHADOW
    # A candle in a brass dish and a little toadstool figurine on the free left end of the top.
    cx = 139
    for y in range(39, 45):
        put(px, cx, y, CREAM)
        put(px, cx + 1, y, PINK)
    put(px, cx, 38, GOLD)
    put(px, cx + 1, 37, GOLD)
    put(px, cx, 37, GLOW_HI)
    for x in range(cx - 2, cx + 4):
        put(px, x, 44 if cx - 2 < x < cx + 3 else 45, GOLD if cx - 2 < x < cx + 3 else INK)
    mushroom(px, 125, 41, big=True)
    mushroom(px, 131, 43)


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()
    wall(px)
    floor(px, of)
    rug(px, of)
    window_and_lights(px, of)
    door(px)
    if furnished:
        diff = lambda x, y: o.getpixel((x, y)) != of.getpixel((x, y))
        copy_mask(px, o, diff, 8, 72, 33, 66, -8, 0)  # toadstool lamp and sofa
        copy_mask(px, o, diff, 73, 92, 24, 66, 28, 4)  # mushroom plant
        dresser(px)
        mushroom(px, 96, 64)
        mushroom(px, 99, 66)
    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
