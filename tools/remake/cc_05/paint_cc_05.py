"""Hand-composed 162x96 arcade room (house/cc_05.png) and its empty variant (furnishable/cc_05.png).

The original square: lavender wallpaper (12x12 tile), side wall with a window (corner x 13), floor below the
horizon (y 57), three arcade cabinets behind a pink sofa, a claw machine at the right and a neon rug.
The wide room keeps side wall, cabinets and sofa where they were (mostly behind the lens strip, with a
"PLAY" neon sign above the first cabinet) and builds the rest: a fourth cabinet (re-coloured copy of the pink
one, standing on the floor), the claw machine moved to the middle, and a prize counter at the right wall
carrying the router and radio. A wider rug runs under all of it. Behind the claw machine hangs a space-invader
poster, visible in the empty variant. Furnishable variant: wall, window, neon sign and poster only.
    python3 tools/remake/cc_05/paint_cc_05.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_05.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_05.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_05.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_05.png')

W, H = 162, 96
HORIZON = 57


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


WALL = {hx('b683ec'), hx('1b4247'), hx('392682')}
FLOOR, CORNER = hx('7a3a9a'), hx('392682')
INK, BLACK = hx('2a202b'), hx('000000')
MINT, TEAL, MINT_LT = hx('71df96'), hx('28ada8'), hx('8bde8b')
GLASS, GLASS_HI, GLASS_LT = hx('43dde1'), hx('d2eef4'), hx('59d0e4')
PINK, NEON, MAGENTA, VIOLET = hx('ed6e79'), hx('ff6ad5'), hx('e200b3'), hx('5c11de')
CREAM, RUG_EDGE, NEON_G = hx('f1ffde'), hx('628ee5'), hx('05ffa1')
DARK = hx('2a1735')


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def sprite(px, x0, y0, rows, cmap):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                put(px, x0 + i, y0 + j, cmap[ch])


def copy_obj(px, o, x0, y0, x1, y1, dx, dy, recolor=None):
    """Copy an object from the original row by row, only between its first and last non-wall pixel."""
    for y in range(y0, y1 + 1):
        row = [o.getpixel((x, y)) for x in range(x0, x1 + 1)]
        idx = [i for i, c in enumerate(row) if c not in WALL]
        if not idx:
            continue
        for i in range(idx[0], idx[-1] + 1):
            c = row[i]
            put(px, x0 + i + dx, y + dy, (recolor or {}).get(c, c))


def base(px, of):
    for y in range(H):
        for x in range(W):
            if x < 14:
                px[x, y] = of.getpixel((x, y))  # side wall, window, corner, floor
            elif y < HORIZON:
                px[x, y] = of.getpixel((24 + x % 12, y))
            elif y == HORIZON:
                px[x, y] = CORNER
            else:
                px[x, y] = FLOOR


def neon_sign(px):
    """'PLAY' neon on a dark plate above the first cabinet (in the lens strip, scenery only)."""
    for y in range(3, 14):
        for x in range(14, 33):
            put(px, x, y, INK if y in (3, 13) or x in (14, 32) else DARK)
    font = {
        'P': ['##.', '#.#', '##.', '#..', '#..'],
        'L': ['#..', '#..', '#..', '#..', '###'],
        'A': ['.#.', '#.#', '###', '#.#', '#.#'],
        'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'],
    }
    for i, ch in enumerate('PLAY'):
        sprite(px, 16 + i * 4, 5, font[ch], {'#': NEON})
    for x in range(16, 31):
        put(px, x, 11, GLASS if x % 2 else GLASS_LT)


def poster(px):
    """Space-invader poster on the wall behind the claw machine."""
    X0, Y0, X1, Y1 = 105, 6, 122, 28
    for y in range(Y0, Y1 + 1):
        for x in range(X0, X1 + 1):
            edge = x in (X0, X1) or y in (Y0, Y1)
            put(px, x, y, INK if edge else (VIOLET if x in (X0 + 1, X1 - 1) or y in (Y0 + 1, Y1 - 1) else DARK))
    inv = ['..#.....#..', '...#...#...', '..#######..', '.##.###.##.',
           '###########', '#.#######.#', '#.#.....#.#', '...##.##...']
    sprite(px, X0 + 4, Y0 + 4, inv, {'#': NEON_G})
    for x in range(X0 + 4, X1 - 3):  # score line
        if x % 2 == 0:
            put(px, x, Y0 + 15, NEON)
    for x in range(X0 + 6, X1 - 5):
        put(px, x, Y0 + 18, PINK)


def rug(px, o):
    R0 = 128
    for y in range(66, H):
        xl = 15 - (y - 67)
        xr = R0 + (y - 67)
        for x in range(max(0, xl), min(W, xr + 1)):
            if y == 66:
                put(px, x, y, RUG_EDGE)
            elif x == xl or x == xr:
                put(px, x, y, RUG_EDGE)
            else:
                put(px, x, y, o.getpixel((40 + x % 8, y)))


def new_cabinet(px, o):
    """Copy of the pink cabinet (orig x 14..32, y 18..49) re-coloured cool, standing on the floor at x 78."""
    rec = {hx('fffefd'): hx('d2eef4'), hx('ffedff'): hx('bfcef9'), hx('e4f1d5'): hx('c1b1f2'),
           hx('8e9ab7'): hx('628ee5'), hx('c34584'): hx('28ada8'), hx('d13a7f'): hx('09979b'),
           hx('ae1357'): hx('09979b')}
    dx, dy = 64, 2
    copy_obj(px, o, 14, 18, 32, 49, dx, dy, rec)
    row = [rec.get(o.getpixel((x, 49)), o.getpixel((x, 49))) for x in range(14, 33)]
    for y in range(52, 60):
        for i, c in enumerate(row):
            put(px, 14 + dx + i, y, c)
    for x in range(14 + dx, 33 + dx):
        put(px, x, 60, INK)
    for x in range(15 + dx, 33 + dx):
        put(px, x, 61, DARK)
    # Little game graphics on the lit screen.
    for x, y in ((85, 28), (86, 28), (89, 30), (90, 30), (91, 30), (87, 32), (88, 32)):
        if px[x, y] == hx('628ee5'):
            px[x, y] = NEON if y != 30 else NEON_G


def claw_machine(px, o, dx):
    copy_obj(px, o, 72, 1, 95, 49, dx, 0)
    for y in range(50, 65):
        for x in range(76, 96):
            put(px, x + dx, y, o.getpixel((x, y)))
        if y <= 62:
            put(px, 72 + dx, y, BLACK)
            for x in range(73, 76):
                put(px, x + dx, y, MINT)
    put(px, 72 + dx, 63, BLACK)
    for x in range(73, 76):
        put(px, x + dx, 63, TEAL)
        put(px, x + dx, 64, BLACK)
    put(px, 72 + dx, 64, FLOOR)
    for x in range(73 + dx, 96 + dx):
        put(px, x, 65, DARK)


def counter(px):
    """Prize counter against the right wall: mint top, glass front with plush prizes."""
    X0, X1 = 127, 161
    TOP, SURF, FRONT, BOT = 48, 49, 51, 60
    for y in range(TOP, BOT + 1):
        for x in range(X0, X1 + 1):
            if y in (TOP, FRONT, BOT) or x == X0:
                c = BLACK
            elif y < FRONT:
                c = MINT_LT if y == SURF else MINT
            elif y == FRONT + 1 or x == X0 + 1:
                c = TEAL
            elif y == BOT - 1:
                c = MINT
            else:
                c = GLASS
                if (x - y) % 7 == 0 and y < BOT - 3:
                    c = GLASS_HI
            px[x, y] = c
    plush = ['.oo.', 'occo', 'occo', '.oo.']
    for x, y, c in ((131, 54, MAGENTA), (137, 55, NEON_G), (143, 54, NEON), (148, 55, PINK), (153, 54, VIOLET), (157, 55, MAGENTA)):
        sprite(px, x, y, plush, {'o': BLACK, 'c': c})
    for x in range(X0 + 1, X1 + 1):
        put(px, x, BOT + 1, DARK)


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()
    base(px, of)
    neon_sign(px)
    poster(px)
    if furnished:
        rug(px, o)
        # Original side wall, cabinets and sofa stay in place.
        for y in range(0, 67):
            for x in range(0, 76 if y >= 50 else 72):
                px[x, y] = o.getpixel((x, y))
        neon_sign(px)
        new_cabinet(px, o)
        claw_machine(px, o, 30)
        counter(px)
    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
