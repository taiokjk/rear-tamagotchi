import sys
from PIL import Image
n=sys.argv[1]; out=sys.argv[2]
im=Image.open(n).convert('RGBA')
bg=Image.new('RGBA',im.size,(255,255,255,255));bg.alpha_composite(im)
bg.convert('RGB').resize((972,576),Image.NEAREST).save(out)
