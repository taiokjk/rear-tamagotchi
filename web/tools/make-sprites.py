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

# clock face, 13x13
s = Sheet(13, 13)
c = (6, 6)
for y in range(13):
    for x in range(13):
        d = (x - 6) ** 2 + (y - 6) ** 2
        if d <= 36:
            s.px(x, y, W if d <= 25 else K)
for (x, y) in ((6, 1), (6, 11), (1, 6), (11, 6)):
    s.px(x, y, K)
s.save('clock.png')

# calendar page, 17x27: red month band; day and weekday are drawn at runtime
s = Sheet(17, 27)
s.box(0, 0, 17, 27, K, W)
s.rect(1, 1, 15, 7, RED)
s.px(4, 0, GREY)
s.px(12, 0, GREY)
s.save('calendar.png')

# thermometer, 17x24: tube and bulb; mercury and the label plate are drawn at runtime
s = Sheet(17, 24)
s.box(6, 0, 5, 13, K, W)
s.box(4, 11, 9, 6, K, W)
s.rect(7, 1, 3, 11, LGREY)
s.save('thermometer.png')

# picture frame for the weather, 13x13
s = Sheet(13, 13)
s.box(0, 0, 13, 13, K, WOOD)
s.box(1, 1, 11, 11, DWOOD, (150, 200, 235, 255))
s.save('frame.png')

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

# opened envelope front, 48x12: a pocket with a V notch the letter shows through
s = Sheet(48, 12)
for x in range(48):
    top = min(x, 47 - x) // 6
    s.px(x, top, K)
    for y in range(top + 1, 12):
        s.px(x, y, CREAM)
s.rect(0, 11, 48, 1, K)
for y in range(12):
    s.px(0, y, K)
    s.px(47, y, K)
for i in range(6):
    s.px(1 + i, 10 - i, GREY)
    s.px(46 - i, 10 - i, GREY)
s.save('envelope-open.png')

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
    'Y': '101101010010010', 'Z': '111001010100111',
}
ORDER = '0123456789°-ABCDEFGHIJKLMNOPQRSTUVWXYZ'
assert set(ORDER) == set(GLYPHS) and len(ORDER) == len(GLYPHS)
s = Sheet(3 * len(ORDER), 5)
for i, ch in enumerate(ORDER):
    for n, bit in enumerate(GLYPHS[ch]):
        if bit == '1':
            s.px(i * 3 + n % 3, n // 3, W)
s.save('font.png')
print('font order:', ORDER)
