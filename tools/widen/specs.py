from pl import *
ALL = {}
def reg(f):
    ALL[f.__name__] = f
    return f

def blob_cont(c, side, rows_colour, length, seed=0):
    """Continue the seam column's non-base runs outward as rounded blobs. rows_colour: list of (y0,y1,colour)."""
    pass

@reg
def aquarium_01():
    c = C("aquarium_01")
    sky = c.g(0, 0)
    base = {y: (sky if y < 44 else c.g(0, y)) for y in range(96)}
    rb = {y: (sky if y < 44 else c.g(95, y)) for y in range(96)}
    for y in range(96):
        for x in range(-51, 0): c.p(x, y, base[y])
        for x in range(96, 111): c.p(x, y, rb[y])
    mid, dark, bright, haze = c.g(0, 20), c.g(0, 41), c.g(95, 30), c.g(95, 40)
    # left: the seam sits inside the big mid-blue cloud (rows 18-39); the cloud's lobes keep going and end
    for (cx, cy, rx, ry) in [(-3, 29, 7, 11), (-12, 24, 9, 8), (-9, 33, 8, 7), (-22, 30, 8, 8), (-30, 26, 7, 6), (-16, 20, 7, 4)]:
        c.ell(cx, cy, rx, ry, mid)
    c.ell(-2, 41, 4, 3, dark)
    c.ell(-8, 44, 4, 2, dark)
    # right: the seam leaves the bright blob (rows 26-37); it ends just outside, with a second small lump
    for (cx, cy, rx, ry) in [(99, 30, 6, 7), (97, 22, 5, 5), (104, 35, 5, 4)]:
        c.ell(cx, cy, rx, ry, bright)
    c.ell(97, 38, 4, 3, bright)
    c.save()

def qsave(name, bands, B=10, ov=4, seed=1, post=None, pick=4):
    """bands: (y0,y1,(x0,x1),tol,Bh). Quilting from elx.quilt2d, per band of rows."""
    from elx import newimg, quilt2d
    o = Image.open(os.path.join(HERE, "originals", name + ".png")).convert("RGBA")
    a = newimg(o)
    for side, sd in (("L", seed), ("R", seed + 50)):
        for (y0, y1, win, tol, Bh, *syr) in bands:
            quilt2d(a, side, (y0, y1), win, tol, B=B, Bh=Bh, ov=ov, seed=sd + y0, pick=pick, syr=syr[0] if syr else None)
    im = Image.fromarray(a, "RGBA")
    im.save(os.path.join(BG, name + ".png"))
    return im

def _clean(im):
    import numpy as np
    a = np.array(im)
    ext = np.ones(a.shape[:2], bool); ext[:, 51:147] = False
    a[ext & (a[..., 3] == 0)] = 0
    return Image.fromarray(a, "RGBA")

def egrow(name, left=None, right=None, R=2, pick=6, seed=1, cand=None):
    """Efros-Leung outward growth. left/right = list of (rows, (x0,x1) source window, row tol)."""
    from elx import newimg, grow
    o = Image.open(os.path.join(HERE, "originals", name + ".png")).convert("RGBA")
    a = newimg(o)
    for side, spec in (("L", left), ("R", right)):
        for (rows, (x0, x1), tol) in (spec or []):
            grow(a, side, rows, lambda x, y, x0=x0, x1=x1, r=rows, t=tol: x0 <= x <= x1 and r[0] - t <= y <= r[1] + t,
                 tol=tol, R=R, seed=seed + (7 if side == "R" else 0), pick=pick, cand_img=None if cand is None else np.array(Image.open(os.path.join(HERE, "originals", cand + ".png")).convert("RGBA")))
    im = _clean(Image.fromarray(a, "RGBA"))
    if cand:
        pal = list(dict.fromkeys(o.getdata()))
        pa = np.array(pal, np.int32)
        im = im.copy(); px = im.load()
        for y in range(96):
            for x in list(range(0, 51)) + list(range(147, 162)):
                v = px[x, y]
                if v not in pal:
                    px[x, y] = tuple(int(t) for t in pa[((pa - np.array(v)) ** 2).sum(1).argmin()])
    return im

@reg
def galaxy_01():
    egrow("galaxy_01", left=[((0, 95), (0, 28), 12)], right=[((0, 95), (62, 95), 12)], R=3, pick=12).save(os.path.join(BG, "galaxy_01.png"))

@reg
def beach_01():
    egrow("beach_01", left=[((0, 62), (0, 30), 1), ((63, 95), (0, 30), 3)], right=[((0, 62), (66, 95), 1), ((63, 95), (40, 95), 0)], R=2, pick=6).save(os.path.join(BG, "beach_01.png"))

@reg
def devil_town_01():
    egrow("devil_town_01", left=[((0, 95), (0, 40), 6)], right=[((0, 95), (55, 95), 6)], R=3, pick=6).save(os.path.join(BG, "devil_town_01.png"))

@reg
def devil_town_02():
    egrow("devil_town_02", left=[((0, 95), (0, 40), 8)], right=[((0, 95), (55, 95), 8)], R=3, pick=6, cand="devil_town_01").save(os.path.join(BG, "devil_town_02.png"))

@reg
def online_hub_01():
    egrow("online_hub_01", left=[((0, 95), (0, 30), 3)], right=[((0, 95), (66, 95), 3)], R=3, pick=8).save(os.path.join(BG, "online_hub_01.png"))

def both(name, lw, rw, rows=(0, 95), tol=3, **kw):
    egrow(name, left=[(rows, lw, tol)], right=[(rows, rw, tol)], **kw).save(os.path.join(BG, name + ".png"))

@reg
def angel_town_01():
    # rows 0..29: sky stays transparent in the extension (the wings end at the seam); rows 30..95: the cloud sea is
    # quilted from the original's cloud rows in 14x10 blocks (rows kept within 4 px so scallops stay level)
    from elx import newimg, quilt2d
    o = Image.open(os.path.join(HERE, "originals", "angel_town_01.png")).convert("RGBA")
    a = newimg(o)
    for side, sd in (("L", 5), ("R", 9)):
        quilt2d(a, side, (30, 95), (0, 95), 4, B=14, Bh=11, ov=4, ovy=2, seed=sd, pick=6)
    _clean(Image.fromarray(a, "RGBA")).save(os.path.join(BG, "angel_town_01.png"))

@reg
def arcade_01():
    both("arcade_01", (0, 22), (74, 95), tol=0, R=3, pick=3)
@reg
def arcade_02():
    both("arcade_02", (0, 30), (66, 95), tol=0, R=3, pick=3)
@reg
def gym_01():
    both("gym_01", (0, 40), (55, 95), tol=0, R=3, pick=3)
@reg
def mall_interior_01():
    both("mall_interior_01", (0, 20), (75, 95), tol=0, R=3, pick=3)
@reg
def music_classroom_01():
    both("music_classroom_01", (0, 40), (60, 95), tol=0, R=3, pick=3)
@reg
def restaurant_01():
    both("restaurant_01", (0, 30), (66, 95), tol=0, R=3, pick=3)
@reg
def classroom_01():
    both("classroom_01", (0, 30), (66, 95), tol=0, R=3, pick=3)
@reg
def clinic_01():
    both("clinic_01", (0, 22), (74, 95), tol=0, R=3, pick=3)
@reg
def homeworld_getaways_01():
    both("homeworld_getaways_01", (0, 22), (74, 95), tol=0, R=3, pick=3)
@reg
def parents_house_01():
    both("parents_house_01", (0, 30), (66, 95), tol=0, R=3, pick=3)
@reg
def post_office_01():
    both("post_office_01", (0, 30), (66, 95), tol=0, R=3, pick=3)
@reg
def reviver_01():
    both("reviver_01", (0, 30), (66, 95), tol=0, R=3, pick=3)
@reg
def wedding_01():
    both("wedding_01", (0, 30), (66, 95), tol=0, R=3, pick=3)
@reg
def fortune_teller_01():
    both("fortune_teller_01", (0, 30), (66, 95), tol=0, R=3, pick=3)
