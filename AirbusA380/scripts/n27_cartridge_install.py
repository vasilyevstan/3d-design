"""Reassemble the round nose truck onto the *already installed* moving leg.

FS millimetres. Usage: python -B n27_cartridge_install.py COUPLED NEW_DIRECTORY
The lower cartridge is built on the bench, off the table, before approaching
the aircraft from below. No subtraction of one owner's material from another.
Only the designated cap ribs against their own root are interference fits.
"""
import sys
from pathlib import Path

import numpy as np

from n27_free_spin import archive, block, bounds, common, d, put, read, sha, source_mesh, tf, vol
from n27_key_backstop import build as key_pose
from n27_leg_clips import build as leg_pose


def checked(row):
    p, digest = row
    if sha(p) != digest:
        raise ValueError(f"input changed: {p}")
    return read(p)


def registered(r):
    parts = {}
    for k, obj in r["owners"].items():
        T = np.array(r["initial_full_matrix"][k])
        if "source" in obj:
            row = obj["source"]
            f = row["active"]
            m = source_mesh(f["source_path"], f["sha256"])
            T = T @ row["file_to_source_local_mm"]
        else:
            f = obj["active"]
            m = source_mesh(f["npz"], f["npz_sha"])
        parts[k] = tf(m, T)
    return parts


def registered_install(record):
    a=registered(checked(record["rig"]))
    if "remachined_j1" in record:
        j=checked(record["remachined_j1"])
        if checked(j["installed"])["rig"]!=record["rig"] or (
                record["assets"]["keeper"]!=j["assets"]["keeper"]):
            raise ValueError("different installed lower or J1")
        a["O1-fixed"]=source_mesh(*j["assets"]["intact"])
        register_closure(a,checked(record["rig"]),j)
    return a


def register_closure(parts,rig,j):
    repair=j.get("guarded_repair")
    if not repair:return
    for k,obj in repair["closure"].items():
        src=rig["owners"][k]["source"]
        T=np.asarray(rig["initial_full_matrix"][k])@src["file_to_source_local_mm"]
        if obj["original"]!=[src["active"]["source_path"],src["active"]["sha256"]] or not np.array_equal(T,obj["to_FS"]):
            raise ValueError(("foreign guarded closure",k))
        parts[k]=tf(source_mesh(*obj["file"]),T)


def run(root, out, pin_window=False, upper=None, j1=None):
    out.mkdir(parents=True, exist_ok=False)
    path = (upper or (root / "nupper57")) / "result.json"
    rec = read(path)
    g = {k: source_mesh(*v) for k, v in rec["assets"].items()}
    roll = read(root / "crown36-roll/result.json")
    C, L = map(np.array, (roll["C"], roll["L"]))
    wheel = g["wheel"].translate(C - L)
    open_root = source_mesh(*read(root / "nkey42/result.json")["released"])
    old1, old2 = [read(root / k / "result.json") for k in ("drycap1", "drycap2")]
    ribs = {k: source_mesh(*old2["assets"][k]) - source_mesh(*old1["assets"][k])
            for k in ("minus", "plus")}
    registered_parts = registered(checked(rec["rig"]))
    report_assets=dict(rec["assets"]);join={};spring_update=lambda x:x
    if j1 is not None:
        p=j1/"travel.json";article=read(p);prior=checked(article["installed"])
        if not pin_window or prior["source"]!=[str(path),sha(path)] or prior["rig"]!=rec["rig"]:
            raise ValueError("J1 does not belong to this insertion sequence")
        U=g["keeper"];D=g["released_keeper"]
        report_assets.update(keeper=article["assets"]["keeper"],released_keeper=article["assets"]["released-keeper"])
        g["keeper"],g["released_keeper"]=[source_mesh(*report_assets[k]) for k in ("keeper","released_keeper")]
        registered_parts["O1-fixed"]=source_mesh(*article["assets"]["intact"])
        register_closure(registered_parts,checked(rec["rig"]),article)
        # Preserve the measured continuous deformation of each finger.
        # Only the rigid keeper die and rib are superposed. Reconstruct
        # BOTH endpoints independently before testing the intermediate.
        sub=U-g["keeper"];web=g["keeper"]-U
        def spring_update(m):return (m-sub)+web
        def delta(a,b):return vol(a-b)+vol(b-a)
        err=max(delta(spring_update(a),b) for a,b in ((U,g["keeper"]),(D,g["released_keeper"])))
        if err>1e-7:raise ValueError(("J1 delta changes the spring course",err))
        join=dict(remachined_j1=[str(p),sha(p)])
        print(f"N installed J1: both spring end replays, max Δ {err:.4g} mm³",flush=True)
    # "host" in this wheel-field receipt is the original truck housing, not
    # the fuselage. Fork, housing, rotor, leg and keeper have replacements.
    # Stand is absent at assembly. The locking crosspin may not be omitted.
    fixed = {k: v for k, v in registered_parts.items()
             if k not in ("host", "fork", "keeper", "O1-moving", "rotor0", "stand")}
    strokes = []

    def stroke(name, moving, obstacles, start, end, bare=None):
        start, end = map(np.array, (start, end))
        length = np.linalg.norm(end - start)
        n = max(1, int(np.ceil(length / .05)))
        # Cull using the full swept AABB, never just the start point.
        vals = {}
        for mk, actual in moving.items():
            for ok, obstacle in obstacles.items():
                m = bare.get((mk, ok), actual) if bare else actual
                bb = bounds(m)
                lo, hi = bb[0]+np.minimum(start,end), bb[1]+np.maximum(start,end)
                if np.any(np.minimum(hi, bounds(obstacle)[1]) <= np.maximum(lo, bounds(obstacle)[0])):
                    continue
                for i in range(n+1):
                    delta = start+(end-start)*(i/n)
                    x = common(m.translate(delta), obstacle)
                    pair = f"{mk}/{ok}"
                    if pair not in vals or vals[pair][0] < x:
                        vals[pair] = [x, i/n, delta]
        worst = max((v[0] for v in vals.values()), default=0.)
        strokes.append(dict(step=name, intervals=n, step_mm=length/n, peak_mm3=worst,
                            pairs=vals, start=start, end=end))
        print(f"N install {name}: max {worst:.9g} mm³; "
              f"{[(k,round(v[0],6)) for k,v in vals.items() if v[0]>1e-7]}", flush=True)

    fork = g["fork"]
    pin=fixed["crosspin"]
    mach=None
    if pin_window:
        # A local portal through ONE fork cheek for the existing rectangular
        # crosspin. Its seated lands stay on the inside of the original pin
        # end. The final upper keeper, seated *after* the pin, closes the port.
        original=fork
        window=d.md.Manifold.batch_hull([pin,pin.translate([0,6.,0])]).trim_by_plane([0,1,0],1.42)
        if window.is_empty():raise ValueError("crosspin lost its registered end")
        window=window.minkowski_sum(block([0,0,0],[.32,.02,.32]))
        # A part can clear both ends of a flexure and foul it halfway.
        # Take the positively swept finger only, restricted to the two
        # witnessed leading-edge cheeks, with a .15 mm guard on each side.
        swept=key_pose(root,root/"crown36",None,True,True,True,swept_tool=True)
        edge=block([9.25,0.,4.],[1.16,2.9,1.58])
        tool=(swept^edge).minkowski_sum(block([0,0,0],[.30]*3))
        fork=source_mesh(*archive(out/"fork.npz",original-window-tool))
        nc=max(common(pin.translate([0,t,0]),original) for t in np.arange(0,6.01,.05))
        capper=max(common(pin.translate([0,t,0]),g["keeper"]) for t in np.arange(0,5.01,.05))
        if nc<.05 or capper<.20 or len(d.bits(fork))!=1:raise ValueError((nc,capper))
        mid=key_pose(root,root/"crown36",None,True,True,True,pose=.60)
        spring_nc=common(original-window,mid)
        if spring_nc<.0002:raise ValueError(("missing mid-stroke witness",spring_nc))
        mach=dict(removed_mm3=vol(original-fork),closed_window_NC=nc,retained_by_upper_X=capper,
                  unrelieved_finger_NC=spring_nc,spring_rework=vol((original-window)^tool))
        print(f"NEGATIVE CONTROL OK filled finger relief {spring_nc:.8f} mm³ at 60% travel")
        print(f"NEGATIVE CONTROL OK filled side-entry {nc:.6f}; intact upper blocks escape {capper:.6f} mm³")
        fixed.pop("crosspin")
    stroke("nest root in fork", {"root":g["root"] if pin_window else open_root}, {"fork":fork}, [0,0,-8], [0,0,0])
    stroke("wheel first", {"wheel":wheel}, {"fork":fork, "root":open_root}, [0,0,-5], [0,0,0])
    bench = dict(fork=fork, root=open_root, wheel=wheel)
    for name, sg in (("minus",-1), ("plus",1)):
        exempt = {(name,"root"):g[name]-ribs[name]}
        stroke(f"{name} axial", {name:g[name]}, bench, [-.31,sg*6.,0], [-.31,0,0], exempt)
        stroke(f"{name} key", {name:g[name]}, bench, [-.31,0,0], [0,0,0], exempt)
        bench[name] = g[name]
    bench["root"] = g["root"]
    if pin_window:
        stroke("pin through open fork cheek",{"pin":pin},bench,[0,6.,0],[0,0,0])
        bench["crosspin"]=pin
    # This is the assembly direction relative to an immobile aircraft. The
    # earlier "lower the complete keeper" check was not this installation.
    stroke("complete lower cartridge upwards", bench, dict(**fixed, upper=g["released_keeper"]),
           [0,0,-9], [0,0,0])
    stroke("latched", bench, dict(**fixed, upper=g["keeper"]), [0,0,0], [0,0,0])
    components = {k:len(d.bits(part)) for k,part in {**bench,"upper":g["keeper"]}.items()}
    flex={}
    if pin_window:
        spring_pre={"fork":fork,"wheel":wheel}
        spring_post={**spring_pre,**{k:g[k]-ribs[k] for k in ribs}}
        nose_set={**fixed,**bench}
        for label,fun,compare,ob in (
            ("key",lambda u:key_pose(root,root/"crown36",None,True,True,True,pose=u),
             [g["root"],open_root],spring_post),
            ("upper",lambda u:spring_update(leg_pose(root,root/"nslide50",None,True,True,True,True,True,pose=u,heel_rise=rec.get("heel_rise",0.))),
             [g["keeper"],g["released_keeper"]],nose_set)):
            vals={};delta0=[]
            # Registration of the two independently reconstructed spring endpoint
            # meshes must hold before intermediates may be credited.
            for idx,u in enumerate(np.linspace(0,1,16)):
                obj=fun(float(u))
                if idx in (0,15):
                    actual=compare[int(idx>0)]
                    delta0.append(vol(obj-actual)+vol(actual-obj))
                for k,v in ob.items():
                    # The integral upper journal/lock interfaces already have
                    # their own fit gates. Only *newly moved finger* material
                    # is in those fixed pairs; test the complete upper against
                    # each separate member of the removable lower cartridge.
                    tested=obj if label=="key" or k in bench else obj-compare[0]
                    hit=common(tested,v)
                    if k not in vals or hit>vals[k][0]:vals[k]=[hit,float(u)]
            if max(delta0)>1e-6:raise AssertionError((label,"spring rebuild mismatch",delta0))
            flex[label]=dict(endpoint_delta_mm3=delta0,pairs=vals)
            print(f"N {label} spring peak {max(v[0] for v in vals.values()):.8g} mm³",flush=True)
    bad = common(wheel.translate([0,0,-1.]), g["plus"]+g["minus"])
    # A misplaced cap is also tested against the actual fork (not its bore
    # or the already-accepted press rib).
    mis = common(g["plus"].translate([.15,0,0]),fork)
    if min(bad,mis) <= .001:
        raise AssertionError(("insensitive installation controls",bad,mis))
    print(f"NEGATIVE CONTROL OK wheel after caps {bad:.6f}; malregistered cap/fork {mis:.6f} mm³")
    ok = (all(v["peak_mm3"]<1e-7 for v in strokes) and all(v==1 for v in components.values())
          and all(v[0]<1e-7 for z in flex.values() for v in z["pairs"].values()))
    if mach:
        # Standard mesh receipt for the installed-cell solver. Neither the old
        # 29-equation screen nor any F7 load result is transported to this fork.
        put(out/"result.json",dict(source=[str(path),sha(path)],assets={**report_assets,
            "fork":[str(out/"fork.npz"),sha(out/"fork.npz")]},rig=rec["rig"],window=mach,**join))
    put(out/"installation.json", dict(article=[str(path),sha(path)], rig=rec["rig"], components=components,
        C=C,L=L,declared_ribs_mm3={k:common(g[k],g["root"]) for k in ribs},strokes=strokes,
        wrong_order_mm3=bad,wrong_register_mm3=mis,passes_tested_strokes=ok,
        window=mach,flex=flex,**join,scope="Registered insertion at <= .05 mm, off stand. See flex for sampled release. Outer airframe skin, reach, load and slice are separate gates."))
    return ok


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("coupled","dest"):p.add_argument(name,type=Path)
    p.add_argument("--pin-window",action="store_true");p.add_argument("--upper",type=Path);p.add_argument("--j1",type=Path)
    a=p.parse_args()
    sys.exit(0 if run(a.coupled.resolve(),a.dest.resolve(),a.pin_window,a.upper.resolve() if a.upper else None,
                      a.j1.resolve() if a.j1 else None) else 1)
