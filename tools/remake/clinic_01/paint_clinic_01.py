"""Hand-composed 162x96 Hospital interior (house/clinic_01.png).

The original 96x96 consulting room (tiled back wall with two blinds, clock, privacy screen, desk) is placed
untouched at x 51..146. Its two side walls are cut off by the original's edges; here they are drawn out to the
full width with the original's colours and its own construction lines, nothing is stretched or repeated:
  left (x 0..50): the door the original only shows the hinge side of is finished as one single door: the plain
  leaf is 11 px wide (the original's x 0..6 plus 4), the knob whose rim the original shows at x 0..1 sits by the
  latch edge, 2 px from the near jamb and 5 from the hinges, and the casing runs round it (top, near jamb,
  threshold highlight). Then plain wall with its baseboard down to the floor, a notice board on the wall by
  the door, and the ceiling edge carried on along its slope.
  right (x 147..161): the X-ray light box gets its right frame, bottom corner and drop shadow, and the wall,
  baseboard and ceiling edge run on to the picture edge.
Floor bands (rows 61-63, 69-70, 78-80, 91-92) continue at the same rows on both sides.
Coordinates below are the original's (u = wide x - 51), so u < 0 is the left side and u > 95 the right.
    python3 tools/remake/clinic_01/paint_clinic_01.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/clinic_01.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/clinic_01.png')

W, H = 162, 96
OX = 51
U0, U1 = -OX, W - OX - 1          # -51 .. 110


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


LINE = hx('394a9c')                # outlines and the ceiling
WALL = hx('94cbf6')
LEAF = hx('c1c7ff')                # door leaf
TRIM = hx('838fff')                # door casing, baseboard
TRIM_HI = hx('d7e7fc')             # light edge on top of the baseboard
SILL = hx('e3e6ff')                # light edge under the door
FLOOR, FL_K, FL_E, FL_D = hx('d5edff'), hx('91ceff'), hx('aabbff'), hx('eaf5ff')
WHITE = hx('ffffff')
SHADOW = hx('76a3c5')
RULE = hx('aabbff')

FLOOR_ROWS = {61: FL_K, 62: FL_E, 63: FL_D, 69: FL_E, 70: FL_D, 78: FL_K, 79: FL_E, 80: FL_D, 91: FL_E, 92: FL_D}

DOOR_NEAR = -8                     # outer line of the near jamb (leaf x -4..6); the far jamb is the original's x 7..9


def floor(y):
    return FLOOR_ROWS.get(y, FLOOR)


def casing_top(u):
    """Row of the casing's outer top line: the original's 1-in-2 slope (x 0 at row 19) carried on."""
    return 19 + (1 - u) // 2


def left(u, y):
    if y < 2 or u <= 3 - 4 * (y - 4):
        return LINE
    edge = 70 - y                  # foot of the wall: x 7 at row 63 in the original
    if u > edge:
        return floor(y)
    if u == edge:
        return LINE
    if u < DOOR_NEAR:
        d = edge - u
        return TRIM if d <= 3 else LINE if d == 4 else TRIM_HI if d == 5 else WALL
    top = casing_top(u)
    if y < top:
        return WALL
    if y == top or u == DOOR_NEAR:
        return LINE
    if u < DOOR_NEAR + 3:
        return TRIM
    if u == DOOR_NEAR + 3:
        return LINE if y >= top + 3 else TRIM
    if y == top + 3:
        return LINE
    if y < top + 3:
        return TRIM
    return SILL if u == edge - 1 else LEAF


def right(u, y):
    if y < 2 or u >= 92 + 4 * (y - 4):
        return LINE
    d = u - y                      # foot of the wall: x 95 at row 70 in the original
    if d < 25:
        return floor(y)
    return LINE if d in (25, 29) else TRIM if d < 29 else TRIM_HI if d == 30 else WALL


KNOB = (                           # x -2..1, rows 41..48; the right half is the original's own rim
    '.##.',
    '####',
    '#o##',
    '#o##',
    '####',
    '####',
    '####',
    '.##.',
)


def door_knob(put):
    """Round knob, narrow because the wall is seen at an angle, with one lit pixel."""
    for j, row in enumerate(KNOB):
        for i, ch in enumerate(row):
            if ch != '.':
                put(-2 + i, 41 + j, LINE if ch == '#' else TRIM)


def notice_board(put):
    """White board on the wall between the door and the picture edge, sloped like the door casing."""
    for u in range(-36, -19):
        top = 34 + (-20 - u) // 2
        for y in range(top, top + 22):
            rim = u in (-36, -20) or y in (top, top + 21)
            row = y - top
            text = row in (4, 7, 10, 13, 16) and -33 <= u <= (-25 if row == 16 else -23)
            put(u, y, LINE if rim else RULE if text else WHITE)
        put(u, top + 22, SHADOW)


def light_box(put):
    """Right frame of the X-ray box: the original stops at the glass edge (x 95)."""
    for y in range(15, 35):
        for u in (96, 97, 98):
            put(u, y, WHITE)
        put(99, y, LINE)
    for u, y in ((96, 14), (97, 14), (98, 15), (96, 34), (97, 34), (98, 35), (99, 35)):
        put(u, y, LINE)
    for u, y in ((96, 35), (97, 35), (98, 36), (99, 36)):
        put(u, y, SHADOW)


def main():
    orig = Image.open(ORIG).convert('RGBA')
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = im.load()

    def put(u, y, c):
        if not 0 <= u <= 95 and U0 <= u <= U1 and 0 <= y < H:
            px[u + OX, y] = c

    for y in range(H):
        for u in range(U0, 0):
            put(u, y, left(u, y))
        for u in range(96, U1 + 1):
            put(u, y, right(u, y))
    door_knob(put)
    notice_board(put)
    light_box(put)
    im.paste(orig, (OX, 0))
    im.save(OUT)
    print(OUT, im.size)


if __name__ == '__main__':
    main()
