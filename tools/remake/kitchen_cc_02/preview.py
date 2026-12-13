"""Side-by-side review of kitchen_cc_02: original 96x96 (placed at x 51) above the new 162x96, 5x, on white."""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
HERE = os.path.dirname(os.path.abspath(__file__))
S = 5

orig = Image.open(os.path.join(ROOT, 'tools/widen/originals/kitchen_cc_02.png')).convert('RGBA')
new = Image.open(os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_cc_02.png')).convert('RGBA')
assert new.size == (162, 96), new.size

out = Image.new('RGBA', (162 * S, (96 * 2 + 4) * S), (255, 255, 255, 255))
top = Image.new('RGBA', (162, 96), (60, 60, 60, 255))
top.alpha_composite(Image.new('RGBA', (96, 96), (255, 255, 255, 255)), (51, 0))
top.alpha_composite(orig, (51, 0))
bot = Image.new('RGBA', (162, 96), (255, 255, 255, 255))
bot.alpha_composite(new)
out.alpha_composite(top.resize((162 * S, 96 * S), Image.NEAREST), (0, 0))
out.alpha_composite(bot.resize((162 * S, 96 * S), Image.NEAREST), (0, (96 + 4) * S))
out.save(os.path.join(HERE, '_comp.png'))
bot.crop((0, 0, 60, 96)).resize((60 * 8, 96 * 8), Image.NEAREST).save(os.path.join(HERE, '_left.png'))
bot.crop((130, 0, 162, 96)).resize((32 * 8, 96 * 8), Image.NEAREST).save(os.path.join(HERE, '_right.png'))
print('ok', new.size, new.mode)
