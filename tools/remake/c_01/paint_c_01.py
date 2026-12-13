"""Hand-composed 162x96 rainbow-sky collage room (house/c_01.png) and its empty variant (furnishable/c_01.png).

The original is a brick side wall (corner at x 13, horizon at y 57) opening onto a sky mural with a rainbow
whose river winds across a cloud floor. The wide room keeps the original square at x 0..95 (brick wall,
rainbow and its river behind/near the lens strip), then continues the sky with the original's own clouds
moved into new places, a small hot-air balloon in rainbow colours, the river's last bend widened out of the
bottom edge, cloud reflections on the floor, and a low brick wall (same bricks as the side wall) on the right
that carries the radio, router and a flower pot. The furnishable variant has no brick wall or pot.
    python3 tools/remake/c_01/paint_c_01.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/c_01.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/c_01.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/c_01.png')

W, H = 162, 96
HORIZON = 57


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


INK = hx('2e222f')
SKY, SKY_HI, CLOUD_LO, CLOUD = hx('e0fdff'), hx('e5ffff'), hx('9ee3eb'), hx('b0edf3')
FLOOR, FLOOR_HI, FLOOR_LINE, FLOOR_EDGE = hx('9ee3eb'), hx('c9fcff'), hx('7eb6bc'), hx('4f7276')
BRICK, BRICK_SH, BRICK_MID, BRICK_HI = hx('cd683d'), hx('a45331'), hx('b45733'), hx('d88361')
RED, ORANGE, YELLOW, GREEN, BLUE, CYAN, VIOLET = (hx(c) for c in ('e24751', 'e38762', 'e3ce62', 'a4d86d', '6dabd8', '6dc9d8', '898adf'))
CLOUD_SET = {SKY_HI, CLOUD_LO, CLOUD}


def shade(c, f):
    return (round(c[0] * f), round(c[1] * f), round(c[2] * f), 255)


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()

    # Plain sky wall and cloud floor, then the original square unchanged at the left.
    for y in range(H):
        for x in range(W):
            px[x, y] = SKY if y < HORIZON else FLOOR
    for x in range(W):
        px[x, HORIZON] = INK
        px[x, HORIZON + 1] = FLOOR_LINE
    for y in range(H):
        for x in range(96):
            px[x, y] = o.getpixel((x, y))

    # Sky: the original's clouds (masked, so only cloud pixels move) placed again further right.
    def cloud(sx0, sy0, sx1, sy1, dx, dy):
        for y in range(sy0, sy1):
            for x in range(sx0, sx1):
                c = o.getpixel((x, y))
                tx, ty = x + dx, y + dy
                if c in CLOUD_SET and 96 <= tx < W and 0 <= ty < HORIZON:
                    px[tx, ty] = c

    cloud(56, 0, 96, 8, 58, 0)      # top bank, continues the original's top-right clouds
    cloud(70, 9, 96, 21, 60, 30)    # puffy cloud low on the right, behind the brick wall's top
    cloud(56, 26, 96, 34, 46, -2)   # long thin wisp in the middle
    cloud(56, 38, 96, 47, 44, 5)    # low streaks near the horizon
    cloud(80, 0, 96, 6, 22, 10)

    # A small hot-air balloon in the rainbow's colours, drifting between the clock and the camera.
    BX, BY = 120, 3
    env = [
        '...ddddd...',
        '..dlluBBd..',
        '.dllluBBMd.',
        'dllluuBBMMd',
        'dllluuBBMMd',
        'dllluuBBMMd',
        '.dlluuBBMd.',
        '..dluuBBd..',
        '...dluBd...',
        '....ddd....',
        '....d.d....',
        '....d.d....',
        '...ddddd...',
        '...dbbbd...',
        '...ddddd...',
    ]
    cmap = {'d': INK, 'l': RED, 'u': ORANGE, 'B': YELLOW, 'M': GREEN, 'b': BRICK}
    for j, row in enumerate(env):
        for i, ch in enumerate(row):
            if ch in cmap:
                px[BX + i, BY + j] = cmap[ch]
    px[BX + 2, BY + 3] = hx('ee7f87')  # shine
    px[BX + 2, BY + 4] = hx('ee7f87')

    # The river's last bend: the red band and its pale rim leave the bottom edge to the right.
    for y, edge in ((90, 97), (91, 99), (92, 101), (93, 103), (94, 105), (95, 107)):
        for x in range(96, edge):
            px[x, y] = RED
        for x in range(edge, min(W, edge + 3)):
            px[x, y] = FLOOR_HI
    for y, x0, x1 in ((87, 96, 99), (88, 96, 100), (89, 96, 99)):
        for x in range(x0, x1):
            px[x, y] = FLOOR_HI

    # Cloud reflections drifting on the floor (soft pale lenses, like the river's rim).
    for cx, cy, rx in ((108, 66, 9), (140, 74, 12), (122, 84, 8), (150, 90, 7), (100, 76, 5)):
        for y in (cy - 1, cy, cy + 1):
            w = rx if y == cy else rx - 3
            for x in range(cx - w, cx + w + 1):
                if 0 <= x < W and px[x, y] == FLOOR:
                    px[x, y] = FLOOR_HI

    # Two birds over the river bend.
    for bx, by in ((98, 43), (107, 39)):
        for dx, dy in ((0, 0), (1, 1), (2, 1), (3, 0), (4, 1), (5, 1), (6, 0)):
            px[bx + dx, by + dy] = INK

    if furnished:
        brick_wall(px)
        flower_pot(px)
        pouf(px)

    im.save(OUT if furnished else OUT_F)


def brick_wall(px):
    """Low brick wall against the sky wall, x 118..161: top face 44..47, front face 48..63, shadow below."""
    X0, X1, TOP = 118, W - 1, 44
    FRONT = TOP + 4
    BOTTOM = 63
    # Top face (seen from slightly above): outlined, light.
    for x in range(X0, X1 + 1):
        px[x, TOP] = INK
        px[x, TOP + 1] = BRICK_HI
        px[x, TOP + 2] = BRICK
        px[x, TOP + 3] = BRICK
        px[x, FRONT] = INK
    for y in range(TOP, BOTTOM + 1):
        px[X0, y] = INK
    # Front face: courses of 5 rows (light top row, face, shaded bottom row) with dark mortar, joints staggered.
    y = FRONT + 1
    course = 0
    while y <= BOTTOM - 1:
        off = 0 if course % 2 == 0 else 6
        for r in range(4):
            yy = y + r
            if yy > BOTTOM - 1:
                break
            for x in range(X0 + 1, X1 + 1):
                k = (x - X0 - 1 + off) % 12
                if k == 0:
                    c = INK
                elif r == 0:
                    c = BRICK_HI if k > 1 else BRICK
                elif r == 3:
                    c = BRICK_SH
                else:
                    c = BRICK if (x * 5 + yy * 3) % 17 else BRICK_MID
                px[x, yy] = c
        if y + 4 <= BOTTOM - 1:
            for x in range(X0 + 1, X1 + 1):
                px[x, y + 4] = INK
        y += 5
        course += 1
    for x in range(X0, X1 + 1):
        px[x, BOTTOM] = INK
    # Left end in shade, and the wall's shadow on the cloud floor.
    for yy in range(FRONT + 1, BOTTOM):
        if px[X0 + 1, yy] != INK:
            px[X0 + 1, yy] = BRICK_SH
    for yy in (BOTTOM + 1, BOTTOM + 2):
        for x in range(X0 - (1 if yy == BOTTOM + 1 else 0), X1 + 1):
            px[x, yy] = FLOOR_LINE if yy == BOTTOM + 1 else shade(FLOOR, 0.9)


def flower_pot(px):
    """Terracotta pot with a rainbow-ish flower on the wall's right end (x 152..159)."""
    pot = [
        '..l.l...',
        '.lBlBl..',
        '..lMl...',
        '...M..M.',
        '...M.MM.',
        '.MMM.M..',
        '..MMM...',
        'dddddddd',
        'dbbbbbad',
        '.dbbbad.',
        '.dbbbad.',
        '..dddd..',
    ]
    cmap = {'d': INK, 'l': RED, 'B': YELLOW, 'M': hx('83ad57'), 'b': BRICK_HI, 'a': BRICK_SH}
    x0, y0 = 152, 44 - len(pot) + 2
    for j, row in enumerate(pot):
        for i, ch in enumerate(row):
            if ch in cmap:
                px[x0 + i, y0 + j] = cmap[ch]


def pouf(px):
    """Fluffy cloud pouf on the floor (x 126..149, y 72..86), outlined like the bricks, with a soft shadow."""
    rows = [
        '.......ddddd....ddd.....',
        '.....ddwwwwwd..dwwwd....',
        '...dddwwwwwwwddwwwwwd...',
        '..dwwwwwwwwwwwwwwwwwwd..',
        '.dwwwwwwwwwwwwwwwwwwwwd.',
        '.dwwwwwwwwwwwwwwwwwwwsd.',
        'dwwwwwwwwwwwwwwwwwwwwssd',
        'dswwwwwwwwwwwwwwwwwwsssd',
        'dsswwwwwwwwwwwwwwwwssssd',
        '.dsssswwwwwwwwwwssssssd.',
        '..dssssssssssssssssssd..',
        '...dddssssssssssssddd...',
        '......dddddddddddd......',
    ]
    x0, y0 = 126, 73
    for i in range(3, 22):
        px[x0 + i, y0 + len(rows)] = FLOOR_LINE
    cmap = {'d': INK, 'w': SKY_HI, 's': CLOUD}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                px[x0 + i, y0 + j] = cmap[ch]
    for x, y in ((x0 + 6, y0 + 3), (x0 + 7, y0 + 3), (x0 + 5, y0 + 4)):
        px[x, y] = (255, 255, 255, 255)


if __name__ == '__main__':
    paint(True)
    paint(False)
    print('wrote', OUT, OUT_F)
