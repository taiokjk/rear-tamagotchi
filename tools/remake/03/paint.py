"""Remake of house/03 ("peachy") as a 162x96 room composed from scratch.

Sprites (sofa, plant, mirror, peaches, rug ring) are lifted from the 96x96 originals and re-placed; walls,
floor, rug, side window and the sideboard are drawn here. Writes house/03.png and house/furnishable/03.png.

    python3 tools/remake/03/paint.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ORIG = os.path.join(ROOT, 'tools', 'widen', 'originals')
OUT = os.path.join(ROOT, 'Tamaweb', 'resources', 'img', 'background', 'house')
W, H = 162, 96

main = Image.open(os.path.join(ORIG, '03.png')).convert('RGBA')
furn = Image.open(os.path.join(ORIG, 'furnishable-03.png')).convert('RGBA')


def hx(s, a=255):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


WALL = hx('fadED3'.lower())
SIDE = hx('ead0c7')
LINE = hx('894b34')
INK = hx('8c462f')
FLOOR = hx('ffe2d8')
RUG = hx('fea087')
WHITE = hx('ffffff')
GREY = hx('94a7a2')
LIGHT = hx('ffeae2')
HI = hx('fff2f2')
MID = hx('f1af93')
SHADE = hx('d08b6f')
SHADOW = hx('cfb5ad')
GLASS = (0, 0, 0, 0)
GLINT = (255, 255, 255, 50)

CORNER = 30          # back-wall / side-wall corner line
FLOOR_Y = 57         # wall-floor line, as in the original
RUG_DX = 51          # rug stays centred on the play area (x 51..146)


def near(c, ref, tol=8):
    return c[3] == 255 and sum(abs(c[i] - ref[i]) for i in range(3)) <= tol


def sprite(img, box, keep):
    x0, y0, x1, y1 = box
    return [(x - x0, y - y0, img.getpixel((x, y))) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
            if keep(x, y, img.getpixel((x, y)))]


def stamp(im, spr, ox, oy):
    for dx, dy, c in spr:
        x, y = ox + dx, oy + dy
        if 0 <= x < W and 0 <= y < H:
            im.putpixel((x, y), c)


def build(furnished):
    im = Image.new('RGBA', (W, H), WALL)
    px = im.putpixel

    # Peach wallpaper: the original's four peach variants on its staggered ~28.5 px grid.
    not_wall = lambda x, y, c: not near(c, WALL, 10)
    peaches = {
        0: (sprite(furn, (22, 0, 34, 12), not_wall), [16, 45, 73, 102, 130, 159]),
        13: (sprite(furn, (37, 13, 48, 26), not_wall), [31, 60, 88, 117, 145]),
        28: (sprite(furn, (22, 28, 34, 40), not_wall), [16, 45, 73, 102, 130, 159]),
        44: (sprite(furn, (38, 44, 48, 56), not_wall), [32, 61, 89, 118, 146]),
    }
    for y, (spr, xs) in peaches.items():
        for x in xs:
            stamp(im, spr, x, y)

    # Side wall (lens strip) and corner.
    for y in range(H):
        for x in range(CORNER):
            px((x, y), SIDE)
    for y in range(FLOOR_Y + 1):
        px((CORNER, y), LINE)

    # Slanted window on the side wall: outline, grey frame, inner outline, dark glass with glints.
    R, L, T, B = CORNER - 5, 8, 13, 31
    for x in range(L, R + 1):
        u = R - x
        top, bot = T + u // 2, B + u // 2
        for y in range(top, bot + 1):
            d = min(y - top, bot - y, R - x, x - L)
            if d == 0:
                c = LINE
            elif d <= 2:
                c = GREY
            elif d == 3:
                c = LINE
            else:
                c = GLINT if (x + y + u // 2) % 7 in (0, 1) else GLASS
            px((x, y), c)

    # Floor, floor line and side-wall skirting diagonal.
    for y in range(FLOOR_Y + 1, H):
        diag = CORNER - 1 - (y - FLOOR_Y - 1)
        for x in range(W):
            if x < diag:
                px((x, y), SIDE)
            elif x == diag:
                px((x, y), LINE)
            else:
                px((x, y), FLOOR)
    for x in range(CORNER, W):
        px((x, FLOOR_Y), LINE)

    # Rug: same trapezoid as the original, extended to its full width.
    for x in range(16 + RUG_DX, 80 + RUG_DX):
        px((x, 66), LINE)
    for y in range(67, H):
        lx, rx = 15 - (y - 67) + RUG_DX, 80 + (y - 67) + RUG_DX
        for x in range(max(0, lx), min(W, rx + 1)):
            if x in (lx, rx):
                c = LINE
            elif y < 70 or x - lx <= 5 or rx - x <= 5:
                c = WHITE
            else:
                c = RUG
            px((x, y), c)
    for y in range(70, 96):
        for x in range(max(0, 18 - (y - 70)), min(96, 78 + (y - 70))):
            c = furn.getpixel((x, y))
            if not near(c, RUG, 4):
                px((x + RUG_DX, y), c)

    # Oval mirror (glass stays transparent, as in the original).
    mirror = sprite(furn, (56, 8, 86, 19), lambda x, y, c: c[3] < 255 or near(c, LINE, 6) or near(c, GREY, 12))
    stamp(im, mirror, 76, 8)

    # Small framed peach print in the left corner of the back wall.
    fx0, fy0, fx1, fy1 = 35, 5, 47, 19
    for y in range(fy0, fy1 + 1):
        for x in range(fx0, fx1 + 1):
            edge = x in (fx0, fx1) or y in (fy0, fy1)
            inner = x in (fx0 + 1, fx1 - 1) or y in (fy0 + 1, fy1 - 1)
            px((x, y), LINE if edge else MID if inner else LIGHT)
    stamp(im, sprite(furn, (23, 29, 33, 39), not_wall), 36, 8)
    for y in range(fy0 + 2, fy1 - 1):
        for x in range(fx0 + 2, fx1 - 1):
            if near(im.getpixel((x, y)), WALL, 10):
                px((x, y), LIGHT)

    if not furnished:
        return im

    diff = lambda x, y, c: c != furn.getpixel((x, y))
    # Sofa: same spot relative to the play area.
    stamp(im, sprite(main, (5, 32, 77, 65), diff), 5 + 51, 32)
    # Potted plant moves into the corner left of the sofa.
    stamp(im, sprite(main, (78, 29, 93, 64), diff), 36, 29)

    # Sideboard under the mirror on the right; router and radio stand on its top.
    X0, X1 = 128, 161
    for x in range(X0 + 1, X1):
        px((x, 41), INK)
    for y, fill in ((42, HI), (43, LIGHT), (44, SHADE)):
        px((X0, y), INK)
        px((X1, y), INK)
        for x in range(X0 + 1, X1):
            px((x, y), fill)
    for x in range(X0, X1 + 1):
        px((x, 45), INK)
    BX0, BX1, BY1 = X0 + 1, X1 - 1, 60
    seam = (BX0 + BX1) // 2
    for y in range(46, BY1):
        for x in range(BX0, BX1 + 1):
            if x in (BX0, BX1, seam):
                c = INK
            elif y == 46:
                c = SHADE
            else:
                c = MID
            px((x, y), c)
    # Door panels with an inset bevel and knobs by the seam.
    for (a, b) in ((BX0 + 2, seam - 2), (seam + 2, BX1 - 2)):
        for y in range(48, BY1 - 2):
            for x in range(a, b + 1):
                if y == 48 or x == a:
                    px((x, y), SHADE)
                elif y == BY1 - 3 or x == b:
                    px((x, y), LIGHT)
    for y in (52, 53):
        px((seam - 2, y), INK)
        px((seam + 2, y), INK)
    for x in range(BX0, BX1 + 1):
        px((x, BY1), INK)
    for x in range(BX0 + 1, BX1):
        px((x, BY1 - 1), SHADE)
    for lx in (BX0 + 2, BX1 - 3):
        for y in (BY1 + 1, BY1 + 2):
            px((lx, y), INK)
            px((lx + 1, y), SHADE)
    for x in range(BX0 + 1, BX1):
        if im.getpixel((x, BY1 + 3)) == FLOOR:
            px((x, BY1 + 3), SHADOW)
        if BX0 + 4 < x < BX1 - 4 and im.getpixel((x, BY1 + 1)) == FLOOR:
            px((x, BY1 + 1), SHADOW)
            px((x, BY1 + 2), SHADOW)
    return im


if __name__ == '__main__':
    build(True).save(os.path.join(OUT, '03.png'))
    build(False).save(os.path.join(OUT, 'furnishable', '03.png'))
    print('wrote house/03.png and house/furnishable/03.png')
