"""paint_touchup.py: second pass over the weak home rooms (c_01, ex_01*, 10, cc_04, kitchen/bathroom cc_02/cc_03).
Coordinates in the helpers are ORIGINAL art px (x -51..-1 lens side, 96..110 right); original pixels are never touched."""
import random
import sys

import home_a_lib as hl

K = (46, 34, 47, 255)


def hsh(*a):
    return random.Random(repr(a)).random()


# ---------------------------------------------------------------------------------------------------- c_01
BR = {"b": (205, 104, 61, 255), "c": (164, 83, 49, 255), "l": (180, 87, 51, 255), "p": (206, 110, 63, 255),
      "n": (203, 111, 74, 255), "r": (199, 110, 70, 255), "m": (204, 105, 63, 255), "s": (189, 97, 66, 255),
      "g": (216, 131, 97, 255), "y": (203, 124, 93, 255), "x": (144, 70, 41, 255), "u": (187, 99, 65, 255)}
LEAF, LEAF2, LEAF3 = (131, 173, 87, 255), (164, 216, 109, 255), (79, 114, 118, 255)
TONES = "bbbbpnrmsuybb"

CL = [  # right strip clouds, 15 columns x rows 0..56, '.'=sky W=cloud ~=shade -=light shade
    "WWWWWWWWWWWWWWW", "WWWWWWWWWWWWWWW", "WWWWWWWWWWWWWWW", "WWWWWWWWWWWWWWW", "WWWWWWWWWWWWWW.",
    "WWWWWWWW.......", "...WW......WW..", "...............", "...............", "...............",
    "...............", "...............", "...............", "...............", "......-~~......",
    "~~~~~--~~~-....", "~~~~~~~~~~~---.", "~~~~~~~~~~~~---", "~~~~~~~~~~~~~~~", ".~~~~~~~~~~~...",
    "...~~~~~~~~....", ".....~~~WW~....", ".....WWWWWW....", "....WWWWWWWW...", "...WWWWWWWWWW..",
    "...WWWWWWWWW...", "..WWWWWWWWWWWW.", "WWWWWWWWWWWWWWW", "WWWWWWWWWWWWWWW", "WWWWWWWWWWWWWWW",
    "WWWWWWWWWWWWWWW", "WWWWWWWWWW.....", "WW........W....", "...............", "...............",
    "...............", "...............", "...............", "...............", "...............",
    "~~~~~~----.....", "~~~~~~~~~~~----", "~~~~~~~~~~~~~~~", "~~~~~~~~~~~~~~~", "...~~~~~~~~~~~~",
    "....-~~~~~~~...", "..............-", "...............", "...............", "...............",
    "...............", "...............", "...............", "...~~~~........", "..~~~~~~~~.....",
    "~~~~~~~~~~~~~~~", "~~~~~~~~~~~~~~~", "~~~~~~~~~~~~~~~",
]
CLC = {".": (224, 253, 255, 255), "W": (229, 255, 255, 255), "~": (158, 227, 235, 255), "-": (176, 237, 243, 255)}


def c01_left(r):
    J = 12  # vertical period of courses; courses run up-right (x + y const)
    # which bricks are missing / broken, which one carries the vine
    def course(x, y):
        return (x + y - 10) // J

    def joint_x(x, y):
        return 6 if course(x, y) % 2 == 0 else -1

    def brick_id(x, y):
        k = course(x, y)
        jx = joint_x(x, y)
        return (k, (x - jx) // 14)

    for x in range(-51, 0):
        for y in range(96):
            if y + x >= 70:
                continue  # floor part handled below
            on_diag = (x + y - 10) % J == 0
            k = course(x, y)
            jx = joint_x(x, y)
            vj = (x - jx) % 14 == 0
            bid = brick_id(x, y)
            missing = hsh("miss", bid) < 0.05 and x < -6 and x + y > 30 and y > 20
            c = BR[TONES[int(hsh("tone", bid) * len(TONES))]]
            if hsh("dark", bid) < 0.12:
                c = BR["c"]
            if on_diag or vj:
                c = K
            elif missing:
                c = (46, 34, 47, 255) if hsh("mx", bid) < 0.5 else BR["x"]
            else:
                # shade next to the lines, a highlight pixel under each course line
                left_dark = (x + 1 + y - 10) % J == 0 or (x + 1 - jx) % 14 == 0
                right_dark = (x - 1 + y - 10) % J == 0 or (x - 1 - jx) % 14 == 0
                if left_dark or right_dark:
                    c = BR["l"] if c != BR["c"] else BR["x"]
                elif (x * 7 + y * 3) % 23 == 0:
                    c = BR["g"] if hsh(x, y) < 0.5 else BR["y"]
            r.put(x + 51, y, c)
    # vine climbing a vertical joint
    vx = -22
    ytop = 4
    for y in range(ytop, 62 - vx // 4 if False else 66):
        x = vx + (1 if (y // 6) % 2 else 0) + (1 if (y // 11) % 2 else 0) * 0
        if y + x >= 68:
            continue
        r.put(x + 51, y, LEAF3)
        if y % 5 in (1, 2):
            dx = -2 if (y // 5) % 2 else 2
            r.put(x + dx + 51, y, LEAF)
            r.put(x + dx + (1 if dx > 0 else -1) + 51, y - 1, LEAF2 if y % 3 else LEAF)
    for y in range(ytop, 66, 2):
        pass


def c01_floor(r):
    # floor: horizontal courses every 7 rows (71, 78, 85, 92) below the wall/floor junction x + y = 70,
    # joints offset on every course
    for x in range(-51, 0):
        for y in range(96):
            if y + x < 70:
                continue
            row = y - 71
            if row < 0:
                c = BR["b"]
                if y + x == 70:
                    c = K
                r.put(x + 51, y, c)
                continue
            ci, ry = divmod(row, 7)
            if ry == 0:
                c = K
            else:
                jx = (ci * 5) % 11 - (row // 3)
                c = BR[TONES[int(hsh("ft", ci, (x - jx) // 11) * len(TONES))]]
                if ry == 1:
                    c = BR["g"] if hsh("fh", ci, x) < 0.3 else c
                if ry == 6:
                    c = BR["c"] if ci % 2 else BR["l"]
                if (x - jx) % 11 == 0 and ry < 6:
                    c = K
            r.put(x + 51, y, c)
    for y in range(96):
        if y + -1 == 70:
            pass


def c01_right(r):
    for dy, row in enumerate(CL):
        for dx, ch in enumerate(row):
            r.put(147 + dx, dy, CLC[ch])
    # keep the rainbow river flowing down-right below the horizon, as before
    o = r.o
    for xo in range(96, 111):
        x = xo + 51
        k = xo - 95
        r.put(x, 57, o(95, 57))
        for y in range(58, 96):
            yy = round(y - 0.6 * k)
            if yy < 59:
                yy = 59 + (58 - yy) % 8
            r.put(x, y, o(95 - (k % 3), yy))


def paint_c01(furn):
    r = hl.Room("c_01", furn)
    c01_left(r)
    c01_floor(r)
    c01_right(r)
    return r.save()


ROOMS = {"c_01": paint_c01}

# ---------------------------------------------------------------------------------------------------- ex_01 / ex_01_fs
def paint_ex(stem, furn):
    r = hl.Room(stem, furn)
    o = r.o
    floor, edge, wallhi = o(0, 95), (249, 160, 144, 255), (255, 202, 212, 255)
    pink_in, cream, dk = (252, 213, 206, 255), (246, 239, 233, 255), (251, 174, 168, 255)
    mat, heartc = (255, 221, 224, 255), (249, 190, 186, 255)

    def paper(xo, y):
        blk = xo // 10
        sh = int(hsh("sh", blk) * 10)
        return o(3 + (xo + sh) % 10, min(y, 50))

    def yd(xo):
        return 70 - xo
    for xo in range(-51, 0):
        d = -xo
        ty = round(51 + 0.6 * d)
        for y in range(96):
            if y > yd(xo):
                c = floor
            elif y == yd(xo):
                c = edge
            elif y >= yd(xo) - 2:
                c = dk if y == yd(xo) - 1 else pink_in
            else:
                c = paper(xo, y)
            r.put(xo + 51, y, c)
    # one more curtained pillar, drawn in the original's drape style: outlined panel, cream fold, scalloped hem
    for xo in range(-40, -29):
        i = xo + 40
        bottom = 56 + (3 if i in (2, 3, 7, 8) else 0) - (2 if i in (4, 5, 6) else 0)
        for y in range(0, bottom + 1):
            if i in (0, 10) or y == bottom:
                c = edge
            elif i in (1, 9):
                c = (255, 216, 220, 255)
            elif i in (2, 3, 4):
                c = cream
            else:
                c = pink_in if i < 8 else wallhi
            if y < 2:
                c = edge if y == 1 else c
            r.put(xo + 51, y, c)
    # framed picture on the wall between the pillar and the room corner
    x0, y0, w, h = -24, 12, 14, 18
    for y in range(y0, y0 + h):
        for xo in range(x0, x0 + w):
            e = min(xo - x0, x0 + w - 1 - xo, y - y0, y0 + h - 1 - y)
            if e == 0:
                c = edge
            elif e == 1:
                c = cream
            elif e == 2:
                c = (255, 241, 246, 255)
            else:
                hx, hy = xo - (x0 + 7), y - (y0 + 8)
                heart = (hy == -3 and abs(hx) in (1, 3)) or (hy == -2 and abs(hx) <= 3) or (hy == -1 and abs(hx) <= 2) or (hy == 0 and abs(hx) <= 1) or (hy == 1 and hx == 0)
                c = heartc if heart else mat
            r.put(xo + 51, y, c)
    for y in range(y0 + 1, y0 + h + 1):
        r.put(x0 + w + 51, y, dk)
    # small round table with a vase of a spray of flowers, in front of the wall
    tx0, tx1, ty = -22, -8, 70
    for xo in range(tx0, tx1 + 1):
        edge_x = xo in (tx0, tx1)
        r.put(xo + 51, ty, edge)
        r.put(xo + 51, ty + 1, edge if edge_x else wallhi)
        r.put(xo + 51, ty + 2, edge)
    for lx in (tx0 + 2, tx1 - 3):
        for y in range(ty + 3, 94):
            r.put(lx + 51, y, edge)
            r.put(lx + 52, y, pink_in)
    r.rect(tx0 + 4 + 51, 93, tx1 - 4 + 51, 94, dk) if False else None
    vx = -15
    for y in range(ty - 9, ty):
        wv = 2 if ty - y in (3, 4, 5, 6) else 1
        for dx in range(-wv, wv + 1):
            r.put(vx + dx + 51, y, edge if abs(dx) == wv else (cream if dx < 0 else pink_in))
    for dx in (-1, 0, 1):
        r.put(vx + dx + 51, ty - 10, edge)
    for (dx, dy) in ((0, -11), (-1, -12), (1, -12), (-2, -13), (2, -13), (0, -14), (-3, -12), (3, -12)):
        r.put(vx + dx + 51, ty + dy, dk)
        r.put(vx + dx + 51, ty + dy + 1, heartc) if abs(dx) < 3 else None
    # right strip: unchanged mirror of the pillar so the window sits between matching walls
    yb = 70
    edge_r = edge
    for xo in range(96, 111):
        k = xo - 96
        for y in range(96):
            sx = 12 - 1 - k if k < 12 else k - 12
            c = o(sx, y)
            if y >= yb - 2:
                ydr = yb + (k + 1)
                c = floor if y > ydr else (edge_r if y == ydr else o(sx, min(y, yb - 3)))
            r.put(xo + 51, y, c)
    return r.save()


# ---------------------------------------------------------------------------------------------------- 10 (line art)
def paint_10(furn):
    from home_a_lib import persp_window
    r = hl.Room("10", furn)
    W_, Kb = (255, 255, 255, 255), (0, 0, 0, 255)
    r.fill_left(lambda x, y: W_)
    r.fill_right(lambda x, y: W_)
    P_ = lambda xo, y: r.put(xo + 51, y, Kb)
    # side wall on the left: the door's baseboard is a pair of dotted diagonals (x+y = 68 and 70)
    for xo in range(-51, 0):
        for s_ in (68, 70):
            if 0 <= s_ - xo < 96:
                P_(xo, s_ - xo)
    # lintel of the door keeps rising to the wall's top edge: the original's two bands (rows 8 and 11 at x=0)
    for xo in range(-34, 1):
        for c in (8, 11):
            y = c - xo
            if 0 <= y < 96:
                P_(xo, y)
    # window in the side wall, on the door's perspective plane; frame is double-lined like the door frame
    persp_window(r, (77, -40), -46, -24, 14, 46, (Kb, W_), Kb, W_)
    for xo in range(-48, -21):
        yb = round(46 + (46 - -40) * 0 + (-24 - xo) * (46 + 40) / (77 + 24)) if False else None
    # sill: two lines under the window following the plane
    from home_a_lib import plane
    for xo in range(-48, -21):
        y = round(plane((77, -40), -24, 46, xo))
        P_(xo, y + 1)
        P_(xo, y + 3)
    # right: the back wall closes in a corner, hatch like the left one, then a side wall with its baseboard pair,
    # a lintel and a window on the mirrored plane
    cx = 97
    for y in range(0, 58):
        P_(cx, y)
    for xo in range(96, 99):
        P_(xo, 55); P_(xo, 57)
    for dy in range(0, 8):
        for dx in range(0, dy // 2 + 1):
            if (dx + dy) % 2 == 0:
                P_(cx - 1 - dx, 54 - dy + 7) if False else None
    for k, (hx0, hy) in enumerate(((95, 48), (94, 49), (93, 50), (92, 52), (92, 53), (91, 54))):
        pass
    for xo in range(96, 111):
        for s_ in (xo - cx + 57, xo - cx + 55):
            if xo >= cx and 0 <= s_ < 96:
                P_(xo, s_)
    # right lintel (mirror of the left one, rising toward the corner) and the side-wall window
    for xo in range(cx + 1, 111):
        for c in (8, 11):
            y = c + (xo - cx - 1) + 4
            if 0 <= y < 96:
                P_(xo, y)
    # window frame on the right wall (10 px wide), top and bottom edges falling away from the corner
    xa, xb = cx + 3, 110
    for xo in range(xa, xb + 1):
        t = 14 + (xo - xa)
        b = 40 + (xo - xa)
        for y in (t, t + 2, b, b - 2):
            P_(xo, y)
        for y in (t + (b - t) // 2,):
            P_(xo, y)
    for xo in (xa, xa + 2, xb):
        t = 14 + (xo - xa); b = 40 + (xo - xa)
        for y in range(t, b + 1):
            P_(xo, y)
    mx = (xa + xb) // 2
    for y in range(14 + (mx - xa), 40 + (mx - xa) + 1):
        P_(mx, y)
    # right-corner hatch triangle, same weight as the left corner's
    for (hx, hy) in ((95, 47), (94, 48), (96, 48), (93, 49), (95, 49), (92, 50), (94, 50), (91, 51), (93, 51), (95, 51),
                     (92, 52), (94, 52), (91, 53), (93, 53), (92, 54), (90, 54)):
        pass
    return r.save()


# ---------------------------------------------------------------------------------------------------- cc_04 floor
def paint_cc04(furn):
    """Keep the wall painted by paint_cc2 and redo the floor: every floor row of the room is exactly periodic in x
    (period 54, the parallelogram tiles), so the extension copies the empty furnishable room's own row, in phase."""
    import paint_cc2
    from widelib import EXT
    r = paint_cc2.paint("cc_04", furn)
    src = r.src
    for x in EXT:
        for y in range(58, 96):
            sx = x % 54
            r.put(x, y, src.getpixel((sx, y)))
    # the left wall base: baseboard row 57 / 58 line carries on (rows 56..57 are in the copied band already)
    return r.save()


# ---------------------------------------------------------------------------------------------------- flow synthesis
def flow(r, rows, wins, side, k=3, memory=6, seed=0):
    """Extend rows y0..y1 outward one column at a time (side 'l' or 'r'): pick the source column whose left/right
    neighbour best continues the previous column, among prop-free windows [(xa, xb), ...]; no stretching or periodic
    stamp (a short memory stops one column from repeating)."""
    import random as _r
    from widelib import EXT
    y0, y1 = rows
    rng = _r.Random(r.stem + side + str(seed))
    src = r.src
    col = lambda x: [src.getpixel((x, y)) for y in range(y0, y1 + 1)]
    def d(a, b):
        t = 0
        for p, q in zip(a, b):
            t += (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 + (p[3] - q[3]) ** 2
        return t
    cands = []
    for (xa, xb) in wins:
        cands += list(range(xa, xb + 1))
    prev = col(0) if side == "l" else col(95)
    xs = range(-1, -52, -1) if side == "l" else range(96, 111)
    recent = []
    for x in xs:
        # candidate c continues prev if col(c) resembles prev; the new column is the one beside c (outward)
        scored = []
        for c in cands:
            n = c - 1 if side == "l" else c + 1
            if not (0 <= n <= 95) or not any(xa <= n <= xb for xa, xb in wins):
                continue
            if n in recent:
                continue
            scored.append((d(col(c), prev), n))
        scored.sort()
        n = rng.choice(scored[:k])[1]
        recent = (recent + [n])[-memory:]
        cn = col(n)
        for i, y in enumerate(range(y0, y1 + 1)):
            r.put(x, y, cn[i])
        prev = cn


def clear_ext(r, rows):
    from widelib import EXT
    for x in EXT:
        for y in range(rows[0], rows[1] + 1):
            r.put(x, y, (0, 0, 0, 0))


def room_base(stem):
    from widelib import Room
    return Room(stem, False)


def row_texture(r, rows, refs, xs, seam_x, ymask=None):
    """Continue the wall's row structure: per row, the colour (or 2-colour checker, phase-locked to the seam column)
    that the clean reference columns `refs` show; rows where the references are cluttered fall back to the nearest
    clean row. Only horizontal bands + the original's own dither, no random noise."""
    from collections import Counter
    info = {}
    for y in range(rows[0], rows[1] + 1):
        cs = [r.src.getpixel((x, y)) for x in refs]
        cnt = Counter(cs).most_common(2)
        info[y] = cnt
    for x in xs:
        for y in range(rows[0], rows[1] + 1):
            cnt = info[y]
            if len(cnt) == 2 and cnt[1][1] >= len(refs) // 3:
                a, bb = cnt[0][0], cnt[1][0]
                ph = (seam_x + y) % 2
                c = a if (x + y) % 2 == ph else bb
            else:
                c = cnt[0][0]
            r.put(x, y, c)


def sconce(r, x, y, out, mid, lit, glow):
    """Wall candle sconce: bracket, candle, flame."""
    for dy in range(0, 3):
        r.put(x - 1, y + 6 + dy, out); r.put(x + 1, y + 6 + dy, out)
    for dx in (-2, -1, 0, 1, 2):
        r.put(x + dx, y + 5, out)
    r.put(x, y + 6, mid)
    for dy in range(1, 5):
        r.put(x - 1, y + dy, out); r.put(x + 1, y + dy, out); r.put(x, y + dy, glow)
    r.put(x, y, lit); r.put(x, y - 1, lit)


def _finish(r):
    return r.save()


def kitchen_cc_03(furn=False):
    import paint_rooms
    r = paint_rooms.paint("kitchen_cc_03")
    from widelib import LEFT, RIGHT, frame
    # wall: the original's horizontal bands with their own 2-colour dither. Rows 0..42 come from the clean right-hand
    # columns 88..91, rows 43..56 from the clean left columns 0..1; phase-locked to each seam.
    row_texture(r, (0, 56), (0, 1), list(LEFT), -1)
    row_texture(r, (0, 56), (93, 94, 95), list(RIGHT), 96)
    # floor: row bands of the original floor plus its diagonal tile joints running in perspective
    from collections import Counter
    for xs, win in ((LEFT, (0, 1)), (RIGHT, (94, 95))):
        for y in range(58, 96):
            cs = Counter(r.src.getpixel((xx, y)) for xx in range(win[0], win[1] + 1)).most_common(1)[0][0]
            for x in xs:
                r.put(x, y, cs)
    joint = (r.src.getpixel((7, 61)))
    lite = (r.src.getpixel((0, 70)))
    for x in LEFT:
        for y in range(62, 96):
            if (x + y * 1) % 15 == 0:
                r.put(x, y, joint)
    for x in RIGHT:
        for y in range(62, 96):
            if (x - y * 1) % 15 == 0:
                r.put(x, y, joint)
    # window as before (re-drawn on the new wall), plus a pair of candle sconces and a dark picture frame
    from widelib import window
    window(r, -34, 10, 24, 24, r.get(12, 0), (113, 76, 88, 255) if False else r.get(0, 12), r.get(0, 12), pane=(0, 0, 0, 0), sill=r.get(0, 12), shade=r.get(12, 0))
    K0, M0 = (0, 0, 0, 255), (45, 44, 45, 255)
    red, redh = (89, 0, 0, 255), (135, 28, 28, 255)
    frame(r, 100, 16, 11, 15, K0, M0, red, None)
    for y in range(20, 28):
        r.put(104, y, redh); r.put(105, y, redh)
    sconce(r, 8 - 51 + 51 + (-1), 0, K0, M0, (227, 206, 98, 255), redh) if False else None
    sconce(r, -8, 24, K0, M0, (227, 206, 98, 255), red)
    sconce(r, 104, 40, K0, M0, (227, 206, 98, 255), red)
    return _finish(r)


def bathroom_cc_03(furn=False):
    import paint_rooms
    r = paint_rooms.paint("bathroom_cc_03")
    from widelib import LEFT, RIGHT, window, frame, EXT
    # wall: the original's 12-px grid of mauve tiles (joint columns 56..58 + horizontal grooves), rebuilt from the
    # rows' own wall colours so no chandelier/mirror/towel is copied
    from collections import Counter
    WALL = {(113, 76, 88, 255), (105, 68, 79, 255), (91, 53, 65, 255)}
    def clean(c):
        return c in WALL or c[:3] == (0, 0, 0) and False
    plain, jt = {}, {}
    for y in range(0, 45):
        cs = [r.src.getpixel((x, y)) for x in range(46, 81) if r.src.getpixel((x, y)) in WALL]
        plain[y] = Counter(cs).most_common(1)[0][0]
        js = [r.src.getpixel((x, y)) for x in (56, 57, 58)]
        jt[y] = js if all(c in WALL for c in js) else None
    last = None
    for y in range(0, 45):
        if jt[y]:
            last = jt[y]
        elif last:
            jt[y] = last
    for y in range(44, -1, -1):
        if jt[y] is None:
            jt[y] = jt[y + 1]
    for x in EXT:
        k = (x - 56) % 12
        for y in range(0, 45):
            r.put(x, y, jt[y][k] if k < 3 else plain[y])
    # wainscot, skirting and the floor's first rows: columns 14..19 of the original tile with period 6 (rows 45..62)
    for x in EXT:
        for y in range(45, 68):
            r.put(x, y, r.src.getpixel((14 + (x - 14) % 6, y)))
    flow(r, (68, 95), [(80, 95)], "l", k=3, memory=7)
    flow(r, (68, 95), [(80, 95)], "r", k=3, memory=7)
    out, g1 = r.get(-1 + 51 - 51 + 56, 3), r.get(60, 3)
    K0, M0 = (0, 0, 0, 255), (45, 44, 45, 255)
    window(r, -34, 10, 22, 26, K0, M0, K0, pane=(0, 0, 0, 0), sill=M0, shade=K0)
    sconce(r, -8, 26, K0, M0, (227, 206, 98, 255), (89, 0, 0, 255))
    frame(r, 100, 16, 10, 14, K0, M0, (113, 76, 88, 255), None)
    for y in range(19, 27):
        for x in (103, 104, 105):
            r.put(x, y, (137, 36, 32, 255) if x == 104 else (80, 15, 20, 255))
    return _finish(r)


def mushroom_room(stem, wall_parts, floor_win, fy, props):
    import paint_rooms
    r = paint_rooms.paint(stem)
    for side in ("l", "r"):
        for rows, win in wall_parts[side]:
            flow(r, rows, [win], side, k=2, memory=4)
        flow(r, (fy, 95), [floor_win[side][1]], side, k=1, memory=3)
    props(r)
    return _finish(r)


def kitchen_cc_02(furn=False):
    from widelib import window, shelf
    def props(r):
        wood, dk = r.get(80, 50), r.get(50, 60)
        dkr, mid = (78, 29, 24, 255), (103, 43, 28, 255)
        window(r, -34, 8, 22, 24, dkr, mid, dkr, pane=(0, 0, 0, 0), sill=wood, shade=dk, round_=True)
        iron = (64, 30, 29, 255)
        for x in range(-46, -35):
            r.put(x, 30, iron)
        for x in (-45, -41, -37):
            for y in (31, 32, 33):
                r.put(x, y, iron)
            for dx in (-1, 0, 1):
                r.put(x + dx, 34, iron); r.put(x + dx, 35, (109, 70, 86, 255))
        shelf(r, 98, 110, 36, dkr, wood, dk)
        for k in range(100, 108, 3):
            for y in (31, 32, 33, 34, 35):
                r.put(k, y, (150, 121, 127, 255) if y > 33 else dkr)
    return mushroom_room("kitchen_cc_02", {"l": [((0, 32), (0, 10)), ((33, 59), (38, 46))], "r": [((0, 59), (84, 95))]},
                         {"l": (66, (0, 30)), "r": (66, (60, 95))}, 61, props)


def bathroom_cc_02(furn=False):
    from widelib import window, shelf
    def props(r):
        dk = (46, 34, 47, 255)
        dkr = (64, 30, 29, 255)
        window(r, -34, 8, 22, 22, dkr, (106, 38, 18, 255), dkr, pane=(0, 0, 0, 0), sill=(106, 47, 40, 255), shade=dkr, round_=True)
        shelf(r, 98, 110, 38, dkr, r.get(2, 50), (106, 47, 40, 255))
        for (x, y) in ((103, 36), (104, 36), (102, 37), (103, 37), (104, 37), (105, 37)):
            r.put(x, y, (229, 237, 243, 255) if y == 36 else (190, 40, 50, 255))
        for y in range(8, 20):
            for x in range(-12, -7):
                r.put(x, y, (229, 237, 243, 255) if y < 17 else (205, 215, 225, 255))
        r.put(-10, 7, dkr)
    return mushroom_room("bathroom_cc_02", {"l": [((0, 59), (0, 5))], "r": [((0, 47), (82, 95)), ((48, 59), (82, 88))]},
                         {"l": (78, (0, 60)), "r": (78, (60, 95))}, 61, props)


ROOMS.update({"kitchen_cc_02": kitchen_cc_02, "bathroom_cc_02": bathroom_cc_02, "bathroom_cc_03": bathroom_cc_03, "kitchen_cc_03": kitchen_cc_03, "cc_04": paint_cc04, "10": paint_10, "ex_01": lambda f: paint_ex("ex_01", f), "ex_01_fs": lambda f: paint_ex("ex_01_fs", f)})

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for stem in args:
        for furn in ([True] if "--furnishable" in sys.argv else [False]):
            print(ROOMS[stem](furn))
