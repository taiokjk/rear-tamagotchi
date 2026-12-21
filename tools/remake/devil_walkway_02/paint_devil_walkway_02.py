"""Hand-drawn 162x96 Underworld Town ground hedge (misc/devil_walkway_02.png).

Why: the Underworld place browser (Activities.goToActivities) lays one floor tile per place at x = 0, 162, 324...
and this floor was still the 96x96 original, so in the wide game the purple hedge sat at x 0..95 under nothing,
ended in a hard cut and left the building (drawn at x 51) and the pet standing on bare ground.

What: the original 96x96 hedge (three colours: purple fill, navy outline, clear; checker shading under the
outlines) is pasted untouched at x 51..146, so it keeps its place under the building. The 51 columns on the left
and 15 on the right are drawn in GRID below, every pixel placed on purpose in the original's vocabulary: 4 px
crowns with a solid row under them, a doubled rim on the lit left side, a thick shadow band on the right that
narrows into a hooked tail, inner arcs that climb to the right in steps of crowns, and shading hugging the
underside of each outline. Nothing is stretched, mirrored, tiled or cloned. Because tiles repeat every 162 px,
the right strip and the left strip are one 66 px drawing that runs from the original's right edge, across the
161|0 join, to the original's left edge:
  right strip (x 147..161):
    a small puff (crown x 153..156, row 65) rising out of the V where the original's right-edge lobe drops to
    row 75, its shoulder meeting the next tile's first puff in a valley exactly on the join; under it an arc
    that starts on the original's wall at rows 82..85 (closing over its notch there), steps up to crowns at rows
    78 and 76 and hooks down across the join; lower, an arc starting at rows 91..92 (over the original's second
    notch) that climbs through crowns at rows 88 and 86 to one at row 84 on the next tile's x 0..3.
  left strip (x 0..50):
    top: a three-bump puff (crowns x 4..7 row 63, x 11..14 row 59, x 22..25 row 60), a puff at x 32..35 row 62
    and a lower one at x 41..44 row 65 whose shoulder slopes down to x 50 row 77, so it meets the original's left
    lobe in a V valley like the tile joins of the original 96 px game; a short inner rim runs down from each
    valley. Middle: an arc climbing from the right strip's hook to crowns at rows 74, 73 and 71, with a thick
    band and hook, and behind it a second arc (crowns rows 72 and 74). Bottom: the right strip's lower arc,
    then one with crowns at rows 82, 81 and 83 and a tail running off the bottom edge, then one with crowns at
    rows 83 and 81 whose right edge is outlined down x 50 rows 82..92 against the original's own transparent
    notch at x 51..53 (that notch and the one at x 146 are then closed with outline, see paint()).
  Shading: 'd' cells take the original's checker in its own coordinates (u = x - 51), so the dither is in phase
  across x 50|51 and x 146|147. 162 is 2 mod 4, so the sparse even-row dots cannot also be in phase across the
  161|0 join; there the shading was drawn so no two dots come closer than 4 px across it (two rows, 88 and 90,
  have a 6 px gap instead). The new strips' silhouette top stays within rows 59..75, inside the original's 58..78.

    python3 tools/remake/devil_walkway_02/paint_devil_walkway_02.py           # paint
    python3 tools/remake/devil_walkway_02/paint_devil_walkway_02.py --ascii   # print the strips in context
"""
import os
import sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/devil_walkway_02.png')
OUT = os.path.join(ROOT, 'Tamaweb/resources/img/misc/devil_walkway_02.png')

W, H, OX = 162, 96, 51
CLEAR = (0, 0, 0, 0)
FILL = (106, 67, 210, 255)
INK = (22, 30, 59, 255)

Y0 = 56
# Rows 56..95 (rows 0..55 are clear). Left of the bar: x 147..161; right of it: x 0..50. Written side by side
# because that is how they meet on screen when the camera scrolls (x 161 of one tile beside x 0 of the next).
# '.' clear, '#' outline, 'p' fill, 'd' dither: outline or fill decided by the original's checker (see dither()).
GRID = [
    '...............|...................................................',  # 56
    '...............|...................................................',  # 57
    '...............|...................................................',  # 58
    '...............|...........####....................................',  # 59
    '...............|..........#######.....####.........................',  # 60
    '...............|.........##dddd####.#######........................',  # 61
    '...............|.........#ddddddd####ddddd##....####...............',  # 62
    '...............|....####.#dddddddd##ddddddd##..#######.............',  # 63
    '...............|...########ddddddd#dddddddd#####dddd##.............',  # 64
    '......####.....|..##dddd###ddddddp#ddddddppp###dddddd##..####......',  # 65
    '.....#######...|.##ddddpp##dddddpp#dddddpddddp#ddddddd########.....',  # 66
    '....##dddd###..|.#dddddppp#dddppppp#dddppdddd#ddddddppp#ddddd##....',  # 67
    '...##dddddd###.|#ddddddpp#ppppppppp#ddppppppp#dddddpppp#dddddp##...',  # 68
    '..##ddddddpp###|#dddddppp#ppppppppppppppppppp#ddddpppp#ddddpddd#...',  # 69
    '..#ddddppdddd##|#ddddppppppppppppppppppppppppppppppppp#dddpppddd#..',  # 70
    '.##dddppppdddd#|ddddpppppppppppp#####ppppppppppppppppppddpppppdd#..',  # 71
    '.#dddpppppddd#d|dddpppppppppppp########pppppp####ppppppppppppppdd#.',  # 72
    '##ddppppppppp#d|ddpppppppp####p#ddddd####ppp######pppppppppppppdd#.',  # 73
    '#dddpppppppppp#|ddpp####p######ddddddd####p##ddddd#####pppppppppd#.',  # 74
    'dddpppppppppppp|ppp######ddddddddddddddd####pddddd#######pppppppdd#',  # 75
    'ddppppppp####pp|pp##ddddddddddddddddddddp##ppdddddddddd###ppppppdd#',  # 76
    'dppppppp#######|pp#ddddddddddddddddddddppp#pppdddddddddd###ppppppd#',  # 77
    'ddp####p#ddddd#|###dddddddppddddddddddpppp#ppppdddpdddddd##pppppddd',  # 78
    'dd######pdddddp|##ppddddppppppdddddddpppp#ppppppddppddddpp#ppppppdd',  # 79
    'p##dddddpdddddp|p#pppddpppppppppddddpppppppppppppppppddpp#ppppppppp',  # 80
    'p#dddddpdddddpp|p#ppppppppppppp####pppppppppppppppppppppppp####pppp',  # 81
    '#dddddpppdddppp|#pppppppp####p#######pppppppppppppppppppp#######pp#',  # 82
    '#ddddpppppppppp|pppppppp######pdddd##p####ppppppp####p###dddddd####',  # 83
    '#dddppppppppppp|####ppp##dddddddddddp########pp########ddddddddddd#',  # 84
    '#ddppppppppppp#|######pppddddddddddddpddddd####pddddddppdddddddpdd#',  # 85
    'ddppppppp#####p|ddddd##ppddddddddddddddddddd##ppdddddppppdddddppdd#',  # 86
    'ddpppppp######d|dddddd##ppddddddddddddddddddd#pppdddppppppdddppppd#',  # 87
    'dpp####p#dddddp|dddddpp#pppddddpppdddppdddddp#ppppdpppppppddddddpd#',  # 88
    'dp######pddddpp|pdddppp#ppppddppppppppppdddpp#pppppppppppppddddppp#',  # 89
    'p##dddddppddppp|dddddpp##ppppppppppppppppppppp#pppppppppppppppppp##',  # 90
    '##dddddpdddddpp|pdddpppp#ppppppppppppppppppppp#pppppppppppppppppp##',  # 91
    '#dddddppppppppp|pppppppp#ppppppppppppppppppppp#ppppppppppppppppppp#',  # 92
    'pdddppppppppppp|ppppppppp#ppppppppppppppppppppp#ppppppppppppppppppp',  # 93
    'pddpppppppppppp|ppppppppp#ppppppppppppppppppppp#ppppppppppppppppppp',  # 94
    'ppppppppppppppp|ppppppppp#ppppppppppppppppppppp#ppppppppppppppppppp',  # 95
]


def dither(x, y):
    """The original's shading checker, in its own coordinates u = x - 51: on odd rows every odd u is ink; on even
    rows every fourth pixel, where u % 4 == y % 4."""
    u = x - OX
    if y % 2:
        return INK if u % 2 else FILL
    return INK if u % 4 == y % 4 else FILL


def cell(ch, x, y):
    return {'.': CLEAR, '#': INK, 'p': FILL}[ch] if ch != 'd' else dither(x, y)


def paint():
    orig = Image.open(ORIG).convert('RGBA')
    assert orig.size == (96, 96)
    img = Image.new('RGBA', (W, H), CLEAR)
    assert len(GRID) == H - Y0
    for j, row in enumerate(GRID):
        right, left = row.split('|')
        assert len(right) == W - OX - 96 and len(left) == OX, (j + Y0, len(right), len(left))
        y = Y0 + j
        for i, ch in enumerate(left):
            img.putpixel((i, y), cell(ch, i, y))
        for i, ch in enumerate(right):
            img.putpixel((OX + 96 + i, y), cell(ch, OX + 96 + i, y))
    img.paste(orig, (OX, 0))
    # The only original pixels changed: its two edge notches (u 0..2 and u 95, rows 82..92) were clear so that
    # neighbouring 96 px tiles met in a gap. Inside one wide hedge they let the pink ground show through as
    # thin vertical cracks, so they are closed with outline colour and read as the crease between two bushes.
    for u in (0, 1, 2, 95):
        for y in range(82, 93):
            if img.getpixel((OX + u, y)) == CLEAR:
                img.putpixel((OX + u, y), INK)
    return img


def ascii_view(img):
    """orig cols 84..95 | x 147..161 | x 0..50 | orig cols 0..11, the order they sit in while scrolling."""
    m = {CLEAR: '.', FILL: 'p', INK: '#'}
    seg = lambda y, a, b: ''.join(m[img.getpixel((x, y))] for x in range(a, b))
    for y in range(Y0, H):
        print('%2d %s|%s|%s|%s' % (y, seg(y, 135, 147), seg(y, 147, 162), seg(y, 0, 51), seg(y, 51, 63)))


if __name__ == '__main__':
    out = paint()
    if '--ascii' in sys.argv:
        ascii_view(out)
    else:
        out.save(OUT)
        print('wrote', OUT, out.size)
