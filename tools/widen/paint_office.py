"""paint_office.py: widen office_01.png (3 frames of 96x96) to 3 frames of 162x96 (486x96).

Original frame pixels sit at x 51..146 of every frame; the lens-side strip (art x -51..-1) and the right strip
(art x 96..110) are painted here once and pasted into each frame, so only what animates in the original differs.
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT_PATH = os.path.join(ROOT, "Tamaweb", "resources", "img", "background", "house", "office_01.png")
ORIG = Image.open(os.path.join(HERE, "originals", "office_01.png")).convert("RGBA")

OX, FW, H = 51, 162, 96
BAND, BL, BD = (118, 131, 238), (186, 193, 246), (77, 93, 175)
WALL, WALLH, OUT = (213, 237, 255), (234, 246, 255), (46, 34, 47)
FACE, LIP, SHADE = (177, 222, 255), (216, 238, 255), (107, 119, 128)
NAVY, DARK, SCR = (51, 51, 80), (35, 35, 55), (35, 35, 55)
WHITE, RED, REDD = (255, 255, 255), (207, 42, 45), (175, 18, 21)
CYAN, YEL = (95, 190, 216), (255, 220, 115)
TAN, TAND, TANL = (162, 129, 111), (132, 100, 83), (213, 192, 182)
K1, K2 = (53, 52, 52), (45, 9, 9)
PINK, PINKL = (225, 145, 169), (255, 230, 235)
GREY, GREYD = (189, 189, 189), (114, 114, 134)

f0 = ORIG.crop((0, 0, 96, 96))

def build_strip():
    """Returns dict {(artx, y): rgba} for artx in -51..-1 and 96..110."""
    px = {}
    def put(x, y, c):
        if 0 <= y < H and (-51 <= x <= -1 or 96 <= x <= 110):
            px[(x, y)] = c + (255,) if len(c) == 3 else c
    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, c)
    def box(x0, y0, x1, y1, fill, line=OUT):
        rect(x0, y0, x1, y1, line)
        rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, fill)

    # ---- left strip -------------------------------------------------------------------------------
    for x in range(-51, 0):
        for y in range(0, 96):
            if y == 0: c = BAND
            elif y == 1: c = BL
            elif y == 2: c = BD
            elif y < 71: c = WALL
            else: c = f0.getpixel((5, y))[:3]
            put(x, y, c)
    # wall-to-floor shading just above the floor stripes, as in the original column 0
    for x in range(-51, 0):
        put(x, 70, (203, 217, 255)); put(x, 69, WALL)
    # bevelled corner gussets continue the diagonals of the original down to a lavender post
    POST = -13
    for x in range(POST + 3, 0):
        edge = 12 - x
        for y in range(3, edge - 1):
            put(x, y, BAND)
        put(x, edge - 1, BL); put(x, edge, BD)
        low = 61 - x
        if low <= 70:
            put(x, low, BD)
            for y in range(low + 1, 71):
                put(x, y, BAND if (y - low) > 1 else BL)
    for y in range(0, 71):
        put(POST, y, BD); put(POST + 1, y, BAND); put(POST + 2, y, BL if y > 2 else BD)
    for y in range(3, 71):
        put(POST - 1, y, (203, 217, 255))
    # window
    wx0, wx1, wy0, wy1 = -47, -24, 13, 46
    box(wx0, wy0, wx1, wy1, BAND)
    rect(wx0 + 2, wy0 + 2, wx1 - 2, wy1 - 2, OUT)
    rect(wx0 + 3, wy0 + 3, wx1 - 3, wy1 - 3, FACE)
    midx, midy = (wx0 + wx1) // 2, (wy0 + wy1) // 2
    rect(midx, wy0 + 2, midx + 1, wy1 - 2, BAND)
    rect(wx0 + 2, midy, wx1 - 2, midy + 1, BAND)
    for x in range(wx0 + 3, wx1 - 2):
        put(x, wy0 + 3, LIP)
    for (x, y) in [(-44, 17), (-43, 17), (-42, 17), (-43, 16), (-41, 18), (-40, 18), (-44, 18),
                   (-33, 33), (-32, 33), (-31, 33), (-30, 33), (-32, 32), (-31, 32), (-34, 34), (-33, 34), (-32, 34), (-31, 34), (-30, 34), (-29, 34),
                   (-30, 20), (-29, 20), (-28, 20), (-29, 19), (-27, 21), (-28, 21)]:
        put(x, y, WHITE)
    for x in range(-45, -25):
        put(x, wy1 - 3, (122, 158, 190)) if x % 3 else None
    box(wx0 - 2, wy1 + 1, wx1 + 2, wy1 + 3, BL)
    for x in range(wx0 - 1, wx1 + 2):
        put(x, wy1 + 2, BAND); put(x, wy1 + 4, SHADE)
    # low cabinet under the window
    box(-46, 53, -25, 71, FACE)
    rect(-45, 54, -26, 54, LIP)
    for yy in (62,):
        for x in range(-45, -25):
            put(x, yy, OUT)
    for x0, x1 in ((-39, -32),):
        rect(x0, 57, x1, 58, YEL); rect(x0, 66, x1, 67, YEL)
        rect(x0, 59, x1, 59, (237, 167, 47)); rect(x0, 68, x1, 68, (237, 167, 47))
    rect(-45, 70, -26, 70, SHADE)
    # a pot plant on the cabinet (short leaves, different from the original's aloe)
    rect(-23, 40, -23, 40, OUT)
    # wall clock between window and post
    cx, cy = -19, 17
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            d = dx * dx + dy * dy
            if d <= 20: put(cx + dx, cy + dy, WHITE)
            if 12 <= d <= 20 and d > 14: put(cx + dx, cy + dy, OUT)
    for p in [(cx, cy - 1), (cx, cy - 2), (cx + 1, cy), (cx + 2, cy)]:
        put(p[0], p[1], OUT)
    # floor bin beside the post
    bx0, bx1 = -22, -17
    box(bx0, 60, bx1, 71, NAVY)
    for y in range(61, 71, 3):
        put(bx0 + 1, y, DARK); put(bx0 + 1, y + 1, DARK)
    rect(bx0 - 1, 59, bx1 + 1, 59, OUT)
    put(bx0 + 2, 58, WHITE); put(bx0 + 3, 57, WHITE); put(bx0 + 3, 58, WHITE); put(bx0 + 4, 58, GREY)
    # bin shadow on the floor
    for x in range(bx0, bx1 + 3):
        put(x, 72, (203, 217, 255))

    # ---- right strip ------------------------------------------------------------------------------
    R = range(96, 111)
    for x in R:
        for y in range(0, 96):
            if y == 0: c = BAND
            elif y == 1: c = BL
            elif y == 2: c = BD
            elif y < 24: c = WALL
            elif y == 24: c = SHADE
            elif y == 25: c = OUT
            elif y < 29: c = LIP
            elif y < 65: c = FACE
            elif y == 65: c = OUT
            elif y < 69: c = (89, 111, 128)
            elif y == 69: c = LIP
            else: c = FACE
            put(x, y, c)
    # wall calendar
    box(99, 6, 108, 19, WHITE)
    rect(100, 7, 107, 9, RED); rect(100, 10, 107, 10, REDD)
    for yy in (12, 14, 16):
        for xx in (101, 103, 105):
            put(xx, yy, (98, 85, 101)); put(xx + 1, yy, (98, 85, 101))
    put(106, 16, RED); put(105, 16, RED)
    rect(100, 20, 109, 20, SHADE); rect(100, 21, 109, 21, WALL)
    # second monitor continuing the rising dark arm of the original
    for i, y in enumerate(range(44, 29, -1)):
        put(96, y, NAVY)
    box(97, 30, 110, 63, NAVY)
    rect(98, 31, 109, 62, OUT)
    rect(99, 32, 110, 61, SCR)
    for yy, xs in {35: (101, 107), 38: (101, 105), 41: (101, 109), 44: (101, 104), 47: (101, 108), 50: (101, 106), 53: (101, 103)}.items():
        for xx in range(xs[0], xs[1] + 1):
            put(xx, yy, CYAN if (xx + yy) % 5 else (255, 255, 255))
    for xx in range(99, 111):
        put(xx, 33, (62, 53, 70))
    rect(99, 56, 110, 56, (62, 53, 70))
    rect(97, 62, 110, 64, NAVY); rect(97, 64, 110, 64, OUT)
    # desk phone keypad continuing from the original
    rect(96, 71, 103, 71, OUT)
    for y in range(72, 82):
        for x in range(96, 103):
            put(x, y, K1 if (y // 2) % 2 == 0 else (K2 if (x + y) % 2 else K1))
        put(103, y, OUT)
    rect(96, 82, 103, 82, OUT)
    # manila folder continuing the stack at the bottom right
    for x in range(96, 103):
        put(x, 84, OUT); put(x, 85, TANL); put(x, 86, TANL); put(x, 87, TAN); put(x, 88, TAND)
        put(x, 89, OUT); put(x, 90, OUT); put(x, 93, OUT); put(x, 94, TAND); put(x, 95, TAN)
    for y in range(84, 91):
        put(103, y, OUT)
    # mug
    box(105, 84, 109, 91, WHITE)
    rect(106, 85, 108, 85, (79, 35, 29))
    put(110, 86, OUT); put(110, 87, OUT); put(110, 88, OUT)
    rect(106, 92, 109, 92, SHADE)
    return px

def main():
    strip = build_strip()
    sheet = Image.new("RGBA", (FW * 3, H), (0, 0, 0, 0))
    for i in range(3):
        fr = Image.new("RGBA", (FW, H), (0, 0, 0, 0))
        for (ax, y), c in strip.items():
            fr.putpixel((ax + OX, y), c)
        fr.paste(ORIG.crop((i * 96, 0, i * 96 + 96, 96)), (OX, 0))
        sheet.paste(fr, (i * FW, 0))
    sheet.save(OUT_PATH)

if __name__ == "__main__":
    main()
