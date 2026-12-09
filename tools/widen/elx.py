"""elx.py: Efros-Leung style outward growth for the phase-2 special backgrounds (aquarium, galaxy, beach, ...).

grow(img, side, rows, src, tol, R) fills the extension strip of a 162x96 RGBA array that already holds the original at
x 51..146. Each new pixel copies the source pixel (from the original, restricted by `src`) whose already-known
neighbourhood matches best; candidates must lie within `tol` rows of the target row, which keeps horizontal
structure (gradients, horizon lines) in place. Every colour therefore comes from the original."""
import numpy as np

OLD_X = 51

def grow(a, side, rows, src, tol=0, R=3, seed=0, pick=3, wrow=0.0, fixed=None, hist=None, cand_img=None):
    """a: uint8 array (96,162,4), modified. side 'L'/'R'. rows: (y0,y1) inclusive rows to synthesise.
    src(x,y)->bool over ORIGINAL coords selects candidate source pixels (x,y in 0..95). fixed: bool (96,162)
    pixels already painted (never overwritten, count as known)."""
    rng = np.random.RandomState(seed)
    H, W = a.shape[:2]
    known = np.zeros((H, W), bool)
    known[:, OLD_X:OLD_X + 96] = True
    if fixed is not None:
        known |= fixed
    af = a.astype(np.float32)
    if side == "L":
        xs = list(range(OLD_X - 1, -1, -1)); step = -1
        offs = [(dx, dy) for dx in range(0, R + 1) for dy in range(-R, R + 1) if dx > 0 or dy != 0]
        # for left growth the known side is to the right (dx>0) and above in the same column (dx==0, dy<0)
        offs = [(dx, dy) for dx, dy in offs if dx > 0 or dy < 0]
    else:
        xs = list(range(OLD_X + 96, W)); step = 1
        offs = [(-dx, dy) for dx in range(0, R + 1) for dy in range(-R, R + 1) if dx > 0 or dy < 0]
    offs = np.array(offs)
    wts = np.exp(-(offs[:, 0] ** 2 + offs[:, 1] ** 2) / (2 * (R / 2.0) ** 2)).astype(np.float32)
    # candidate list from the original
    cimg = af[:, OLD_X:OLD_X + 96] if cand_img is None else cand_img.astype(np.float32)
    cand = [(x, y) for y in range(96) for x in range(96) if src(x, y)]
    cx = np.array([c[0] for c in cand]); cy = np.array([c[1] for c in cand])
    # candidate neighbourhoods (in the original; out-of-range -> unknown)
    def nb_of(px, py, ox):
        out = np.zeros((len(px), len(offs), 4), np.float32); ok = np.zeros((len(px), len(offs)), bool)
        for i, (dx, dy) in enumerate(offs):
            nx, ny = px + dx, py + dy
            v = (nx >= 0) & (nx < 96) & (ny >= 0) & (ny < 96)
            out[v, i] = cimg[ny[v], nx[v]]
            ok[:, i] = v
        return out, ok
    cn, cok = nb_of(cx, cy, OLD_X)
    for x in xs:
        for y in range(rows[0], rows[1] + 1):
            if known[y, x]:
                continue
            # target neighbourhood
            tn = np.zeros((len(offs), 4), np.float32); tk = np.zeros(len(offs), bool)
            for i, (dx, dy) in enumerate(offs):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and known[ny, nx]:
                    tn[i] = af[ny, nx]; tk[i] = True
            sel = np.abs(cy - y) <= tol
            idx = np.nonzero(sel)[0]
            m = tk[None, :] & cok[idx]
            d = ((cn[idx] - tn[None]) ** 2).sum(2) * wts[None] * m
            cnt = (m * wts[None]).sum(1) + 1e-3
            err = d.sum(1) / cnt + wrow * (cy[idx] - y) ** 2
            order = np.argsort(err)[:pick]
            j = idx[order[rng.randint(0, len(order))]]
            af[y, x] = cimg[cy[j], cx[j]]
            known[y, x] = True
    a[:] = af.astype(np.uint8)
    return a

def newimg(orig):
    a = np.zeros((96, 162, 4), np.uint8)
    a[:, OLD_X:OLD_X + 96] = np.array(orig.convert("RGBA"))
    return a


def quilt2d(a, side, rows, win, tol=0, B=8, Bh=12, ov=3, ovy=2, seed=0, pick=4, fixed_known=None, flip_ok=False, syr=None):
    """Image quilting outward from the seam. Blocks B wide x Bh tall are copied from the original window
    win=(x0,x1) at source rows within `tol` of the target rows, chosen by lowest error on the `ov` columns that
    touch the already-painted side and the `ovy` rows above. No mirroring, every pixel copied from the original."""
    rng = np.random.RandomState(seed)
    af = a.astype(np.float32)
    orig = af[:, OLD_X:OLD_X + 96]
    x0, x1 = win
    y0, y1 = rows
    xs_blocks = []
    if side == "L":
        edge = OLD_X
        starts = list(range(edge - B, -B, -B))  # block left x
    else:
        edge = OLD_X + 96
        starts = list(range(edge, 162, B))
    for bx in starts:
        for by in range(y0, y1 + 1, Bh):
            h = min(Bh, y1 + 1 - by)
            bw = min(B, 162 - bx) if side == "R" else B
            bxc = max(bx, 0)
            best = []
            for sy in (range(syr[0], syr[1] - h + 2) if syr else range(max(0, by - tol), min(96 - h, by + tol) + 1)):
                for sx in range(x0, x1 - B + 2):
                    if sx < 0 or sx + B > 96:
                        continue
                    if side == "L":
                        ref_t = af[by:by + h, bx + B:bx + B + ov]   # painted cols to the right
                        ref_s = orig[sy:sy + h, sx + B - ov:sx + B]
                    else:
                        ref_t = af[by:by + h, bx - ov:bx]
                        ref_s = orig[sy:sy + h, sx:sx + ov]
                    e = ((ref_t - ref_s) ** 2).sum() / max(1, ref_t.size)
                    if by > y0 and ovy:
                        pt = af[by - ovy:by, bx:bx + B]
                        if pt.shape[1] == B:
                            ps = orig[sy - ovy:sy, sx:sx + B] if sy >= ovy else None
                            if ps is not None:
                                e += ((pt - ps) ** 2).sum() / pt.size
                            else:
                                e += 4000
                    best.append((e + (0 if syr else 0.5 * (sy - by) ** 2), sx, sy))
            best.sort(key=lambda t: t[0])
            _, sx, sy = best[rng.randint(0, min(pick, len(best)))]
            blk = orig[sy:sy + h, sx:sx + B]
            if side == "L":
                af[by:by + h, bxc:bx + B] = blk[:, bxc - bx:]
            else:
                af[by:by + h, bx:bx + bw] = blk[:, :bw]
    a[:] = af.astype(np.uint8)
    return a
