"""Shared helpers for the phase-2 painters. Coordinates are ORIGINAL art px: x -51..-1 is the lens-side strip,
x 96..110 the right strip; the original itself (0..95) is never touched."""
import os
import random

from PIL import Image

from palette import extract_palette

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BG = os.path.join(ROOT, "Tamaweb", "resources", "img", "background", "house")
OLD_X, W, H = 51, 162, 96
LEFT = range(-51, 0)
RIGHT = range(96, 111)
EXT = list(LEFT) + list(RIGHT)
CLEAR = (0, 0, 0, 0)


class Room:
    def __init__(self, stem, furnishable=False, source=None):
        """stem like 'cc_01'; furnishable selects house/furnishable/. source: stem of originals file to sample
        extension content from (e.g. the empty furnishable room) while palette/seam come from the real original."""
        self.stem, self.furn = stem, furnishable
        pre = "furnishable-" if furnishable else ""
        self.orig = Image.open(os.path.join(HERE, "originals", pre + stem + ".png")).convert("RGBA")
        self.src = Image.open(os.path.join(HERE, "originals", source)).convert("RGBA") if source else self.orig
        self.pal = list(dict.fromkeys(extract_palette(self.orig)))
        self.img = Image.new("RGBA", (W, H), CLEAR)
        self.img.paste(self.orig, (OLD_X, 0))
        self.rng = random.Random(stem)

    def get(self, x, y):
        return self.src.getpixel((x, y))

    def snap(self, c):
        if c == CLEAR or c in self.pal:
            return c
        return min(self.pal, key=lambda p: sum((a - b) ** 2 for a, b in zip(p, c)))

    def put(self, x, y, c):
        if x in LEFT or x in RIGHT:
            if 0 <= y < H:
                self.img.putpixel((x + OLD_X, y), self.snap(c))

    def hline(self, x0, x1, y, c):
        for x in range(x0, x1 + 1):
            self.put(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(y0, y1 + 1):
            self.put(x, y, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            self.hline(x0, x1, y, c)

    def band(self, y0, y1, anchor, period, xs=None):
        """Periodic continuation of rows y0..y1: extension column x copies source column
        anchor + (x - anchor) % period, so a repeating pattern (wallpaper, rug, boards) carries on in phase."""
        for x in (xs if xs is not None else EXT):
            sx = anchor + (x - anchor) % period
            for y in range(y0, y1 + 1):
                self.put(x, y, self.get(sx, y))

    def sprite(self, x0, y0, rows, keys):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in keys:
                    self.put(x0 + dx, y0 + dy, keys[ch])

    def save(self):
        d = os.path.join(BG, "furnishable" if self.furn else "", self.stem + ".png")
        self.img.save(d)
        return d


def period_of(room, y0, y1, x0=0, x1=95, pmin=3, pmax=40):
    """Best horizontal period of rows y0..y1 of the source (lowest mismatch)."""
    best = []
    for p in range(pmin, pmax):
        bad = n = 0
        for x in range(x0, x1 - p):
            for y in range(y0, y1 + 1):
                n += 1
                bad += room.get(x, y) != room.get(x + p, y)
        best.append((bad / n, p))
    return sorted(best)[:5]


def tile_cols(x, a, p, side=None):
    """Source column for extension column x of a pattern with period p that is valid on columns a..a+p-1."""
    return a + (x - a) % p


def tile(room, y0, y1, a, p, xs=None, dy=0):
    for x in (xs if xs is not None else EXT):
        sx = tile_cols(x, a, p)
        for y in range(y0, y1 + 1):
            room.put(x, y, room.get(sx, y + dy))


def resample(room, y0, y1, a, b, xs=None, bias=None):
    """Noise/gradient rows: each pixel = a random pixel of the same row among source columns a..b."""
    for x in (xs if xs is not None else EXT):
        for y in range(y0, y1 + 1):
            room.put(x, y, room.get(room.rng.randint(a, b), y))


def stars(room, y0, y1, xs, white, dim, n):
    pts = set()
    for _ in range(n):
        pts.add((room.rng.choice(xs), room.rng.randint(y0, y1)))
    for x, y in pts:
        big = room.rng.random() < 0.25
        room.put(x, y, white)
        if big:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                room.put(x + dx, y + dy, dim)


def dist(a, b):
    return sum((p - q) ** 2 for p, q in zip(a[:3], b[:3])) ** 0.5


def row_pool(room, y, thresh=45, x0=0, x1=95):
    """Pixels of source row y that look like the row's background (close to the row median colour)."""
    row = [room.get(x, y) for x in range(x0, x1 + 1)]
    med = sorted(row, key=lambda c: sum(c[:3]))[len(row) // 2]
    pool = [c for c in row if dist(c, med) <= thresh]
    return pool or row


def texture(room, y0, y1, xs=None, thresh=45, x0=0, x1=95, ymap=None, cond=None):
    """Fill extension rows y0..y1 with noise drawn from the same rows' background pixels."""
    pools = {y: row_pool(room, y, thresh, x0, x1) for y in range(y0, y1 + 1)}
    for x in (xs if xs is not None else EXT):
        for y in range(y0, y1 + 1):
            if cond is None or cond(x, y):
                room.put(x, y, room.rng.choice(pools[y]))


def disc(room, cx, cy, rx, ry, c):
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) / (rx + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2 <= 1:
                room.put(x, y, c)


def line(room, x0, y0, x1, y1, c):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        room.put(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)


def getf(room, x, y):
    """Pixel of the final image in original coordinates."""
    return room.img.getpixel((x + OLD_X, y))


def shear_left(room, P, m, sx0, ytop_fill=None, xs=None):
    """Side wall continuing to the left along perspective lines that drop m rows per column going left.
    Source window = original columns sx0..sx0+P-1."""
    for x in (xs if xs is not None else LEFT):
        k = -((x - sx0) // P)  # smallest k>=0 with x+kP >= sx0
        sx = x + k * P
        for y in range(H):
            sy = y - m * k * P
            if 0 <= sy < H:
                room.put(x, y, room.get(sx, sy))
            elif ytop_fill:
                room.put(x, y, ytop_fill(x, y))
            else:
                room.put(x, y, room.get(sx, 0 if sy < 0 else H - 1))


def room_strips(room, fy, Pw, Pf, a=14, yb0=None, mf=1.0, mw=1.0, d0=0, wrap=(0, 20), Pw_r=None, Pf_r=None):
    """Generic continuation. Back wall rows < fy, floor rows >= fy (original coordinates).
    Right strip: both bands continue periodically (period Pw for wall, Pf for floor), in phase with column 95.
    Left strip: the side wall recedes along perspective lines; wall columns come from the back wall pattern
    (period Pw, window starting at column a) sheared by mw rows per column, the floor from the floor pattern
    sheared by mf. yb0 = floor/wall boundary on the side wall at x = 0; it moves down mf rows per column."""
    Pw_r, Pf_r = Pw_r or Pw, Pf_r or Pf
    for x in RIGHT:
        for y in range(H):
            P = Pw_r if y < fy else Pf_r
            room.put(x, y, room.get(96 - P + (x - 96) % P, y))
    if yb0 is None:
        yb0 = fy
    for x in LEFT:
        yb = round(yb0 - mf * x)
        for y in range(H):
            if y < yb:
                dy = round(d0 - mw * x)
                sy = y - dy
                wa, wb = wrap
                if sy < wa:
                    sy = wa + (sy - wa) % (wb - wa)
                sy = min(sy, fy - 2)
                sx = a + (x - a) % Pw
                room.put(x, y, room.get(sx, sy))
            else:
                dy = round(-mf * x * 0.0)
                sx = a + (x - a) % Pf
                sy = fy + 2 + (y - yb) % max(1, H - fy - 3) if False else y
                room.put(x, y, room.get(sx, sy))


def side_wall(room, P, m, top=6, xs=None, src_x0=0):
    """Left strip as the continuation of the visible side wall: its columns src_x0..src_x0+P-1 repeat leftwards,
    each repeat sheared down by m rows per column (the floor line recedes along the same slope). Rows that
    would come from above the picture wrap inside the top `top` rows (frieze/ceiling)."""
    for x in (xs if xs is not None else LEFT):
        k = -((x - src_x0) // P)
        sx = x + k * P
        dy = round(m * (sx - x))
        for y in range(H):
            sy = y - dy
            if sy < 0:
                sy = (sy % top) if top else 0
            room.put(x, y, room.get(sx, sy))


def strips(r, fy, lw, lf, rw, rf, yb0=None, mf=0.0, mw=0.0, wrap=(0, 8), floor_only_right=False):
    """Windowed continuation. lw/lf/rw/rf = (first source column, period) for the left wall, left floor,
    right wall, right floor; every window must be free of props (the caller checks the preview).
    Left strip: floor/wall boundary at yb0 - mf*x (it recedes down the picture going left); pixels come from the
    window, sheared by mw (wall) / mf (floor) rows per column so diagonal lines keep their slope.
    Rows >= fy belong to the floor band on the right strip."""
    yb0 = fy if yb0 is None else yb0
    for x in RIGHT:
        for y in range(H):
            a, P = rw if y < fy else rf
            r.put(x, y, r.get(a + (x - a) % P, y))
    for x in LEFT:
        yb = round(yb0 - mf * x)
        for y in range(H):
            if y < yb:
                a, P = lw
                sx = a + (x - a) % P
                sy = y - round(mw * (sx - x))
                wa, wb = wrap
                if sy < wa:
                    sy = wa + (sy - wa) % (wb - wa)
                sy = min(sy, fy - 2)
            else:
                a, P = lf
                sx = a + (x - a) % P
                sy = y - round(mf * (sx - x))
                sy = max(fy + 2, min(sy, H - 1))
            r.put(x, y, r.get(sx, sy))


def lattice(room, y0, y1, x0, x1, Ps=range(2, 49), dys=range(-24, 25), step=2, ymin=None):
    """Best (P, dy) with p(x, y) == p(x + P, y + dy) inside the box (a translation lattice of a floor)."""
    best = []
    for P in Ps:
        for dy in dys:
            bad = n = 0
            for x in range(x0, x1 - P, step):
                for y in range(y0, y1, step):
                    y2 = y + dy
                    if y0 <= y2 < y1:
                        n += 1
                        bad += room.get(x, y) != room.get(x + P, y2)
            if n > 150:
                best.append((bad / n, P, dy))
    return sorted(best)[:3]


def fill_lattice(room, P, dy, win, pred, fallback=None):
    """Paint every extension pixel where pred(x, y) holds by translating along (P, dy) into window
    win = (x0, y0, x1, y1) of the original."""
    wx0, wy0, wx1, wy1 = win
    for x in EXT:
        for y in range(H):
            if not pred(x, y):
                continue
            got = None
            for k in sorted(range(-12, 13), key=abs):
                if k == 0:
                    continue
                sx, sy = x + k * P, y + k * dy
                if wx0 <= sx <= wx1 and wy0 <= sy <= wy1:
                    got = room.get(sx, sy)
                    break
            if got is None and fallback:
                got = fallback(x, y)
            if got is not None:
                room.put(x, y, got)


def build(room, fy, wall, floor, yb0, slope, slice_x, slice_h=(-2, 4), right_wall=None, right_floor=None,
          wall_rows=None, floor_fb=None, right_from=96):
    """Generic widening.
    wall = (x0, P, ya, yb): prop-free back-wall window columns x0..x0+P-1 rows ya..yb, tiled in phase with row wrap
    floor = (P, dy, (wx0, wy0, wx1, wy1)) translation lattice of the floor (see lattice()).
    Left strip: side wall boundary at y = yb0 - slope*x (x<0); the original column slice_x supplies the
    skirting/edge rows (offsets slice_h around the boundary), translated along the slope."""
    x0, P, ya, yb = wall
    def wall_px(x, y):
        sx = x0 + (x - x0) % P
        sy = ya + (y - ya) % (yb - ya + 1)
        return room.get(sx, sy)
    fP, fdy, fwin = floor
    wx0, wy0, wx1, wy1 = fwin
    def floor_px(x, y):
        for k in sorted(range(-14, 15), key=abs):
            if k == 0:
                continue
            sx, sy = x + k * fP, y + k * fdy
            if wx0 <= sx <= wx1 and wy0 <= sy <= wy1:
                return room.get(sx, sy)
        return floor_fb(x, y) if floor_fb else room.get(wx0, min(max(y, wy0), wy1))
    for x in LEFT:
        yb_ = round(yb0 - slope * x)
        for y in range(H):
            if y < yb_ + slice_h[0]:
                room.put(x, y, wall_px(x, y))
            elif y <= yb_ + slice_h[1]:
                room.put(x, y, room.get(slice_x, min(95, max(0, y - yb_ + (round(yb0 - slope * slice_x))))))
            else:
                room.put(x, y, floor_px(x, y))
    for x in RIGHT:
        for y in range(H):
            room.put(x, y, wall_px(x, y) if y < fy else floor_px(x, y))


def proj_left(room, vp, yb0, fy, wall, ytop=0, floor=None, floor_fb=None, xs=None, tex_room=None):
    """Left strip = the back-wall texture mapped onto the receding side-wall plane (vanishing point vp).
    wall=(a, P): prop-free back-wall columns a..a+P-1 (rows 0..fy-1) are the texture; the side wall floor line is at
    row yb0 at x=0 and runs to the vanishing point; floor=(P, dy, window) translation lattice for the floor."""
    vx, vy = vp
    k0 = (yb0 - vy) / (fy - vy)
    a, P = wall
    t = tex_room or room
    if floor:
        fP, fdy, (wx0, wy0, wx1, wy1) = floor
    def floor_px(x, y):
        for k in sorted(range(-14, 15), key=abs):
            if k == 0:
                continue
            sx, sy = x + k * fP, y + k * fdy
            if wx0 <= sx <= wx1 and wy0 <= sy <= wy1:
                return room.get(sx, sy)
        return floor_fb(x, y) if floor_fb else room.get(wx0, min(max(y, wy0), wy1))
    for x in (xs if xs is not None else LEFT):
        s = (vx - x) / vx
        yb = vy + (yb0 - vy) * s
        u = (-x) / (s * k0) if s * k0 else 0
        sx = a + int(u) % P
        for y in range(H):
            if y < yb:
                v = vy + (y - vy) / (s * k0)
                v = max(ytop, min(fy - 1, int(round(v))))
                room.put(x, y, t.get(sx, v))
            elif floor:
                room.put(x, y, floor_px(x, y))


def wide(room, fy, bands, floor, slope, yb0, slice_x, slice_rows=(0, 6), lf=None, rbands=None, floor_fb=None,
         right_floor=None, ceil=None):
    """Indoor widening. bands = [(y0, y1, x0, P)]: prop-free back-wall strips (same rows) tiled in x over both
    strips. floor = (P, dy, window) lattice. Left strip: wall down to the receding skirting line
    y = yb0 - slope*x (the original column slice_x supplies skirting rows slice_rows relative to its own line),
    floor below it. ceil = (y_at_x0, slope_up) optional diagonal ceiling edge drawn with ceil colour rows."""
    fP, fdy, (wx0, wy0, wx1, wy1) = floor
    def floor_px(x, y):
        for k in sorted(range(-14, 15), key=abs):
            if k == 0:
                continue
            sx, sy = x + k * fP, y + k * fdy
            if wx0 <= sx <= wx1 and wy0 <= sy <= wy1:
                return room.get(sx, sy)
        return floor_fb(x, y) if floor_fb else room.get(wx0, min(max(y, wy0), wy1))
    def wall_px(x, y, bs):
        for (y0, y1, x0, P) in bs:
            if y0 <= y <= y1:
                return room.get(x0 + (x - x0) % P, y)
        return None
    own = round(yb0 - slope * slice_x)
    for x in EXT:
        left = x < 0
        bs = bands
        yb = round(yb0 - slope * x) if left else fy
        for y in range(H):
            c = None
            if y < yb + (slice_rows[0] if left else 0):
                c = wall_px(x, y, bs)
            elif left and y <= yb + slice_rows[1]:
                c = room.get(slice_x, min(95, max(0, own + (y - yb))))
            if c is None:
                c = floor_px(x, y)
            room.put(x, y, c)


def row_period(room, y, x0, x1, pmin=2, pmax=60):
    best = None
    for p in range(pmin, pmax):
        bad = n = 0
        for x in range(x0, x1 - p):
            n += 1
            bad += room.get(x, y) != room.get(x + p, y)
        if n > 12:
            s = bad / n + 0.0004 * p
            if best is None or s < best[0]:
                best = (s, p)
    return best


def tile_row(room, y, xs, x0, x1, p):
    """Fill extension columns xs of row y by translating by multiples of p into the window x0..x1."""
    for x in xs:
        for k in sorted(range(-14, 15), key=abs):
            if k and x0 <= x + k * p <= x1:
                room.put(x, y, room.get(x + k * p, y))
                break


def autofill(room, y0, y1, xs, win, pmax=30, good=0.12, thresh=40, cond=None):
    """Per row: tile the window's row by its own best period if it is periodic enough, otherwise noise from the
    row's background pixels. Keeps horizontal structure (stripes, dither, bricks) in phase with the original."""
    x0, x1 = win
    for y in range(y0, y1 + 1):
        bp = row_period(room, y, x0, x1, 2, pmax)
        pool = row_pool(room, y, thresh, x0, x1)
        for x in xs:
            if cond is not None and not cond(x, y):
                continue
            if bp and bp[0] < good + 0.0004 * bp[1]:
                p = bp[1]
                for k in sorted(range(-20, 21), key=abs):
                    if k and x0 <= x + k * p <= x1:
                        room.put(x, y, room.get(x + k * p, y))
                        break
            else:
                room.put(x, y, room.rng.choice(pool))


def diagonal(room, x_from, y_from, slope, c, xs, th=1, below=None):
    """Draw a line y = y_from + slope*(x - x_from) for the extension columns xs, thickness th rows."""
    for x in xs:
        y = round(y_from + slope * (x - x_from))
        for t in range(th):
            room.put(x, y + t, c)


def wedge(room, x_from, y_from, slope, c, xs, cond=None, ymax=H):
    """Fill below the line y = y_from + slope*(x-x_from) with colour (or callable(x,y))."""
    for x in xs:
        yl = round(y_from + slope * (x - x_from))
        for y in range(max(0, yl), ymax):
            if cond is None or cond(x, y):
                room.put(x, y, c(x, y) if callable(c) else c)


def cloud(room, cx, cy, w, hi, mid, lo):
    """Procedural pixel cloud: flat bottom, bumpy top."""
    import math
    for x in range(cx - w, cx + w + 1):
        t = (x - cx) / w
        top = cy - int(round((1 - t * t) ** .6 * (w * .45) * (1 + .35 * math.sin(x * 1.7))))
        for y in range(top, cy + 1):
            c = hi if y < cy - 1 else mid
            if y == top:
                c = hi
            if y == cy:
                c = lo
            room.put(x, y, c)


def wide2(room, fy, wall_win, floor_win, yb0, slope, slice_x=None, slice_rows=(-1, 4), wall_good=0.12, floor_good=0.12,
          wall_thresh=40, floor_thresh=40, left_floor_from=None, pmax=30):
    """autofill-based indoor widening (see autofill). The left strip's wall/floor boundary recedes down-left along
    y = yb0 - slope*x; the original column slice_x supplies the skirting rows around that line."""
    own = round(yb0 - slope * slice_x) if slice_x is not None else None
    wallp, floorp = {}, {}
    for y in range(H):
        wallp[y] = (row_period(room, y, *wall_win, 2, pmax), row_pool(room, y, wall_thresh, *wall_win))
        floorp[y] = (row_period(room, y, *floor_win, 2, pmax), row_pool(room, y, floor_thresh, *floor_win))
    def fill(x, y, win, info, good):
        bp, pool = info
        if bp and bp[0] < good + 0.0004 * bp[1]:
            p = bp[1]
            for k in sorted(range(-20, 21), key=abs):
                if k and win[0] <= x + k * p <= win[1]:
                    return room.get(x + k * p, y)
        return room.rng.choice(pool)
    for x in EXT:
        left = x < 0
        yb = round(yb0 - slope * x) if left else fy
        for y in range(H):
            if y < yb + (slice_rows[0] if left and slice_x is not None else 0):
                c = fill(x, y, wall_win, wallp[y], wall_good)
            elif left and slice_x is not None and y <= yb + slice_rows[1]:
                c = room.get(slice_x, min(95, max(0, own + (y - yb))))
            else:
                c = fill(x, y, floor_win, floorp[y], floor_good)
            room.put(x, y, c)


def wide3(room, fy, wall_tile=None, wall_win=None, floor_bands=(), lattice_floor=None, slice_x=None, yb0=None,
          slope=0, slice_rows=(-1, 4), pmax=30, good=0.12, ylimit=None, tile_rows=None):
    """Indoor/outdoor widening: wall rows (< fy) are a 2D tile of the prop-free window wall_tile=(x0, P)
    (rows wrap inside tile_rows when given) or autofill rows from wall_win. Floor rows use lattice_floor=(P, dy, win)
    when given, else autofill per band floor_bands=[(y0, y1, (x0, x1))]. Left strip boundary recedes along slope."""
    def band_win(y):
        for (a, b, w) in floor_bands:
            if a <= y <= b:
                return w
        return floor_bands[-1][2]
    info = {}
    def autof(x, y, win):
        key = (y, win)
        if key not in info:
            info[key] = (row_period(room, y, *win, 2, pmax), row_pool(room, y, 40, *win))
        bp, pool = info[key]
        if bp and bp[0] < good + 0.0004 * bp[1]:
            p = bp[1]
            for k in sorted(range(-20, 21), key=abs):
                if k and win[0] <= x + k * p <= win[1]:
                    return room.get(x + k * p, y)
        return room.rng.choice(pool)
    def lat(x, y):
        fP, fdy, (wx0, wy0, wx1, wy1) = lattice_floor
        for k in sorted(range(-14, 15), key=abs):
            if k:
                sx, sy = x + k * fP, y + k * fdy
                if wx0 <= sx <= wx1 and wy0 <= sy <= wy1:
                    return room.get(sx, sy)
        return room.get(wx0, min(max(y, wy0), wy1))
    yb0 = fy if yb0 is None else yb0
    own = round(yb0 - slope * slice_x) if slice_x is not None else None
    for x in EXT:
        left = x < 0
        yb = round(yb0 - slope * x) if left else fy
        for y in range(H):
            if y < yb + (slice_rows[0] if left and slice_x is not None else 0):
                if wall_tile:
                    x0, P = wall_tile
                    yy = y
                    if tile_rows and yy >= tile_rows[1]:
                        yy = tile_rows[0] + (yy - tile_rows[0]) % (tile_rows[1] - tile_rows[0])
                    c = room.get(x0 + (x - x0) % P, yy)
                else:
                    c = autof(x, y, wall_win)
            elif left and slice_x is not None and y <= yb + slice_rows[1]:
                c = room.get(slice_x, min(95, max(0, own + (y - yb))))
            elif lattice_floor:
                c = lat(x, y)
            else:
                c = autof(x, y, band_win(y))
            room.put(x, y, c)


def wide4(room, L, R, pmax=30, good=0.12, thresh=40):
    """Two-sided widening. L/R = dict(wall=(x0,x1), floor=(x0,x1), line=(y0, slope), edge=colour|None, wall_tile=(x0,P),
    tile_rows=(a,b), lat=(P,dy,win)). The wall/floor boundary on the left runs y = y0 + slope*(-x), on the right
    y = y0 + slope*(x-95). Rows are autofilled (see autofill) from the prop-free windows."""
    cache = {}
    def autof(x, y, win):
        key = (y, win)
        if key not in cache:
            cache[key] = (row_period(room, y, *win, 2, pmax), row_pool(room, y, thresh, *win))
        bp, pool = cache[key]
        if bp and bp[0] < good + 0.0004 * bp[1]:
            p = bp[1]
            for k in sorted(range(-20, 21), key=abs):
                if k and win[0] <= x + k * p <= win[1]:
                    return room.get(x + k * p, y)
        return room.rng.choice(pool)
    def lat(x, y, lt):
        fP, fdy, (wx0, wy0, wx1, wy1) = lt
        for k in sorted(range(-14, 15), key=abs):
            if k:
                sx, sy = x + k * fP, y + k * fdy
                if wx0 <= sx <= wx1 and wy0 <= sy <= wy1:
                    return room.get(sx, sy)
        return room.get(wx0, min(max(y, wy0), wy1))
    for side, xs in ((L, LEFT), (R, RIGHT)):
        y0, sl = side["line"]
        for x in xs:
            d = -x if xs is LEFT else x - 95
            yb = round(y0 + sl * d)
            for y in range(H):
                if y < yb:
                    wt = side.get("wall_tile")
                    if wt:
                        yy = y
                        tr = side.get("tile_rows")
                        if tr and yy >= tr[1]:
                            yy = tr[0] + (yy - tr[0]) % (tr[1] - tr[0])
                        c = room.get(wt[0] + (x - wt[0]) % wt[1], yy)
                    else:
                        c = autof(x, y, side["wall"])
                elif y == yb and side.get("edge"):
                    c = side["edge"]
                elif side.get("lat"):
                    c = lat(x, y, side["lat"])
                else:
                    c = autof(x, y, side["floor"])
                room.put(x, y, c)


def quilt(room, bands, w=5, side="both", jitter=2):
    """Column quilting: outward from each seam, strips of width w are copied from prop-free source columns
    of the original (per band of rows, band = (y0, y1, (cx0, cx1))), choosing the source strip whose first column
    best continues the previous painted column over the band's rows. Keeps row structure (lines, dither) aligned."""
    def cur(x, y):
        return room.img.getpixel((x + OLD_X, y))
    for xs_, step, edge in ((LEFT, -1, 0), (RIGHT, 1, 95)):
        for (y0, y1, (cx0, cx1)) in bands:
            x = edge + step
            prev = edge
            used = []
            while (x in xs_):
                cands = []
                for sx in range(cx0, cx1 - w + 2):
                    cols = [sx + (i if step > 0 else w - 1 - i) for i in range(w)]
                    first = cols[0]
                    err = sum(dist(cur(prev, y), room.get(first, y)) for y in range(y0, y1 + 1))
                    err += 40 * sum(1 for u in used[-2:] if abs(u - sx) < 3) * (y1 - y0 + 1) / 10
                    cands.append((err, sx, cols))
                cands.sort(key=lambda t: t[0])
                _, sx, cols = cands[room.rng.randint(0, min(jitter, len(cands) - 1))]
                used.append(sx)
                for i in range(w):
                    xx = x + step * i
                    if xx not in xs_:
                        break
                    for y in range(y0, y1 + 1):
                        room.put(xx, y, room.get(cols[i], y))
                    prev = xx
                x += step * w


def mode_col(room, y, win, thresh=0):
    from collections import Counter
    cnt = Counter(room.get(x, y) for x in range(win[0], win[1] + 1))
    return cnt.most_common(1)[0][0]


def rowfill(room, fy_l, fy_r, wall_win, floor_win, sl_l=0.0, sl_r=0.0, edge_l=None, edge_r=None, dither=0.0,
            wall_top=0, tile_p=None):
    """Row-constant fill: every row takes the dominant colour of the same row inside a prop-free window (the
    originals' walls are row-structured: stripes, tile lines, gradients). Boundary wall/floor: left y = fy_l + sl_l*(-x),
    right y = fy_r + sl_r*(x-95). With dither>0 a fraction of pixels take the second most common colour (keeps
    the original's dithering). tile_p=(P) tiles a window instead whenever the row is periodic."""
    from collections import Counter
    for side, xs in (("l", LEFT), ("r", RIGHT)):
        for x in xs:
            d = -x if side == "l" else x - 95
            yb = round((fy_l + sl_l * d) if side == "l" else (fy_r + sl_r * d))
            for y in range(H):
                win = wall_win if y < yb else floor_win
                cnt = Counter(room.get(xx, y) for xx in range(win[0], win[1] + 1)).most_common(2)
                c = cnt[0][0]
                if dither and len(cnt) > 1 and room.rng.random() < dither * cnt[1][1] / (cnt[0][1] + cnt[1][1]):
                    c = cnt[1][0]
                if y == yb and (edge_l if side == "l" else edge_r):
                    c = edge_l if side == "l" else edge_r
                room.put(x, y, c)


def frame(room, x0, y0, w, h, outer, inner, fill, shade=None):
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            e = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
            room.put(x, y, outer if e == 0 else inner if e == 1 else fill)
    if shade:
        for y in range(y0 + 1, y0 + h + 1):
            room.put(x0 + w, y, shade)
        for x in range(x0 + 1, x0 + w + 1):
            room.put(x, y0 + h, shade)


def shelf(room, x0, x1, y, out, top, under, drop=None):
    for x in range(x0, x1 + 1):
        room.put(x, y, out)
        room.put(x, y + 1, top)
        room.put(x, y + 2, out)
        if under:
            room.put(x, y + 3, under)
    for x in (x0 + 1, x1 - 1):
        room.put(x, y + 3, out)
        room.put(x, y + 4, out)


def pot_plant(room, x, ybase, pot, leaf, kind="cactus"):
    # pot 5 wide, 3 tall
    for k in range(3):
        for dx in range(-2 + k // 2, 3 - k // 2):
            room.put(x + dx, ybase - k, pot[min(k, len(pot) - 1)])
    if kind == "cactus":
        for dx in (-1, 0, 1):
            for k in range(3, 10):
                room.put(x + dx, ybase - k, leaf[0] if dx < 0 else leaf[1])
        room.put(x + 2, ybase - 6, leaf[1]); room.put(x + 2, ybase - 7, leaf[1]); room.put(x + 2, ybase - 8, leaf[0])
    else:
        for k in range(3, 9):
            room.put(x, ybase - k, leaf[1])
        for (dx, k) in ((-2, 5), (-1, 6), (1, 7), (2, 8), (-2, 8), (-1, 9), (1, 5), (2, 6), (0, 9)):
            room.put(x + dx, ybase - k, leaf[0])


def rect_period(room, rect, pxs=range(1, 33), pys=range(1, 25)):
    """Best 2D translation periods inside rect=(x0,y0,x1,y1): (mismatch, px, py), preferring small periods."""
    x0, y0, x1, y1 = rect
    res = []
    for px in list(pxs) + [0]:
        for py in list(pys) + [0]:
            if px == 0 and py == 0:
                continue
            bad = n = 0
            for x in range(x0, x1 - px + 1):
                for y in range(y0, y1 - py + 1):
                    n += 1
                    bad += room.get(x, y) != room.get(x + px, y + py)
            if n >= 30:
                res.append((bad / n + 0.002 * (px + py), px, py, bad / n))
    return sorted(res)[:4]


def tile2d(room, rect, px, py, region):
    """Paint every extension pixel in region(x, y) by translating into rect by multiples of (px, py)."""
    x0, y0, x1, y1 = rect
    for x in EXT:
        for y in range(H):
            if not region(x, y):
                continue
            for kx in sorted(range(-30, 31), key=abs):
                sx = x + kx * px if px else x
                if px and not (x0 <= sx <= x1):
                    continue
                if not px and not (x0 <= sx <= x1):
                    break
                ok = False
                for ky in sorted(range(-30, 31), key=abs):
                    sy = y + ky * py if py else y
                    if x0 <= sx <= x1 and y0 <= sy <= y1:
                        room.put(x, y, room.get(sx, sy))
                        ok = True
                        break
                    if not py:
                        break
                if ok:
                    break


def auto_tile(room, wall_rect, floor_rect, yb_l, yb_r, sl_l=0.0, sl_r=0.0, good=0.2, dither=0.5):
    """Walls/floor: 2D-translation tiling of a prop-free rect when it is periodic enough (mismatch < good),
    else rowfill with dither. Boundary: left yb_l + sl_l*(-x), right yb_r + sl_r*(x-95)."""
    def bnd(x):
        return round(yb_l + sl_l * (-x)) if x < 0 else round(yb_r + sl_r * (x - 95))
    rowfill(room, yb_l, yb_r, wall_rect[::2][0:1] + (wall_rect[2],), (floor_rect[0], floor_rect[2]), sl_l, sl_r, dither=dither)
    for rect, is_wall in ((wall_rect, True), (floor_rect, False)):
        best = rect_period(room, rect)
        if best and best[0][3] < good:
            _, px, py, _ = best[0]
            tile2d(room, rect, px, py, (lambda x, y: y < bnd(x)) if is_wall else (lambda x, y: y >= bnd(x)))
    return best


def window(room, x0, y0, w, h, out, inner, bar, pane=CLEAR, sill=None, shade=None, round_=False):
    """Window with transparent panes (they darken at night like the original windows), cross bars, optional sill."""
    for y in range(y0, y0 + h):
        for x in range(x0, x1 := x0 + w):
            e = min(x - x0, x1 - 1 - x, y - y0, y0 + h - 1 - y)
            if round_ and ((x - (x0 + (w - 1) / 2)) / (w / 2)) ** 2 + ((y - (y0 + (h - 1) / 2)) / (h / 2)) ** 2 > 1.0:
                continue
            if e == 0:
                c = out
            elif e == 1:
                c = inner
            else:
                c = pane
            room.put(x, y, c)
    for y in range(y0 + 1, y0 + h - 1):
        room.put(x0 + w // 2, y, bar)
    for x in range(x0 + 1, x0 + w - 1):
        room.put(x, y0 + h // 2, bar)
    if sill:
        for x in range(x0 - 2, x0 + w + 2):
            room.put(x, y0 + h, out)
            room.put(x, y0 + h + 1, sill)
        if shade:
            for x in range(x0 - 1, x0 + w + 2):
                room.put(x, y0 + h + 2, shade)


def fan_lines(room, vp, y_from, xs_bottom, c, xs=None, y_to=H - 1):
    """Straight lines from the vanishing point vp through (xb, 95): floor boards / tile joints in perspective,
    drawn only for rows >= y_from inside the extension strips."""
    vx, vy = vp
    for xb in xs_bottom:
        for y in range(y_from, y_to + 1):
            x = round(vx + (xb - vx) * (y - vy) / (95 - vy))
            if x in LEFT or x in RIGHT:
                room.put(x, y, c)


def lamp_post(room, x, ytop, ybase, out, mid, hi, glow=None):
    for y in range(ytop + 4, ybase):
        room.put(x, y, out); room.put(x + 1, y, mid); room.put(x + 2, y, out)
    for dx in range(-1, 4):
        room.put(x + dx, ybase, out); room.put(x + dx, ybase + 1, mid)
    for y in range(ytop, ytop + 4):
        for dx in range(-1, 4):
            room.put(x + dx, y, glow or hi if 0 <= dx <= 2 else out)
    room.hline(x - 2, x + 4, ytop - 1, out)
