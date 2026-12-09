"""paint_cc.py [stem...]: widen the cc_* house backgrounds (base + furnishable). See widelib.py.

All coordinates are original art px (extension: x -51..-1 left, 96..110 right)."""
import sys
from widelib import *


def px(r, x, y):
    return r.get(x, y)


def cc_01(furn):
    r = Room("cc_01", furn, source="furnishable-cc_01.png")
    sky, rail, wall, line = px(r, 0, 0), px(r, 50, 31), px(r, 50, 36), px(r, 15, 40)
    floor, fleck = px(r, 90, 62), px(r, 80, 59)
    star_w, star_d = (254, 254, 254, 255), (59, 68, 75, 255)
    rug_a, rug_b = px(r, 12, 80), px(r, 16, 80)
    # sky: resampled rows of the original sky give the same star density, then a few new stars
    for x in EXT:
        for y in range(0, 31 if x >= 0 else 44 - x):
            r.put(x, y, sky)
    for x in range(-51, 0):
        for y in range(0, 94):
            if y < 43 - x - 2 and r.rng.random() < 0.025:
                r.put(x, y, star_d if r.rng.random() < 0.6 else star_w)
    for x in range(97, 111):
        for y in range(0, 28):
            if r.rng.random() < 0.025:
                r.put(x, y, star_d if r.rng.random() < 0.6 else star_w)
    r.put(104, 12, star_w); r.put(103, 12, star_d); r.put(105, 12, star_d); r.put(104, 11, star_d); r.put(104, 13, star_d)
    r.put(-30, 12, star_w); r.put(-31, 12, star_d); r.put(-29, 12, star_d); r.put(-30, 11, star_d); r.put(-30, 13, star_d)
    # right back wall: panel pairs every 14 px continue in phase, with the rail and frame lines
    for x in RIGHT:
        sx = 27 + (x - 27) % 14
        for y in range(31, 58):
            r.put(x, y, px(r, sx, y))
        for y in range(58, 66):
            r.put(x, y, px(r, 27 + (x - 27) % 14, y))
    # left side wall: rail, frame lines, vertical frames and baseboard follow the diagonals
    for x in LEFT:
        rt = 43 - x
        for y in range(max(rt, 0), 96):
            d = y - rt
            if d < 4:
                c = rail
            elif y >= 70 - x + 1:
                c = floor if r.rng.random() > 0.07 else fleck
            elif y == 70 - x:
                c = line
            else:
                c = wall
            r.put(x, y, c)
        # frame line diagonals (top: 48-x, bottom: 67-x)
        for yy in (48 - x, 67 - x):
            r.put(x, yy, line)
    # vertical panel posts on the side wall, wider apart toward the viewer
    for px0, gap in ((4, 0), (-10, 0), (-26, 0), (-44, 0)):
        for y in range(48 - px0, 70 - px0):
            r.put(px0, y, line)
            r.put(px0 + 2, y, line)
            r.put(px0 + 1, y, px(r, 2, 50))
    # rug: diamond pattern phase-continued, left edge continues the diagonal x = 83 - y
    for x in range(-51, 0):
        for y in range(83 - x, 96):
            d = x - (83 - y)
            if d < 3:
                r.put(x, y, px(r, d + 83 - (y - 13), y - 13))
            else:
                r.put(x, y, px(r, 15 + (x - 15) % 29, y))
    for x in range(96, 111):
        for y in range(max(x - 12, 84), 96):
            d = (y + 12) - x
            if d < 3:
                r.put(x, y, px(r, y - 13 + 12 - d, y - 13))
            else:
                r.put(x, y, px(r, 15 + (x - 15) % 29, y))
    for x in RIGHT:
        for y in range(58, 96):
            c = r.img.getpixel((x + OLD_X, y))
            if c[3] == 0:
                r.put(x, y, floor if r.rng.random() > 0.07 else fleck)
    return r


def weed(r, x, ytop, ybase, hi, lo, dark, ph=0.0):
    import math
    h = ybase - ytop
    for i in range(h + 1):
        y = ybase - i
        t = i / h
        cx = x + round(math.sin(t * 5 + ph) * 3 * t)
        w = max(1, round(3 * (1 - t) + 1))
        for k in range(w):
            r.put(cx + k, y, hi if k < w - 1 else lo)
        r.put(cx - 1, y, dark)
        r.put(cx + w, y, dark) if t > .6 else None


def coral(r, x, ybase, h, hi, lo, dark):
    import math
    def branch(x0, y0, ang, ln, depth):
        for i in range(int(round(ln))):
            xx = x0 + math.sin(ang) * i
            yy = y0 - math.cos(ang) * i
            r.put(round(xx), round(yy), hi if (i + depth) % 3 else lo)
            r.put(round(xx) + 1, round(yy), lo)
        ex, ey = x0 + math.sin(ang) * ln, y0 - math.cos(ang) * ln
        if depth < 2:
            branch(ex, ey, ang - .6, ln * .7, depth + 1)
            branch(ex, ey, ang + .6, ln * .7, depth + 1)
    branch(x, ybase, 0, h, 0)
    branch(x - 1, ybase, -.7, h * .6, 1)
    branch(x + 1, ybase, .7, h * .6, 1)


def bubble(r, cx, cy, rad, ring, fill):
    for y in range(cy - rad, cy + rad + 1):
        for x in range(cx - rad, cx + rad + 1):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
            if d <= rad + .3:
                r.put(x, y, ring if d > rad - 1.1 else fill)


def cc_02(furn):
    r = Room("cc_02", furn, source="furnishable-cc_02.png")
    def wpool(y):
        ref = r.get(95, y)
        return [r.get(x, y) for x in range(96) if dist(r.get(x, y), ref) < 28] or [ref]
    def top_l(x):
        # seabed: the original's 45-degree edge, easing out into a gently rolling floor
        return min(70 - x, 79 + (x + 30) // 14 * 0 + ((x * 7) % 5 == 0))
    wp = {y: wpool(y) for y in range(96)}
    sandpool = [r.get(x, y) for x in range(20, 90) for y in range(72, 96) if dist(r.get(x, y), (245, 217, 147)) < 20]
    sp = {y: sandpool for y in range(96)}
    for x in LEFT:
        t = top_l(x)
        for y in range(96):
            if y < t:
                r.put(x, y, r.rng.choice(wp[y]))
            else:
                r.put(x, y, r.rng.choice(sp[y]))
    for x in RIGHT:
        for y in range(96):
            if y < 57:
                r.put(x, y, r.rng.choice(wp[y]))
            else:
                r.put(x, y, r.rng.choice(sp[y]))
        r.put(x, 57, r.get(95, 57))
    dark, hi, lo = (19, 95, 101, 255), (100, 219, 120, 255), (23, 155, 124, 255)
    for sx, h, ph in ((-44, 30, 0.5), (-31, 22, 2.0), (-15, 26, 1.0)):
        weed(r, sx, top_l(sx) - h, top_l(sx) + 1, hi, lo, dark, ph)
    for x, y in ((-30, 12), (-14, 8), (-44, 30), (-36, 52), (-4, 26), (100, 14), (106, 34), (101, 48), (108, 8)):
        bubble(r, x, y, r.rng.choice((1, 2, 3)), (195, 255, 255, 255), (148, 238, 255, 255))
    coral(r, 103, 57, 12, (249, 75, 133, 255), (168, 50, 87, 255), (125, 23, 37, 255))
    for px_, py_ in ((-22, 88), (-46, 85), (104, 80)):
        for dx, dy in ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1), (1, 2), (2, 2)):
            r.put(px_ + dx, py_ + dy, (119, 191, 205, 255) if dy < 2 else (84, 114, 135, 255))
        r.hline(px_ + 1, px_ + 4, py_ + 3, (234, 189, 125, 255))
    return r


STEMS = {"cc_01": cc_01, "cc_02": cc_02}

if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")] or list(STEMS)
    for s in want:
        for furn in (False, True):
            print(STEMS[s](furn).save())
