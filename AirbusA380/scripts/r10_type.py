"""R10 title CAD audit. Measures real 2D sections, including letter counters.

The inputs are 2D boundary loops exported by build.py *before* any clipping.
Run outside Blender with Shapely >=2, using the same routine for controls.
"""
import json
import sys
from pathlib import Path

from shapely import Polygon, box, union_all
from shapely.affinity import scale


def geometry(loops):
    p = Polygon()
    for loop in loops:
        p = p.symmetric_difference(Polygon(loop))
    return p


def pieces(p):
    if p.geom_type == "Polygon":
        yield p
    elif hasattr(p, "geoms"):
        for g in p.geoms:
            yield from pieces(g)


def residue(p, radius):
    opened = p.buffer(-radius,quad_segs=96).buffer(radius,quad_segs=96)
    return max((g.area for g in pieces(p-opened)),default=0.)


def metrics(p):
    x,y,X,Y=p.bounds
    return (residue(p,.25),residue(box(x-1,y-1,X+1,Y+1)-p,.225))


def audit(run):
    inp=json.loads((run/"glyph-register.json").read_text())
    words={}
    for name,g in inp.items():
        masks=[geometry(v) for v in g["loops"]]
        words[name]=[metrics(p) for p in masks]
    block=box(0,0,2,2)
    spur=union_all([block,box(1.9,.85,2.60,1.15)])
    a=residue(spur,.25)
    negative=box(-1,-1,4,3)-spur
    b=metrics(negative)[1]
    size3=max(metrics(scale(geometry(v),xfact=3/4.2,yfact=3/4.2))[0]
              for v in inp["MERIDIAN-1"]["loops"])
    print("NEGATIVE CONTROL OK spur / counter throat / size 3.0",a,b,size3) if a>.015 and b>.011 and size3>.015 else None
    return dict(per_glyph_stroke_counter_residue_mm2=words,limits=[.015,.011],
                passed=all(u<=.015 and v<=.011 for w in words.values() for u,v in w),
                controls=dict(spur=a,counter=b,size3=size3))


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
