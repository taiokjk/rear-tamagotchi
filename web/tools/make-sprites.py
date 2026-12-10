"""Regenerates web/phone/img/*.png, the pixel sprites for the pet's room (native pixel size,
drawn at 1x by the game's canvas). Dynamic parts (hands, digits, LEDs, fill) are drawn at runtime
by room.js on top of these bases. Run: python3 web/tools/make-sprites.py"""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), '..', 'phone', 'img')
os.makedirs(OUT, exist_ok=True)

K = (58, 42, 62, 255)       # outline
W = (255, 255, 255, 255)
CREAM = (244, 233, 208, 255)
RED = (216, 67, 75, 255)
BLUE = (58, 120, 200, 255)
GREY = (154, 160, 170, 255)
LGREY = (208, 212, 218, 255)
DGREY = (92, 96, 110, 255)
WOOD = (176, 119, 60, 255)
DWOOD = (122, 74, 36, 255)
GREEN = (76, 174, 90, 255)
YEL = (242, 200, 75, 255)
T = (0, 0, 0, 0)


class Sheet:
    def __init__(self, w, h):
        self.im = Image.new('RGBA', (w, h), T)

    def px(self, x, y, c):
        if 0 <= x < self.im.width and 0 <= y < self.im.height:
            self.im.putpixel((x, y), c)

    def rect(self, x, y, w, h, c):
        for j in range(h):
            for i in range(w):
                self.px(x + i, y + j, c)

    def box(self, x, y, w, h, line, fill=None):
        if fill:
            self.rect(x, y, w, h, fill)
        for i in range(w):
            self.px(x + i, y, line)
            self.px(x + i, y + h - 1, line)
        for j in range(h):
            self.px(x, y + j, line)
            self.px(x + w - 1, y + j, line)

    def save(self, name):
        self.im.save(os.path.join(OUT, name))


def shelf(s, y):
    s.rect(0, y, s.im.width, 2, WOOD)
    s.rect(0, y + 2, s.im.width, 1, DWOOD)


# camera on its shelf, 18x13
s = Sheet(18, 13)
s.box(2, 1, 14, 9, K, DGREY)
s.rect(3, 2, 12, 2, GREY)
s.rect(4, 0, 4, 2, K)
s.rect(12, 2, 2, 1, YEL)
s.box(6, 4, 6, 6, K, LGREY)
s.box(7, 5, 4, 4, K, BLUE)
s.px(8, 6, W)
s.px(3, 3, RED)
shelf(s, 10)
s.save('camera.png')

# digital desk/wall clock, 22x18: body and an empty LCD; time and battery are drawn at runtime
NAVY = (0, 65, 112, 255)
BODY = (120, 126, 140, 255)
LCD = (190, 214, 170, 255)
s = Sheet(22, 18)
s.rect(0, 0, 22, 18, NAVY)
for (x, y) in ((0, 0), (21, 0), (0, 17), (21, 17)):
    s.px(x, y, T)
s.rect(1, 1, 20, 16, BODY)
s.rect(2, 2, 18, 14, LCD)
s.rect(1, 1, 20, 1, (154, 160, 170, 255))
s.save('clock.png')

# bedside table, 22x13: slab top, one drawer, two legs (blue-room palette of Tamaweb's nightstand)
TOP = (55, 131, 209, 255)
BLU = (0, 104, 199, 255)
DRK = (0, 83, 153, 255)
s = Sheet(22, 13)
s.rect(0, 0, 22, 4, NAVY)
s.rect(1, 1, 20, 2, TOP)
s.rect(1, 2, 20, 1, BLU)
s.rect(0, 3, 22, 7, NAVY)
s.rect(1, 4, 20, 5, BLU)
s.rect(1, 8, 20, 1, DRK)
s.rect(9, 5, 4, 2, DRK)
s.rect(10, 5, 2, 1, (0, 43, 74, 255))
for lx in (2, 17):
    s.rect(lx, 10, 3, 3, NAVY)
    s.rect(lx + 1, 10, 1, 2, BLU)
s.save('table.png')

# calendar page, 16x26: red month band; day and weekday are drawn at runtime
s = Sheet(16, 26)
s.box(0, 0, 16, 26, K, W)
s.rect(1, 1, 14, 7, RED)
s.px(4, 0, GREY)
s.px(11, 0, GREY)
s.save('calendar.png')

# thermometer, 13x7: a dark plate; the temperature (3x5 font, tinted by how warm it is) is drawn at runtime
s = Sheet(13, 7)
s.box(0, 0, 13, 7, K, (47, 51, 66, 255))
s.save('thermometer.png')

# light switch, 2 frames of 5x7: rocker up (light on), rocker down with a pilot LED (light off)
s = Sheet(10, 7)
for f in range(2):
    s.box(f * 5, 0, 5, 7, K, CREAM)
    s.rect(f * 5 + 1, 1, 3, 5, LGREY)
s.rect(1, 1, 3, 2, W)
s.rect(1, 3, 3, 1, GREY)
s.rect(6, 4, 3, 2, W)
s.rect(6, 3, 3, 1, GREY)
s.px(7, 1, YEL)
s.save('switch.png')

# router, 16x12
s = Sheet(16, 12)
s.rect(2, 0, 1, 5, K)
s.rect(13, 0, 1, 5, K)
s.box(0, 5, 16, 7, K, LGREY)
s.rect(1, 6, 14, 1, W)
s.save('router.png')

# radio, 16x16
s = Sheet(16, 16)
s.rect(12, 0, 1, 5, K)
s.px(11, 4, K)
s.box(0, 4, 16, 12, K, WOOD)
s.box(2, 6, 12, 6, K, (30, 52, 40, 255))
s.rect(2, 13, 12, 1, DWOOD)
for x in (4, 7, 10):
    s.px(x, 14, K)
s.save('radio.png')

# weather picture, 7 frames of 11x11: clear, cloudy, fog, rain, snow, storm, unknown
FR = 11
s = Sheet(FR * 7, FR)
SKY = (150, 200, 235, 255)
for f in range(7):
    s.rect(f * FR, 0, FR, FR, SKY)


def cloud(f, y):
    ox = f * FR
    s.rect(ox + 2, y + 2, 7, 2, W)
    s.rect(ox + 3, y + 1, 4, 1, W)
    s.rect(ox + 6, y + 1, 2, 1, W)


ox = 0 * FR
s.rect(ox + 3, 3, 5, 5, YEL)
s.rect(ox + 4, 2, 3, 7, YEL)
s.rect(ox + 2, 4, 7, 3, YEL)
for (x, y) in ((5, 0), (5, 10), (0, 5), (10, 5)):
    s.px(ox + x, y, YEL)
cloud(1, 3)
s.rect(1 * FR + 5, 2, 3, 1, GREY)
for y in (3, 5, 7):
    s.rect(2 * FR + 1, y, 9, 1, LGREY)
s.rect(2 * FR + 3, 4, 5, 1, W)
cloud(3, 1)
for (x, y) in ((3, 6), (6, 6), (4, 8), (7, 8)):
    s.px(3 * FR + x, y, BLUE)
cloud(4, 1)
for (x, y) in ((3, 6), (6, 6), (4, 8), (7, 8)):
    s.px(4 * FR + x, y, W)
cloud(5, 1)
for (x, y) in ((6, 5), (5, 6), (6, 6), (5, 7), (6, 7), (4, 8), (5, 8)):
    s.px(5 * FR + x, y, YEL)
ox = 6 * FR
s.rect(ox + 4, 2, 3, 1, K)
s.px(ox + 6, 3, K)
s.px(ox + 5, 4, K)
s.px(ox + 5, 5, K)
s.px(ox + 5, 8, K)
s.save('weather.png')

# envelope, 22x16: the app's icon (8x8) is composited into the stamp frame at (13, 3) at runtime
s = Sheet(22, 16)
s.box(0, 1, 22, 15, K, CREAM)
for i in range(7):
    s.px(1 + i, 14 - i, GREY)
    s.px(20 - i, 14 - i, GREY)
for y in (4, 6, 8):
    s.rect(3, y, 7, 1, GREY)
s.box(12, 2, 9, 9, K, W)
s.save('envelope.png')

# carousel slot, 20x20: a brass porthole ring with a dark glass centre
s = Sheet(20, 20)
cx = cy = 9.5
for y in range(20):
    for x in range(20):
        d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
        if d <= 9.8:
            s.px(x, y, K if d > 8.8 else (YEL if d > 7.2 else (DWOOD if d > 6.4 else (55, 62, 80, 255))))
s.save('slot.png')

# 1x1 white, scaled up by the game for the lightning flash
s = Sheet(1, 1)
s.px(0, 0, W)
s.save('flash.png')

# 3x5 font, one row: 0-9 ° - A-Z
GLYPHS = {
    '0': '111101101101111', '1': '010110010010111', '2': '111001111100111', '3': '111001111001111',
    '4': '101101111001001', '5': '111100111001111', '6': '111100111101111', '7': '111001010010010',
    '8': '111101111101111', '9': '111101111001111', '°': '111101111000000', '-': '000000111000000',
    'A': '010101111101101', 'B': '110101110101110', 'C': '011100100100011', 'D': '110101101101110',
    'E': '111100110100111', 'F': '111100110100100', 'G': '011100101101011', 'H': '101101111101101',
    'I': '111010010010111', 'J': '001001001101010', 'K': '101101110101101', 'L': '100100100100111',
    'M': '101111111101101', 'N': '110101101101101', 'O': '010101101101010', 'P': '110101110100100',
    'Q': '010101101110011', 'R': '110101110101101', 'S': '011100010001110', 'T': '111010010010010',
    'U': '101101101101111', 'V': '101101101101010', 'W': '101101111111101', 'X': '101101010101101',
    'Y': '101101010010010', 'Z': '111001010100111', '%': '101001010100101',
}
ORDER = '0123456789°-ABCDEFGHIJKLMNOPQRSTUVWXYZ%'
assert set(ORDER) == set(GLYPHS) and len(ORDER) == len(GLYPHS)
s = Sheet(3 * len(ORDER), 5)
for i, ch in enumerate(ORDER):
    for n, bit in enumerate(GLYPHS[ch]):
        if bit == '1':
            s.px(i * 3 + n % 3, n // 3, W)
s.save('font.png')
print('font order:', ORDER)
