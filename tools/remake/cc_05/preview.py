"""Composite house/cc_05 (+furnishable) with the world-model layout and skinned sprites, 6x, for review."""
import json
import os
import subprocess
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
JS = ("const M=require('./web/phone/world-model.js');const o={};"
      "for(const v of ['','furnishable/']){const s='resources/img/background/house/'+v+'cc_05.png';o[v]={L:M.layoutFor(s),S:M.skinFor(s)};}"
      "console.log(JSON.stringify(o));")
data = json.loads(subprocess.check_output(['node', '-e', JS], cwd=ROOT))


def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def sprite(kind, skin):
    im = Image.open(os.path.join(ROOT, 'web/phone/img', kind + '.png')).convert('RGBA')
    if kind == 'weather':
        im = im.crop((0, 0, 11, 11))
    if kind == 'switch':
        im = im.crop((0, 0, 5, 7))
    m = {hx(k): hx(v) for k, v in (skin or {}).items()}
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[:3] in m:
                px[x, y] = m[p[:3]] + (p[3],)
    return im


for v, tag in (('', 'n'), ('furnishable/', 'f')):
    bg = Image.new('RGBA', (162, 96), (255, 255, 255, 255))
    bg.alpha_composite(Image.open(os.path.join(ROOT, 'Tamaweb/resources/img/background/house', v + 'cc_05.png')).convert('RGBA'))
    L, S = data[v]['L'], data[v]['S']
    for x, y, w in L.get('shelves', []):
        for i in range(w):
            bg.putpixel((x + i, y), hx(S['7a4a24']) + (255,))
            bg.putpixel((x + i, y + 1), hx(S['351c14'] if False else '351c14') + (255,))
    for k in ('calendar', 'clock', 'weather', 'thermometer', 'camera', 'router', 'radio', 'switch', 'table'):
        if k in L:
            s = sprite(k, S)
            bg.alpha_composite(s, tuple(L[k]))
    bg.resize((162 * 6, 96 * 6), Image.NEAREST).save(os.path.join(os.path.dirname(__file__), '_comp_%s.png' % tag))
print(json.dumps(data['']['L']))
