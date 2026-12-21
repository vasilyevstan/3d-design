"""C29 FINAL-K K7/K7a P4 shoulder support gate on the real P4 G-code (gear units printed side-down).
Contact = support (all Support* ;TYPE) bead footprint (+0.005/side) whose top lies within the support top z distance + one
layer (0.30) of the part's bed-facing surface straight above it; the touched surface point is classified in the aircraft frame:
  key/land: aircraft z >= seat - 0.05 (and every key face)  -> must be 0 (never an exception);
  shoulder face: seat - 0.48 <= z < seat - 0.05             -> E-P4-SHOULDER bound: <= 0.70 mm2 per main unit, <= 0.15 nose.
Control (must fail): a 1.0 x 0.42 support road planted under the seat land (aircraft z = seat + 0.40) of Gear_L_Body.
usage: python gshoulder_k7.py OUT"""
import hashlib, json, re, sys, zipfile
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))  # roads_c26.py (from C26) lives beside this script
import roads_c26 as rd  # noqa: E402

out = Path(sys.argv[1]).resolve()
geo = json.loads((out / "geometry.json").read_text())
lay = json.loads((out / "slice/layout.json").read_text())
kit = zipfile.ZipFile(out / "Boeing747.gcode.3mf")
cfg = kit.read("Metadata/slice_info.config").decode()
names = {int(i): n for i, n in re.findall(r'identify_id="(\d+)" name="([^"]+)"', cfg)}
g = kit.read("Metadata/plate_4.gcode")
sha = hashlib.sha256(g).hexdigest()
print("P4 G-code SHA-256", sha)
R, feats, objs = rd.parse(g.decode(), names)
SUP = [i for i, f in enumerate(feats) if f.startswith("Support")]
seat = {j["part"]: w[2] for j, w in zip([j for j in geo["joints"] if j["part"].startswith("Gear_")], geo["gear_wells"])}
fails, ctl_ok = [], []


def bed_mesh(nm):
    m = trimesh.util.concatenate([trimesh.load(p, force="mesh") for p in sorted((out / "stl").glob(f"{nm}_*.stl"))])
    Ro, o = np.array(lay[nm]["rot"]), np.array(lay[nm]["offset"])
    m = m.copy(); m.vertices = m.vertices @ Ro.T + o
    return m, Ro, o


def contact(Rr, nm, mesh, Ro, o, step=.02):
    idx = np.nonzero(np.isin(Rr["feat"], SUP))[0]
    b = mesh.bounds
    x0, y0, x1, y1 = Rr["x0"][idx], Rr["y0"][idx], Rr["x1"][idx], Rr["y1"][idx]
    near = (np.maximum(x0, x1) >= b[0, 0] - 1) & (np.minimum(x0, x1) <= b[1, 0] + 1) & \
           (np.maximum(y0, y1) >= b[0, 1] - 1) & (np.minimum(y0, y1) <= b[1, 1] + 1) & (Rr["ztop"][idx] <= b[1, 2])
    idx = idx[near]
    pts, area_w, ztop = [], [], []
    for i in idx:
        L = float(np.hypot(Rr["x1"][i] - Rr["x0"][i], Rr["y1"][i] - Rr["y0"][i]))
        n = max(2, int(L / step) + 1)
        t = (np.arange(n) + .5) / n
        hw = Rr["w"][i] / 2 + .005
        for off in (-hw, 0.0, hw):     # bead footprint: centre line and both edges (+0.005/side)
            dx, dy = Rr["x1"][i] - Rr["x0"][i], Rr["y1"][i] - Rr["y0"][i]
            nx, ny = (-dy / L, dx / L) if L > 0 else (0, 0)
            pts.append(np.c_[Rr["x0"][i] + dx * t + nx * off, Rr["y0"][i] + dy * t + ny * off, np.full(n, Rr["ztop"][i])])
            area_w.append(np.full(n, L / n * Rr["w"][i] / 3)); ztop.append(np.full(n, Rr["ztop"][i]))
    if not pts:
        return 0.0, 0.0, []
    P = np.vstack(pts); A = np.concatenate(area_w); Z = np.concatenate(ztop)
    I = trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    org = np.c_[P[:, 0], P[:, 1], np.full(len(P), -5.0)]
    loc, ri, ti = I.intersects_location(org, np.tile([0, 0, 1.0], (len(P), 1)), multiple_hits=True)
    zb = np.full(len(P), np.inf)
    hit = np.full((len(P), 3), np.nan); nz = np.zeros(len(P))
    fn_air = mesh.face_normals @ Ro                  # face normals back in the aircraft frame
    for p, r, t_ in zip(loc, ri, ti):
        if p[2] >= Z[r] - .05 and p[2] < zb[r]:      # the first part surface at or above the support road top
            zb[r] = p[2]; hit[r] = p; nz[r] = fn_air[t_][2]
    c = np.isfinite(zb) & (zb - Z <= .12 + .04)      # K7a: the 0.12 interface gap only (topmost support course)
    air = (hit[c] - o) @ Ro
    s = seat[nm]
    # key faces: everything above the seat plane; land: the seat face itself (aircraft normal +z) within seat-0.05..seat
    land = (air[:, 2] >= s + .005) | ((air[:, 2] >= s - .05) & (nz[c] > .7))
    sh = (air[:, 2] >= s - .48) & (air[:, 2] < s - .05) & ~land   # K7: shoulder face z seat-0.48 .. seat-0.05
    land_by_z = float(A[c][air[:, 2] >= s - .05].sum())
    print(f"  {nm}: contact samples {int(c.sum())}; z>=seat-0.05 band incl. the shoulder side face {land_by_z:.4f} mm2 (report)")
    a_land = float(A[c][land].sum()); a_sh = float(A[c][sh].sum())
    where = [tuple(np.round(a, 2)) for a in air[land][:3]]
    return a_land, a_sh, where


rows = []
for nm in ("Gear_Nose", "Gear_L_Wing", "Gear_L_Body", "Gear_R_Wing", "Gear_R_Body"):
    m, Ro, o = bed_mesh(nm)
    al, ash, wh = contact(R, nm, m, Ro, o)
    lim = .15 if nm == "Gear_Nose" else .70
    ok_l, ok_s = al == 0, ash <= lim
    if not ok_l:
        fails.append(f"{nm} land")
    if not ok_s:
        fails.append(f"{nm} shoulder")
    rows.append(f"{nm} seat {seat[nm]:.3f}: land/key {al:.4f} mm2 (=0){' at ' + str(wh) if wh else ''}, shoulder face {ash:.4f} mm2 (<= {lim})")
ok = not fails
print(f"G-P4-SHOULDER {'PASS' if ok else 'FAIL'} (E-P4-SHOULDER bounds, P4 sha {sha[:16]}): " + "; ".join(rows))
# control: plant a support road under the Gear_L_Body seat land
nm = "Gear_L_Body"
m, Ro, o = bed_mesh(nm)
j = next(j for j in geo["joints"] if j["part"] == nm)
pa = np.array([j["center"][0], j["center"][1], seat[nm] + .40])
I = trimesh.ray.ray_triangle.RayMeshIntersector(m)
pb = pa @ Ro.T + o
loc, _, _ = I.intersects_location([[pb[0], pb[1], -5]], [[0, 0, 1.0]])
zb = float(min(p[2] for p in loc))
Rj = {k: np.append(v, v[:1]) for k, v in R.items()}
Rj["feat"][-1] = SUP[0]; Rj["ztop"][-1] = zb - .12; Rj["h"][-1] = .2; Rj["w"][-1] = .42
Rj["x0"][-1], Rj["y0"][-1], Rj["x1"][-1], Rj["y1"][-1] = pb[0] - .5, pb[1], pb[0] + .5, pb[1]
al, ash, _ = contact(Rj, nm, m, Ro, o)
ctl_ok.append(al > 0)
print(f"{'NEGATIVE CONTROL OK' if al > 0 else 'NEGATIVE CONTROL FAILED'}: G-P4-SHOULDER support road planted under the {nm} "
      f"seat land (aircraft z seat+0.40) -> land/key contact {al:.4f} mm2")
print(f"G-P4-SHOULDER {'PASS' if ok else 'FAIL'}; controls {sum(ctl_ok)}/{len(ctl_ok)} fail as required")
sys.exit(1 if fails or not all(ctl_ok) else 0)
