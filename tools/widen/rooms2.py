from paint_sp2 import *

@room
def arcade_01():
    r = build("arcade_01",
        L=[(0, 21, (12, 28), "fix", dict(P=12)), (22, 57, (12, 28), "fix", dict(P=12)), (58, 95, (12, 28), "mode")],
        R=[(0, 21, (72, 90), "fix", dict(P=12)), (22, 57, (72, 90), "fix", dict(P=12)), (58, 95, (70, 90), "mode")])
    # the arch tails (rows 12..30) must not repeat: re-lay the plain checker there from the clean rows 0..11
    for xs in (LEFT, RIGHT):
        for x in xs:
            for y in range(12, 31):
                r.put(x, y, r.get(12 + (x - 12) % 12, y % 12))
    # left blue cabinet: base spans -27..13, the original shows its right 14 columns; centre cabinet (29..69) is the template
    complete(r, range(-27, 0), lambda t: 49 + (t + 7), 22, 90, range(0, 14), range(56, 70))
    # next cabinet in the row, only its right edge (x -51..-42) peeks in: purple colours like the right-hand machine
    complete(r, range(-51, -41), lambda t: 60 + (t + 51), 22, 90, range(82, 96), range(29, 43))
    # right purple cabinet: base starts at 82
    complete(r, range(96, 111), lambda t: 29 + (t - 82), 22, 90, range(82, 96), range(29, 43))
    return r

def cmap_of(r, pair_t, pair_s, y0, y1):
    from collections import Counter, defaultdict
    votes = defaultdict(Counter)
    for tc, sc in zip(pair_t, pair_s):
        for y in range(y0, y1 + 1):
            votes[r.get(sc, y)][r.get(tc, y)] += 1
    return {k: v.most_common(1)[0][0] for k, v in votes.items()}

@room
def arcade_02():
    r = Room("arcade_02")
    wall, wallL = r.get(60, 3), r.get(0, 3)
    # right: back wall, ledge, striped floor continue as row structure
    side_fill(r, RIGHT, 0, 95, (60, 95), "mode")
    # left: hot-pink side wall above a diagonal skirting (1 px/col, like the original's at x 0..8), floor stripes below
    floor_rows = {y: r.get(0, y) for y in range(96)}
    for x in LEFT:
        edge = 41 - x
        for y in range(96):
            if y < edge:
                r.put(x, y, wallL)
            elif y == edge:
                r.put(x, y, r.get(8, 23))
            else:
                r.put(x, y, floor_rows[min(95, max(43, y))])
    blue = 65  # arm left edge of the blue cabinet (template), 21 px wide spacing
    tmpl = lambda left: (lambda t: blue + (t - left))
    # right: red cabinet is cut at 95 -> finish it, then the next one's arms at 108
    cm = cmap_of(r, range(86, 96), range(65, 75), 5, 41)
    complete(r, range(96, 108), tmpl(86), 5, 41, [], [], cmap=cm)
    complete(r, range(108, 111), tmpl(107), 5, 41, [], [], cmap={k: (v if v != (255, 85, 140, 255) else v) for k, v in cm.items()})
    return r

@room
def gym_01():
    r = Room("gym_01")
    # vertical wall stripes: period 18 from x=0 (light 8, line, dark 8, line) read off the clean row 5
    for xs in (LEFT, RIGHT):
        for x in xs:
            for y in range(0, 42):
                r.put(x, y, r.get(x % 18, 5))
    side_fill(r, LEFT, 42, 95, (0, 3), "mode")
    side_fill(r, RIGHT, 42, 95, (92, 95), "mode")
    return r

def auto2(name, lw, rw, pm=30, good=0.10):
    r = Room(name)
    side_fill(r, LEFT, 0, 95, lw, "auto", pmax=pm, good=good)
    side_fill(r, RIGHT, 0, 95, rw, "auto", pmax=pm, good=good)
    return r

@room
def music_classroom_01():
    r = Room("music_classroom_01")
    for xs in (LEFT, RIGHT):
        side_fill(r, xs, 0, 29, (0, 95), "fix", P=38 if False else 38)
    # music notes: period 38 in x on the wall (rows 10..29); desks and floor below
    for xs in (LEFT, RIGHT):
        side_fill(r, xs, 28, 49, (0, 95), "fix", P=50)
    side_fill(r, RIGHT, 50, 66, (0, 14), "fix", P=96)
    side_fill(r, LEFT, 50, 66, (0, 95), "fix", P=50)
    for xs in (LEFT, RIGHT):
        for y in range(67, 96):
            bp = row_period(r, y, 0, 95, 20, 70)
            p = bp[1]
            for x in xs:
                for k in sorted(range(-4, 5), key=abs):
                    if k and 0 <= x + k * p <= 95:
                        r.put(x, y, r.get(x + k * p, y)); break
    return r

def mk2(name, bands_l, bands_r, pm=30, good=0.10):
    """bands: (y0, y1, (x0, x1)) clean source window per band of rows; 'auto' per row (own period, else dominant colour)."""
    def f():
        r = Room(name)
        for xs, bands in ((LEFT, bands_l), (RIGHT, bands_r)):
            for (y0, y1, win) in bands:
                side_fill(r, xs, y0, y1, win, "auto", pmax=pm, good=good)
        return r
    f.__name__ = name
    ROOMS[name] = f

mk2("mall_interior_01", [(0, 95, (0, 12))], [(0, 95, (84, 95))], 18)
mk2("clinic_01", [(0, 95, (0, 6))], [(0, 95, (90, 95))], 20)
mk2("classroom_01", [(0, 95, (0, 12))], [(0, 95, (84, 95))], 30)
mk2("restaurant_01", [(0, 95, (0, 12))], [(0, 95, (84, 95))], 30)
mk2("homeworld_getaways_01", [(0, 95, (0, 12))], [(0, 95, (84, 95))], 30)
mk2("parents_house_01", [(0, 95, (0, 4))], [(0, 95, (90, 95))], 30)
mk2("post_office_01", [(0, 95, (0, 8))], [(0, 95, (88, 95))], 30)
mk2("wedding_01", [(0, 95, (0, 12))], [(0, 95, (84, 95))], 30)
mk2("fortune_teller_01", [(0, 95, (0, 12))], [(0, 95, (84, 95))], 30)
mk2("reviver_01", [(0, 95, (0, 12))], [(0, 95, (84, 95))], 30)

@room
def battle_01():
    r = Room("battle_01")
    for xs in (LEFT, RIGHT):
        side_fill(r, xs, 0, 95, (0, 95), "mode")
    return r

def _ov(name, win_l, win_r):
    r = Room(name)
    for xs, w in ((LEFT, win_l), (RIGHT, win_r)):
        side_fill(r, xs, 0, 95, w, "auto", pmax=30, good=0.05)
    return r

@room
def dark_overlay():
    return _ov("dark_overlay", (0, 95), (0, 95))

@room
def wedding_overlay():
    return _ov("wedding_overlay", (0, 95), (0, 95))

@room
def fortune_teller_01_underlay():
    return _ov("fortune_teller_01_underlay", (0, 30), (66, 95))

def paint_aquarium_overlay():
    """Tank frame spanning the whole wide scene (so it is NOT pixel-exact at 51..146 and check.py cannot apply):
    original corners stay at the outer edges (cols 0..19 at x 0..19, cols 85..95 at x 151..161); between them the
    ray- and rock-free stretch cols 64..80 repeats (period 17). One light ray, not many."""
    import numpy as np
    from PIL import Image as I
    arr = np.array(Room("aquarium_01_overlay").orig)
    a = np.zeros((96, 162, 4), np.uint8)
    a[:, 0:20] = arr[:, 0:20]
    a[:, 151:162] = arr[:, 85:96]
    for x in range(20, 151):
        a[:, x] = arr[:, 64 + (x - 150) % 17]
    # the ray of the original, once, between x 20 and 70 so the tank keeps its light shaft
    for x in range(20, 56):
        a[4:54, x] = np.where(arr[4:54, x:x+1, 3] > 0, arr[4:54, x], a[4:54, x])
    return I.fromarray(a, "RGBA")


if __name__ == "__main__":
    import sys
    for n in sys.argv[1:] or list(ROOMS) + ["aquarium_01_overlay"]:
        if n == "aquarium_01_overlay":
            paint_aquarium_overlay().save(os.path.join(BG, n + ".png"))
        else:
            ROOMS[n]().save()
        print("painted", n)
