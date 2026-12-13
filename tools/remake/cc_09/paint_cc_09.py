"""Hand-composed 162x96 pumpkin patch (house/cc_09.png) and its empty variant (furnishable/cc_09.png).

The original square: a streaky sunset sky (horizon y 57), brown ground and a lava pool across the bottom, a big
jack-o'-lantern at the left and a dead tree with a small bow pumpkin in front of it at the right.
The wide scene is built fresh: sky, ground and lava rows are re-woven from each original row's own colour runs
(shuffled, not stretched), the pool gets a new continuous crust edge over the full width, and a rustic wooden
fence runs along the horizon. The dead tree with the bow pumpkin moves into the lens strip (scenery), the big
jack-o'-lantern stands in the middle of the play area and a hay bale (carrying the router and radio) against
the right edge; the wide fence post at the left of the play area holds the light switch. Bats and tiny pumpkins fill the edges.
Furnishable variant: sky, fence, bats, ground and lava only.
    python3 tools/remake/cc_09/paint_cc_09.py
"""
import math
import os
import random
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_09.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_09.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_09.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_09.png')

W, H = 162, 96
HORIZON = 57


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


INK = hx('483423')
WOOD_LT, WOOD, WOOD_MD, WOOD_DK = hx('eb8564'), hx('cf6640'), hx('ab4d2b'), hx('85391b')
HAY_LT, HAY, HAY_MD, HAY_DK = hx('f3b552'), hx('ec9636'), hx('dd722a'), hx('b0621f')
P_LT, P, P_DK = hx('ee7d3b'), hx('e56b2b'), hx('d55525')
STEM, STEM_DK = hx('5b9c7d'), hx('427a5f')
CRUST = [hx('341c0f'), hx('4f2e1c'), hx('563320')]
SHADOW = hx('5c3823')
BAT = hx('2d190f')


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def sprite(px, x0, y0, rows, cmap):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                put(px, x0 + i, y0 + j, cmap[ch])


def runs_of(img, y, keep=lambda c: True):
    out, x = [], 0
    while x < img.width:
        c = img.getpixel((x, y))
        n = 1
        while x + n < img.width and img.getpixel((x + n, y)) == c:
            n += 1
        if keep(c):
            out.append((c, n))
        x += n
    return out


def weave(rng, runs, width):
    row = []
    while len(row) < width:
        c, n = rng.choice(runs)
        row.extend([c] * n)
    return row[:width]


def is_lava(c):
    return c[0] >= 170


def pool_top(x):
    y = 78 + round(1.4 * math.sin(x / 9.0) + 0.9 * math.sin(x / 4.3 + 1.0))
    if x < 6:
        y += (6 - x) * 2
    if x > 155:
        y += (x - 155) * 2
    return y


def base(px, of):
    rng = random.Random(909)
    ground_runs = [r for y in range(66, 74) for r in runs_of(of, y)]
    lava_runs = {y: [r for yy in range(max(84, y - 3), min(96, y + 4)) for r in runs_of(of, yy, is_lava)] for y in range(H)}
    for y in range(H):
        if y <= 65:
            row = weave(rng, runs_of(of, y), W)
        else:
            row = weave(rng, ground_runs, W)
        for x in range(W):
            px[x, y] = row[x]
    # Lava pool with a ragged crust edge.
    for x in range(W):
        top = pool_top(x)
        crust = 2 + rng.randint(0, 2)
        for y in range(top - crust, H):
            if y < top:
                c = rng.choice(CRUST) if rng.random() > 0.15 else hx('bd3706')
            elif y < top + 2 and rng.random() < 0.45:
                c = rng.choice(CRUST)
            else:
                continue
            put(px, x, y, c)
    for y in range(min(pool_top(x) for x in range(W)), H):
        row = weave(rng, lava_runs[min(y + 8, 95)] or lava_runs[95], W)
        for x in range(W):
            if y >= pool_top(x) and not (y < pool_top(x) + 2 and px[x, y] in CRUST):
                px[x, y] = row[x]
    # A few cooled rocks drifting in the lava.
    for x0, y0 in ((30, 89), (118, 91), (74, 93)):
        sprite(px, x0, y0, ['.dd.', 'dddd'], {'d': CRUST[1]})


def fence(px):
    """Rustic fence on the horizon: two rails and pointed posts."""
    for y0 in (45, 51):
        for x in range(W):
            put(px, x, y0, INK)
            put(px, x, y0 + 1, WOOD if (x // 7) % 3 else WOOD_MD)
            put(px, x, y0 + 2, WOOD_DK)
            put(px, x, y0 + 3, INK)
    for x0, w in ((3, 5), (23, 5), (43, 5), (62, 9), (88, 5), (113, 5), (138, 5)):
        for y in range(39, 60):
            for i in range(w):
                x = x0 + i
                if y < 39 + w // 2:
                    d = abs(i - w // 2)
                    if d > y - 39:
                        continue
                    edge = d == y - 39
                else:
                    edge = i in (0, w - 1) or y == 59
                c = INK if edge else (WOOD_LT if i == 1 else WOOD_DK if i == w - 2 else WOOD)
                if not edge and i == w // 2 and y % 6 == 0:
                    c = WOOD_MD
                put(px, x, y, c)
        for i in range(-1, w + 1):
            put(px, x0 + i, 60, SHADOW)


def notice_board(px):
    """Barn-wood harvest notice board on two posts behind the fence; the room's wall objects hang on it."""
    X0, X1, Y0, Y1 = 59, 137, 0, 34
    for px0 in (72, 124):
        for y in range(Y1, HORIZON + 1):
            for i in range(4):
                put(px, px0 + i, y, INK if i in (0, 3) else (WOOD_MD if i == 1 else WOOD_DK))
        for i in range(-1, 5):
            put(px, px0 + i, HORIZON + 1, SHADOW)
    rng = random.Random(31)
    for y in range(Y0, Y1 + 1):
        for x in range(X0, X1 + 1):
            if y in (Y0, Y1) or x in (X0, X1):
                c = INK
            elif y in (Y0 + 1, Y1 - 1) or x in (X0 + 1, X1 - 1):
                c = WOOD_DK
            elif (y - 2) % 6 == 5:
                c = WOOD_DK  # plank seam
            else:
                band = (y - 2) // 6
                c = WOOD if band % 2 == 0 else WOOD_MD
                if (y - 2) % 6 == 0 and band % 2 == 0:
                    c = WOOD_LT
                if rng.random() < 0.06:
                    c = WOOD_MD if c != WOOD_MD else WOOD_DK  # grain
            px[x, y] = c
    for y in range(Y0 + 4, Y1 - 1, 6):  # nails
        for x in (X0 + 3, X1 - 3):
            put(px, x, y, INK)
    for x in range(X0 + 1, X1 + 1):
        put(px, x, Y1 + 1, SHADOW)


def bats(px):
    bat = ['b.....b', 'bb.b.bb', '.bbbbb.', '..b.b..']
    for x0, y0 in ((50, 8), (1, 24), (52, 33)):
        sprite(px, x0, y0, bat, {'b': BAT})


def tiny_pumpkin(px, x0, y0):
    rows = ['...s..', '.oooo.', 'olppdo', 'oppppo', '.oooo.']
    sprite(px, x0, y0, rows, {'s': STEM, 'o': INK, 'l': P_LT, 'p': P, 'd': P_DK})
    for i in range(1, 5):
        put(px, x0 + i, y0 + 5, SHADOW)


def hay_bale(px):
    X0, X1, TOP, FRONT, BOT = 136, 161, 45, 49, 64
    rng = random.Random(77)
    for y in range(TOP, BOT + 1):
        for x in range(X0, X1 + 1):
            if y in (TOP, BOT) or x == X0 or y == FRONT:
                c = INK
            elif y < FRONT:
                c = HAY_LT if rng.random() < 0.6 else HAY
            else:
                c = [HAY, HAY, HAY_MD, HAY_LT][(x * 3 + (y // 3) + rng.randint(0, 1)) % 4]
                if y >= BOT - 2 or x == X0 + 1:
                    c = HAY_DK if c != HAY_LT else HAY_MD
            px[x, y] = c
    for tx in (142, 155):  # twine
        for y in range(TOP + 1, BOT):
            if y != FRONT:
                px[tx, y] = WOOD_DK
    for x, y in ((X0 - 1, 56), (X0 - 1, 60), (140, BOT + 1), (152, BOT + 1)):
        put(px, x, y, HAY_MD)  # stray straws
    for x in range(X0, X1 + 2):
        put(px, x, BOT + 1, SHADOW)
        put(px, x + 1, BOT + 2, SHADOW)


def copy_masked(px, o, mask, box, dx, dy):
    x0, y0, x1, y1 = box
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if mask(x, y):
                put(px, x + dx, y + dy, o.getpixel((x, y)))


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    raw = {(x, y) for y in range(96) for x in range(96) if o.getpixel((x, y)) != of.getpixel((x, y))}

    def diff(x, y):
        if (x, y) in raw:
            return True
        n = sum((x + a, y + b) in raw for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        return n >= 3

    def pumpkin(x, y):
        return diff(x, y) and x <= 63 and y >= 28 and not (x >= 57 and y < 36)

    def tree(x, y):
        return diff(x, y) and not pumpkin(x, y) and x >= 56

    im = Image.new('RGBA', (W, H))
    px = im.load()
    base(px, of)
    notice_board(px)
    fence(px)
    bats(px)
    if furnished:
        copy_masked(px, o, tree, (56, 0, 95, 82), -48, 0)
        copy_masked(px, o, pumpkin, (0, 26, 66, 74), 70, 0)
        hay_bale(px)
        tiny_pumpkin(px, 1, 64)
        tiny_pumpkin(px, 53, 68)
        tiny_pumpkin(px, 131, 66)
    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
