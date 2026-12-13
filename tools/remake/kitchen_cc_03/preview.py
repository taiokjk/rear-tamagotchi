"""Side-by-side x5 preview: original 96x96 (placed at x 51 of a blank 162 canvas) above the remade 162x96."""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
ORIG = os.path.join(ROOT, 'tools/widen/originals/kitchen_cc_03.png')
NEW = os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_cc_03.png')
S = 5

o = Image.open(ORIG).convert('RGBA')
n = Image.open(NEW).convert('RGBA')
assert n.size == (162, 96), n.size
sheet = Image.new('RGBA', (162 * S, (96 * 2 + 4) * S), (255, 255, 255, 255))
top = Image.new('RGBA', (162, 96), (40, 40, 40, 255))
top.alpha_composite(o, (51, 0))
bot = Image.new('RGBA', (162, 96), (200, 200, 230, 255))
bot.alpha_composite(n)
sheet.paste(top.resize((162 * S, 96 * S), Image.NEAREST), (0, 0))
sheet.paste(bot.resize((162 * S, 96 * S), Image.NEAREST), (0, (96 + 4) * S))
out = os.path.join(os.path.dirname(__file__), '_comp.png')
sheet.save(out)
print(out, n.size, n.mode)
