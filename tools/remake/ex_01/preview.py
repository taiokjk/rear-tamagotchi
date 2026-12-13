"""Composite house/NAME (+ furnishable) with the skinned room sprites at its layout; writes tools/remake/ex_01/shot.png.
    python3 tools/remake/ex_01/preview.py [ex_01.png]"""
import json, os, subprocess, sys
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
N = sys.argv[1] if len(sys.argv) > 1 else 'ex_01.png'
js = "const m=require('%s/web/phone/world-model.js');console.log(JSON.stringify([m.layoutFor('house/%s'),m.layoutFor('house/furnishable/%s'),m.skinFor('%s')]))" % (R, N, N, N)
L, LF, skin = json.loads(subprocess.check_output(['node', '-e', js]))
skin = skin or {}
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
sky = (150, 200, 240, 255)
out = Image.new('RGBA', (162, 194))
for i, (bg, lay) in enumerate([(f'house/{N}', L), (f'house/furnishable/{N}', LF)]):
    im = Image.new('RGBA', (162, 96), sky)
    im.alpha_composite(Image.open(f'{R}/Tamaweb/resources/img/background/{bg}').convert('RGBA'))
    for sx, sy, sw in lay.get('shelves', []):
        for x in range(sx, sx + sw): im.putpixel((x, sy), rgb(skin.get('7a4a24', '7a4a24')) + (255,)); im.putpixel((x, sy + 1), rgb(skin.get('b0773c', 'b0773c')) + (255,))
    for k in ['calendar', 'clock', 'weather', 'thermometer', 'camera', 'router', 'radio', 'switch']:
        im.alpha_composite(spr(k), tuple(lay[k]))
    for y in range(96): im.putpixel((50, y), (255, 0, 0, 255))
    out.paste(im, (0, i * 98))
out.resize((162 * 6, 194 * 6), Image.NEAREST).save(f'{R}/tools/remake/ex_01/shot.png')
