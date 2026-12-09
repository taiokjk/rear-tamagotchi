"""paint_forest.py: outside/09.png (+furnishable) -- extra canopy, trunks and ground of the pink forest."""
import sys
import random
from outlib import *

def build(orig, out):
    w = Wide("09", orig=orig, out=out)
    G, S, O, T = (239, 28, 222, 255), (192, 23, 178, 255), (48, 47, 102, 255), (242, 72, 228, 255)
    S2 = (192, 22, 178, 255)
    trunk = dict(b=(241, 188, 134, 255), Z=(182, 136, 101, 255), U=(214, 150, 100, 255), V=(196, 122, 90, 255), W=(175, 111, 82, 255))
    rng = random.Random("forest")
    mask = {}          # (u,y) -> blob id for outline drawing

    def blob(cx, cy, rx, ry, base=G, hi=True, shade=True):
        pts = {(x, y) for y in range(int(cy - ry) - 1, int(cy + ry) + 2) for x in range(int(cx - rx) - 1, int(cx + rx) + 2)
               if ((x - cx) / (rx + .3)) ** 2 + ((y - cy) / (ry + .3)) ** 2 <= 1}
        edge = {p for p in pts if any((p[0] + dx, p[1] + dy) not in pts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
        for x, y in pts:
            c = base
            if shade and ((x - cx) / rx) + ((y - cy) / ry) > 0.9 and y > cy:
                c = S
            if hi and (x - cx) / rx < -0.15 and (y - cy) / ry < -0.35 and ((x - cx + 0.5 * rx) ** 2 / (rx * .5) ** 2 + (y - cy + 0.55 * ry) ** 2 / (ry * .28) ** 2) <= 1:
                c = T
            w.put(x, y, c)
        for x, y in edge:
            if (x, y + 1) in pts or y < cy + ry * 0.5:
                w.put(x, y, O)

    # ---- ground (rows 66..95: hearts every 23 px, same phase as the original)
    for u in EXT:
        sx = u
        while sx < 0:
            sx += 23
        while sx > 95:
            sx -= 23
        for y in range(66, 96):
            w.put(u, y, w.og(sx, y))
    # ---- ground / underside transition rows 56..65
    for u in LSTRIP:
        for y in range(34, 66):
            w.put(u, y, S if y < 61 else G)
    # ---- left strip: canopy crown rows 0..40, then trunks
    for u in LSTRIP:
        for y in range(0, 34):
            w.put(u, y, G)
    left_blobs = [(-47, 16, 9, 12), (-38, 6, 11, 9), (-33, 22, 10, 11), (-24, 10, 12, 11), (-16, 24, 11, 12),
                  (-8, 8, 11, 10), (-45, 34, 9, 8), (-28, 33, 9, 7), (-10, 36, 7, 6), (-2, 22, 7, 9)]
    for cx, cy, rx, ry in left_blobs:
        blob(cx, cy, rx, ry)
    def trunk_at(x0, ytop, ybase, wd=9):
        for y in range(ytop, ybase + 1):
            t = (y - ytop) / max(1, ybase - ytop)
            flare = int(max(0, t - 0.55) * 14)
            l, r = x0 - flare, x0 + wd - 1 + flare
            for u in range(l, r + 1):
                if u in (l, r):
                    c = O
                elif u == l + 1:
                    c = trunk["W"]
                elif u >= r - 1:
                    c = trunk["Z"]
                else:
                    c = rng.choice([trunk["U"]] * 4 + [trunk["V"], trunk["b"]]) if y % 2 else rng.choice([trunk["U"]] * 3 + [trunk["V"]])
                w.put(u, y, c)
        for k in range(3):
            u = x0 - 3 + k * (wd // 2 + 1)
            w.put(u, ybase + 1, O)
            w.put(u + 1, ybase + 1, O)
        w.put(x0 - 5, ybase, O); w.put(x0 + wd + 4, ybase, O)
    trunk_at(-40, 33, 57)
    trunk_at(-18, 36, 58)
    for u in range(-45, 0, 3):
        w.put(u, 62 + (u % 5), S2)
    # ---- right strip: sky stays transparent above the bush that rises out of the original
    for u in RSTRIP:
        for y in range(0, 34):
            w.put(u, y, CLEAR)
    for u in RSTRIP:
        for y in range(44, 66):
            w.put(u, y, S if y < 61 else G)
    blob(104, 50, 11, 15)
    blob(112, 58, 8, 11, hi=False)
    for u in RSTRIP:
        for y in range(52, 61):
            if w.get(u, y)[:3] == G[:3]:
                w.put(u, y, S)
    return w

if __name__ == "__main__":
    build("outside-09.png", os.path.join(OUT, "09.png")).save()
    build("outside-furnishable-09.png", os.path.join(OUT, "furnishable", "09.png")).save()
