"""A14 exact bead and Euclidean CAD-member ray intersections (body frame, mm)."""
import ctypes as ct
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import manifold3d as md
import numpy as np
import shapely as sh
from scipy import ndimage

import n7_u10_insert as m


NAMES = ("flange", "cylinder", "tenon_fill", "brace", "bta", "unattributed", "mouth")
FLANGE, CYLINDER, TENON, BRACE, BTA, UNKNOWN, MOUTH = range(len(NAMES))
STAIR, RADIUS, MOUTH_R, GROW, ATTR = 7.923, .025, 1.605, .12, .90
FPTR = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
LIB = None


def library():
    global LIB
    if LIB is None:
        src = Path(__file__).with_name("solid_ray.cpp")
        # A fresh compiler output per process avoids stale binaries and concurrent races.
        with tempfile.TemporaryDirectory(prefix="r3-solid-") as tmp:
            dest = Path(tmp)/"solid.so"
            subprocess.run(["c++", "-std=c++17", "-O3", "-shared", "-fPIC",
                            str(src), "-o", str(dest)], check=True)
            LIB = ct.CDLL(str(dest))
        LIB.solid_build.argtypes = [FPTR, ct.c_int, ct.c_double]
        LIB.solid_build.restype = ct.c_void_p
        LIB.solid_free.argtypes = [ct.c_void_p]
        LIB.solid_length.argtypes = [ct.c_void_p, FPTR, ct.c_int, FPTR]
        LIB.solid_length.restype = None
    return LIB


class Solid:
    def __init__(self, mesh):
        triangles = np.ascontiguousarray(m.GT.tris(mesh), dtype=np.float64)
        # Keep whole member meshes: artificial open crop planes are not CAD surfaces.
        self.triangles = triangles
        self.lib = library()
        self.raw = self.lib.solid_build(triangles, len(triangles), 0.)
        self.grown = self.lib.solid_build(triangles, len(triangles), GROW)

    def lengths(self, rays, grown=True):
        rays = np.ascontiguousarray(rays, dtype=np.float64)
        out = np.empty(len(rays))
        self.lib.solid_length(self.grown if grown else self.raw, rays, len(rays), out)
        return out

    def __del__(self):
        self.lib.solid_free(self.raw)
        self.lib.solid_free(self.grown)


def pair(run, host):
    lo, _ = run
    return next((max(lo, a) for a, b in host if b > lo+1e-8), np.nan)


def grid(bounds, step, phase):
    xmin, ymin, xmax, ymax = bounds
    x = np.arange(np.floor(xmin/step)*step+phase[0], xmax+step, step)
    y = np.arange(np.floor(ymin/step)*step+phase[1], ymax+step, step)
    x, y = np.meshgrid(x, y)
    return np.c_[x.ravel(), y.ravel()], x.shape


def kernel(step):
    q = np.arange(-int(np.ceil(RADIUS/step)), int(np.ceil(RADIUS/step))+1)*step
    x, y = np.meshgrid(q, q)
    return x*x+y*y <= RADIUS**2+1e-12, np.c_[x.ravel(), y.ravel()]


def erosion(mask, shape, step):
    return ndimage.binary_erosion(mask.reshape(shape), structure=kernel(step)[0]).ravel()


def bounds_box(lo, hi):
    lo, hi = np.array(lo), np.array(hi)
    return md.Manifold.cube(tuple(hi-lo)).translate(tuple(lo))


class Full:
    def __init__(self, a, probe, unit, intervals):
        self.a, self.p, self.unit, self.intervals = a, probe, unit, intervals
        self.socket = np.array(m.C.HOSTS[unit.split("-")[0]][:2])
        self.files = {}
        self.info = json.loads((a.units/"units.json").read_text())[unit]
        sign = 1 if unit.startswith("BR") else -1
        forder = (0, 10.0) if sign > 0 else (-10.0, 0)
        oorder = (10.0, 100.) if sign > 0 else (-100., -10.)

        def read(root, label, required=True):
            path = a.units/root/f"{unit}-{label}.npz"
            if not path.exists():
                if required:
                    raise ValueError(f"missing frozen CAD member {path}")
                return md.Manifold()
            self.files[label] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            return m.GT.mload(path, probe.off)

        seat = read("u9members", "seat")
        white = read("parts", "white")
        cap = read("u9members", "cyltop")
        brace = read("u9members", "brace")
        bta = read("u9members", "bta")
        raw_lip = seat ^ bounds_box((120., forder[0], probe.zu-.03), (160., forder[1], probe.zf))
        self.lip_poly = m.GT.footprint(m.GT.tris(raw_lip))
        self.domain = self.lip_poly.buffer(.30)
        zs = self.info["u11b"]["fill_top_cad"]+probe.off
        zb = self.info["u11b"]["fill_bbox"][2]+probe.off
        zc = zb+.30
        # Reconstruct the constructive fill from the frozen seat slice plus
        # the same raked cylinder, using the builder's exact axis and segmentation.
        axis = np.asarray(self.info["u"])
        pivot = np.asarray(self.info["P"])+[0,0,probe.off]
        norm = np.array([axis[2], 0., -axis[0]])
        s0, s1 = (5.-pivot[2])/axis[2], (10.-pivot[2])/axis[2]
        radius = self.info["u11"]["cyl_r"]
        rc = md.Manifold.cylinder(s1-s0, radius, radius, 64).transform(
            np.c_[norm, [0.,1.,0.], axis, pivot+s0*axis])
        section = seat.slice(zs) ^ md.CrossSection([[(120.,oorder[0]),(160.,oorder[0]),
                                                     (160.,oorder[1]),(120.,oorder[1])]])
        fill = md.Manifold.extrude(section, zs-zb).translate((0,0,zb)) ^ rc
        self.fill_replay = dict(reconstructed_mm3=float(fill.volume()), declared_mm3=self.info["u11b"]["fill_vol"])
        if abs(fill.volume()-self.info["u11b"]["fill_vol"]) > 1e-4:
            raise ValueError(f"{unit} reconstructed tenon fill disagrees with frozen metadata: {self.fill_replay}")
        core = rc ^ bounds_box((140., -20., 4.), (155., 20., zc))
        cylinder = (white ^ core) + cap
        self.volumes = {n:float(v.volume()) for n,v in
                        zip(NAMES,(raw_lip,cylinder,(seat-raw_lip)+fill,brace,bta))}
        self.solids = [Solid(v) for v in (raw_lip, cylinder, (seat-raw_lip)+fill, brace, bta)]
        if getattr(a,"old_disc_audit",False):
            self.white_cad_solid=Solid(white)

    def classify(self, rays):
        if not len(rays):
            return np.empty(0, np.int8), np.empty((0, 5))
        length = rays[:,3]-rays[:,2]
        frac = np.clip(np.array([s.lengths(rays)/length for s in self.solids]).T, 0, 1)
        classes = np.argmax(frac, axis=1).astype(np.int8)
        best = frac[np.arange(len(frac)), classes]
        ties = (np.abs(frac-best[:,None]) < 1e-7) & (frac >= ATTR-1e-9)
        idx = np.flatnonzero(ties.sum(1) > 1)
        if len(idx):
            raw = np.array([s.lengths(rays[idx], grown=False)/length[idx] for s in self.solids]).T
            # Max grown coverage first; exact undilated coverage breaks ties.
            raw = np.where(ties[idx], np.round(raw, 8), -1)
            classes[idx] = np.argmax(raw, axis=1)
        classes[best < ATTR-1e-9] = UNKNOWN
        # A13 continuity means this very stock interval overlaps the original
        # leg below 7.923; a detached lip merely *located* below it is not the leg.
        below = np.flatnonzero(rays[:,2] < np.minimum(STAIR, rays[:,3])-1e-7)
        if len(below):
            low = rays[below].copy()
            low[:,3] = np.minimum(STAIR, low[:,3])
            continuous = self.solids[CYLINDER].lengths(low, grown=False) > 1e-6
            classes[below[continuous]] = CYLINDER
        return classes, frac

    def measure(self, xy, stock=None, force_domain=False, drop=0., patch=None, plant=False):
        p = self.p
        xy = np.reshape(xy, (-1, 2))
        stock = p.white if stock is None else stock
        n = len(xy)
        # A floating-point tie on the closed domain edge is still in-domain.
        xy_pts=sh.points(xy)
        valid = sh.covers(self.domain, xy_pts)
        valid |= sh.dwithin(self.domain,xy_pts,1e-9)
        mouth = np.linalg.norm(xy+p.shift-self.socket, axis=1) <= MOUTH_R
        bend = p.slope*np.maximum(np.abs(xy[:,1])-p.y_hinge, 0.)
        zu, zf = p.zu+bend, p.zf+bend
        bottom = zu-1.
        vals = np.full(n, np.nan)
        low_flange, host_flange, prior, plant_val, old_low, old_top = (vals.copy() for _ in range(6))
        flags = {s: np.zeros(n, bool) for s in ("empty", "no_flange", "crossing", "missing", "mouth", "mutated", "planted_unknown")}
        klass = np.zeros((n,len(NAMES)), np.int16)
        vclass = np.full((n,len(NAMES)), np.nan)
        first_class = np.full(n, -1, np.int8)
        examples, empty_rows = [], []
        indices = np.arange(n) if force_domain else np.flatnonzero(valid)
        for k in range(0,len(indices),12000):
            ii=indices[k:k+12000]
            pts=xy[ii]
            # Obtain complete runs to attribution, with only the final 1 mm
            # window selecting which runs are judged. Never clip a run at 1 mm.
            h=self.intervals(p.host,pts+p.shift,bottom[ii]-.35,zf[ii]+1.8)
            live=self.intervals(stock,pts,bottom[ii]-.35,zf[ii]+4.)
            all_rays, src = [], []
            raw = [[] for _ in ii]
            for j,i in enumerate(ii):
                for r in live[j]:
                    if r[1] > bottom[i]+1e-8 and r[0] <= zf[i]+1.0:
                        raw[j].append(r)
                        all_rays.append((*xy[i],*r))
                        src.append(j)
            codes, fracs = self.classify(np.asarray(all_rays).reshape(-1,4))
            code_lists = [[] for _ in ii]
            frac_lists = [[] for _ in ii]
            for j,code,frac in zip(src,codes,fracs):
                code_lists[j].append(code)
                frac_lists[j].append(frac)
            for j,i in enumerate(ii):
                host, runs, labels, fractions = h[j], raw[j], code_lists[j], frac_lists[j]
                dropped = None
                planted = None
                if (drop or plant) and np.all(np.abs(xy[i]-patch) <= (.15 if plant else .05)+1e-9):
                    if drop:
                        # The selected interval must be attributable to the lip only;
                        # never translate a key, shoulder or a continuous leg interval.
                        q=next((q for q,(r,c) in enumerate(zip(runs,labels))
                                if c==FLANGE and r[1]<=zf[i]+.05 and fractions[q][TENON]<ATTR),None)
                        if q is not None:
                            r=runs.pop(q)
                            labels.pop(q)
                            fractions.pop(q)
                            dropped=(r[0]-drop,r[1]-drop)
                    else:
                        # Only use a real occupied P1 interval, and put the
                        # pad 0.70 below it. Do not silently move it if masked.
                        hb=pair((bottom[i],bottom[i]),host)
                        if np.isfinite(hb):
                            planted=(hb-.70,hb-.60)
                    mutant=dropped if drop else planted
                    if mutant is not None:
                        flags["mutated"][i]=True
                        if mutant[1]>bottom[i] and mutant[0]<=zf[i]+1.:
                            lab,frac=self.classify(np.array([[*xy[i],*mutant]]))
                            if plant and lab[0]==UNKNOWN and frac[0].max()<1e-8:
                                flags["planted_unknown"][i]=True
                                plant_val[i]=pair(mutant,host)-mutant[0]
                            merged=[]
                            for r in sorted([*runs,mutant]):
                                if merged and r[0]<=merged[-1][1]+1e-7:
                                    merged[-1]=(merged[-1][0],max(merged[-1][1],r[1]))
                                else:
                                    merged.append(r)
                            if len(merged)==len(runs)+1:
                                runs.append(mutant)
                                labels.append(lab[0])
                                fractions.append(frac[0])
                            else:
                                runs=merged
                                ml,mf=self.classify(np.array([[*xy[i],*r] for r in merged]))
                                labels,fractions=list(ml),list(mf)
                if not runs:
                    flags["empty"][i]=flags["no_flange"][i]=True
                    continue
                order=np.argsort([r[0] for r in runs],kind="stable")
                first_class[i]=labels[order[0]]
                flanges=[]
                for q in order:
                    r,c=runs[q],labels[q]
                    klass[i,c]+=1
                    hb=pair(r,host)
                    if np.isfinite(hb):
                        value=hb-r[0]
                        vclass[i,c]=np.fmax(vclass[i,c],value)
                    if c not in (FLANGE,UNKNOWN):
                        continue
                    flanges.append((r,hb))
                    if r[0]<=bottom[i]+1e-7:
                        flags["crossing"][i]=True
                    if not np.isfinite(hb):
                        if mouth[i]:
                            flags["mouth"][i]=True
                            klass[i,MOUTH]+=1
                        else:
                            flags["missing"][i]=True
                    if c==UNKNOWN and len(examples)<10:
                        examples.append(dict(xy=xy[i].tolist(),run=r,coverage=fractions[q].tolist(),
                                             r3=None if not np.isfinite(hb) else hb-r[0]))
                flags["no_flange"][i]=not flanges
                if flanges:
                    (lo,_),hb=flanges[0]
                    if np.isfinite(hb):
                        vals[i],low_flange[i],host_flange[i]=hb-lo,lo,hb
                # The earlier diagnostic selected the lowest appropriately
                # bounded interval, with no grown member assignment.
                old_pick=next((q for q in order if runs[q][1]<=zf[i]+1 and runs[q][0]<=zf[i]+.05),None)
                if old_pick is not None:
                    first_class[i]=labels[old_pick]
                    rr=runs[old_pick]
                    old_low[i],old_top[i]=rr
                    if rr[0]>bottom[i]+1e-7:
                        prior[i]=pair(rr,host)-rr[0]
            empty_ix=ii[flags["empty"][ii]]
            if len(empty_ix):
                ex=xy[empty_ix]
                rays=np.c_[ex,zu[empty_ix]-.03,zf[empty_ix]+.03]
                thickness=self.solids[FLANGE].lengths(rays,grown=False)
                ed=sh.distance(sh.points(ex),self.lip_poly.boundary)
                empty_rows.extend(np.c_[ex,thickness,ed].tolist())
        return dict(val=vals,w=low_flange,h=host_flange,classes=klass,
                    class_r3=vclass,first_class=first_class,prior=prior,valid=valid,
                    plant_val=plant_val,old_low=old_low,old_top=old_top,examples=examples,empty_rows=empty_rows,**flags)


def point(data,xy,mask=None):
    ix=np.flatnonzero(np.isfinite(data["val"]) if mask is None else mask&np.isfinite(data["val"]))
    if not len(ix): return None
    i=ix[np.argmax(data["val"][ix])]
    return dict(xy=xy[i].tolist(),r3=float(data["val"][i]),
                flange_bottom=float(data["w"][i]),host_bottom=float(data["h"][i]))


def span_rows(xy,mask,shape,step):
    """Every transverse filtered run, with its sampled lower-bound width."""
    rows=[]
    for j,col in enumerate(mask.reshape(shape).T):
        edges=np.flatnonzero(np.diff(np.r_[False,col,False]))
        for l,h in zip(edges[::2],edges[1::2]):
            rows.append([*xy[l*shape[1]+j],float((h-l-1)*step)])
    return rows


def refine_spans(a,p,rows,opts):
    """Resolve runs close to 0.020 down to 0.0005, at the same X."""
    hit=[i for i,r in enumerate(rows) if .010-1e-10<=r[2]<=.025+1e-10]
    increment=.0005
    for batch in np.array_split(np.asarray(hit,dtype=int),max(1,(len(hit)+127)//128)):
        if not len(batch): continue
        base=np.asarray([rows[i][:2] for i in batch])
        off=np.arange(-int(np.ceil(a.xy_step/increment)),int(np.ceil((.025+a.xy_step)/increment))+1)*increment
        samples=base[:,None]+np.c_[np.zeros(len(off)),off][None,:]
        over=(p.measure(samples.reshape(-1,2),**opts)["val"]>a.cap).reshape(len(batch),-1)
        i0=int(np.argmin(np.abs(off)))
        for i,col in zip(batch,over):
            if not col[i0]: continue
            fail=np.flatnonzero(~col)
            l=max((t for t in fail if t<i0),default=-1)
            h=min((t for t in fail if t>i0),default=len(off))
            rows[i][1]+=off[l+1]
            rows[i][2]=float((h-l-2)*increment)


def evaluate(a,p,xy,shape,**opts):
    d=p.measure(xy,**opts)
    over=d["val"]>a.cap
    stable=erosion(over,shape,a.xy_step)
    plant=erosion(d["plant_val"]>a.cap,shape,a.xy_step)
    km,kxy=kernel(a.xy_step/2)
    offsets=kxy[km.ravel()]
    for take in np.array_split(np.flatnonzero(stable),max(1,(int(stable.sum())+63)//64)):
        if len(take):
            fine=p.measure((xy[take,None]+offsets).reshape(-1,2),**opts)
            stable[take]=np.all((fine["val"]>a.cap).reshape(len(take),-1),axis=1)
            plant[take]&=np.all((fine["plant_val"]>a.cap).reshape(len(take),-1),axis=1)
    filtered=span_rows(xy,over&~stable,shape,a.xy_step)
    if not opts.get("drop") and not opts.get("plant"):
        refine_spans(a,p,filtered,opts)
    width=max((r[2] for r in filtered),default=0.)
    reasons={k:int(d[k].sum()) for k in ("crossing","missing")}
    reasons["stable_over_cap"]=int(stable.sum())
    reasons["filtered_span_gt_0p02"]=sum(r[2]>.02+1e-10 for r in filtered)
    table={}
    for j,s in enumerate(NAMES):
        v=d["class_r3"][:,j]
        table[s]=dict(intervals=int(d["classes"][:,j].sum()),columns=int(np.count_nonzero(d["classes"][:,j])),
                      max_host_minus_bottom=float(np.nanmax(v)) if np.isfinite(v).any() else None)
    return dict(verdict="FAIL" if any(reasons.values()) else "PASS",blockers=reasons,classes=table,
                paired=int(np.isfinite(d["val"]).sum()),domain_columns=int(d["valid"].sum()),
                mouth_exclusions=int(d["mouth"].sum()),empty=int(d["empty"].sum()),no_flange=int(d["no_flange"].sum()),
                empty_columns_xy_cad_thickness_edge_distance=d["empty_rows"],raw_over_cap=int(over.sum()),
                max=point(d,xy),stable_max=point(d,xy,stable),filtered_y_sample_span_mm=width,
                filtered_runs_xy_width=filtered,mutated=int(d["mutated"].sum()),
                plant_outside_all_grown_solids=int(d["planted_unknown"].sum()),
                plant_own_stable=int((plant&stable).sum()),prior_unknown_examples=d["examples"])


def patch_grid(center,step,radius):
    z=np.arange(-int(np.ceil(radius/step)),int(np.ceil(radius/step))+1)*step
    x,y=np.meshgrid(z,z)
    return np.c_[x.ravel(),y.ravel()]+center,x.shape


def legacy_centres(a,p,phase):
    """Replay the pre-attribution counts, then label the same old centres under A14."""
    xy,shape=grid(p.p.domain.bounds,a.xy_step,phase)
    prev=p.p.measure(xy)
    ids=np.flatnonzero(erosion(prev[0]>a.cap,shape,a.xy_step))
    km,kxy=kernel(a.xy_step/2)
    offsets=kxy[km.ravel()]
    keep=np.zeros(len(ids),bool)
    for i in range(0,len(ids),64):
        j=ids[i:i+64]
        fine=p.p.measure((xy[j,None]+offsets).reshape(-1,2))[0].reshape(len(j),-1)
        keep[i:i+len(j)]=np.all(fine>a.cap,axis=1)
    d=p.measure(xy[ids],force_domain=True)
    bottom,top=d["old_low"].copy(),np.minimum(d["old_top"],STAIR)
    have=np.isfinite(bottom)&np.isfinite(top)&(top-bottom>1e-7)
    old_assigned=np.zeros(len(ids),bool)
    old_assigned[have]=p.white_cad_solid.lengths(np.c_[xy[ids][have],bottom[have],top[have]],grown=False)>1e-6
    def tally(sel):
        labels=d["first_class"][sel]
        where=d["valid"][sel]
        picked=xy[ids][sel]
        return dict(n=int(sel.sum()),inside_a14_domain=int(where.sum()),
            bounds=[picked.min(0).tolist(),picked.max(0).tolist()] if len(picked) else None,
            classes={**{s:int((labels==j).sum()) for j,s in enumerate(NAMES)},"no_match":int((labels<0).sum())},
            inside_a14_classes={s:int(((labels==j)&where).sum()) for j,s in enumerate(NAMES)})
    return dict(first_pass=tally(np.ones(len(ids),bool)),half_pitch=tally(keep),
                formerly_unattributed=tally(~old_assigned),formerly_unattributed_half_pitch=tally(keep&~old_assigned))


def scan_full(a,p,unit,historical=None):
    right=unit.startswith("BR")
    pin=np.array([147.65928,9.3345] if right else [147.797,-9.344])
    out=dict(shift_xy=p.p.shift.tolist(),absolute_offset_z=p.p.off,socket_xy=p.socket.tolist(),
             member_masks=p.files,cad_members_mm3=p.volumes,tenon_fill=p.fill_replay,
             lip_domain_bounds=p.domain.bounds,phases=[])
    for phase in (pin%a.xy_step,(pin+a.xy_step/2)%a.xy_step):
        xy,shape=grid(p.domain.bounds,a.xy_step,phase)
        out["phases"].append(dict(phase=phase.tolist(),**evaluate(a,p,xy,shape)))
    if a.old_disc_audit:
        out["legacy_disc_audit"]=[legacy_centres(a,p,phase) for phase in (pin%a.xy_step,(pin+a.xy_step/2)%a.xy_step)]
    out["verdict"]="FAIL" if any(r["verdict"]=="FAIL" for r in out["phases"]) else "PASS"
    if a.full_controls:
        c=np.array([146.99,9.83 if right else -9.83])
        xy,shape=patch_grid(c,a.xy_step,.05)
        out["drop_controls"]={"xy_center":c.tolist(),"patch_mm":.1,"nominal":evaluate(a,p,xy,shape)}
        for delta in (.40,.80):
            row=evaluate(a,p,xy,shape,drop=delta,patch=c)
            row["required_failure_observed"]=bool(row["mutated"] and
                (row["blockers"]["stable_over_cap"] or (delta==.80 and row["blockers"]["crossing"]))
                and out["drop_controls"]["nominal"]["verdict"]=="PASS")
            out["drop_controls"][str(delta)]=row
        c=np.array([146.70,10.40 if right else -10.40])
        xy,shape=patch_grid(c,a.xy_step,.15)
        out["planted_control"]={"xy_center":c.tolist(),"patch_mm":.30}
        for name,options in (("domain",{}),("local_outside_domain_diagnostic",{"force_domain":True})):
            row=evaluate(a,p,xy,shape,plant=True,patch=c,**options)
            row["required_failure_observed"]=row["plant_own_stable"]>0 and row["blockers"]["stable_over_cap"]>0
            out["planted_control"][name]=row
    if historical is not None:
        c=np.array([148.93,10.97] if right else [149.03,-10.39])
        xy,shape=patch_grid(c,a.xy_step,.10)
        out["historical_control"]={"xy_center":c.tolist(),"center_in_production_domain":bool(sh.covers(p.domain,sh.Point(c)))}
        for name,options in (("domain",{}),("local_outside_domain_diagnostic",{"force_domain":True})):
            row=evaluate(a,p,xy,shape,stock=historical,**options)
            row["center_measurement"]=point(p.measure(c[None,:],stock=historical,**options),c[None,:])
            row["required_failure_observed"]=(row["blockers"]["stable_over_cap"]>0
                and (name!="domain" or out["historical_control"]["center_in_production_domain"]))
            out["historical_control"][name]=row
        out["historical_control"]["whole_frozen_domain_supplement"]=[]
        for phase in (pin%a.xy_step,(pin+a.xy_step/2)%a.xy_step):
            xy,shape=grid(p.domain.bounds,a.xy_step,phase)
            row=evaluate(a,p,xy,shape,stock=historical)
            out["historical_control"]["whole_frozen_domain_supplement"].append(row)
    print(f"{unit} A14 {out['verdict']}: {[r['blockers'] for r in out['phases']]}",file=sys.stderr,flush=True)
    for i,r in enumerate(out["phases"]):
        print(f"{unit} phase {i+1} class intervals: "+", ".join(f"{n}={v['intervals']}" for n,v in r["classes"].items()),file=sys.stderr,flush=True)
    if a.full_controls:
        controls={"C1":out["drop_controls"]["0.4"]["required_failure_observed"],
                  "C2":out["drop_controls"]["0.8"]["required_failure_observed"],
                  "C3":out.get("historical_control",{}).get("domain",{}).get("required_failure_observed",False),
                  "C4":out["planted_control"]["domain"]["required_failure_observed"]}
        out["required_control_failures_observed"]=controls
        out["stock_and_C1_to_C4_verdict"]="PASS" if out["verdict"]=="PASS" and all(controls.values()) else "FAIL"
    return out
