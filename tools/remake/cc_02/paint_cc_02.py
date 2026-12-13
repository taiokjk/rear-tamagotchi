"""Hand-composed 162x96 seafloor room (house/cc_02.png) and its empty variant (furnishable/cc_02.png).

The original is an aquarium-like room: glass side wall (corner x 13), open water as the back wall with kelp,
a red coral and a jellyfish lamp, sand floor below the horizon (y 57), a long rock ledge as the sofa.
The wide room keeps the side wall, jellyfish, kelp, rock ledge and coral where they were (mostly behind the
lens strip), clears the bubbles/fish from where the wall objects hang, and builds the new right half from
scratch: fresh water and sand (same per-row colour mix as the original), purple tube sponges, a sunken
treasure chest (carries radio and router) with spilled coins, a second kelp bed (the original's right frond),
small fish, bubble trails, a conch and an urchin on the sand. Furnishable variant: no rock ledge, starfish,
chest or coins.
    python3 tools/remake/cc_02/paint_cc_02.py
"""
import os
import random
from collections import Counter
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_02.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_02.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_02.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_02.png')

W, H = 162, 96
HORIZON = 57


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


WATER = [hx('29e0ff'), hx('26d1f0'), hx('20c4e0')]
SAND = [hx('f5d993'), hx('f0cd8a'), hx('eabd7d'), hx('e9ba7b')]
LINE = hx('227390')
KELP = {hx(c) for c in ('64db78', '179b7c', '135f65', '1cabc4', '21b7d2')}
BUB_HI, BUB = hx('c3ffff'), hx('94eeff')
FISH, FISH_HI = hx('2889ac'), hx('24a2c3')
SH, SH2 = hx('7b6d4a'), hx('755d3e')
ROCK_HI, ROCK, ROCK_SH = hx('9cd1cd'), hx('7a9697'), hx('547287')
PINK, PINK_HI, PINK_DK = hx('f94b85'), hx('ffa2c1'), hx('a83257')
SP_HI, SP, SP_SH, SP_DK = hx('e574c2'), hx('d94dad'), hx('a83257'), hx('7d1725')


def near(c, pal, tol=10):
    return any(abs(c[0] - p[0]) + abs(c[1] - p[1]) + abs(c[2] - p[2]) <= tol for p in pal)


def row_mix(o, y, pal, x0=22, x1=96):
    cnt = Counter(o.getpixel((x, y)) for x in range(x0, x1) if o.getpixel((x, y)) in pal)
    tot = sum(cnt.values())
    return [(c, n / tot) for c, n in cnt.items()] if tot else [(pal[0], 1.0)]


def pick(rng, mix):
    r = rng.random()
    for c, p in mix:
        r -= p
        if r <= 0:
            return c
    return mix[-1][0]


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def sprite(px, x0, y0, rows, cmap):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                put(px, x0 + i, y0 + j, cmap[ch])


def paint(furnished):
    of = Image.open(ORIG_F).convert('RGBA')
    o = Image.open(ORIG if furnished else ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()
    rng = random.Random(202)

    # Fresh water wall and sand floor over the full width (same per-row colour mix as the original).
    water_mix = [row_mix(of, y, WATER) for y in range(HORIZON)]
    sand_mix = [row_mix(of, y, SAND, 20, 96) for y in range(H)]
    for y in range(H):
        x = 0
        while x < W:
            if y < HORIZON:
                c, run = pick(rng, water_mix[y]), rng.choice((1, 1, 2, 3))
            elif y == HORIZON:
                c, run = LINE, 1
            else:
                c, run = pick(rng, sand_mix[y]), rng.choice((1, 2, 2, 3))
            for i in range(run):
                if x + i < W:
                    px[x + i, y] = c
            x += run

    # The original square stays at x 0..95 (glass side wall, jellyfish lamp, kelp, coral, rock ledge).
    for y in range(H):
        for x in range(96):
            px[x, y] = o.getpixel((x, y))
    # ...minus the bubbles and fish where the calendar, clock and switch hang (kelp stays).
    for y in range(0, 37):
        for x in range(60, 96):
            c = px[x, y]
            if c not in KELP and not near(c, WATER):
                px[x, y] = pick(rng, water_mix[y])
    # The urchin moves from the lens strip to the sand on the right.
    urchin = [(x, y, o.getpixel((x, y))) for y in range(76, 90) for x in range(1, 16)
              if not near(o.getpixel((x, y)), SAND, 30)]
    for x, y, _ in urchin:
        px[x, y] = pick(rng, sand_mix[y])

    # Second kelp bed at the right edge: the original's right-hand frond (masked), stems grown down to the sand.
    DX = 90
    low = {}
    for y in range(17, 50):
        for x in range(55, 71):
            c = of.getpixel((x, y))
            if c in KELP and x + DX < W:
                px[x + DX, y] = c
                low[x + DX] = c
    for x, c in low.items():
        for y in range(50, HORIZON):
            px[x, y] = c
    # Small side frond hiding the bed's cut-off left edge.
    for y in range(36, HORIZON):
        w = 1 + (HORIZON - y) // 8
        for i in range(w):
            put(px, 141 + i + (HORIZON - y) // 6, y, hx('179b7c') if i else hx('135f65'))

    # Purple tube sponges between the coral and the chest.
    def tube(x0, top, w):
        for y in range(top, HORIZON + 1):
            for i in range(w):
                c = SP_HI if i == 1 else SP_SH if i == w - 2 else SP_DK if i in (0, w - 1) else SP
                put(px, x0 + i, y, c)
        for i in range(1, w - 1):
            put(px, x0 + i, top, SP_DK)
            put(px, x0 + i, top + 1, SP_SH if i > 1 else SP)
        put(px, x0, top, SP_DK)
        put(px, x0 + w - 1, top, SP_DK)
        for i in range(2, w - 2):
            put(px, x0 + i, top + 1, SP_DK)
    tube(97, 36, 6)
    tube(102, 42, 6)
    tube(94, 47, 5)
    # Sponge base shadow on the sand.
    for x in range(93, 109):
        put(px, x, HORIZON + 1, SH)

    # Fish school and bubble trails in the open water.
    small_fish = ['.hh..', 'hfff.', 'ffff.', 'hff..']
    for fx, fy in ((98, 24), (104, 28), (99, 31), (151, 19), (156, 22)):
        sprite(px, fx, fy, small_fish, {'f': FISH, 'h': FISH_HI})
    big_bubble = ['.Ob.', 'Obbb', 'bbbb', '.bb.']
    small_bubble = ['Ob', 'bb']
    for bx, by in ((108, 22), (110, 27), (109, 31), (130, 16), (131, 22), (156, 30), (150, 50), (74, 30)):
        sprite(px, bx, by, small_bubble if (bx + by) % 3 else big_bubble, {'O': BUB_HI, 'b': BUB})

    # Conch shell and the urchin on the sand at the right.
    conch = [
        '....dd....',
        '..ddpPd...',
        '.dppPPpd..',
        'dpPPpppPdd',
        'dppPpppppd',
        '.dpppdpPd.',
        '..ddd.dd..',
    ]
    sprite(px, 138, 84, conch, {'d': PINK_DK, 'p': PINK, 'P': PINK_HI})
    for x in range(139, 148):
        put(px, x, 91, SH)
    for x, y, c in urchin:
        put(px, x + 141, y - 4, c)

    if furnished:
        chest(px)
        coins(px)

    im.save(OUT if furnished else OUT_F)


WOOD_HI, WOOD, WOOD_SH, WOOD_DK = hx('b59d68'), hx('9a8457'), hx('7b6d4a'), hx('4e4330')
GOLD_HI, GOLD, GOLD_SH = hx('ffe68a'), hx('e8b84a'), hx('b98a2f')
MOSS, MOSS_DK = hx('64db78'), hx('179b7c')
X0, X1 = 110, 147
TOP, FRONT, BOTTOM = 45, 51, 69


def chest(px):
    """Sunken treasure chest on the sand, x 110..147: lid top face y 45..50, front 51..69, shadow below."""
    for y in range(TOP, BOTTOM + 1):
        for x in range(X0, X1 + 1):
            if y in (TOP, FRONT, BOTTOM) or x in (X0, X1):
                c = WOOD_DK
            elif y < FRONT:
                c = WOOD_HI if (y - TOP) % 3 == 1 else WOOD  # planks of the lid top
                if (x * 7 + y) % 23 == 0:
                    c = WOOD_SH
            elif y < FRONT + 5:
                c = WOOD_HI if y == FRONT + 1 else WOOD_SH if y == FRONT + 4 else WOOD  # lid front band
            elif y == FRONT + 5:
                c = WOOD_DK  # lid seam
            else:
                c = WOOD_SH if (y - FRONT - 6) % 4 == 3 else WOOD  # body planks
                if (y - FRONT - 6) % 4 == 0:
                    c = WOOD_HI
            px[x, y] = c
    # Gold corner bands and straps.
    for sx in (X0 + 1, X0 + 9, X1 - 10, X1 - 2):
        for y in range(TOP + 1, BOTTOM):
            if y == FRONT or y == FRONT + 5:
                continue
            px[sx, y] = GOLD_HI if y < FRONT else GOLD
            px[sx + 1, y] = GOLD_SH if y >= FRONT else GOLD
    # Lock plate.
    cx = (X0 + X1) // 2
    lock = ['dddddd', 'dGGGgd', 'dGddgd', 'dGGdgd', 'dggggd', '.dddd.']
    sprite(px, cx - 3, FRONT + 3, lock, {'d': WOOD_DK, 'G': GOLD_HI, 'g': GOLD_SH})
    # Moss and a little kelp growing on the weathered wood.
    for x, y in ((X0 + 3, BOTTOM - 1), (X0 + 4, BOTTOM - 1), (X0 + 4, BOTTOM - 2), (X0 + 5, BOTTOM - 1),
                 (X1 - 5, BOTTOM - 1), (X1 - 4, BOTTOM - 1), (X1 - 4, BOTTOM - 2), (X0 + 14, FRONT + 8),
                 (X0 + 15, FRONT + 8), (X1 - 1, FRONT + 2), (X1 - 1, FRONT + 3)):
        px[x, y] = MOSS
    for x, y in ((X0 + 3, BOTTOM - 2), (X1 - 3, BOTTOM - 1), (X0 + 15, FRONT + 9)):
        px[x, y] = MOSS_DK
    # Shadow on the sand, falling to the lower right like the rock ledge's.
    for y in (BOTTOM + 1, BOTTOM + 2):
        for x in range(X0 + (1 if y == BOTTOM + 1 else 3), X1 + 3):
            px[x, y] = SH if y == BOTTOM + 1 else SH2


def coins(px):
    """Gold coins spilled on the sand in front of the chest."""
    coin = ['.Gg.', 'GGgd', '.gd.']
    for x, y in ((116, 73), (121, 75), (126, 73), (131, 76), (124, 79), (136, 74)):
        sprite(px, x, y, coin, {'G': GOLD_HI, 'g': GOLD, 'd': GOLD_SH})


if __name__ == '__main__':
    paint(True)
    paint(False)
