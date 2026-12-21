"""Hand-composed 162x96 Underworld Town (house/devil_town_01.png, scene devil_town_exterior).

The original 96x96 night town (castle left of centre, crescent moon top right, town on a blue haze, green
grass on the horizon, pink ground with dark ridges) is placed untouched at x 51..146. Its side strips used to
be texture-synthesised (tools/widen egrow), which tilted the sky streaks, broke the horizon into lumps and
cloned a sliver of the moon; here they are drawn instead, with the original's 15 colours and its own
techniques (stepped diagonal streaks, 1 px pink highlight on the right edge of every silhouette, the grass
weave, checker fringes under dark ridges). Nothing is copied, stretched or mirrored:
  left (x 0..50), the calm outskirts:
    sky: the light purple of the original's left side with four dark streaks running like its own, top-left
    to bottom-right. B is the wedge whose tip the original shows at x 0..7 rows 5..19, carried up-left out of
    the top edge; C is the band over the castle's shoulder (rows 25..29 at the seam) tapering to a point;
    D and E are new, D steep and narrow like the original's streak at x 5..12, E low from the left edge.
    skyline, all far smaller than the castle so it stays the focal point: a dead tree near the castle, a
    steep-roofed house with one lit window, a church with a lit lancet and a gabled nave, a cottage with a
    chimney, a small dead tree at the picture edge. Behind them the haze is a low band (rows 43..45) and
    the dark mound behind the castle ends in a foot sloping into it.
    ground: two grass patches in the original's weave, in phase with it at the seam (the near one is the
    original's own left patch carried on), dark earth between them, fraying into the pink in scalloped
    checker with a drip under the house. The ridge that leaves the original's left edge going down
    bottoms out, makes two lower crests and thins into dots.
  right (x 147..161):
    sky: the two light wisps cut by the edge are finished (one leaves the top edge, one tapers up-right);
    no second moon. The haze keeps its top at rows 32..34.
    town: the low roof at row 39 ends in a building with its highlight, then a narrow spired tower with a
    lit window, then roofs running out of the picture.
    ground: the right grass patch ends in a tapered edge under the tower; dark earth and checker fringe
    beyond; the ridge leaving the edge at rows 66..68 runs on down and ends in a point.
Coordinates are the original's (u = wide x - 51), so u < 0 is the left strip and u > 95 the right; the two
horizon tables are in wide x, as noted on them.
    python3 tools/remake/devil_town_01/paint_devil_town_01.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/devil_town_01.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/devil_town_01.png')

W, H = 162, 96
OX = 51
U0, U1 = -OX, W - OX - 1          # -51 .. 110


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


PINK = hx('d24393')
SKY = hx('61509e')
INK = hx('240e26')
RIDGE = hx('39163b')
NIGHT = hx('421a3f')
NIGHT2 = hx('441b41')
HAZE = hx('2f367a')
GRASS = hx('4db06f')
WISP = hx('4a2959')
WISP_D = hx('4c295b')

CH = {'#': INK, '+': PINK, 'g': GRASS}     # sprites: silhouette, its pink edge, a lit window

px = {}


def put(u, y, c):
    """Only the two new strips are ever written; the original's x 0..95 is pasted over at the end anyway."""
    if (U0 <= u < 0 or 95 < u <= U1) and 0 <= y < H:
        px[(u, y)] = c


def sprite(u0, y0, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in CH:
                put(u0 + i, y0 + j, CH[ch])


def spans(rows, c):
    for y, segs in rows.items():
        for a, b in segs:
            for u in range(a, b + 1):
                put(u, y, c)


# Dark streaks of the left sky, row: [(from u, to u), ...]. All run like the original's, top-left to
# bottom-right, lower edges stepping 2 px a row, upper edges 2..4 px a row.
STREAK_B = {                       # the wedge whose tip the original shows at x 0..7, rows 5..19
    0: [(-33, -22)], 1: [(-31, -19), (-16, -15)], 2: [(-29, -16)], 3: [(-27, -13), (-10, -9)], 4: [(-25, -6)],
    5: [(-23, -1)], 6: [(-21, -1)], 7: [(-18, -1)], 8: [(-17, -1)], 9: [(-15, -1)], 10: [(-13, -1)],
    11: [(-11, -1)], 12: [(-8, -1)], 13: [(-7, -1)], 14: [(-5, -1)], 15: [(-3, -1)],
}
STREAK_C = {                       # the band over the castle's shoulder, rows 25..29 at the seam
    13: [(-34, -32)], 14: [(-33, -29)], 15: [(-31, -26)], 16: [(-29, -23)], 17: [(-27, -21)],
    18: [(-24, -19)], 19: [(-23, -16)], 20: [(-22, -14)], 21: [(-20, -12)], 22: [(-17, -9)],
    23: [(-16, -7)], 24: [(-13, -4)], 25: [(-11, -1)], 26: [(-9, -1)], 27: [(-7, -1)], 28: [(-5, -1)],
    29: [(-3, -1)],
}
STREAK_D = {                       # new: steep and narrow like the original's streak at x 5..12, rows 0..7
    0: [(-50, -45)], 1: [(-49, -44)], 2: [(-48, -43)], 3: [(-47, -43)], 4: [(-46, -42)], 5: [(-45, -41)],
    6: [(-44, -41)], 7: [(-43, -40)], 8: [(-41, -39)], 9: [(-40, -39)], 10: [(-39, -38)], 11: [(-38, -38)],
}
STREAK_E = {                       # new: low, from the left edge, ending above the cottage roofs
    20: [(-51, -49)], 21: [(-51, -46)], 22: [(-51, -44)], 23: [(-50, -42)], 24: [(-48, -41)],
    25: [(-46, -40)], 26: [(-44, -40)], 27: [(-43, -39)], 28: [(-41, -39)], 29: [(-40, -39)],
}
WISP_R2 = {                        # the right wisp leaving the original at x 95, rows 15..21, ends up-right
    11: [(100, 100)], 12: [(99, 100)], 13: [(97, 100)], 14: [(96, 99)], 15: [(96, 98)], 16: [(96, 98)],
    17: [(96, 97)], 18: [(96, 96)],
}


def sky():
    for y in range(0, 45):
        for u in range(U0, 0):
            put(u, y, SKY)
    for y in range(0, 35):
        for u in range(96, U1 + 1):
            put(u, y, NIGHT)
    for s in (STREAK_B, STREAK_C, STREAK_D, STREAK_E):
        spans(s, NIGHT)
    for y in (0, 1, 2, 3, 5):      # wisp R1 leaves the top edge
        put(96, y, WISP)
    put(97, 0, WISP)
    spans(WISP_R2, WISP)
    for u, y in ((97, 17), (96, 19), (97, 16)):
        put(u, y, WISP_D)


LEFT_HAZE_TOP = ((-4, 45), (-16, 44), (-27, 43), (-44, 44), (-51, 43))   # (down to u, top row): low hills


def horizon():
    for u in range(U0, 0):
        top = next(t for edge, t in LEFT_HAZE_TOP if u >= edge)
        for y in range(top, 52):
            put(u, y, HAZE)
    # the foot of the dark mound behind the castle (5 at x 0, rows 42..44) slopes down into the haze
    for u, top in ((-1, 42), (-2, 43), (-3, 43), (-4, 44), (-5, 44)):
        for y in range(top, 45):
            put(u, y, NIGHT2)
    rtop = {96: 33, 97: 33, 98: 34, 99: 34, 100: 34, 101: 34, 107: 32, 108: 32, 109: 32, 110: 32}
    for u in range(96, U1 + 1):
        for y in range(rtop.get(u, 33), 47):
            put(u, y, HAZE)


def town():
    sprite(-14, 33, [
        "#..........",
        ".#.....#...",
        ".#.#...#..#",
        "..##..#..#.",
        "...#.#..#..",
        "...##..#+..",
        "....#+#+...",
        "....##+....",
        "....##+....",
        "....##+....",
        "....##+....",
        "....##+....",
        "...###+....",
        "..####++...",
        ".######+...",
    ])
    sprite(-21, 36, [
        "..#..",
        "..#+.",
        ".##+.",
        ".###+",
        "#####+",
        "#####+",
        "#####+",
        "##g##+",
        "#####+",
        "#####+",
        "#####+",
        "#####+",
    ])
    sprite(-37, 28, [
        "........#..",
        "........#+.",
        "........#+.",
        ".......##+.",
        ".......##+.",
        ".......###+",
        "......####+",
        ".......###+",
        ".......###+",
        ".......###+",
        "...#+..#g#+",
        "..###+.#g#+",
        ".#####+###+",
        "##########+",
        "##########+",
        "##########+",
        "##########+",
        "##########+",
        "##########+",
        "##########+",
    ])
    sprite(-45, 40, [
        ".#+...",
        ".#+...",
        "#####+",
        "#####+",
        "#####+",
        "#####+",
        "#####+",
        "#####+",
    ])
    sprite(-50, 37, [
        ".#...#",
        "..#.#.",
        "#..#..",
        ".#.#+.",
        "..##+.",
        "...#+.",
        "...#+.",
        "...#+.",
        "..##+.",
        "..##+.",
        ".###+.",
    ])
    sprite(95, 39, [
        ".###+",
        ".###+", ".###+", ".###+", ".###+", ".###+", ".###+", ".###+",
    ])
    sprite(102, 31, [
        ".#..",
        ".#+.",
        "##+.",
        "###+",
        "###+",
        "###+",
        "###+",
        "#g#+",
        "###+",
        "###+",
        "###+",
        "###+",
        "###+",
        "###+",
        "###+",
        "###+",
    ])
    sprite(106, 38, [
        "..#+.",
        "..#+.",
        "#####",
        "#####", "#####", "#####", "#####", "#####", "#####",
    ])


def lattice(u, y):
    """The original's grass weave: odd rows green on odd x, rows 48/52 miss x%4==3, row 50 misses x%4==1."""
    if y % 2 == 1:
        return u % 2 == 1
    return u % 4 != (1 if y in (46, 50) else 3)


# Left horizon, wide x 0..50, rows 46..59, pixel by pixel (palette index digits as in the original's dump:
# 0 pink, 2 ink, 3 ridge earth, 7 haze, 9 grass). Two grass patches woven in the original's lattice, in phase
# with it at the seam: one in front of the cottage and church (x 4..27), one that is the original's own left
# patch carried on (x 37..50, over haze next to the seam, over earth further out). Dark earth between them
# under the house and the dead trees; under it all the dark band frays into the pink in a loose checker,
# with one drip under the house like the one under the castle.
LEFT_HORIZON = {   # segments: far tree | cottage | church | gap | house | dead tree / near patch
    46: ['777', '220', '2929207', '72229992992', '0', '97777', '222220', '779', '229900', '999777'],
    47: ['33', '2220', '9292909', '7', '92929292929', '7', '9', '777', '222220', '77', '9292929', '7979', '77'],
    48: ['3333', '993999399939993999399939', '333333333', '93999399979997'],
    49: ['3333', '939393939393939393939393', '333333333', '39393939797979'],
    50: ['33333', '9993999399939993999399', '33333333333', '9939993999799'],
    51: ['3333333', '393939393939393939', '333333333333333', '93939797979'],
}
for _y, _segs in LEFT_HORIZON.items():
    LEFT_HORIZON[_y] = ''.join(_segs)
    assert len(LEFT_HORIZON[_y]) == 51, (_y, len(LEFT_HORIZON[_y]))
LEFT_GRASS_TIPS = ((18, 45), (46, 45), (14, 52), (22, 52), (48, 52))   # wide x, row

# Below row 51 the earth ends in row 52 and hangs into the pink as checker; how many rows it hangs, per wide
# column x 0..50, scalloped like the fringes under the original's ridges and deepest at the seam (x 51 frays
# down to row 57). The drip under the house (x 32..33) is placed separately.
LEFT_FRAY = '3445433' '233443223455432233' '344334555433443' '23344334456'
assert len(LEFT_FRAY) == 51
LEFT_DRIP = ((32, 56), (33, 56), (33, 57), (32, 58), (33, 59))


# The ridge that leaves the original's left edge going down (x 2 row 67, x 1 row 68, x 0 rows 69..70) carried
# on: u: (top row of the line, line thickness, rows of checker hanging under it). It bottoms out, rises to a
# low crest at u -11, dips, makes a last smaller crest at u -26 and thins out into dots by u -40.
LEFT_RIDGE = {
    -1: (70, 2, 4), -2: (70, 2, 4), -3: (71, 2, 3), -4: (71, 2, 3), -5: (71, 2, 3), -6: (70, 2, 3),
    -7: (70, 2, 3), -8: (69, 2, 3), -9: (69, 2, 4), -10: (68, 2, 4), -11: (68, 3, 4), -12: (68, 3, 4),
    -13: (68, 2, 4), -14: (69, 2, 3), -15: (69, 2, 3), -16: (70, 2, 3), -17: (70, 2, 2), -18: (71, 2, 2),
    -19: (71, 2, 3), -20: (71, 2, 3), -21: (72, 2, 2), -22: (71, 2, 2), -23: (71, 2, 2), -24: (70, 2, 2),
    -25: (70, 2, 3), -26: (70, 2, 3), -27: (70, 2, 2), -28: (71, 2, 2), -29: (71, 2, 2), -30: (72, 1, 2),
    -31: (72, 1, 2), -32: (73, 1, 1), -33: (73, 1, 1), -34: (74, 1, 0),
}
LEFT_RIDGE_END = ((-36, 75), (-38, 75), (-41, 76))


def grass():
    for x, y in LEFT_GRASS_TIPS:
        put(x - OX, y, GRASS)



# Right horizon, wide x 147..161, rows 46..54. The original's right grass patch (cut at x 146) runs on in its
# weave and ends in a tapered edge at x 153..156 under the tower; past it dark earth under the last roofs.
RIGHT_HORIZON = {
    46: '929979222022222',
    47: '292929292022222',
    48: '999299929333333',
    49: '292929292933333',
    50: '929992999333333',
    51: '292929293333333',
    52: '999299933333333',
    53: '393933333333333',
    54: '339333333333333',
}
assert all(len(r) == 15 for r in RIGHT_HORIZON.values())
RIGHT_FRAY = '433443223443223'                # checker rows hanging under row 54, per x 147..161

DIGIT = {'0': PINK, '2': INK, '3': RIDGE, '7': HAZE, '9': GRASS}


def ground():
    for y in range(52, H):
        for u in list(range(U0, 0)) + list(range(96, U1 + 1)):
            put(u, y, PINK)
    for y, row in LEFT_HORIZON.items():
        for x, ch in enumerate(row):
            put(x - OX, y, DIGIT[ch])
    for x in range(OX):
        d = int(LEFT_FRAY[x])
        put(x - OX, 52, RIDGE)
        for y in range(53, 52 + d):
            if (x + y) % 2 == 1 or (y == 53 and x >= 44):    # solid at the seam like the original's x 0..4
                put(x - OX, y, RIDGE)
    for x, y in LEFT_DRIP:
        put(x - OX, y, RIDGE)
    for y, row in RIGHT_HORIZON.items():
        for i, ch in enumerate(row):
            put(96 + i, y, DIGIT[ch])
    for i, ch in enumerate(RIGHT_FRAY):
        for y in range(55, 55 + int(ch)):
            if (96 + i + OX + y) % 2 == 0:
                put(96 + i, y, RIDGE)
    for u, (y, t, f) in LEFT_RIDGE.items():
        for k in range(t):
            put(u, y + k, RIDGE)
        for k in range(t, t + f):
            if (u + y + k) % 2 == 0:
                put(u, y + k, RIDGE)
    for u, y in LEFT_RIDGE_END:
        put(u, y, RIDGE)
    # right ridge continued from rows 66..68 at x 95
    rline = [(96, 66), (96, 67), (96, 68), (97, 67), (97, 68), (98, 67), (98, 68), (98, 69), (99, 68), (99, 69),
             (100, 68), (100, 69), (101, 69), (101, 70), (102, 69), (102, 70), (103, 70), (104, 70), (104, 71),
             (105, 71), (105, 73)]
    for u, y in rline:
        put(u, y, RIDGE)


def main():
    orig = Image.open(ORIG).convert('RGBA')
    sky()
    horizon()
    town()
    ground()
    grass()
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    p = im.load()
    for (u, y), c in px.items():
        p[u + OX, y] = c
    im.paste(orig, (OX, 0))
    im.save(OUT)
    print(OUT, im.size)


if __name__ == '__main__':
    main()
