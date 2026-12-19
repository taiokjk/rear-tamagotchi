#!/usr/bin/env python3
"""Builds web/phone/PixelVi.ttf: the Vietnamese letters Tamaweb's PixelColeco lacks.

PixelColeco is a pixel font on a 200-unit grid: letters are 5 px wide in a 6 px advance, small
letters 6 px high, capitals 7, and its own accents (a-acute, a-circumflex, ...) sit in rows 8-9.
Each missing letter is its base letter's pixels, read from PixelColeco itself, plus marks drawn
here in the same manner. The font is used beside PixelColeco through a unicode-range, so it holds
nothing PixelColeco already has.

Usage: python3 web/tools/make-vi-font.py   (needs fontTools; Pillow for the contact sheet)
Writes web/phone/PixelVi.ttf, web/phone/i18n/glyphs.js and /tmp/pixelvi-sheet.png.
"""
import json
import unicodedata
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
BASE_FONT = ROOT / "Tamaweb/resources/font/PixelColeco.otf"
OUT_FONT = ROOT / "web/phone/PixelVi.ttf"
OUT_GLYPHS = ROOT / "web/phone/i18n/glyphs.js"
SHEET = Path("/tmp/pixelvi-sheet.png")

PX = 200
ADVANCE = 1200
# PixelColeco's own ascent is 2000 (row 9). A tone over a circumflex needs rows 10-11.
ASCENT = 2400
DESCENT = 400
ROW_MIN, ROW_MAX = -2, 11

# Marks, top row first, columns 0-4. MARK_ROW is the row of each one's bottom line.
MARK_ROW = 8
SINGLE = {
    "acute": ["..##.", ".#..."],
    "grave": [".##..", "...#."],
    "tilde": [".#.#.", "#.#.."],
    "hook": [".##..", "...#.", "..#.."],
}
CIRCUMFLEX = ["..#..", ".#.#."]
BREVE = ["#...#", ".###."]
# Over a circumflex the acute and grave continue one of its arms and the hook grows from its
# peak, so that the three stay apart in four rows.
OVER_CIRCUMFLEX = {
    "acute": ["....#", "...#."],
    "grave": ["#....", ".#..."],
    "tilde": [".#.#.", "#.#.."],
    "hook": [".##..", "...#."],
}
OVER_BREVE = {
    "acute": ["...#.", "..#.."],
    "grave": [".#...", "..#.."],
    "tilde": [".#.#.", "#.#.."],
    "hook": ["..##.", "...#."],
}
TONES = {"\u0301": "acute", "\u0300": "grave", "\u0309": "hook", "\u0303": "tilde", "\u0323": "dot"}

D_SMALL_STROKE = [".###..", ".#..#.", "###.#.", ".#..#.", ".#..#.", ".###.."]


def vietnamese_letters():
    out = []
    for base in "aăâeêioôơuưy":
        for tone in ["", *TONES]:
            lower = unicodedata.normalize("NFC", base + tone)
            out += [lower, lower.upper()]
    return out + ["đ", "Đ"]


class Base:
    def __init__(self, path):
        self.font = TTFont(path)
        self.cmap = self.font.getBestCmap()
        self.glyphs = self.font.getGlyphSet()

    def has(self, ch):
        return ord(ch) in self.cmap

    def pixels(self, ch):
        """The glyph's lit cells as {(col, row)}, sampling each cell's centre."""
        pen = DecomposingRecordingPen(self.glyphs)
        self.glyphs[self.cmap[ord(ch)]].draw(pen)
        contours, current = [], []
        for op, args in pen.value:
            if op == "moveTo":
                current = [args[0]]
            elif op == "lineTo":
                current.append(args[0])
            elif op in ("qCurveTo", "curveTo"):
                current.extend(args)
            else:
                contours.append(current)
                current = []

        def inside(x, y):
            winding = 0
            for pts in contours:
                for i, (x1, y1) in enumerate(pts):
                    x2, y2 = pts[(i + 1) % len(pts)]
                    if (y1 <= y) != (y2 <= y) and x1 + (y - y1) / (y2 - y1) * (x2 - x1) > x:
                        winding += 1 if y2 > y1 else -1
            return winding != 0

        return {
            (c, r)
            for r in range(ROW_MIN, ROW_MAX + 1)
            for c in range(6)
            if inside(c * PX + PX / 2, r * PX + PX / 2)
        }


def stamp(rows, bottom_row):
    top = bottom_row + len(rows) - 1
    return {(c, top - i) for i, row in enumerate(rows) for c, cell in enumerate(row) if cell == "#"}


def compose(base, ch):
    if ch == "Đ":
        return base.pixels("\u00D0")
    if ch == "đ":
        return stamp(D_SMALL_STROKE, 0)

    letter, *marks = unicodedata.normalize("NFD", ch)
    px = set(base.pixels(letter))
    top = max(r for _, r in px)
    modifier = next((m for m in marks if m in "\u0302\u0306\u031B"), None)
    tone = next((TONES[m] for m in marks if m in TONES), None)

    if modifier == "\u031B":
        # The horn: a tick off the top right corner, into the spacing column.
        px |= {(4, top), (5, top + 1)}
    elif modifier == "\u0302":
        px |= stamp(CIRCUMFLEX, MARK_ROW)
    elif modifier == "\u0306":
        px |= stamp(BREVE, MARK_ROW)

    if tone == "dot":
        px |= {(2, -2)}
    elif tone and modifier == "\u0302":
        px |= stamp(OVER_CIRCUMFLEX[tone], MARK_ROW + 2)
    elif tone and modifier == "\u0306":
        px |= stamp(OVER_BREVE[tone], MARK_ROW + 2)
    elif tone:
        px |= stamp(SINGLE[tone], MARK_ROW)
    return px


def draw(px):
    """One rectangle per horizontal run of lit cells."""
    pen = TTGlyphPen(None)
    for r in sorted({row for _, row in px}):
        cols = sorted(c for c, row in px if row == r)
        start = prev = cols[0]
        for c in cols[1:] + [None]:
            if c is not None and c == prev + 1:
                prev = c
                continue
            x0, x1, y0, y1 = start * PX, (prev + 1) * PX, r * PX, (r + 1) * PX
            pen.moveTo((x0, y0))
            pen.lineTo((x0, y1))
            pen.lineTo((x1, y1))
            pen.lineTo((x1, y0))
            pen.closePath()
            if c is not None:
                start = prev = c
    return pen.glyph()


def build():
    base = Base(BASE_FONT)
    missing = [ch for ch in vietnamese_letters() if not base.has(ch)]
    bitmaps = {ch: compose(base, ch) for ch in missing}
    for ch, px in bitmaps.items():
        rows = [r for _, r in px]
        assert ROW_MIN <= min(rows) and max(rows) <= ROW_MAX, f"{ch} leaves the line"

    names = {ch: "uni%04X" % ord(ch) for ch in missing}
    order = [".notdef"] + [names[ch] for ch in missing]
    fb = FontBuilder(base.font["head"].unitsPerEm, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({ord(ch): names[ch] for ch in missing})
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    glyphs.update({names[ch]: draw(bitmaps[ch]) for ch in missing})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({name: (ADVANCE, 0) for name in order})
    fb.setupHorizontalHeader(ascent=ASCENT, descent=-DESCENT, lineGap=0)
    fb.setupNameTable({"familyName": "Pixel Vi", "styleName": "Regular"})
    fb.setupOS2(
        sTypoAscender=ASCENT, sTypoDescender=-DESCENT, sTypoLineGap=0,
        usWinAscent=ASCENT, usWinDescent=DESCENT, sxHeight=1200, sCapHeight=1400,
    )
    fb.setupPost()
    OUT_FONT.parent.mkdir(parents=True, exist_ok=True)
    fb.save(OUT_FONT)

    base_chars = "".join(sorted(chr(c) for c in base.cmap if c >= 0x20))
    payload = json.dumps({"base": base_chars, "vi": "".join(missing)}, ensure_ascii=False)
    OUT_GLYPHS.parent.mkdir(parents=True, exist_ok=True)
    OUT_GLYPHS.write_text(
        "// Generated by web/tools/make-vi-font.py: the characters PixelColeco (base) and PixelVi (vi) can draw.\n"
        "(() => {\n"
        f"    const glyphs = {payload};\n"
        "    if (typeof module !== 'undefined' && module.exports) module.exports = glyphs;\n"
        "    else window.PhoneI18nGlyphs = glyphs;\n"
        "})();\n",
        encoding="utf-8",
    )
    sheet(base, bitmaps)
    print(f"{len(missing)} glyphs -> {OUT_FONT.relative_to(ROOT)}")


def sheet(base, bitmaps):
    """Every Vietnamese letter, drawn from whichever font has it, for a look by eye."""
    try:
        from PIL import Image
    except ImportError:
        return
    letters = vietnamese_letters()
    per_row, scale = 24, 6
    cell_w, cell_h = 7, ROW_MAX - ROW_MIN + 3
    rows = -(-len(letters) // per_row)
    img = Image.new("RGB", (per_row * cell_w * scale, rows * cell_h * scale), "white")
    for i, ch in enumerate(letters):
        px = bitmaps[ch] if ch in bitmaps else base.pixels(ch)
        ox, oy = (i % per_row) * cell_w, (i // per_row) * cell_h
        colour = (0, 0, 0) if ch in bitmaps else (120, 120, 200)
        for c, r in px:
            x, y = (ox + c) * scale, (oy + (ROW_MAX - r) + 1) * scale
            img.paste(colour, (x, y, x + scale, y + scale))
    img.save(SHEET)


if __name__ == "__main__":
    build()
