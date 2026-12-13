"""Hand-composed 162x96 mush-kitchen (house/kitchen_cc_02.png).

The original 96x96 cottage kitchen (stone fireplace with vines, round window, cabinet with kettle and pie,
hutch with hanging pans, red mushroom table and stools on a mossy rug) sits unchanged at x 51..146.
The new left strip (x 0..50) is a wash corner drawn from scratch in the original palette: plank wall with
grain, a peg rail with dried herb bundles and a garlic braid, a small four-pane window with a sill, a wooden
counter with a stone basin and a cast-iron hand pump, a clay crock, a two-shelf rack with mushroom figures,
a potted sprout and preserve jars, an oak barrel and a tied flour sack on the floor. The right strip
(x 147..161) continues the wall and floor and adds a peg with a wicker basket and a broom leaning on the wall.
Floor seams continue the original's fan of plank lines.
    python3 tools/remake/kitchen_cc_02/paint_kitchen_cc_02.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/kitchen_cc_02.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_cc_02.png')

W, H = 162, 96
OX = 51


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


# Letters follow the original's colour census (most common first), so sprites read like the art dump.
PAL = {
    '.': hx('924832'), 'a': hx('844439'), 'b': hx('4e1738'), 'c': hx('4e1d18'), 'd': (0, 0, 0, 0),
    'e': hx('5e4618'), 'f': hx('672b1c'), 'g': hx('96797f'), 'h': hx('6d4656'), 'i': hx('88442f'),
    'j': hx('401e1d'), 'k': hx('431718'), 'l': hx('894530'), 'm': hx('866672'), 'n': hx('523317'),
    'o': hx('2e222f'), 'p': hx('612722'), 'q': hx('57121a'), 'r': hx('ab6237'), 's': hx('ae2334'),
    't': hx('50170c'), 'u': hx('cd683d'), 'v': hx('3f1715'), 'w': hx('593e18'), 'x': hx('752a17'),
    'y': hx('713421'), 'z': hx('7b3923'), 'A': hx('70332d'), 'B': hx('ffffff'), 'C': hx('68474e'),
    'D': hx('647524'), 'E': hx('67341f'), 'F': hx('6a2612'), 'G': hx('6f1b22'), 'H': hx('572617'),
    'I': hx('51323a'), 'J': hx('410100'), 'K': hx('3b1d28'), 'M': hx('492419'), 'N': hx('a52232'),
    'O': hx('a46145'), 'P': hx('d69199'), 'Q': hx('ab7257'), 'S': hx('838352'), 'T': hx('6a2d32'),
    'U': hx('ac5520'), 'W': hx('9f573f'), 'X': hx('6b3a35'), '1': hx('f8a100'), '3': hx('ad7f66'),
    '7': hx('84656a'), '9': hx('945d24'), '!': hx('c86e15'), '@': hx('fad2c4'), '-': hx('846a37'),
    '%': hx('85330b'), '2': hx('ad5527'), '6': hx('803c2f'), '&': hx('ab6239'),
}

im = Image.new('RGBA', (W, H))
px = im.load()


def put(x, y, ch):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = PAL[ch]


def sprite(x0, y0, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ' ':
                put(x0 + i, y0 + j, ch)


def hline(x0, x1, y, ch):
    for x in range(x0, x1 + 1):
        put(x, y, ch)


def rect(x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        hline(x0, x1, y, ch)


# ---------------------------------------------------------------- wall, baseboard, floor
def wall(x0, x1):
    rect(x0, 0, x1, 57, 'a')
    hline(x0, x1, 58, 'j')
    rect(x0, 59, x1, 95, '.')


wall(0, 50)
wall(147, 161)

# Wall grain: vertical streaks that drift a pixel now and then, like the original boards.
# (x, y0, y1, [(row, dx), ...], colour of the ends)
GRAIN = [
    (2, 0, 57, [(15, 1), (33, -1), (46, 1)]),
    (8, 3, 40, [(19, 1), (30, 1)]),
    (14, 0, 57, [(12, -1), (27, 1), (44, -1)]),
    (21, 9, 50, [(22, 1), (37, -1)]),
    (27, 0, 57, [(17, 1), (31, -1), (49, 1)]),
    (33, 5, 44, [(14, -1), (29, 1)]),
    (39, 0, 57, [(10, 1), (25, -1), (40, 1)]),
    (45, 2, 52, [(20, 1), (36, -1)]),
    (49, 12, 57, [(30, -1)]),
    (150, 0, 57, [(13, 1), (29, -1), (44, 1)]),
    (156, 6, 50, [(21, -1), (38, 1)]),
    (160, 0, 57, [(9, -1), (26, 1), (47, -1)]),
]
for x, y0, y1, shifts in GRAIN:
    dx = 0
    sh = dict(shifts)
    for y in range(y0, y1 + 1):
        if y in sh:
            dx += sh[y]
            put(x + dx - sh[y], y, 'A')
        end = y - y0 < 2 or y1 - y < 2
        put(x + dx, y, 'A' if end or (y * 7 + x) % 11 == 0 else 'p')
# Knots.
for kx, ky in ((24, 4), (5, 37), (43, 30), (153, 34)):
    sprite(kx, ky, [' p ', 'pAp', ' p '])

# Floor seams: each original seam leaving the art is continued with its own slope, and new seams further out
# keep fanning (flatter towards the sides), all starting at the same row as the original's.
def seam(x61, slope, y_start=61):
    pts = set()
    if abs(slope) <= 1:
        for y in range(y_start, 96):
            pts.add((round(x61 + slope * (y - 61)), y))
    else:
        step = 1 if slope > 0 else -1
        x = x61
        while 0 - OX - 5 <= x <= 120:
            y = 61 + (x - x61) / slope
            if y > 95.5:
                break
            if y >= y_start:
                pts.add((x, round(y)))
            x += step
    for x, y in pts:
        cx = x + OX
        if (cx < OX or cx > OX + 95) and 0 <= cx < W:
            put(cx, y, 'f')


# Original seams that run off the art (positions/slopes read from the art).
seam(3, -1.0)
seam(11, -0.79)
seam(18, -0.62)
seam(24, -0.56)
seam(92, 0.6)
seam(86, 0.29)
# New seams.
for x61, s in ((-6, -1.1), (-15, -1.22), (-25, -1.36), (-36, -1.5), (-48, -1.65)):
    seam(x61, s)
for x61, s in ((99, 0.85), (106, 1.15)):
    seam(x61, s)

# ---------------------------------------------------------------- left: peg rail with herbs and garlic
hline(1, 13, 7, 'c')
hline(1, 13, 8, 'r')
hline(1, 13, 9, 'z')
hline(1, 13, 10, 'c')
for pxg in (3, 7, 11):
    put(pxg, 11, 'k')

HERB = [
    " n ",
    " n ",
    "eEe",
    "e-e",
    "eSDe",
    "eDSDe",
    "eDDSe",
    "eSDDe",
    "eDSDe",
    " eDe",
    " eSe",
    "  e",
]
HERB = [r.center(5) if len(r) < 5 else r for r in HERB]
sprite(1, 11, HERB)
sprite(9, 11, HERB[:2] + ["  eEe", "  e-e", " eDSe", "eSDDe", "eDDSe", "eDSDe", " eDe", " eSe", "  e"])

GARLIC = [
    "  3  ",
    "  3  ",
    " T3T ",
    "T@PgT",
    "TPPgT",
    " TgT3",
    "  3T ",
    " T@PT",
    "T@PgT",
    "TPggT",
    " TgT ",
    "  3  ",
    " T@PT",
    " TPgT",
    "  TT ",
    "  3  ",
    "  3  ",
]
sprite(5, 11, GARLIC)

# ---------------------------------------------------------------- left: small four-pane window
WIN_X, WIN_Y = 15, 7
win = []
for j in range(17):
    row = ''
    for i in range(17):
        edge = min(i, j, 16 - i, 16 - j)
        if edge == 0:
            ch = 't'
        elif edge == 1:
            ch = 'x'
        elif edge == 2:
            ch = 'j'
        elif i == 8 or j == 8:
            ch = 'F'
        elif i in (7, 9) or j in (7, 9):
            ch = 'j'
        else:
            ch = 'd'
        row += ch
    win.append(row)
sprite(WIN_X, WIN_Y, win)
# Sill.
hline(WIN_X - 1, WIN_X + 17, 24, 'c')
hline(WIN_X - 1, WIN_X + 17, 25, 'r')
hline(WIN_X - 1, WIN_X + 17, 26, 'z')
hline(WIN_X - 1, WIN_X + 17, 27, 'c')
# A sprout in a clay pot on the sill.
sprite(17, 18, [
    " D D ",
    "DSDSD",
    " DSD ",
    "  -  ",
    "cuuuc",
    " cEc ",
])

# ---------------------------------------------------------------- left: shelves with mushrooms and jars
def shelf(x0, x1, y, bl, br):
    hline(x0, x1, y, 'c')
    hline(x0, x1, y + 1, 'r')
    hline(x0, x1, y + 2, 'z')
    hline(x0, x1, y + 3, 'c')
    sprite(bl, y + 4, ["czc", "cc ", "c  "])
    sprite(br, y + 4, ["czc", " cc", "  c"])


# Shelves stop at x 50: the original art starts at x 51 (its chimney stones and wall).
shelf(34, 50, 14, 36, 46)
# Lower shelf starts clear of the pump handle; its bracket sits clear of the crock on the counter.
shelf(37, 50, 28, 42, 46)

# Upper shelf: big spotted mushroom and a small pair.
sprite(35, 4, [
    "  qqqqq  ",
    " qsBsssq ",
    "qssssBssq",
    "qsBsssssq",
    "qNNsNNsNq",
    " qqqqqqq ",
    "   T@T   ",
    "   TPT   ",
    "  TPPPT  ",
    "  TTTTT  ",
])
sprite(44, 7, [
    " qqq   ",
    "qsBsq  ",
    "qNNNq  ",
    " T@T qq",
    " TPTqBq",
    " TPTT@T",
    " TTTTTT",
])

# Lower shelf: preserve jars and a corked bottle.
JAR = [
    " kzk ",
    "v777v",
    "v7%%v",
    "v7%%v",
    "vC%%v",
    "vCCCv",
    " vvv ",
]


def jar(x, y, fill, lid='z'):
    rows = [r.replace('%', fill).replace('z', lid) for r in JAR]
    sprite(x, y, rows)


jar(38, 21, '1')
jar(43, 21, 's')
sprite(47, 19, [
    " u ",
    " v ",
    "v7v",
    "vDv",
    "vDv",
    "vDv",
    "vCv",
    " v ",
])

# ---------------------------------------------------------------- left: counter with basin and pump
CX0, CX1 = 12, 42
hline(CX0, CX1, 41, 'c')
hline(CX0, CX1, 42, 'r')
hline(CX0, CX1, 43, 'r')
put(CX0 + 1, 42, 'W')
hline(CX0, CX1, 44, 'z')
hline(CX0, CX1, 45, 'i')
put(CX0, 42, 'c'), put(CX0, 43, 'c'), put(CX0, 44, 'c'), put(CX1, 42, 'c'), put(CX1, 43, 'c'), put(CX1, 44, 'c')
for y in range(45, 60):
    put(CX0, y, 'c')
    put(CX1, y, 'c')
    put(CX0 + 1, y, 'i')
    put(CX1 - 1, y, 'i')
rect(CX0 + 2, 46, CX1 - 2, 57, 't')
DOORS = ((CX0 + 3, CX0 + 14), (CX0 + 16, CX1 - 3))
for d0, d1 in DOORS:
    hline(d0, d1, 47, 'W')
    rect(d0, 48, d1, 56, 'i')
    for y in range(48, 57):
        put(d1, y, 'l')
    rect(d0 + 2, 49, d1 - 2, 54, 'y')
    rect(d0 + 3, 50, d1 - 3, 53, 'i')
for y in (50, 51):
    put(DOORS[0][1] - 1, y, 'X')
    put(DOORS[1][0] + 1, y, 'X')
hline(CX0 + 1, CX1 - 1, 58, 'i')
hline(CX0 + 1, CX1 - 1, 59, 'y')
hline(CX0, CX1, 60, 'c')
# Tea towel hanging over the counter edge.
sprite(16, 43, [
    "PBPB",
    "BsBs",
    "PBPB",
    "BsBs",
    "PBPB",
    "BsBs",
    "qTqT",
])

# Stone basin (same stones as the fireplace).
sprite(14, 33, [
    "  bbbbbbbbb  ",
    " bggggggggmb ",
    "bgbhhhhhhhbmb",
    "bmgbbbbbbbmhb",
    "bgmmmgmmmmmhb",
    "bmmgmmmmmhhhb",
    " bhmmmmmhhhb ",
    "  bbbbbbbbb  ",
])
# Cast-iron hand pump; the spout bends down over the basin.
sprite(23, 26, [
    "           oo ",
    "          oCo ",
    "         oCo  ",
    "     oooooo   ",
    "    oCCIIKo   ",
    "     oCIKo    ",
    "  ooooCIKo    ",
    " oCCCCCIKo    ",
    " oKoooCIKo    ",
    " oo  oCIKo    ",
    "     oCIKo    ",
    "     oCIKo    ",
    "    ooCIKoo   ",
    "    oCCIIKo   ",
    "    ooooooo   ",
])
# Clay crock with a wooden spoon.
sprite(35, 31, [
    "    n ",
    "   n  ",
    " ccnc ",
    "cuuuuc",
    "cOuuuc",
    "cOuuOc",
    "cEOOEc",
    "cEEEEc",
    " cccc ",
])

# ---------------------------------------------------------------- left: barrel and flour sack on the floor
sprite(0, 44, [
    " ccccccccc ",
    "czzkzzzkzzc",
    "cz&zzkzzz&c",
    " ccccccccc ",
    "coIoooooooc",
    "clrrlrrlzkc",
    "clrrlrrlzkc",
    "clrrlrrlzkc",
    "coIoooooooc",
    "clrrlrrlzkc",
    "clrrlrrlzkc",
    "clrrlrrlzkc",
    "coIoooooooc",
    "clrrlrrlzkc",
    "clrrlrrlzkc",
    " ccccccccc ",
    "  MMMMMMM  ",
])
put(2, 46, 'r'), put(9, 46, 'r')
sprite(41, 49, [
    "   c  c   ",
    "   cEEc   ",
    "    cc    ",
    "   c33c   ",
    "  c3333c  ",
    " c333333c ",
    "c3@33333Qc",
    "c333Q333Qc",
    "c33Q3333Oc",
    "c3333Q3QOc",
    "cQ333QQOOc",
    " cQQQQOOc ",
    "  cccccc  ",
    "  MMMMMM  ",
])

# ---------------------------------------------------------------- right: wicker basket and broom
sprite(150, 10, [
    " ckc ",
    "  k  ",
])
sprite(147, 12, [
    "    c c    ",
    "   c   c   ",
    "  c     c  ",
    "ccccccccccc",
    "c9U9U9U9U9c",
    "cU9U9U9U9Uc",
    "c%2%2%2%2%c",
    " c2%2%2%2c ",
    " c%%%%%%%c ",
    "  ccccccc  ",
])
# Broom: handle leans on the wall, bristles stand on the floor.
for i in range(25):
    hx_ = 160 - (i * 6) // 24
    y = 26 + i
    put(hx_, y, 'r')
    put(hx_ + 1, y, 'c')
    put(hx_ - 1, y, 'c')
sprite(151, 50, [
    "   ckkc  ",
    "   cuuc  ",
    "  c!9!9c ",
    "  c9!9!c ",
    " c-9!9-9c",
    " c9-9!9-c",
    "c9!9-9!9c",
    "c-9!9-9!c",
    "c9!-9!-9c",
    "c!9!9-9!c",
    "c-c9c!c9c",
    " MMMMMMM ",
])

# ---------------------------------------------------------------- original art
orig = Image.open(ORIG).convert('RGBA')
im.paste(orig, (OX, 0))
im.save(OUT)
print('saved', OUT, im.size, im.mode)
