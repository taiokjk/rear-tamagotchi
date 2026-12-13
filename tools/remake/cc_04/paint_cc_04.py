"""Hand-composed 162x96 valentine room (house/cc_04.png) and its empty variant (furnishable/cc_04.png).

The original: side wall with a pink lamp (x 0..15), back wall of slatted panelling with a damask band
(y 11..36) holding a framed bear picture, diagonal tiled floor below the horizon (y 57). Furniture: bear
armchair, two balloons, a swirl stand, a tiered cake and a heart-backed chair with a side table.
The wide room keeps the side wall, picture and armchair at the left (behind the lens strip), ties both
balloons to the bear, continues the panelling / damask / tiles as real architecture (same period as the
original, rail lighting re-spread over the wider wall), moves the stand + cake + heart chair group to the
middle and builds new pieces on the right: a drawer sideboard with a rose vase, a stack of gift boxes by the
armchair and a heart rug on the floor. Furnishable variant: architecture only.
    python3 tools/remake/cc_04/paint_cc_04.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_04.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_04.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_04.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_04.png')
W, H = 162, 96


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


INK = hx('2e222f')
W_HI, W_LT, W_MID, W_DK, W_DEEP = hx('864653'), hx('874d65'), hx('753c54'), hx('5d2c40'), hx('462030')
P_LT, P_MID, P_DK, P_HI = hx('ebbac5'), hx('d7768c'), hx('cf657f'), hx('f6bfcc')
RED, RED_DK = hx('ae2334'), hx('6b223c')
FLOOR_SH = hx('462030')

GRAD_ROWS = (8, 9, 38, 39, 55, 56)
BAND = range(11, 37)
G2_DX = 30
BAL2_DX = -40


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def sprite(px, x0, y0, rows, cmap):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                put(px, x0 + i, y0 + j, cmap[ch])


def components(o, f):
    diff = {(x, y) for y in range(96) for x in range(96) if o.getpixel((x, y)) != f.getpixel((x, y))}
    seen, comps = set(), []
    for p in sorted(diff):
        if p in seen:
            continue
        st, comp = [p], []
        seen.add(p)
        while st:
            x, y = st.pop()
            comp.append((x, y))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q in diff and q not in seen:
                        seen.add(q)
                        st.append(q)
        comps.append(comp)
    return comps


def base(f):
    """Architecture only: side wall + lamp, panelled back wall with damask band and picture, tiled floor."""
    im = Image.new('RGBA', (W, H))
    px = im.load()
    for y in range(H):
        for x in range(16):
            px[x, y] = f.getpixel((x, y))
    for y in range(58):
        for x in range(16, 160):
            if y in GRAD_ROWS:
                # Rail lighting: the original's gradient re-spread over the wider wall.
                src = 16 + round((x - 16) * 77 / 143)
            elif y in BAND:
                src = band_src(x, y)
            else:
                src = 40 + (x - 40) % 8  # slatted panelling, period 8
            px[x, y] = f.getpixel((src, y)) if src >= 0 else W_DK
        for x in (160, 161):
            px[x, y] = f.getpixel((x - 66, y))
    for y in range(57, H):
        for x in range(16, W):
            px[x, y] = f.getpixel((x, y)) if x < 96 else px[x - 54, y]
    return im


def band_src(x, y):
    # Band: left swirl panel + framed picture as in the original (x 16..78), then a run of damask tiles
    # (the original's right swirl motif, 12 px), closed by the original right border at x 156..159.
    if y in (11, 36):
        if x < 20:
            return x
        if x >= 156:
            return x - 66
        return 50
    if x <= 78:
        return x
    if x >= 156:
        return x - 66
    return 79 + (x - 79) % 12


def sideboard(px):
    """Drawer sideboard against the right wall, x 126..161, top face y 45..47, front 48..59, legs to 61."""
    X0, X1 = 126, 161
    for x in range(X0 + 1, X1 + 1):
        for y in (60, 61, 62):
            if y == 62 and x < X0 + 3:
                continue
            put(px, x, y, FLOOR_SH)
    for y in range(45, 60):
        for x in range(X0, X1 + 1):
            if y == 45 or x == X0 or y in (48, 59):
                c = INK
            elif y == 46:
                c = W_HI
            elif y == 47:
                c = W_LT
            else:
                c = W_MID
            px[x, y] = c
    # Two drawers with inset panels and pink heart knobs.
    for top in (49, 54):
        for x in range(X0 + 2, X1 + 1):
            put(px, x, top, W_LT if x < X1 else W_MID)
            put(px, x, top + 4, W_DK)
        for y in range(top, top + 5):
            put(px, X0 + 2, y, W_LT)
        put(px, X0 + 1, top + 4, W_DK)
        kx = 135
        sprite(px, kx - 2, top + 1, ['p.p', 'ppp', '.p.'], {'p': P_MID})
        put(px, kx - 2, top + 1, P_LT)
    for y in range(49, 59):
        put(px, X0 + 1, y, W_DK)
    for lx in (X0 + 1, X1 - 2):
        for y in (60, 61):
            put(px, lx, y, INK)
            put(px, lx + 1, y, W_DK if y == 60 else INK)


def vase(px):
    """Pink vase with three roses on the sideboard (left end)."""
    rows = [
        '.r.rR..',
        'rRRrRr.',
        'rRrr.rR',
        '.rr.rRr',
        '..g.gr.',
        '...gg..',
        '..oPPo.',
        '.oPpppo',
        '.oPpppo',
        '..oppo.',
        '..oooo.',
    ]
    sprite(px, 128, 34, rows, {'r': RED_DK, 'R': RED, 'g': W_DK, 'o': INK, 'P': P_LT, 'p': P_MID})
    put(px, 130, 35, P_DK)
    put(px, 133, 35, P_DK)


def gifts(px):
    """Two stacked gift boxes with ribbons next to the armchair (x 45..57)."""
    big = [
        'ooooooooooooo',
        'oPPPPPrPPPPPo',
        'oPPPPPrPPPPPo',
        'orrrrrrrrrrro',
        'opppppRpppppo',
        'opppppRpppppo',
        'opppppRpppppo',
        'ooooooooooooo',
    ]
    small = [
        '..r.r..',
        '...r...',
        'ooooooo',
        'oLLRLLo',
        'oRRRRRo',
        'oMMRMMo',
        'oMMRMMo',
        'ooooooo',
    ]
    for x in range(46, 59):
        put(px, x, 62, FLOOR_SH)
    sprite(px, 45, 54, big, {'o': INK, 'P': P_LT, 'p': P_MID, 'r': RED, 'R': RED_DK})
    sprite(px, 48, 47, small, {'o': INK, 'L': W_HI, 'M': W_MID, 'R': P_LT, 'r': P_MID})


def rug(px):
    """Flat heart rug on the tiles in front of the free floor (perspective-squashed heart)."""
    rows = [
        '...ooooo.....ooooo...',
        '.ooPPPPPoo.ooPPPPPoo.',
        'oPPpppppPPoPPpppppPPo',
        'oPpppppppppppppppppPo',
        '.oPpppppppppppppppPo.',
        '..ooPpppppppppppPoo..',
        '....ooPpppppppPoo....',
        '......oooPPPooo......',
        '.........ooo.........',
    ]
    sprite(px, 58, 68, rows, {'o': P_DK, 'P': P_LT, 'p': P_MID})


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    f = Image.open(ORIG_F).convert('RGBA')
    im = base(f)
    px = im.load()
    if furnished:
        comps = components(o, f)
        big = max(comps, key=len)
        bal1, bal2, g2 = [], [], [p for p in big if p[0] >= 45]
        chair = [p for p in big if p[0] < 45]
        for comp in comps:
            if comp is big:
                continue
            xs = [p[0] for p in comp]
            ys = [p[1] for p in comp]
            if max(ys) <= 33 and max(xs) <= 49:
                bal1 += comp
            elif max(ys) <= 30 and min(xs) >= 58:
                bal2 += comp
            elif min(ys) >= 40:
                g2 += comp
            # the remaining string bits tied the right balloon to the heart chair; it now hangs from the bear
        rug(px)
        for x, y in bal2:
            put(px, x + BAL2_DX, y, o.getpixel((x, y)))
        for x, y in bal1 + chair:
            put(px, x, y, o.getpixel((x, y)))
        for x, y in g2:
            put(px, x + G2_DX, y, o.getpixel((x, y)))
        gifts(px)
        sideboard(px)
        vase(px)
    im.save(OUT if furnished else OUT_F)
    return im


if __name__ == '__main__':
    a = paint(True)
    b = paint(False)
    if os.environ.get('PREVIEW'):
        d = os.path.dirname(__file__)
        a.resize((W * 6, H * 6), Image.NEAREST).save(os.path.join(d, '_n.png'))
        b.resize((W * 6, H * 6), Image.NEAREST).save(os.path.join(d, '_f.png'))
