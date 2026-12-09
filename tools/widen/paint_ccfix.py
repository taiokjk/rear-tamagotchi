"""paint_ccfix.py: repaint the extensions of house/cc_02, cc_06..cc_09 (+ furnishable) as real continuation.

Texture comes from ccfix_lib.synth (patches of the room's own artwork), structure/props are hand painted here.
Usage: python3 paint_ccfix.py [cc_09 ...]
"""
import sys

from widelib import *  # noqa
from ccfix_lib import synth, apply

OUT = (72, 52, 35, 255)


def ell(room, cx, cy, rx, ry, fill, edge=OUT, shade=None, hi=None):
    for y in range(cy - ry - 1, cy + ry + 2):
        for x in range(cx - rx - 1, cx + rx + 2):
            d = ((x - cx) / (rx + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2
            d2 = ((x - cx) / (rx + 1.5)) ** 2 + ((y - cy) / (ry + 1.5)) ** 2
            if d <= 1:
                c = fill
                if shade and (x - cx) / (rx + .5) > .55:
                    c = shade
                if hi and (x - cx) / (rx + .5) < -.35 and (y - cy) / (ry + .5) < .2:
                    c = hi
                room.put(x, y, c)
            elif d2 <= 1:
                room.put(x, y, edge)


def pumpkin(room, cx, cy, rx, ry, face=None):
    base, dark, light, rib = (236, 150, 54, 255), (213, 85, 37, 255), (241, 159, 57, 255), (227, 127, 46, 255)
    ell(room, cx, cy, rx, ry, base, shade=dark, hi=light)
    for k in (-rx // 2, rx // 2 if rx > 4 else 99):
        if abs(k) < rx:
            for y in range(cy - ry + 1, cy + ry):
                room.put(cx + k, y, rib)
    stem = (66, 122, 95, 255)
    room.put(cx, cy - ry - 1, stem)
    room.put(cx, cy - ry - 2, stem)
    room.put(cx + 1, cy - ry - 3, stem)
    room.put(cx - 1, cy - ry - 1, OUT)
    room.put(cx + 1, cy - ry - 1, OUT)
    if face:
        for dx, dy in face:
            room.put(cx + dx, cy + dy, OUT)


def candle(room, x, y, h):
    wax, wax2, flame, flame2 = (241, 158, 57, 255), (226, 127, 46, 255), (255, 233, 157, 255), (245, 104, 18, 255)
    for dy in range(h):
        room.put(x, y - dy, wax2)
        room.put(x + 1, y - dy, wax)
        room.put(x - 1, y - dy, OUT)
        room.put(x + 2, y - dy, OUT)
    room.hline(x - 1, x + 2, y + 1, OUT)
    room.put(x, y - h, OUT)
    room.put(x + 1, y - h, OUT)
    room.put(x + 1, y - h - 1, flame2)
    room.put(x + 1, y - h - 2, flame)
    room.put(x, y - h - 1, (213, 85, 37, 255))


def in_lava(x, y):
    if x < 0:
        return x >= -1 - (y - 86) * 1.2 + 4 * (y == 86)
    if x > 95:
        return x <= 96 + (y - 86) * 1.0
    return True


def paint_cc09(room):
    fix = {}
    sky = [(0, 0, 95, 56)]
    dirt = [(0, 57, 95, 85)]
    low = [(0, 86, 95, 95)]
    lava = [(0, 90, 95, 95)]
    lay = [(0, 56, sky, 2, None), (57, 85, dirt, 3, None),
           (86, 95, [(0, 76, 95, 85)], 14, None)]
    apply(room, synth(room, "L", 51, lay, seed=1))
    apply(room, synth(room, "R", 15, lay, seed=2))
    for (x0, y0, x1) in ((-9, 86, -1), (96, 86, 99)):
        pass
    # props on the dirt (hand painted, in the pumpkin patch's own colours)
    pumpkin(room, -30, 68, 8, 6, face=[(-4, -1), (-3, -1), (3, -1), (4, -1), (-3, 2), (-1, 3), (1, 3), (3, 2), (-2, 2), (0, 2), (2, 3)])
    pumpkin(room, -12, 74, 4, 3)
    pumpkin(room, -44, 72, 4, 3)
    candle(room, -21, 82, 5)
    candle(room, -18, 83, 3)
    candle(room, 102, 74, 6)
    candle(room, 106, 76, 3)
    pumpkin(room, 104, 83, 4, 3)
    # dead branch growing from the ground at the far left, in the trunk's own browns
    br = [(110, 72, 48, 255), (124, 80, 54, 255), (135, 81, 49, 255)]
    pts = [(-48, 58), (-48, 52), (-47, 47), (-46, 42), (-44, 38), (-42, 35)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        line(room, x0, y0, x1, y1, br[1])
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        line(room, x0 - 1, y0, x1 - 1, y1, OUT)
        line(room, x0 + 1, y0, x1 + 1, y1, br[0])
        line(room, x0 + 2, y0, x1 + 2, y1, OUT)
    for pts2 in ([(-47, 46), (-51, 43), (-52, 40)], [(-45, 40), (-40, 37), (-38, 33)]):
        for (x0, y0), (x1, y1) in zip(pts2, pts2[1:]):
            line(room, x0, y0, x1, y1, OUT)


def paint_cc07(room):
    def yb(x):
        return 70 - x if x < 0 else 57
    SK, SK2 = (193, 104, 33, 255), (255, 181, 60, 255)
    for x in EXT:
        for y in range(96):
            if y < yb(x):
                yy = y if y <= 56 else 16 + (y - 16) % 40
                room.put(x, y, room.get(16 + (x - 16) % 11, yy))
    fx = {}
    for x in range(-51, 0):
        b = yb(x)
        if b < 96:
            fx[(x, b)] = SK
            fx[(x, b + 1)] = SK2
    for x in RIGHT:
        for y in (57, 58):
            room.put(x, y, room.get(95, y))
    fl = lambda x, y: y > yb(x) + 1
    lay = [(40, 95, [(52, 60, 85, 95)], 5, fl)]
    apply(room, synth(room, "L", 51, lay, fixed={k: v for k, v in fx.items() if 0 <= k[1] < 96}, seed=5))
    lay = [(58, 95, [(52, 60, 88, 95)], 4, None)]
    apply(room, synth(room, "R", 15, lay, seed=6))


def paint_cc08(room):
    for side, n, sd in (("L", 51, 7), ("R", 15, 8)):
        wall = [(5, 22, 30, 62)] if side == "L" else [(68, 22, 92, 62)]
        lay = [(0, 62, wall, 40, None), (63, 69, [(14, 62, 82, 68)], 3, None),
               (70, 83, [(16, 71, 78, 80)], 6, None), (84, 95, [(10, 84, 85, 95)], 8, None)]
        apply(room, synth(room, side, n, lay, seed=sd))


def paint_cc02(room):
    line_c = (34, 115, 144, 255)
    for side, n, sd in (("L", 51, 9), ("R", 15, 10)):
        ys = 70 if side == "L" else 57
        fx = {}
        for cx in range(-51, 0) if side == "L" else range(96, 111):
            fx[(cx, ys)] = line_c
        lay = [(0, ys - 1, [(80, 0, 95, 40), (2, 0, 22, 60)], 70, None), (ys + 1, 95, [(20, 62, 66, 95)], 30, None)]
        apply(room, synth(room, side, n, lay, fixed=fx, seed=sd))


A6, D6 = (79, 80, 96, 255), (232, 255, 252, 255)


def paint_cc06(room):
    fx = {}
    PX = -46  # far glass post
    for x in range(PX, 0):
        yc = round(18 - x / 3.3)
        fx[(x, yc - 1)] = A6
        fx[(x, yc)] = D6
        fx[(x, yc + 1)] = A6
        for y in range(yc + 2, 96):
            s = y + x
            if s < 67:
                fx[(x, y)] = room.get(x % 2, 20 + (y - 20) % 40) if y >= 20 else room.get(x % 2, y)
            elif s == 67 or s == 70:
                fx[(x, y)] = A6
            elif 68 <= s <= 69:
                fx[(x, y)] = D6
    yc = round(18 - PX / 3.3)
    for y in range(yc - 1, 96):
        for dx, c in ((0, A6), (1, D6), (2, A6)):
            fx[(PX + dx - 1, y)] = c
    sky = [(40, 0, 60, 34), (78, 0, 95, 34)]
    sky2 = [(72, 30, 95, 48)]
    gr = [(30, 66, 95, 95)]
    lay = [(0, 34, sky, 2, None), (35, 56, sky2, 12, None), (57, 95, gr, 12, None)]
    apply(room, synth(room, "L", 51, lay, fixed=fx, seed=3))
    lay = [(0, 34, sky, 2, None), (35, 56, sky2, 12, None), (57, 95, gr, 12, None)]
    apply(room, synth(room, "R", 15, lay, seed=4))


PAINT = {"cc_08": paint_cc08, "cc_02": paint_cc02, "cc_07": paint_cc07, "cc_06": paint_cc06, "cc_09": paint_cc09}


def paint(stem, furn):
    r = Room(stem, furn, source="furnishable-%s.png" % stem)
    PAINT[stem](r)
    return r


if __name__ == "__main__":
    for s in sys.argv[1:] or PAINT:
        for f in (False, True):
            print(paint(s, f).save())
