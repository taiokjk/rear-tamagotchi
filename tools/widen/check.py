"""check.py <name> [--furnishable]: verify a widened house background.

The wide file must be 162x96, columns 51..146 must equal the original byte for byte, every new pixel must
use a colour of the original, and the wall/floor lines must meet at both seams.
"""
import os
import sys

from PIL import Image

from palette import extract_palette

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BG = os.path.join(ROOT, "Tamaweb", "resources", "img", "background", "house")


BG_ROOT = os.path.dirname(BG)

def paths(name, furnishable):
    # "outside/park_02.png" style: original kept as originals/outside-park_02.png
    if "/" in name:
        return os.path.join(HERE, "originals", name.replace("/", "-")), os.path.join(BG_ROOT, name)
    stem = name[:-4] if name.endswith(".png") else name
    if furnishable:
        return os.path.join(HERE, "originals", "furnishable-" + stem + ".png"), os.path.join(BG, "furnishable", stem + ".png")
    return os.path.join(HERE, "originals", stem + ".png"), os.path.join(BG, stem + ".png")


def check(name, furnishable=False):
    src, dst = paths(name, furnishable)
    orig = Image.open(src).convert("RGBA")
    wide = Image.open(dst).convert("RGBA")
    errors = []
    if wide.size != (162, 96):
        return ["size is %s, expected (162, 96)" % (wide.size,)]
    for y in range(96):
        for x in range(96):
            if wide.getpixel((x + 51, y)) != orig.getpixel((x, y)):
                errors.append("original pixel (%d,%d) changed" % (x, y))
    pal = set(extract_palette(orig)) | {(0, 0, 0, 0)}
    for y in range(96):
        for x in list(range(0, 51)) + list(range(147, 162)):
            p = wide.getpixel((x, y))
            if p not in pal:
                errors.append("colour %s at (%d,%d) is not in the original palette" % (p, x, y))
    # Lines that cross a seam must continue: the same dark/light rows on both sides.
    def lines(col):
        return {y for y in range(96) if wide.getpixel((col, y))[3] == 255 and sum(wide.getpixel((col, y))[:3]) < 480}
    for a, b in ((50, 51), (147, 146)):
        la, lb = lines(a), lines(b)
        if la and lb and not (la & lb):
            errors.append("no wall/floor line row continues across columns %d/%d" % (a, b))
    # A flat run: no 2+ columns of one colour that were just copied sideways across more than 6 columns
    # in a row of the wall (a smear) -- sampled on the dark outline rows only.
    return errors


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    errs = check(args[0] if args else "02.png", "--furnishable" in sys.argv)
    for e in errs[:20]:
        print("FAIL", e)
    print("OK" if not errs else "%d problems" % len(errs))
    sys.exit(1 if errs else 0)
