"""Shared helpers for the home-a group (rooms 03..10, c_01, ex_01, ex_01_fs). Only new pixels (x<51, x>=147) are written."""
import os

from PIL import Image

from palette import extract_palette

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BG = os.path.join(ROOT, "Tamaweb", "resources", "img", "background", "house")
OLD_X, W, H = 51, 162, 96
RX = OLD_X + 96
CLEAR = (0, 0, 0, 0)


class Room:
    def __init__(self, stem, furnishable=False):
        self.stem, self.furn = stem, furnishable
        src = os.path.join(HERE, "originals", ("furnishable-" if furnishable else "") + stem + ".png")
        self.orig = Image.open(src).convert("RGBA")
        self.pal = set(extract_palette(self.orig))
        self.img = Image.new("RGBA", (W, H), CLEAR)
        self.img.paste(self.orig, (OLD_X, 0))
        self.dst = os.path.join(BG, "furnishable" if furnishable else "", stem + ".png")

    def o(self, x, y):
        """Original pixel at original coordinates (clamped)."""
        return self.orig.getpixel((min(95, max(0, x)), min(95, max(0, y))))

    def put(self, x, y, c):
        if 0 <= x < W and 0 <= y < H and (x < OLD_X or x >= RX):
            self.img.putpixel((x, y), c)

    def get(self, x, y):
        return self.img.getpixel((x, y))

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def box(self, x0, y0, x1, y1, edge, fill=None):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                e = x in (x0, x1) or y in (y0, y1)
                if e:
                    self.put(x, y, edge)
                elif fill is not None:
                    self.put(x, y, fill)

    def fill_left(self, f):
        for y in range(H):
            for x in range(OLD_X):
                self.put(x, y, f(x, y))

    def fill_right(self, f):
        for y in range(H):
            for x in range(RX, W):
                self.put(x, y, f(x, y))

    def save(self):
        self.img.save(self.dst)
        return self.dst


def tile_from(room, x0, x1, y0, y1):
    """Return f(x, y) that tiles the original block x0..x1, y0..y1 (wallpaper-only region) with a column offset."""
    w = x1 - x0 + 1
    return lambda x, y, off=0: room.o(x0 + (x + off) % w, y)


def plane(vp, xref, yref, xo):
    """Row at original-coordinate column xo of a side-wall line through (xref, yref), converging on vp (original coords)."""
    return vp[1] + (yref - vp[1]) * (vp[0] - xo) / (vp[0] - xref)


def persp_window(r, vp, xl, xr, top_ref, bot_ref, frame, bar, panes, glint=None, bars=((0.5, 0.5),)):
    """Window on a side-wall plane. xl, xr in original coordinates (negative = lens side); top_ref / bot_ref are the
    rows of its top / bottom edge at xr. frame = (outer, inner, ...) colours drawn as a 3-px border."""
    outer, inner = frame
    for xo in range(xl, xr + 1):
        x = xo + OLD_X
        t = round(plane(vp, xr, top_ref, xo))
        b = round(plane(vp, xr, bot_ref, xo))
        mid = (t + b) // 2
        xm = (xl + xr) // 2
        for y in range(t, b + 1):
            kx = min(xo - xl, xr - xo)
            kt, kb = y - t, b - y
            if kt == 0 or kb == 0 or kx == 0:
                c = outer
            elif kt <= 2 or kb <= 2 or kx <= 2:
                c = inner if (kt == 1 or kb == 1 or kx == 1) else bar
            elif xo == xm or y == mid:
                c = bar
            else:
                c = panes
                if glint and (xo * 3 + y * 2) % 17 in (0, 1) and (y - t) % 5 != 0:
                    c = glint
            r.put(x, y, c)
