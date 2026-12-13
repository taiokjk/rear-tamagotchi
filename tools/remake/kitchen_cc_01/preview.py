"""Original 96x96 (placed at its x 51 slot) above the new 162x96 kitchen_cc_01, 5x, on grey so the
transparent mural reads. Writes tools/remake/kitchen_cc_01/_comp.png.
    python3 tools/remake/kitchen_cc_01/preview.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
S = 5
orig = Image.open(os.path.join(ROOT, 'tools/widen/originals/kitchen_cc_01.png')).convert('RGBA')
new = Image.open(os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_cc_01.png')).convert('RGBA')

out = Image.new('RGBA', (162 * S, (96 * 2 + 4) * S), (40, 40, 40, 255))
top = Image.new('RGBA', (162, 96), (90, 90, 90, 255))
top.alpha_composite(orig, (51, 0))
bot = Image.new('RGBA', (162, 96), (90, 90, 90, 255))
bot.alpha_composite(new)
out.alpha_composite(top.resize((162 * S, 96 * S), Image.NEAREST), (0, 0))
out.alpha_composite(bot.resize((162 * S, 96 * S), Image.NEAREST), (0, 100 * S))
out.save(os.path.join(os.path.dirname(__file__), '_comp.png'))
print(new.size, new.mode)
