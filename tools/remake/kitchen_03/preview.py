"""Original 96x96 kitchen_03 (placed at x 51) above the new 162x96 art, 5x, over a sky colour so glass shows."""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
S = 5
SKY = (120, 190, 240, 255)
orig = Image.open(os.path.join(ROOT, 'tools/widen/originals/kitchen_03.png')).convert('RGBA')
new = Image.open(os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_03.png')).convert('RGBA')

top = Image.new('RGBA', (162, 96), (40, 40, 40, 255))
top.paste(Image.new('RGBA', (96, 96), SKY), (51, 0))
top.alpha_composite(orig, (51, 0))
bot = Image.new('RGBA', (162, 96), SKY)
bot.alpha_composite(new)
sheet = Image.new('RGBA', (162 * S, 96 * S * 2 + S * 2), (0, 0, 0, 255))
sheet.paste(top.resize((162 * S, 96 * S), Image.NEAREST), (0, 0))
sheet.paste(bot.resize((162 * S, 96 * S), Image.NEAREST), (0, 96 * S + S * 2))
sheet.save(os.path.join(os.path.dirname(__file__), '_comp.png'))
print(new.size, new.mode)
