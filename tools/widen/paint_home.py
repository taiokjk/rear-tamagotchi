"""paint_home.py <name> [--furnishable]: widen a Tamaweb house background from 96x96 to 162x96.

The original sits untouched at x 51..146. Columns 0..50 (lens side) and 147..161 are painted here, pixel by
pixel, with colours sampled from the original only.

Geometry read off the original (art px, original coordinates):
  * the door in the left (side) wall is a plane whose lines run to a vanishing point at about (72, -1): the
    top frame drops one row every 4 columns, the baseboard band drops one row per column;
  * the back wall meets the floor at rows 56 (light) and 57 (dark);
  * the rug starts at row 75 with a highlight on row 76.
"""
import os
import sys

from PIL import Image

from palette import extract_palette

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BG = os.path.join(ROOT, "Tamaweb", "resources", "img", "background", "house")

OLD_X = 51
W, H = 162, 96
VP = (OLD_X + 72, -1)  # vanishing point of the side wall, in art coordinates


def plane(y_ref, x_ref, x):
    """Row of a side-wall line at column x, given that it passes (x_ref, y_ref)."""
    return VP[1] + (y_ref - VP[1]) * (VP[0] - x) / (VP[0] - x_ref)


def paint(name, furnishable=False):
    stem = name[:-4] if name.endswith(".png") else name
    src = os.path.join(HERE, "originals", ("furnishable-" if furnishable else "") + stem + ".png")
    orig = Image.open(src).convert("RGBA")
    pal = set(extract_palette(orig))
    pix = lambda x, y: orig.getpixel((x, y))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.paste(orig, (OLD_X, 0))

    # Named colours, all sampled from the original.
    wall = pix(95, 3)
    out = pix(6, 40)
    bevel = pix(7, 40)
    face = pix(2, 40)
    shadow = pix(5, 66)
    line_light, line_dark = pix(95, 56), pix(95, 57)
    win_light, win_low, win_shadow = pix(85, 7), pix(85, 27), pix(85, 29)
    rug_edge, rug_hi, rug_fill = pix(95, 75), pix(95, 76), pix(95, 77)
    glint, shade = (255, 255, 255, 100), (0, 0, 0, 20)
    CLEAR = (0, 0, 0, 0)
    pot = [(160, 103, 85, 255), (135, 74, 52, 255), (109, 59, 41, 255)]
    leaf = [(155, 161, 58, 255), (129, 139, 17, 255)]
    sun = (255, 211, 0, 255)
    has_plant = all(c in pal for c in pot + leaf)
    has_sun = sun in pal

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H and (x < OLD_X or x >= OLD_X + 96):
            img.putpixel((x, y), c)

    # ---- fill both strips with the room's wall
    for y in range(H):
        for x in list(range(0, OLD_X)) + list(range(OLD_X + 96, W)):
            put(x, y, wall)

    # ---- left strip: side wall -------------------------------------------------------------------------
    # Baseboard band along the floor line, continuing the original's diagonal (a, bevel, bevel, a, shadow).
    for y in range(62, H):
        x0 = 118 - y
        for dx, c in enumerate((out, bevel, bevel, out, shadow)):
            put(x0 + dx, y, c)

    # Door: top frame (out, bevel, out) drops one row every 4 columns; near edge strip at x 40..42.
    door_l = 40
    for x in range(door_l, OLD_X):
        xo = x - OLD_X
        top = 17 - (xo + 1) // 4
        bottom = 118 - x  # row of the baseboard's first dark pixel
        for dy, c in enumerate((out, bevel, out)):
            put(x, top + dy, c)
        for y in range(top + 3, bottom):
            if x == door_l or x == door_l + 2:
                c = out
            elif x == door_l + 1:
                c = bevel
            else:
                c = face
            put(x, y, c)
    # Door handle plate, which the original cuts at its left edge (column 51, rows 43..47).
    for y in range(43, 48):
        for x in range(46, 51):
            inner = 44 <= y <= 46 and 47 <= x <= 49
            put(x, y, win_low if inner else out)

    # Second window in the side wall, drawn on the same perspective plane (transparent panes show the sky).
    xl, xr = 4, 26
    top_ref, bot_ref = 28, 56
    xm = (xl + xr) // 2
    for x in range(xl, xr + 1):
        t = round(plane(top_ref, xr, x))
        b = round(plane(bot_ref, xr, x))
        mid = (t + b) // 2
        for y in range(t, b + 1):
            kx = min(x - xl, xr - x)
            ky_top, ky_bot = y - t, b - y
            if ky_bot <= 2:
                c = (out, win_low, out)[ky_bot]
            elif ky_top <= 2:
                c = (out, win_light, out)[ky_top]
            elif kx <= 2:
                c = (out, win_light, out)[kx]
            elif x == xm or y == mid:
                c = out
            else:
                c = CLEAR
                if y == t + 3 or y == mid + 1:
                    c = shade
                elif (x + y) % 11 in (0, 1) and (y - t) % 4 != 0:
                    c = glint
            put(x, y, c)
        put(xr + 1, t + 1, win_shadow) if False else None
        put(x, b + 1, win_shadow)
    for y in range(round(plane(top_ref, xr, xr)) + 1, round(plane(bot_ref, xr, xr)) + 2):
        put(xr + 1, y, win_shadow)

    # Wall shelf between the window and the door, with a small plant (or books when the palette has no plant).
    sx0, sx1 = 30, 37
    for x in range(sx0, sx1 + 1):
        y = round(plane(45, 34, x))
        put(x, y, out)
        put(x, y + 1, bevel)
        put(x, y + 2, out)
        put(x + 1, y + 3, shadow) if x == sx1 else None
        if x in (sx0 + 1, sx1 - 1):
            put(x, y + 3, out)
            put(x, y + 4, out)
    base = lambda x: round(plane(45, 34, x)) - 1
    if has_plant:
        for x in range(32, 36):
            for k in range(3):
                put(x, base(x) - k, pot[k] if x != 32 else pot[min(k + 1, 2)] if k == 0 else pot[k])
        # cactus: body 3 wide, 6 tall, one arm
        for x in range(32, 35):
            for k in range(3, 9):
                put(x, base(x) - k, leaf[0] if x == 32 else leaf[1])
        put(35, base(35) - 6, leaf[1])
        put(35, base(35) - 7, leaf[1])
        put(35, base(35) - 8, leaf[0])
        put(33, base(33) - 9, leaf[0])
    else:
        for i, (x0, w, hgt, c) in enumerate(((31, 3, 5, win_low), (34, 2, 6, bevel), (36, 2, 4, win_light))):
            for x in range(x0, x0 + w):
                for k in range(hgt):
                    edge = x == x0 or x == x0 + w - 1 or k == hgt - 1
                    put(x, base(x) - k, out if edge else c)

    # ---- right strip -----------------------------------------------------------------------------------
    rx0 = OLD_X + 96
    for x in range(rx0, W):
        put(x, 56, line_light)
        put(x, 57, line_dark)
    # Rug continues, ends in a slanted edge like its left end.
    for y in range(75, H):
        edge = 154 + (y - 75) * 7 // 20
        for x in range(rx0, W):
            if y == 75:
                c = rug_edge if x < 154 else wall
            elif y == 76:
                c = rug_hi if x < 154 else wall
            elif x < edge:
                c = rug_fill
            elif x == edge:
                c = rug_hi
            elif x <= edge + 1:
                c = rug_edge
            else:
                c = wall
            put(x, y, c)

    # Wall shelf for the radio (the radio sprite is drawn at x 146, y 28..43, see web/phone/world-model.js).
    for x in range(rx0, W):
        put(x, 44, out)
        put(x, 45, bevel)
        put(x, 46, out)
        put(x, 47, shadow)
    for y in (47, 48):
        for x in (152, 153):
            put(x, y, out)

    # Small table for the router (sprite drawn at x 146, y 50..61): top, apron, two legs, floor shadow.
    tx = 147
    for x in range(tx, W):
        put(x, 62, out)
        put(x, 63, win_light)
        put(x, 64, out)
        put(x, 65, win_low)
        put(x, 66, out)
    for y in range(62, 67):
        put(tx, y, out)
    for x in range(tx + 1, W):
        put(x, 67, shadow)
    for lx in (tx + 2, 157):
        for y in range(67, 73):
            put(lx, y, out)
            put(lx + 1, y, bevel)
            put(lx + 2, y, out)
    for x in range(tx + 1, W):
        put(x, 73, shade if x not in (tx + 2, tx + 3, tx + 4, 157, 158, 159) else shadow)

    # Picture frame on the back wall.
    fx0, fy0, fw, fh = 148, 8, 12, 15
    for y in range(fy0, fy0 + fh):
        for x in range(fx0, fx0 + fw):
            e = min(x - fx0, fx0 + fw - 1 - x, y - fy0, fy0 + fh - 1 - y)
            if e == 0:
                c = out
            elif e == 1:
                c = bevel
            else:
                c = rug_hi
            put(x, y, c)
    for x in range(fx0 + 2, fx0 + fw - 2):
        for y in range(fy0 + 2, fy0 + fh - 2):
            put(x, y, rug_hi)
    # picture: two hills and a sun/cloud
    for x in range(fx0 + 2, fx0 + fw - 2):
        hill1 = fy0 + 8 + abs(x - (fx0 + 4)) // 2
        hill2 = fy0 + 10 + abs(x - (fx0 + 8)) // 2
        for y in range(fy0 + 2, fy0 + fh - 2):
            if y >= hill2:
                put(x, y, win_low)
            elif y >= hill1:
                put(x, y, bevel)
    if has_sun:
        put(fx0 + 8, fy0 + 3, sun)
        put(fx0 + 9, fy0 + 3, sun)
        put(fx0 + 8, fy0 + 4, sun)
        put(fx0 + 9, fy0 + 4, sun)
    else:
        for x in (fx0 + 7, fx0 + 8, fx0 + 9):
            put(x, fy0 + 3, win_light)
        put(fx0 + 8, fy0 + 4, win_light)
    put(fx0 + fw, fy0 + 1, shadow)
    for y in range(fy0 + 1, fy0 + fh + 1):
        put(fx0 + fw, y, shadow)
    for x in range(fx0 + 1, fx0 + fw + 1):
        put(x, fy0 + fh, shadow)

    dst = os.path.join(BG, "furnishable" if furnishable else "", stem + ".png")
    img.save(dst)
    return dst


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    print(paint(args[0] if args else "02.png", "--furnishable" in sys.argv))
