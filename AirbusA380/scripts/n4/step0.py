"""N4 F3 step 0: BR/BL fold sweep (0.5 deg, true axis) with both doors at their down stops + hull, bracket, wing,
WR/WL rotors. Exact intersection volume per moving part x fixed part, penetration depth d of BR2/BR3 into the
outboard door along the door blade normal, and the blade thickness t at the contact."""
import sys, json, time
from pathlib import Path
R = Path(sys.argv[1]); POSE = R/sys.argv[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, manifold3d as md, shapely as sh
from scipy.spatial.transform import Rotation
from c2_geometry import array_mesh
from c3_bays import stations
from c3_detail import box, union, arr
import c3_gear_main as GM

_, P, A, _ = stations("B")
MIR = np.diag([1., -1., 1.])

def rot(m, point, axis, deg):
    r = Rotation.from_rotvec(np.deg2rad(deg)*axis).as_matrix()
    return m.transform(np.c_[r, point-r@point])

def hub_for(P, A):
    return (GM.slab(sh.Point(0, 0).buffer(1.15, 64), -4.05, -.95, P, GM.frame(A))
            + GM.slab(sh.Point(0, 0).buffer(1.50, 64), -2.65, -.95, P, GM.frame(A)))

def load(side, door_out=None):
    d = POSE/"down"; w = "WR" if side == "BR" else "WL"
    s = 1. if side == "BR" else -1.
    Ps, As = P*np.array([1, s, 1]), A*np.array([1, s, 1])
    hub = hub_for(P, A)
    if side == "BL": hub = hub.transform(np.c_[MIR, np.zeros(3)])
    mov = {"leg": array_mesh(d/f"{side}-leg.npz") - hub}
    for i in (1, 2, 3): mov[f"{side}{i}"] = array_mesh(d/f"{side}{i}.npz")
    roi = box((80, -23, -1), (122, 23, 24))
    hull = union([array_mesh(POSE/"air"/f"Fuselage-{k}.npz") ^ roi for k in (1, 2, 3, 4)])
    wing = array_mesh(POSE/"air"/("Wing-R-3.npz" if side == "BR" else "Wing-L-3.npz")) ^ roi
    fixed = {"door_out": door_out if door_out is not None else array_mesh(d/f"{side}-door-outboard.npz"),
             "door_in": array_mesh(d/f"{side}-door-inboard.npz"), "hull": hull, "bracket": array_mesh(d/f"{side}-bracket.npz"),
             "wing": wing, "wrot": union([array_mesh(d/f"{w}1.npz"), array_mesh(d/f"{w}2.npz")])}
    return Ps, As, (-90. if side == "BR" else 90.), mov, fixed

def sweep(side, door_out=None, step=.5, parts=None):
    Ps, As, sense, mov, fixed = load(side, door_out)
    rows = []
    n = int(round(abs(sense)/step))
    for k in range(n+1):
        ang = np.sign(sense)*k*step
        for mk, m in mov.items():
            if parts and mk not in parts: continue
            mm = rot(m, Ps, As, ang)
            for fk, f in fixed.items():
                v = (mm ^ f).volume()
                if v > 1e-9: rows.append(dict(ang=round(ang, 2), mov=mk, fix=fk, vol=v))
    return rows, (Ps, As, sense, mov, fixed)

if __name__ == "__main__":
    t0 = time.time(); out = {}
    for side in ("BR", "BL"):
        rows, (Ps, As, sense, mov, fixed) = sweep(side)
        out[side] = rows
        agg = {}
        for r in rows:
            k = (r["mov"], r["fix"]); a = agg.setdefault(k, [1e9, -1e9, 0., None])
            a[0] = min(a[0], r["ang"]); a[1] = max(a[1], r["ang"])
            if r["vol"] > a[2]: a[2], a[3] = r["vol"], r["ang"]
        for k, a in sorted(agg.items()):
            print(f"STEP0 {side} {k[0]} x {k[1]}: intersects {a[0]:.1f}..{a[1]:.1f} deg, peak {a[2]:.6f} mm3 at {a[3]:.1f}", flush=True)
        # penetration depth into the outboard door along its blade normal (fine 0.1 deg around the hits)
        door = fixed["door_out"]; V = arr(door)[0]
        c = V.mean(0); _, _, vt = np.linalg.svd(V-c, full_matrices=False); nrm = vt[2]
        hits = [r for r in rows if r["fix"] == "door_out"]
        dmax, wit = 0., None
        for r in hits:
            for da in np.arange(-.5, .51, .1):
                mm = rot(mov[r["mov"]], Ps, As, r["ang"]+da) ^ door
                if mm.volume() <= 1e-12: continue
                Iv = arr(mm)[0]; s_ = (Iv-c)@nrm
                ext = s_.max()-s_.min()
                if ext > dmax: dmax, wit = ext, (r["mov"], round(r["ang"]+da, 2), Iv.mean(0).tolist(), float(s_.min()), float(s_.max()))
        # door blade thickness along nrm through the witness centroid
        sc = (V-c)@nrm
        print(f"STEP0 {side} door_out blade normal {np.round(nrm,4).tolist()} door s-range {sc.min():.3f}..{sc.max():.3f}", flush=True)
        if wit:
            p0 = np.array(wit[2]); line = md.Manifold.cylinder(40., .01, .01, 8, center=True)
            z = np.array([0, 0, 1.]); ax = np.cross(z, nrm); an = np.arccos(np.clip(z@nrm, -1, 1))
            Rm = Rotation.from_rotvec(ax/np.linalg.norm(ax)*an).as_matrix() if np.linalg.norm(ax) > 1e-9 else np.eye(3)
            seg = line.transform(np.c_[Rm, p0]) ^ door
            Sv = arr(seg)[0]; ss = (Sv-c)@nrm
            t = float(ss.max()-ss.min()) if len(Sv) else float("nan")
            print(f"STEP0 {side} max penetration d {dmax:.4f} mm ({wit[0]} at {wit[1]} deg, at {np.round(wit[2],3).tolist()}, s {wit[3]:.3f}..{wit[4]:.3f}); "
                  f"blade thickness t at contact {t:.4f}; option 1 needs d+0.15 {dmax+.15:.4f} <= t-0.45 {t-.45:.4f}: {'QUALIFIES' if dmax+.15 <= t-.45 else 'NO'}", flush=True)
            out[side+"_d"] = dict(d=dmax, witness=wit, t=t, normal=nrm.tolist(), qualifies=bool(dmax+.15 <= t-.45))
    json.dump(out, open(R/"n4/F3/step0.json", "w"), indent=1)
    print(f"t {time.time()-t0:.0f}s")
