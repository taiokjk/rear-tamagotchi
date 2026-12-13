"""Hand-composed 162x96 gothic kitchen (house/kitchen_cc_03.png).

The original (96x96) sits untouched at x 51..146 (the play area). Everything else is drawn here:
  wall     the original's back wall is a 16-px repeat: ceiling line, upper panels between pilasters
           (y 1..11), cornice (y 12..14), dark red dithered wallpaper (y 15..42), rail (y 43..45), lower
           panels (y 46..56) and the skirting grout (y 57..59). It is laid by that rule, phase-locked to the
           original so pilasters and panels line up across x 51 and x 146.
  floor    big bevelled flagstones in three bands with 45-degree double-groove seams; the original's seams
           are continued and the next seams placed one stone (44 px) further, staggered between bands.
  x 0..50  (lens strip) a black counter with red trim and claw feet against the wall, a cauldron basin
           with a wrought gooseneck tap, an iron candelabra, a wall shelf with potions and a skull, two bats
           hanging from the ceiling and a cobweb in the corner.
  x 147..161  wall continues to a pilaster cut by the edge, a candle sconce on the wallpaper, a small
           cobweb; the right-hand floor seam runs on to the edge.
    python3 tools/remake/kitchen_cc_03/paint_kitchen_cc_03.py
"""
import math
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/kitchen_cc_03.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_cc_03.png')

W, H, OX = 162, 96, 51


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


C = {
    '0': hx('000000'), '1': hx('0e090a'), '2': hx('221f0f'), '3': hx('3d0313'), '4': hx('590000'),
    '5': hx('221f20'), '6': hx('0d5800'), '7': hx('18460c'), '8': hx('500f14'), '9': hx('272627'),
    'a': hx('51091d'), 'b': hx('680909'), 'd': hx('37212a'), 'e': hx('3e1d27'), 'f': hx('2d2c2d'),
    'g': hx('3b273d'), 'h': hx('353436'), 'i': hx('7b1616'), 'j': hx('422c44'), 'k': hx('711d25'),
    'l': hx('3d3c3e'), 'm': hx('3e324f'), 'o': hx('871c1c'), 'q': hx('892420'), 'r': hx('5b3541'),
    't': hx('69444f'), 'u': hx('714c58'), 'v': hx('b5616a'), 'y': hx('be656f'),
    # a few additions the original lacks: candle flame, bone, violet potion, iron highlight
    'F': hx('ffe2b0'), 'G': hx('f08a4a'), 'B': hx('cbb9ad'), 'N': hx('8c7774'),
    'P': hx('5e3a7c'), 'Q': hx('8c62b0'), 'L': hx('56555a'),
}


def put(px, x, y, ch):
    if ch in '. ' or not (0 <= x < W and 0 <= y < H):
        return
    px[x, y] = C[ch]


def sprite(px, x0, y0, rows):
    w = len(rows[0])
    for dy, row in enumerate(rows):
        assert len(row) == w, (rows, row)
        for dx, ch in enumerate(row):
            put(px, x0 + dx, y0 + dy, ch)


# ---------------------------------------------------------------- wall

def wall_ch(x, y):
    p = (x - OX) % 16
    pil = 12 <= p <= 15
    if y == 0:
        return '1'
    if y <= 11:
        if p in (12, 15):
            return '1'
        if p in (13, 14):
            return 'g' if y <= 4 else ('j' if y <= 8 else 'm')
        if y == 2:
            return '1'
        if 5 <= y <= 10 and 2 <= p <= 9:
            return 'g'
        return 'd'
    if y == 12:
        return 'm' if pil else '1'
    if y == 13:
        return 'm' if pil else 'g'
    if y == 14:
        return '1'
    if y <= 42:
        if (y % 4 == 0 and x % 2 == 0) or (y % 4 == 1 and x % 2 == 1):
            return 'a'
        return '3'
    if y in (43, 45, 55):
        return '1'
    if y == 44:
        return 'g' if p <= 2 else 'j'
    if y <= 56:
        return 'g' if 47 <= y <= 52 and 2 <= p <= 9 else 'd'
    return {57: '0', 58: 'e', 59: '0'}[y]


# ---------------------------------------------------------------- floor

# (first row, last row, vertical bevel levels per row), levels 0 r / 1 t / 2 u
BANDS = [
    (60, 73, [0, 0, 1, 1, 2, 2, 2, 2, 2, 2, 1, 1, 0, 0]),
    (79, 88, [0, 0, 1, 1, 2, 2, 2, 1, 0, 0]),
    (90, 92, [1, 0, 0]),
]
GROUT = {74: '0', 75: 'e', 76: '0', 77: 'e', 78: '0', 89: '0', 93: '0', 94: 'e', 95: '0'}
# Seam left edges per row, L(y) = c - y (left of the vanishing point) or c + y (right of it); rows in which
# each set is drawn. Left constants continue the original's seams (114, 141) and add one stone (44 px) further.
SEAMS = [
    (range(58, 74), [114 - 44, 114], [79]),
    (range(78, 89), [141 - 88, 141 - 44, 141], [52]),
    (range(89, 95), [141 - 88, 141 - 44, 141], [52]),
]
SEAM_PAT = '0e0e0'
LEVEL = 'rtu'


def seam_edges(y):
    for rows, lefts, rights in SEAMS:
        if y in rows:
            return [c - y for c in lefts] + [c + y for c in rights]
    return []


def floor_ch(x, y):
    for L in seam_edges(y):
        if L <= x <= L + 4:
            return SEAM_PAT[x - L]
    if y in GROUT:
        return GROUT[y]
    for y0, y1, lv in BANDS:
        if y0 <= y <= y1:
            v = lv[y - y0]
            dh = min([abs(x - (L + 5)) if x > L + 4 else L - 1 - x for L in seam_edges(y)] + [99])
            h = 0 if dh <= 2 else (1 if dh == 3 else 2)
            return LEVEL[min(v, h)]
    raise ValueError((x, y))


def base(px):
    for y in range(H):
        for x in list(range(0, OX)) + list(range(OX + 96, W)):
            put(px, x, y, wall_ch(x, y) if y < 60 else floor_ch(x, y))
        # grout rows 58/59 carry the first seams
        if y in (58, 59):
            for x in list(range(0, OX)) + list(range(OX + 96, W)):
                put(px, x, y, floor_ch(x, y) if any(L <= x <= L + 4 for L in seam_edges(y)) else wall_ch(x, y))


# ---------------------------------------------------------------- shapes

def shape(px, inside, box, shade, outline='0'):
    """Fill the mask with shade(x, y); mask pixels touching the outside (4-neighbour) become outline."""
    x0, y0, x1, y1 = box
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not inside(x, y):
                continue
            edge = any(not inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            put(px, x, y, outline if edge else shade(x, y))


def line(px, x0, y0, x1, y1, ch):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        put(px, round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), ch)


# ---------------------------------------------------------------- left: counter & co.

def counter(px, x0=4, x1=46):
    # slab: back outline 38, top face 39-40, red front edge 41, under-outline 42
    for x in range(x0, x1 + 1):
        if x0 < x < x1:
            put(px, x, 38, '0')
        put(px, x, 39, '0' if x in (x0, x1) else ('L' if x < x0 + 6 else 'l'))
        put(px, x, 40, '0' if x in (x0, x1) else 'h')
        put(px, x, 41, '0' if x in (x0, x1) else ('i' if x % 7 == 3 else 'b'))
        put(px, x, 42, '0')
    # carcass
    bx0, bx1 = x0 + 1, x1 - 1
    for y in range(43, 56):
        for x in range(bx0, bx1 + 1):
            if x in (bx0, bx1) or y == 55:
                ch = '0'
            elif y == 43:
                ch = '5'
            elif x == bx0 + 1:
                ch = 'h'
            elif x == bx1 - 1:
                ch = '9'
            else:
                ch = 'f'
            put(px, x, y, ch)
    # two doors with a pointed-arch raised panel and red eye knobs (as on the original's cabinet)
    for dx0, dx1, knob in ((bx0 + 3, bx0 + 18, bx0 + 16), (bx1 - 18, bx1 - 3, bx1 - 16)):
        for y in range(45, 54):
            for x in range(dx0, dx1 + 1):
                corner = (x in (dx0, dx1)) and (y in (45, 53))
                if corner:
                    continue
                if x in (dx0, dx1) or y in (45, 53):
                    ch = '0'
                elif y == 46 or x == dx0 + 1:
                    ch = 'h'
                elif y == 52 or x == dx1 - 1:
                    ch = '9'
                else:
                    ch = 'f'
                put(px, x, y, ch)
        # arch outline on the panel
        cx = (dx0 + dx1) / 2
        for y in range(47, 52):
            hw = [1, 3, 4, 4, 4][y - 47]
            for x in (math.floor(cx - hw), math.ceil(cx + hw)):
                put(px, x, y, 'h' if x < cx else '5')
        put(px, math.floor(cx), 47, 'h')
        put(px, math.ceil(cx), 47, 'h')
        sprite(px, knob - 1, 48, ['0i0', '0o0', '0b0', '.0.'])
    # claw feet standing on the floor line
    sprite(px, bx0, 56, ['0lh0.', '0lh0.', '0lhh0', '00000'])
    sprite(px, bx1 - 4, 56, ['.0h90', '.0h90', '0hh90', '00000'])


def cauldron(px, cx=19):
    # belly resting on the counter top (bottom row 40)
    def belly(x, y):
        return ((x - cx) / 9.6) ** 2 + ((y - 35) / 6.0) ** 2 <= 1 and y <= 40

    def bshade(x, y):
        t = (x - cx) / 9.6
        if y >= 39:
            return '5'
        if t < -0.55 and y < 36:
            return 'L'
        if t < -0.15:
            return 'h'
        if t < 0.45:
            return 'f'
        return '9' if t < 0.75 else '5'
    shape(px, belly, (cx - 10, 28, cx + 10, 40), bshade)

    # rim (thick lip) with green brew inside
    def outer(x, y):
        return ((x - cx) / 10.4) ** 2 + ((y - 30) / 2.7) ** 2 <= 1

    def inner(x, y):
        return ((x - cx) / 7.6) ** 2 + ((y - 29.6) / 1.5) ** 2 <= 1

    shape(px, outer, (cx - 11, 27, cx + 11, 33), lambda x, y: 'L' if y < 30 else 'l')
    for y in range(27, 33):
        for x in range(cx - 8, cx + 9):
            if inner(x, y):
                edge = not inner(x, y - 1)
                put(px, x, y, '0' if edge else ('6' if (x * 3 + y) % 5 == 0 else '7'))
    # bubbles and a drip down the front
    for x, y, ch in ((cx - 3, 29, '6'), (cx + 2, 30, '6'), (cx + 4, 29, 'v')):
        put(px, x, y, ch)
    for y, ch in ((33, '7'), (34, '7'), (35, '6')):
        put(px, cx - 5, y, ch)


def faucet(px, rx=31, sx=25, bend=27):
    """Wrought-iron gooseneck: riser from the counter, a round bend, spout pouring into the cauldron."""
    m = set()
    for y in range(bend, 41):
        m.add((rx, y))
    cx, r = (rx + sx) / 2, (rx - sx) / 2
    for i in range(0, 181, 6):
        a = math.radians(i)
        m.add((round(cx + r * math.cos(a)), round(bend - r * 1.1 * math.sin(a))))
    for y in range(bend, bend + 2):
        m.add((sx, y))
    for (x, y) in m:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (x + dx, y + dy) not in m:
                    put(px, x + dx, y + dy, '0')
    for (x, y) in m:
        put(px, x, y, 'L' if y < bend - 1 or x == rx else 'l')
    # flange on the counter and a cross handle with a red knob
    sprite(px, rx - 2, 38, ['00000', '0Llh0'])
    sprite(px, rx + 1, 30, ['.0.', '0o0', '000', '0l0', '.0.'])


CANDELABRA = [
    '.....y.....',
    '....yFy....',
    '.y...G...y.',
    'yFy.0q0.yFy',
    '.G..0o0..G.',
    '0q0.0o0.0q0',
    '0o0.0o0.0o0',
    '0o0.0i0.0o0',
    '0i0.0i0.0i0',
    '0b0.0b0.0b0',
    '00000000000',
    '0LLllllhhh0',
    '00000h00000',
    '....0h0....',
    '....0h0....',
    '...0Lh90...',
    '....0h0....',
    '....0h0....',
    '....0h0....',
    '....0h0....',
    '...0Lh90...',
    '...0Lh90...',
    '..0Llhh90..',
    '.0Llhhh990.',
    '.000000000.',
]


SHELF_ITEMS = [
    (5, ['.0e0.', '.0l0.', '00l00', '07v60', '07760', '07770', '.000.']),
    (11, ['.000.', '.0e0.', '.0q0.', '00q00', '0vqo0', '0voi0', '0voi0', '0oib0', '0ib40', '.000.']),
    (17, ['.00000.', '0BBBBB0', '0B0B0N0', '0BB0BN0', '.0BBN0.', '.0B0N0.', '..000..']),
    (25, ['.0e0.', '00l00', '0QPP0', '0PPm0', '0Pmm0', '.000.']),
]

BAT = [
    '...0.0...',
    '...000...',
    '..0h5h0..',
    '.0hl5lh0.',
    '0hl050lh0',
    '0l00500l0',
    '00.000.00',
    '..0o0o0..',
    '..00000..',
    '..0...0..',
]


def shelf(px, x0=3, x1=31):
    for x in range(x0, x1 + 1):
        end = x in (x0, x1)
        put(px, x, 20, '0')
        put(px, x, 21, '0' if end else 'l')
        put(px, x, 22, '0' if end else 'h')
        put(px, x, 23, '0')
    for bx in (x0 + 2, 17):
        sprite(px, bx, 24, ['0hh0', '0h0.', '00..'])
    for ix, rows in SHELF_ITEMS:
        sprite(px, ix, 22 - len(rows), rows)


def cobweb(px, cx, cy, sx, rays, rings):
    pts = []
    for ang, length in rays:
        a = math.radians(ang)
        ex, ey = cx + sx * math.cos(a) * length, cy + math.sin(a) * length
        line(px, cx, cy, round(ex), round(ey), 't')
        pts.append((a, length))
    for r in rings:
        for (a0, l0), (a1, l1) in zip(pts, pts[1:]):
            p0 = (cx + sx * math.cos(a0) * r * l0, cy + math.sin(a0) * r * l0)
            p1 = (cx + sx * math.cos(a1) * r * l1, cy + math.sin(a1) * r * l1)
            # sag slightly towards the corner
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            mx -= sx * 0.8
            my -= 0.8
            line(px, round(p0[0]), round(p0[1]), round(mx), round(my), 'u')
            line(px, round(mx), round(my), round(p1[0]), round(p1[1]), 'u')


# ---------------------------------------------------------------- right edge

SCONCE = [
    '...y...',
    '..yFy..',
    '...G...',
    '..0q0..',
    '..0o0..',
    '..0o0..',
    '..0i0..',
    '..0b0..',
    '0000000',
    '0LLlhh0',
    '.00h00.',
    '..0h0..',
    '.0Lh90.',
    '0LLhf90',
    '0Lhff90',
    '.0hf90.',
    '..0f0..',
    '...0...',
]


def glow(px, pts, radius=3):
    """Warm the wall around flames a little."""
    seen = set()
    for fx, fy in pts:
        for y in range(fy - radius, fy + radius + 1):
            for x in range(fx - radius, fx + radius + 1):
                if (x, y) in seen or not (0 <= x < W and 0 <= y < H):
                    continue
                if (x - fx) ** 2 + (y - fy) ** 2 > radius * radius:
                    continue
                if px[x, y] in (C['3'], C['a'], C['d'], C['g'], C['1']):
                    seen.add((x, y))
                    r, g, b, a = px[x, y]
                    px[x, y] = (min(255, r + 28), g + 6, b + 4, a)


def paint():
    o = Image.open(ORIG).convert('RGBA')
    assert o.size == (96, 96)
    im = Image.new('RGBA', (W, H))
    px = im.load()
    base(px)
    im.paste(o, (OX, 0))

    cobweb(px, 0, 0, 1, [(4, 12), (30, 12), (58, 11), (86, 11)], [0.5, 0.9])
    sprite(px, 33, 1, BAT)
    sprite(px, 42, 1, BAT[:1] + BAT[2:])
    shelf(px)
    faucet(px)
    counter(px)
    cauldron(px)
    sprite(px, 35, 15, CANDELABRA)

    cobweb(px, W - 1, 0, -1, [(6, 9), (35, 9), (62, 8), (86, 7)], [0.4, 0.8])
    sprite(px, 151, 18, SCONCE)

    glow(px, [(40, 16), (36, 18), (44, 18), (154, 19)])
    assert im.size == (W, H)
    im.save(OUT)
    return im


if __name__ == '__main__':
    paint()
    print('wrote', OUT)
