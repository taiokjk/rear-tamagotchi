"""paint_picture_frame.py: widen misc/picture_overlay_01.png (96x96 white photo frame) to 162x96.

The frame is straight edges plus rounded corners, so the 96 art is split at column 48 and the straight
top/bottom/shadow runs are extended by 66 columns; both corners keep their original pixels.
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "Tamaweb", "resources", "img", "misc", "picture_overlay_01.png")
src = Image.open(os.path.join(HERE, "originals", "picture_overlay_01.png")).convert("RGBA")
out = Image.new("RGBA", (162, 96), (0, 0, 0, 0))
out.paste(src.crop((0, 0, 48, 96)), (0, 0))
out.paste(src.crop((48, 0, 96, 96)), (114, 0))
for y in range(96):
    c = src.getpixel((47, y))
    for x in range(48, 114):
        out.putpixel((x, y), c)
out.save(OUT)
