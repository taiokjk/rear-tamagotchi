"""Narrows the bed in house/02.png to ~52 px. The headboard hump (rows 31..HUMP_END) is copied pixel for pixel from
the source art and only slid left by SHIFT, so its stepped outline is exactly the original's (never reshaped,
mirrored or stretched). Below it the body loses CUT whole full-height columns that repeat their right-hand
neighbour (flat mattress/base), spread evenly, and the wall right of the bed is restored.
Reads originals/02_wide_before_bed.png."""
import os
from PIL import Image
HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, 'originals', '02_wide_before_bed.png')
DST = os.path.join(HERE, '..', '..', 'Tamaweb', 'resources', 'img', 'background', 'house', '02.png')
Y1, HUMP_END = 66, 43
X0, X1 = 56, 127
HL = 66
CUT, SHIFT = 20, 10
im = Image.open(SRC).convert('RGBA')
out = im.copy()
Y0 = HUMP_END + 1
wall = lambda y: im.getpixel((X1 + 2, y))
col = lambda x: tuple(im.getpixel((x, y)) for y in range(Y0, Y1 + 1))
cands = [x for x in range(62, 125) if col(x) == col(x + 1)]
step = len(cands) / CUT
cut = {cands[int(i * step + step / 2)] for i in range(CUT)}
keep = [x for x in range(X0, X1 + 1) if x not in cut]
for i, sx in enumerate(keep):
    for y in range(Y0, Y1 + 1):
        out.putpixel((X0 + i, y), im.getpixel((sx, y)))
for x in range(X0 + len(keep), X1 + 1):
    for y in range(Y0, Y1 + 1):
        out.putpixel((x, y), im.getpixel((X1 + 2, y)))
hump = {(x, y): im.getpixel((x, y)) for y in range(31, HUMP_END + 1) for x in range(HL, X1 + 1) if im.getpixel((x, y)) != wall(y)}
for (x, y) in hump:
    out.putpixel((x, y), wall(y))
for (x, y), p in hump.items():
    out.putpixel((x - SHIFT, y), p)
out.save(DST)
print(sorted(cut), len(keep))
