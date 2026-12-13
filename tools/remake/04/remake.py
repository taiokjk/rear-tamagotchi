"""One-off remake of house/04.png (princess room) as a 162x96 scene.

Back wall runs from the corner at x13 (lens strip) to the right edge. Wallpaper is the room's own repeating
pattern (period 20, valance 80); furniture is moved sprites from the original plus hand-drawn pieces:
  strip x0..50 : side wall + door (original), heart portrait, bookcase (original, completed on its right side)
  x49..123     : sofa under the window (original sprites, moved)
  x121..160    : hand-drawn dresser that carries the clock, router and radio
  floor        : the round-centred rug redrawn symmetric around the play-area centre
Run from the repo root: python3 tools/remake/04/remake.py
"""
from PIL import Image

ORIG = 'tools/widen/originals/'
OUT = 'Tamaweb/resources/img/background/house/'
W, H = 162, 96
o = Image.open(ORIG + '04.png').convert('RGBA')
f = Image.open(ORIG + 'furnishable-04.png').convert('RGBA')
O = lambda x, y: o.getpixel((x, y))
F = lambda x, y: f.getpixel((x, y))

hexc = lambda s: (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
C = {k: hexc(v) for k, v in dict(
    wall='ffc6ff', rugL='ff80de', pink='ff00be', floor='fbc597', woodL='f9af72', wood='f98a2f',
    ink='7f005f', mag='cd0098', shade='cd9fcd', violet='bb00cd', back='b88154', woodD='c88c5b',
    shadow='a27f61', tan='e5a169', white='ffdcff', pale='ffd1ff', rose='ff79e5', gold='ff9c00',
    goldD='cd7d00', sat='e900ff').items()}

SHIFT = 44          # sofa + window move right by this much
RUG_C = 104         # rug centre (original rug is symmetric about x83)


def wall_src(t, y):
    """Source column in the original for wallpaper at target column t (back wall, rows 0..56)."""
    if y <= 7:
        return 14 + (t - 14) % 80
    for s in list(range(14, 33)) + list(range(80, 96)):
        if s % 20 == t % 20:
            return s


LACE = (hexc('9c799c'), hexc('ff79e5'))


def row8(t):
    """Row 8 mixes the lace hem (period 16) with flower tops (period 20); the window covers it at x49..63."""
    s = 14 + (t - 14) % 80
    lace = F(s - 16 if 49 <= s <= 63 else s, 8)
    if lace in LACE:
        return lace
    for p in list(range(14, 49)) + list(range(64, 96)):
        if p % 20 == t % 20 and F(p, 8) not in LACE:
            return F(p, 8)
    return C['wall']


def base():
    im = Image.new('RGBA', (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            if x <= 13:
                px[x, y] = F(x, y)
            elif y == 8:
                px[x, y] = row8(x)
            elif y <= 56:
                px[x, y] = F(wall_src(x, y), y)
            else:
                px[x, y] = F(20, y)
    return im


def wallpaper_at_orig(x, y):
    return F(wall_src(x, y), y)


def paste_window(im):
    px = im.load()
    for y in range(8, 52):
        xs = [x for x in range(33, 80) if F(x, y) != wallpaper_at_orig(x, y)]
        if not xs:
            continue
        for x in range(min(xs), max(xs) + 1):
            px[x + SHIFT, y] = F(x, y)


def rug(im):
    px = im.load()
    B, D = C['rugL'], C['pink']
    lb = {}
    for r in range(69, 96):
        row = [F(x, r) for x in range(96)]
        lb[r] = next(x for x in range(96) if row[x] in (B, D))
    lb[69] = lb[70] = 37
    half = {85: 8, 86: 14, 87: 17, 88: 19, 89: 21, 90: 23, 91: 24, 92: 25, 93: 26, 94: 26, 95: 26}
    for r in range(69, 96):
        h = 83 - lb[r]
        x0, x1 = RUG_C - h, RUG_C + h
        for x in range(max(0, x0), min(W, x1 + 1)):
            if r == 69:
                c = B
            elif r == 70:
                c = B if x in (x0, x1) else D
            else:
                c = B
                ld = F(lb[r] + 1, r) == D
                if (x == x0 + 1 and ld) or (x == x1 - 1 and ld):
                    c = D
                if F(lb[r] + 2, r) == D and x in (x0 + 2, x1 - 2):
                    c = D
                if r in half and abs(x - RUG_C) <= half[r]:
                    c = D
            px[x, r] = c
        # original left edge pixels sometimes start with D on the very edge
        if r > 70 and F(lb[r], r) == D:
            px[x0, r] = D
            px[x1, r] = D


def portrait(im):
    """Heart portrait in a gold frame above the bookcase (lens strip)."""
    px = im.load()
    x0, y0, w, h = 23, 10, 15, 13
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            edge = x in (x0, x0 + w - 1) or y in (y0, y0 + h - 1)
            inner = x in (x0 + 1, x0 + w - 2) or y in (y0 + 1, y0 + h - 2)
            px[x, y] = C['wood'] if edge else C['woodL'] if inner else C['white']
    heart = ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...']
    for j, row in enumerate(heart):
        for i, ch in enumerate(row):
            if ch == '#':
                px[x0 + 4 + i, y0 + 3 + j] = C['pink']
    px[x0 + 5, y0 + 4] = C['rose']
    for x in range(x0 + 1, x0 + w + 1):
        px[x, y0 + h] = C['shade']
    for y in range(y0 + 1, y0 + h + 1):
        px[x0 + w, y] = C['shade']


def sprite_diff(x0, y0, x1, y1):
    return {(x, y): O(x, y) for y in range(y0, y1) for x in range(x0, x1) if O(x, y) != F(x, y)}


def paste(im, spr, dx, dy=0):
    px = im.load()
    for (x, y), c in spr.items():
        if 0 <= x + dx < W:
            px[x + dx, y + dy] = c


def bookcase():
    """Original bookcase (cut at the 96 edge) completed: extra book column block + right frame."""
    spr = sprite_diff(77, 25, 96, 66)
    out = dict(spr)
    swap = {hexc('f75b7d'): hexc('7bb3f7'), hexc('7bb3f7'): hexc('71f78e'), hexc('71f78e'): hexc('f7c17b'),
            hexc('f7c17b'): hexc('f76560'), hexc('f76560'): hexc('c0f7d9'), hexc('c0f7d9'): hexc('f7afed'),
            hexc('f7afed'): hexc('f75b7d'), hexc('c8f5f7'): hexc('f7ac5b'), hexc('f7ac5b'): hexc('c8f5f7')}
    for (x, y), c in spr.items():
        if 84 <= x <= 90:
            out[(x + 12, y)] = swap.get(c, c)
    # right frame mirrors the left frame (cols 80 h, 81 f, 82 h), plus a mirrored top/side outline
    for y in range(25, 66):
        if (82, y) in spr:
            out[(103, y)] = spr[(82, y)]
            out[(104, y)] = spr[(81, y)]
            out[(105, y)] = spr[(80, y)]
    return out


def dresser(im):
    px = im.load()
    x0, x1 = 121, 160          # top board
    top = 44
    h, fl, d, sh = C['wood'], C['woodL'], C['woodD'], C['shade']
    for x in range(x0, x1 + 1):
        px[x, top] = h
        px[x, top + 1] = fl if x0 < x < x1 else h
        px[x, top + 2] = h
    bx0, bx1 = x0 + 1, x1 - 1
    for y in range(top + 3, 62):
        for x in range(bx0, bx1 + 1):
            px[x, y] = h if x in (bx0, bx1) else fl
    for y in range(top + 3, 62):
        px[bx0 + 1, y] = C['tan']
    for dy0 in (top + 4, top + 10):
        for y in range(dy0, dy0 + 5):
            for x in range(bx0 + 3, bx1 - 2):
                if y in (dy0, dy0 + 4) or x in (bx0 + 3, bx1 - 3):
                    px[x, y] = h
        cy = dy0 + 2
        for kx in ((bx0 + bx1) // 2 - 7, (bx0 + bx1) // 2 + 7):
            px[kx, cy] = C['pink']
            px[kx + 1, cy] = C['pink']
            px[kx, cy + 1] = C['mag']
            px[kx + 1, cy + 1] = C['mag']
    # little heart on the apron
    cx = (bx0 + bx1) // 2
    for i, row in enumerate(['#.#', '###', '.#.']):
        for j, ch in enumerate(row):
            if ch == '#':
                px[cx - 1 + j, top + 6 + i] = C['pink']
    for y in (59, 60):
        pass
    for x in range(bx0, bx1 + 1):
        px[x, 61] = h
    for y in range(62, 65):
        for x in range(bx0 + 2, bx1 - 1):
            px[x, y] = C['shadow']
        for lx in (bx0 + 1, bx1 - 2):
            px[lx, y] = h
            px[lx + 1, y] = d


def build():
    fur = base()
    rug(fur)
    paste_window(fur)
    portrait(fur)
    main = fur.copy()
    paste(main, bookcase(), 18 - 79)
    paste(main, sprite_diff(0, 20, 79, 70), SHIFT)
    dresser(main)
    return main, fur


if __name__ == '__main__':
    import sys
    main, fur = build()
    dst = sys.argv[1] if len(sys.argv) > 1 else OUT
    main.save(dst + '04.png')
    fur.save(dst + 'furnishable/04.png')
    print('wrote', dst + '04.png', dst + 'furnishable/04.png')
