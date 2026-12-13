"""Composite house/10 (+ furnishable) with the room sprites at the 10.png layout; writes tools/remake/10/shot.png."""
import json, os, subprocess
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
js = "const m=require('%s/web/phone/world-model.js');console.log(JSON.stringify([m.layoutFor('house/10.png'),m.layoutFor('house/furnishable/10.png'),m.skinFor('10.png')]))" % R
L, LF, skin = json.loads(subprocess.check_output(['node', '-e', js]))
def spr(k):
    im = Image.open(f'{R}/web/phone/img/{k}.png').convert('RGBA')
    if k == 'weather': im = im.crop((0, 0, 11, 11))
    if k == 'switch': im = im.crop((0, 0, 5, 7))
    return im
out = Image.new('RGBA', (162, 194))
for i, (bg, lay) in enumerate([('house/10.png', L), ('house/furnishable/10.png', LF)]):
    im = Image.open(f'{R}/Tamaweb/resources/img/background/{bg}').convert('RGBA')
    for sx, sy, sw in lay.get('shelves', []):
        for x in range(sx, sx + sw): im.putpixel((x, sy), (0, 0, 0, 255)); im.putpixel((x, sy + 1), (255, 255, 255, 255))
    for k in ['calendar', 'clock', 'weather', 'thermometer', 'camera', 'router', 'radio', 'switch']:
        s = spr(k); im.alpha_composite(s, tuple(lay[k]))
    # in-game filter: grayscale(1) brightness(1.2) contrast(2.5)
    g = im.convert('L').point(lambda v: max(0, min(255, round((min(255, v * 1.2) - 128) * 2.5 + 128))))
    out.paste(g.convert('RGBA'), (0, i * 98))
out.resize((162 * 6, 194 * 6), Image.NEAREST).save(f'{R}/tools/remake/10/shot.png')
