"""Original 96x96 devil_town_01 (placed at x 51) above the new 162x96 art, 5x nearest neighbour, plus 12x seam crops.

    python3 tools/remake/devil_town_01/preview.py
writes _comp.png (whole picture) and _seams.png (x 35..66 and x 131..161, rows 0..80, the seam marked by a tick).
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
S = 5
orig = Image.open(os.path.join(ROOT, 'tools/widen/originals/devil_town_01.png')).convert('RGBA')
new = Image.open(os.path.join(ROOT, 'Tamaweb/resources/img/background/house/devil_town_01.png')).convert('RGBA')

top = Image.new('RGBA', (162, 96), (40, 40, 40, 255))
top.alpha_composite(orig, (51, 0))
sheet = Image.new('RGBA', (162 * S, 96 * S * 2 + S * 2), (0, 0, 0, 255))
sheet.paste(top.resize((162 * S, 96 * S), Image.NEAREST), (0, 0))
sheet.paste(new.resize((162 * S, 96 * S), Image.NEAREST), (0, 96 * S + S * 2))
sheet.save(os.path.join(HERE, '_comp.png'))

Z = 12
crops = [(35, 67), (131, 162)]
w = sum(b - a for a, b in crops) * Z + Z * 2
seams = Image.new('RGBA', (w, 81 * Z + Z), (0, 0, 0, 255))
d = ImageDraw.Draw(seams)
x = 0
for (a, b), seam in zip(crops, (51, 147)):
    seams.paste(new.crop((a, 0, b, 81)).resize(((b - a) * Z, 81 * Z), Image.NEAREST), (x, 0))
    sx = x + (seam - a) * Z
    d.rectangle((sx, 81 * Z + 2, sx + 1, 81 * Z + Z - 2), fill=(255, 255, 255, 255))
    x += (b - a) * Z + Z * 2
seams.save(os.path.join(HERE, '_seams.png'))
print(new.size, new.mode)
