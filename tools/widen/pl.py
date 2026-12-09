"""pl.py: tiny pixel-painting helpers for the phase-2 special backgrounds (art coords 0..161, original at 51..146)."""
import os
from collections import Counter
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BG = os.path.join(os.path.dirname(os.path.dirname(HERE)), "Tamaweb", "resources", "img", "background", "house")
OX = 51
CLEAR = (0, 0, 0, 0)

class C:
    def __init__(self, name):
        self.name = name
        self.o = Image.open(os.path.join(HERE, "originals", name + ".png")).convert("RGBA")
        self.im = Image.new("RGBA", (162, 96), CLEAR)
        self.im.paste(self.o, (OX, 0))
        self.pal = list(dict.fromkeys(self.o.getdata()))
        self.rng = np.random.RandomState(abs(hash(name)) % 1000 + 7)
    # original coords: x -51..-1 left, 96..110 right
    def g(self, x, y):
        return self.o.getpixel((x, y))
    def cur(self, x, y):
        return self.im.getpixel((x + OX, y))
    def p(self, x, y, c):
        if (x < 0 or x >= 96) and 0 <= y < 96 and -51 <= x < 111:
            self.im.putpixel((x + OX, y), tuple(c))
    def hl(self, x0, x1, y, c):
        for x in range(x0, x1 + 1): self.p(x, y, c)
    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1): self.hl(x0, x1, y, c)
    def mode(self, y, x0=0, x1=95, ign=()):
        cnt = Counter(self.g(x, y) for x in range(x0, x1 + 1) if self.g(x, y) not in ign)
        return cnt.most_common(1)[0][0]
    def ell(self, cx, cy, rx, ry, c, pred=None):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                if ((x - cx) / (rx + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2 <= 1 and (pred is None or pred(x, y)):
                    self.p(x, y, c)
    def runs(self, x, y0=0, y1=95):
        out = []; s = y0
        for y in range(y0 + 1, y1 + 2):
            if y == y1 + 1 or self.g(x, y) != self.g(x, s):
                out.append((s, y - 1, self.g(x, s))); s = y
        return out
    def save(self):
        self.im.save(os.path.join(BG, self.name + ".png"))
    def sprite(self, x0, y0, rows, key):
        for dy, r in enumerate(rows):
            for dx, ch in enumerate(r):
                if ch in key: self.p(x0 + dx, y0 + dy, key[ch])


def fill_rows(c, side, specs, seam_bias=0):
    """specs: list of (y0, y1, kind, *args) applied to the extension strip of `side` ('L'|'R').
    kind 'mode' (x0, x1[, dither]): row dominant colour of source window (second colour with prob dither*share)
    kind 'tile' (x0, P): source column x0 + (x-x0) % P of the same row (phase kept, so patterns continue)
    kind 'tile2' (x0, P, dy): same, rows shifted by dy
    kind 'const' (colour)"""
    xs = range(-51, 0) if side == "L" else range(96, 111)
    for (y0, y1, kind, *a) in specs:
        for y in range(y0, y1 + 1):
            if kind == "mode":
                x0, x1 = a[0], a[1]
                dith = a[2] if len(a) > 2 else 0
                cnt = Counter(c.g(x, y) for x in range(x0, x1 + 1)).most_common(2)
                for x in xs:
                    col = cnt[0][0]
                    if dith and len(cnt) > 1 and c.rng.random_sample() < dith * cnt[1][1] / (cnt[0][1] + cnt[1][1]):
                        col = cnt[1][0]
                    c.p(x, y, col)
            elif kind in ("tile", "tile2"):
                x0, P = a[0], a[1]
                dy = a[2] if len(a) > 2 else 0
                for x in xs:
                    c.p(x, y, c.g(x0 + (x - x0) % P, min(95, max(0, y + dy))))
            elif kind == "const":
                for x in xs: c.p(x, y, a[0])
