"""paint_cc2.py: cc_03 .. cc_09 via widelib.wide3 (prop-free windows of the furnishable room are tiled in phase)."""
import sys
from widelib import *

CFG = {
    "cc_03": dict(fy=58, wall_tile=(72, 24), lattice_floor=(28, 0, (20, 60, 95, 95)), yb0=75, slope=1.0, slice_x=3),
    "cc_04": dict(fy=58, wall_tile=(80, 16), lattice_floor=(13, 14, (20, 58, 95, 95)), yb0=88, slope=1.7, slice_x=3),
    "cc_07": dict(fy=58, wall_tile=(16, 11), tile_rows=(16, 56), floor_bands=[(58, 95, (40, 95))]),
    "cc_05": dict(fy=58, wall_tile=(12, 12), tile_rows=(0, 56), floor_bands=[(58, 95, (14, 95))], yb0=72, slope=1.1, slice_x=1, slice_rows=(-1, 3)),
    "cc_06": dict(fy=56, wall_win=(66, 95), floor_bands=[(56, 95, (66, 95))]),
    "cc_08": dict(fy=60, wall_win=(60, 95), floor_bands=[(60, 95, (60, 95))]),
    "cc_09": dict(fy=58, wall_win=(2, 95), floor_bands=[(58, 95, (2, 95))]),
}


def paint(stem, furn):
    r = Room(stem, furn, source="furnishable-%s.png" % stem)
    wide3(r, **CFG[stem])
    return r


if __name__ == "__main__":
    for s in sys.argv[1:] or CFG:
        for f in (False, True):
            print(paint(s, f).save())
