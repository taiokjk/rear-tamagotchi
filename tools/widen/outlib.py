"""outlib.py: helpers for widening Tamaweb/resources/img/background/outside/*.png (96x96 -> 162x96).
Coordinates are ORIGINAL art px (u): x -51..-1 left strip, 96..110 right strip. The original is never touched."""
import os
import random

from PIL import Image

from palette import extract_palette

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "Tamaweb", "resources", "img", "background", "outside")
OLD_X, W, H = 51, 162, 96
LEFT = range(-51, 0)
RIGHT = range(96, 111)
EXT = list(range(96, 111)) + list(range(-51, 0))   # wide x 147..161 then 0..50 (contiguous across the 161|0 wrap)
CLEAR = (0, 0, 0, 0)

def dist(a, b):
    return sum((p - q) ** 2 for p, q in zip(a[:3], b[:3])) ** 0.5

class Wide:
    def __init__(self, name, orig=None, out=None):
        self.name = name
        self.orig = Image.open(os.path.join(HERE, "originals", orig or ("outside-%s.png" % name))).convert("RGBA")
        self.out = out or os.path.join(OUT, name + ".png")
        self.pal = list(dict.fromkeys(extract_palette(self.orig)))
        self.img = Image.new("RGBA", (W, H), CLEAR)
        self.img.paste(self.orig, (OLD_X, 0))
        self.rng = random.Random(name)

    def snap(self, c):
        if c[3] == 0:
            return CLEAR
        if c in self.pal:
            return c
        return min(self.pal, key=lambda p: dist(p, c) + (0 if p[3] else 1e6))

    def put(self, u, y, c):
        if (u in LEFT or u in RIGHT) and 0 <= y < H:
            self.img.putpixel((u + OLD_X, y), self.snap(c))

    def get(self, u, y):
        if -OLD_X <= u < W - OLD_X and 0 <= y < H:
            return self.img.getpixel((u + OLD_X, y))
        return CLEAR

    def og(self, x, y):
        return self.orig.getpixel((x, y))

    def hline(self, x0, x1, y, c):
        for x in range(x0, x1 + 1):
            self.put(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(y0, y1 + 1):
            self.put(x, y, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            self.hline(x0, x1, y, c)

    def ell(self, cx, cy, rx, ry, c, where=None):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / (rx + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2 <= 1 and (where is None or where(x, y)):
                    self.put(x, y, c)

    def sprite(self, x0, y0, rows, keys):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in keys:
                    self.put(x0 + dx, y0 + dy, keys[ch])

    def save(self):
        os.makedirs(os.path.dirname(self.out), exist_ok=True)
        self.img.save(self.out)
        return self.out

def pdiff(a, b):
    if a[3] == 0 and b[3] == 0:
        return 0.0
    if a[3] == 0 or b[3] == 0:
        return 3.0
    return min(3.0, dist(a, b) / 90.0)

def bridge(w, y0, y1, us=None, prev=95, nxt=0, ctx=3, jump=1.0, stay=0.6, seed=0, avoid=None, allow=None,
           force_first=None, force_last=None, shift=0):
    """Fill rows y0..y1 of the extension columns `us` (default: right strip then left strip, contiguous across the
    tile wrap) with a path of ORIGINAL columns. The path starts as a natural continuation of original column
    `prev` (None: free start), ends as a natural lead-in to column `nxt` (None: free end) and only steps to a
    different column when that looks like the previous one, so repeating bands (fence, tiles, water, bricks,
    grass) carry on in phase. `allow(c)` restricts usable original columns, `avoid(c)` forbids them."""
    us = list(EXT if us is None else us)
    rows = range(y0, y1 + 1)
    col = [[w.og(x, y) for y in rows] for x in range(96)]
    d = [[sum(pdiff(p, q) for p, q in zip(col[a], col[b])) for b in range(96)] for a in range(96)]
    ok = lambda c: not (avoid and avoid(c)) and (allow is None or allow(c))
    def M(a, b):
        s = 0.0
        if a is None:
            return 0.0
        for k in range(ctx):
            if a - k < 0 or b - 1 - k < 0:
                break
            s += d[a - k][b - 1 - k] * (1.0 if k == 0 else 0.7)
        if b != a + 1:
            s += jump
        if b == a:
            s += stay
        return s
    def end(e):
        if nxt is None:
            return 0.0
        return sum(d[min(95, e + 1 + k)][nxt + k] for k in range(ctx) if nxt + k < 96) + (0.0 if e + 1 == nxt else 0.5)
    def seam_ok(c, other):
        # check.py: a dark row must be shared across a seam (only when both sides have one)
        if other is None or w.name == "":
            return True
        a, b = dkrows(w, c), dkrows(w, other)
        return not a or not b or bool(a & b)
    rng = random.Random(seed)
    n = len(us)
    INF = 1e18
    cost = [[INF] * 96 for _ in range(n)]
    back = [[-1] * 96 for _ in range(n)]
    for c in range(96):
        if ok(c) and (force_first is None or c == force_first) and seam_ok(c, prev):
            cost[0][c] = M(prev, c) + rng.random() * 1e-3
    for i in range(1, n):
        for c in range(96):
            if not ok(c):
                continue
            best, arg = INF, -1
            for a in range(96):
                v = cost[i - 1][a]
                if v >= INF:
                    continue
                v += M(a, c)
                if v < best:
                    best, arg = v, a
            cost[i][c] = best + rng.random() * 1e-3
            back[i][c] = arg
    e = min((c for c in range(96) if force_last is None or c == force_last),
            key=lambda c: cost[n - 1][c] + end(c) + (0 if seam_ok(c, nxt) else 1e9))
    path = [e]
    for i in range(n - 1, 0, -1):
        path.append(back[i][path[-1]])
    path.reverse()
    for u, c in zip(us, path):
        for y in rows:
            w.put(u, y, w.og(c, y))
    return path

def dkrows(w, x):
    return {y for y in range(H) if w.og(x, y)[3] == 255 and sum(w.og(x, y)[:3]) < 480}

def bridge_overlay(w, y0, y1, **kw):
    """bridge() that skips transparent source pixels (so earlier layers show through)."""
    saved = w.put
    def put(u, y, c):
        if c[3] != 0:
            saved(u, y, c)
    w.put = put
    try:
        return bridge(w, y0, y1, **kw)
    finally:
        w.put = saved

LSTRIP = list(range(-51, 0))
RSTRIP = list(range(96, 111))
