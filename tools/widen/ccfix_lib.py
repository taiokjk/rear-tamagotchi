"""ccfix_lib.py: texture continuation for the cc rooms (non-parametric patch synthesis, Efros-Leung style).

Every synthesised extension pixel is copied from the room's own artwork: the source pixel whose already-known
neighbourhood (inner columns and the rows above, working outwards from the seam) best matches the neighbourhood
of the pixel being painted, so dither, bands and outlines carry on from the seam instead of being stretched.
Candidates come from prop-free rectangles of the empty furnishable room and may only come from rows near the
target row (dy_tol) so horizons and floor lines stay level.  `fixed` holds hand-painted pixels (original coords)
that are placed first and act as neighbours for the synthesis.
"""
import random

import numpy as np

from widelib import OLD_X

NBR = [(dx, dy) for dx in (1, 2, 3, 4, 5, 6, 8) for dy in (-2, -1, 0, 1, 2)] + [(0, -1), (0, -2), (0, -3), (0, -4)]
WGT = np.array([1.0 / (1 + 0.3 * (abs(dx) + 1.5 * abs(dy))) for dx, dy in NBR], dtype=np.float32)


def synth(room, side, n_ext, layers, fixed=None, seed=0, slack=1.1):
    """layers = [(y0, y1, [(x0, y0, x1, y1), ...], dy_tol, mask_or_None)] in original coordinates (right side
    rects/masks are given in original coordinates too).  Returns {(x, y): colour}."""
    rng = random.Random("%s-%s-%d" % (room.stem, side, seed))
    fixed = fixed or {}
    pal = list(dict.fromkeys([room.orig.getpixel((x, y)) for y in range(96) for x in range(96)] +
                             [room.src.getpixel((x, y)) for y in range(96) for x in range(96)]))
    lut = {c: i for i, c in enumerate(pal)}
    S = np.array([[lut[room.orig.getpixel((x, y))] for x in range(96)] for y in range(96)], dtype=np.int32)
    SC = np.array([[lut[room.src.getpixel((x, y))] for x in range(96)] for y in range(96)], dtype=np.int32)
    rgb = np.array([c for c in pal], dtype=np.float32)
    DM = np.minimum(((rgb[:, None, :] - rgb[None, :, :]) ** 2).sum(2), 40000.0).astype(np.float32)
    if side == "R":
        S, SC = S[:, ::-1].copy(), SC[:, ::-1].copy()

    def to_canvas(ox):  # original x -> canvas column
        return ox + n_ext if side == "L" else n_ext + 95 - ox

    def to_orig(cx):
        return cx - n_ext if side == "L" else n_ext + 95 - cx

    def src_x(ox):  # original x of a source column -> mirrored source column
        return ox if side == "L" else 95 - ox

    C = np.full((96, n_ext + 96), -1, dtype=np.int32)
    C[:, n_ext:] = S
    for (ox, y), c in fixed.items():
        cx = to_canvas(ox)
        if 0 <= cx < n_ext:
            c = room.snap(c) if c not in lut else c
            C[y, cx] = lut[c] if c in lut else min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], c)))
    offs = len(NBR)
    for y0, y1, rects, tol, mask in layers:
        cs = []
        for (rx0, ry0, rx1, ry1) in rects:
            xa, xb = sorted((src_x(rx0), src_x(rx1)))
            for cy in range(ry0, ry1 + 1):
                for cx in range(xa, xb + 1):
                    cs.append((cx, cy))
        cands = np.array(cs)
        cidx = np.full((len(cands), offs), -1, dtype=np.int32)
        for k, (dx, dy) in enumerate(NBR):
            xx, yy = cands[:, 0] + dx, cands[:, 1] + dy
            ok = (xx >= 0) & (xx < 96) & (yy >= 0) & (yy < 96)
            cidx[ok, k] = SC[yy[ok], xx[ok]]
        cvals = SC[cands[:, 1], cands[:, 0]]
        cvalid = cidx >= 0
        cidx0 = np.where(cvalid, cidx, 0)
        dyc = (cands[:, 1][:, None] - np.arange(96)[None, :]).astype(np.float32)
        for cx in range(n_ext - 1, -1, -1):
            ox = to_orig(cx)
            for y in range(y0, y1 + 1):
                if C[y, cx] >= 0 or (mask is not None and not mask(ox, y)):
                    continue
                tid = np.full(offs, -1, dtype=np.int32)
                for k, (dx, dy) in enumerate(NBR):
                    xx, yy = cx + dx, y + dy
                    if 0 <= yy < 96:
                        tid[k] = C[yy, xx]
                tv = tid >= 0
                d = DM[cidx0, np.where(tv, tid, 0)[None, :]]
                cost = (d * (cvalid & tv[None, :]) * WGT[None, :]).sum(1)
                dd = dyc[:, y]
                cost = cost + 300.0 * (dd / max(tol, 1)) ** 2 + np.where(np.abs(dd) > tol, 1e7, 0)
                best = cost.min()
                good = np.nonzero(cost <= best * slack + 30)[0]
                C[y, cx] = cvals[good[rng.randrange(len(good))]]
    out = {}
    for cx in range(n_ext):
        for y in range(96):
            if C[y, cx] >= 0:
                out[(to_orig(cx), y)] = pal[C[y, cx]]
    return out


def apply(room, px):
    for (x, y), c in px.items():
        room.img.putpixel((x + OLD_X, y), room.snap(c))
