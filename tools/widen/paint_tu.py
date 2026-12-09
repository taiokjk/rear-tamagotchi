"""paint_tu.py [name...]: touch-up painters for the 'special' group (reviver, restaurant, ...). Extends the
earlier results: each painter starts from a fresh Room (original only) and paints both strips with real structure."""
import sys
from tu import *

TU = {}
def tu(f):
    TU[f.__name__] = f
    return f

def finish(r):
    d = r.save()
    return d


def fan_line(r, vp, xb, y_from, c, xs):
    vx, vy = vp
    for y in range(y_from, 96):
        x0 = vx + (xb - vx) * (y - vy) / (95 - vy)
        x1 = vx + (xb - vx) * (y + 1 - vy) / (95 - vy)
        for x in range(int(round(min(x0, x1))), int(round(max(x0, x1))) + 1):
            if x in xs:
                r.put(x, y, c)


@tu
def reviver_01():
    r = Room("reviver_01")
    rng = random.Random(7)
    G = [(140, 138, 116, 255), (128, 126, 110, 255), (155, 151, 125, 255), (110, 109, 99, 255)]
    MORT = (81, 80, 72, 255)
    DK = (60, 59, 50, 255)
    BLK = (0, 0, 0, 255)
    T_HI, T_MID, T_DK, T_SH = (172, 145, 96, 255), (140, 115, 72, 255), (94, 78, 49, 255), (111, 91, 57, 255)
    # stone block wall, rows 0..65, blocks 12x6 staggered; each block gets a lighter top row and a few cracks
    for xs, off in ((LEFT, 5), (RIGHT, 2)):
        for y in range(0, 66):
            row, ry = divmod(y, 6)
            for x in xs:
                cx = (x + off + (6 if row % 2 else 0)) % 12
                blk = (x + off + (6 if row % 2 else 0)) // 12
                if ry == 5 or cx == 0:
                    c = MORT
                elif ry == 0:
                    c = G[2]
                else:
                    c = G[(blk * 5 + row * 3) % 2]
                    if (blk * 11 + row * 7) % 5 == 0 and ry >= 3:
                        c = G[3]
                r.put(x, y, c)
    # cracks
    for (x, y, n) in ((-38, 8, 7), (-14, 30, 6), (-44, 44, 8), (103, 18, 7), (108, 44, 6), (100, 52, 5)):
        for i in range(n):
            r.put(x + (i % 2), y + i, DK)
    # floor: staggered flagstones whose rows get taller toward the camera (perspective)
    FL = [(110, 109, 99, 255), (117, 104, 87, 255), (125, 123, 105, 255), (128, 126, 110, 255)]
    rows = [(66, 72), (73, 80), (81, 88), (89, 95)]
    for xs in (LEFT, RIGHT):
        for ri, (ya, yb) in enumerate(rows):
            sw = 12 + 4 * ri
            for y in range(ya, yb + 1):
                for x in xs:
                    k = (x + (sw // 2) * (ri % 2) + 400) // sw
                    cx = (x + (sw // 2) * (ri % 2) + 400) % sw
                    if y == yb or cx == 0:
                        c = MORT
                    elif y == ya:
                        c = FL[2] if (k + ri) % 3 else FL[3]
                    else:
                        c = FL[(k * 3 + ri) % 3]
                        if (x * 7 + y * 13 + k) % 11 == 0:
                            c = FL[(k + 1) % 3]
                    r.put(x, y, c)
    # a few stones with a lighter top face / chips
    for x, y in ((-30, 77), (-18, 85), (-44, 70), (-8, 92), (100, 78), (106, 70), (103, 87)):
        r.hline(x, x + 3, y, (125, 123, 105, 255)); r.put(x + 1, y + 1, (140, 138, 116, 255))
    # dead trees: trunk + roots + forked branches; coloured like the original trees
    def tree(base_x, base_y, lean, top_y, w0, seed):
        m = set()
        rg = random.Random(seed)
        x = base_x
        y = base_y
        w = w0
        while y > top_y:
            ny = y - 3
            x += lean + rg.uniform(-0.6, 0.6)
            stroke(m, x - lean, y, x, ny, w, w * 0.95)
            y, w = ny, max(2.5, w * 0.97)
            if rg.random() < 0.22 and y < base_y - 14:
                branch(m, rg, x, y, rg.choice((-2.4, -0.7)) + rg.uniform(-0.2, 0.2), 20, w * 0.6, 2)
        branch(m, rg, x, y, -1.9, 16, w * 0.8, 2)
        branch(m, rg, x, y, -1.2, 16, w * 0.8, 2)
        # roots
        for dx, sgn in ((-1, -1), (1, 1)):
            for k in range(3):
                stroke(m, base_x, base_y - 2, base_x + sgn * (6 + 5 * k), base_y + 3 + k, 5 - k, 1.5)
        return m

    def paint_tree(m):
        ys = [p[1] for p in m]
        lo, hi = min(ys), max(ys)
        def fill(x, y):
            side = (x * 3 + y * 5) % 7
            if (x - 1, y) not in m or side == 0:
                return T_HI if (x + y) % 3 else T_MID
            return T_MID if (x + 2 * y) % 5 else T_SH
        shape_outline(r, m, BLK, fill)

    paint_tree(tree(-30, 62, -0.35, 8, 9, 3))
    paint_tree(tree(104, 60, 0.0, 14, 6, 5))
    # thin branches growing out of the seam rows where the original has twigs
    for (sy, ang) in ((2, 2.9), (21, 3.3), (40, 3.0), (46, 3.4), (56, 3.2)):
        m = set()
        branch(m, random.Random(sy), -1, sy, ang, 26, 2.2, 2)
        shape_outline(r, m, BLK, lambda x, y: T_MID if (x + y) % 3 else T_HI)
    for (sy, ang) in ((13, 0.2), (28, -0.2), (63, 0.1)):
        m = set()
        branch(m, random.Random(sy), 96, sy, ang, 14, 2.0, 1)
        shape_outline(r, m, BLK, lambda x, y: T_MID if (x + y) % 3 else T_HI)
    return r


@tu
def restaurant_01():
    r = Room("restaurant_01")
    PINK, CREAM, SALMON = (213, 31, 97, 255), (249, 242, 204, 255), (239, 192, 167, 255)
    GD, GL = (61, 177, 103, 255), (91, 198, 130, 255)
    YEL, WHITE, GREY = (251, 236, 157, 255), (255, 255, 255, 255), (205, 205, 205, 255)
    FLOOR, JOINT = (232, 200, 149, 255), (192, 146, 112, 255)
    for xs in (LEFT, RIGHT):
        for x in xs:
            for y in range(0, 28):
                r.put(x, y, GD if x % 12 < 6 else GL)
            r.put(x, 28, PINK)
            for y in range(29, 35):
                r.put(x, y, CREAM if x % 8 < 4 else SALMON)
            r.put(x, 35, PINK)
    # third round window on the left wall: same frame, spokes and hub as the other two, one wall-pitch (61 px) over
    for x in range(-51, 0):
        sx = x + 61
        if 4 <= sx <= 30:
            for y in range(0, 28):
                c = r.get(sx, y)
                if c[:3] not in ((61, 177, 103), (91, 198, 130)):
                    r.put(x, y, c)
    # a framed picture on the right wall: pink frame, cream mat, a little green hill and yellow sun
    for y in range(5, 21):
        for x in range(99, 111):
            e = min(x - 99, 110 - x, y - 5, 20 - y)
            r.put(x, y, PINK if e == 0 else CREAM if e <= 1 else (GL if y > 13 else YEL if (x - 106) ** 2 + (y - 9) ** 2 <= 5 else WHITE))
    for x in range(101, 111):
        r.put(x, 14 + (1 if x % 3 == 0 else 0), GD)
    # tablecloths with zigzag trim: columns 0..21 of the left table repeat (22 px pitch), rows 36..53
    for xs in (LEFT, RIGHT):
        for x in xs:
            sx = x % 22
            for y in range(36, 54):
                r.put(x, y, r.get(sx, y))
            for y in range(54, 60):
                r.put(x, y, GREY if (x * 5) % 11 == 0 else WHITE)
            r.put(x, 60, PINK)
    # wooden floor: joints between the boards, fanning toward the back
    for xs, ys in ((LEFT, (67, 86)), (RIGHT, (67, 85))):
        for y in range(61, 96):
            for x in xs:
                r.put(x, y, FLOOR)
        for y in ys:
            r.hline(xs[0], xs[-1], y, JOINT)
    for xb in range(-170, 20, 34):
        fan_line(r, (48, 50), xb, 62, JOINT, LEFT)
    for xb in range(90, 260, 34):
        fan_line(r, (48, 50), xb, 62, JOINT, RIGHT)
    return r


def base_fill(r, lw, rw, pm=30, good=0.10, rows=(0, 95)):
    from paint_sp2 import side_fill
    side_fill(r, LEFT, rows[0], rows[1], lw, "auto", pmax=pm, good=good)
    side_fill(r, RIGHT, rows[0], rows[1], rw, "auto", pmax=pm, good=good)


def copy_cols(r, xs, shift, rows, keep=None):
    """Extension column x takes original column x+shift (translation of real structure)."""
    for x in xs:
        sx = x + shift
        if 0 <= sx <= 95:
            for y in range(rows[0], rows[1] + 1):
                c = r.get(sx, y)
                if keep is None or keep(c):
                    r.put(x, y, c)


@tu
def post_office_01():
    r = Room("post_office_01")
    W1, W2, W3 = (154, 83, 60, 255), (92, 64, 77, 255), (183, 98, 67, 255)
    D1, D2, D3 = (53, 30, 22, 255), (45, 26, 19, 255), (86, 48, 36, 255)
    CR1, CR2, CR3 = (114, 65, 49, 255), (146, 70, 53, 255), (105, 59, 45, 255)
    base_fill(r, (14, 40), (60, 70), rows=(59, 95))
    # upper wall: top fringe tiled from the original (period of its own rows), planks below
    base_fill(r, (56, 95), (56, 95), rows=(0, 8))
    for xs in (LEFT, RIGHT):
        for x in xs:
            for y in range(9, 59):
                c = W1
                if (x % 13) == 0:
                    c = (140, 76, 55, 255) if (x * 3 + y) % 7 else W3
                r.put(x, y, snapc(r, c))
    # the next windows along the wall: translated copies of the original window (x 14..55)
    copy_cols(r, range(-60, -19), 74, (9, 58))
    copy_cols(r, range(96, 111), -74, (9, 58))
    # left: wall poster board (frame + pinned notices) between window and pillar
    for y in range(18, 40):
        for x in range(-17, -3):
            e = min(x + 17, -4 - x, y - 18, 39 - y)
            r.put(x, y, D1 if e == 0 else W2 if e == 1 else (86, 48, 36, 255))
    for (nx, ny, nw, nh, col) in ((-14, 21, 5, 6, (157, 98, 72, 255)), (-8, 22, 4, 5, (183, 98, 67, 255)), (-13, 29, 6, 6, (157, 98, 72, 255)), (-6, 30, 3, 6, (154, 83, 60, 255))):
        r.rect(nx, ny, nx + nw - 1, ny + nh - 1, col)
        r.hline(nx + 1, nx + nw - 2, ny + 2, D3)
    # crates stacked on the floor at the far left, with plank lines
    def crate(x0, y0, w, h):
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                e = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
                r.put(x, y, D1 if e == 0 else (CR2 if (y - y0) % 4 == 1 else CR3 if e == 1 else CR1))
        r.line = None
    crate(-48, 60, 14, 12)
    crate(-44, 48, 10, 12)
    crate(-31, 62, 11, 10)
    # right: shelf on the wall with parcels, and a small plant like the one at the left pillar
    r.hline(98, 110, 40, D1); r.hline(98, 110, 41, W3); r.hline(98, 110, 42, D3)
    r.rect(99, 33, 104, 39, CR1); r.hline(99, 104, 33, D1); r.hline(99, 104, 36, W3); r.vline(101, 33, 39, D3)
    r.rect(106, 36, 110, 39, W1); r.hline(106, 110, 36, D1); r.hline(106, 110, 38, W3)
    crate(98, 66, 13, 11)
    return r


def bouquet(r, x, yb, petal, mid, leaf, out=None):
    """Small flower arrangement: 3 blooms on stems with leaves; (x, yb) = bottom centre."""
    for dx in (-3, 0, 3):
        for k in range(0, 5):
            r.put(x + dx, yb - k, leaf)
    for dx, h in ((-3, 8), (0, 10), (3, 7)):
        cy = yb - h
        for ddx, ddy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            r.put(x + dx + ddx, cy + ddy, petal)
        r.put(x + dx, cy, mid)
    r.put(x - 2, yb - 2, leaf); r.put(x + 2, yb - 3, leaf)
    r.hline(x - 3, x + 3, yb + 1, mid); r.hline(x - 2, x + 2, yb + 2, mid)


@tu
def wedding_01():
    r = Room("wedding_01")
    for x in range(-51, 0):
        sx = x + 47 if x >= -47 else x + 94
        for y in range(96):
            r.put(x, y, r.get(sx, y))
    for x in range(96, 111):
        for y in range(96):
            r.put(x, y, r.get(x - 47, y))
    ROSE, ROSE2, LEAF = (255, 109, 145, 255), (255, 162, 178, 255), (255, 200, 202, 255)
    pal = r.pal
    deep = min(pal, key=lambda c: abs(c[0] - 255) + abs(c[1] - 124) + abs(c[2] - 155))
    # vases on the floor between the pews (rows 82..95 are plain floor) with garlands of rose petals
    bouquet(r, -25, 93, ROSE2, ROSE, deep)
    bouquet(r, 103, 93, ROSE2, ROSE, deep)
    for (x, y) in ((-40, 90), (-12, 88), (-33, 92), (-6, 93), (99, 89), (107, 92), (108, 87)):
        r.put(x, y, ROSE); r.put(x + 1, y, ROSE); r.put(x, y + 1, ROSE2); r.put(x + 1, y + 1, ROSE2)
    return r


@tu
def fortune_teller_01():
    r = Room("fortune_teller_01")
    CUR, FOLD, EDGE, NAVY = (97, 64, 194, 255), (69, 34, 138, 255), (136, 115, 198, 255), (4, 0, 124, 255)
    WALL, WALL2, WALL3 = (96, 46, 205, 255), (112, 73, 204, 255), (92, 44, 198, 255)
    FLOOR, FLOOR2, BASE = (159, 31, 204, 255), (81, 12, 118, 255), (5, 0, 157, 255)
    GOLD, GOLD2, WHITE = (219, 164, 59, 255), (226, 191, 124, 255), (255, 255, 255, 255)
    xs_all = list(LEFT) + list(RIGHT)
    for x in xs_all:
        stripe = x % 14
        for y in range(0, 58):
            c = WALL
            if stripe in (0, 1):
                c = WALL2
            elif stripe == 2:
                c = WALL3
            r.put(x, y, c)
        r.put(x, 58, BASE)
        for y in range(59, 96):
            r.put(x, y, FLOOR)
        # valance: scalloped swag of the curtain, deeper under each fold of period 26
        swag = 22 + int(7 * abs(((x + 4) % 26) - 13) / 13)
        for y in range(0, swag):
            r.put(x, y, CUR)
        r.put(x, swag, EDGE)
        r.put(x, swag + 1, NAVY)
        # folds
        k = (x + 4) % 26
        for y in range(0, swag - 2):
            if k in (5, 6) and y > 1 and y < swag - 4:
                r.put(x, y, FOLD)
            elif k == 7 and y > 1 and y < swag - 8:
                r.put(x, y, FOLD)
    # floorboards: fine dark joints receding like the rug's edge
    for xb in range(-300, 0, 40):
        fan_line(r, (48, -70), xb, 59, FLOOR2, LEFT)
    for xb in range(100, 400, 40):
        fan_line(r, (48, -70), xb, 59, FLOOR2, RIGHT)
    def candle(x, yb, h):
        r.rect(x, yb - h, x + 1, yb, WHITE); r.put(x, yb - h, EDGE)
        r.put(x, yb - h - 1, GOLD2); r.put(x, yb - h - 2, GOLD); r.put(x + 1, yb - h - 1, GOLD)
        r.hline(x - 2, x + 3, yb + 1, GOLD); r.hline(x - 1, x + 2, yb + 2, GOLD2)
    # left: a small altar table (gold trim) with a candle and a tarot-card poster on the wall
    for x in range(-34, -16):
        r.put(x, 46, NAVY); r.put(x, 47, GOLD2); r.put(x, 48, GOLD)
    for x in (-33, -18):
        for y in range(49, 58):
            r.put(x, y, NAVY); r.put(x + 1, y, FOLD)
    candle(-30, 45, 7); candle(-22, 45, 4)
    for y in range(12 + 0, 0, -1):
        pass
    card0x, card0y = -36, 28
    for y in range(card0y, card0y + 15):
        for x in range(card0x, card0x + 10):
            e = min(x - card0x, card0x + 9 - x, y - card0y, card0y + 14 - y)
            r.put(x, y, NAVY if e == 0 else GOLD if e == 1 else (WALL3 if e > 1 else CUR))
    for (dx, dy) in ((4, 5), (5, 5), (4, 6), (5, 6), (3, 7), (6, 7), (4, 8), (5, 8), (4, 9), (5, 9)):
        r.put(card0x + dx, card0y + dy, WHITE if dy < 8 else EDGE)
    # right: floor-length drape tie of the next curtain panel peeking in + a star lamp
    for y in range(31, 58):
        r.put(100, y, NAVY); r.put(101, y, FOLD); r.put(102, y, NAVY)
    for dy, w in ((0, 2), (1, 3), (2, 4), (3, 3), (4, 2)):
        for dx in range(-w, w + 1):
            r.put(101 + dx, 26 + dy, GOLD2 if dy < 3 else GOLD)
    r.put(101, 25, GOLD2); r.put(101, 31, NAVY)
    r.rect(104, 46, 110, 47, GOLD2); r.hline(104, 110, 48, GOLD)
    candle(106, 45, 5)
    return r


def fan_up(r, xs, y0, y1, c, step, phase):
    for x in xs:
        if (x + phase) % step == 0:
            for y in range(y0, y1 + 1):
                r.put(x, y, c)


@tu
def parents_house_01():
    r = Room("parents_house_01")
    W1, W2 = (195, 255, 194, 255), (168, 222, 167, 255)
    BR, BRL, BRD, BRH = (81, 36, 14, 255), (165, 75, 29, 255), (135, 61, 24, 255), (181, 82, 32, 255)
    G1, G2, G3 = (167, 167, 167, 255), (193, 193, 194, 255), (207, 207, 208, 255)
    for xs in (LEFT, RIGHT):
        for x in xs:
            for y in range(0, 36):
                r.put(x, y, W2 if (x % 3) == 0 else W1)
            r.put(x, 36, BR)
            r.put(x, 37, G3); r.put(x, 38, (196, 196, 197, 255)); r.put(x, 39, (196, 196, 197, 255)); r.put(x, 40, BR)
            r.put(x, 41, (134, 134, 134, 255) if x % 3 == 0 else (155, 155, 155, 255))
            for y in range(42, 57):
                r.put(x, y, G1 if x % 3 == 0 else G2)
            r.put(x, 57, BR)
            for y in range(58, 96):
                r.put(x, y, r.get(30 if x < 0 else 60, y) if y not in range(61, 69) else BRD)
    # floor: the original's wide board bands (rows keep their colours), plank joints every ~34 px, staggered per band
    for xs in (LEFT, RIGHT):
        for x in xs:
            for y in range(58, 96):
                r.put(x, y, BRD if (y < 68 and x < 0) else r.get(0 if x < 0 else 95, y))
        for y in range(62, 96):
            band = y // 6
            for x in xs:
                if (x + 23 * band) % 34 == 0 and r.get(0, y) != BR:
                    r.put(x, y, BR)
    # bookcase to the left: its left side panel closes the case after 22 more columns of shelves
    for x in range(-22, 0):
        sx = (x + 40) % 20
        for y in range(11, 63):
            r.put(x, y, r.get(sx, y))
    for y in range(11, 63):
        r.put(-23, y, BR); r.put(-24, y, BRH if y > 14 else BR); r.put(-25, y, BRL if y > 14 else BR)
    r.hline(-25, -1, 11, BR); r.hline(-24, -1, 12, BRH)
    for y in range(12, 36):
        r.put(-26, y, W2)
    for y in range(63, 66):
        r.hline(-26, -24, y, BR if y == 63 else BRL)
    # window with a sill, two panes
    for y in range(6, 31):
        for x in range(-46, -33):
            e = min(x + 46, -34 - x, y - 6, 30 - y)
            r.put(x, y, BR if e == 0 else BRL if e == 1 else (135, 178, 134, 255))
    for y in range(7, 30):
        r.put(-40, y, BR); r.put(-39, y, BRL)
    r.hline(-45, -34, 18, BR); r.hline(-45, -34, 19, BRL)
    r.hline(-48, -32, 31, BR); r.hline(-48, -32, 32, BRH); r.hline(-48, -32, 33, BRL)
    # potted plant on the floor
    bx = -36
    r.hline(bx - 5, bx + 5, 71, BR)
    for k in range(7):
        w = 4 - k // 3
        r.hline(bx - w, bx + w, 72 + k, BRL if k else BR)
    for dx, dy in ((0, -1), (-2, -3), (2, -3), (-3, -6), (3, -6), (0, -5), (-1, -8), (1, -9), (0, -12), (-4, -10), (4, -9)):
        r.put(bx + dx, 70 + dy, (135, 178, 134, 255))
        r.put(bx + dx, 71 + dy, (168, 222, 167, 255))
    # right: the door/wardrobe continues for a few columns, then the room wall with a picture and a lamp
    for y in range(11, 74):
        for x in range(96, 100):
            c = BRH if 17 < y < 70 else BRL
            r.put(x, y, c)
        r.put(100, y, BR)
        r.put(101, y, BRD)
    r.hline(96, 100, 11, BR)
    # framed pictures on the stripy wall
    for (px, py, w, h) in ((104, 8, 6, 8), (104, 20, 7, 6)):
        for y in range(py, py + h):
            for x in range(px, px + w):
                e = min(x - px, px + w - 1 - x, y - py, py + h - 1 - y)
                r.put(x, y, BR if e == 0 else BRH if e == 1 else (BRL if (x + y) % 3 else BR))
    # floor lamp
    for y in range(40, 70):
        r.put(106, y, BR); r.put(107, y, BRH)
    for k in range(7):
        r.hline(103 - k // 3, 110 + k // 3 - 0, 34 + k, (255, 159, 35, 255) if k else BR)
    r.hline(103, 110, 70, BR); r.hline(104, 109, 71, BRL)
    return r


def frame_pic(r, x0, y0, w, h, fill, mark):
    BL = (61, 64, 255, 255)
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            e = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
            r.put(x, y, BL if e == 0 else fill if e == 1 else mark(x - x0, y - y0, fill))


@tu
def classroom_01():
    r = Room("classroom_01")
    CREAM, BL = (255, 247, 206, 255), (61, 64, 255, 255)
    OR, OR2, OR3 = (255, 174, 33, 255), (229, 168, 27, 255), (243, 165, 31, 255)
    TAN, TAN2 = (255, 210, 99, 255), (230, 182, 90, 255)
    FA, FB = (255, 247, 206, 255), (247, 231, 148, 255)
    WHITE, SKY, PINK, SAL, ROSE = (255, 255, 255, 255), (90, 206, 255, 255), (255, 206, 255, 255), (255, 134, 107, 255), (255, 134, 107, 255)
    GREEN = (49, 215, 107, 255)
    for xs in (LEFT, RIGHT):
        for x in xs:
            for y in range(0, 44):
                r.put(x, y, CREAM)
            for y in range(44, 46):
                r.put(x, y, BL if y == 44 else OR)
            for y in range(46, 52):
                r.put(x, y, OR2 if y < 50 else OR)
            r.put(x, 52, BL)
            for y in range(53, 70):
                r.put(x, y, r.snap(TAN) if (x // 5) % 2 == 0 else TAN2)
            r.put(x, 70, BL)
            for y in range(71, 96):
                u = (x - 48) * 60.0 / (y - 12)
                r.put(x, y, FA if int((u + 400) // 5.5) % 2 == 0 else FB)
            r.put(x, 71, FB if x % 2 else FA)
    # wall pictures (blue frames) over the cream wall, rows 0..17, like the original's gallery
    def mk_bars(a, b):
        return lambda x, y, f: (a if (x + y) % 5 in (0, 1) and 2 < y < 8 else b if y == 6 else f)
    def mk_dot(c):
        return lambda x, y, f: (c if (x in (3, 4) and 3 <= y <= 9) or (y == 6 and 2 <= x <= 6) else f)
    for (px, py, w, h, fill, mark) in (
            (-48, 2, 13, 10, PINK, mk_bars(WHITE, PINK)), (-30, 0, 9, 11, SAL, mk_dot(WHITE)), (-16, 4, 15, 8, SKY, mk_bars(WHITE, SKY)),
            (99, 3, 10, 12, WHITE, mk_dot(SAL))):
        frame_pic(r, px, py, w, h, fill, mark)
    # a window on the wall left of the board, panes transparent (they darken at night)
    for y in range(20, 40):
        for x in range(-50, -33):
            e = min(x + 50, -34 - x, y - 20, 39 - y)
            r.put(x, y, BL if e == 0 else OR if e == 1 else (0, 0, 0, 0) if False else SKY)
    for y in range(21, 39):
        r.put(-42, y, OR)
    r.hline(-49, -34, 29, OR)
    r.hline(-52, -32, 40, BL); r.hline(-52, -32, 41, OR); r.hline(-52, -32, 42, OR2)
    # bookshelf / globe on the right: a tall green board edge was already there; add a plant pot on the panel
    for y in range(28, 44):
        for x in range(100, 110):
            e = min(x - 100, 109 - x, y - 28, 43 - y)
            r.put(x, y, BL if e == 0 else OR if e == 1 else GREEN)
    r.hline(102, 108, 36, BL)
    return r


@tu
def mall_interior_01():
    r = Room("mall_interior_01")
    PINK, BLU, CREAM, LAV = (255, 151, 173, 255), (0, 0, 183, 255), (255, 244, 211, 255), (206, 197, 229, 255)
    LPINK, CYAN, WHITE = (255, 186, 173, 255), (102, 232, 255, 255), (255, 255, 255, 255)
    PB, PBL, PH = (255, 213, 211, 255), (205, 171, 169, 255), (255, 246, 246, 255)
    BASE1, BASE2 = (87, 143, 169, 255), (109, 178, 211, 255)
    F1, F2, F3 = (255, 178, 211, 255), (255, 213, 211, 255), (255, 151, 173, 255)
    for xs in (LEFT, RIGHT):
        for x in xs:
            for y in range(0, 19):
                r.put(x, y, PINK)
            for y in range(19, 21):
                r.put(x, y, BLU)
            for y in range(21, 40):
                r.put(x, y, CREAM)
            for y in (31, 32):
                r.put(x, y, LAV)
            # glass rail: period-8 balusters (read from the original's x 0..7)
            for y in range(34, 42):
                r.put(x, y, r.get(x % 8, y))
            # striped floor in perspective: bands run diagonally
            for y in range(42, 67):
                r.put(x, y, WHITE if int((x + 0.9 * y + 800) // 7) % 2 else CYAN)
            # pink floor with curved bands: shift the original's rows by the distance from the centre
            for y in range(67, 96):
                sy = min(95, y + int(abs(x - 48) * 0.0 + (0 if x >= 0 and x < 96 else 0)))
                r.put(x, y, r.get(0 if x < 0 else 95, min(95, max(67, y + (abs(x if x < 0 else x - 95) // 5)))))
        # roof ribs and a seam between ceiling panels
        for xr in range(-60, 130, 15):
            for y in range(0, 19):
                xx = xr - int(y * 0.7)
                if xx in xs:
                    r.put(xx, y, BLU)
        for x in xs:
            if x % 15 == 7:
                for y in range(8, 11):
                    r.put(x, y, LPINK)
    # tall decorative signs on the cornice wall (blue frame, orange / red face as in the original)
    def sign(x0, y0, w, h, face, face2):
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                e = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
                r.put(x, y, BLU if e == 0 else face2 if (e == 1 or (y - y0) % 5 == 0 and e > 1 and x > x0 + 3) else face)
    sign(-47, 22, 15, 13, (255, 255, 151, 255), (255, 201, 0, 255))
    sign(98, 22, 12, 13, (167, 255, 255, 255), (102, 232, 255, 255))
    # pillars
    def pillar(x0, w, y0, y1):
        for y in range(y0, y1 + 1):
            r.put(x0, y, BLU); r.put(x0 + w - 1, y, BLU)
            for x in range(x0 + 1, x0 + w - 1):
                r.put(x, y, PBL if x == x0 + 1 else PH if x == x0 + w - 2 else PB)
        r.hline(x0, x0 + w - 1, y0, BLU)
        for y in range(y1 + 1, y1 + 4):
            for x in range(x0 - 1, x0 + w + 1):
                e = min(x - x0 + 1, x0 + w - x, y - y1 - 1, y1 + 3 - y)
                r.put(x, y, BLU if e == 0 else BASE1 if x < x0 + w // 2 else BASE2)
    pillar(-36, 9, 42, 61)
    pillar(-18, 5, 44, 60)
    pillar(101, 5, 44, 60)
    pillar(104, 6, 44, 60)
    return r


def arch_window(r, x0, y0, w, h, frame, frame2, frame3):
    """Arched window with a 3 px stone frame and transparent pane (darkens at night with the others)."""
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            top = y - y0
            cx = x0 + (w - 1) / 2
            arch = 0
            if top < w // 2:
                dx = abs(x - cx)
                r_ = w / 2
                inside = (dx / r_) ** 2 + ((r_ - top) / r_) ** 2 <= 1.0
                if not inside:
                    continue
                inner = (dx / (r_ - 3)) ** 2 + ((r_ - top) / (r_ - 3)) ** 2 <= 1.0
            else:
                inner = x0 + 3 <= x <= x0 + w - 4
            e = min(x - x0, x0 + w - 1 - x)
            if inner and top >= 3 and e >= 3:
                r.put(x, y, (0, 0, 0, 0))
            else:
                r.put(x, y, frame if e == 0 or top == 0 else frame2 if e == 1 or top == 1 else frame3)


@tu
def homeworld_getaways_01():
    r = Room("homeworld_getaways_01")
    base_fill(r, (0, 4), (91, 95), pm=20, good=0.30, rows=(0, 63))
    base_fill(r, (0, 12), (84, 95), pm=30, good=0.10, rows=(64, 95))
    FR1, FR2, FR3 = (26, 37, 102, 255), (124, 121, 192, 255), (92, 85, 155, 255)
    arch_window(r, -35, 24, 26, 42, FR1, FR2, FR3)
    # planter bush on the floor next to the window, in the original's green and clay pot
    G1, G2, G3, OUT = (23, 152, 102, 255), (11, 99, 112, 255), (40, 255, 169, 255), (13, 28, 95, 255)
    POT, POT2 = (159, 95, 57, 255), (81, 53, 42, 255)
    def bush(cx, yb):
        for y in range(yb - 16, yb - 3):
            t = (y - (yb - 16)) / 12.0
            hw = 3 + int(5 * min(1, t * 1.6) - (2 if t > .9 else 0))
            for x in range(cx - hw, cx + hw + 1):
                e = min(x - (cx - hw), cx + hw - x)
                r.put(x, y, OUT if e == 0 or y == yb - 16 else G2 if x > cx + 1 else G1)
        for (dx, dy) in ((-2, -13), (1, -10), (-3, -8), (3, -6)):
            r.put(cx + dx, yb + dy, G3)
        for y in range(yb - 3, yb + 1):
            for x in range(cx - 3 + (y - yb + 3) // 2, cx + 4 - (y - yb + 3) // 2):
                r.put(x, y, POT2 if x == cx - 3 + (y - yb + 3) // 2 or y == yb else POT)
    bush(-4, 70)
    bush(103, 70)
    # a hanging lantern-banner on the wall between window and the next arch on the right
    def banner(x0, y0):
        for y in range(y0, y0 + 14):
            w = 5 - max(0, y - (y0 + 9))
            for x in range(x0 - w, x0 + w + 1):
                e = min(x - (x0 - w), x0 + w - x)
                r.put(x, y, FR1 if e == 0 or y == y0 else (234, 183, 0, 255) if (x + y) % 5 else (243, 217, 117, 255))
        r.vline(x0, y0 - 6, y0 - 1, FR1)
    banner(104, 20)
    banner(-18, 8)
    return r


@tu
def beach_01():
    """Starts from the existing grown file (sea / sand / sky are fine) and repaints the bottom-right corner:
    the blanket's diagonal edge keeps running down-right (1 px per row) with its checks, sand to its right."""
    import os
    from PIL import Image
    r = Room("beach_01")
    cur = Image.open(os.path.join(BG, "beach_01.png")).convert("RGBA")
    r.img.paste(cur.crop((0, 0, 51, 96)), (0, 0))
    r.img.paste(cur.crop((147, 0, 162, 96)), (147, 0))
    RED, WHITE = (130, 0, 40, 255), (255, 255, 255, 255)
    red = r.get(60, 90)
    white = (255, 255, 255, 255)
    sand_px = [c for c in (r.get(x, y) for x in range(10, 70) for y in range(68, 74)) if c[0] > 180 and c[2] < 160 and c[1] > 150]
    rng = random.Random(3)
    for y in range(70, 96):
        edge = y + 9
        for x in range(96, 111):
            if x <= edge:
                continue
            r.put(x, y, rng.choice(sand_px))
    # the blanket: checks of 14x8 px, sheared 1 px per row like the original's
    for y in range(72, 96):
        edge = y + 9
        for x in range(96, 111):
            if x <= edge:
                u = x - (y - 72) * 1.0
                v = (y - 72) // 8
                chk = (int((u + 400) // 14) + v) % 2
                r.put(x, y, white if chk else red)
    return r


def despeckle(name, passes=2, minsame=2, stars=False, rows=(0, 95), keep=None):
    """Texture-scale cleanup of an Efros-Leung/quilted extension: a pixel that has fewer than `minsame`
    same-coloured 8-neighbours takes the commonest neighbour colour (so noise merges into clusters like the original's).
    Only extension pixels change; every colour stays one that already exists."""
    import os
    import numpy as np
    from PIL import Image
    from collections import Counter
    path = os.path.join(BG, name + ".png")
    im = Image.open(path).convert("RGBA")
    a = np.array(im)
    orig = Image.open(os.path.join(HERE, "originals", name + ".png")).convert("RGBA")
    a[:, 51:147] = np.array(orig)
    ext = np.zeros((96, 162), bool)
    ext[:, :51] = True
    ext[:, 147:] = True
    ext[:rows[0]] = False
    ext[rows[1] + 1:] = False
    if keep is not None:
        ext &= ~keep(a)
    for _ in range(passes):
        b = a.copy()
        for y in range(96):
            for x in range(162):
                if not ext[y, x]:
                    continue
                c = tuple(a[y, x])
                nb = []
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if (dx or dy) and 0 <= y + dy < 96 and 0 <= x + dx < 162:
                            nb.append(tuple(a[y + dy, x + dx]))
                same = sum(1 for n in nb if n == c)
                if same < minsame:
                    b[y, x] = Counter(nb).most_common(1)[0][0]
        a = b
    a[:, 51:147] = np.array(orig)
    Image.fromarray(a, "RGBA").save(path)


def hub_fix(name="online_hub_01"):
    """Regrown hub: noise-merge the ext, then rebuild the neon grid: horizontal lines on the original's rows (44, 56,
    72/73, 89) in the original's per-row colour, plus perspective lines from the horizon in the extension."""
    import os
    import numpy as np
    from PIL import Image
    from collections import Counter
    import specs
    specs.ALL[name]()
    path = os.path.join(BG, name + ".png")
    orig = Image.open(os.path.join(HERE, "originals", name + ".png")).convert("RGBA")
    a = np.array(Image.open(path).convert("RGBA"))
    ext = [(y, x) for y in range(96) for x in list(range(0, 51)) + list(range(147, 162))]
    def cy(c): return c[1] > 200 and c[2] > 200 and c[0] < 160
    lines = {44, 56, 72, 73, 89}
    for y, x in ext:
        if cy(a[y, x]):
            nb = [tuple(a[y + dy, x + dx]) for dy in (-2, -1, 1, 2) for dx in (-1, 0, 1) if 0 <= y + dy < 96 and 0 <= x + dx < 162 and not cy(a[y + dy, x + dx]) and (y + dy) not in lines]
            a[y, x] = Counter(nb).most_common(1)[0][0] if nb else a[y, x]
    Image.fromarray(a, "RGBA").save(path)
    despeckle(name, 2, 3)
    a = np.array(Image.open(path).convert("RGBA"))
    for y in lines:
        for x in list(range(0, 51)) + list(range(147, 162)):
            a[y, x] = np.array(orig.getpixel((0 if x < 51 else 95, y)))
    # perspective lines: from the horizon (y=44) toward the bottom, same slope family as the original's
    for (x44, x95) in ((-10, -85), (-45, -145), (105, 150), (130, 215)):
        for y in range(45, 96):
            if y in lines:
                continue
            x = round(x44 + (x95 - x44) * (y - 44) / 51.0) + 51
            if 0 <= x < 162 and not (51 <= x < 147):
                a[y, x] = np.array(orig.getpixel((95, 56)))
    a[:, 51:147] = np.array(orig)
    Image.fromarray(a, "RGBA").save(path)


def snapc(r, c):
    return r.snap(c)


if __name__ == "__main__":
    for n in sys.argv[1:] or TU:
        finish(TU[n]())
        print("painted", n)
