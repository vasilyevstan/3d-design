"""C37 L11 P1L and L13 P1U. Keep the upper project's geometry and settings intact."""
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import numpy as np
import trimesh

import c36slice as writer
import c35wing as wing
from c37split import LOW, FORE, Z, X, body, dump, mesh, read, sha

LABELS = {"P1L":3735,"P1U":None}
UPPER_PROJECT = "0a142270b69fd9606324848a64c80f4ac9fda5ed18496f2ba119d62d9590139c"
UPPER_HEIGHT = 33.99209579


def upper_profile(trial):
    # The original four-knot primary survived in the ZIP but Studio
    # reset the actual grid (raftless first knot != first layer).
    # F-N1: paired L8b transitions, sharing the middle plateau as on L11.
    # PrintObject::update_layer_height_profile requires a .20 first knot.
    if trial=="primary":
        return [0.,.12,.4275,.12,.44,.24,UPPER_HEIGHT,.24]
    assert trial=="fallback"
    return [0.,.20,.1875,.20,.20,.08,.4275,.08,.44,.24,UPPER_HEIGHT,.24]


def p1u_settings(out,trial):
    from c37gates import gate,LINES
    from c37roads import OLD_UPPER
    src = out.parent/"run3/P1U/primary"
    rec = read(src/"recipe.json")
    assert rec["project"]==sha(src/"input.3mf")==UPPER_PROJECT
    assert read(src/"cost.json")["sha256"]==OLD_UPPER
    pins = read(out/"sha256.json")
    assert pins==read(out.parent/"run1/sha256.json")
    assert all(sha(out/"stl"/f)==p for f,p in pins["installed"].items())
    assert all(" PASS " in s for s in read(out/"stitch-controls.json")["lines"])
    assert len(read(out/"c37-gates.json")["assembly"]["lines"])==7
    if trial=="fallback":
        assert (out/"P1U/primary/slice.pid").exists()
        assert " FAIL " in (out/"P1U/primary/failure.txt").read_text()
    w = out/"P1U"/trial
    profile = upper_profile(trial)
    w.mkdir(parents=True,exist_ok=False)
    target = w/"input.3mf"
    with zipfile.ZipFile(src/"input.3mf") as before,zipfile.ZipFile(target,"x") as after:
        assert writer.PROFILE not in before.namelist()
        for item in before.infolist():
            after.writestr(item,before.read(item))
        after.writestr(writer.PROFILE,"object_id=1|"+";".join(f"{x:.8f}" for x in profile)+"\n",
                       compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(src/"input.3mf") as a,zipfile.ZipFile(target) as b:
        changed = set(a.namelist())^set(b.namelist())
        changed.update(n for n in a.namelist() if a.read(n)!=b.read(n))
    ok = lambda diff:diff=={writer.PROFILE}
    assert gate("P1U project",ok(changed),{"settings":ok(changed|{writer.CFG}),"no profile":ok(set())},
                f"L13 {trial} only layer_heights_profile.txt {profile}")
    dump(w/"recipe.json",dict(rec,project=sha(target),primary=UPPER_PROJECT,trial=trial,
                              profile=profile,lines=LINES))
    print(*LINES,sep="\n",file=(out.parent/"implement.txt").open("a"))
BASE = dict(raft_layers="0",brim_type="no_brim",brim_width="0",wall_loops="3",
            elefant_foot_compensation="0.10",ironing_type="no ironing")
HEIGHT = Z-10.590210914611816
FINE = (HEIGHT-13.20)/42
# L8b step pairs. Keep every step between consecutive layer sampling
# points. A single four-knot transition cannot encode all four jumps.
PROFILE = [0.,.20,.1875,.20,.20,.08,5.6275,.08,5.64,.18,5.9875,.18,
           6.,.20,13.1875,.20,13.20,FINE,HEIGHT,FINE]
GRID = np.r_[.20,.20+.08*np.arange(1,69),5.64+.18*np.arange(1,3),
             6.+.20*np.arange(1,37),13.20+FINE*np.arange(1,43)]


def p1l_settings(foot=False):
    return dict(BASE,top_shell_layers="5",top_shell_thickness="0.88",
                top_surface_pattern="monotonicline",enable_support="1",
                support_type="normal(manual)",support_style="snug",support_filament="1",
                support_interface_filament="1",support_top_z_distance="0.20",
                support_interface_top_layers="2",support_interface_spacing="0",
                support_on_build_plate_only="1",support_remove_small_overhang="0",
                **({"raft_first_layer_expansion":"0"} if foot else {}))


def modifiers(src,upper):
    # Keep the C36 solid male and CG bias, clipped to the new bed plane.
    # These are infill settings, NOT support selectors or printed objects.
    o, = [p for p in writer.X.plate_objects(src,1) if p["name"]==FORE]
    R,t = writer.old.frame(FORE)
    with zipfile.ZipFile(src) as archive:
        for j in (4,7):
            c = o["comps"][j]
            assert c["subtype"]=="modifier_part"
            v,f = writer.X.read_part(archive,c["path"],c["cid"])
            installed = (writer.X.to_bed(v,c["T"],o["T"],o["org"])-t)@R
            installed[:,2] = (np.maximum if upper else np.minimum)(Z,installed[:,2])
            yield j,(installed,f)


def subdivide(m,h,axis=2):
    """Split facets on a shared contour; don't move an STL vertex or add caps."""
    vs = list(m.vertices)
    faces = []
    lookup = {}
    for tri in m.faces:
        heights = m.vertices[tri,axis]-h
        if min(heights)>=0 or max(heights)<=0:
            faces.append(tri)
            continue
        above,below = [],[]
        for j,a in enumerate(tri):
            b = tri[(j+1)%3]
            if vs[a][axis]>=h:
                above.append(a)
            if vs[a][axis]<=h:
                below.append(a)
            if (vs[a][axis]-h)*(vs[b][axis]-h)<0:
                edge = tuple(sorted((a,b)))
                if edge not in lookup:
                    lookup[edge] = len(vs)
                    vs.append(vs[a]+(vs[b]-vs[a])*((h-vs[a][axis])/(vs[b][axis]-vs[a][axis])))
                above.append(lookup[edge])
                below.append(lookup[edge])
        for ring in (above,below):
            faces.extend((ring[0],ring[k],ring[k+1]) for k in range(1,len(ring)-1))
    result = trimesh.Trimesh(vs,faces,process=False)
    assert result.is_volume and abs(result.volume-m.volume)<1.e-5
    return result


def paint(m,angle):
    tr = m.triangles
    vh = Z-tr[:,:,2]
    y = abs(tr[:,:,1])
    near = ((tr[:,:,0].max(1)>=157)&(tr[:,:,0].min(1)<=179)&
            (y.max(1)>=19)&(y.min(1)<=30)&(vh.min(1)<=3.))
    tags = np.full(len(tr),"",dtype=object)
    tags[near] = ' paint_supports="8"'
    details = {}
    for side in wing.HANDS:
        o,R = wing.key_frame(side)
        t = (tr-o)@R.T
        n = m.face_normals@R.T
        tenon = (abs(t[:,:,0]).max(1)<9.0001)&(abs(t[:,:,1]).max(1)<1.5001)
        # Tip includes the flat .4243-wide lead bevel at the first start.
        tip = tenon&(abs(t[:,:,2]-3.5).max(1)<1.e-5)
        lead = tenon&(n[:,1]<-.707)&(n[:,2]>.707)&(t[:,:,2].min(1)>3.1999)
        inward = tenon&(n[:,1]<-.99999)&(t[:,:,2].min(1)>=3.2-.28-1.e-6)
        assert tip.any() and lead.any() and inward.any() and vh[inward].max()<=2.
        sel = tip|lead|inward
        tags[sel] = ' paint_supports="4"'
        details[side] = dict(area=m.area_faces[sel].sum(),tip=m.area_faces[tip].sum(),
                             lead=m.area_faces[lead].sum(),inward=m.area_faces[inward].sum(),
                             bed=[vh[sel].min(),vh[sel].max()],count=sel.sum())
        assert abs(details[side]["inward"]-18*.28)<.001
    z2 = ((tr[:,:,0].min(1)>=180.-1.e-6)&(tr[:,:,0].max(1)<=226.5+1.e-6)&
          (y.min(1)>=18.4-1.e-6)&(y.max(1)<=23.8+1.e-6)&
          (vh.max(1)>.0001)&(m.face_normals[:,2]>np.sin(np.radians(angle))))
    assert not near[z2].any()
    tags[z2] = ' paint_supports="4"'
    for side,h in wing.HANDS.items():
        mask = z2&(m.triangles_center[:,1]*h>0)
        details[side]["zone2"] = m.area_faces[mask].sum()
        assert mask.any() and details[side]["zone2"]<=(85 if angle==75 else 175)
    seam = (abs(tr[:,:,0]-X).max(1)<.0001)&(m.face_normals[:,0]>.99)
    tags[seam] += ' paint_seam="4"'
    assert seam.any()
    return tags,dict(sides=details,seam=seam.sum(),angle=angle,blocked=(tags==' paint_supports="8"').sum())


def prepare(out,plate,trial):
    if plate=="P1U":
        return p1u_settings(out,trial)
    assert plate=="P1L" and trial in ("primary","fallback")
    src = out.parent/"c33-project.3mf"
    assert sha(src)==writer.PINSRC
    assert read(out/"sha256.json")==read(out.parent/"run1/sha256.json")
    for k,v in read(out/"sha256.json")["installed"].items():
        assert sha(out/"stl"/k)==v
    cad = read(out/"c37-gates.json")["assembly"]["lines"]
    assert len(cad)==7 and all("PASS / NEGATIVE CONTROL OK" in line for line in cad)
    g = read(out/"geometry.json")
    flags = []
    if trial=="fallback":
        flags = read(out/"fallback.json")["allowed"]
        assert flags and set(flags)<={"F1","F-G5"}
    angle = 64.1 if "F1" in flags else 75.
    settings = p1l_settings("F-G5" in flags)
    lower = body(out/"stl",g["parts"][LOW])
    assert len(lower.decompose())==1
    h = wing.key_frame("R")[0][2]+(3.2+1.5-.28)/np.sqrt(2)
    m = subdivide(mesh(lower),h)
    # Slice triangles for paint only, retaining shared cut edges. No STL
    # edits, bbox enforcers or paint spilling over a boundary by centroid.
    for axis,positions in ((0,(180.,226.5)),(1,(-23.8,-18.4,18.4,23.8))):
        for station in positions:
            m = subdivide(m,station,axis)
    markings,detail = paint(m,angle)
    tags = {0:markings}
    rot = writer.X.rz(-45.)@np.diag([1.,-1.,-1.])
    off = np.array([26.,230.,Z])
    verts = m.vertices@rot.T+off
    parts = {0:(verts,m.faces)}
    assert np.min(verts[:,:2])>=5 and np.max(verts[:,:2])<=251 and abs(verts[:,2].min())<1.e-5
    assert abs(verts[:,2].max()-HEIGHT)<1.e-5 and len(GRID)==149
    for j,(v,f) in modifiers(src,False):
        parts[j] = (v@rot.T+off,f)
        tags[j] = None
    proc = dict(enable_prime_tower="0",independent_support_layer_height="0",
                layer_height="0.20",initial_layer_print_height="0.20",
                **settings)
    log = dict(rot=rot.tolist(),offset=off.tolist(),settings=proc,
               paint=json.loads(json.dumps(detail,default=lambda v:v.tolist())))
    w = out/plate/trial
    writer.write_project(w,src,plate,trial,1,{FORE:(LOW,settings,parts)},PROFILE,log,[],
                         paint=tags,process=proc,label=LABELS[plate])
    print(plate,detail,flush=True)


def slice_one(out,plate,trial):
    assert plate in LABELS and trial in ("primary","fallback")
    w = out/plate/trial
    rec = read(w/"recipe.json")
    assert rec["plate"]==plate and rec["trial"]==trial and rec["project"]==sha(w/"input.3mf")
    assert len(list(w.parent.glob("*/slice.pid")))==int(trial=="fallback")
    assert not (w/"sliced.3mf").exists()
    cli = writer.cli
    tmp = out.parent/"tmp"
    tmp.mkdir(exist_ok=True)
    cli.TMP = tmp
    env = dict(os.environ,TMPDIR=str(tmp)+"/",TEMP=str(tmp),TMP=str(tmp))
    dest = w/"sliced.3mf"
    args = [cli.BS,"--slice","1","--export-3mf",str(dest),str(w/"input.3mf")]
    with (w/"slice.pid").open("x") as pid:
        p = subprocess.Popen(args,cwd=w,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
        print(p.pid,file=pid,flush=True)
        try:
            data = p.communicate(timeout=2700)[0]
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            if p.pid!=30317:
                cli.clean_tmp(p.pid)
    (w/"slice.log").write_bytes(data)
    if p.returncode or not dest.exists():
        raise RuntimeError(data[-2500:].decode(errors="replace"))
    row = cli.plate_costs(dest)[1]
    row.update(archive=sha(dest),seeded=row["changes"]+int(sum(v>0 for v in row["slots"])>1))
    dump(w/"cost.json",row)
    print(plate,trial,row,flush=True)
    if rec["profile"] and not writer.retained_profile(w,rec["profile"]):
        raise SystemExit("Profile not kept")


if __name__=="__main__":
    cmd,out,plate,*args = sys.argv[1:]
    {"prepare":prepare,"slice":slice_one}[cmd](Path(out).resolve(),plate,*(args or ["primary"]))
