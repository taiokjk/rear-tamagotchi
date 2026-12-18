"""The README's pictures, second half: see tools/readme-shots.js.

    python3 tools/readme-shots.py icons DIR    made-up app icons for the demo notifications
    python3 tools/readme-shots.py              /tmp/rt-shots -> docs/images (lens mask, GIFs)

Each render is the full 976x596 the app draws. On the phone the two camera lenses and the rounded
corners cover part of it, so they are painted on here, from the same geometry the app is given.
"""
import os
import sys

from PIL import Image, ImageDraw

SRC = "/tmp/rt-shots"
OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "images")
W, H = 976, 596
LENSES = [(145, 143, 133), (141, 444, 134)]
CORNER = 101
BODY = (18, 18, 20)
CLIP_SIZE = (720, 440)


def icons(folder):
    looks = {
        "com.example.chat": ((52, 168, 235), "chat"),
        "com.example.mail": ((234, 88, 70), "mail"),
        "com.example.photos": ((250, 190, 50), "photo"),
        "com.example.music": ((150, 90, 220), "music"),
    }
    for pkg, (colour, kind) in looks.items():
        s = 96
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((4, 4, s - 4, s - 4), 22, fill=colour)
        white = (255, 255, 255, 255)
        if kind == "chat":
            d.rounded_rectangle((22, 26, 74, 60), 12, fill=white)
            d.polygon([(34, 58), (30, 74), (48, 60)], fill=white)
        elif kind == "mail":
            d.rectangle((20, 30, 76, 66), fill=white)
            d.line([(20, 30), (48, 52), (76, 30)], fill=colour, width=5)
        elif kind == "photo":
            d.rectangle((20, 28, 76, 68), fill=white)
            d.polygon([(24, 64), (42, 42), (54, 56), (62, 48), (72, 64)], fill=colour)
            d.ellipse((58, 32, 68, 42), fill=colour)
        else:
            d.ellipse((24, 54, 44, 72), fill=white)
            d.ellipse((54, 48, 74, 66), fill=white)
            d.rectangle((40, 26, 44, 62), fill=white)
            d.rectangle((70, 22, 74, 56), fill=white)
            d.polygon([(40, 26), (74, 20), (74, 30), (40, 36)], fill=white)
        im.save(os.path.join(folder, pkg + ".png"))


def panel_mask():
    """White where the display shows, black under the lenses and outside the rounded corners."""
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, W - 1, H - 1), CORNER, fill=255)
    for cx, cy, r in LENSES:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=0)
    return m


MASK = None


def as_on_phone(im):
    global MASK
    if MASK is None:
        MASK = panel_mask()
    im = im.convert("RGB")
    out = Image.new("RGB", (W, H), BODY)
    out.paste(im, (0, 0), MASK)
    d = ImageDraw.Draw(out)
    for cx, cy, r in LENSES:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(60, 60, 66), width=3)
        d.ellipse((cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55), fill=(8, 8, 12), outline=(40, 40, 48), width=3)
        d.ellipse((cx - r * 0.2, cy - r * 0.2, cx + r * 0.2, cy + r * 0.2), fill=(22, 26, 44))
    return out


def still(name):
    as_on_phone(Image.open(os.path.join(SRC, name + ".png"))).save(os.path.join(OUT, name + ".png"), optimize=True)


def gif(name, folders, every_ms, scale=0.5, hold_last_ms=0, step=1, limit=None):
    shots = []
    for f in folders:
        d = os.path.join(SRC, f)
        shots += [os.path.join(d, n) for n in sorted(os.listdir(d))][:limit:step]
    size = (int(W * scale), int(H * scale))
    frames = [as_on_phone(Image.open(s)).resize(size, Image.NEAREST) for s in shots]
    # One palette for the whole clip, taken from a sheet of sampled frames, so colours do not flicker.
    sample = frames[:: max(1, len(frames) // 8)][:8]
    sheet = Image.new("RGB", (size[0], size[1] * len(sample)))
    for i, f in enumerate(sample):
        sheet.paste(f, (0, i * size[1]))
    palette = sheet.quantize(colors=128, method=Image.MEDIANCUT, dither=Image.NONE)
    frames = [f.quantize(palette=palette, dither=Image.NONE) for f in frames]
    durations = [every_ms] * len(frames)
    if hold_last_ms:
        durations[-1] = hold_last_ms
    path = os.path.join(OUT, name + ".gif")
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True, disposal=1)
    print(name + ".gif", len(frames), "frames", os.path.getsize(path) // 1024, "KB")


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in ["room", "letter", "carousel", "menu", "light-off", "night"]:
        if os.path.exists(os.path.join(SRC, name + ".png")):
            still(name)
    gif("room", ["room-life"], 110)
    gif("notification", ["notice", "notice-b", "notice-c"], 110, hold_last_ms=2500)
    # The walk to the carousel is over by frame 80; the rest is the pet idling.
    gif("carried", ["carry"], 220, step=2, limit=84, hold_last_ms=2500)


def clips_3d():
    """The phone-model clips (tools/readme-3d.js): frames as they were captured, one palette each."""
    os.makedirs(OUT, exist_ok=True)
    src = "/tmp/rt-3d"
    for name in sorted(os.listdir(src)):
        d = os.path.join(src, name)
        # Captured at twice the size; scaling down smooths the model's edges.
        frames = [Image.open(os.path.join(d, n)).convert("RGB").resize(CLIP_SIZE, Image.LANCZOS) for n in sorted(os.listdir(d))]
        sample = frames[:: max(1, len(frames) // 12)][:12]
        sheet = Image.new("RGB", (frames[0].width, frames[0].height * len(sample)))
        for i, f in enumerate(sample):
            sheet.paste(f, (0, i * f.height))
        palette = sheet.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.NONE)
        # Dithered: these frames hold a photo and soft shading, which band badly without it.
        frames = [f.quantize(palette=palette, dither=Image.FLOYDSTEINBERG) for f in frames]
        path = os.path.join(OUT, "phone-" + name + ".gif")
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=[83] * (len(frames) - 1) + [1500], loop=0, optimize=True, disposal=1)
        print(os.path.basename(path), len(frames), "frames", os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "3d":
        clips_3d()
    elif len(sys.argv) > 2 and sys.argv[1] == "icons":
        icons(sys.argv[2])
    else:
        main()
