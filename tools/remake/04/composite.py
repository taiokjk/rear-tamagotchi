"""Preview: house/04 (+ furnishable) with the room objects at their world-model.js positions, 6x."""
import json, subprocess
from PIL import Image

R = 'Tamaweb/resources/img/background/house/'
js = "const M=require('./web/phone/world-model.js');console.log(JSON.stringify([M.layoutFor('%s'),M.skinFor('%s')]))"
FRAMES = {'weather': (11, 11), 'switch': (5, 7)}
out = []
for src in (R + '04.png', R + 'furnishable/04.png'):
    L, skin = json.loads(subprocess.check_output(['node', '-e', js % (src, src)]))
    im = Image.open(src).convert('RGBA')
    sm = {tuple(int(k[i:i + 2], 16) for i in (0, 2, 4)): tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in (skin or {}).items()}
    def skinned(s):
        s = s.copy(); p = s.load()
        for y in range(s.height):
            for x in range(s.width):
                c = p[x, y]
                if c[3] and c[:3] in sm: p[x, y] = sm[c[:3]] + (c[3],)
        return s
    for sx, sy, sw in L.get('shelves', []):
        for x in range(sx, sx + sw):
            im.putpixel((x, sy), (249, 138, 47, 255)); im.putpixel((x, sy + 1), (205, 0, 152, 255))
    for k in ('calendar', 'clock', 'weather', 'thermometer', 'camera', 'router', 'radio', 'switch'):
        s = Image.open('web/phone/img/%s.png' % k).convert('RGBA')
        if k in FRAMES: s = s.crop((0, 0) + FRAMES[k])
        im.alpha_composite(skinned(s), tuple(L[k]))
    out.append(im)
c = Image.new('RGBA', (162, 194), (0, 0, 0, 255))
c.paste(out[0], (0, 0)); c.paste(out[1], (0, 98))
c.resize((162 * 6, 194 * 6), Image.NEAREST).save('tools/remake/04/preview.png')
print('tools/remake/04/preview.png')
