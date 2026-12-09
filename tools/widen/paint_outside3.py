"""paint_outside3.py: grass / fence / deck / cemetery / skatepark style outside backgrounds."""
import sys
import random
from outlib import *

def tile_x(w, y0, y1, p, xs=None):
    """Periodic continuation (period p) of rows y0..y1: extension column x copies original column x +- k*p."""
    for u in (xs if xs is not None else EXT):
        s = u % p
        while s < 0 or s > 95:
            s += p
        sx = u
        while sx < 0:
            sx += p
        while sx > 95:
            sx -= p
        for y in range(y0, y1 + 1):
            w.put(u, y, w.og(sx, y))

def full_grass_01():
    w = Wide("full_grass_01")
    tile_x(w, 11, 95, 23)
    bridge(w, 0, 10, ctx=4, jump=0.8)
    return w

def garden_inner_01():
    w = Wide("garden_inner_01")
    tile_x(w, 0, 36, 10)
    tile_x(w, 37, 95, 23)
    return w

def fishing_deck_01():
    w = Wide("fishing_deck_01")
    L = lambda c: c <= 4 or 25 <= c <= 27
    R = lambda c: 63 <= c <= 79
    bridge(w, 0, 95, us=LSTRIP, prev=None, nxt=0, allow=L, ctx=3, jump=1.5, stay=0.3)
    bridge(w, 0, 95, us=RSTRIP, prev=95, nxt=None, allow=R, ctx=3, jump=1.5, stay=0.3)
    return w

def graveyard_01():
    """Procedural hill: the horizon is a smooth random walk between the original's left (y57) and right (y55)
    edge heights, with the original's dark rim band (4 rows) under it, ground and scattered dark patches."""
    w = Wide("graveyard_01")
    rim, ground = w.og(0, 57), w.og(0, 70)
    dark = [w.og(x, y) for x, y in ((4, 64), (6, 69), (3, 70), (18, 69))]
    rng = random.Random("graveyard")
    # left strip horizon: y at u=-1 is 57 (col 0); right strip: y at u=96 is 55 (col 95), it must end at 57 at the wrap
    def horizon(us, y_start, y_end):
        ys, y = [], y_start
        n = len(us)
        for i, u in enumerate(us):
            target = y_start + (y_end - y_start) * (i + 1) / n
            if rng.random() < 0.28:
                y += rng.choice((-1, 1))
            y += 1 if y < target - 2 else (-1 if y > target + 2 else 0)
            y = max(51, min(58, y))
            ys.append(y)
        ys[-1] = y_end
        return ys
    rs = horizon(RSTRIP, 55, 57)
    ls = horizon(LSTRIP, 57, 57)
    ls[0] = 57
    for us, ys in ((RSTRIP, rs), (LSTRIP, ls)):
        for u, top in zip(us, ys):
            for y in range(top, 96):
                d = y - top
                w.put(u, y, rim if d < 4 else ground)
    # smooth the staircase: rim band must be 4 rows thick, as in the original
    def patch(cx, cy, rx, ry):
        pts = [(x, y) for y in range(cy - ry, cy + ry + 1) for x in range(cx - rx, cx + rx + 1)
               if ((x - cx) / (rx + .4)) ** 2 + ((y - cy) / (ry + .4)) ** 2 <= 1]
        return pts
    spots = [(-47, 66, 4, 2), (-40, 72, 5, 2), (-33, 69, 3, 1), (-27, 78, 4, 2), (-20, 84, 6, 3), (-13, 90, 5, 3),
             (-8, 68, 3, 1), (-4, 78, 5, 2), (-18, 66, 2, 1), (-36, 88, 5, 3), (-44, 82, 4, 2), (-26, 93, 4, 2),
             (98, 66, 3, 1), (103, 72, 4, 2), (108, 80, 3, 2), (100, 86, 5, 3), (107, 92, 3, 2), (97, 76, 2, 1)]
    for cx, cy, rx, ry in spots:
        c = rng.choice(dark)
        for x, y in patch(cx, cy, rx, ry):
            if (x in LEFT or x in RIGHT) and w.get(x, y)[:3] in (ground[:3], c[:3]):
                w.put(x, y, c)
    return w

if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(globals()[n]().save())
