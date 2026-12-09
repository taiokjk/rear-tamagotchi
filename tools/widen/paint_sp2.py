"""paint_sp2.py [name...]: row-structured widening of the indoor 'special' backgrounds (arcade, gym, mall, ...).

Each room is described by bands of rows; a band names the prop-free column window of the original that supplies the
extension on each side and how: 'tile' (translate by the row's own period, keeping dither/stripe phase), 'mode' (the
row's dominant colour with a little of the second colour) or a fixed (x0, P) period. Props are painted afterwards."""
import sys
from widelib import *
from collections import Counter

def per(room, y, win, pmax=30, good=0.14):
    bp = row_period(room, y, win[0], win[1], 2, pmax)
    return bp[1] if bp and bp[0] < good + 0.0004 * bp[1] else None

def side_fill(room, xs, y0, y1, win, how="auto", P=None, dither=0.0, dy=0, pmax=30, good=0.10):
    x0, x1 = win
    for y in range(y0, y1 + 1):
        cnt = Counter(room.get(x, y) for x in range(x0, x1 + 1)).most_common(2)
        if how == "mode":
            for x in xs:
                c = cnt[0][0]
                if dither and len(cnt) > 1 and room.rng.random() < dither * cnt[1][1] / (cnt[0][1] + cnt[1][1]):
                    c = cnt[1][0]
                room.put(x, y, c)
        elif how == "auto":
            p = per(room, y, win, pmax, good)
            for x in xs:
                c = None
                if p:
                    for k in sorted(range(-20, 21), key=abs):
                        if k and x0 <= x + k * p <= x1:
                            c = room.get(x + k * p, min(95, max(0, y + dy))); break
                if c is None:
                    c = cnt[0][0]
                room.put(x, y, c)
        elif how == "tile":
            p = P or per(room, y, win)
            for x in xs:
                if p:
                    for k in sorted(range(-20, 21), key=abs):
                        if k and x0 <= x + k * p <= x1:
                            room.put(x, y, room.get(x + k * p, min(95, max(0, y + dy)))); break
                else:
                    room.put(x, y, room.rng.choice(row_pool(room, y, 40, x0, x1)))
        elif how == "fix":
            xo, pp = win[0], P
            for x in xs:
                room.put(x, y, room.get(xo + (x - xo) % pp, min(95, max(0, y + dy))))

def build(name, L, R):
    r = Room(name)
    for xs, specs in ((LEFT, L), (RIGHT, R)):
        for (y0, y1, win, how, *kw) in specs:
            k = kw[0] if kw else {}
            side_fill(r, xs, y0, y1, win, how, **k)
    return r

ROOMS = {}
def room(f):
    ROOMS[f.__name__] = f
    return f

if __name__ == "__main__":
    for n in sys.argv[1:] or ROOMS:
        ROOMS[n]().save(); print("painted", n)


def complete(room, t_cols, s_of, y0, y1, pair_t, pair_s, skip=(), cmap=None, only=None):
    """Complete a partly visible prop (cut by a seam) from a whole prop of the same design: extension column t takes the
    pixel of source column s_of(t) and is recoloured through a colour map learnt from the visible columns
    pair_t[i] <-> pair_s[i] (same row), so a differently coloured cabinet keeps its own colours."""
    from collections import Counter, defaultdict
    votes = defaultdict(Counter)
    for tc, sc in zip(pair_t, pair_s):
        for y in range(y0, y1 + 1):
            votes[room.get(sc, y)][room.get(tc, y)] += 1
    cmap = cmap or {k: v.most_common(1)[0][0] for k, v in votes.items()}
    for t in t_cols:
        for y in range(y0, y1 + 1):
            c = room.get(s_of(t), y)
            if c in skip or (only and not only(t, y)):
                continue
            room.put(t, y, cmap.get(c, c))
