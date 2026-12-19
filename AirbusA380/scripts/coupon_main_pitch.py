"""Separate W1/B1 pitch trials. Main wheel datum/gates stay strict. No nose-keyed mortise."""
import math
from types import SimpleNamespace
import manifold3d as md
from coupon_main_repair import geometry,circ,UNITS
from coupon_wheels import box,prism
from coupon_run17 import terraced
from coupon_joints import _on_grid

def specimens(args):
    a=SimpleNamespace(unit=args.main_unit,control="none",wall=.84,diameter=1.535,dish="square",
                      packed_grid=True,cut_wall=True,flat_roof=False,p5="none")
    p,masks,_,m=geometry(a); wheels=m["wheels"]
    # Original removable integral pin is above the main bearing. Remove its
    # added post and pin only; preserve pre-existing race shells and cross-beam.
    from coupon_main_repair import boss
    from coupon_wheels import build
    _,meta=build(UNITS[a.unit],.35,retry=True,full=True)
    host=md.Manifold();cuts=[]
    for j,w in enumerate(wheels):
        x,_,h=w["axis_origin"]
        shell,cut,_,_=boss(w,meta["journal_voids"][w["body"]+"_annulus"],.84,"none",True,True,False)
        host+=shell;cuts.append(cut)
        if j:host+=box(last,-.5,h-.23,x-last,1,.46)
        last=x
    tyre_top=h+wheels[0]["radius"]
    # Lower groove stock .44 on grid. ZC choice is a trial derived from the
    # T18 nominal .25 tyre clearance (not a calibrated flight-pose stop).
    z=_on_grid(tyre_top+.25+1.16); thickness=1.16
    # Full circular pitch race, original Ø1.20 non-wheel pivot + .30 running gap.
    r=.60; g=.30; out=r+g+.80
    eye=prism(circ(out,128),1,0,0,z)
    host+=eye+box(-.45,-.5,h,.9,1,z-h)
    bore=prism(circ(r+g,128),1.2,0,0,z)
    host-=terraced(bore)
    for cut in cuts:host-=cut
    p["host"]=host
    # Clear round eye OD and preserve .30 axial travel gaps; no rectangular
    # pitch stop appropriated from the keyed non-pitching nose truck.
    lx=2.40;w=out+g;wy=.8;hh=2.84
    fork=box(-lx,-1.95,0,2*lx,3.90,thickness)-box(-w,-wy,-.1,2*w,2*wy,thickness+.2)
    fork-=terraced(prism(circ(r+.05,128),4.1,0,0,thickness),True)
    cap=box(-lx,-1.95,0,2*lx,3.90,hh)-box(-w,-wy,hh-out-g,2*w,2*wy,out+g+.1)
    cap-=terraced(prism(circ(r+.05,128),3,0,0,hh),True)
    p.update(fork=fork.translate((17,0,0)),keeper=cap.translate((25,0,0)),
             crosspin=prism(circ(r,128),2.90,0,0,r-.02).rotate((0,0,90)).trim_by_plane((0,0,1),0).translate((31,0,0)))
    m.update(pitch_trial=dict(z=z,thickness=thickness,height=hh,x_leg=lx,clearance=g,axis="Y",sweep_deg=[-9.75,9.75] if a.unit=="W1" else [0,95]),
             journal_voids={**masks,"pitch_race":terraced(bore)-prism(circ(r,128),1.2,0,0,z)})
    yield a.unit+"_round_truck","J",p,m
