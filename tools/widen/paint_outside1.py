"""paint_outside1.py: tiled / banded outside backgrounds, widened with outlib.bridge (seamless column paths)."""
import sys
from outlib import *

def activities_base_01():
    w = Wide("activities_base_01")
    bridge(w, 60, 95, ctx=4, jump=0.8, force_first=None)
    return w

def activities_decor_01():
    w = Wide("activities_decor_01")
    bridge(w, 52, 61, ctx=4, jump=0.8)
    return w

def vacation_sea_l_01():
    w = Wide("vacation_sea_l_01")
    bridge(w, 18, 95, ctx=3, jump=1.2, stay=3.0)
    return w

if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(globals()[n]().save())
