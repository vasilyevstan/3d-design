"""Binding §18.6 changes. Explicit opt-in; the §18.5 masters remain reproducible."""
import math
import numpy as np
from wc_geometry import J
from wc_planar import prism_rt


def configure(rows,B,fix,ctl):
    if B:
        # The named wall is in the stationary pad. No change to its face
        # plane, the truck member, the positive top skin or the print frame.
        rows[0]["fixed_back_add"]=.06 if fix=="plus06" else .90
        if ctl in ("starved","starve-short"):
            for d in rows:
                mid=(d["r"]+d["R"])/2
                half=.0125 if ctl=="starve-short" else .045
                d["starve"]=[mid-half,mid+half]
    else:
        d=rows[1]
        if fix=="depth":d["root_stretch"]=1.65
        else:
            # Move the bearing footprint towards the actual root without
            # changing either face plane or the original rooted connection.
            # Keep the old base, but remove its active surface completely.
            d["recessed_original_root"]=[d["r"],d["R"]]
            d["r"]-=.35
            d["R"]-=.35


def grow_root(d,stem,dog,face):
    """Radial flare of the existing rear buttress, not thicker cheek stock.

    The affine map keeps Y exactly. Leave a recessed shoulder behind the
    old active face. Only the flight-end load path is grown, never the eye,
    wheels, opposite stop face or any bore. The contact is still the §18.5
    planar rectangle.
    """
    a=math.radians(d["alpha"]);c,s=math.cos(a),math.sin(a)
    mid=(d["r"]+d["R"])/2-.38
    e=np.array([c,0,s]);A=np.eye(3)+(d["root_stretch"]-1)*np.outer(e,e)
    o=np.array([mid*c,0,J+mid*s])
    grown=(stem+dog).transform(np.c_[A,o-A@o])
    inset=prism_rt(d["alpha"],.92,d["R"]+1.3,-4,-.115,d["y"][0],d["y"][1])
    # Forward toe is confined to the original beam width, clear of the
    # W1 leg. The expanded dog stock is on the free end of the beam only.
    central=prism_rt(d["alpha"],.92,d["R"]+1.3,-4,-.115,-face,face)
    end=prism_rt(d["alpha"],d["r"]+.015,d["R"]+1.3,-4,-.115,*d["y"])
    return grown^inset^(central+end)
