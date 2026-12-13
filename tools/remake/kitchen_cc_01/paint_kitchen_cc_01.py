"""Hand-composed 162x96 seafloor kitchen (house/kitchen_cc_01.png).

The original 96x96 art sits untouched at x 51..146 (table, stools and starfish rug keep their place). The new
pixels are drawn, not copied:
- left strip x 0..50: the pastel brick wall continues course by course (bricks cut by the old edge keep their
  colour), a brass porthole looking into the sea, a hanging fishing net with a starfish in the corner, a little
  wall shelf with a jar, a bottle and a conch, and a blue counter that runs into the old shelf unit: sink with a
  steel faucet, a fishbowl, cabinet doors and drawers with handles. The old shelf unit gets its missing left side.
- right strip x 147..161: wall with a small porthole, a terracotta pot of kelp standing on the sand.
- sand floor with the original's speckle mix and density.
    python3 tools/remake/kitchen_cc_01/paint_kitchen_cc_01.py
"""
import math
import os
import random
from collections import Counter
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/kitchen_cc_01.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_cc_01.png')

W, H = 162, 96
OX = 51


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


P = {k: hx(v) for k, v in {
    'A': 'fbff86', 'B': '323353', 'C': 'ffffff', 'E': 'c7dcd0', 'F': '4d9be6', 'G': 'e83b3b', 'H': '484a77',
    'I': '4d65b4', 'J': '8fd3ff', 'K': 'f79617', 'L': 'fb6b1d', 'M': 'e6904e', 'N': '313638', 'O': '9babb2',
    'P': '8ff8e2', 'Q': 'cddf6c', 'R': 'fdcbb0', 'S': 'b33831', 'T': 'ea4f36', 'U': '165a4c', 'V': '0eaf9b',
    'W': 'b2ba90', 'X': 'fbb954', 'Y': '30e1b9', 'Z': 'ed8099', 'a': 'f9c22b', 'b': '2e222f', 'c': 'd5e04b',
    'd': 'a24b6f', 'e': '6b3e75',
}.items()}
WALL = {P['C'], P['E'], P['P'], P['R'], P['J'], P['A'], P['W']}
BRICK_TINTS = ['P', 'R', 'J', 'A', 'W']


def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = P[c] if isinstance(c, str) else c


def sprite(px, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in P:
                put(px, x0 + i, y0 + j, ch)


def hline(px, x0, x1, y, c):
    for x in range(x0, x1 + 1):
        put(px, x, y, c)


def vline(px, x, y0, y1, c):
    for y in range(y0, y1 + 1):
        put(px, x, y, c)


def rect(px, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        hline(px, x0, x1, y, c)


def joint_phase(o, y, xs):
    """Phase (x mod 8 in canvas coords) of the vertical mortar joints of brick row y, voted near the strip."""
    votes = Counter((x + OX) % 8 for x in xs if o.getpixel((x, y)) == P['E']
                    and o.getpixel((x, y - 1 if y % 3 == 0 else y + 1)) == P['E'])
    return votes.most_common(1)[0][0] if votes else None


def paint_wall(px, o, rng, x0, x1, y1, side):
    """Brick wall: mortar rows y%3==1, bricks 7 wide + 1 joint, courses offset by 4."""
    xs = range(0, 24) if side == 'L' else range(84, 96)
    phase = {}
    for y in range(0, y1 + 1):
        if y % 3 == 1:
            continue
        c = (y + 1) // 3
        if c not in phase:
            p = joint_phase(o, y, xs)
            if p is None:
                p = (phase.get(c - 1, 2) + 4) % 8
            phase[c] = p
    tint = {}
    for y in range(0, y1 + 1):
        if y % 3 == 1:
            hline(px, x0, x1, y, 'E')
            continue
        c = (y + 1) // 3
        ph = phase[c]
        for x in range(x0, x1 + 1):
            if x % 8 == ph:
                put(px, x, y, 'E')
                continue
            bid = (c, (x - ph) // 8)
            if bid not in tint:
                # a brick cut by the old edge keeps the colour it has inside the original
                edge = OX if side == 'L' else OX + 95
                start = (x - ph) // 8 * 8 + ph + 1
                inside = [ex for ex in range(start, start + 7) if OX <= ex <= OX + 95]
                col = None
                if inside:
                    pc = o.getpixel((inside[0] - OX, y))
                    col = pc if pc in WALL and pc != P['E'] else P['C']
                elif rng.random() < 0.13:
                    col = P[rng.choice(BRICK_TINTS)]
                tint[bid] = col or P['C']
                _ = edge
            px[x, y] = tint[bid]


def paint_floor(px, rng, x0, x1, y0=64):
    mix = [('C', 7), ('a', 6), ('R', 5), ('W', 4), ('E', 4), ('Q', 4)]
    tot = sum(n for _, n in mix)
    for y in range(y0, H):
        for x in range(x0, x1 + 1):
            if y == 64:
                put(px, x, y, 'Q')
                continue
            c = 'A'
            if rng.random() < 0.037:
                r = rng.random() * tot
                for k, n in mix:
                    r -= n
                    if r <= 0:
                        c = k
                        break
            put(px, x, y, c)


def porthole(px, cx, cy, r_glass, r_ring, r_out, bolts):
    for y in range(int(cy - r_out - 1), int(cy + r_out + 2)):
        for x in range(int(cx - r_out - 1), int(cx + r_out + 2)):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > r_out:
                continue
            if d > r_ring:
                put(px, x, y, 'B')
            elif d > r_glass:
                lit = (-dx - dy) / (d or 1)
                put(px, x, y, 'a' if lit > 0.75 else 'L' if lit < -0.55 else 'K')
            elif d > r_glass - 1.0:
                put(px, x, y, 'H')
            else:
                t = (dy + r_glass) / (2 * r_glass)
                put(px, x, y, 'J' if t < 0.38 else 'F' if t < 0.78 else 'I')
    for k in range(bolts):
        a = 2 * math.pi * k / bolts + math.pi / bolts
        rb = (r_glass + r_ring) / 2 + 0.2
        put(px, round(cx + rb * math.cos(a)), round(cy + rb * math.sin(a)), 'X')


def paint():
    o = Image.open(ORIG).convert('RGBA')
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = im.load()
    rng = random.Random(1701)

    # ---------- left strip ----------
    paint_wall(px, o, rng, 0, OX - 1, 61, 'L')
    paint_floor(px, rng, 0, OX - 1)

    # brass porthole into the sea
    cx, cy = 21, 19
    porthole(px, cx, cy, 8.4, 10.6, 11.6, 8)
    sprite(px, 15, 13, [
        '.CC.',
        'CJ..',
        'C...',
    ])
    sprite(px, 22, 20, [
        '..HH..H',
        '.HHHHHH',
        'HCHHH.H',
        '.HHH...',
    ])
    for bx, by in ((26, 13), (27, 11), (25, 9)):
        put(px, bx, by, 'C')
    put(px, 16, 24, 'P')
    put(px, 15, 22, 'P')

    # fishing net swag hung from two nails, a starfish and a shell caught in it
    def sag(x):
        return 2 + 6.5 * math.sin(math.pi * x / 18)
    for x in range(0, 19):
        b = round(sag(x))
        for y in range(2, b):
            if (x + y) % 3 == 0 or (x - y) % 3 == 0:
                put(px, x, y, 'O')
        put(px, x, b, 'M')
        put(px, x, b + 1, 'W')
    hline(px, 0, 18, 2, 'M')
    for nx in (0, 18):
        put(px, nx, 1, 'B')
        put(px, nx, 2, 'H')
    sprite(px, 4, 3, [
        '..K..',
        '.KaK.',
        'KKXKK',
        '.K.L.',
        'L...L',
    ])
    sprite(px, 12, 4, [
        '.ZR',
        'ZRZ',
        '.Zd',
    ])

    # wall shelf with a jar, a bottle and a conch
    sprite(px, 33, 21, [
        '.......BB....',
        '.BBB..BJB....',
        'BKKKB.BJB....',
        'BCJJB.BPB.BBB',
        'BJZZB.BPBBZRZB',
        'BZZZB.BPBBRZZB',
        'BBBBB.BBB.BBBB',
    ])
    hline(px, 32, 46, 28, 'B')
    hline(px, 32, 46, 29, 'J')
    hline(px, 32, 46, 30, 'F')
    hline(px, 32, 46, 31, 'B')
    for bx in (34, 44):
        vline(px, bx, 32, 33, 'B')
        put(px, bx + 1, 32, 'B')

    # counter: back edge, top, front edge, lip
    hline(px, 0, 46, 46, 'B')
    rect(px, 0, 47, 46, 51, 'F')
    hline(px, 0, 46, 47, 'J')
    hline(px, 0, 46, 52, 'B')
    hline(px, 0, 46, 53, 'I')

    # sink basin and faucet
    rect(px, 11, 47, 30, 51, 'B')
    hline(px, 12, 29, 48, 'H')
    rect(px, 12, 49, 29, 50, 'I')
    hline(px, 14, 17, 49, 'J')
    put(px, 21, 50, 'B')
    hline(px, 11, 30, 51, 'O')
    hline(px, 12, 29, 51, 'E')
    sprite(px, 16, 38, [
        '...BBBBB..',
        '..BOEEEOB.',
        '..BOBBBOB.',
        '..BEB.BOB.',
        '..BOB..B..',
        '..BOB.....',
        '.BBOBB....',
        '.BOEOOB...',
        'BOOOOOOB..',
    ])
    put(px, 23, 44, 'J')

    # fishbowl on the counter
    bcx, bcy = 39.5, 44.0
    for y in range(37, 51):
        for x in range(33, 47):
            d = math.hypot((x - bcx) / 1.05, y - bcy)
            if y < 39 or d > 5.6:
                continue
            if y == 39:
                put(px, x, y, 'B' if d > 3.4 else 'H')
            elif d > 4.7:
                put(px, x, y, 'B')
            elif y < 41:
                put(px, x, y, 'P')
            else:
                put(px, x, y, 'J' if y < 44 else 'F')
    sprite(px, 36, 39, [
        '..BBBB..',
    ])
    hline(px, 37, 42, 39, 'O')
    put(px, 36, 42, 'C')
    put(px, 36, 43, 'C')
    sprite(px, 38, 43, [
        '.LK.K',
        'KKaKK',
        '.LK.L',
    ])
    sprite(px, 41, 45, [
        '..V',
        '.U.',
        'UV.',
    ])
    hline(px, 36, 43, 49, 'B')
    hline(px, 37, 42, 50, 'H')

    # cabinets: drawers left, two doors under the sink, door + drawers right
    rect(px, 0, 54, 46, 60, 'F')
    for dx in (10, 20, 30, 38):
        vline(px, dx, 54, 60, 'B')
        put(px, dx, 53, 'B')
    for y in (57,):
        hline(px, 0, 9, y, 'B')
        hline(px, 39, 46, y, 'B')
    hline(px, 3, 6, 55, 'O')
    hline(px, 3, 6, 59, 'O')
    hline(px, 41, 44, 55, 'O')
    hline(px, 41, 44, 59, 'O')
    for kx in (18, 22, 36):
        vline(px, kx, 56, 57, 'O')
    hline(px, 0, 46, 61, 'I')
    hline(px, 0, 46, 62, 'B')
    hline(px, 0, 46, 63, 'B')

    # old shelf unit: draw its missing left side (outline, frame face, inner edge) and back
    vline(px, 47, 33, 63, 'B')
    vline(px, 48, 36, 61, 'F')
    for y in (33, 34, 35, 37, 62, 63):
        put(px, 48, y, 'B')
    vline(px, 49, 37, 60, 'B')
    for y in range(33, 64):
        oc = o.getpixel((0, y))
        put(px, 50, y, 'B' if oc == P['B'] or y in (33, 34, 35, 37, 62, 63) else 'I')
    put(px, 49, 36, 'F')
    put(px, 50, 36, 'F')
    put(px, 49, 61, 'F')
    put(px, 50, 61, 'F')
    rect(px, 47, 62, 50, 63, 'B')

    # ---------- right strip ----------
    paint_wall(px, o, rng, OX + 96, W - 1, 60, 'R')
    hline(px, OX + 96, W - 1, 61, 'B')
    hline(px, OX + 96, W - 1, 62, 'Q')
    hline(px, OX + 96, W - 1, 63, 'Q')
    paint_floor(px, rng, OX + 96, W - 1)

    porthole(px, 154.5, 15.5, 3.6, 5.2, 6.2, 4)
    put(px, 153, 13, 'C')

    # kelp in a terracotta pot
    strands = [(150.5, 36, 'U', 'V', 0.0), (157.5, 34, 'U', 'V', 2.6), (154.0, 28, 'V', 'Y', 1.3)]
    for sx, top, dark, lite, ph in strands:
        for y in range(top, 54):
            x = round(sx + 1.0 * math.sin((y - top) / 3.4 + ph))
            put(px, x, y, dark)
            put(px, x + 1, y, lite)
            k = (y - top) % 8
            if k in (1, 2):
                put(px, x - 1, y, lite if k == 1 else dark)
                put(px, x - 2, y + (k - 1), dark)
            elif k in (5, 6):
                put(px, x + 2, y, lite if k == 5 else dark)
                put(px, x + 3, y + (k - 5), dark)
        put(px, round(sx + math.sin(ph)), top - 1, lite)
    sprite(px, 148, 53, [
        'BBBBBBBBBBBBB',
        'BKKXXKKKKKKLB',
        'BBBBBBBBBBBBB',
        '.BKXKKKKKKLB.',
        '.BKXKKKKKLLB.',
        '.BKKKKKKKLLB.',
        '..BKKKKKKLB..',
        '..BLKKKKLSB..',
        '..BBBBBBBBB..',
    ])
    hline(px, 149, 160, 62, 'W')

    # original art, untouched
    im.alpha_composite(o, (OX, 0))
    return im


if __name__ == '__main__':
    im = paint()
    assert im.size == (W, H)
    im.save(OUT)
    print('wrote', OUT, im.size)
