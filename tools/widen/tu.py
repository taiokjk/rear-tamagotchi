"""tu.py: shared painters for the touch-up pass (paint_tu*.py). Original art coordinates (x -51..-1, 96..110)."""
import math
import random
from widelib import *


def shape_outline(r, mask, out, fill_fn):
    """Paint a set of pixels (mask) with fill_fn(x, y) and a 1 px outline (4-neighbourhood) in `out`."""
    for (x, y) in mask:
        r.put(x, y, fill_fn(x, y))
    for (x, y) in mask:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, y + dy)
            if p not in mask:
                r.put(p[0], p[1], out)


def stroke(mask, x0, y0, x1, y1, w0, w1):
    n = int(max(abs(x1 - x0), abs(y1 - y0), 1) * 2)
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        w = w0 + (w1 - w0) * t
        for yy in range(int(y - w / 2 - 1), int(y + w / 2 + 2)):
            for xx in range(int(x - w / 2 - 1), int(x + w / 2 + 2)):
                if (xx - x) ** 2 + (yy - y) ** 2 <= (w / 2 + 0.2) ** 2:
                    mask.add((xx, yy))


def branch(mask, rng, x, y, ang, length, w, depth, ymin=0, ymax=95):
    """Random-walk branch, forks while thick enough. ang in radians (0 = right, -pi/2 = up)."""
    steps = max(2, int(length / 3))
    for _ in range(steps):
        a2 = ang + rng.uniform(-0.45, 0.45)
        nx, ny = x + math.cos(a2) * 3, y + math.sin(a2) * 3
        stroke(mask, x, y, nx, ny, w, max(1.0, w * 0.85))
        x, y, w = nx, ny, max(1.0, w * 0.85)
        if depth > 0 and w >= 1.6 and rng.random() < 0.38:
            branch(mask, rng, x, y, a2 + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9), length * 0.55, w * 0.75, depth - 1)
    return x, y


def bricks(r, xs, y0, y1, bw, bh, face, mortar, hi=None, shade=None, off0=0):
    """Staggered brick wall; face is a list of colours alternated per brick."""
    for y in range(y0, y1 + 1):
        row = (y - y0) // bh
        ry = (y - y0) % bh
        off = (bw // 2) * (row % 2) + off0
        for x in xs:
            col = (x + off) // bw
            cx = (x + off) % bw
            if ry == bh - 1 or cx == 0:
                c = mortar
            elif ry == 0 and hi:
                c = hi
            else:
                c = face[(col * 7 + row * 3) % len(face)]
            r.put(x, y, c)


def rng_of(r, k=0):
    return random.Random(hash((r.stem, k)) & 0xFFFF)
