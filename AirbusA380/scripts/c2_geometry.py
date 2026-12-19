"""C2 dimensional trials, in the single R10.12a aircraft frame (mm).

Run with the project's coupon-env python: c2_geometry.py SESSION_FILES NEW_DIR
Neither a preliminary patch nor the nominal foil parameter is a measured OML.
The npz files are candidate geometry, not production STL replacements.
"""
import hashlib
import json
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator, BPoly
from c2_storage import SCRATCH, read

S = Path(__file__).resolve().parent
ISSUE = SCRATCH / "A380-R1012a-12735012/issue1"
FIVE = SCRATCH / "A380-Run96.hljJrd/five"
PARENT = "8285f1d46b77bfdb4e10f0d483ab266cb08b65ed2a40ba9adf927c80e6c23395"
HOLD = "da2fe7bc6514cfbae5b4a2392cdbb7d45bc193232b889f15c2c2c4878a034b2d"
from r1012_radome import solid


def ref(p, expected=None):
    p = Path(p).resolve()
    with p.open("rb") as f:
        h = hashlib.file_digest(f, "sha256").hexdigest()
    if expected and not h.startswith(expected):
        raise ValueError(("changed source", p, expected, h))
    return [str(p), h]


def write(p, data):
    with Path(p).open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False, default=lambda a: a.tolist())
        f.write("\n")


def array_mesh(p):
    with np.load(p, allow_pickle=False) as g:
        return md.Manifold(md.Mesh64(g["v"].astype("d"), g["f"].astype("u8")))


def save_mesh(p, m):
    a = m.to_mesh64()
    with p.open("xb") as f:
        np.savez_compressed(f, v=a.vert_properties[:, :3], f=a.tri_verts)
    return ref(p)


def freeze(files, out):
    old = files / "aircraft-run8/R10-work/run6"
    D = read(files / "A380-Run175-D1-3/design.json")
    art = read(FIVE / "article.json")
    inp = read(ISSUE / "ownership.json")
    parts = {k: ref(r["file"], r["sha256"]) for k, r in inp["registered_inputs"].items()}
    nose = read(ref(*D["R92"])[0])
    nbase = Path(D["R92"][0]).parent
    release = {k: ref(nbase / v[0], v[1]) for k, v in nose["assets"].items()
               if k in {"F", "wheel", "wheelC", "leg"}}
    out.mkdir(parents=True, exist_ok=False)
    regs = {
        "scale_mm_per_m": 200 / 72.73, "frame": "FS; aft +X, starboard +Y, up +Z",
        "ruling": ref(files/"A380-c2-reviews/final.md", "370122ac"),
        "production": ref(ISSUE/"production.json", PARENT),
        "HOLD": ref(files/"A380-inspection3/MERIDIAN-380-inspection-HOLD.blend", HOLD),
        "article": ref(FIVE/"article.json", "b3114abf"),
        "owner_camera": ref(files/"A380-c2-brief/root_crop.py", "218144ad"),
        "camera_set": ref(files/"A380-c2-brief/render.py"),
        "evaluated_HOLD_poses": ref(files/"A380-inspection3/registration.json"),
        "installation": ref(ISSUE/"installation/registration.json"),
        "layout": ref(ISSUE/"airframe/layout.json", "c4d4f5f7"), "pdf": ref(files/"A380-AC.pdf", "b61344e6"),
        "stand_seat": ref(*art["variant_sources"]["pilot"]),
        "windows_doors": ref(old/"exterior-register.json"), "glyphs": ref(old/"glyph-register.json"),
        "uncut": ref(ISSUE/"installation/uncut-pressure-body.npz"),
        "protected_faces": ref(ISSUE/"protected-face-ids.npz"),
        "guard": ref(ISSUE/"lip-guard.json"),
        "masks": {"bay_lower_aperture_and_leaf": [parts["FTS_fixed_lip"], parts["FTS_leaf"]],
                  "pivot": [parts["N1_crosspin"], parts["N1_J1boss"]],
                  "keeper_slot": [parts["N1_keeper"], parts["N1_host"]],
                  "door_gear_release_geometry": release, "release_table": ref(*D["full_NF"]["table"]),
                  "release_commands": ref(*D["full_NF"]["commands"]),
                  "motion_certificate": ref(*D["full_NF"]["certificate"])},
        "registered_cut_separate_from_legitimate_masks": parts["CUT_FTS_bay"],
        "registered_parts": parts, "bed": {k: ref(ISSUE/"airframe"/k, v["after"]) for k,v in inp["bed"].items()},
        "r96_no_edits": {k: ref(FIVE/v[0],v[1]) for k,v in art["meshes"].items()},
        "world": {k: ref(v["file"],v["after"]) for k,v in inp["world"].items()}}
    write(out/"frozen.json", regs)
    return regs


def ray(m, x, z):
    return sorted(h.position[1] for h in m.ray_cast((x,-50,z),(x,50,z)))


def radome(reg, out):
    blank = array_mesh(reg["uncut"][0])
    pressure = solid(Path(next(v[0] for k,v in reg["world"].items() if "Pressure_body" in k)))
    tool = solid(Path(reg["registered_cut_separate_from_legitimate_masks"][0]))
    def line(x,z):
        return dict(x=x,z=z,uncut=ray(blank,x,z),cut=ray(pressure,x,z),cutter=ray(tool,x,z))
    baseline = line(2.2,15.30256)
    positive = line(60,19.)
    # Even filling EVERY cubic micron within the allowed box cannot put
    # stock outside it. Run the upper-bound solid rather than testing only
    # whether the parent fails. The off-grid line is separately measured.
    roi = md.Manifold.cube((4,6,.8)).translate((1,-3,14.8))
    optimistic = (tool^roi)^blank
    best = pressure + optimistic
    tests = []
    for x,z in [(2.74,15.336),(2.745,15.337)]:
        q=line(x,z);q["optimistic_inner_fill_hits"]=ray(best,x,z)
        q["missing_y_at_least_mm"]=q["uncut"][-1]-max(q["optimistic_inner_fill_hits"],default=0)
        tests.append(q)
    if baseline["cut"] or abs(baseline["uncut"][-1]-2.65021)>3e-5 or abs(positive["cut"][-1]-positive["uncut"][-1])>.05:
        raise ValueError(("G-N1 control",baseline,positive))
    if min(q["missing_y_at_least_mm"] for q in tests)<=.05:
        raise ValueError("ROI contradiction not reproduced; build and qualify actual cutter")
    result=dict(status="HELD",gate="G-N1",on_grid_and_off_grid=tests,
                rejected_parent=baseline,positive=positive,roi_xy_limit=3.,
                maximum_possible_restoration_in_roi_mm3=optimistic.volume(),
                roi_superset_trial=save_mesh(out/"A1-optimistic-upper-bound-not-issued.npz",optimistic),
                rationale="Both bounded cutter-shrink and split-away-from-1.89 are subsets of this tested fill. "
                          "They cannot put shell at |Y| > 3. No legitimate opening enlarged or sealed.")
    write(out/"A1.json",result)
    print("A1 HELD G-N1: even all allowed stock is",tests[0]["missing_y_at_least_mm"],"mm inside true skin;",
          "NEGATIVE CONTROL OK issued",baseline["cut"],"X60",positive["cut"][-1],flush=True)


def loft(rings):
    rings=np.asarray(rings); k,n=rings.shape[:2]
    i,j=np.meshgrid(np.arange(k-1)*n,np.arange(n),indexing="ij")
    a=(i+j).ravel(); b=(i+(j+1)%n).ravel()
    f=np.vstack([np.c_[a,b,b+n],np.c_[a,b+n,a+n],
                 [[0,j+1,j] for j in range(1,n-1)], [[(k-1)*n,(k-1)*n+j,(k-1)*n+j+1] for j in range(1,n-1)]])
    v=rings.reshape(-1,3)
    if np.einsum("ij,ij->",v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]]))<0:f=f[:,::-1]
    m=md.Manifold(md.Mesh64(v,np.ascontiguousarray(f,dtype="u8")))
    if m.status()!=md.Error.NoError or m.volume()<=0:raise ValueError(("loft topology",m.status()))
    return m


def radii(vals, x, a):
    top,bot,w=np.asarray(vals).T
    return np.stack(np.broadcast_arrays(x[:,None],w[:,None]*np.sin(a),
                    ((top+bot)[:,None]+(top-bot)[:,None]*np.cos(a))/2),axis=-1)


def wing(reg, out):
    wr=np.asarray(read(reg["windows_doors"][0])["wr"])
    a=np.arange(72)*2*np.pi/72;s=(1-np.cos(a))/2
    rel=.5*np.sin(a)*(1-.55*s)+.06*np.sin(np.pi*s)
    oldlo=wr[:,3]+rel.min()*wr[:,4]
    terminal=wr[-1,0]; held=lambda y:np.interp(y,wr[:,0],oldlo)
    def make(drop):
        X=[40.,55.,70.672,*([] if drop else [85.]),terminal]
        Z=[held(40),16.376,16.528,*([] if drop else [16.72]),17.26]
        p=PchipInterpolator(X,Z)
        inset=53.5; oldder=(oldlo[5]-oldlo[4])/15
        join=CubicHermiteSpline([inset,55.],[held(inset),16.376],[oldder,p(55.,1)])
        Y=np.unique(np.r_[wr[:,0],np.arange(50,terminal,.25),70.672,terminal])
        low=np.where(Y>=55,p(Y),np.where(Y>=inset,join(Y),held(Y)))
        le,te,t=[np.interp(Y,wr[:,0],wr[:,j]) for j in [1,2,4]]
        R=np.stack(np.broadcast_arrays(le[:,None]+(te-le)[:,None]*s,Y[:,None],
                                      low[:,None]+(rel-rel.min())*t[:,None]),axis=-1)
        tag="3-anchor" if drop else "5-anchor"
        m=loft(R);q=save_mesh(out/("A5-"+tag+"-unfenced-foil.npz"),m)
        h=float(np.ptp(R[-1,:,2]));matched=float(np.max(abs(np.ptp(R[:,:,2],axis=1)-np.ptp(rel)*t)))
        # Prove it's the issued physical section, not just this parametrization.
        original=solid(Path(reg["world"]["122-Wing_R.stl"][0])).to_mesh64().vert_properties
        v=original[abs(original[:,1]-terminal)<1e-4]; holdheight=float(np.ptp(v[:,2]))
        if abs(holdheight-h)>.00003:raise ValueError(("tip registration",h,holdheight))
        y=np.r_[np.arange(58,terminal,.1),terminal]
        sy=np.degrees(np.arctan(p(y,1)))
        return dict(source=q,tip_actual=h,tip_source_actual=holdheight,tip_t_parameter=t[-1],
            minimum_required=.80,shortfall=.80-h,section_translation_error=matched,
            lower_anchors=np.c_[Y,low],slope_deg=[sy.min(),sy.max()],
            inboard_blend_max_mm=np.max(abs(low[(Y>=50)&(Y<=55)]-held(Y[(Y>=50)&(Y<=55)]))),
            controls=dict(parent_Y85_mm=held(85)-16.72,floor_tip_mm=18.274-17.26,
                bump_minimum_slope=np.min(p(y,1)-.2*(y-85)*np.exp(-.5*((y-85)/1.)**2)),
                translated_fence_mm=3.32,projected_thickness_control=1.616/(np.ptp(rel)*2.23)))
    trials=[make(False),make(True)]
    if any(v["shortfall"]<=.02 for v in trials):raise ValueError("tip-thickness contradiction not reproduced")
    write(out/"A5.json",dict(status="HELD",gate="G-W5",trials=trials,
        reason="Rigid translation of the actual 72-point section cannot increase its physical height. "
               "Deleting the Y85 knot or retaining the pylon leaves this terminal section identical. "
               "No W-A, W-C, wing scaling, fence or cowl change has been used."))
    print("A5 HELD G-W5 original/translated terminal t=.800, actual",trials[0]["tip_source_actual"],
          trials[0]["tip_actual"],"mm; NEGATIVE CONTROL OK R10 lower Y85",trials[0]["controls"]["parent_Y85_mm"],flush=True)


def fuselage(reg,out):
    trace=read(S/"r10_sections.json");r=read(S.parent/"data/reference.json")
    rd=4.74*200/72.73
    nose=[[x,t+rd,b+rd,w] for x,t,b,w in trace["nose_rings"]]
    forward=[[x,t+rd,b+rd,w] for x,t,b,w in r["forward_stations_model_mm"]["rows"][1:]]
    engineering=[[78,29.67,5.90,9.83],[118,29.66,5.64,9.90],[137,29.66,7.65,9.83],
                 [145,29.60,9.12,9.35],[150,29.40,10.03,8.80],[155,28.92,11.02,7.98],
                 [164,27.97,12.97,6.],[170,27.32,14.26,5.16],[178,26.42,16.24,4.45]]
    table=np.asarray(nose+forward+engineering+trace["tail"]);x=table[:,0];yz=table[:,1:]
    provenance=(["design poles and registered R10.12a-modified radome"]*len(nose)
               +["AC34 radome-relative / AC304 section"]*len(forward)+["engineering"]*len(engineering)
               +["AC34/35 tail; obscured crown and terminal not resolved"]*len(trace["tail"]))
    def grid(l,h,step):
        return np.linspace(l,h,1+int(np.ceil((h-l)/step)))
    xx=np.unique(np.r_[x,grid(0,4,.015),grid(4,44,.125),grid(44,137,.5),grid(137,x[-1],.25)])
    p=PchipInterpolator(x,yz,axis=0);vals=p(xx);d=p(x,1)
    # Hermite quintics share their first AND second derivatives across the
    # barrel knots. An ordinary PCHIP is C1, not C2.
    ii=np.nonzero((x>=44)&(x<=118))[0]
    cur=[p(44+(-1e-6),2),np.zeros(3),p(118+1.e-6,2)]
    barrel=BPoly.from_derivatives(x[ii],[[yz[i],d[i],k] for i,k in zip(ii,cur)])
    mask=(xx>=44)&(xx<=118);vals[mask]=barrel(xx[mask])
    a=np.arange(96)*2*np.pi/96
    R=radii(vals,xx,a)
    # Analytical interpolation versus *physical* ellipse chords.
    mid=radii(vals,xx,a+np.pi/96);v=np.roll(R,-1,axis=1)-R;u=mid-R
    sag=np.linalg.norm(u-v*(u*v).sum(2)[:,:,None]/(v*v).sum(2)[:,:,None],axis=2)
    section=(xx<=4)|(xx>=180)
    candidates={};sep=xx[1:]-xx[:-1]
    slopes=np.degrees(np.arctan(np.diff(vals,axis=0)/sep[:,None]))
    for k,i in zip(["0-4","4-44","44-137","137-tail"],
                   [(0,4),(4,44),(44,137),(137,x[-1])]):
        mask=(xx[1:-1]>=i[0])&(xx[1:-1]<=i[1])
        A=np.abs(np.diff(slopes,axis=0))[mask]
        w=np.unravel_index(A.argmax(),A.shape)
        candidates[k]=dict(dmax_deg=float(A[w]),x=xx[1:-1][mask][w[0]],axis=["crown","keel","breadth"][w[1]])
    uncut=save_mesh(out/"A2-trial-uncut.npz",loft(R))
    # The protected-face mask contains actual legacy front faces, not a
    # bounding-box surrogate. Check those exact material vertices.
    corr=np.load(ISSUE/"source-correspondence.npz")
    g=np.load(reg["uncut"][0]);ids=np.load(reg["protected_faces"][0])["held"].any(axis=1)
    face=g["f"][:int(corr["front_faces"])][ids];V=np.unique(face)
    import trimesh
    from scipy.spatial import cKDTree
    tr=R[:-1]; centers=tr.reshape(-1,3)
    # Use exact nearest triangles; vertex distances overestimate displacement.
    m=array_mesh(uncut[0]).to_mesh64();t=m.vert_properties[:,:3][m.tri_verts];tree=cKDTree(t.mean(1))
    q=g["v"][V];ix=tree.query(q,k=18)[1];z=trimesh.triangles.closest_point(t[ix].reshape(-1,3,3),np.repeat(q,18,axis=0))
    dist=np.linalg.norm(z.reshape(len(q),18,3)-q[:,None],axis=2).min(1)
    worst=dist.argmax()
    # Independent trace samples, not interpolation of the rejected parent.
    a5=float(p(5.92)[1]-rd-(-4.76210));a30=float(p(30.22)[0]-rd-15.90349)
    write(out/"A2-source.json",dict(knots=[[*r,pv] for r,pv in zip(table.tolist(),provenance)],trial=uncut,
        protected_nearest_candidate_set_upper_bound_mm=dist[worst],protected_witness=q[worst],
        sections=candidates,ellipse_sagitta_mm=sag[section].max(),actual_trace_residuals_5_92_30_22=[a5,a30],
        baseline_trace_residuals=[.11450,-.20521],ring_count=len(xx),angular_count=96))
    with (out/"A2-rings.npz").open("xb") as f:np.savez_compressed(f,x=xx,rings=R)


def fairing(reg,out):
    d=np.array([(45,2.,9.2,12.4),(50,6.1,7.3,14.4),(60,9.3,5.38,15.7),
        (75,10.45,4.62,16.05),(93,11.44,1.66*200/72.73,16.),(106,11.55,4.93,15.92),
        (115,11.05,5.56,15.30),(124,9.93,6.67,14.98),(133,7.03,8.23,14.77),(139,2.4,10.56,13.43)])
    xs=np.unique(np.r_[d[:,0],np.arange(45,139.01,.20)])
    p=PchipInterpolator(d[:,0],d[:,[3,2,1]],axis=0);aa=np.arange(96)*2*np.pi/96
    R=radii(p(xs),xs,aa);m=loft(R)
    def angle(x,y):
        return np.degrees(np.arccos(np.clip(np.dot(x,y)/np.linalg.norm(x)/np.linalg.norm(y),-1,1)))
    # Intersect the actual X=constant sections. A transverse material seam
    # disappears in union; a change of EXPOSED surface normal does not.
    from shapely.geometry import Polygon
    def poly(g,x):
        loops=g.rotate((0,90,0)).slice(-x).to_polygons()
        return max((Polygon(v) for v in loops if len(v)>2),key=lambda p:p.area)
    host=array_mesh(reg["uncut"][0]);wingR=solid(Path(reg["world"]["122-Wing_R.stl"][0]))
    witnesses=[]
    for xx in [45.011,50.013,60.013,75.013,93.013,106.013,124.013,133.013,138.989]:
        h=poly(host,xx);f=poly(m,xx);e=h.boundary.intersection(f.boundary)
        if e.is_empty:continue
        w=wingR.rotate((0,90,0)).slice(-xx).to_polygons()
        others=[Polygon(v) for v in w if len(v)>2]
        def tangent(g,pt):
            L=g.exterior;t=L.project(pt)
            a,b=[np.array(L.interpolate((t+d)%L.length).coords[0]) for d in [-.00001,.00001]]
            return (b-a)/np.linalg.norm(b-a)
        for pt in getattr(e,"geoms",[e]):
            if pt.geom_type!="Point" or pt.y<0 or any(w.contains(pt) for w in others):continue
            u=tangent(h,pt);v=tangent(f,pt);ang=angle(u,v)
            witnesses.append([xx,pt.y,pt.x,min(ang,180-ang)])
    worst=max(witnesses,key=lambda r:r[-1])
    c=abs(np.diff(np.degrees(np.arctan(np.diff(d[:,1])/np.diff(d[:,0]))))[0])
    if c<20 or worst[-1]<=1:raise ValueError(("fairing control or union witness changed",c,worst))
    write(out/"A4.json",dict(status="HELD",gate="G-F5",pchip_actual=save_mesh(out/"A4-fairing-trial.npz",m),
        union_X_sections_FS_y_z_angle=witnesses,worst=worst,BF1=p(93)[1],full_width=p(106)[2]*2,
        mirror_mm=np.max(abs(R[:,:,1]+R[:,(-np.arange(96))%96,1])),parent_angle_deg=c,
        displaced_control_width_error_mm=.30))
    print("A4 HELD G-F5: exposed union X,Y,Z,angle",worst,"; NEGATIVE CONTROL OK linear X50",c,flush=True)


if __name__=="__main__":
    files,out=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    r=freeze(files,out);radome(r,out);fuselage(r,out);fairing(r,out);wing(r,out)
