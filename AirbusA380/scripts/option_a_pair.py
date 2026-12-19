"""Reopen the measured Option A correction. No source file, printer or UI is written.

python -B option_a_pair.py SOURCE_RUN1 FAMILY_WORKSPACE NEW_RUN {issue,motion,targets,locks,fixed}
Run `issue` first with a nonexistent NEW_RUN. Other commands write exclusive receipts.
Input poses are native aircraft FS mm, *not* Blender metres or the stand frame.
"""
import csv
import hashlib
import importlib.util
import itertools
import json
import math
import os
import sys
from functools import lru_cache
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation

sys.dont_write_bytecode = True
MIR = {"R": np.eye(4), "L": np.diag([1., -1., 1., 1.])}
I = np.eye(4)
FP = 0.00006  # conservative FS mm numerical reserve in interval checks


def read(p):
    return json.loads(Path(p).read_bytes())


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def enc(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, Path):
        return str(x)
    raise TypeError(type(x))


def put(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("x") as f:
        json.dump(x, f, default=enc, indent=1, allow_nan=False)
        f.write("\n")


def pure_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def tr(v):
    M = I.copy()
    M[:3, 3] = v
    return M


def xyz(v, M):
    return np.asarray(v) @ M[:3, :3].T + M[:3, 3]


def rot(p, axis, degrees):
    n = np.asarray(axis)
    M = tr(p)
    M[:3, :3] = Rotation.from_rotvec(n / np.linalg.norm(n) * np.deg2rad(degrees)).as_matrix()
    return M @ tr(-np.asarray(p))


def frame(r, t, n):
    if n == "mount":
        return I
    if n == "slave":
        return rot(r["A2"], r["axis"], t * r["angle"])
    R = rot(r["A1"], r["axis"], t * r["angle"])
    return R if n == "drive" else tr(xyz(r["B1"], R) - r["B1"])


def tf(m, M):
    return m.transform(np.ascontiguousarray(M[:3], dtype=float))


def vv(m):
    return np.asarray(m.to_mesh64().vert_properties)[:, :3]


def bounds(m):
    return np.asarray(m.bounding_box()).reshape((2, 3))


def vol(m):
    if m.status() != md.Error.NoError:
        raise ValueError(f"invalid boolean: {m.status()}")
    return max(0., m.volume())


def union(seq):
    return md.Manifold.batch_boolean(list(seq), md.OpType.Add)


def hull(a, b):
    return md.Manifold.batch_hull([a, b])


def distance(a, b, cap=8.):
    L, H = bounds(a), bounds(b)
    if np.linalg.norm(np.maximum(0., np.maximum(L[0]-H[1], H[0]-L[1]))) >= cap:
        return float(cap)
    return a.min_gap(b, cap)


def common(a, b):
    if np.any(np.minimum(bounds(a)[1], bounds(b)[1]) <= np.maximum(bounds(a)[0], bounds(b)[0])):
        return 0.
    return vol(a ^ b)


def witness(a, b, cap=8.):
    v = common(a, b)
    return dict(raw_mm=0. if v > 1e-8 else distance(a, b, cap), common_mm3=v,
                box_FS_mm=bounds(a ^ b) if v > 1e-8 else None, cap_mm=cap)


@lru_cache(None)
def source_mesh(file, digest):
    path = Path(file)
    assert sha(path) == digest, path
    if path.suffix.lower() == ".npz":
        with np.load(path, allow_pickle=False) as d:
            v, f = d["v"], d["f"]
    else:
        s = trimesh.load_mesh(path)
        v, f = s.vertices, s.faces
    m = md.Manifold(md.Mesh64(np.ascontiguousarray(v, dtype=float), np.ascontiguousarray(f, dtype=np.uint64)))
    assert vol(m) > 0., path
    return m


def archive(p, m):
    """Keep double precision and connectivity, including coincident but distinct vertices."""
    d = m.to_mesh64()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("xb") as f:
        np.savez_compressed(f, v=np.asarray(d.vert_properties)[:, :3], f=d.tri_verts)
    row = [str(p), sha(p)]
    reread = source_mesh(*row)
    assert abs(vol(m)-vol(reread)) < 0.000001, p
    return row


def interval(measure, speed, goal=.15, cap=8., maxdepth=16):
    """Stationary obstacle versus a continuous curve; distances are actual or conservative.
    A failed bound on an enclosing solid is not evidence that the actual solids meet.
    """
    samples = {}

    def at(t):
        if t not in samples:
            samples[t] = float(measure(t, cap))
        return samples[t]

    at(0.); at(1.)
    q, cells = [(0., 1., 0)], []
    while q:
        lo, hi, depth = q.pop()
        mid = (lo + hi) / 2
        gap = at(mid)
        lb = max(0., gap - speed * (hi-lo) / 2 - FP)
        if lb >= goal or gap < goal or depth >= maxdepth:
            cells.append([lo, hi, lb])
        else:
            q.extend(((mid, hi, depth+1), (lo, mid, depth+1)))
    lower = min(a[2] for a in cells)
    return dict(lower_raw_mm=lower, lower_after_005_mm=lower-.05, pass_bound=lower >= goal,
                attained_or_cover_min=list(min(samples.items(), key=lambda p:p[1])), speed_mm_per_t=speed,
                goal_raw_mm=goal, cap_mm=cap, samples=sorted(samples.items()), intervals=cells)


class Kit:
    def __init__(self, src, work, out):
        self.src, self.work, self.out = map(lambda p:Path(p).resolve(), (src, work, out))
        assert self.src not in self.out.parents and self.out != self.src
        os.environ["A380_W_SELECTION"] = "W-M85"
        self.ap = {u:pure_module(self.work/u/f"interface_{u.lower()}.py", f"optionA_{u}") for u in "WB"}
        self.P = {u+h:self.ap[u].parts(h) for h in "RL" for u in "WB"}
        self.R = {g:self.ap[g[0]].route(g[1]) for g in self.P}
        self.labels = [g+":"+n for g, p in self.P.items() for n in p]
        self.saved = read(self.src/"inspection/scenes.json")
        self.oldR = read(self.src/"selected.json")
        self.oldparts = {x["owner"]:x for x in self.saved["scenes"][1]["objects"] if x["col"] != "door"}
        doorref = read(self.src/"assembly/physical.json")["doors"]
        assert sha(doorref["path"]) == doorref["sha256"]
        d = read(doorref["path"])
        self.doors = {"door"+z["hand"]+":"+z["name"]:z for z in d["assets"] if z["variant"] == d["default_variant"]}
        self.schedules = read(self.src/"motion.json")["schedules"]
        self.frozen = read(self.src/"seated-interface.json")["fixed_FS"]
        self.hosts = read(self.src/"bay/receipt.json")["hands"]
        assert len(self.labels) == 36 and len(self.doors) == 6 and self.ap["W"].variant() == "W-M85"
        self.assets = {}
        self.rows = {}
        if (self.out/"issued.json").exists():
            j = read(self.out/"issued.json")
            for f, h in j["dependencies"].items():
                assert sha(f) == h, f
            self.assets = j["assets"]
            self.rows = j["rows"]

    def motion_matrix(self, label, t):
        g, n = label.split(":")
        h = g[1]
        m = frame(self.R[g], t, n)
        return m if g[0] == "W" else MIR[h] @ m @ MIR[h]

    def door_matrix(self, label, f, b):
        z = self.doors[label]
        M = np.array(z["transforms"]["flight"])
        if not z["role"].startswith("moving"):
            return M
        if b == 0:
            f = z.get("down_fraction", 0.) + (1.-z.get("down_fraction", 0.))*f
        k = z["motion"]
        return M @ rot(k["axis"], k.get("direction", [1., 0., 0.]), k["opening_deg"]*f)

    @lru_cache(maxsize=2400)
    def part(self, label, t, stroke=None):
        g, n = label.split(":")
        if n == "mount" and stroke not in (0., 1., None):
            return self.ap[g[0]].mount(g[1], float(stroke))
        entry = self.rows[label]
        if n == "mount" and stroke == 1.:
            entry = entry["released"]
        key, local = entry["n"], np.asarray(entry["T"])
        return tf(source_mesh(*self.assets[key]), self.motion_matrix(label, t) @ local)

    @lru_cache(maxsize=1000)
    def door(self, label, f, b):
        z = self.doors[label]
        return tf(source_mesh(z["path"], z["sha256"]), self.door_matrix(label, f, b))

    def oldpart(self, label, t, released=False):
        g, n = label.split(":")
        z = self.oldparts[label]
        nm = z["n"].replace("latched", "released") if released else z["n"]
        return tf(source_mesh(*self.saved["assets"][nm]),
                  MIR[g[1]] @ frame(self.oldR[g[0]], t, n) @ MIR[g[1]] @ np.array(z["M"]))

    def state(self, w, b, f, s):
        return {k:self.part(k, w if k.startswith("W") else b, float(s == "released") if k.endswith(":mount") else None)
                for k in self.labels} | {k:self.door(k, f, 0. if b == 0. else 1.) for k in self.doors}

    def placements(self, w, b, f, s):
        out = []
        for lab in self.labels:
            g, n = lab.split(":")
            e = self.rows[lab]
            if n == "mount" and s == "released":
                e = e["released"]
            out.append(dict(n=e["n"], M=self.motion_matrix(lab, w if g[0] == "W" else b) @ np.asarray(e["T"]),
                            col="key" if n == "mount" else g[0], hand=g[1], owner=lab, root_state=s))
        for k, z in self.doors.items():
            out.append(dict(n="B-"+z["id"], M=self.door_matrix(k, f, b), col="door",
                            hand=z["hand"], owner=z["id"], command=f))
        return out

    @lru_cache(None)
    def fixed(self, n):
        z = self.frozen[n]
        return source_mesh(z["path"], z["sha256"])

    @lru_cache(None)
    def host(self, h, k="opened"):
        z = self.hosts[h][k]
        return source_mesh(z["path"], z["sha256"])

    @lru_cache(None)
    def rate(self, label):
        g, n = label.split(":")
        r, m = self.R[g], self.P[g][n]
        if n == "mount":
            return 0.
        flip = MIR[g[1]][:3, :3] if g[0] == "B" else np.eye(3)
        axis = np.array(r["axis"]); axis /= np.linalg.norm(axis)
        if n in ("drive", "slave"):
            off = vv(m) @ flip - r["A1" if n == "drive" else "A2"]
        else:
            off = np.asarray(r["B1"]) - r["A1"]
        return math.radians(abs(r["angle"])) * np.linalg.norm(np.cross(off, axis), axis=-1).max() + FP

    @lru_cache(None)
    def cover(self, group):
        """Ground owner covering any independent release stroke, with no hull across open air between owners."""
        u, h = group
        a = self.ap[u]
        f, e = a.features(h, 0.), a.features(h, 1.)
        if u == "B":
            dv = np.asarray(read(self.work/u/"selected.json")["hands"][h]["flex"]["stroke_vec"])
            seq = [f[k] for k in ("base", "down-stop", "up-stop")]
            seq.extend(hull(f[k], e[k]) for k in ("carrier", "dog"))
            seq.append(hull(f["leaf"], f["leaf"].translate(dv)))
        else:
            d = read(self.work/u/"selection.json")["actuator"]; dv = MIR[h][:3,:3] @ d["stroke_vector"]
            err = .5*d["thickness"]*1.5*np.linalg.norm(dv)/d["length"] + .0002
            flex = hull(f["flexure"], f["flexure"].translate(dv))
            flex = flex.minkowski_sum(md.Manifold.cube([2*err]*3, True))
            seq = [f[k] for k in ("core", "guide", "post", "rail", "passive-seat", "down-stop", "up-stop")]
            seq += [flex, hull(f["selector"], e["selector"]), hull(f["dog"], e["dog"])]
        return union(seq)

    def issue(self):
        self.out.mkdir(parents=True, exist_ok=False)
        deps = {str(self.src/n):sha(self.src/n) for n in ("SHA256SUMS", "source-seals.json", "motion.json", "selected.json",
                "inspection/scenes.json", "inspection/A380-five-unit-OptionA-run1-HOLD.blend", "bay/receipt.json", "seated-interface.json")}
        for u, f in (("W","selection.json"), ("B","selected.json")):
            for file in ("HANDOFF.json", f, "interface_"+u.lower()+".py"):
                p = self.work/u/file; deps[str(p)] = sha(p)
        if (self.work/"B/native.py").exists():
            native=self.work/"B/native.py";deps[str(native)]=sha(native)
            for h in read(self.work/"B/selected.json")["hands"].values():
                for rel in {*h["parts"].values(), *h["features"].values(), *h["whole_states"].values()}:
                    p=self.work/"B"/rel;deps[str(p)]=sha(p)
        assert sha(self.src/"DECISION.json") == "1604c3b3d4906068d2fd2f7daaa470332431ab0c71c625b184352e92dcb3b210"
        receipt, max_residual = {}, 0.
        for label in self.labels:
            g, n = label.split(":"); u, h = g
            m = self.P[g][n]; row = self.oldparts[label]
            unchanged = n not in (("mount", "drive") if u == "W" else ("mount", "drive", "yoke", "slave"))
            if unchanged:
                # Retain exact issued bytes and native placement, never re-triangulate a historical truck.
                base, local, asset = row["n"], row["M"], self.saved["assets"][row["n"]]
            else:
                base, local = g+" "+n+" down-FS", I
                asset = archive(self.out/"cad"/(g+"-"+n+".npz"), m)
            self.assets[base] = asset; self.rows[label] = dict(n=base, T=local)
            fresh = tf(source_mesh(*asset), np.asarray(local))
            v = vol(fresh-m) + vol(m-fresh)
            max_residual = max(max_residual, v)
            assert v < .00004, (label, v)
            receipt[label] = dict(immutable_file=unchanged, sha256=asset[1], interchange_symmetric_difference_mm3=v)
            if n == "mount":
                nr = g+" mount released"; self.assets[nr] = archive(self.out/"cad"/(g+"-released.npz"), self.ap[u].mount(h, 1.))
                self.rows[label]["released"] = dict(n=nr, T=I)
        for k, z in self.doors.items():
            assert sha(z["path"]) == z["sha256"]
            self.assets["B-"+z["id"]] = [z["path"], z["sha256"]]
        put(self.out/"issued.json", dict(rows=self.rows, assets=self.assets, routes=self.R, receipt=receipt, dependencies=deps,
            convention="W route and meshes handed; B meshes handed, canonical B frame conjugated once. Native DOWN FS mm."))
        print("ISSUED 36 main owners, 4 distinct released roots, 6 retained door owners. Max interchange mm3", max_residual, flush=True)

    def motion(self):
        rows, seen, feed = {}, {}, []
        for poses in self.schedules.values():
            for w,b,f,s in poses:
                key = (w,b,f,s)
                if key in seen: continue
                seen[key] = len(feed); z = self.state(*key); feed.append(dict(command=key, objects=self.placements(*key)))
                scene = [(k,m,*bounds(m)) for k,m in z.items()]
                for (n,a,l,h),(p,bm,L,H) in itertools.combinations(scene, 2):
                    lab = n+" / "+p
                    rec = rows.setdefault(lab, dict(peak_mm3=0., gap_capped=.9, gap_pose=None, hit_pose=None))
                    lob, hib = np.maximum(l,L), np.minimum(h,H)
                    sep = np.linalg.norm(np.maximum(0.,lob-hib))
                    canhit = np.prod(np.maximum(0.,hib-lob)) > max(1e-10,rec["peak_mm3"])
                    if not canhit and sep>=rec["gap_capped"]: continue
                    v = common(a,bm) if canhit else 0.
                    if v>rec["peak_mm3"]+1e-9:
                        rec.update(peak_mm3=v, hit_pose=key, FS_box=bounds(a^bm))
                    if sep<rec["gap_capped"]:
                        gap = 0. if v>1e-9 else distance(a,bm,rec["gap_capped"])
                        if gap<rec["gap_capped"]-1e-10:
                            rec.update(gap_capped=gap, gap_pose=key)
        assert len(seen)==147 and len(rows)==861
        foreign = {k:v for k,v in rows.items() if {a[0] for a in k.split(" / ")}=={"W","B"}}
        worst = max(foreign, key=lambda x:foreign[x]["peak_mm3"])
        wr = foreign[worst]; print("INTEGRATED",len(seen),"poses,",len(rows)*len(seen),"pair visits. Worst foreign",worst,wr,flush=True)
        peaks = {}
        for cat, select in (("foreign",foreign), ("W-own",{k:v for k,v in rows.items() if all(n.startswith("WR:") for n in k.split(" / "))}),
                            ("doors",{k:v for k,v in rows.items() if "door" in k and any(n.startswith(("W","B")) for n in k.split(" / "))})):
            k=max(select,key=lambda n:select[n]["peak_mm3"]); v=select[k]
            if v["peak_mm3"]<=1e-7: continue
            a,b=k.split(" / "); ms=self.state(*v["hit_pose"]); m=ms[a]^ms[b]
            peaks[cat]=dict(label=k,**v,solid=archive(self.out/"witness"/(cat+".npz"),m))
        put(self.out/"motion.json",dict(full_pairs=rows,schedules=self.schedules,poses=len(seen),visits=len(rows)*len(seen),witness=peaks,
                scope="All pairs, including designed contacts. A sampled zero is not interval clearance. No gear withdrawn from the test."))
        put(self.out/"states.json",dict(issued_sha=sha(self.out/"issued.json"),schedules=self.schedules,poses=feed))
        return rows

    def targets(self):
        controls, exact, bounded, feature = {}, {}, {}, {}
        for h in "RL":
            w, b = "W"+h, "B"+h
            for key, n, t, released in (("front-tyre flight","rotor0",1.,False), ("drive witness","drive",.15625,True)):
                a,z=self.oldpart(w+":mount",0.,released),self.oldpart(b+":"+n,t)
                nc=witness(a,z)
                assert abs(nc["common_mm3"]-(17.694577 if n=="rotor0" else 5.632371))<.00005
                controls[h+" "+key]=nc
                m=self.part(w+":mount",0.,float(released)); p=self.part(b+":"+n,t)
                exact[h+" "+key]=witness(m,p)
                feature[h+" "+key]={k:witness(v,p) for k,v in self.ap["W"].features(h,float(released)).items()
                                        if k in ("core","guide","selector","up-stop","down-stop","dog","bearing")}
                cover=self.cover(w);lab=b+":"+n
                bounded[h+" W ground/all release vs B "+n]=interval(lambda t,c:distance(cover,self.part(lab,t),c),self.rate(lab))
            for label, obs, goal in (("yoke / B ground/all release",self.cover(b),1.799838),
                                     ("yoke / rail",self.ap["W"].features(h)["rail"],.1719008)):
                lab=w+":yoke"; exact[h+" "+label+" FLIGHT"]=witness(self.part(lab,1.),self.part(b+":mount",0.,0.) if "B ground" in label else obs)
                c1=interval(lambda t,c:distance(obs,self.part(lab,t),c),self.rate(lab),goal=goal)
                bounded[h+" "+label]=c1
                if not c1["pass_bound"]:
                    bounded[h+" "+label+" running floor"]=interval(lambda t,c:distance(obs,self.part(lab,t),c),self.rate(lab))
            controls[h+" old-wheel restored without old root"]=witness(self.part(w+":mount",0.,0.),self.oldpart(b+":rotor0",1.))
            assert distance(self.part(b+":rotor0",1.),self.oldpart(b+":rotor0",1.))<1e-5
        oldl=self.oldpart("BL:slave",1.); oldr=self.oldpart("BR:slave",1.)
        controls["B opposed followers at flight"]=witness(oldr,oldl)
        assert abs(controls["B opposed followers at flight"]["common_mm3"]-17.972470)<.00001
        exact["B opposed followers at flight"]=witness(self.part("BR:slave",1.),self.part("BL:slave",1.))
        # Exact continuum, independent left/right crank progress: extremize y
        # of every real follower vertex under Rodrigues rotation, not endpoints.
        sides={}
        for h in "RL":
            l="B"+h+":slave";r=self.R[l[:2]];p=np.asarray(r["A2"]); a=np.asarray(r["axis"]);a/=np.linalg.norm(a)
            v=vv(self.part(l,0.))@MIR[h][:3,:3]-p
            center=(v@a)[:,None]*a;co=(v-center)[:,1];si=np.cross(a,v)[:,1];end=np.deg2rad(r["angle"])
            angles=np.arctan2(si,co)+np.pi
            angles=np.mod(angles,2*np.pi);angs=np.where(angles<=end,angles,0.)
            lo=np.minimum.reduce([co,co*np.cos(end)+si*np.sin(end),co*np.cos(angs)+si*np.sin(angs)])+p[1]+center[:,1]
            sides[h]=float(lo.min())
        lower=sum(sides.values())-FP
        bounded["B opposed followers independent"]=dict(after005_mm=lower-.05,raw_lower_mm=lower,min_signed_absY=sides,pass_bound=lower>=.15)
        controls["wrong-hand follower reused at DOWN"]=common(self.part("BR:slave",0.),self.part("BR:slave",0.))
        assert controls["wrong-hand follower reused at DOWN"]>10.
        put(self.out/"targets.json",dict(baseline_controls=controls,actual=exact,continuous=bounded,W_package_attribution=feature))
        print("TARGETS",[(k,round(v["common_mm3"],6),round(v["raw_mm"],6)) for k,v in exact.items()],flush=True)
        print("CONTINUOUS",[(k,round(v.get("lower_after_005_mm",v.get("after005_mm")),6),v["pass_bound"]) for k,v in bounded.items()],flush=True)
        print("NEGATIVE CONTROL OK old front tyres, old followers, old transit W/drive, wrong hand",flush=True)


def cli():
    if len(sys.argv)!=5: raise SystemExit(__doc__)
    s,w,o,cmd=sys.argv[1:];kit=Kit(s,w,o)
    if cmd not in ("issue","motion","targets"): raise SystemExit("unknown measurement")
    getattr(kit,cmd)()


if __name__=="__main__":
    cli()
