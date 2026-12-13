"""Composite house/08 (+ furnishable) with the skinned room sprites at the 08.png layout; writes tools/remake/08/shot.png."""
import json, os, subprocess
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
js = "const m=require('%s/web/phone/world-model.js');console.log(JSON.stringify([m.layoutFor('house/08.png'),m.layoutFor('house/furnishable/08.png'),m.skinFor('08.png')]))" % R
L, LF, skin = json.loads(subprocess.check_output(['node', '-e', js]))
rgb = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
def spr(k):
    im = Image.open(f'{R}/web/phone/img/{k}.png').convert('RGBA')
    if k == 'weather': im = im.crop((0, 0, 11, 11))
    if k == 'switch': im = im.crop((0, 0, 5, 7))
    px = im.load(); m = {rgb(a): rgb(b) for a, b in skin.items()}
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c[:3] in m: px[x, y] = m[c[:3]] + (c[3],)
    return im
out = Image.new('RGBA', (162, 194))
for i, (bg, lay) in enumerate([('house/08.png', L), ('house/furnishable/08.png', LF)]):
    im = Image.open(f'{R}/Tamaweb/resources/img/background/{bg}').convert('RGBA')
    for sx, sy, sw in lay.get('shelves', []):
        for x in range(sx, sx + sw): im.putpixel((x, sy), rgb(skin['39163b'] if '39163b' in skin else '39163b') + (255,)); im.putpixel((x, sy + 1), rgb('5e4297') + (255,))
    for k in ['calendar', 'clock', 'weather', 'thermometer', 'camera', 'router', 'radio', 'switch']:
        im.alpha_composite(spr(k), tuple(lay[k]))
    out.paste(im, (0, i * 98))
out.resize((162 * 6, 194 * 6), Image.NEAREST).save(f'{R}/tools/remake/08/shot.png')
