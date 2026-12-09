"""paint_rooms.py: kitchens and bathrooms of the house backgrounds (helpers in widelib.py).

Walls/floors continue the room's own row structure (stripes, tile lines, gradients) sampled from prop-free
windows of the original; windows, shelves, pictures and plants are new props drawn in the room's palette."""
import sys
from widelib import *


def P(r, x, y):
    return r.get(x, y)


def base(r, fl, fr, ww, fw, sl=0.0, sr=0.0, dither=0.0):
    rowfill(r, fl, fr, ww, fw, sl_l=sl, sl_r=sr, dither=dither)


def picture(r, x0, y0, w, h, out, inner, fill, a, b, shade=None):
    frame(r, x0, y0, w, h, out, inner, fill, shade)
    for x in range(x0 + 2, x0 + w - 2):
        hill = y0 + h - 4 - abs(x - (x0 + w // 2)) // 2
        for y in range(y0 + 2, y0 + h - 2):
            if y >= hill:
                r.put(x, y, a if y == hill else b)


def kitchen_02(r):
    base(r, 66, 62, (86, 95), (86, 95), 1.0, 0.9)
    out, wood, light, dark = P(r, 20, 12), P(r, 26, 40), P(r, 20, 20), P(r, 25, 60)
    sky = P(r, 22, 21)
    window(r, -36, 14, 22, 26, out, P(r, 70, 14), light, pane=sky, sill=P(r, 24, 60), shade=dark)
    picture(r, 99, 18, 11, 13, out, P(r, 70, 14), P(r, 90, 30), P(r, 75, 66), P(r, 100 - 6, 55))
    shelf(r, 98, 110, 44, out, P(r, 56, 60), dark)
    return r


def kitchen_03(r):
    base(r, 61, 61, (0, 3), (0, 3))
    out, wood, hi, mid = P(r, 9, 31), P(r, 90, 40), P(r, 90, 38), P(r, 90, 55)
    face, face2 = P(r, 90, 42), P(r, 90, 43)
    window(r, -40, 8, 26, 26, out, P(r, 80, 40), P(r, 85, 28), pane=CLEAR, sill=P(r, 85, 60), shade=P(r, 85, 62))
    # base cabinet run on the left wall, same style as the cabinet next to the oven
    for x in range(-48, -10):
        r.put(x, 41, out); r.put(x, 42, hi)
        r.put(x, 43, face); r.put(x, 44, face2)
    for y in range(45, 60):
        for x in range(-48, -10):
            r.put(x, y, P(r, 80, 50))
    for x in range(-48, -10, 12):
        r.vline(x, 44, 59, out)
        r.vline(x + 1, 44, 59, P(r, 80, 50 + 1))
    r.hline(-48, -10, 60, out)
    picture(r, 99, 12, 11, 14, out, hi, P(r, 90, 5), P(r, 80, 52), P(r, 90, 55))
    return r


def kitchen_cc_01(r):
    base(r, 51, 51, (0, 4), (0, 3))
    out, lt, mid = P(r, 20, 40), P(r, 20, 36), P(r, 30, 38)
    blue, hi = P(r, 5, 38), P(r, 60, 55)
    # counter run on the left wall, like the blue cabinets under the aquarium window
    for x in range(-40, -2):
        r.put(x, 52, out); r.put(x, 53, hi)
        for y in range(54, 62):
            r.put(x, y, blue if (x % 10) else out)
        r.put(x, 62, out)
    window(r, -30, 12, 24, 22, out, lt, out, pane=CLEAR, sill=lt, shade=P(r, 5, 50))
    shelf(r, 100, 110, 30, out, hi, None)
    picture(r, 99, 10, 11, 13, out, lt, P(r, 90, 5), P(r, 75, 56), P(r, 74, 56))
    return r


def kitchen_cc_02(r):
    base(r, 62, 62, (0, 3), (0, 3))
    out, wood, hi, dk = P(r, 40, 62), P(r, 80, 50), P(r, 75, 40), P(r, 50, 60)
    window(r, -34, 8, 22, 24, P(r, 10, 12), P(r, 55, 10), P(r, 55, 8), pane=CLEAR, sill=wood, shade=dk, round_=True)
    shelf(r, -44, -22, 44, P(r, 90, 30), wood, dk)
    shelf(r, 98, 110, 36, P(r, 90, 30), wood, dk)
    return r


def kitchen_cc_03(r):
    base(r, 62, 62, (0, 5), (0, 5), dither=0.35)
    out, g1, g2 = P(r, 40, 20), P(r, 30, 60), P(r, 60, 62)
    red = P(r, 50, 40)
    window(r, -34, 10, 24, 24, out, g1, g1, pane=CLEAR, sill=g1, shade=out)
    return r


def bathroom_01(r):
    base(r, 62, 62, (30, 60), (30, 60))
    out, tl, tw = P(r, 60, 12), P(r, 80, 13), P(r, 70, 13)
    blue = P(r, 4, 14)
    window(r, -34, 10, 22, 24, out, P(r, 80, 5), P(r, 60, 12), pane=CLEAR, sill=P(r, 80, 5), shade=P(r, 60, 13))
    shelf(r, 98, 110, 30, out, P(r, 60, 10), P(r, 60, 13))
    return r


def bathroom_cc_01(r):
    wall, floor, skirt = P(r, 30, 4), P(r, 70, 72), P(r, 70, 62)
    for x in EXT:
        for y in range(H):
            r.put(x, y, wall if y < 60 else skirt if y < 62 else floor)
    fan_lines(r, (50, 40), 62, range(-90, 190, 14), P(r, 60, 66))
    out = P(r, 62, 22)
    window(r, -34, 10, 22, 24, P(r, 40, 20), P(r, 20, 10), P(r, 30, 8), pane=CLEAR, sill=P(r, 20, 10), shade=P(r, 30, 20))
    shelf(r, 98, 110, 30, P(r, 40, 20), P(r, 20, 10), P(r, 30, 20))
    return r


def bathroom_cc_02(r):
    base(r, 62, 62, (0, 3), (0, 3))
    wood, dk = P(r, 2, 50), P(r, 20, 20)
    window(r, -34, 8, 22, 22, P(r, 36, 32), P(r, 5, 60), dk, pane=CLEAR, sill=P(r, 2, 40), shade=dk, round_=True)
    shelf(r, 98, 110, 38, P(r, 36, 32), wood, dk)
    return r


def bathroom_cc_03(r):
    base(r, 62, 62, (0, 5), (0, 5), dither=0.35)
    out, g1 = P(r, 60, 25), P(r, 40, 50)
    window(r, -34, 10, 22, 26, out, g1, out, pane=CLEAR, sill=g1, shade=out)
    return r


def animal_bathroom_01(r):
    base(r, 57, 57, (0, 3), (0, 3))
    out, lt, mid = P(r, 20, 30), P(r, 80, 30), P(r, 85, 45)
    window(r, -34, 8, 22, 24, out, mid, out, pane=CLEAR, sill=mid, shade=out)
    shelf(r, 98, 110, 30, out, lt, mid)
    return r


FUNCS = {k: v for k, v in globals().items() if k.split("_")[0] in ("kitchen", "bathroom", "animal") and callable(v) and not k.startswith("_")}
FUNCS.pop("base", None)


def paint(stem, furn=False):
    r = Room(stem, False)
    FUNCS[stem](r)
    return r


if __name__ == "__main__":
    for s in sys.argv[1:] or FUNCS:
        print(paint(s).save())
