"""Narrows the bed in house/02.png by removing whole columns that repeat their right-hand neighbour
(flat mattress, headboard and shadow, never the legs or the hump's steps), then fills the freed
columns on the right with the wall as it is just beyond the bed. Idempotent only from the original:
reads tools/widen/originals/02.png."""
import os
from PIL import Image
HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, 'originals', '02_wide_before_bed.png')
DST = os.path.join(HERE, '..', '..', 'Tamaweb', 'resources', 'img', 'background', 'house', '02.png')
Y0, Y1 = 31, 66          # bed rows, hump top to leg bottom
X0, X1 = 56, 127         # bed columns
KEEP_FROM = 62
CUT = 22
im = Image.open(SRC).convert('RGBA')
col = lambda x: tuple(im.getpixel((x, y)) for y in range(Y0, Y1 + 1))
runs, x = [], KEEP_FROM
while x < X1:
    s = x
    while x + 1 <= X1 and col(x + 1) == col(s):
        x += 1
    if x > s:
        runs.append((s, x))
    x += 1
removable = [c for s, e in runs for c in range(s, e)]
# take evenly from each run, longest first, keeping every run's last column
cut, k = set(), 0
pool = [list(range(s, e)) for s, e in runs]
while len(cut) < CUT and any(pool):
    for p in sorted(pool, key=len, reverse=True):
        if p and len(cut) < CUT:
            cut.add(p.pop(0 if k % 2 else -1)); k += 1
keep = [x for x in range(X0, X1 + 1) if x not in cut]
out = im.copy()
for i, sx in enumerate(keep):
    for y in range(Y0, Y1 + 1):
        out.putpixel((X0 + i, y), im.getpixel((sx, y)))
fill = X1 + 2
for x in range(X0 + len(keep), X1 + 1):
    for y in range(Y0, Y1 + 1):
        out.putpixel((x, y), im.getpixel((fill, y)))
out.save(DST)
print('cut', sorted(cut), 'new width', len(keep), 'old', X1 - X0 + 1)
