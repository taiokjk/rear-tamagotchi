"""paint_bath.py: the five bathrooms as ONE wide room (helpers in widelib.py).

The 96 px originals show an alcove: the tub sits between two short side walls. The wide versions read that
alcove as a recess in the room's front wall, so the side walls' front edges become corners and the room's
own wall (same tiles/boards, same cadence, same skirting rows as the side walls' front ends) carries on to
both picture edges, with the floor bands and perspective joints continuing under it. New furniture stands
in the extensions; the play-zone floor (x 0..110, y 60..90) stays clear.
Coordinates are ORIGINAL art px (x -51..-1 lens side, 96..110 right); original pixels are never touched."""
import random
import sys

from widelib import Room, CLEAR, LEFT, RIGHT, EXT, H


def hsh(*a):
    return random.Random(repr(a)).random()


def spr(r, x0, y0, art, keys):
    """ASCII sprite; '.' and ' ' are transparent."""
    for dy, row in enumerate(art.strip("\n").split("\n")):
        for dx, ch in enumerate(row):
            if ch in keys:
                r.put(x0 + dx, y0 + dy, keys[ch])


def persp_x(vp, xb, y):
    vx, vy = vp
    return vx + (xb - vx) * (y - vy) / (95 - vy)


def cur(r, x, y):
    return r.img.getpixel((x + 51, y))


def synth(r, region, srcs, bw=6, bh=6, ov=2, ylock=None, keep=3, seed="s"):
    """Patch-based texture synthesis (image quilting without min-cut). Every extension pixel with region(x, y)
    is painted block by block, working outward from the seams; each block is copied from a prop-free source
    rect of the original (srcs = [(x0, y0, x1, y1)]) chosen so its overlap band matches what is already painted
    (including the original next to the seam). ylock: None (any source row), 0 (same row) or a period P (source row
    in phase with the target row) for row-structured textures."""
    rng = random.Random(seed)
    src = r.orig.convert("RGB")
    painted = set()

    def known(x, y):
        if 0 <= x < 96:
            return True
        return (x, y) in painted

    def val(x, y):
        return cur(r, x, y)[:3]

    jobs = []
    for side, xs in (("L", range(-1, -52, -bw)), ("R", range(96, 111, bw))):
        for x0 in xs:
            for y0 in range(0, H, bh):
                jobs.append((side, x0, y0))
    for side, bx, by in jobs:
        cols = [bx - i for i in range(bw)] if side == "L" else [bx + i for i in range(bw)]
        cols = [c for c in cols if c in LEFT or c in RIGHT]
        rows = [y for y in range(by, min(H, by + bh))]
        cells = [(x, y) for x in cols for y in rows if region(x, y)]
        if not cells:
            continue
        # overlap: already-known pixels adjacent to the block (towards the seam and above)
        ovl = []
        for (x, y) in cells:
            for k in range(1, ov + 1):
                nx = x + k if side == "L" else x - k
                if nx not in [c for c in cols] and known(nx, y):
                    ovl.append((x, y, nx, y))
                ny = y - k
                if ny >= 0 and ny not in rows and known(x, ny):
                    ovl.append((x, y, x, ny))
        cands = []
        for (sx0, sy0, sx1, sy1) in srcs:
            for dy_ in range(sy0 - by, sy1 - by - len(rows) + 2):
                if ylock == 0 and dy_ != 0:
                    continue
                if ylock and dy_ % ylock:
                    continue
                if side == "L":
                    dxs = range(sx0 - min(cols), sx1 - max(cols) + 1)
                else:
                    dxs = range(sx0 - min(cols), sx1 - max(cols) + 1)
                for dx_ in dxs:
                    cost = 0
                    for (x, y, kx, ky) in ovl:
                        sx, sy = kx + dx_, ky + dy_
                        if 0 <= sx < 96 and 0 <= sy < H:
                            a = src.getpixel((sx, sy)); b = val(kx, ky)
                            cost += (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2
                    cands.append((cost, dx_, dy_))
        if not cands:
            continue
        cands.sort()
        _, dx_, dy_ = cands[rng.randint(0, min(keep, len(cands)) - 1)]
        for (x, y) in cells:
            r.put(x, y, r.orig.getpixel((x + dx_, y + dy_)))
            painted.add((x, y))


def phase_rows(r, y0, y1, x0, x1, P, anchor=0):
    """Per row, the most common colour at each phase (x - anchor) % P inside x0..x1 of the original: the clean
    repeating pattern of a wall (props vote themselves out)."""
    from collections import Counter
    out = {}
    for y in range(y0, y1 + 1):
        out[y] = []
        for ph in range(P):
            cnt = Counter(r.orig.getpixel((x, y)) for x in range(x0, x1 + 1) if (x - anchor) % P == ph)
            out[y].append(cnt.most_common(1)[0][0])
    return out


# ------------------------------------------------------------------------------------------------- bathroom_01
B1 = dict(a=(57, 105, 156), b=(213, 250, 255), c=(199, 231, 255), d=(214, 240, 255), e=(148, 234, 246),
          f=(255, 255, 255), g=(255, 196, 35), h=(205, 157, 28), i=(205, 205, 205), j=(255, 178, 0),
          k=(173, 214, 255), l=(239, 247, 255), m=(131, 182, 255), n=(171, 200, 205), o=(159, 185, 205),
          q=(193, 219, 255), r=(118, 188, 197), s=(154, 190, 227), t=(239, 246, 255), u=(255, 244, 216),
          v=(173, 164, 178), w=(173, 164, 64), x=(198, 224, 255), y=(71, 153, 255), z=(59, 146, 255),
          A=(232, 247, 255), B=(228, 242, 255), C=(215, 243, 252), D=(181, 217, 255), E=(137, 160, 164),
          F=(52, 151, 164), H=(164, 164, 164), I=(82, 234, 255), J=(227, 239, 255), K=(225, 154, 126),
          L=(65, 188, 205), M=(105, 146, 205), N=(146, 199, 255))
B1 = {k: v + (255,) for k, v in B1.items()}


def tiled_front_wall(r, P, xs, top=66, accent=0.13, seed="w", ticks=True):
    """Front wall: 8 px tiles on the original grout cadence (x % 8 == 0, y % 8 == 0), trim rows 0..3, a light
    row above the skirting, skirting rows top..top+4 (outline, 3 x blue, outline)."""
    for x in xs:
        for y in range(top + 5):
            if y < 2 or y == 3:
                c = P["a"]
            elif y == 2:
                c = P["c"] if x % 8 == 0 else P["b"]
            elif y < top - 1:
                if x % 8 == 0 or y % 8 == 0:
                    c = P["c"]
                else:
                    c = P["d"] if hsh(seed, x // 8, y // 8) < accent else P["b"]
            elif y == top - 1:
                c = P["B"] if x % 8 == 0 else P["A"]
            elif y in (top, top + 4):
                c = P["a"]
            else:
                c = P["a"] if ticks and x % 14 == 9 else P["m"]
            r.put(x, y, c)


def b01_floor(r, P, xs, y0):
    rows = {78: "I", 79: "m", 80: "f", 91: "m", 92: "f"}
    for x in xs:
        for y in range(y0, H):
            r.put(x, y, P[rows.get(y, "b")])
    vp = (46, 23)
    for xb in (-34, -75, 130):
        for y in range(y0, H):
            x = round(persp_x(vp, xb, y))
            for dx, ch in ((-1, "I"), (0, "m"), (1, "f")):
                if x + dx in xs:
                    r.put(x + dx, y, P[ch])


def towel_shelf(r, P, x0, y0, y1):
    """Open shelf unit standing on the floor: x0..x0+11, top board at y0, feet down to y1."""
    w = 12
    for y in range(y0, y1 - 2):
        for dx in range(w):
            x = x0 + dx
            if dx in (0, w - 1):
                c = P["a"]
            elif dx == 1:
                c = P["k"]
            elif dx == w - 2:
                c = P["m"]
            else:
                c = P["x"] if dx == 2 or y in (y0 + 3,) else P["c"]
            r.put(x, y, c)
    shelves = [y0, y0 + 14, y0 + 28, y1 - 6]
    for sy in shelves:
        r.hline(x0, x0 + w - 1, sy, P["a"])
        r.hline(x0 + 1, x0 + w - 2, sy + 1, P["k"])
        r.hline(x0, x0 + w - 1, sy + 2, P["a"])
        r.hline(x0 + 2, x0 + w - 3, sy + 3, P["x"])
    for y in range(y1 - 3, y1 + 1):
        for dx in (0, 1, w - 2, w - 1):
            r.put(x0 + dx, y, P["a"] if dx in (0, w - 1) or y == y1 else P["m"])
    r.hline(x0 - 1, x0 + w, y1 + 1, P["c"])
    ix = x0 + 2
    # top compartment: folded towels
    stack = ["aaaaaaa", "yyyyyyy", "zzzzzzz", "aaaaaaa", "uuuuuuu", "KKKKKKK", "aaaaaaa", "fffffff", "iiiiiii"]
    for k, row in enumerate(stack):
        spr(r, ix, shelves[1] - len(stack) + k, row, P)
        r.put(ix, shelves[1] - len(stack) + k, P["a"])
        r.put(ix + 6, shelves[1] - len(stack) + k, P["a"])
    # middle: rolled towels seen end-on
    roll = """
.aaa.
aymya
amfma
aymya
.aaa."""
    spr(r, ix - 1, shelves[2] - 5, roll, P)
    spr(r, ix + 3, shelves[2] - 5, roll, P)
    spr(r, ix + 1, shelves[2] - 9, roll.replace("y", "K").replace("m", "u"), P)
    # bottom: toilet rolls
    tp = """
aaa
fif
fif
fia
aaa"""
    for k, dx in enumerate((0, 3, 6)):
        spr(r, ix + dx - (1 if k == 0 else 0), shelves[3] - 5, tp, P)
    spr(r, ix + 2, shelves[3] - 9, tp, P)


def potted_plant(r, P, x, ybase, tall=9):
    pot = """
.aaaaa.
aKKKKKa
.aKKKa.
.aKKKa.
..aaa.."""
    spr(r, x - 3, ybase - 4, pot, P)
    big = """
....F.....
...FLF..F.
.F.FLF.FLF
FLF.FLFLF.
.FLF.FLF..
..FLFLF.F.
F..FLLF.LF
LF..FLF.F.
.LFFLF.F..
..FLLLF...
...FLF...."""
    small = """
..F..F.
.FLF.LF
FLF.FLF
.FLFLF.
..FLLF.
...FLF."""
    art = big if tall > 7 else small
    n = len(art.strip("\n").split("\n"))
    w = len(art.strip("\n").split("\n")[0])
    spr(r, x - w // 2, ybase - 4 - n, art, P)


def vanity(r, P, x0, ytop, ybot):
    """Sink cabinet seen from the front and a little above: x0..x0+21, counter top at ytop, feet at ybot."""
    w = 22
    # counter top (seen from above), front edge, cabinet
    r.hline(x0, x0 + w - 1, ytop, P["a"])
    for y in (ytop + 1, ytop + 2, ytop + 3):
        r.hline(x0, x0 + w - 1, y, P["l"])
        r.put(x0, y, P["a"]); r.put(x0 + w - 1, y, P["a"])
    r.hline(x0, x0 + w - 1, ytop + 4, P["a"])
    r.hline(x0 + 1, x0 + w - 2, ytop + 5, P["k"])
    r.hline(x0, x0 + w - 1, ytop + 6, P["a"])
    # basin inset into the counter
    spr(r, x0 + 6, ytop + 1, """
.aaaaaaaa.
asskkkkkka
.aaaaaaaa.""", P)
    # tap
    spr(r, x0 + 9, ytop - 4, """
.aa.
aiia
.ai.
.aHa
.aHa""", P)
    for y in range(ytop + 7, ybot - 1):
        for dx in range(w):
            x = x0 + dx
            if dx in (0, w - 1, w // 2):
                c = P["a"]
            elif dx in (1, w // 2 + 1):
                c = P["t"]
            elif dx in (w // 2 - 1, w - 2):
                c = P["D"]
            elif y in (ytop + 8, ybot - 3):
                c = P["q"]
            else:
                c = P["f"]
            r.put(x, y, c)
    r.hline(x0, x0 + w - 1, ybot - 2, P["a"])
    r.hline(x0 + 1, x0 + w - 2, ybot - 1, P["M"])
    r.put(x0, ybot - 1, P["a"]); r.put(x0 + w - 1, ybot - 1, P["a"])
    r.hline(x0, x0 + 2, ybot, P["a"]); r.hline(x0 + w - 3, x0 + w - 1, ybot, P["a"])
    r.hline(x0 + 3, x0 + w - 4, ybot, P["x"])
    r.hline(x0 - 1, x0 + w, ybot + 1, P["c"])
    # knobs
    ky = (ytop + 7 + ybot - 2) // 2
    for kx in (x0 + w // 2 - 3, x0 + w // 2 + 3):
        r.put(kx, ky, P["j"]); r.put(kx, ky + 1, P["h"])
    # toothbrush cup and soap
    spr(r, x0 + 2, ytop - 6, """
..y.K
..y.K
.aaaaa
.arrra
.aFFFa
..aaa""", P)
    spr(r, x0 + 16, ytop - 5, """
..a..
.aaa.
agggа
agjga
ahhha""".replace("а", "a"), P)


def laundry_basket(r, P, x0, ytop, ybot):
    w = 9
    spr(r, x0 + 1, ytop - 3, """
..aaa...
.ayyya..
.ayyyaKa
aaffyaKa""", P)
    for y in range(ytop + 1, ybot):
        for dx in range(w):
            if dx in (0, w - 1):
                c = P["a"]
            elif y == ytop + 1 or y == ybot - 1:
                c = P["a"] if y == ybot - 1 else P["g"]
            else:
                c = P["g"] if (dx + y) % 3 == 0 else P["h"] if (dx - y) % 3 == 0 else P["j"]
            r.put(x0 + dx, y, c)
    r.hline(x0, x0 + w - 1, ytop, P["a"])
    r.hline(x0 - 1, x0 + w, ybot, P["c"])


def window_b01(r, P, x0, y0, w, h):
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            e = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
            r.put(x, y, P["a"] if e == 0 else P["f"] if e == 1 else CLEAR)
    for y in range(y0 + 1, y0 + h - 1):
        r.put(x0 + w // 2, y, P["f"])
    for x in range(x0 + 1, x0 + w - 1):
        r.put(x, y0 + h // 2, P["f"])
    # inner frame shade along the top/left of each pane
    for y in range(y0 + 2, y0 + h - 2):
        if y not in (y0 + h // 2,):
            r.put(x0 + 2, y, P["D"])
            r.put(x0 + w // 2 + 1, y, P["D"])
    # sill
    r.hline(x0 - 2, x0 + w + 1, y0 + h, P["a"])
    r.hline(x0 - 2, x0 + w + 1, y0 + h + 1, P["l"])
    r.hline(x0 - 2, x0 + w + 1, y0 + h + 2, P["a"])
    r.hline(x0 - 1, x0 + w + 2, y0 + h + 3, P["n"])


def bath_mat(r, P, x0, y0, w, h):
    """Rounded fluffy mat lying on the floor (seen from above at an angle): outline, light rim, tufted middle."""
    cx, cy = x0 + (w - 1) / 2, y0 + (h - 1) / 2
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            dx, dy = abs(x - cx) / (w / 2), abs(y - cy) / (h / 2)
            if dx ** 8 + dy ** 8 > 1.0:
                continue
            inner = ((x - cx) / (w / 2 - 1)) ** 8 + ((y - cy) / (h / 2 - 1)) ** 8
            if inner > 1.0:
                c = P["a"]
            elif ((x - cx) / (w / 2 - 2)) ** 8 + ((y - cy) / (h / 2 - 2)) ** 8 > 1.0:
                c = P["N"]
            else:
                c = P["m"] if (x + 2 * y) % 5 == 0 else P["N"] if (x + y) % 2 else P["D"]
            r.put(x, y, c)
    for x in range(x0 + 2, x0 + w - 2):
        r.put(x, y0 + h, P["c"])


def bathroom_01(r):
    P = B1
    tiled_front_wall(r, P, EXT)
    b01_floor(r, P, EXT, 71)
    # corners where the alcove's side walls meet the room's front wall
    r.vline(-1, 0, 70, P["a"])
    r.vline(-2, 4, 64, P["C"])
    r.vline(96, 0, 70, P["a"])
    r.vline(97, 4, 64, P["C"])
    # left: window over a vanity, towel shelf, laundry basket, bath mat
    window_b01(r, P, -31, 9, 17, 22)
    vanity(r, P, -33, 47, 74)
    towel_shelf(r, P, -50, 30, 75)
    potted_plant(r, P, -44, 29)
    laundry_basket(r, P, -11, 64, 76)
    bath_mat(r, P, -32, 81, 20, 7)
    # right: small shelf with a plant and a towel bar
    r.hline(99, 109, 26, P["a"]); r.hline(99, 109, 27, P["k"]); r.hline(99, 109, 28, P["a"])
    r.hline(100, 108, 29, P["n"])
    potted_plant(r, P, 103, 25, tall=7)
    spr(r, 107, 21, """
.a.
aga
aja
aja
aaa""", P)
    r.hline(99, 109, 38, P["a"]); r.hline(99, 109, 39, P["i"])
    r.put(99, 40, P["a"]); r.put(109, 40, P["a"])
    spr(r, 101, 39, """
aaaaaaa
ayyyyya
ayyyyya
affffya
ayyyyya
ayyyyya
ayyyyya
azzzzza
afafafa""", P)
    return r


# ------------------------------------------------------------------------------------------ animal_bathroom_01
def animal_floor(r, P, xs):
    """Floor rows 58..95: tile fill, joint pairs (blue, white) at the original rows, the fan of joints carried on
    at the original slopes, and the window glare that slides off the original's left edge."""
    joints = (62, 68, 77, 87)
    for x in xs:
        for y in range(58, H):
            start = 3 - (y - 64)
            g = x - start
            glare = 58 <= y <= 86 and 0 <= g <= 13
            mid = glare and 5 <= g <= 8
            if y in joints:
                c = (174, 207, 255) if mid else (155, 196, 255) if glare else P["m"]
            elif y - 1 in joints:
                c = P["f"]
            else:
                c = (227, 251, 255) if mid else (221, 250, 255) if glare else P["b"]
            r.put(x, y, c + (255,) if len(c) == 3 else c)
    for x58, slope in ((7, -1.0), (-24, -1.55), (-62, -2.3), (88, 1.0), (121, 1.55)):
        for y in range(58, H):
            x = round(x58 + slope * (y - 58))
            if y in joints or y - 1 in joints:
                continue
            for dx, ch in ((0, "m"), (1, "f")):
                if x + dx in xs:
                    r.put(x + dx, y, P[ch])


def bucket(r, P, x0, ytop):
    spr(r, x0, ytop - 3, """
..aaaaa..
.a.....a.
a.......a
aaaaaaaaa
alNNNNNma
alNNNNNma
.aNNNNma.
.aNNNNma.
.aNNNNma.
..aaaaa..""", P)
    r.hline(x0, x0 + 8, ytop + 7, P["c"])


def animal_bathroom_01(r):
    P = B1
    tiled_front_wall(r, P, EXT, top=53, seed="an", ticks=False)
    animal_floor(r, P, EXT)
    window_b01(r, P, -31, 5, 17, 19)
    vanity(r, P, -34, 37, 61)
    towel_shelf(r, P, -50, 17, 62)
    bucket(r, P, -10, 55)
    # brush and bottle on top of the shelf unit
    spr(r, -48, 11, """
.a...aa.
aua..aNa
aua..aNa
aua.aNNa
aaa.aNNa
aaa.aaaa""", P)
    # right: shelf with bottles, hook with a lead and a towel
    r.hline(99, 109, 22, P["a"]); r.hline(99, 109, 23, P["k"]); r.hline(99, 109, 24, P["a"])
    r.hline(100, 108, 25, P["c"])
    spr(r, 100, 16, """
.aa..a...
.aa.aua..
aNNaauaa.
aNNaauama
aNNaauama
aaaaaaaaa""", P)
    r.hline(99, 109, 33, P["a"]); r.hline(99, 109, 34, P["l"])
    r.put(99, 35, P["a"]); r.put(109, 35, P["a"])
    spr(r, 101, 34, """
aaaaaaa
auuuuua
auuuuua
auwuwua
auuuuua
auuuuua
auuuuua
awuwuwa
aaaaaaa""", P)
    return r


# ---------------------------------------------------------------------------------------------- bathroom_cc_01
C1 = dict(a=(143, 248, 226), b=(237, 128, 153), c=(255, 255, 255), d=(155, 171, 178), e=(11, 94, 101),
          f=(143, 211, 255), g=(171, 148, 122), h=(207, 101, 127), i=(76, 62, 36), j=(199, 220, 208),
          k=(98, 85, 101), l=(14, 175, 155), m=(11, 138, 143), n=(72, 74, 119), p=(253, 203, 176),
          q=(50, 51, 83), r=(232, 59, 59), s=(77, 101, 180), t=(234, 173, 237), u=(30, 188, 115),
          v=(77, 155, 230), w=(35, 144, 99), x=(249, 194, 43), y=(107, 62, 117), z=(230, 144, 78),
          A=(247, 150, 23), B=(251, 255, 134))
C1 = {k: v + (255,) for k, v in C1.items()}


def bathroom_cc_01(r):
    """The original's two side walls run on towards the viewer at their own slope (skirting 1 px per row), so the
    wide picture is the same room seen with more of both walls; the cut-off cabinet and lifebuoy are finished."""
    P = C1
    for x in EXT:
        for y in range(H):
            if x < 0:
                d = x - (70 - y)       # left skirting line: x = 70 - y
                c = P["a"] if d < 0 else P["e"] if d == 0 else P["h"] if d <= 2 else P["b"]
            else:
                d = (y + 25) - x       # right skirting line: x = y + 25
                c = P["a"] if d < 0 else P["e"] if d == 0 else P["h"] if d <= 2 else P["b"]
            r.put(x, y, c)
    # cabinet: its front face ends just past the old picture edge
    for y in range(66, H):
        r.put(-1, y, P["g"])
        r.put(-2, y, P["g"] if y > 66 else P["i"])
        r.put(-3, y, P["i"] if y > 66 else P["a"])
    r.put(-1, 66, P["i"])
    r.vline(-4, 70, 95, P["h"])
    # lifebuoy, right part
    buoy = {23: "e", 24: "re", 25: "re", 26: "rre", 27: "rre", 28: "cce", 29: "cce", 30: "cce", 31: "rre",
            32: "rre", 33: "rre", 34: "re", 35: "l"}
    for y, row in buoy.items():
        spr(r, 96, y, row, P)
    # bunting carries on, sags and climbs to the corner
    ys = {96: 13, 97: 13, 98: 13, 99: 14, 100: 14, 101: 14, 102: 14, 103: 14, 104: 13, 105: 13, 106: 12, 107: 12,
          108: 11, 109: 10, 110: 9}
    for x, y in ys.items():
        r.put(x, y, P["p"])
        if ys.get(x + 1, y) <= y and ys.get(x - 1, y) <= y:
            r.put(x, y + 1, P["l"])
    spr(r, 99, 15, """
.e.
ete
ete
.e.""", P)
    # towel on a peg
    r.hline(100, 108, 45, P["e"]); r.hline(100, 108, 46, P["l"])
    spr(r, 101, 46, """
eeeeeee
ecccccе
ecccccе
efffffе
ecccccе
evvvvvе
ecccccе
ecccccе
ecccccе
efffffе
ecececе
.l.l.l.""".replace("е", "e"), P)
    # left wall: window, shelf, hanging net with shells, surfboard leaning in from below, bucket on the floor
    x0, y0, w, h = -44, 7, 19, 21
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            ed = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
            r.put(x, y, P["e"] if ed == 0 else P["m"] if ed == 1 else CLEAR)
    r.vline(x0 + w // 2, y0 + 1, y0 + h - 2, P["m"])
    r.hline(x0 + 1, x0 + w - 2, y0 + h // 2, P["m"])
    r.hline(x0 - 2, x0 + w + 1, y0 + h, P["e"])
    r.hline(x0 - 2, x0 + w + 1, y0 + h + 1, P["j"])
    r.hline(x0 - 2, x0 + w + 1, y0 + h + 2, P["e"])
    r.hline(x0 - 1, x0 + w + 2, y0 + h + 3, P["l"])
    # curtain tied to the right of the window
    spr(r, x0 + w + 1, y0 - 3, """
eeeeee
ecfccе
ecfccе
ecfccе
ecfccе
ecfccе
ecfccе
ecfccе
.ecfcе
.ecfcе
..erе.
..erе.
.ecfcе
ecfccе
ecfccе
ecfccе
ecfccе
ecfccе
ecfccе
eeeeee""".replace("е", "e"), P)
    r.hline(x0 - 3, x0 + w + 7, y0 - 4, P["i"])
    r.hline(x0 - 3, x0 + w + 7, y0 - 3, P["g"])
    # shelf with towels, a shell and a bottle
    r.hline(-22, -6, 44, P["i"]); r.hline(-22, -6, 45, P["i"]); r.hline(-22, -6, 46, P["l"])
    spr(r, -21, 36, """
.........e.....
eeeeeee.eve....
ecccccе.eve.ee.
effffff.eve.epe
ecccccе.ese.epe
evvvvve.ese.ppe
ecccccе.ese.epe
eeeeeee.eee.eee""".replace("е", "e"), P)
    # starfish and a little anchor plate on the wall
    spr(r, -13, 54, """
..B..
.BxB.
BxxxB
.xlx.
.l.l.""", P)
    # surfboard leaning against the wall, standing on floor below the picture
    board = """
....ee....
...excе...
..exxccе..
..exxccе..
.exxxcccе.
.exxxcccе.
.exxxcccе.
exxxxccccе
exxxxccccе
errrrrrrrе
errrrrrrrе
exxxxccccе
exxxxccccе
exxxxccccе
exxxxccccе
exxxxccccе
exxxxccccе
ezzzzzzzzе
ezzzzzzzzе
exxxxccccе""".replace("е", "e")
    rows = board.strip("\n").split("\n")
    for k in range(20, 20 + 40):
        rows.append(rows[19] if k not in (38, 39) else "errrrrrrre")
    for k, row in enumerate(rows):
        spr(r, -48, 38 + k, row, P)
        if k > 3:
            r.put(-38, 38 + k, P["l"])
    # beach bucket and spade on the floor by the cabinet
    spr(r, -16, 82, """
..e......
.ese..ee.
.ese.e..e
..e.e....
eeeeeeeee
errrrrrre
exxxxxxxe
.errrrre.
.errrrre.
.exxxxxe.
..eeeee..
.hhhhhhh.""", P)
    return r


def based_on(stem):
    """Room whose extensions start from the phase-2 touch-up painter (texture-continued wall and floor)."""
    import paint_touchup
    path = paint_touchup.ROOMS[stem](False)
    r = Room(stem)
    from PIL import Image
    r.img = Image.open(path).convert("RGBA")
    return r


# ---------------------------------------------------------------------------------------------- bathroom_cc_03
G3 = dict(a=(0, 0, 0), l=(45, 44, 45), k=(34, 31, 32), j=(39, 38, 39), f=(62, 61, 63), q=(89, 0, 0),
          y=(104, 9, 9), C=(123, 22, 22), z=(137, 36, 32), M=(135, 28, 28), W=(68, 8, 12), p=(54, 15, 11),
          i=(76, 25, 18), g=(24, 70, 12), n=(13, 88, 0), d=(148, 123, 131), x=(135, 109, 118),
          K=(190, 101, 111), I=(94, 94, 95), J=(103, 103, 103), b=(105, 68, 79), c=(113, 76, 88), e=(91, 53, 65),
          B=(68, 67, 68), D=(82, 81, 82), w=(43, 42, 44), F=(113, 29, 37), r=(80, 15, 20))
G3 = {k: v + (255,) for k, v in G3.items()}


def bathroom_cc_03(r=None):
    r = based_on("bathroom_cc_03")
    P = G3
    # flagstone floor: quilted from the original's own prop-free flags instead of a column repeat
    synth(r, lambda x, y: y >= 68, [(34, 72, 95, 95), (78, 66, 95, 95)], bw=7, bh=7, ov=2, keep=2, seed="g3")
    # tall cabinet in the corner
    for y in range(18, 69):
        for dx in range(12):
            x = -50 + dx
            c = P["a"] if dx in (0, 11) or y in (18, 68) else P["k"] if dx in (1, 10) else P["l"]
            if 2 <= dx <= 9 and y in (21, 41, 44, 65):
                c = P["a"]
            if dx in (2, 9) and (21 < y < 41 or 44 < y < 65):
                c = P["a"]
            if 3 <= dx <= 8 and (22 <= y <= 40 or 45 <= y <= 64):
                c = P["j"] if (dx + y) % 7 else P["w"]
            r.put(x, y, c)
    r.hline(-51, -38, 17, P["a"]); r.hline(-51, -38, 16, P["q"]); r.hline(-51, -38, 15, P["a"])
    for y in (31, 55):
        r.put(-41, y, P["C"]); r.put(-41, y + 1, P["q"])
    r.hline(-50, -39, 69, P["a"]); r.put(-50, 70, P["a"]); r.put(-39, 70, P["a"])
    # washstand under the window: black cabinet, red runner, basin, candle
    x0, yt, yb = -35, 48, 69
    for y in range(yt, yb + 1):
        for dx in range(24):
            x = x0 + dx
            if y == yt or y == yb or dx in (0, 23):
                c = P["a"]
            elif y in (yt + 1, yt + 2):
                c = P["f"] if y == yt + 1 else P["l"]
            elif y == yt + 3:
                c = P["a"]
            elif dx == 12:
                c = P["a"]
            elif dx in (1, 13) or y == yt + 4:
                c = P["l"]
            else:
                c = P["k"] if (y - yt) % 6 else P["j"]
            r.put(x, y, c)
    for dx in (9, 15):
        r.put(x0 + dx, yt + 11, P["z"]); r.put(x0 + dx, yt + 12, P["q"])
    r.put(x0, yb + 1, P["a"]); r.put(x0 + 1, yb + 1, P["a"]); r.put(x0 + 22, yb + 1, P["a"]); r.put(x0 + 23, yb + 1, P["a"])
    spr(r, x0 + 5, yt - 5, """
.aaaaaaaaaaa.
adddddddddxxa
.axxdddddxxa.
..axxxxxxxa..
...aaaaaaa...""", P)
    spr(r, x0 + 18, yt - 10, """
..K..
.KdK.
..K..
.aaa.
.ada.
.adx.
.adx.
.adx.
aaaaa
.aqa.""", P)
    spr(r, x0 + 1, yt - 7, """
.aa.
.aa.
aCza
aCza
aqCa
aqCa
aaaa""", P)
    # rose in a pot beside the washstand
    spr(r, -9, 55, """
...aaa...
..aFKFa..
.gaKFKag.
ggnaFaggn
.gnngnng.
..gnang..
...aga...
..aaaaa..
.aqCCCqa.
.aqCCCqa.
..aqCqa..
..aqCqa..
..aaaaa..""", P)
    # rug
    for y in range(80, 89):
        for x in range(-36, -11):
            ex = min(x + 36, -12 - x); ey = min(y - 80, 88 - y)
            if ex + ey < 2:
                continue
            if ex == 0 or ey == 0 or ex + ey == 2:
                c = P["a"]
            elif ex == 1 or ey == 1:
                c = P["q"]
            elif ex == 3 or ey == 3:
                c = P["z"] if (x + y) % 2 else P["y"]
            else:
                c = P["y"] if (x // 2 + y) % 3 else P["W"]
            r.put(x, y, c)
    # right: floor candelabra under the picture
    spr(r, 99, 36, """
.K...K...K.
KdK.KdK.KdK
.K...K...K.
.d...d...d.
.x...x...x.
aaa.aaa.aaa
.a...a...a.
.aa..a..aa.
..aaaaaaa..
....aaa....
.....a.....
....aqa....
.....a.....
.....a.....
.....a.....
....aqa....
.....a.....
.....a.....
.....a.....
.....a.....
.....a.....
.....a.....
....aaa....
...aalaa...
..aallaaa..
.aaaaaaaaa.""", P)
    return r


# ---------------------------------------------------------------------------------------------- bathroom_cc_02
M2 = dict(f=(64, 30, 29), i=(78, 29, 24), k=(106, 38, 18), q=(171, 98, 55), B=(103, 36, 4), P=(133, 51, 11),
          S=(205, 104, 61), h=(229, 237, 243), v=(205, 214, 220), y=(174, 187, 195), n=(250, 210, 196),
          s=(249, 187, 156), H=(174, 35, 52), C=(87, 18, 26), g=(78, 23, 56), j=(46, 34, 47), D=(89, 62, 24),
          E=(82, 51, 23), J=(94, 70, 24), M=(255, 192, 84), V=(231, 164, 57), Z=(255, 235, 199), z=(109, 70, 86),
          F=(134, 102, 114), L=(150, 121, 127), d=(106, 47, 40), a=(115, 54, 46), b=(132, 68, 57))
M2 = {k: v + (255,) for k, v in M2.items()}


def mushroom(r, P, x, y, big=True):
    art = """
..jjjj..
.jHhHHj.
jHHHHhHj
jhHHHHHj
.jjnnjj.
...nsj..
...nsj..
..jnsj..""" if big else """
.jjj.
jHhHj
jHHHj
.jnj.
.jsj."""
    spr(r, x, y, art, P)


def bathroom_cc_02(r=None):
    r = based_on("bathroom_cc_02")
    P = M2
    # the pale block beside the window becomes a towel on a peg rail
    r.hline(-14, -5, 6, P["f"]); r.hline(-14, -5, 7, P["k"])
    spr(r, -13, 8, """
fffffff
fhhhhhf
fhhhhhf
fHHHHHf
fhhhhhf
fhhhhhf
fhhhhhf
fhhhhhf
fHHHHHf
fhhhhhf
fvvvvvf
fyfyfyf""", P)
    # wooden tub of water with a ladle, standing in the corner
    spr(r, -50, 46, """
.......ff....
.......fqf...
.......fqf...
..fffffffff..
.fqqqqqfqqqf.
fqhvvvvvvvhqf
fkqqqqqqqqqkf
fkqPqPqPqPqkf
ffffffffffff.
fkqPqPqPqPqkf
fkqPqPqPqPqkf
fkqPqPqPqPqkf
ffffffffffff.
.fkPqPqPqPkf.
.fkPqPqPqPkf.
..fffffffff..""", P)
    mushroom(r, P, -40, 55, big=False)
    # washstand: plank table, bowl, jug
    x0, yt = -33, 47
    r.hline(x0, x0 + 20, yt, P["f"])
    r.hline(x0, x0 + 20, yt + 1, P["q"]); r.hline(x0, x0 + 20, yt + 2, P["k"])
    r.put(x0, yt + 1, P["f"]); r.put(x0 + 20, yt + 1, P["f"]); r.put(x0, yt + 2, P["f"]); r.put(x0 + 20, yt + 2, P["f"])
    r.hline(x0, x0 + 20, yt + 3, P["f"])
    for lx in (x0 + 1, x0 + 17):
        for y in range(yt + 4, yt + 19):
            r.put(lx, y, P["f"]); r.put(lx + 1, y, P["q"] if y % 5 else P["k"]); r.put(lx + 2, y, P["f"])
        r.hline(lx - 1, lx + 3, yt + 19, P["f"])
    r.hline(x0 + 4, x0 + 16, yt + 12, P["f"]); r.hline(x0 + 4, x0 + 16, yt + 13, P["k"]); r.hline(x0 + 4, x0 + 16, yt + 14, P["f"])
    spr(r, x0 + 2, yt - 5, """
fffffffffff
fnnnnvvvnsf
.fnnnnnnsf.
..fnnnssf..
...fffff...""", P)
    spr(r, x0 + 14, yt - 9, """
.ff...
fnnf..
.fnf..
.fnff.
fnnnsf
fnHnsf
fnnnsf
fnnssf
.ffff.""", P)
    spr(r, x0 + 6, yt + 6, """
fffffff
fHHHHHf
fnnnnnf
fHHHHHf
fnnnnnf
fffffff""", P)
    # mushrooms growing where wall meets floor
    mushroom(r, P, -10, 53)
    mushroom(r, P, -4, 57, big=False)
    spr(r, -12, 58, """
.D..
DJD.
.DJD
.ED.""", P)
    # woven mat
    for y in range(80, 88):
        for x in range(-34, -13):
            ex = min(x + 34, -14 - x); ey = min(y - 80, 87 - y)
            if ex + ey < 1:
                continue
            if ex == 0 or ey == 0:
                c = P["f"]
            else:
                c = P["s"] if (x + y) % 4 == 0 else P["n"] if (x - y) % 4 == 0 else P["S"] if ey == 1 else P["Z"]
            r.put(x, y, c)
    # right: lantern hanging from a hook
    spr(r, 101, 4, """
...f...
...f...
...f...
..fff..
.fkkkf.
fkMZMkf
fkZMZkf
fkMZMkf
fkVMVkf
.fkkkf.
..fff..""", P)
    return r


FUNCS = {"bathroom_01": bathroom_01, "animal_bathroom_01": animal_bathroom_01, "bathroom_cc_01": bathroom_cc_01,
         "bathroom_cc_02": bathroom_cc_02, "bathroom_cc_03": bathroom_cc_03}


if __name__ == "__main__":
    for s in sys.argv[1:] or FUNCS:
        f = FUNCS[s]
        print((f() if s in ("bathroom_cc_02", "bathroom_cc_03") else f(Room(s))).save())
