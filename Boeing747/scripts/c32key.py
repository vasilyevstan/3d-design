"""AM22 quick screen. The accepted trial also needs the full kit seam replay."""
import json,sys
from pathlib import Path
import numpy as np
import proof_gates as Q
import c31g1g14 as H
import c30slice_lib as L


def am25(k,cv,source,pin=None):
    """The pinned AM31 slice restores every contact bin. No KEYEND waiver.
    Run original FF6 *and* preserve the AM25 gap and clearance checks.
    """
    import hashlib,zipfile
    with zipfile.ZipFile(source) as z:
        digest=hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest()
    prior="ee6537f940b7107cc7b4ee4ea4568d0cd3c75205096670977bb43004070a18a8"
    assert digest==(prior if pin is None else pin)
    original=Q.sup_ok
    import os
    end_only=bool(os.environ.get("C33_FROZEN")) and k["support_bins"]==[1]*9+[0]
    if not end_only:
        Q.gate_sup("KIT G5-sup",k)
    def accept(t):
        if end_only:
            # C33 §6 / AM25: the last *partial* bin alone can lack
            # contact. All other FF6 terms and the upper HW limit bind.
            return (t["support_bins"]==[1]*9+[0] and t["support_bins_min"]==0
                    and .40<=t["support_contact_hw"]<=Q.SUP_LIMIT
                    and t["support_contact_area"]>0 and t["support_above_bottom"]==0
                    and t["support_overlap_male"]==t["support_butt_area"]==0
                    and t["support_maxgap"]<=1.50)
        return (original(t) and len(t["support_bins"])==10 and all(t["support_bins"])
                and t["support_maxgap"]<=1.50)
    valid=(cv["ok"] and cv["n"]==cv["n_exp"]==816 and cv["min"]>=.10
           and round(k["engagement"],3)==18.695 and round(k["pocket_depth"]-k["male_len"],3)==1.007)
    label="R-C33-KEYEND 9/9 full, last partial empty" if end_only else "full 10/10 (no R-C32-KEYEND)"
    Q.gate("KIT G5-sup AM25 "+label,valid and accept(k),
           f'{digest} {Q.sup_msg(k)} bins {k["support_bins"]}, {Q.clearance_msg(cv)}; '
           f'engagement {k["engagement"]:.3f}, spare {k["pocket_depth"]-k["male_len"]:.3f}')
    if end_only:
        Q.control("KIT AM25 narrow contact",not accept(dict(k,support_contact_hw=.30)),Q.sup_msg(k))
    for j in range(9 if end_only else 10):
        bins=k["support_bins"].copy()
        bins[j]=0
        Q.control(f"KIT AM25 full bin {j} removed",not accept(dict(k,support_bins=bins)),str(bins))
    for key,wrong in (("maxgap",1.60),("contact_hw",.61),
                      ("overlap_male",.05),("butt_area",.05),("above_bottom",1)):
        Q.control(f"KIT AM25 {key} {wrong}",not accept(dict(k,**{"support_"+key:wrong})),Q.sup_msg(k))
    return accept


def exterior(path,R,mm,d,zs,meta):
    """AM22(2). Only the hole through the key blocker may change.

    Check both the actual removed stock of the blocker and the deposited
    capsule contacts, not the nominal bound alone. A support can extend
    beyond its centreline. Keep the full road even at a cut boundary.
    """
    import trimesh
    import shapely as sh
    from scipy.spatial import ConvexHull,cKDTree
    from c32seam import box,load
    g=Q.G
    X=g.X_CUT
    kb=g.KEY_Z-g.KEY_H/2
    def blk(src):
        p=src/"air/work/Fuselage_Fore-blocker.stl"
        a=trimesh.load(p)
        assert a.is_volume
        return (a.vertices-d["offset"])@d["rot"],a.volume
    ref,old=blk(path.parent/"air9")
    v,new=blk(path)
    assert meta["am22_cut"]==1.
    end=X+19+meta["am22_cut"]
    zb=meta["p1_blockers"]["zb"]
    # The blocker itself ends 1.0 past the 18.8 mm male tip.
    extent=min(v[:,0].max(),end)
    expected=(extent-X-19)*1.4*(kb+.35-zb)
    # Compare the eight local corners: subtracting both entire 1.76e6
    # mm³ float32 STLs also counts retriangulation on the far end face.
    corners=np.vstack([q[(abs(q[:,0]-x)<.001)&(abs(q[:,1])<1.)] for q,x in ((ref,X+19),(v,extent))])
    local=ConvexHull(corners).volume
    assert len(corners)==8 and abs(expected-local)<.003
    assert len(v)==len(ref)
    ref[abs(ref[:,0]-X-19)<.001,0]=extent
    assert max(cKDTree(ref).query(v)[0].max(),cKDTree(v).query(ref)[0].max())<.0001
    body=load(next((Path(meta["kit"])/"stl").glob("Fuselage_Fore_22_*")))
    shell=body.trim_by_plane((-1,0,0),-X+.01)
    # Exterior envelope: all non-key model beads, including inboard
    # butt and flank beads, are forbidden to key support.
    M=Q._air_rows(R,mm,[0,0,d["offset"][2]],zs)
    S=Q._air_rows(R,Q.P.feat_mask(R,Q.SUP_FEATS),[0,0,d["offset"][2]],zs)
    outer=np.maximum(M["x0"],M["x1"])<=X
    b=np.round(M["z"]-M["h"],4)
    def test(xlo,ymax,synthetic=False):
        hole=box([xlo,-ymax,zb],[end,ymax,kb+.35])
        intr=abs((hole^shell).volume())
        area=0.
        hit=Q._bbox_hit(S,(xlo,-ymax,end,ymax))&(S["z"]>=zb)&(S["z"]<=kb+.35)
        model=outer&Q._bbox_hit(M,(xlo-2,-ymax-2,end+2,ymax+2))
        if synthetic:
            # A real outer-wall road intercepted by the over-extended
            # cut, with a support laid immediately below that skin.
            labels=Q.P.feat_mask(R,("Outer wall","Overhang wall"))[mm]
            j=np.flatnonzero(model&labels&(b>zb+.24)&(b<kb+.35)&
                             (M["x0"]>xlo)&(abs(M["y0"])>12))[0]
            extra={k:np.array([M[k][j]]) for k in M}
            extra["z"]-=extra["h"]+.24
            roads={k:np.r_[S[k],extra[k]] for k in S}
            hit=np.r_[hit,True]
        else:
            roads=S
        for ht in np.unique(roads["z"][hit]):
            mask=model&(b>=ht-1e-4)&(b<=ht+.2501)
            if not mask.any(): continue
            a=sh.union_all([Q._caps(roads,k) for k in np.flatnonzero(hit&(roads["z"]==ht))])
            nearby=mask&Q._bbox_hit(M,a.bounds)
            area+=sum((a&Q._caps(M,k)).area for k in np.flatnonzero(nearby))
        return intr,area
    ok=test(X+.2,.70)
    fault=test(X-5.,25.,True)
    assert max(ok)<1e-8 and min(fault)>.01,(ok,fault)
    line=(f"GATE AM22 exterior PASS / NEGATIVE CONTROL OK: cut X+19 to +20, actual end {extent-X:.5f}, "
          f"ΔV local {local:.6f}, global {old-new:.6f}; non-key CAD mm³ / bead mm² {ok}; cut into skin {fault}")
    print(line,flush=True)
    (path/"exterior.txt").write_text(line+"\n")


def screen(path):
    f=path/"air/p1.gcode.3mf"
    m=json.loads((path/"air/slice_c31.json").read_text())
    d=m["layout"]["Fuselage_Fore"]
    r,off=np.array(d["rot"]),np.array(d["offset"])
    R=Q.P.load(f,1)
    rim=H.g1(1,R,H.layout(f,1),H.G.slice_info(f))
    cost=L.plate_costs(f)[1]
    mm=~Q.P.feat_mask(R,Q.P.SKIP_TEST)&(R["feat"]>=0)&(np.hypot(R["x1"]-R["x0"],R["y1"]-R["y0"])>1e-5)
    z=R["ztop"][mm]
    zs=z.min()-np.median(R["h"][mm][z==z.min()])
    for k in ("0","1"):
        v=(np.c_[R["x"+k],R["y"+k]]-off[:2])@r[:2,:2]
        R["x"+k],R["y"+k]=v[:,0],v[:,1]-Q.G.KEY_Y
    q=Q.support_contact(R,mm,[0,0,off[2]],zs)
    if m.get("am22_cut"): exterior(path,R,mm,d,zs,m)
    print(path.name, "G1",rim["ok"],rim["edge_margin"],"cost",cost["hms"],cost["grams"],cost["changes"]+1,
          Q.sup_msg(q),q["support_bins"],flush=True)
    return q,rim,cost,d,m.get("am22",0)


if __name__=="__main__":
    path=Path(sys.argv[1])
    q,rim,cost,d,axis=screen(path)
    old,_,_,before,_=screen(path.parent/"air9")
    delta=np.array(d["offset"])-before["offset"]
    assert np.max(abs(delta-np.array(d["rot"])[:,0]*axis))<1e-6 and before["rot"]==d["rot"]
    ok=Q.sup_ok(q) and rim["ok"] and cost["seconds"]<=38400 and cost["grams"]<=285 and cost["changes"]+1<=199
    neg=not Q.sup_ok(old) and old["support_bins"]==[1]*9+[0]
    line=(f'GATE AM22 axis {axis} {"PASS" if ok else "FAIL"} / {"NEGATIVE CONTROL OK" if neg else "CONTROL BROKEN"}: '
          f'G1 {rim["edge_margin"]}, {Q.sup_msg(q)} {q["support_bins"]}; seam9 {Q.sup_msg(old)} {old["support_bins"]}')
    print(line)
    (path/"screen.txt").write_text(line+"\n")
    assert ok and neg
