"""One-off remake of house/05.png (futura) as a composed 162x96 room.

The room: the dark side wall with the door at the far left (lens strip), a neon globe floor lamp in the
back corner, a floor-to-ceiling window onto a synthwave sunset (blue sun, gridded hills) in the middle of the
play area with the sofa and rug in front of it, a small side table left of the sofa (clock) and a low
cabinet at the right wall (radio on top, router in its open niche). The furnishable variant is the same room
without sofa, lamp, table and cabinet; the rug stays, as in the original pair. Sofa, rug and door are pixel
regions moved from the 96x96 original; everything else is drawn here from the original's palette.

python3 tools/remake/05/remake.py
"""
import math
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/05.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-05.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/05.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/05.png')

W, H = 162, 96
HORIZON = 57  # wall/floor line, as in the original
WIN_L, WIN_R = 82, 124
DX = 63  # sofa and rug shift


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


INK = hx('040059')
INK2 = hx('11005c')
SIDE = hx('4f23ff')
WALL = hx('3300ff')
GRID = hx('1d0091')
SKY = hx('ee32ff')
OUT_L = hx('3b008e')
LILAC = hx('be7bff')
LILAC_HI = hx('cc99ff')
PURPLE = hx('8e48e1')
BLUE_D = hx('637dc6')
BLUE = hx('89a9ff')
BLUE_HI = hx('a4bcff')
LEG = hx('f3e9ff')
LEG2 = hx('e8c5ff')
SUN = hx('338dff')
SHADOW = hx('451cce')
PINK = hx('c22dff')


def build():
    o = Image.open(ORIG).convert('RGBA').load()
    of = Image.open(ORIG_F).convert('RGBA').load()
    floor = [of[95, y] for y in range(H)]
    im = Image.new('RGBA', (W, H))
    px = im.load()

    for y in range(H):
        for x in range(W):
            px[x, y] = WALL if y < HORIZON else INK if y == HORIZON else floor[y]

    # side wall with door (and its floor wedge) from the original, x 0..13
    for y in range(H):
        for x in range(14):
            c = of[x, y]
            if y < HORIZON or c[:3] in (INK[:3], INK2[:3], (0x0f, 0x00, 0x52)):
                px[x, y] = c
    # back-wall/side-wall corner line
    for y in range(HORIZON):
        px[14, y] = GRID

    window(px, of)
    rug = rug_pixels(of, floor)
    for (x, y), c in rug.items():
        px[x, y] = c
    furn = im.copy()

    # sofa and its shadow: everything the furnished original adds over the empty one
    for y in range(38, 67):
        for x in range(7, 80):
            c = o[x, y]
            if c == of[x, y]:
                continue
            if y < 62 and c[1] < 0x40 and c != OUT_L:
                continue  # sky, sun and hill pixels the empty original shows differently
            px[x + DX, y] = c
    # sofa shadow rows over the rug come from the furnished original too
    floor_lamp(px)
    side_table(px)
    cabinet(px)
    return im, furn


def window(px, of):
    R = 10
    sky = [of[40, y] for y in range(12)]
    for y in range(HORIZON):
        cut = 0
        if y < R:
            cut = int(round(R - math.sqrt(R * R - (R - y - 0.5) ** 2)))
        for x in range(WIN_L + cut, WIN_R - cut + 1):
            px[x, y] = sky[y] if y < 12 else SKY
    # sun
    cx, cy, r = (WIN_L + WIN_R) / 2, 40, 14.5
    for y in range(HORIZON):
        for x in range(WIN_L, WIN_R + 1):
            if px[x, y] != WALL and math.hypot(x - cx, y - cy) <= r:
                px[x, y] = SUN
    # ink reveal round the opening (like the original's window edge)
    edge = [(x, y) for y in range(HORIZON) for x in range(WIN_L - 1, WIN_R + 2)
            if px[x, y] == WALL and any(0 <= nx < W and px[nx, ny] not in (WALL, GRID) and px[nx, ny] != INK
                                        for nx, ny in ((x - 1, y), (x + 1, y), (x, y + 1)) if ny < HORIZON)]
    for x, y in edge:
        px[x, y] = INK
    # hills: two ridges meeting in a valley under the sun, gridded like the original
    cx = (WIN_L + WIN_R) // 2
    pts = [(WIN_L, 43), (WIN_L + 4, 45), (WIN_L + 8, 47), (WIN_L + 12, 49), (cx - 6, 51), (cx + 6, 51),
           (WIN_R - 12, 49), (WIN_R - 8, 47), (WIN_R - 4, 45), (WIN_R, 43)]
    prof = {}
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for x in range(x0, x1 + 1):
            prof[x] = round(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    for x in range(WIN_L, WIN_R + 1):
        for y in range(prof[x], HORIZON):
            px[x, y] = WALL
        px[x, prof[x]] = GRID
        if x > WIN_L and prof[x - 1] < prof[x] - 1:
            for y in range(prof[x - 1], prof[x]):
                px[x, y] = GRID
        if x < WIN_R and prof[x + 1] < prof[x] - 1:
            for y in range(prof[x + 1], prof[x]):
                px[x, y] = GRID
    for k in range(-6, 7):
        for y in range(43, HORIZON):
            x = round(cx + k * 7 * (1 + (y - 43) / 6))
            if WIN_L <= x <= WIN_R and y > prof[x]:
                px[x, y] = GRID
    for gy in (53, 55):
        for x in range(WIN_L, WIN_R + 1):
            if gy > prof[x]:
                px[x, gy] = GRID


def rug_pixels(of, floor):
    out = {}
    for y in range(58, H):
        for x in range(0, 96):
            c = of[x, y]
            if c == floor[y] or c[:3] in (INK[:3], INK2[:3], (0x0f, 0x00, 0x52)):
                continue
            if x < 14 and c[:3] not in ((0x40, 0x00, 0xff), (0x9c, 0x70, 0xff)):
                continue
            out[(x + DX, y)] = c
    return out


def floor_lamp(px):
    # neon globe lamp in the back-left corner (partly behind the lens)
    cx = 36
    for y in range(16, 61):
        px[cx - 1, y] = OUT_L
        px[cx, y] = LILAC_HI if y % 6 == 0 else LILAC
        px[cx + 1, y] = OUT_L
    gy = 11
    for y in range(gy - 7, gy + 8):
        for x in range(cx - 7, cx + 8):
            d = math.hypot(x - cx, y - gy)
            c = LEG if d <= 1.8 else LILAC_HI if d <= 3.4 else LILAC if d <= 5 else OUT_L if d <= 6.2 else None
            if c:
                px[x, y] = c
    for x in range(cx - 4, cx + 5):
        px[x, 60] = OUT_L if abs(x - cx) == 4 else PURPLE
        px[x, 61] = OUT_L
    for x in range(cx - 3, cx + 4):
        px[x, 62] = SHADOW


def side_table(px):
    # round-topped neon side table left of the sofa: the clock stands on it
    x0, x1, top = 51, 74, 46
    for x in range(x0, x1 + 1):
        px[x, top] = OUT_L
        px[x, top + 1] = LILAC_HI if x0 < x < x1 else OUT_L
        px[x, top + 2] = PURPLE if x0 < x < x1 else OUT_L
        px[x, top + 3] = OUT_L
    for y in range(top + 4, 61):
        for x in (61, 62, 63):
            px[x, y] = OUT_L if x != 62 else BLUE
    for x in range(57, 68):
        px[x, 61] = OUT_L
        px[x, 62] = SHADOW
    px[57, 60] = px[67, 60] = OUT_L
    for x in range(58, 67):
        px[x, 60] = BLUE_D if x not in (61, 62, 63) else px[x, 60]


def cabinet(px):
    # low two-tier cabinet against the right wall: radio on top, router in the open niche
    x0, x1, top, mid, bottom = 139, 161, 34, 51, 59
    for y in range(top, bottom + 1):
        for x in range(x0, x1 + 1):
            if y == top or x == x0 or (x == x1 and y > top):
                c = OUT_L
            elif y == top + 1:
                c = LILAC_HI
            elif y == top + 2:
                c = LILAC
            elif y == top + 3:
                c = OUT_L
            elif y < mid:
                c = GRID if x > x0 + 1 else OUT_L
            elif y == mid:
                c = OUT_L
            elif y == mid + 1:
                c = BLUE_HI
            elif y < bottom - 1:
                c = BLUE
            else:
                c = OUT_L
            px[x, y] = c
    for y in range(mid + 2, bottom - 1):
        px[148, y] = BLUE_D
    px[146, mid + 4] = px[150, mid + 4] = LEG
    for fx in (141, 157):
        px[fx, bottom + 1] = OUT_L
        px[fx + 1, bottom + 1] = LEG
        px[fx, bottom + 2] = OUT_L
        px[fx + 1, bottom + 2] = LEG2
    for x in range(x0 + 1, x1 + 1):
        if x not in (141, 142, 157, 158):
            px[x, bottom + 1] = SHADOW


if __name__ == '__main__':
    main, furn = build()
    main.save(OUT)
    furn.save(OUT_F)
    print('wrote', OUT, OUT_F)
