"""Hand-composed 162x96 "silky retreat" room (house/ex_01.png) and its empty variant (furnishable/ex_01.png).

The bay window with its silky swagged curtains is the original's (same coordinates, x 0..95) and gets its right
curtain completed (mirrored about the window centre, x 96..102), so the whole window now stands on the left with
its left half behind the lens strip. The cushioned window bench is moved under the window's centre; the heart rug
stays. Right of the window the back wall (soft cloudy heart wallpaper, baseboard) is new: a long pastel dresser
with two rows of drawers stands against it, carrying the radio, camera and router; calendar, clock, thermometer,
weather and light switch hang on the wall above. Floor right of the rug is plain floor with a small round rug.
The furnishable variant is the same room without bench and dresser (window runs to the floor, as in the original pair).

Sibling variants (same room, different sky through the glass, e.g. ex_01_fs "silky (sky)"): the glass pixels are
copied from the chosen original, so pass the file name:
    python3 tools/remake/ex_01/paint_ex_01.py            # ex_01.png
    python3 tools/remake/ex_01/paint_ex_01.py ex_01_fs.png
Reads tools/widen/originals/NAME and furnishable-NAME, writes house/NAME and house/furnishable/NAME.
"""
import os
import random
import sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
NAME = sys.argv[1] if len(sys.argv) > 1 else 'ex_01.png'
ORIG = os.path.join(ROOT, 'tools/widen/originals', NAME)
ORIG_F = os.path.join(ROOT, 'tools/widen/originals', 'furnishable-' + NAME)
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house', NAME)
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable', NAME)

W, H = 162, 96
AXIS = 115          # window/curtains are symmetric about x = 57.5 (x <-> 115 - x)
WIN_R = 102         # right curtain's outer outline after completion
BASE = 57           # wall/floor outline row
BENCH_DX = 17       # bench centred under the window
DR = (109, 162)     # dresser x range
DR_TOP = 48         # low sideboard top surface (camera and router + radio stand on it)
DR_BOT = 62         # its bottom outline (front edge on the floor)


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


OL = hx('f9a090')       # outline
OL2 = hx('fbaea8')
ROSE = hx('f9beba')
BODY = hx('fcd5ce')
CREAM = hx('f6efe9')
SHADE = hx('e0bdb7')
SHADE2 = hx('dad4cf')
GREY = hx('d7cbcf')
FLOOR = hx('fff1f6')
FLOOR_HI = hx('ffe8ee')
RUG = hx('ffcad4')
RUG_EDGE = hx('cdc1c5')
WALL = hx('ffd8dc')
WALL_HI = hx('ffdbde')
WALL_LO = hx('ffd1d7')
HEART = hx('ffcad4')
HEART_HI = hx('ffdde0')


def wallpaper(px):
    rnd = random.Random(7)
    for y in range(BASE):
        for x in range(WIN_R + 1, W):
            px[x, y] = WALL
    # soft cloudy blotches like the side wall's
    for _ in range(26):
        cx, cy, r = rnd.randint(WIN_R, W), rnd.randint(0, 52), rnd.randint(3, 6)
        c = WALL_HI if rnd.random() < 0.5 else WALL_LO
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r - 2, cx + r + 3):
                if WIN_R < x < W and 0 <= y < BASE and ((x - cx) / 1.6) ** 2 + (y - cy) ** 2 <= r * r:
                    px[x, y] = c
    # small hearts on a staggered grid
    heart = ['.#.#.', '#####', '.###.', '..#..']
    for gy, y0 in enumerate(range(3, 50, 11)):
        for x0 in range(WIN_R + 4 + (6 if gy % 2 else 0), W - 4, 12):
            for dy, row in enumerate(heart):
                for dx, ch in enumerate(row):
                    if ch == '#':
                        px[x0 + dx, y0 + dy] = HEART if dy else HEART_HI
    # curtain's soft shadow on the wall, baseboard
    for y in range(BASE):
        px[WIN_R + 1, y] = SHADE
    for x in range(WIN_R + 1, W):
        px[x, 53] = OL
        px[x, 54] = CREAM
        px[x, 55] = BODY
        px[x, 56] = BODY
        px[x, BASE] = OL


def floor(px, src):
    for y in range(BASE + 1, H):
        for x in range(96, W):
            m = AXIS - x
            c = src.getpixel((m, y)) if m >= 14 else FLOOR
            px[x, y] = c if c[3] else FLOOR
    # small round rug at the front right
    cx, cy, rx, ry = 138, 80, 15, 6
    for y in range(cy - ry - 1, cy + ry + 2):
        for x in range(cx - rx - 1, cx + rx + 2):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1:
                px[x, y] = RUG if d < 0.55 or (x + y) % 2 else hx('ffd8dc')
                if d <= 0.18:
                    px[x, y] = hx('ffdbe0')
            elif d <= 1.25 and y > cy:
                px[x, y] = RUG_EDGE


def dresser(px):
    x0, x1 = DR
    t = DR_TOP
    B = DR_BOT
    for x in range(x0, min(x1 + 1, W)):
        px[x, t] = OL
        px[x, t + 1] = CREAM
        px[x, t + 2] = BODY
        px[x, t + 3] = OL
        for y in range(t + 4, B):
            px[x, y] = BODY
        px[x, B] = OL
    for y in range(t, B + 1):
        px[x0, y] = OL
        if x1 < W:
            px[x1, y] = OL
    # skirt shading under the top
    for x in range(x0 + 1, min(x1, W)):
        px[x, t + 4] = SHADE
    # two rows of drawers
    n = 3
    inner = x1 - x0 - 3
    w = (inner - (n - 1)) // n
    mid = (t + 5 + B - 2) // 2
    for y0, y1 in [(t + 5, mid), (mid + 1, B - 2)]:
        for i in range(n):
            d0 = x0 + 2 + i * (w + 1)
            d1 = d0 + w - 1 if i < n - 1 else x1 - 2
            for y in range(y0, y1 + 1):
                for x in range(d0, d1 + 1):
                    edge = y in (y0, y1) or x in (d0, d1)
                    px[x, y] = OL2 if edge else (CREAM if y == y0 + 1 else BODY)
            m = (d0 + d1) // 2
            ky = (y0 + y1) // 2
            px[m, ky] = OL
            px[m + 1, ky] = OL
            px[m, ky - 1] = ROSE
    # feet and shadow on the floor
    for fx in (x0 + 1, x0 + 2, x1 - 2, x1 - 1):
        if fx < W:
            px[fx, B + 1] = OL
            px[fx, B + 2] = OL
    for x in range(x0 + 3, x1 - 2):
        px[x, B + 1] = GREY
    for x in range(x0 + 1, min(x1 + 1, W)):
        if px[x, B + 3] == FLOOR:
            px[x, B + 3] = FLOOR_HI
    # bud vase with a rose on the free stretch of the top
    vx = 136
    for y in range(t - 5, t):
        px[vx, y] = OL
        px[vx + 3, y] = OL
        px[vx + 1, y] = CREAM
        px[vx + 2, y] = BODY
    px[vx + 1, t - 6] = px[vx + 2, t - 6] = OL
    for y in range(t - 10, t - 6):
        px[vx + 1, y] = hx('9fc8a0') if y > t - 9 else px[vx + 1, y]
    for (dx, dy) in [(0, -11), (1, -11), (2, -11), (0, -10), (2, -10), (1, -12)]:
        px[vx + dx, t + dy] = ROSE
    px[vx + 1, t - 10] = OL2
    px[vx - 1, t - 8] = px[vx + 2, t - 8] = hx('9fc8a0')


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()
    wallpaper(px)
    floor(px, of)
    # window, curtains, side wall: the empty original verbatim, right curtain completed by mirroring
    for y in range(H):
        for x in range(96):
            px[x, y] = of.getpixel((x, y))
    for y in range(BASE + 1):
        for x in range(96, WIN_R + 1):
            px[x, y] = of.getpixel((AXIS - x, y))
    if furnished:
        # bench: its rows from the furnished original, moved under the window's centre
        for y in range(51, 67):
            row = [x for x in range(0, 80) if o.getpixel((x, y)) == OL and y <= 61]
            lo, hi = (min(row), max(row)) if row else (99, -1)
            for x in range(0, 80):
                c = o.getpixel((x, y))
                if (lo <= x <= hi and x >= 5) or (c != of.getpixel((x, y)) and x >= 5):
                    px[x + BENCH_DX, y] = c
        dresser(px)
    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
    print('wrote', OUT, OUT_F)
