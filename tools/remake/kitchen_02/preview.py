"""Original 96x96 kitchen_02 (placed at x 51) above the remade 162x96 one, both 5x, for review -> _comp.png."""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
orig = Image.open(os.path.join(ROOT, 'tools/widen/originals/kitchen_02.png')).convert('RGBA')
new = Image.open(os.path.join(ROOT, 'Tamaweb/resources/img/background/house/kitchen_02.png')).convert('RGBA')
S = 5
out = Image.new('RGBA', (162 * S, (96 * 2 + 4) * S), (40, 40, 40, 255))
a = Image.new('RGBA', (162, 96), (40, 40, 40, 255))
a.paste(orig, (51, 0))
out.paste(a.resize((162 * S, 96 * S), Image.NEAREST), (0, 0))
out.paste(new.resize((162 * S, 96 * S), Image.NEAREST), (0, (96 + 4) * S))
out.save(os.path.join(os.path.dirname(__file__), '_comp.png'))
print('size', new.size, new.mode)
