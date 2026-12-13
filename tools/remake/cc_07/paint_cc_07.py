"""Hand-composed 162x96 vintage-orange living room (house/cc_07.png) and its empty variant (furnishable/cc_07.png).

The original square: yellow brick wallpaper, a side wall with a door at x 0..9, a ceiling chandelier, a pink
glass-front cabinet, the three-portrait picture over a pink tufted sofa, a tall curtained French window with a
potted plant, plank floor and a mint flower rug. The wide room lays the back wall out again across the full
width (no stretching; brick, baseboard and planks are drawn with their own repeat / perspective):
  lens strip  x 10..53   the French window, now curtained on both sides, with the plant in front of it
  middle      x 52..122  the cabinet beside the window, the sofa with the picture centred over it,
                         the chandelier hanging over the sofa
  right       x 128..161 a new low pink sideboard (router and radio stand on it)
A wider rug is centred in the room. Furnishable variant: walls, window, picture, chandelier, floor and rug.
    python3 tools/remake/cc_07/paint_cc_07.py
"""
import os
import random
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_07.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_07.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_07.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_07.png')

W, H = 162, 96


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


OUTL = hx('c16821')
WALL = {hx('ffd759'), hx('ffe586')}
PLANK_LINE = hx('f6ab4c')
PLANKS = [hx(c) for c in ('ffcb5c', 'fcc390', 'ffcc5d', 'ffc5bb', 'ffcc5f', 'ffcc5e', 'fee079', 'ffc4ba', 'ffbf23', 'ffc5b8', 'fcc192', 'fcc090', 'f9bd69')]
RUG_EDGE, RUG = hx('67b66e'), hx('bff3bf')
WOOD, WOOD_HI, WOOD_D = hx('f5a101'), hx('ffbf23'), hx('e07921')
PINK, PINK_D, PINK_HI = hx('f8887d'), hx('f7907d'), hx('fdbdb0')


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def period(of, y, x0=10, x1=62):
    for p in range(2, 40):
        if all(of.getpixel((x, y)) == of.getpixel((x + p, y)) for x in range(x0, x1 - p)):
            return p
    return 11


def walls(px, of):
    # Ceiling + cornice rows are uniform right of the side wall; the brick wall repeats with its own period.
    for y in range(0, 10):
        c = of.getpixel((90, y)) if y < 7 else of.getpixel((70, y))
        for x in range(W):
            px[x, y] = c
    for y in range(10, 57):
        p = period(of, y)
        for x in range(W):
            px[x, y] = of.getpixel((10 + (x - 10) % p, y))
    for y in range(57, 60):
        for x in range(W):
            px[x, y] = of.getpixel((70, y))
    # Side wall with the door (and the back corner) as in the original.
    for y in range(0, 60):
        for x in range(0, 10):
            px[x, y] = of.getpixel((x, y))


def floor(px, of, rng):
    vp = 81
    lines = []
    d = -vp - 30
    while d < W:
        lines.append(d)
        d += 6 + (1 if rng.random() < 0.25 else 0)
    def xat(d, y):
        return vp + d * (1 + (y - 60) * 0.019)
    planks = []
    for i in range(len(lines) - 1):
        cut = rng.choice([None, None] + list(range(62, 95, 3)))
        planks.append((rng.choice(PLANKS), rng.choice(PLANKS), cut))
    for y in range(60, H):
        bounds = [round(xat(d, y)) for d in lines]
        for i in range(len(bounds) - 1):
            c0, c1, cut = planks[i]
            c = c1 if cut is not None and y > cut else c0
            for x in range(bounds[i], bounds[i + 1]):
                if 0 <= x < W:
                    px[x, y] = PLANK_LINE if (x == bounds[i] or y == cut) else c
    # Side wall's floor edge and door (orig x 0..9, rows 60..72) stay; stop at the first plank pixel.
    floor_cols = {of.getpixel((x, y)) for y in range(60, 73) for x in range(40, 60)}
    for y in range(60, 73):
        for x in range(0, 12):
            c = of.getpixel((x, y))
            if c in floor_cols:
                break
            px[x, y] = c


def rug(px, of):
    top, x0, x1 = 73, 22, 140
    for y in range(top, H):
        l = round(x0 - (y - top) * 0.7)
        r = round(x1 + (y - top) * 0.7)
        for x in range(max(0, l), min(W, r + 1)):
            if y == top or x == l or x == r:
                px[x, y] = RUG_EDGE
            else:
                # The original's flower print, laid as fabric (72 px repeat, shifted per row band).
                sx = 12 + (x - l + 13 * ((y - top) // 11)) % 72
                c = of.getpixel((sx, y))
                px[x, y] = c if c != RUG_EDGE else RUG


def window(px, of):
    """The original curtained French window (orig x 60..95) moved into the lens strip."""
    for y in range(10, 59):
        for sx in range(60, 96):
            c = of.getpixel((sx, y))
            if sx < 63 and c in WALL:
                continue
            if y >= 57 and sx < 74:
                continue
            if sx < 95:
                put(px, sx - 50, y, c)
        # right-hand curtain: the left one mirrored, over the window's far frame
        for sx in range(74, 59, -1):
            c = of.getpixel((sx, y))
            if sx < 63 and c in WALL:
                continue
            if y >= 57 and sx < 63:
                continue
            put(px, 45 + 74 - sx, y, c)


GLASS_LEAF = {hx('d1f4f6'), hx('cef1f4'), hx('67b66e'), hx('78cd64'), hx('92e172'), hx('f5a101'), hx('ffb436')}


def copy_diff(px, o, of, x0, y0, x1, y1, dx, dy=0, skip=()):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = o.getpixel((x, y))
            if c[3] < 255 or (c[:3] + (255,)) in skip:
                continue
            if c != of.getpixel((x, y)):
                put(px, x + dx, y + dy, c)


def copy_rect(px, src, x0, y0, x1, y1, dx, dy=0, skip=None):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = src.getpixel((x, y))
            if skip is None or not skip(x, y, c):
                put(px, x + dx, y + dy, c)


def sideboard(px):
    """Low pink sideboard with an orange wood top, two doors and a drawer, standing against the back wall."""
    X0, X1, TOP, BOT = 129, 161, 50, 62
    for y in range(TOP, BOT + 1):
        for x in range(X0, X1 + 1):
            if y == TOP or y == TOP + 3 or y == BOT or x == X0:
                c = OUTL
            elif y < TOP + 3:
                c = WOOD_HI if y == TOP + 1 else WOOD
            elif x == X0 + 1:
                c = PINK_HI
            else:
                c = PINK
            px[x, y] = c
    # top overhangs one pixel on the left
    put(px, X0 - 1, TOP, OUTL)
    put(px, X0 - 1, TOP + 1, OUTL)
    put(px, X0 - 1, TOP + 2, OUTL)
    put(px, X0 - 1, TOP + 3, OUTL)
    # drawer row and two doors
    for x in range(X0 + 2, X1):
        put(px, x, TOP + 6, OUTL)
    for y in range(TOP + 4, BOT):
        put(px, X0 + 17, y, OUTL)
    for x, y in ((X0 + 8, TOP + 5), (X0 + 25, TOP + 5), (X0 + 15, TOP + 9), (X0 + 19, TOP + 9)):
        put(px, x, y, OUTL)
        put(px, x + 1, y, OUTL)
    for y in range(TOP + 7, BOT - 1):
        for x in (X0 + 3, X0 + 15, X0 + 19, X1 - 2):
            put(px, x, y, PINK_D)
    for x in range(X0 + 3, X1 - 1):
        put(px, x, BOT - 1, PINK_D)
    # legs and floor shadow
    for x in (X0 + 1, X0 + 2, X1 - 1):
        put(px, x, BOT + 1, OUTL)
    for x in range(X0 + 3, X1 - 1):
        put(px, x, BOT + 1, WOOD_D)


def sprite(px, x0, y0, rows, cmap):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                put(px, x0 + i, y0 + j, cmap[ch])


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()
    rng = random.Random(7)
    walls(px, of)
    floor(px, of, rng)
    rug(px, of)
    window(px, of)
    # Chandelier (orig x 32..66, rows 0..9) hangs over the sofa.
    copy_rect(px, of, 32, 0, 66, 9, 50)
    # Picture with its hanger (orig x 35..59, rows 13..32), centred over the sofa.
    copy_rect(px, of, 35, 13, 59, 32, 49, skip=lambda x, y, c: c in WALL)
    if furnished:
        copy_diff(px, o, of, 81, 12, 95, 64, -50)                 # plant in front of the window
        copy_diff(px, o, of, 12, 16, 33, 64, 33)                  # cabinet beside the window
        copy_diff(px, o, of, 33, 35, 79, 64, 40, skip=GLASS_LEAF)  # sofa
        sideboard(px)
    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
    print('ok')
