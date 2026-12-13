"""Composite house/05 (+ furnishable) with the room sprites at the 05.png layout; writes tools/remake/05/shot.png."""
import json, os, subprocess
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
js = "const m=require('%s/web/phone/world-model.js');console.log(JSON.stringify([m.layoutFor('house/05.png'),m.layoutFor('house/furnishable/05.png'),m.skinFor('05.png')]))" % R
L, LF, skin = json.loads(subprocess.check_output(['node', '-e', js]))
def spr(k):
    im = Image.open(f'{R}/web/phone/img/{k}.png').convert('RGBA')
    if k == 'weather': im = im.crop((0, 0, 11, 11))
    if k == 'switch': im = im.crop((0, 0, 5, 7))
    px = im.load(); m = {tuple(int(a[i:i+2], 16) for i in (0, 2, 4)): tuple(int(b[i:i+2], 16) for i in (0, 2, 4)) for a, b in skin.items()}
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c[:3] in m: px[x, y] = m[c[:3]] + (c[3],)
    return im
out = Image.new('RGBA', (162, 194))
for i, (bg, lay) in enumerate([('house/05.png', L), ('house/furnishable/05.png', LF)]):
    im = Image.open(f'{R}/Tamaweb/resources/img/background/{bg}').convert('RGBA')
    for sx, sy, sw in lay.get('shelves', []):
        for x in range(sx, sx + sw): im.putpixel((x, sy), (0x3b, 0, 0x8e, 255)); im.putpixel((x, sy + 1), (0x8e, 0x48, 0xe1, 255))
    for k in ['calendar', 'clock', 'weather', 'thermometer', 'camera', 'router', 'radio', 'switch']:
        s = spr(k); im.alpha_composite(s, tuple(lay[k]))
    out.paste(im, (0, i * 98))
out.resize((162 * 6, 194 * 6), Image.NEAREST).save(f'{R}/tools/remake/05/shot.png')
