"""Reopen §18.13j slots and ask *stock*, never a pitch command, about admission.

python -B wb7_motion_gate.py ISSUE_DIR FRESH_RECEIPT_DIR range|faults R|L
Receipt files are exclusive. Raw bounds, overlap and spin envelopes are separate
quantities. Even a physically blocked installation must still pass the domain audit.
"""
import itertools
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from shapely import get_coordinates, points, distance as pdistance
from wb7_carriage import (WB, WB_SHA, ROOT, INPUT, WSTUDY, W_SHA, J, Y, Z, N, U, P, FP,
                        AXLES, MIR, tr, rot, tf, xyz, vv, bounds, bits, vol, common,
                        distance, union, sha, read, put, archive, source_mesh, frame,
                        move, pose, tooth_angle, CAPTURE, DOCK, stock, original_move, stations)
from wb6_range import Q as Q6, CRANK as C6, ledgercheck, exposure
from wb6_index import relief
from wb5_door_gauge import spinning
from wb6_relief import d, inner_ball
from wb7_closure import outline, band, prism
from wb7_closure_seats import project
from option_a_four import witness

E=1.e-9
Q=np.unique(np.r_[Q6,np.arange(-3.,18.,.25),-.61,.61,10.44,9.56])
COMMANDS=[r["command"] for r in read(WB/"states.json")["poses"]]


class Bench:
    def __init__(self, path,h):
        self.src=Path(path).resolve(); self.j=j=read(self.src/"issue.json")
        self.h=h; self.kind=j["kind"]
        assert j["WB6"]==[str(WB/"issued.json"), WB_SHA] and j["W_diagnostic_only"]==[str(WSTUDY),W_SHA]
        assert j["raw_input_deg"]==list(INPUT) and j["clamp"] is False
        assert j["generator_sha"]==sha(Path(__file__).with_name("wb7_carriage.py"))
        self.o={n:source_mesh(*f) for n,f in j["owners"][h].items()}
        self.g={n:source_mesh(*f) for n,f in j["gauges"][h].items()}
        self.c=np.unique(np.r_[C6,np.linspace(0,1,33),stations(h,self.kind)[0],CAPTURE, DOCK])
        assert np.max(np.diff(self.c))<=1/16 and len(COMMANDS)==147
        for n,parent in (("index_head","truck"),("stopdog","truck"),("stoppad","yoke"),
                         ("index_low","shared-support"),("index_high","shared-support"),
                         ("stage_heads","yoke"),("stage_track","shared-support")):
            assert vol(self.g[n]-self.o[parent])<1e-6
        self.pad=self.g["stoppad"]^self.o["yoke"]
        self.dog=self.g["stopdog"]^self.o["truck"]
        self.head=self.g["index_head"]^self.o["truck"]
        self.faces=[self.g["index_"+n]^self.o["shared-support"] for n in ("low","high")]

    @lru_cache(None)
    def stop(self,p):
        # Both bodies share the carriage translation. Neither spins.
        return common(tf(self.dog,rot(J,-Y,p)),self.pad)

    def contacts(self,c,p):
        m=tf(self.head,pose(self.h,self.kind,c,p))
        s=self.stop(p);l,r=(common(m,f) for f in self.faces)
        return [float(p),s,l,r,int(s>E)+2*int(max(l,r)>E)]

    def centre(self,c):
        pp=self.j.get("finish_profile")
        return tooth_angle(c) if pp is None else float(np.interp(c,*zip(*pp)))

    def real(self,c,p,spin,n):
        M=pose(self.h,self.kind,c,p)
        if n in AXLES:M=M@rot(AXLES[n],Y,spin)
        m=self.o[n] if n=="truck" else stock(self.h,n)
        return tf(m,M)

    def stamp(self):
        return dict(issue=[str(self.src/"issue.json"),sha(self.src/"issue.json")],hand=self.h,
                    kind=self.kind,Wi_g=86,clamp=False)


def range_test(b,out):
    h=b.h; gr={}; ranges={}; transitions={}; excluded={}; pin=[]; full=[]; outside=[]; forced=[]
    f0=min(distance(tf(b.head,pose(h,b.kind,0.,p)),f,.60) for f in b.faces for p in Q if p<=18.5)
    for c in b.c:
        rows=[b.contacts(c,p) for p in Q]
        gr[float(c)]=rows
        free=[r[0] for r in rows if not r[4]]
        brackets=[]
        for a,z in zip(rows,rows[1:]):
            if bool(a[4])==bool(z[4]):continue
            x,y=a[0],z[0]
            for _ in range(13):
                p=(x+y)*.5
                if bool(b.contacts(c,p)[4])==bool(a[4]):x=p
                else:y=p
            brackets.append([x,y,int(bool(a[4])),int(bool(z[4]))])
            free.append(y if a[4] else x)
        transitions[float(c)]=brackets
        ex=[min(free),max(free)] if free else None
        ranges[float(c)]=ex
        if c>=CAPTURE:
            # Report all escapes, never just omit an attainable raw angle.
            if not ex or ex[1]-ex[0]>2.0:outside.append([c,ex])
            m=b.centre(c)
            for offset in (-4.,-3.,3.,4.):
                r=b.contacts(c,m+offset);forced.append([c,offset,*r[1:4]])
        excluded[float(c)]=sum(bool(r[4]) for r in rows)
        # Nonpitching complete yoke and actual host are an unavoidable pair
        # for every free pitch (and every wheel phase) at this crank.
        T=move(h,c,b.kind)
        hit=common(b.o["yoke"].translate(T),b.o["host"])
        full.append([c,hit,len([r for r in rows if not r[4]])])
        pin.append([c,common(b.g["stage_heads"].translate(T),b.g["stage_track"]),
                    common(b.g["stage_pins"].translate(T),b.g["stage_track"]),
                    *[common(b.o["yoke"].translate(T),
                       tf(stock(h,n),frame(read(WB/"issued.json")["routes"]["B"+h],c,n))) for n in ("drive","slave")]])
    assert ledgercheck(gr,Q,b.c)
    # Wrong fixture: suppress both physical cheeks, *then* crop raw inputs.
    # Also independently delete one remote excluded case and falsely reverse
    # one classification, without changing the domain label in the header.
    filtered={c:[[p,s,0.,0.,int(s>E)] for p,s,l,r,flag in rr if abs(p-b.centre(c))<=1.] for c,rr in gr.items()}
    missing=gr.copy(); missing[1.]=[r for r in missing[1.] if r[0]!=95.]
    fake=gr.copy(); fake[0.]=[r[:4]+[r[4]^1] if r[0]==45. else r for r in fake[0.]]
    nc5=[ledgercheck(x,Q,b.c) for x in (filtered,missing,fake)]
    assert not any(nc5)
    print("NEGATIVE CONTROL OK NC-J5",h,"suppressed index and band filter / missing +95 / false witness rejected.",flush=True)
    # Counterfactual motion actually intersects the retaining stock, not an
    # if-statement about progression. Report how many *whole* assemblies foul.
    wrong=[]
    for name,c,dt in (("lift before plan",0.,[0,0,1.30]),
                      ("pull head through cheek",.55,[0,1.05,0]),
                      ("skip final transverse dock",.875,[0,-1.30,0])):
        now=move(h,c,b.kind); m=b.g["stage_heads"].translate(now+dt)
        x=common(m,b.g["stage_track"])
        gone=b.o["shared-support"]-b.g["stage_track"]
        residual=vol((b.g["stage_track"]^b.o["shared-support"])^gone)
        wrong.append(dict(test=name,from_c=c,forced_displacement=dt,index_head_to_restraining_track_mm3=x,
                          remaining_named_track_after_physical_deletion_mm3=residual))
    assert wrong[0]["index_head_to_restraining_track_mm3"]>.05 and max(x["remaining_named_track_after_physical_deletion_mm3"] for x in wrong)<1e-7
    # Restore the original round WB6 wrist on this new route (a very different
    # fault than failing to draw the stage slot around a correctly timed pin).
    r=read(WB/"issued.json")["routes"]["B"+h]
    olds=[[u,*[common(stock(h,"yoke").translate(move(h,u,b.kind)),tf(stock(h,n),frame(r,u,n)))
                          for n in ("drive","slave")]] for u in b.c]
    # On a manual dogleg a shaft may already have LEFT the round eye at
    # .375: keep that observation and require a physical bite on BOTH
    # original eyes at a common crank, with the original .05 threshold.
    peak=max(olds,key=lambda row:min(row[1:]))
    assert min(peak[1:])>.05
    print("NEGATIVE CONTROL OK",h,"early lift hits track",wrong[0]["index_head_to_restraining_track_mm3"],
          "; unmachined simultaneous drive/slave maximum at",peak,flush=True)
    # Retest +17.70 dog/pad AND complete unchanged ground flank. The WB6
    # inscribed material proof for 18..95 only transfers by real containment.
    from wb6_index import sector
    core_d=sector(4.44,4.87,-6.,-5.205,-.29,.29);core_f=sector(4.445,4.865,12.501,90.01,-.285,.285)
    losses=[vol(core_d-b.dog),vol(core_f-b.pad)]
    st=read(WB/("controls-"+h+".json"))["stop"]["exclusion_proof"]
    assert max(losses)<1e-8 and st["every_pose_common_lower_mm3"]>0
    q=gr[0.]
    assert max(r[2]+r[3] for r in q if r[0]<=18.5)<1e-9 and b.stop(17.701)>1e-6
    ncforce=min(max(low,hi) for c,off,stop,low,hi in forced)
    # For every raw *sample*, one of: physical exclusion, or full-owner test.
    # No later all-spin proof can cancel an achieved invariant yoke hit.
    report=dict(**b.stamp(),raw_grid_deg=Q,cranks=b.c,rows=gr,edges=transitions,limits=ranges,
         columns=["raw pitch","dog/pad X","head/lower X","head/upper X","1=stop 2=guide; zero requires fit"],
         commanded=[[i,*r] for i,r in enumerate(COMMANDS)],excluded=excluded,angle_independent_spin=True,
         full_owner_invariant_yoke_vs_host_X_and_number_free=full,NC_J5=nc5,
         late_width_or_no_free_failures=outside,terminal=ranges[1.],capture_target=CAPTURE,
         c_fail_as_installed=0. if full[0][1]>E else None,forced_3_and_4_deg_around_tool_centre=forced,
         min_named_index_forced_X=ncforce,stage_fit=pin,stage_columns=["c","head-track","pin-track","yoke-drive","yoke-slave"],
         wrong_stage=wrong,restored_round_wrists_mm3=olds,down_guide_sample_min_mm=f0-FP,
         stop_continuum=dict(cells=[18.,95.],geometry_core_containment_losses_mm3=losses,
                            all_cranks_and_spins_lower_X=st["every_pose_common_lower_mm3"]),
         scope="limits include refined achieved free sides of the actual transitions, not a continuous clearance guarantee; "
               "uncertain intervals are never excluded. All 47 owners are also bounded on the full raw continuum.")
    put(out/("range-"+h+".json"),report)
    print("R4",b.kind,h,len(b.c),"×",len(Q),"raw J2; 147 commands; terminal",ranges[1.],
          "after-capture widths >2 or locked solid",len(outside),"forced minimum X",ncforce,
          "full-owner DOWN c_fail",report["c_fail_as_installed"],flush=True)


def controls(b,out):
    h=b.h; kind=b.kind; k="one" if kind=="one" else "two"
    closure=Path(b.j["closure"][0]).parent
    wbhost=tf(source_mesh(*[read(WB/"issued.json")["host"][h]["opened"][t] for t in ("path","sha256")]),MIR[h])
    m=tf(stock(h,"rotor0"),tr(original_move(h,.375)))
    nc1=witness(m,wbhost,.4)
    assert abs(nc1["common_mm3"]-{"R":.319134,"L":.253817}[h])<1e-5
    skin=d.air(h)-d.air(h).translate([0.,0.,.65]); oldskin=skin^wbhost; grid=[]
    for i in range(9):
        lo=round(-3.44+3*i,2);hi=round(lo+3,2);best=[0.]
        for n in AXLES:
            for p in (lo,(lo+hi)/2,hi):
                for spin in (0.,87.):
                    m=tf(stock(h,n),tr(original_move(h,.50))@rot(J,-Y,p)@rot(AXLES[n],Y,spin))
                    v=common(m,oldskin)
                    if v>best[0]:best=[v,n,p,spin]
        grid.append([lo,hi,best])
    assert min(r[2][0] for r in grid)>E
    # Faults on *exactly the same pose*: find the crank whose die is at dz4.5;
    # verify stock admits this pitch, and measure on the actual circumscribed
    # phase as well as a real rotor at a named spin. Kept lands alone differ.
    c=brentq(lambda v:move(h,v,kind)[2]-4.5,.38,.80)
    pt=move(h,c,kind); assert b.contacts(c,10.)[-1]==0
    actual=b.real(c,10.,87.,"rotor0")
    cover=spinning(h,"rotor0",0.,9.,11.)[0].translate(pt)
    assert vol(actual-cover)<1e-7
    plan=outline(h,k); old=outline(h,"original")
    added=plan-old
    restored=band(h,added,.65)
    new=b.o["host"]; wrong3=new+restored
    kept=source_mesh(*read(closure/"lands-kept.json")[k][h]["host"])-b.g["interior_removed"]
    poly=project(union(spinning(h,n,0.,9.,11.)[0].translate(pt) for n in AXLES))
    def signed_inset(shape,cut):
        if cut.covers(shape):return float(shape.distance(cut.boundary))
        # Negative bound from an actual OUTSIDE vertex, in mm (not its area).
        xy=get_coordinates(shape-cut)
        return -float(np.max(pdistance(points(xy),cut)))
    iii=signed_inset(poly,old); live=signed_inset(poly,plan)
    # Iterate the vertical line: NC-J3 is a real attained sub-floor gap,
    # not optimising a placement in a 2-D silhouette and calling that travel.
    worst=[10.]
    for dz,n in itertools.product(np.arange(2.,6.26,.25),AXLES):
        t=brentq(lambda v:move(h,v,kind)[2]-dz,.375,.80)
        if b.contacts(t,10.)[-1]:continue  # explicit stock, not a law; keep the witness
        x=b.real(t,10.,87.,n); a=distance(x,wrong3,1.)-FP
        if a<worst[0]:worst=[max(0.,a),t,n,10.,87.,common(x,wrong3),max(0.,distance(x,new,1.)-FP)]
    assert worst[0]<.15 and iii<=.03 and live>=.15
    proof=inner_ball(actual,kept);length=2*proof["inscribed_radius_mm"]
    assert length>=.08 and distance(actual,new,.6)-FP>=.15
    # Construct and test actual illegal polygon copies against all three gates.
    import shapely
    from wb7_closure import F,A,K,O
    def acceptable(p):
        x,y,X,Y=p.bounds
        return bool(abs(x-F)<2e-6 and abs(X-A)<2e-6 and y>=K-2e-6 and Y<=O+2e-6 and p.area-old.area<=1.50)
    bad=[plan|shapely.box(101,K-.04,102,K+.10),plan|shapely.box(A-.1,4.,A+.04,4.3),
         plan|shapely.box(F,3.3,A,9.61)]
    checks=[acceptable(p) for p in [plan,*bad]]
    assert checks==[True,False,False,False]
    put(out/("faults-"+h+".json"),dict(**b.stamp(),NC_J1=nc1,NC_J2=grid,
        NC_J3=dict(restored_only_licensed_exterior_band_mm3=vol(restored),worst=worst,
                   signed_plan_inset_at_path_mm=iii,live_inset_mm=live),
        NC_J4=dict(c=c,translation=pt,raw_contact=b.contacts(c,10.),spin=87.,rotor="rotor0",
                  actual_kept=witness(actual,kept,.6),actual_live=witness(actual,new,.6),
                  penetration_translation_lower_mm=length,shared_inner_ball=proof,
                  kept_minus_actual_mm3=vol(kept-new)),
        NC_J6=dict(live_plus_controls=checks,bounds_and_growth=[[p.bounds,p.area-old.area] for p in [plan,*bad]]),
        note="J5 in range receipt. No ball, enclosure, cut outline or jaw mask is a printed owner."))
    print("NEGATIVE CONTROL OK",kind,h,"NC-J1 X",nc1["common_mm3"],"NC-J2 min real skin X",min(r[2][0] for r in grid),
          "NC-J3 gap/inset",worst[0],iii,"NC-J4 positive depth",length,"NC-J6",checks,flush=True)


if __name__=="__main__":
    src,out,op,h=sys.argv[1:];{"range":range_test,"faults":controls}[op](Bench(src,h),Path(out).resolve())
