"""paint_home_a.py [stem ...] [--furnishable]: widen the home-a group of house backgrounds (162x96).

Original at x 51..146 untouched; x 0..50 and 147..161 painted here with colours of the original only.
"""
import sys

from home_a_lib import H, OLD_X, RX, W, CLEAR, Room, plane, persp_window


def frame_picture(r, x0, y0, w, h, edge, bevel, mat, art_a, art_b, shadow=None):
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            e = min(x - x0, x0 + w - 1 - x, y - y0, y0 + h - 1 - y)
            r.put(x, y, edge if e == 0 else bevel if e == 1 else mat)
    for x in range(x0 + 2, x0 + w - 2):
        h1 = y0 + h - 7 + abs(x - (x0 + 3)) // 2
        h2 = y0 + h - 5 + abs(x - (x0 + w - 4)) // 2
        for y in range(y0 + 2, y0 + h - 2):
            if y >= h2:
                r.put(x, y, art_b)
            elif y >= h1:
                r.put(x, y, art_a)
    if shadow:
        for y in range(y0 + 1, y0 + h + 1):
            r.put(x0 + w, y, shadow)
        for x in range(x0 + 1, x0 + w + 1):
            r.put(x, y0 + h, shadow)


def wall_shelf(r, x0, x1, y, edge, bevel, shadow, bracket=True):
    for x in range(x0, x1 + 1):
        r.put(x, y, edge)
        r.put(x, y + 1, bevel)
        r.put(x, y + 2, edge)
        r.put(x, y + 3, shadow)
    if bracket:
        for bx in (x0 + 5, x1 - 5):
            if bx >= RX or bx < OLD_X:
                r.put(bx, y + 3, edge)
                r.put(bx, y + 4, edge)


def side_table(r, x0, top_y, legs_to, edge, top_c, apron, shadow, floor_shadow):
    for x in range(x0, W):
        r.put(x, top_y, edge)
        r.put(x, top_y + 1, top_c)
        r.put(x, top_y + 2, edge)
        r.put(x, top_y + 3, apron)
        r.put(x, top_y + 4, edge)
    for y in range(top_y, top_y + 5):
        r.put(x0, y, edge)
    for lx in (x0 + 2, W - 4):
        for y in range(top_y + 5, legs_to):
            r.put(lx, y, edge)
            r.put(lx + 1, y, top_c)
            r.put(lx + 2, y, edge)
    for x in range(x0 + 1, W):
        r.put(x, top_y + 5, shadow)
    for x in range(x0 + 1, W):
        r.put(x, legs_to, floor_shadow)


# ------------------------------------------------------------------------------------------------ 03
def paint_03(furn):
    r = Room("03", furn)
    pix = r.o
    wall = pix(95, 3)
    side = pix(0, 5)
    out, gray = pix(8, 20), pix(0, 18)
    bevel = pix(12, 38)
    floor = pix(95, 60)
    rug_w, rug_s = pix(95, 85), pix(95, 95)
    sofa_hi, sofa_sh = pix(12, 40), pix(12, 49)
    cream, cream_hi = pix(12, 53), pix(12, 54)
    dark_shade = pix(60, 63)
    apple_cols = {}

    # --- left strip: side wall, completing the window (perspective: top/bottom edges drop to the left)
    out_c, gray_c, white = out, gray, (255, 255, 255, 255)

    def window(xl, xr, dtop):
        for xo in range(xl, xr + 1):
            x = xo + OLD_X
            t = round(17.4 - 0.57 * xo) + dtop
            b = t + 18
            for y in range(t, b + 1):
                ky_t, ky_b, kx = y - t, b - y, xo - xl
                if ky_t in (0, 3) or ky_b in (0, 3) or (xo == xl or xo == xl + 2):
                    c = out_c
                elif ky_t in (1, 2) or ky_b in (1, 2) or xo == xl + 1:
                    c = gray_c
                else:
                    c = CLEAR
                    if (xo * 3 + y * 2) % 17 in (0, 1) and (y - t) % 5 != 0:
                        c = white
                r.put(x, y, c)

    r.fill_left(lambda x, y: side)
    window(-16, -1, 0)
    window(-50, -35, 0)

    # frame sill shadow row below window like the rest of the room does not draw one: none

    # baseboard: floor/side-wall line y = 70 - x_o (x_o < 0 -> below), then floor, then rug edge y = 82 - x_o
    for xo in range(-OLD_X, 0):
        x = xo + OLD_X
        y_floor = 70 - xo
        y_rug = 82 - xo
        for y in range(H):
            if y < y_floor:
                continue
            if y == y_floor:
                c = out
            elif y < y_rug:
                c = floor
            elif y == y_rug:
                c = out
            elif y <= y_rug + 5:
                c = rug_w
            else:
                c = rug_s
            r.put(x, y, c)

    # --- right strip: apple wallpaper, skirting, rug edge, picture, shelf, table
    sprite = {}
    def grab(x0, y0, x1, y1):
        return [(x - x0, y - y0, pix(x, y)) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    apple_a = grab(80, 0, 92, 12)
    apple_b = grab(36, 12, 49, 27)
    r.rect(RX, 0, W - 1, 56, wall)
    def place(spr, ox, oy, minrow=0, maxrow=56):
        for dx, dy, c in spr:
            if minrow <= oy + dy <= maxrow:
                if sum(abs(c[i] - wall[i]) for i in range(3)) > 4:
                    r.put(ox + dx + OLD_X, oy + dy, c)
    place(apple_b, 97, 17)
    place(apple_a, 106, 2)
    place(apple_a, 100, 34, maxrow=56)
    for x in range(RX, W):
        r.put(x, 57, out)
        for y in range(58, H):
            r.put(x, y, floor)
    for x in range(RX, W):
        xo = x - OLD_X
        y0 = xo - 13
        if 0 <= y0 < H:
            r.put(x, y0, out)
        for y in range(y0 + 1, H):
            r.put(x, y, rug_w if y <= y0 + 5 else rug_s)
    frame_picture(r, 149, 7, 12, 15, out, bevel, cream_hi, rug_s, floor, dark_shade)
    wall_shelf(r, RX, W - 1, 44, out, bevel, dark_shade)
    side_table(r, 147, 62, 73, out, cream, floor, dark_shade, dark_shade)
    return r.save()



# ------------------------------------------------------------------------------------------------ 04
def paint_04(furn):
    r = Room("04", furn)
    o = r.o
    from home_a_lib import persp_window
    vp = (77, -7)
    lilac_top, tan = o(0, 3), o(0, 20)
    mag, org, shad = o(0, 11), o(0, 12), o(0, 71)
    peach, board = o(0, 72), o(0, 76)
    glint = (255, 255, 255, 50)
    wall = o(95, 3 + 10)
    pl = lambda yref, xo: round(plane(vp, 0, yref, xo))

    # ---- left strip: side wall (tan, lilac above the trim), skirting on the perspective diagonal, boarded floor
    for x in range(OLD_X):
        xo = x - OLD_X
        trim = pl(11, xo)
        skirt = pl(68, xo)
        for y in range(H):
            if y < trim:
                c = lilac_top
            elif y == trim or y == trim + 2:
                c = mag
            elif y == trim + 1:
                c = org
            elif y < skirt:
                c = tan
            elif y == skirt or y == skirt + 2:
                c = mag
            elif y == skirt + 1:
                c = org
            elif y == skirt + 3:
                c = shad
            else:
                c = board if (y in (76, 82, 89)) else peach
            r.put(x, y, c)
    persp_window(r, vp, -44, -20, 20, 50, (mag, org), org, CLEAR, glint)
    for x in range(-44 + OLD_X, -20 + OLD_X + 1):
        xo = x - OLD_X
        r.put(x, round(plane(vp, -20, 50, xo)) + 1, shad)
    # ---- right strip
    # back wall, the wallpaper repeats every 48 columns
    for x in range(RX, W):
        xo = x - OLD_X
        for y in range(0, 56):
            r.put(x, y, o(14 + (xo - 14) % 48, y) if y < 8 else o(14 + (xo - 96) % 14, y))
    # bookcase: symmetric about xo = 93, the original shows its left half; frame/backing continued, new books
    book_cols = [o(90, 29), o(87, 32), o(88, 36), o(95, 33), o(86, 47), o(92, 46), o(89, 44)]
    backing = o(85, 29)
    for xo in range(96, 106):
        mx = 186 - xo
        for y in range(25, 66):
            src = o(mx, y)
            if src == backing or src in (o(84, 41),):
                pass
            r.put(xo + OLD_X, y, src)
    # clear the mirrored books (any colour used by the books) back to the backing colour, then paint new ones
    for xo in range(96, 106):
        for y in range(29, 37):
            if r.get(xo + OLD_X, y) not in (backing, o(83, 29), o(82, 29)) and 29 <= y <= 36 and xo < 101:
                r.put(xo + OLD_X, y, backing)
        for y in range(41, 50):
            if xo < 101:
                r.put(xo + OLD_X, y, backing)
    for (xo0, w, hgt, y1, c) in ((95, 2, 7, 36, book_cols[1]), (97, 2, 8, 36, book_cols[4]), (99, 2, 6, 36, book_cols[6]),
                                 (95, 3, 9, 49, book_cols[3]), (98, 2, 7, 49, book_cols[0])):
        for xo in range(xo0, xo0 + w):
            for k in range(hgt):
                r.put(xo + OLD_X, y1 - k, c)
    # plain wall beyond the bookcase, with two flowers copied from the wallpaper (different heights)
    wl = o(95, 3 + 14)
    for xo in range(106, 111):
        for y in range(25, 56):
            r.put(xo + OLD_X, y, wl)
    for (fx, fy) in ((108, 13), (109, 33)):
        for dy in range(7):
            for dx in range(7):
                c = o(31 + dx, 12 + dy)
                if c != wl:
                    r.put(fx + dx + OLD_X - 3, fy + dy, c)
    # floor and skirting beyond the bookcase
    for xo in range(106, 111):
        x = xo + OLD_X
        for y in range(56, 69):
            r.put(x, y, o(95, y) if y >= 56 else wall)
    for x in range(RX, W):
        for y in range(56, 62):
            if x - OLD_X >= 106 or y >= 66:
                r.put(x, y, o(70, y))
    # rug: edge row 69/70 as in the original, continues to the right with its inner oval
    for x in range(RX, W):
        xo = x - OLD_X
        for y in range(66, H):
            if x - OLD_X >= 106 or y >= 66:
                c = o(70, y)
                if y >= 85 + (xo - 83) ** 2 // 100 and y >= 86:
                    c = o(75, 90)
                r.put(x, y, c)
    return r.save()


# ------------------------------------------------------------------------------------------------ 05
def paint_05(furn):
    r = Room("05", furn)
    o = r.o
    from home_a_lib import persp_window
    vp = (77, -7)
    navy, navy_hi = o(0, 30), o(12, 0 + 1) if False else o(13, 0)
    blue, line, line2 = o(95, 20), o(95, 22), o(95, 2)
    top_violet = o(0, 0)
    sofa_edge = o(80, 41)
    grad = [o(20, y) for y in range(0, 12)]
    floor_y = lambda y: o(95, y)
    circ = o(70, 40)
    pale, deep = (156, 112, 255, 255), (79, 35, 255, 255)
    mid = (142, 72, 225, 255) if (142, 72, 225, 255) in r.pal else (97, 36, 255, 255)

    # ---- left strip: navy side wall under the same bright violet top, floor/side-wall line y = 70 - xo
    for x in range(OLD_X):
        xo = x - OLD_X
        edge = round(12 - 0.42 * xo) if xo < 8 else 8
        for y in range(H):
            yf = 70 - xo
            if y < edge:
                c = top_violet if y < 8 else o(0, y) if False else grad[min(11, y // 1)] if False else top_violet
            elif y < yf:
                c = navy
            elif y == yf:
                c = o(0, 70)
            else:
                c = floor_y(y)
            r.put(x, y, c)
    # a framed picture (the blue disc and the violet gradient) on the dark side wall, on the wall plane
    persp_window(r, vp, -34, -14, 30, 58, (deep, mid), pale, CLEAR)
    for xo in range(-34, -13):
        xx = xo + OLD_X
        t = round(plane(vp, -14, 30, xo)); b = round(plane(vp, -14, 58, xo))
        for y in range(t + 3, b - 2):
            kx = min(xo + 34, -14 - xo)
            if kx > 2:
                u = (y - t - 3) / max(1, (b - t - 6))
                r.put(xx, y, grad[min(11, int(u * 11))])
            r.put(xx, b + 1, navy)
    # floor outline of the oval rug (same outline colour as the original) peeks in at the bottom left
    for xo in range(-12, 0):
        for y in range(90, 96):
            pass

    # ---- right strip
    for x in range(RX, W):
        xo = x - OLD_X
        for y in range(0, 57):
            r.put(x, y, blue)
    # ledge lines and the perspective grid, same cadence (every 6 columns, one row per column) as the original
    for x in range(RX, W):
        xo = x - OLD_X
        r.put(x, 22, line2)
        r.put(x, 26, line2)
        for k in range(0, 5):
            pass
        for base in range(60, 200, 6):
            d = xo - base
            if 0 <= d <= 3:
                r.put(x, 23 + d, line2)
    # the big disc continues to its right edge (centre x 80, radius ~24 from the visible arc)
    for xo in range(96, 108):
        x = xo + OLD_X
        for y in range(27, 57):
            if (xo - 80) ** 2 + (y - 52) ** 2 <= 25 ** 2 + 6:
                r.put(x, y, circ)
    # wall base and floor
    for x in range(RX, W):
        for y in range(56, H):
            r.put(x, y, floor_y(y))
    # hanging lamp from the ceiling
    lx = 105 + OLD_X
    for y in range(0, 12):
        r.put(lx, y, navy)
    for k, w in enumerate((1, 2, 3, 4, 5, 6)):
        for dx in range(-w, w + 1):
            c = navy if abs(dx) == w or k == 5 else (pale if dx < 0 else mid)
            r.put(lx + dx, 12 + k, c)
    r.put(lx, 18, o(66, 70)) if False else None
    for dx in (-2, -1, 0, 1, 2):
        r.put(lx + dx, 18, (255, 255, 255, 255) if False else pale)
    # side table (low, same navy/violet as the sofa feet) and wall shelf
    for x in range(147, W):
        r.put(x, 62, navy); r.put(x, 63, pale); r.put(x, 64, navy); r.put(x, 65, mid); r.put(x, 66, navy)
    for lx2 in (149, 157):
        for y in range(67, 74):
            r.put(lx2, y, navy); r.put(lx2 + 1, y, mid); r.put(lx2 + 2, y, navy)
    for x in range(147, W):
        r.put(x, 67, deep)
    for x in range(RX, W):
        r.put(x, 44, navy); r.put(x, 45, pale); r.put(x, 46, navy); r.put(x, 47, deep)
    return r.save()


# ------------------------------------------------------------------------------------------------ 06
def paint_06(furn):
    r = Room("06", furn)
    o = r.o
    from collections import Counter, defaultdict
    vp = (77, -7)
    cream, lav = o(0, 0), o(0, 20)
    f_out, f_in, f_dk = (81, 92, 245, 255), (230, 255, 255, 255), o(0, 4)
    floor_c, rug, rug_sh, skirt = o(0, 75), o(60, 90), o(56, 94), o(95, 66)
    shadow = o(56, 62) if False else (196, 188, 170, 255)
    glint = (255, 255, 255, 50)
    # stripes: colour by k = x - y, measured from the wall (most frequent colour per diagonal)
    votes = defaultdict(Counter)
    for y in range(11, 38):
        for x in range(14, 60):
            votes[x - y][o(x, y)] += 1
    for y in range(11, 32):
        for x in range(60, 84):
            votes[x - y][o(x, y)] += 1
    seq = {k: c.most_common(1)[0][0] for k, c in votes.items()}
    ks = sorted(seq)
    # beyond the measured range the stripe sequence runs on: repeat it with a period of 63 diagonals
    def stripe(k):
        if k in seq:
            return seq[k]
        return seq[ks[0] + (k - ks[0]) % (ks[-1] - ks[0] + 1)]

    # ---- left strip: side wall, ceiling line, skirting, floor
    for x in range(OLD_X):
        xo = x - OLD_X
        top = round(4 - 0.25 * xo)
        yf = 70 - xo
        for y in range(H):
            if y < top:
                c = cream
            elif y == top:
                c = o(0, 4)
            elif y < yf:
                c = lav
            elif y == yf:
                c = o(0, 70)
            else:
                c = floor_c
            r.put(x, y, c)
    persp_window(r, vp, -44, -22, 14, 46, (f_out, f_in), (150, 170, 255, 255), CLEAR, glint)
    for xo in range(-44, -21):
        r.put(xo + OLD_X, round(plane(vp, -22, 46, xo)) + 1, o(0, 62) if False else (162, 170, 255, 255))
    # blue rug corner shows at the bottom left, the original's rug runs on a floor level of 90 at x=0
    for x in range(OLD_X):
        xo = x - OLD_X
        y0 = round(91 + 0.0 * xo)
    # ---- right strip
    wall_end = 57 if furn else 66
    for xo in range(96, 111):
        x = xo + OLD_X
        for y in range(0, wall_end):
            r.put(x, y, stripe(xo - y))
    if not furn:
        # the dresser (xo 84..97) ends two columns in: its right edge is mirrored about its centre
        for xo in (96, 97):
            for y in range(31, 66):
                r.put(xo + OLD_X, y, o(181 - xo, y))
        for xo in range(98, 111):
            for y in range(31, 66):
                r.put(xo + OLD_X, y, stripe(xo - y))
    for x in range(RX, W):
        r.put(x, wall_end, o(95, 57) if furn else skirt)
        for y in range(wall_end + 1, H):
            r.put(x, y, (245, 241, 230, 255))
    # rug diamond continues to a right corner at about (98.6, 88)
    for xo in range(96, 111):
        x = xo + OLD_X
        for y in range(76, H):
            upper = 72 + 2.2 * (y - 76) if y <= 88 else None
            lower = 93 + (91 - y) * 2
            edge = min(upper if upper is not None else 999, lower)
            if xo <= edge:
                r.put(x, y, rug)
            elif y > 88 and xo <= edge + 1:
                r.put(x, y, rug_sh)
    # shelves right of the dresser at the height of its top, with wall brackets; the radio and router stand on them
    for (sy, x0) in ((18, RX + 2), (30, RX + 2)):
        for x in range(x0, W):
            r.put(x, sy, f_out)
            r.put(x, sy + 1, f_in)
            r.put(x, sy + 2, f_out)
            r.put(x, sy + 3, shadow)
        for bx in (x0 + 3, W - 4):
            r.put(bx, sy + 3, f_out)
            r.put(bx, sy + 4, f_out)
            r.put(bx, sy + 5, f_out)
    return r.save()


# ------------------------------------------------------------------------------------------------ 07
def paint_07(furn):
    r = Room("07", furn)
    o = r.o
    import random
    rnd = random.Random(7)
    vp = (133, -65)
    dark, edge, wall = o(0, 1), o(0, 8), o(0, 20)
    fr_dark, fr_mid, fr_lt = o(11, 20), o(12, 20), o(13, 20)
    base_a, base_b = o(6, 62), o(8, 63)
    floor_m, floor_p, floor_q = o(14, 66), o(14, 74), o(12, 72)
    leaves = [o(14, 28), o(15, 28), o(16, 25), o(22, 40)]
    leaves = [(23, 110, 19, 255), (45, 152, 72, 255), (3, 80, 30, 255), (79, 46, 3, 255)]
    PAN = CLEAR

    for x in range(OLD_X):
        xo = x - OLD_X
        slope = 0.55 if xo > -20 else 0.3
        top = round(8 - 0.55 * xo) if xo > -20 else round(8 + 0.55 * 20 + 0.3 * (-xo - 20))
        diag = 68 - xo
        for y in range(H):
            if y < top:
                c = dark
            elif y == top:
                c = edge
            elif y < diag:
                c = wall
            elif y == diag:
                c = o(6, 62)
            elif y < diag + 5:
                c = o(8, 63)
            elif y == diag + 5:
                c = o(10, 64)
            elif y <= 73:
                c = floor_m
            else:
                c = floor_p
            r.put(x, y, c)
    # side-wall window: frame + transparent panes, a bush leaning in from outside
    xl, xr = -44, -18
    persp_window(r, vp, xl, xr, 22, 54, (fr_mid, fr_lt), fr_dark, PAN)
    for xo in range(xl, xr + 1):
        t = round(plane(vp, xr, 22, xo))
        b = round(plane(vp, xr, 54, xo))
        for y in range(t + 3, b - 2):
            if r.get(xo + OLD_X, y) == CLEAR:
                depth = (y - (b - 22)) + rnd.randint(-3, 3) + (xo - xr) // 6
                if depth > 0 and rnd.random() < 0.8:
                    r.put(xo + OLD_X, y, leaves[rnd.choice((0, 0, 1, 2, 2, 3 if rnd.random() < 0.2 else 2))])
        r.put(xo + OLD_X, b + 1, o(10, 64))

    # ---- right strip
    tile = lambda xo, a, n: a + (xo - a) % n
    if furn:
        for xo in range(96, 111):
            for y in range(0, 61):
                r.put(xo + OLD_X, y, o(tile(xo, 70, 26), y))
        sill_y = 61
    else:
        # foliage above the bookcase, then a second bookcase compartment (frame cols copied from the left frame)
        for xo in range(96, 111):
            for y in range(0, 14):
                r.put(xo + OLD_X, y, o(tile(xo, 68, 28), y))
        for xo in range(96, 111):
            for y in range(14, 67):
                if xo <= 99:
                    c = o(79 + (xo - 96), y)
                else:
                    c = o(88, y)
                r.put(xo + OLD_X, y, c)
        books = [o(86, 35), o(87, 36), o(88, 34), o(92, 33), o(85, 38), o(85, 40), o(92, 37), o(91, 34)]
        shelf = o(88, 42)
        x0 = 101
        for (w, hgt, c) in ((2, 8, books[0]), (3, 9, books[2]), (2, 7, books[4]), (2, 8, books[5]), (3, 9, books[3]), (1, 6, books[6])):
            for xo in range(x0, min(x0 + w, 111)):
                for k in range(hgt):
                    r.put(xo + OLD_X, 41 - k, c)
            x0 += w
        sill_y = 67
    # floor continues; the oval rug (inner ellipse + dark ring) runs on to its right end
    ring, inner_c = o(14, 70), o(14, 76)
    floor_c = o(95, 67)
    for y in range(61 if furn else 67, H):
        for xo in range(96, 111):
            x = xo + OLD_X
            if y < 67:
                c = o(95, y)
            else:
                e_in = ((xo - 100) / 75.0) ** 2 + ((y - 81.5) / 10.2) ** 2
                e_out = ((xo - 100) / 84.0) ** 2 + ((y - 81.5) / 14.5) ** 2
                if e_in <= 1:
                    c = o(66 + (xo - 66) % 20, min(max(y, 72), 91))
                elif e_out <= 1:
                    c = o(95, 68)
                else:
                    c = floor_c
            r.put(x, y, c)
    return r.save()


# ------------------------------------------------------------------------------------------------ 08
def paint_08(furn):
    r = Room("08", furn)
    o = r.o
    a_c, b_c = (62, 23, 55, 255), (53, 20, 48, 255)
    blue, web = (47, 54, 122, 255), (80, 66, 154, 255)
    pink, base_c = (210, 67, 147, 255), (57, 22, 59, 255)
    dot = (97, 58, 129, 255)
    w_out, w_mid, w_hi = (29, 34, 86, 255), (45, 52, 115, 255), (67, 72, 119, 255)
    w_sill, w_sill2 = (18, 22, 52, 255), (82, 86, 123, 255)

    def stripe(xo, y):
        return b_c if (xo - y + 1) % 8 < 3 else a_c

    def floor(xo, y):
        return o(80 + (xo - 80) % 8, 53 + (y - 53) % 8)

    # ---- left strip
    for x in range(OLD_X):
        xo = x - OLD_X
        for y in range(0, 48):
            r.put(x, y, stripe(xo, y))
        r.put(x, 48, base_c)
        for y in range(49, H):
            r.put(x, y, floor(xo, y))
    # bushes along the left edge: the clipped bush of the original continues, same knit texture, new silhouette
    def bush(xo, y, reach):
        return o(xo % 9, y % 12 if y >= 0 else 0)
    for xo in range(-17, 0):
        x = xo + OLD_X
        for y in range(0, 20):
            if -xo <= 17 - max(0, (y - 8)) * 1.5:
                r.put(x, y, bush(xo, y, 17))
        for y in range(38, 63):
            if -xo <= 12 - abs(y - 50) * 0.5:
                r.put(x, y, bush(xo, y, 12))
    for xo in range(-14, 0):
        x = xo + OLD_X
        for y in range(84, 96):
            if -xo <= 14 - (95 - y) * 0.6:
                r.put(x, y, bush(xo, y, 14))
    # a small back-wall window (same frame colours and glass as the original's, one pane taller)
    for xo, in ((x,) for x in range(-38, -18)):
        pass
    x0, x1, y0, y1 = -39, -22, 6, 30
    xm = (x0 + x1) // 2
    for xo in range(x0, x1 + 1):
        x = xo + OLD_X
        for y in range(y0, y1 + 1):
            kx, ky = min(xo - x0, x1 - xo), min(y - y0, y1 - y)
            if kx == 0 or ky == 0:
                c = w_out
            elif kx <= 1 or ky <= 1:
                c = w_mid
            elif xo == xm or xo == xm + 1:
                c = w_hi if xo == xm else w_out
            elif y in (y0 + 12, y0 + 13):
                c = w_hi if y == y0 + 12 else w_out
            else:
                c = CLEAR
            r.put(x, y, c)
    for xo in range(x0 - 1, x1 + 2):
        r.put(xo + OLD_X, y1 + 1, w_sill)
        r.put(xo + OLD_X, y1 + 2, w_sill if xo in (x0 - 1, x1 + 1) else w_sill2)

    # ---- right strip
    for xo in range(96, 111):
        x = xo + OLD_X
        for y in range(0, 48):
            r.put(x, y, stripe(xo, y))
        r.put(x, 48, base_c)
        for y in range(49, H):
            r.put(x, y, floor(xo, y))
    # the original's right edge shows a bush mass (pink + dark knit) in the top right and a flower bush in the corner
    for xo in range(96, 107):
        x = xo + OLD_X
        for y in range(0, 24):
            if o(88 + (xo - 96) % 8, y) != stripe(88 + (xo - 96) % 8, y) or xo < 100:
                r.put(x, y, o(86 + (xo - 96) % 9, y))
    # rug: edge falls one row per two columns, dotted fill every 8 columns on alternating rows
    for xo in range(96, 111):
        x = xo + OLD_X
        top = 74 + (xo - 90) // 2
        for y in range(top, H):
            c = pink
            if (y - 60) % 4 == 0 and (xo + 4 * ((y - 60) // 4 % 2)) % 8 == 0:
                c = dot
            r.put(x, y, c)
    # corner bush (original at x 82..95, y 77..95 is clipped): carry the knit texture across with a vertical-period shift
    for xo in range(96, 111):
        x = xo + OLD_X
        for y in range(77, H):
            src = o(82 + (xo - 82) % 14, y)
            if src not in (pink, dot) and (xo - 96) < 15 - (y - 77) // 2 + 3:
                r.put(x, y, src)
    return r.save()


# ------------------------------------------------------------------------------------------------ c_01
def paint_c01(furn):
    r = Room("c_01", furn)
    o = r.o
    glass = {(157, 137, 138, 255), (157, 152, 138, 255), (145, 129, 133, 255), (185, 160, 85, 255), (171, 121, 142, 255),
             (126, 122, 110, 255), (172, 151, 80, 255), (148, 128, 68, 255), (159, 112, 137, 255), (159, 112, 137, 255)}
    brick, brick_d = (205, 104, 61, 255), (164, 83, 49, 255)
    P = 11
    # ---- left strip: the brick wall runs on; its texture repeats every 11 columns with a 4-row drop per repeat so
    # the diagonal courses stay continuous, window-glass tint replaced by plain brick
    for x in range(OLD_X):
        xo = x - OLD_X
        t = (-xo + P - 1) // P
        sx = xo % P
        for y in range(H):
            c = o(sx, y)
            if c in glass and (t % 2 == 1 or y > 57):
                c = brick if (sx + y) % 5 else brick_d
            r.put(x, y, c)
    # ---- right strip: sky with clouds, the rainbow river keeps flowing down-right, ground line carries on
    sky, cl_w, cl_a, cl_d = o(70, 20), o(66, 0), o(60, 11) if False else (176, 237, 243, 255), (158, 227, 235, 255)
    cl_w = (229, 255, 255, 255)
    def cloud(cx, cy, rx, ry):
        for xo in range(cx - rx, cx + rx + 1):
            for y in range(cy - ry, cy + ry + 1):
                e = ((xo - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if e <= 1:
                    r.put(xo + OLD_X, y, cl_w if y < cy + ry * 0.45 else cl_a)
                if 1 < e <= 1.18 and y > cy:
                    r.put(xo + OLD_X, y, cl_a)
    for xo in range(96, 111):
        for y in range(0, 57):
            r.put(xo + OLD_X, y, sky)
    cloud(106, 6, 12, 3)
    cloud(101, 33, 8, 2)
    cloud(110, 45, 7, 3)
    for xo in range(96, 111):
        x = xo + OLD_X
        k = xo - 95
        r.put(x, 57, o(95, 57))
        for y in range(58, H):
            yy = round(y - 0.6 * k)
            if yy < 59:
                yy = 59 + (58 - yy) % 8
            r.put(x, y, o(95 - (k % 3), yy))
    return r.save()


# ------------------------------------------------------------------------------------------------ 10 (and ex_01*)
def line_room_10(stem, furn=False):
    r = Room(stem, furn)
    o = r.o
    K, Wt = (0, 0, 0, 255), (255, 255, 255, 255)
    r.fill_left(lambda x, y: Wt)
    r.fill_right(lambda x, y: Wt)
    # left: the side wall's baseboard diagonal (x + y = 70 in original coordinates) runs on down-left
    for xo in range(-OLD_X, 1):
        y = 70 - xo
        r.put(xo + OLD_X, y, K)
        if y + 1 < H:
            r.put(xo + OLD_X + 1, y + 1, K) if False else None
    # the door-frame bands (rows 8 and 11 at x=0) keep rising to the right, so to the left they fall away
    for xo in range(-26, 1):
        for c in (8, 11):
            y = c - xo
            if 0 <= y < H:
                r.put(xo + OLD_X, y, K)
    # right: the back-wall/floor lines run to the room's right corner at x = 98 and close with the hatch, like the
    # left corner at x = 13; the side wall beyond has its own baseboard on the mirrored diagonal
    cx = 98
    for xo in range(96, 111):
        if xo < cx:
            r.put(xo + OLD_X, 55, K)
            r.put(xo + OLD_X, 57, K)
        else:
            r.put(xo + OLD_X, 57 + (xo - cx) + 1, K)
    for y in range(0, 58):
        r.put(cx + OLD_X, y, K)
    # window in the left side wall on the perspective plane of the door (lines converge on the vanishing point)
    from home_a_lib import persp_window
    persp_window(r, (77, -40), -44, -22, 12, 44, (K, Wt), K, Wt)
    # picture frame on the right back wall, between the corner hatch and the new corner
    r.box(OLD_X + 101, 14, OLD_X + 108, 30, K, Wt) if False else None
    return r.save()


def paint_10(furn):
    return line_room_10("10", furn)


# ------------------------------------------------------------------------------------------------ ex_01 / ex_01_fs
def paint_ex(stem, furn):
    """Window rooms: the side wall carries on to the left (its floor diagonal keeps falling at 45 deg); the right is the
    reflection of the left wall so the curtain/window sits between two matching walls."""
    r = Room(stem, furn)
    o = r.o
    floor = o(0, 95)
    edge = (249, 160, 144, 255)
    yb = 95
    while yb > 0 and o(0, yb) == floor:
        yb -= 1
    yb += 1
    def wall(xs):
        xo = abs(xs) % 24
        xo = xo if xo < 12 else 23 - xo
        return xo
    for x in range(OLD_X):
        xo = x - OLD_X
        yd = yb - xo
        for y in range(H):
            if y > yd:
                c = floor
            elif y == yd:
                c = edge
            else:
                c = o(wall(xo), y) if o(wall(xo), y)[3] else o(0, y)
                if c == edge and y > 60:
                    c = o(0, y)
            r.put(x, y, c)
    for xo in range(96, 96 + 15):
        k = xo - 96
        for y in range(H):
            sx = 12 - 1 - k if k < 12 else k - 12
            c = o(sx, y)
            if y >= yb - 2 and y > 0:
                yd = yb + (k + 1)
                c = floor if y > yd else (edge if y == yd else o(sx, min(y, yb - 3)))
            r.put(xo + OLD_X, y, c)
    return r.save()

ROOMS = {"03": paint_03, "04": paint_04, "05": paint_05, "06": paint_06, "07": paint_07, "08": paint_08, "c_01": paint_c01, "10": paint_10, "ex_01": lambda f: paint_ex("ex_01", f), "ex_01_fs": lambda f: paint_ex("ex_01_fs", f)}

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for stem in args:
        for furn in ([True] if "--furnishable" in sys.argv else [False]):
            print(ROOMS[stem](furn))
