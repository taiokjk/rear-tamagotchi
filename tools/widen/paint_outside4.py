"""paint_outside4.py: garden_01 (house at right edge) plus other scenes with a centred/edge subject."""
import sys
import random
from outlib import *

def tile_x(w, y0, y1, p, anchor, xs):
    """Periodic continuation: extension column u copies original column anchor + (u - anchor) % p."""
    for u in xs:
        sx = anchor + (u - anchor) % p
        for y in range(y0, y1 + 1):
            w.put(u, y, w.og(sx, y))

def garden_01():
    """Left: the picket fence carries on under open sky, grass in phase. Right: the yellow house continues past
    the original's right edge (roof band, octagon window, door with frame, porch steps, wall)."""
    w = Wide("garden_01")
    tile_x(w, 52, 60, 3, 0, LSTRIP)
    bridge(w, 61, 95, us=LSTRIP, prev=None, nxt=0, allow=lambda c: c <= 30, ctx=3, jump=1.2, stay=0.2)
    g = lambda x, y: w.og(x, y)
    wall, shade = g(86, 8 + 14), g(94, 8)
    band = [g(x, 8) for x in range(83, 94)]            # L f b U U L i V V U L  (11 px, diagonal, slope 1)
    Lc, jc, Wc, Zc, ec, Xc = g(80, 33), g(91, 13), g(92, 19), g(93, 17), g(94, 17), g(84, 60)
    for y in range(0, 96):
        for u in RSTRIP:
            w.put(u, y, wall)
    for y in range(0, 23):
        st = 91 - y
        for i, c in enumerate(band):
            w.put(st + i, y, c)
        w.put(st + 11, y, shade)
    # octagon window: flat left edge x90 (rows 17..23), top row 11, chamfer 6
    cx, cy, hw, hh, ch = 99.5, 20.5, 9.5, 9.5, 6
    S = hw + hh - ch
    ring = [Lc, jc, Wc, Lc]
    for y in range(8, 36):
        for u in range(90, 111):
            dx, dy = abs(u - cx), abs(y - cy)
            depth = None
            for k in range(0, 12):
                if dx <= hw - k and dy <= hh - k and dx + dy <= S - k * 1.45:
                    depth = k
                else:
                    break
            if depth is None:
                continue
            depth = None
            for k in range(0, 12):
                if dx <= hw - k and dy <= hh - k and dx + dy <= S - k * 1.45:
                    depth = k
            if depth is None:
                continue
            w.put(u, y, ring[depth] if depth < 4 else (ec if (u + y) % 9 in (0, 1) or (u + y) % 9 == 5 and y < 18 else Zc))
    # door: frame L W L (x89..91 in the original), shadow column, orange leaf, right frame, top border
    dcol, dsh = g(95, 40), g(93, 35)
    for y in range(33, 49):
        for u in range(96, 103):
            w.put(u, y, dcol)
        for u, c in zip((103, 104, 105), (Lc, Wc, Lc)):
            w.put(u, y, c)
    for u in range(96, 103):
        w.put(u, 33, Lc)
        w.put(u, 34, dsh)
    for u in (103, 104, 105):
        w.put(u, 33, Lc)
    w.put(106, 33, Lc)
    # porch steps: rows repeat L, c, a every 3 rows; right edge slopes like the left one, then grass below
    step = [g(95, 49), g(95, 50), g(95, 51)]
    for y in range(49, 74):
        edge = 105 + (y - 49) * 0.33
        for u in range(96, 111):
            if u < edge:
                w.put(u, y, step[(y - 49) % 3])
            elif u < edge + 1:
                w.put(u, y, Lc)
            elif u < edge + 2:
                w.put(u, y, Wc)
            elif u < edge + 3:
                w.put(u, y, Lc)
            elif y < 70:
                w.put(u, y, wall)
            else:
                w.put(u, y, g(70, 80))
    for u in range(96, 111):
        w.put(u, 73, Lc) if u < 105 + 24 * .33 else None
    grass = [(u, y) for y in range(70, 96) for u in range(96, 111)]
    for u, y in grass:
        if y >= 74 or w.get(u, y)[:3] == wall[:3]:
            w.put(u, y, g(70, 80))
    return w


def bush(w, cx, cy, rx, ry, swirl=1, cut_left=False):
    O, L, U = (15, 62, 142, 255), (48, 255, 65, 255), (0, 130, 22, 255)
    pts = {(x, y) for y in range(cy - ry - 1, cy + ry + 2) for x in range(cx - rx - 1, cx + rx + 2)
           if ((x - cx) / (rx + .3)) ** 2 + ((y - cy) / (ry + .3)) ** 2 <= 1}
    for x, y in pts:
        w.put(x, y, L)
    for x, y in pts:
        n = ((x - cx) / (rx + .3)) ** 2 + ((y - cy) / (ry + .3)) ** 2
        if y > cy + ry * 0.45 and n > 0.45:
            w.put(x, y, U)
    # swirl crescent
    for t in range(0, 40):
        a = 3.3 + t * 0.075
        x = cx + (rx * 0.55) * __import__("math").cos(a) * (1 - t * 0.012)
        y = cy - 2 + (ry * 0.5) * __import__("math").sin(a) * (1 - t * 0.012)
        for d in (0, 1):
            w.put(round(x), round(y) + d, U)
    for x, y in pts:
        if any((x + dx, y + dy) not in pts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            w.put(x, y, O)

def trunk(w, x0, x1, y0=82, y1=95):
    for y in range(y0, y1 + 1):
        t = (y - y0) / (y1 - y0)
        for x in range(x0 - int(t * 2), x1 + int(t * 2) + 1):
            base = w.og(0, y)
            w.put(x, y, base if (x + y) % 5 else (w.og(0, min(95, y + 1))))

def hospital_01():
    w = Wide("hospital_01")
    lawn = (229, 255, 135, 255)
    O, L, U = (15, 62, 142, 255), (48, 255, 65, 255), (0, 130, 22, 255)
    # distant hedge along the grounds (outlined top, rounded lumps, darker foot), lawn in front
    hrng = random.Random("hedge")
    for us in (LSTRIP, RSTRIP):
        top, n = 60, 0
        for u in us:
            n += 1
            if n % 6 == 0:
                top = 59 + hrng.randint(0, 3)
            for y in range(top, 96):
                d = y - top
                if y < 74:
                    w.put(u, y, O if d == 0 else (U if y >= 71 else L))
                else:
                    w.put(u, y, O if y == 74 and False else lawn)
    for u in EXT:
        for y in range(74, 96):
            w.put(u, y, lawn)
    # small flowers on the lawn, palette only (red + white)
    rng = random.Random("hosp")
    for u in range(-50, -28):
        pass
    bush(w, 2, 67, 17, 15)
    bush(w, 94, 67, 17, 15)
    trunk(w, -9, 0)
    trunk(w, 96, 103)
    bush(w, -38, 76, 9, 9)
    trunk(w, -41, -35, 85, 95)
    for (u, y) in ((-46, 60), (-34, 63), (-30, 58), (-47, 88), (-30, 90), (-27, 84), (107, 92), (109, 88), (106, 86)):
        w.put(u, y, (255, 50, 74, 255)); w.put(u - 1, y, (255, 255, 255, 255)); w.put(u + 1, y, (255, 255, 255, 255))
        w.put(u, y - 1, (255, 255, 255, 255)); w.put(u, y + 1, (255, 255, 255, 255))
    return w


def banded(w, bands, seed=0):
    """bands: list of (y0, y1, left_allow, right_allow). Each band is bridged separately per strip."""
    for y0, y1, la, ra in bands:
        if la is not None:
            bridge(w, y0, y1, us=LSTRIP, prev=None, nxt=0, allow=la, ctx=3, jump=1.0, stay=0.4, seed=seed)
        if ra is not None:
            bridge(w, y0, y1, us=RSTRIP, prev=95, nxt=None, allow=ra, ctx=3, jump=1.0, stay=0.4, seed=seed)

def market_01():
    w = Wide("market_01")
    r = lambda *rg: (lambda c: any(a <= c <= b for a, b in rg))
    banded(w, [
        (0, 23, r((0, 3), (36, 45), (62, 76)), r((62, 76), (90, 95))),
        (24, 35, r((0, 11), (24, 36)), r((91, 95))),
        (36, 42, r((0, 2)), r((94, 95))),
        (43, 57, r((0, 2), (30, 36)), r((94, 95))),
        (58, 95, r((0, 24)), r((72, 95))),
    ])
    return w


def vacation_sea_l_03():
    """Boat rail: the banded rail runs in from off-screen left, so the lens-side strip continues its rows
    (a pure horizontal band has no structure to break); the tapered end stays at its place, right strip empty."""
    w = Wide("vacation_sea_l_03")
    for u in LSTRIP:
        for y in range(55, 82):
            w.put(u, y, w.og(0, y))
    return w

def vacation_sea_l_02():
    """Sea creature overlay (centred subject, bobs): extension strips stay transparent, nothing is duplicated."""
    return Wide("vacation_sea_l_02")


def skatepark_01():
    """The half-pipe is the centred subject: extend the surroundings (skyline behind the lip, the flat orange
    coping wall, the guard rail and the concrete ground), without a second pipe."""
    w = Wide("skatepark_01")
    r = lambda *rg: (lambda c: any(a <= c <= b for a, b in rg))
    edge = r((0, 14), (80, 95))
    bridge(w, 22, 39, us=LSTRIP, prev=None, nxt=0, allow=edge, ctx=3, jump=0.8, stay=0.5)
    bridge(w, 22, 39, us=RSTRIP, prev=95, nxt=None, allow=edge, ctx=3, jump=0.8, stay=0.5)
    for us, sx in ((LSTRIP, 0), (RSTRIP, 95)):
        for u in us:
            for y in range(40, 73):
                w.put(u, y, w.og(sx, y))
    bridge(w, 73, 95, us=LSTRIP, prev=None, nxt=0, ctx=4, jump=0.8, stay=0.3)
    bridge(w, 73, 95, us=RSTRIP, prev=95, nxt=None, ctx=4, jump=0.8, stay=0.3)
    return w


def stand_01():
    """The booth is the centred subject: the picket fence continues to the left, the booth's dark side wall
    continues to the right (planks in phase), ground below. No second booth."""
    w = Wide("stand_01")
    bridge(w, 0, 95, us=LSTRIP, prev=None, nxt=0, allow=lambda c: c <= 17, ctx=3, jump=1.0, stay=0.4)
    bridge(w, 0, 95, us=RSTRIP, prev=95, nxt=None, allow=lambda c: c >= 87, ctx=3, jump=1.0, stay=0.4)
    return w


def park_02():
    """More park: canopy blobs and one more trunk on each side of the bench, underside shade and the wavy
    sand path continuing (bridge in phase)."""
    w = Wide("park_02")
    G, S, O, T = (239, 28, 222, 255), (192, 22, 178, 255), (48, 47, 102, 255), (242, 72, 228, 255)
    tr = dict(U=(214, 150, 100, 255), V=(196, 122, 90, 255), W=(175, 111, 82, 255), b=(241, 188, 134, 255), X=(236, 174, 117, 255))
    rng = random.Random("park")
    bridge(w, 66, 95, us=LSTRIP, prev=None, nxt=0, ctx=4, jump=0.8, stay=0.3)
    bridge(w, 66, 95, us=RSTRIP, prev=95, nxt=None, ctx=4, jump=0.8, stay=0.3)
    # underside shade band (rows 37..65), dark like the original's, then canopy
    for u in EXT:
        for y in range(44, 66):
            w.put(u, y, S)
    def blob(cx, cy, rx, ry, hi=True):
        pts = {(x, y) for y in range(int(cy - ry) - 1, int(cy + ry) + 2) for x in range(int(cx - rx) - 1, int(cx + rx) + 2)
               if ((x - cx) / (rx + .3)) ** 2 + ((y - cy) / (ry + .3)) ** 2 <= 1}
        for x, y in pts:
            c = G
            if y > cy + ry * 0.35:
                c = S if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 0.4 else G
            if hi and (x - cx) < -rx * .15 and (y - cy) < -ry * .3 and (x - cx + rx * .5) ** 2 / (rx * .45) ** 2 + (y - cy + ry * .5) ** 2 / (ry * .27) ** 2 <= 1:
                c = T
            w.put(x, y, c)
        for x, y in pts:
            if any((x + dx, y + dy) not in pts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) and (y < cy + ry * .55 or (x, y + 1) in pts):
                w.put(x, y, O)
    def trunk_at(x0, ytop, ybase, wd=10):
        for y in range(ytop, ybase + 1):
            t = (y - ytop) / max(1, ybase - ytop)
            fl = int(max(0, t - 0.6) * 12)
            l, r = x0 - fl, x0 + wd - 1 + fl
            for u in range(l, r + 1):
                c = O if u in (l, r) else tr["W"] if u == l + 1 else tr["V"] if u >= r - 1 else rng.choice([tr["U"]] * 4 + [tr["b"], tr["X"]])
                w.put(u, y, c)
        for k in range(3):
            u = x0 - 4 + k * (wd // 2 + 2)
            w.put(u, ybase + 1, O); w.put(u + 1, ybase + 1, O)
    for u in EXT:
        for y in range(3, 44):
            w.put(u, y, G)
    for u in LSTRIP:
        for y in range(0, 3):
            w.put(u, y, G)
    for cx, cy, rx, ry in [(-45, 14, 10, 12), (-34, 7, 11, 8), (-30, 24, 12, 13), (-18, 12, 11, 11), (-8, 24, 10, 12),
                           (-47, 36, 8, 8), (-22, 36, 8, 7), (-2, 8, 9, 8)]:
        blob(cx, cy, rx, ry)
    trunk_at(-42, 36, 61)
    trunk_at(-18, 38, 60, wd=8)
    for cx, cy, rx, ry in [(99, 12, 9, 10), (106, 8, 10, 8), (103, 26, 10, 12), (98, 36, 7, 7), (110, 36, 8, 7)]:
        blob(cx, cy, rx, ry)
    trunk_at(100, 36, 61)
    return w

if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(globals()[n]().save())
