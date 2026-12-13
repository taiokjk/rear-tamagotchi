"""Hand-composed 162x96 gothic parlour (house/cc_03.png) and its empty variant (furnishable/cc_03.png).

The original (96x96) is a red-and-black gothic room: side wall with cobweb and a twin-candle sconce at
x 0..16, back wall with a rose-and-vine frieze (y 0..11), red damask wallpaper (y 12..36) carrying a
landscape painting, dark wainscot (y 37..62) and a patterned carpet floor. The wide room keeps the side wall
and the original's horizon/floor, and lays the back wall out again across the full width:
  lens strip  x 17..57   lancet window with stained glass, arched oak door (x 36..57)
  centre      x 58..109  the original painting (moved), the original armchair beneath it
  right       x 110..161 damask wall with a floor candelabra, the original bookcase widened by one bay
The frieze, wallpaper, wainscot and carpet are laid as continuous patterns (their own repeat), not stretched.
The furnishable variant drops the armchair, bookcase and candelabra; door, window and painting stay.
    python3 tools/remake/cc_03/paint_cc_03.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_03.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_03.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_03.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_03.png')

W, H = 162, 96


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


INK = hx('000000')
WOOD_D, WOOD, WOOD_M, WOOD_HI = hx('1f1011'), hx('3a1a1c'), hx('591f22'), hx('763336')
STONE_D, STONE, STONE_HI = hx('1f1f1f'), hx('2b2b2b'), hx('3d3c3e')
GLASS_D, GLASS, GLASS_HI = hx('020022'), hx('050040'), hx('1a1866')
RED_GLASS = hx('620303')
FLAME, FLAME_HI, FLAME_CORE = hx('c60000'), hx('ff0000'), hx('ff4d4f')
WAX, BRASS, BRASS_D = hx('5f6063'), hx('612727'), hx('471616')


def period(o, y, x0=40, x1=95):
    for p in range(1, 57):
        if all(o.getpixel((x, y)) == o.getpixel((x + p, y)) for x in range(x0, x1 - p)):
            return p
    return 56


def base_room(of):
    """Empty room: side wall, then back-wall bands laid continuously to x 161."""
    im = Image.new('RGBA', (W, H))
    px = im.load()
    for y in range(H):
        for x in range(96):
            px[x, y] = of.getpixel((x, y))
    # Frieze y 0..11: the original's rose-and-vine run (x 17..90) repeated as a border.
    for y in range(0, 12):
        for x in range(91, W):
            px[x, y] = of.getpixel((17 + (x - 17) % 74, y))
    # Wallpaper y 12..36: damask panel (orig x 78..95 minus its right edge) repeated as wallpaper.
    for y in range(12, 37):
        for x in range(91, W):
            px[x, y] = of.getpixel((78 + (x - 78) % 13, y))
    # Wainscot, baseboard and carpet: each row repeats with its own period.
    for y in range(37, H):
        p = period(of, y)
        for x in range(20 if y < 57 else 30, W):
            px[x, y] = of.getpixel((40 + (x - 40) % p, y))
    return im


def wallpaper_fill(px, of, x0, x1):
    """Plain damask wallpaper over x0..x1 (y 12..36), replacing whatever was there."""
    for y in range(12, 37):
        for x in range(x0, x1 + 1):
            px[x, y] = of.getpixel((78 + (x - 78) % 13, y))


def copy_region(px, src, sx0, sy0, sx1, sy1, dx, mask=None):
    for y in range(sy0, sy1 + 1):
        for x in range(sx0, sx1 + 1):
            if mask is None or mask(x, y):
                if 0 <= x + dx < W:
                    px[x + dx, y] = src.getpixel((x, y))


def lancet_window(px, x0, x1, top, bottom):
    """Pointed stone window with dark stained glass, lead tracery, a red rose pane and a crescent moon."""
    cx = (x0 + x1) / 2
    half = (x1 - x0) // 2
    for y in range(top, bottom + 1):
        # arch: width grows over the first `half` rows
        t = min(1.0, (y - top + 1) / (half + 1))
        hw = half * (1 - (1 - t) ** 2) ** 0.5 if y - top < half else half
        l, r = round(cx - hw), round(cx + hw)
        for x in range(l, r + 1):
            edge = x in (l, r) or y == bottom
            inner = x in (l + 1, r - 1) or y == bottom - 1
            if edge:
                px[x, y] = INK
            elif inner:
                px[x, y] = STONE_HI if x == l + 1 else STONE
            else:
                px[x, y] = GLASS if (x + y) % 5 else GLASS_D
    # sill
    for x in range(x0 - 1, x1 + 2):
        px[x, bottom + 1] = STONE_HI
        px[x, bottom + 2] = INK
    # tracery: central mullion and a transom
    mx = round(cx)
    for y in range(top + 3, bottom - 1):
        px[mx, y] = INK
    ty = top + half + 4
    for x in range(x0 + 2, x1 - 1):
        px[x, ty] = INK
    # red rose pane in the arch head
    for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1), (0, 0)):
        px[mx + dx, top + 4 + dy] = RED_GLASS if (dx, dy) != (0, 0) else FLAME
    # crescent moon in the left light
    for dx, dy in ((-3, 2), (-4, 3), (-4, 4), (-3, 5), (-2, 2), (-2, 5)):
        px[mx + dx, ty + dy] = hx('c8c8d8')
    # glints
    for y in range(ty + 2, bottom - 2, 3):
        px[x1 - 3, y] = GLASS_HI


def door(px, x0, x1, top, bottom):
    """Arched oak door in a dark frame with iron straps and a ring handle."""
    cx = (x0 + x1) / 2
    half = (x1 - x0) // 2
    for y in range(top, bottom + 1):
        if y - top < half:
            t = (y - top + 1) / (half + 1)
            hw = half * (1 - (1 - t) ** 2) ** 0.5
        else:
            hw = half
        l, r = round(cx - hw), round(cx + hw)
        for x in range(l, r + 1):
            if x in (l, r):
                px[x, y] = INK
            elif x in (l + 1, r - 1):
                px[x, y] = WOOD_HI if x == l + 1 else WOOD_M
            elif x in (l + 2, r - 2):
                px[x, y] = INK
            else:
                plank = (x - x0) % 4
                px[x, y] = INK if plank == 0 else (WOOD if plank != 3 else WOOD_D)
    # iron straps
    for sy in (top + half + 6, bottom - 8):
        for x in range(x0 + 3, x1 - 2):
            px[x, sy] = STONE_HI
            px[x, sy + 1] = INK
    # ring handle
    hxp, hy = x1 - 6, (top + half + bottom) // 2 + 2
    for dx, dy in ((0, 0), (-1, 1), (1, 1), (-1, 2), (1, 2), (0, 3)):
        px[hxp + dx, hy + dy] = hx('95969a') if dy < 2 else STONE_HI
    # threshold / floor shadow
    for x in range(x0, x1 + 1):
        px[x, bottom + 1] = INK


def candelabra(px, cx, floor_y):
    """Brass floor candelabra: three arms, red candles with flames, base on the carpet."""
    # base
    for x in range(cx - 4, cx + 5):
        px[x, floor_y] = INK
        px[x, floor_y - 1] = BRASS_D if abs(x - cx) > 2 else BRASS
    px[cx - 4, floor_y - 1] = INK
    px[cx + 4, floor_y - 1] = INK
    for x in range(cx - 2, cx + 3):
        px[x, floor_y - 2] = INK
    # stem
    for y in range(floor_y - 22, floor_y - 2):
        px[cx - 1, y] = INK
        px[cx, y] = BRASS
        px[cx + 1, y] = INK
    for y in (floor_y - 10, floor_y - 16):
        for x in range(cx - 2, cx + 3):
            px[x, y] = BRASS if abs(x - cx) < 2 else INK
    # arms
    ay = floor_y - 22
    for x in range(cx - 6, cx + 7):
        px[x, ay] = BRASS
        px[x, ay + 1] = INK
    for ax in (cx - 6, cx, cx + 6):
        px[ax - 1, ay - 1] = INK
        px[ax, ay - 1] = BRASS
        px[ax + 1, ay - 1] = INK
        # candle
        for y in range(ay - 6, ay - 1):
            px[ax - 1, y] = INK
            px[ax, y] = hx('8a1010') if y > ay - 6 else hx('b02020')
            px[ax + 1, y] = INK
        # flame
        px[ax, ay - 7] = FLAME_CORE
        px[ax, ay - 8] = FLAME_HI
        px[ax, ay - 9] = FLAME
    # glow on wall
    for ax in (cx - 6, cx, cx + 6):
        for dx, dy in ((-1, -8), (1, -8), (-1, -7), (1, -7)):
            x, y = ax + dx, ay + dy
            r, g, b, _ = px[x, y]
            px[x, y] = (min(255, r + 40), g, b, 255)


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = base_room(of)
    px = im.load()

    # Painting (orig x 32..77, y 13..35) moves left over the lens strip; door in the middle; the right wall
    # stays damask for the clock, calendar and camera, above the bookcase and the candelabra.
    wallpaper_fill(px, of, 20, W - 1)
    copy_region(px, of, 32, 12, 77, 36, -10)  # -> x 22..67
    door(px, 73, 94, 14, 62)

    if furnished:
        diff = lambda x, y: o.getpixel((x, y)) != of.getpixel((x, y))
        copy_region(px, o, 17, 38, 48, 67, 7, diff)    # armchair -> x 24..55, under the painting
        copy_region(px, o, 59, 38, 88, 67, 70, diff)   # bookcase -> x 129..158
        candelabra(px, 122, 66)

    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
    print('wrote', OUT, OUT_F)
