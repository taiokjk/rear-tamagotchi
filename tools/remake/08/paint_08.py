"""Hand-composed 162x96 monster room (house/08.png) and its empty variant (furnishable/08.png).

The room keeps the original's framing: pink goo creeping in from the corners, a cobweb-choked dark corner
on the left (lens strip) and another web clump on the right, the striped plum wall (wall/floor line y 48) and
the polka-dot rug. Furniture is re-arranged across the width: the coffin cabinet stands in the web corner,
the double round mirror leans against the wall next to the light switch, the window sits mid-room above a
cluster of candles, and a pink coffin-trimmed sideboard (radio and router stand on it) fills the right.
Goo, webs, window, mirror and coffin are the original's pixels moved into place; wall stripes, floor tiles,
rug, sideboard and candles are drawn here from the original's palette.
The furnishable variant is the same room without coffin, mirror, candles and sideboard (rug stays, as in
the original pair).
    python3 tools/remake/08/paint_08.py
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/08.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-08.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/08.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/08.png')

W, H = 162, 96
BASE = 48  # wall/floor line, as in the original
WIN_DX = 50
MIRROR_DX = 40
COFFIN_X = 37
CANDLES = ((99, 40), (103, 36), (107, 42))
SB = (116, 158)


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


PINK, PINK2, PLUM = hx('d24393'), hx('993e8a'), hx('8b3d88')
INK = hx('39163b')
WALL, STRIPE = hx('3e1737'), hx('351430')
FLOOR, FLOOR2 = hx('5e4297'), hx('5a3f91')
LILAC = hx('6448a5')
TEAL, TEAL_HI = hx('55beac'), hx('e0fffa')
DOT = hx('613a81')
SHADOW = hx('4b2b68')


def wall_px(x, y):
    return STRIPE if (x - y) % 8 in (7, 0, 1) else WALL


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()

    # Floor tile (8x8, absolute phase) sampled from clean floor in the empty original.
    tile = {}
    for y in range(49, 90):
        for x in range(96):
            c = of.getpixel((x, y))
            if c in (FLOOR, FLOOR2):
                tile.setdefault((x % 8, y % 8), c)

    for y in range(H):
        for x in range(W):
            if y < BASE:
                px[x, y] = wall_px(x, y)
            elif y == BASE:
                px[x, y] = INK
            else:
                px[x, y] = tile.get((x % 8, y % 8), FLOOR)

    # Rug: the original's tilted polka-dot rug, its top corner under the window.
    rug = Image.new('L', (W, H))
    ImageDraw.Draw(rug).polygon([(60, 63), (99, 55), (104, 55), (143, 77), (152, 96), (66, 96)], fill=255)
    for y in range(BASE + 1, H):
        for x in range(W):
            if rug.getpixel((x, y)):
                dot = y % 4 == 0 and x % 8 == (4 if (y // 4) % 2 else 0) and y >= 60
                px[x, y] = DOT if dot else PINK

    # Left: the original's web-choked corner and goo, verbatim (same coordinates).
    for y in range(0, BASE + 1):
        for x in range(0, 46):
            px[x, y] = of.getpixel((x, y))
    # Left goo on the floor: everything left of the first floor pixel of each original row.
    for y in range(BASE + 1, H):
        for x in range(0, 30):
            c = of.getpixel((x, y))
            if c in (FLOOR, FLOOR2):
                break
            px[x, y] = c

    # Right: goo and the second web clump (orig x 64..95) shifted to the right edge; stripes re-phased.
    RX = 66
    for y in range(0, BASE):
        for x in range(64, 96):
            c = of.getpixel((x, y))
            px[x + RX, y] = wall_px(x + RX, y) if c in (WALL, STRIPE) else c
    # Bottom-right goo: from the first outline pixel of each row (rows 77+) to the edge.
    for y in range(77, H):
        start = next((x for x in range(41, 96) if of.getpixel((x, y)) == INK), None)
        if start is None:
            continue
        for x in range(start, 96):
            if x + RX < W:
                px[x + RX, y] = of.getpixel((x, y))
        for x in range(96 + RX, W):
            px[x, y] = of.getpixel((x - 2, y))

    # Window, frame and its shadow row: between mirror and sideboard.
    for y in range(0, 31):
        for x in range(46, 64):
            px[x + WIN_DX, y] = o.getpixel((x, y))

    if furnished:
        # Coffin cabinet (symmetric about orig x 75): left half from the original, mirrored.
        CX = COFFIN_X
        for y in range(20, 52):
            for x in range(60, 76):
                if o.getpixel((x, y)) != of.getpixel((x, y)):
                    c = o.getpixel((x, y))
                    px[CX + (x - 75), y] = c
                    px[CX + (75 - x), y] = c

        # Double round mirror leaning against the wall.
        MX = MIRROR_DX
        for y in range(20, 57):
            for x in range(8, 48):
                if o.getpixel((x, y)) != of.getpixel((x, y)):
                    px[x + MX, y] = o.getpixel((x, y))

        # Candles on the floor under the window.
        for cx, top in CANDLES:
            for y in range(top, 50):
                for x in (cx, cx + 1):
                    px[x, y] = PINK if x == cx else PINK2
            px[cx - 1, 50] = px[cx + 2, 50] = INK
            for x in range(cx - 1, cx + 3):
                px[x, 49] = INK if x in (cx - 1, cx + 2) else px[x, 49]
                px[x, 51] = SHADOW
            px[cx, top - 1] = TEAL
            px[cx, top - 2] = TEAL
            px[cx + 1, top - 2] = TEAL_HI
            px[cx, top - 3] = TEAL_HI
            px[cx - 1, top] = px[cx + 2, top] = INK
            for y in range(top + 1, 49):
                px[cx - 1, y] = INK
                px[cx + 2, y] = INK

        # Pink sideboard with a coffin-teal trim; radio and router stand on its top.
        X0, X1 = SB
        for x in range(X0, X1 + 1):
            px[x, 43] = INK
            for y in (44, 45):
                px[x, y] = PINK
            px[x, 46] = TEAL
            px[x, 47] = INK
            for y in range(48, 57):
                px[x, y] = PINK2
            px[x, 57] = INK
        for y in range(43, 58):
            px[X0, y] = INK
            px[X1, y] = INK
        for x in range(X0 + 1, X1):
            px[x, 44] = PINK if x % 7 else PLUM
        w3 = (X1 - X0 - 6) // 3
        for d0, d1 in [(X0 + 3 + i * (w3 + 1), X0 + 2 + (i + 1) * (w3 + 1) - 1) for i in range(3)]:
            for y in range(49, 56):
                for x in range(d0, d1 + 1):
                    px[x, y] = INK if (y in (49, 55) or x in (d0, d1)) else PLUM
            mid = (d0 + d1) // 2
            px[mid, 52] = TEAL
            px[mid + (1 if (d1 - d0) % 2 else 0), 52] = TEAL
            px[mid, 51] = TEAL_HI
        for lx in (X0 + 1, X0 + 2, X1 - 2, X1 - 1):
            for y in (58, 59):
                px[lx, y] = INK
        for x in range(X0 + 3, X1 - 2):
            px[x, 58] = SHADOW
        px[X0 + 1, 60] = px[X0 + 2, 60] = px[X1 - 2, 60] = px[X1 - 1, 60] = SHADOW

    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
    print('wrote', OUT, OUT_F)
