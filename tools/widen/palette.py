"""Palette helpers shared by the widen scripts."""
from collections import Counter


def extract_palette(img):
    """Every opaque-or-translucent colour of an RGBA image, most frequent first."""
    img = img.convert("RGBA")
    counts = Counter(p for p in img.getdata() if p[3] > 0)
    return [c for c, _ in counts.most_common()]


def outline_colour(img):
    """The darkest colour that is used a lot (at least 1% of the non-empty pixels)."""
    img = img.convert("RGBA")
    counts = Counter(p for p in img.getdata() if p[3] == 255)
    total = sum(counts.values())
    frequent = [c for c, n in counts.items() if n >= max(1, total // 100)]
    return min(frequent, key=lambda c: c[0] + c[1] + c[2])[:3] + (255,)
