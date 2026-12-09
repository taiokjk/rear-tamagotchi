"""paint_special.py [name...]: widen the 'special' house backgrounds (see elx.py for the outward-growth helper).
Windows are original art px; rows/tol keep horizontal structure in place."""
import os, sys
import numpy as np
from PIL import Image
from elx import grow, newimg, OLD_X

HERE = os.path.dirname(os.path.abspath(__file__))
BG = os.path.join(os.path.dirname(os.path.dirname(HERE)), "Tamaweb", "resources", "img", "background", "house")

def band(y0, y1, x0, x1, tol=0):
    return dict(rows=(y0, y1), win=(x0, x1), tol=tol)

CFG = {}

def run(name, bands, seed=1, R=3, pick=3, post=None, sides="LR"):
    orig = Image.open(os.path.join(HERE, "originals", name + ".png")).convert("RGBA")
    a = newimg(orig)
    for s in sides:
        for b in bands:
            x0, x1 = b["win"]
            y0, y1 = b["rows"]
            tol = b["tol"]
            def src(x, y, x0=x0, x1=x1, y0=y0, y1=y1, tol=tol):
                return x0 <= x <= x1 and (y0 - tol) <= y <= (y1 + tol)
            grow(a, s, b["rows"], src, tol=tol, R=R, seed=seed + (1 if s == "R" else 0), pick=pick)
    img = Image.fromarray(a, "RGBA")
    if post:
        img = post(img, orig)
    img.save(os.path.join(BG, name + ".png"))
    return img

if __name__ == "__main__":
    import specs
    for n in sys.argv[1:] or specs.ALL:
        specs.ALL[n]()
        print("painted", n)
