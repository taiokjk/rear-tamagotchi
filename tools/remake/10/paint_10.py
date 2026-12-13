"""Hand-composed 162x96 line-art room ("frame", house/10.png) and its empty variant (furnishable/10.png).

The original is a bare white room in black 1px line art, drawn in oblique projection: receding lines run
down-left on the left side wall. The wide room shows the whole room: left side wall (window, door by the
corner), back wall between corners x 60 and 143 (the original's 83 px wall, same baseboard at y 55..57,
corner cobwebs), and a right side wall receding down-right. Furniture (sideboard, floor lamp, rug) is authored in the same line/dither vocabulary. The watcher pillar overlay
(watcher_pillar_01.png) drawn at x 51 stands in the left corner (x 64) and its beam ends at the right one.
    python3 tools/remake/10/paint_10.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/10.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/10.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/10.png')

W, H = 162, 96
SHIFT = 51            # original x -> wide x (= PlayArea.OLD_X, so the pillar overlay meets the corner)
CL, CR = 64, 145      # back-wall corners
K, Wt = (0, 0, 0, 255), (255, 255, 255, 255)


class Canvas:
    def __init__(self):
        self.p = [[0] * W for _ in range(H)]

    def set(self, x, y, v=1):
        if 0 <= x < W and 0 <= y < H:
            self.p[y][x] = v

    def get(self, x, y):
        return self.p[y][x] if 0 <= x < W and 0 <= y < H else 0

    def h(self, x0, x1, y, v=1):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.set(x, y, v)

    def v(self, x, y0, y1, v=1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.set(x, y, v)

    def fill(self, x0, y0, x1, y1, v=0):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, v)

    def box(self, x0, y0, x1, y1, fill=0):
        self.fill(x0, y0, x1, y1, fill)
        self.h(x0, x1, y0)
        self.h(x0, x1, y1)
        self.v(x0, y0, y1)
        self.v(x1, y0, y1)

    def dither(self, x0, y0, x1, y1, ok=lambda x, y: True):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if (x + y) % 2 == 0 and ok(x, y):
                    self.set(x, y)

    def image(self):
        im = Image.new('RGBA', (W, H))
        im.putdata([K if self.p[y][x] else Wt for y in range(H) for x in range(W)])
        return im


# Floor lines: each side wall meets the floor in a double diagonal (two 1:1 lines two px apart).
def left_floor(y):      # outer line, meets the back-wall baseboard at the left corner
    return CL + 57 - y


def right_floor(y):
    return CR + y - 57


def paint(furnished):
    o = Image.open(ORIG).convert('L')
    c = Canvas()

    # The original square (door jamb, corner, baseboard, cobwebs) at its place in the wide room.
    for y in range(H):
        for x in range(96):
            if o.getpixel((x, y)) < 128:
                c.set(x + SHIFT, y)
    # The original's right corner lay just off its canvas; its cobweb stub is replaced by a full corner.
    c.fill(CR - 9, 46, CR + 3, 58, 0)

    # Back-wall baseboard runs corner to corner.
    c.h(CL + 8, CR - 8, 55)
    c.h(CL + 2, CR - 1, 57)

    # Right corner: vertical line, mirrored cobweb, floor diagonals receding down-right.
    c.v(CR, 0, 57)
    for y in range(47, 56):
        for x in range(CL, CL + 9):
            if o.getpixel((x - SHIFT, y)) < 128 and x > CL:
                c.set(2 * CR - x, y)
    c.h(CR - 8, CR, 55)
    for y in range(57, H):
        c.set(right_floor(y), y)
        c.set(right_floor(y) + 2, y + 0)
    # Left floor diagonals continue to the bottom edge.
    for y in range(62, H):
        c.set(left_floor(y) - 2, y)
        c.set(left_floor(y), y)

    # ---- Left side wall: the door (hinge jamb by the corner, as in the original) gets its free side.
    def lintel(x):          # outer lintel line, 1 down every 2 left
        return 2 + (SHIFT + 9 - x) // 2
    for x in range(42, SHIFT):
        c.set(x, lintel(x))
        b = 8 + (SHIFT + 7 - x) // 2     # thick inner lintel band
        c.v(x, b, b + 2)
    # Free-side jamb: thick post and thin outer frame line down to the floor line.
    for x, thick in ((42, False), (44, True), (45, True)):
        top = lintel(x) if not thick else 8 + (SHIFT + 7 - x) // 2
        c.v(x, top, CL + 55 - x)
    # Door panel between the jambs: handle near the free edge, the original's handle stub cleared.
    c.fill(SHIFT, 40, SHIFT + 1, 51, 0)
    for y in range(44, 53):
        c.set(47, y)
    c.set(48, 47); c.set(48, 48); c.set(48, 49)
    # Recessed panels (1 down every 2 left, like the lintel).
    for x in range(48, 56):
        c.set(x, 16 + (56 - x) // 2)
        c.set(x, 38 + (56 - x) // 2)
        c.set(x, 56 + (56 - x) // 2)
        c.set(x, 70 + (56 - x) // 2)
    for (y0, y1) in ((16, 38), (56, 70)):
        c.v(48, y0 + 4, y1 + 4)
        c.v(55, y0, y1)

    # Side-wall window (mostly behind the lens): double frame, cross bars, sill.
    def wtop(x):
        return 14 + (30 - x) // 2
    for x in range(6, 31):
        c.set(x, wtop(x))
        c.set(x, wtop(x) + 2)
        c.set(x, wtop(x) + 26)
        c.set(x, wtop(x) + 28)
        c.set(x, wtop(x) + 29)
        c.set(x, wtop(x) + 13)
    for x in (6, 8, 29, 30, 18):
        c.v(x, wtop(x), wtop(x) + 28)

    # ---- Back wall
    # Wall socket by the baseboard, next to the corner (fixture).
    c.box(101, 49, 105, 53)
    c.set(103, 51)

    if furnished:
        # Sideboard under the right part of the wall: top plank, two doors, legs, dithered floor shadow.
        X0, X1, TOP = 110, 142, 42
        c.box(X0 - 1, TOP, X1 + 1, TOP + 2)
        c.box(X0, TOP + 2, X1, 58)
        c.h(X0 + 1, X1 - 1, TOP + 4)
        mid = (X0 + X1) // 2
        c.v(mid, TOP + 4, 58)
        c.box(X0 + 2, TOP + 6, mid - 2, 56)
        c.box(mid + 2, TOP + 6, X1 - 2, 56)
        c.v(mid - 4, 49, 51)
        c.v(mid + 4, 49, 51)
        for lx in (X0 + 1, X1 - 2):
            c.v(lx, 59, 61)
            c.v(lx + 1, 59, 61)
        c.dither(X0 + 3, 59, X1 - 3, 61)
        # The baseboard does not show through the sideboard.

        # Floor lamp in the right corner: shade, pole, base.
        FX = 152
        for i, y in enumerate(range(22, 31)):
            c.set(FX - 3 - i // 2, y)
            c.set(FX + 3 + i // 2, y)
        c.h(FX - 3, FX + 3, 22)
        c.h(FX - 7, FX + 7, 31)
        c.fill(FX - 1, 32, FX + 1, 71, 0)
        c.v(FX, 32, 72)
        c.h(FX - 4, FX + 4, 73)
        c.h(FX - 3, FX + 3, 72)
        c.dither(FX - 5, 74, FX + 5, 75)

        # Rug: oblique parallelogram (front/back edges flat, sides receding 1:1) with a double border.
        def rug(y0, y1, xl, xr, v=1):
            for y in range(y0, y1 + 1):
                s = y1 - y
                c.set(xl + s, y, v)
                c.set(xr + s, y, v)
            c.h(xl + (y1 - y0), xr + (y1 - y0), y0, v)
            c.h(xl, xr, y1, v)
        rug(64, 86, 70, 122)
        rug(66, 84, 74, 118)
        for x in range(70, 123, 3):
            c.set(x, 87)
    return c.image()


if __name__ == '__main__':
    paint(True).save(OUT)
    paint(False).save(OUT_F)
    print('wrote', OUT, OUT_F)
