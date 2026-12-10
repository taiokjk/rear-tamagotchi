# tools/widen

Paints Tamaweb's 96x96 house backgrounds out to 162x96 (original at x 51..146 byte for byte; x 0..50 is the
lens-side strip, x 147..161 the right extension). Everything is painted pixel by pixel with colours sampled from
the original; no mirroring, stretching or flat fills.

- `python3 paint_home.py 02.png [--furnishable]` reads `originals/` and writes the wide PNG into `Tamaweb/resources/img/background/house/`.
- `python3 check.py 02.png [--furnishable]` verifies size, original pixels, palette and seam rows.
- `python3 preview.py <png> <out.png>` writes a 6x nearest-neighbour preview.
- `palette.py`: `extract_palette`, `outline_colour`.
- `python3 arrange_02.py` lays out the main room: bed under the window, plant on the sill (reads `originals/02_wide_before_arrange.png`, the output of `narrow_bed_02.py`).

Done: house/02, house/furnishable/02. Everything else keeps its 96 art at x 51 with the edge fallback.
The router and radio sprites (web/phone/world-model.js, 02 layout) sit on the painted table and shelf at x 146.
