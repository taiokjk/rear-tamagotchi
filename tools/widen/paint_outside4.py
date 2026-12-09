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

if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(globals()[n]().save())
