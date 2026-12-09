"""paint_outside2.py: banded outside backgrounds (clouds, brick wall, walkway, deck, grass)."""
import sys
from outlib import *

def heaven_activities_base_01():
    w = Wide("heaven_activities_base_01")
    bridge(w, 50, 95, ctx=4, jump=0.8)
    return w

def mall_walkway():
    w = Wide("mall_walkway")
    bridge(w, 0, 95, ctx=4, jump=0.8, stay=1.0)
    return w

def walkway_01():
    w = Wide("walkway_01")
    # left strip: brick wall (bricks only exist in cols 0..22 above the fence), fence tops over it, then
    # fence/grass/kerb/road. right strip: sky + fence.
    bridge(w, 0, 31, us=LSTRIP, prev=None, nxt=None, allow=lambda c: c <= 21, ctx=3, jump=0.8)
    bridge_overlay(w, 24, 95, us=LSTRIP, prev=None, nxt=0, allow=lambda c: c >= 24, ctx=3, jump=1.0)
    bridge(w, 0, 95, us=RSTRIP, prev=95, nxt=None, allow=lambda c: c >= 24, ctx=3, jump=1.0)
    return w

if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(globals()[n]().save())
