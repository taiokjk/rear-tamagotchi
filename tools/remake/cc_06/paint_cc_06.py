"""Hand-composed 162x96 car city playroom (house/cc_06.png) and its empty variant (furnishable/cc_06.png).

The original is an open-air toy-car playroom: a glass side wall on the left, sky and clouds as the back wall, a
grass floor covered by a toy road mat, a potted topiary, a yellow sofa and a red/yellow ride-on toy car.
The wide room keeps glass wall, topiary and sun in the lens strip, builds a fresh sky, hangs a big green highway
sign on two posts as the "wall" for the wall objects, puts sofa and toy car under it, and adds a built-in toy
parking tower at the right whose decks carry the radio (top deck, y 28) and router (middle deck, y 46). The road
mat is extended by hand: the near-horizon lane and the main avenue continue right, a new avenue runs down to the
front with a crosswalk at the junction. Furnishable variant: no topiary, sofa, ride-on car, toy cars or cone.
    python3 tools/remake/cc_06/paint_cc_06.py
"""
import os
from collections import Counter
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/cc_06.png')
ORIG_F = os.path.join(ROOT, 'tools/widen/originals/furnishable-cc_06.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/cc_06.png')
OUT_F = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/furnishable/cc_06.png')

W, H = 162, 96
HORIZON = 57


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


INK, ROAD, DASH = hx('4f5060'), hx('697576'), hx('d8bd5e')
SKY, SKY_DOT = hx('7adbf4'), hx('7cf2eb')
GRASS = {hx('8dd248'), hx('aae052'), hx('5db630')}
WHITE = hx('ecfbff')
SIGN, SIGN_HI, SIGN_DK = hx('37ad47'), hx('4ac63c'), hx('2b8c3a')
CONC_HI, CONC, CONC_SH = hx('e1d7c5'), hx('c9c1b2'), hx('a39c8f')
YEL, YEL_HI, ORANGE, ORANGE_DK = hx('ffdc54'), hx('ffe99d'), hx('e38222'), hx('cd6020')
RED, RED_DK, RED_HI = hx('eb5261'), hx('d83956'), hx('fb7580')
GSH = hx('5db630')


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def sprite(px, x0, y0, rows, cmap):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                put(px, x0 + i, y0 + j, cmap[ch])


def region(o, box, keep):
    """Pixels of o inside box whose colour passes keep(c)."""
    x0, y0, x1, y1 = box
    return [(x, y, o.getpixel((x, y))) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if keep(o.getpixel((x, y)))]


def objects(o, of):
    """Tree, sofa and ride-on car of the original, each as a per-row filled span of the furniture diff."""
    diff = {(x, y) for y in range(H) for x in range(W // 2 + 15) if x < 96 and o.getpixel((x, y)) != of.getpixel((x, y))}

    def car(x, y):
        return x >= 74 or (y == 63 and x >= 73) or (y == 64 and x >= 71) or (y >= 65 and x >= 69)
    groups = {'tree': lambda x, y: y < 43 or x <= 23, 'car': car, 'sofa': lambda x, y: y >= 43 and x > 23 and not car(x, y)}
    out = {}
    for name, f in groups.items():
        pts = [(x, y) for x, y in diff if f(x, y)]
        rows = {}
        for x, y in pts:
            a, b = rows.get(y, (x, x))
            rows[y] = (min(a, x), max(b, x))
        out[name] = [(x, y, o.getpixel((x, y))) for y, (a, b) in rows.items() for x in range(a, b + 1) if f(x, y)]
    return out


def grass_pattern(of):
    pat = {}
    for y in range(HORIZON + 1, H):
        for m in range(4):
            cnt = Counter(of.getpixel((x, y)) for x in range(14, 96) if x % 4 == m and of.getpixel((x, y)) in GRASS)
            pat[y, m] = cnt.most_common(1)[0][0] if cnt else hx('8dd248')
    return pat


def sky_pattern(of):
    pat = {}
    for y in range(HORIZON):
        for m in range(4):
            cnt = Counter(of.getpixel((x, y)) for x in range(14, 96) if x % 4 == m and of.getpixel((x, y)) in (SKY, SKY_DOT))
            pat[y, m] = cnt.most_common(1)[0][0] if cnt else SKY
    return pat


def roads(px):
    """Road-mat extension x 96..161 (grass already laid)."""
    # Near-horizon lane: outline 58 / 62, dashes on 60.
    for x in range(96, W):
        px[x, 58] = INK
        px[x, 59] = ROAD
        px[x, 60] = DASH if (x - 96) % 6 in (2, 3) else ROAD
        px[x, 61] = ROAD
        px[x, 62] = INK
    # Main avenue: outline 74 / 79, dashes on 76.
    for x in range(96, W):
        px[x, 74] = INK
        for y in (75, 76, 77, 78):
            px[x, y] = ROAD
        if (x - 96) % 5 < 3:
            px[x, 76] = DASH
        px[x, 79] = INK
    # New avenue down to the front, leaning right with perspective.
    for y in range(79, H):
        s = (y - 79) // 4
        l, r = 118 + s, 129 + s
        px[l, y] = INK
        px[r, y] = INK
        for x in range(l + 1, r):
            px[x, y] = ROAD
        if (y - 81) % 5 < 3 and y >= 81:
            px[(l + r) // 2, y] = DASH
    # Junction: open the avenue's outline and stripe a crosswalk on each side.
    for x in range(119, 129):
        px[x, 79] = ROAD
    for x in (113, 115, 132, 134):
        for y in (75, 76, 77, 78):
            px[x, y] = DASH
    for x in range(111, 117):
        px[x, 76] = DASH if x in (113, 115) else ROAD
    for x in range(130, 137):
        px[x, 76] = DASH if x in (132, 134) else ROAD
    # Stop line on the new avenue just below the junction.
    for x in range(120, 128):
        px[x, 82] = DASH
    px[123, 82] = px[124, 82] = DASH


def sign(px):
    """Green highway sign x 62..136, y 1..38 on two grey posts (left x 65..67, right x 129..131)."""
    X0, X1, Y0, Y1 = 62, 136, 1, 38
    for px_x in (65, 129):
        for y in range(Y1 + 1, HORIZON + 1):
            px[px_x, y] = INK
            px[px_x + 1, y] = CONC
            px[px_x + 2, y] = INK
    for y in range(Y0, Y1 + 1):
        for x in range(X0, X1 + 1):
            if y in (Y0, Y1) or x in (X0, X1):
                c = INK
            elif y in (Y0 + 1, Y1 - 1) or x in (X0 + 1, X1 - 1):
                c = SIGN_DK
            elif y in (Y0 + 2, Y1 - 2) or x in (X0 + 2, X1 - 2):
                c = WHITE
            else:
                c = SIGN_HI if y == Y0 + 3 else SIGN
            px[x, y] = c
    # Rounded corners.
    for x, y in ((X0, Y0), (X1, Y0), (X0, Y1), (X1, Y1)):
        px[x, y] = SKY
    # Bolts.
    for x, y in ((X0 + 4, Y0 + 4), (X1 - 4, Y0 + 4), (X0 + 4, Y1 - 4), (X1 - 4, Y1 - 4)):
        px[x, y] = CONC
    # Exit arrow under the calendar (free space between the calendar and the thermometer row).
    arrow = ['.....w..', 'wwwwwww.', 'wwwwwwww', 'wwwwwww.', '.....w..']
    sprite(px, 117, 26, arrow, {'w': WHITE})


def tower(px, furnished):
    """Built-in toy parking tower x 137..161: top deck at y 28 (radio), middle deck y 46 (router), ground y 64."""
    X0 = 137
    # Back wall of the two lower storeys.
    for y in range(32, 64):
        for x in range(X0 + 2, W):
            px[x, y] = CONC_SH if (y % 6) else hx('8f897e')
    for top in (28, 46, 64):
        for x in range(X0, W):
            px[x, top] = INK
            px[x, top + 1] = CONC_HI
            px[x, top + 2] = YEL if ((x - X0) // 3) % 2 == 0 else INK
            px[x, top + 3] = INK
    # Columns.
    for x0 in (X0 + 1, 158):
        for y in range(32, 64):
            if 46 <= y <= 49:
                continue
            px[x0 - 1, y] = INK
            px[x0, y] = CONC_HI
            px[x0 + 1, y] = CONC
            px[x0 + 2, y] = INK
    for x in range(X0, W):
        px[x, 68] = GSH
    # Orange railing posts on the top deck edge.
    for x in range(X0, W, 4):
        px[x, 27] = ORANGE
        px[x, 26] = ORANGE
    for x in range(X0, W):
        px[x, 25] = ORANGE_DK if x % 4 else ORANGE
    # "P" sign on the left column of the ground storey.
    p = ['ooooo', 'owwoo', 'owowo', 'owwoo', 'owooo', 'ooooo']
    sprite(px, X0 - 1, 52, p, {'o': ORANGE, 'w': WHITE})
    if furnished:
        # A parked toy car on the ground storey.
        car = ['..kkkk...', '.kyyyyk..', 'krrrrrrrk', 'kRrrrrrrk', 'kkdkkkdkk', '..k...k..']
        sprite(px, 147, 58, car, {'k': INK, 'y': YEL_HI, 'r': RED, 'R': RED_HI, 'd': CONC})


def cone(px, x0, y0):
    c = ['..k..', '..o..', '.kok.', '.wWw.', '.ooo.', 'kwWwk', 'ooooo', 'kkkkk']
    sprite(px, x0, y0, c, {'k': ORANGE_DK, 'o': ORANGE, 'w': WHITE, 'W': WHITE})
    for x in range(x0 + 1, x0 + 7):
        put(px, x, y0 + 8, GSH)


def paint(furnished):
    o = Image.open(ORIG).convert('RGBA')
    of = Image.open(ORIG_F).convert('RGBA')
    im = Image.new('RGBA', (W, H))
    px = im.load()

    sky, grass = sky_pattern(of), grass_pattern(of)
    for y in range(H):
        for x in range(W):
            if y < HORIZON:
                px[x, y] = sky[y, x % 4]
            elif y == HORIZON:
                px[x, y] = INK
            else:
                px[x, y] = grass[y, x % 4]

    # Original road mat and glass side wall stay at x 0..95 (furnishable original, so no furniture).
    for y in range(HORIZON, H):
        for x in range(96):
            px[x, y] = of.getpixel((x, y))
    for y in range(HORIZON):
        for x in range(14):
            px[x, y] = of.getpixel((x, y))
    roads(px)

    # Sun with its halo and clouds, re-placed around the sign.
    def move(box, dx, dy):
        for x, y, c in region(of, box, lambda c: c not in (SKY, SKY_DOT)):
            if x >= 14:
                put(px, x + dx, y + dy, c)
    move((42, 3, 68, 30), -18, 0)    # sun
    move((21, 0, 38, 6), 30, 37)     # cloud low between the posts
    move((69, 11, 94, 22), 67, -10)  # cloud above the parking tower
    move((16, 15, 39, 25), 72, 30)   # cloud between the posts, behind the sofa

    sign(px)
    tower(px, furnished)

    if furnished:
        obj = objects(o, of)
        for x, y, c in obj['tree']:
            px[x, y] = c
        for x, y, c in obj['sofa']:
            put(px, x + 40, y, c)
        for x, y, c in obj['car']:
            put(px, x + 40, y, c)
        cone(px, 150, 82)
        cone(px, 102, 84)

    im.save(OUT if furnished else OUT_F)


if __name__ == '__main__':
    paint(True)
    paint(False)
