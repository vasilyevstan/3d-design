"""C32 A1–6. Default: AM10 upright units on 6118e3d, mono; --p5 adds colour and nose."""
import argparse
import json
import os
from pathlib import Path
import upright as U
from upright import C, G, box, prism_y, ccw

# AM39: k=11.9500637054 deg/mm from c32sensitivity.py (+/- .010).
DELTA_R=round(.075/11.9500637054,3)


def stock(ring,p,body,variant):
    # Keep the pin, bore and floor. Grow laterally away from the hole,
    # never inwards. Heights below are in the run4 truck print frame.
    z=(3.24 if body else 3.08)+p["lift"]-p["hp"]-p["leg_shift"]
    t=(.10,.10,.15,.10)[variant["a2"]]
    corner=ring ^ box(.5,3,-1,1,z,z+.48)
    patch=corner.translate((t,0,0))
    if body and variant.get("am16"):
        patch=patch ^ box(.5,3,-1,1,z,p["eye"]+.40+.46*1.18)
    return ring+patch+patch.mirror((1,0,0))


def stops(p,variant,hand):
    # Positioner on a short fork bridge. The contact at the top lands
    # on the cylindrical piston, below the first collar.
    h=p["hp"]
    back=C.pbw_solid("body",hv=1.05,u_b=-1.38)
    foot=box(1.68,2.62,-1.66,1.66,4.48-h,5.-h)
    # Retain the contact height relative to the raised pin (AM10).
    extra=max(0.,p["lift"]-.15) if variant["a3"]>=3 else 0.
    if extra:
        # Both contacts follow the raised pin, not just the forward one:
        # an unmoved rear bridge fouls the upper eye on first lift.
        back=back.translate((0.,0.,extra))
    # .959-wide first pin course is now present in both slices.  Its
    # measured 9..11 deg envelope gives 2.101..2.133 for the inner face.
    edge=(1.940 if variant["a3"]==4 else 2.117) if variant["a4"] else (1.958 if extra else 1.973)
    # FB1 places the collar on the next lower slice. Terminate one
    # course sooner and lift the reverse land so the post, not the
    # back of the eye, is the first climb contact across both hands.
    if variant["a3"]==4:
        back=back.translate((0,0,.16))
        extra-=.16
        # The colour job starts the right inner perimeter at u=1.924,
        # |v|=.722, clear of the fork. Give the positioner bridge a
        # one-course landing on each cheek, above the bearing band.
        land=box(1.50,2.15,.85,1.64,4.36-h,4.52-h)
        foot+=land+land.mirror((0,1,0))
    if hand=="R":
        edge+=variant.get("delta_r",0.)
    # C05 deletion: cut the blade, not its first two landing courses.
    top=5.32 if hand=="R" and variant.get("delete_post") else 7.40+extra
    post=box(edge,edge+.792,-.4,.4,4.90-h,top-h)
    return back,foot+post


def pedestal(p):
    """AM16. One white bed-origin deposit with one open course to the
    cheek floors. Only the body has the additional two-course centre."""
    h=p["hp"]
    low=box(-7.15,1.94,-2.,2.,-h,.68-h)
    if p["lift"]:
        # A radiused two-bead turn avoids the small internal reliefs left
        # where a pair of parallel beads meets a square inside corner.
        # Extend in u only: the .79 half-spacing missed the four corners
        # of the first eye course by up to .054 mm. Keep cheek clearance.
        pad=U.M.batch_hull([U.cyl_z(.57,x,y,.52-h,1.-h) for x in (-.89,.89) for y in (-.19,.19)])
        low+=pad
    assert len(low.decompose())==1
    return low


def raised_support(aid,p):
    """Only extend the manual aid up to the raised eye. The rest of the
    keel and the brakes still start at the original run4 elevation."""
    h=p["hp"]
    upper=.80+p["lift"]+G.AID_OVERLAP-h
    col=box(-1.26,1.26,-.65,.65,-h,upper)
    (a,enf,e),(b,blk,f)=aid
    return [(a,enf+col,e),(b,blk-col,f)]


def nose(out,specs,objs):
    """Use the unmodified C31c nose generator, including the aid and XY."""
    import c31p5 as P
    pl=P.Plate(out,"P5",5)
    def keep(name,bodies,settings,mods,off,kind,extra):
        if kind!="nose": return
        # Do not let the discarded legacy row of loose legs change this
        # offset when C31 reads the new host height.
        off[:2]=(27.65625,98.78716921806335)
        pl.spec_local.extend([None]*4)
        P.Plate._put(pl,name,bodies,settings,mods,off,kind,extra)
        specs["5"]=pl.spec_local[-1]
        objs.extend(pl.objects)
        (out/"nose.json").write_text(json.dumps(pl.info,indent=2))
    pl._put=keep
    P.fill_plate(pl)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--p5",action="store_true")
    for key,default,count in (("a1",1,3),("a2",1,4),("a3",4,5),("a4",1,2)):
        ap.add_argument("--"+key,choices=range(count),type=int,default=default)
    ap.add_argument("--am16",action=argparse.BooleanOptionalAction,default=True)
    ap.add_argument("--solid",action="store_true")
    ap.add_argument("--delete-post",action="store_true",help="AM41 negative control only")
    args=vars(ap.parse_args())
    out,colour=args.pop("out"),args.pop("p5")
    args["delta_r"]=DELTA_R
    lowered=os.environ.get("C32_WING","0")!="0"
    assert json.loads(Path(os.environ["C31_BASE_GEO"]).read_text())["c32_wing"]==lowered
    for side in ("L","R"):
        target=C.unit_info("Gear_"+side+"_Wing")["SEAT"]-C.TABLE_Z
        assert abs(target-(20.92533 if lowered else 24.12533))<.00001
    U.build(out,colour=colour,number=4,variant=args,nose=nose if colour else None)


if __name__=="__main__": main()
