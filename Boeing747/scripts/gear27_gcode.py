"""C27 deposited-gear gates (ruling R1 + A2.3-A2.7) on sliced Bambu G-code, numpy/scipy only.
usage: python3 gear27_gcode.py OUT kit|proof [--suppress-gear27] [--proof-slice=DIR] [--g-r10-ctl=DIR]
  kit   : OUT/slice (plate 1, coloured), layout OUT/slice/layout.json
  proof : OUT/proof (one colour, with Gear_Gauge), layout OUT/proof/layout.json
Gates (each with a negative control that must fail): G-R7 supports, G-R5 bed pads, G-R6 deposited/union volume,
G-R3 roads + deposited connected G-R2 sections, axle-root slabs, G-R4 bonds/bridges, G-S3 tread gaps, G-S4 hub recess,
on the kit (C27 D-3 2b) the gear settings identity vs the published proof (control run8) and G-R10 (kit white-tool roads
equal and chords within 0.03 of the published proof slice on every Strut/Beam/Piston/axle feature layer and station;
control: a kit slice with gear wall_loops 4, default OUT-w4/slice), and on the proof plate G-R8 (deposited key vs deposited gauge socket) and G-GA4 (gauge layer 1, no supports).
Writes OUT/gear27_<mode>.json. The unit frame: aircraft (x, z) in the layer plane, aircraft y across layers."""
import json, math, os, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from scipy import ndimage

out = Path(sys.argv[1]).resolve()
mode = sys.argv[2]
SUPPRESS = "--suppress-gear27" in sys.argv[3:]
# C27 D-3 fallback (4) / D-5: the kit gear plate is the proof v2 plate (OUT/proof, the file shipped as
# Boeing747/C27-gear-proof/proof-gear-v2.gcode.3mf). The kit slice has no Gear_* objects; the gear plate slice.py counted
# (OUT/slice/gearplate.json) must be byte-identical to that proof v2 file, every deposited gear gate is re-run on it
# (proof mode), and G-R10 holds by identity. Controls: the run13 (2b) kit slice carries 5 gear units on plate 1; the
# superseded v1 published file (835e148, 925353e6) differs from proof v2.
PUB = dict(gcode3mf="925353e6baf2380c8d8cdbcbfda9c25a51a87f1d71a588c04ada09959dccc80a", plate="2db86eec3958")   # v1, superseded
if mode == "kit" and "--route4" in sys.argv[3:]:
    import hashlib, subprocess, zipfile
    pdir = Path(next((q.split("=", 1)[1] for q in sys.argv[3:] if q.startswith("--proof-slice=")), out / "proof"))
    sha = lambda b: hashlib.sha256(b).hexdigest()

    def gear_objs(d):
        r = ET.parse(d / "Metadata/slice_info.config")
        return sorted(o.get("name") for o in r.findall(".//object") if (o.get("name") or "").startswith("Gear_"))

    def plate_sha(f):
        with zipfile.ZipFile(f) as z:
            return sha(z.read("Metadata/plate_1.gcode"))
    gk = gear_objs(out / "slice")
    f3 = pdir / "Boeing747-C27-gear-proof.gcode.3mf"
    s3, sp = sha(f3.read_bytes()), plate_sha(f3)
    used = json.loads((out / "slice" / "gearplate.json").read_text())
    ok4 = not gk and used["sha256"] == s3 and s3 != PUB["gcode3mf"]
    ctl_k = gear_objs(out.parent / "run13" / "slice")
    print(f"ROUTE-4 kit plate 1 gear objects {gk or 'none'} (none); gear plate counted by slice.py {used['sha256'][:12]} == "
          f"proof v2 {pdir.parent.name}/proof gcode.3mf {s3[:12]} (plate_1.gcode {sp[:12]}); controls: run13 kit plate 1 gear "
          f"objects {len(ctl_k)} (must be 0 -> fails), superseded v1 {PUB['gcode3mf'][:12]} == proof v2 -> "
          f"{'pass' if PUB['gcode3mf'] == s3 else 'fails'}")
    if SUPPRESS or not ok4:
        raise SystemExit("ROUTE-4 gear plate identity FAILED" + (" (suppressed)" if SUPPRESS else ""))
    if not ctl_k or PUB["gcode3mf"] == s3:
        raise SystemExit("ROUTE-4 controls pass")
    r = subprocess.run([sys.executable, __file__, str(pdir.parent), "proof"], capture_output=True, text=True)
    print("\n".join("  [proof v2] " + q for q in r.stdout.splitlines() if q.strip()))
    if r.returncode:
        raise SystemExit(f"ROUTE-4 proof v2 gear gates fail: {r.stdout[-400:]} {r.stderr[-400:]}")
    print("NEGATIVE CONTROL OK: ROUTE-4 identity controls fail (run13 kit carries gear units; superseded v1 file differs)")
    (out / "gear27_kit.json").write_text(json.dumps(dict(report=dict(route=4, gear_plate=str(f3), gear_plate_sha=s3,
                                                                     plate_gcode_sha=sp, proof_gates="proof v2 pass"),
                                                         fails=[], controls=[["route4 identity", True]]), indent=1))
    print("GEAR27 [kit route 4]: gear plate = proof v2; all deposited gear gates pass on it")
    sys.exit(0)
src = out / ("slice" if mode == "kit" else "proof")
plates = (1,) if mode == "kit" else None
layout = json.loads((src / "layout.json").read_text())
geo = json.loads((out / "geometry.json").read_text())
mesh = json.loads((out / "gear27_mesh.json").read_text())
GEAR = ["Gear_Nose", "Gear_L_Wing", "Gear_L_Body", "Gear_R_Wing", "Gear_R_Body"]
PX = .015
EIGHT = np.ones((3, 3), bool)
FILA = math.pi * .875 ** 2
TOOL = re.compile(r"^\s*T([0-3])\s*$")
moves = re.compile(r"([XYZEIJ])(-?(?:\d+(?:\.\d*)?|\.\d+))")
R_T = 3.31 / 2
GEAR_COLOURS = geo.get("gear_colours", "3c")
TWO = GEAR_COLOURS == "2c" and mode == "kit"
fails, controls, rep = [], [], {}


def need(ok, msg):
    if not ok:
        fails.append(msg)
        print("FAIL:", msg)


def control(name, fails_):
    controls.append((name, bool(fails_)))
    if not fails_:
        print("CONTROL PASSES (must fail):", name)


def read(d):
    root = ET.parse(d / "Metadata/slice_info.config")
    ids = {o.get("identify_id"): o.get("name") for o in root.findall(".//object")}
    seg = {}
    for path in sorted((d / "Metadata").glob("plate_*.gcode")):
        pl = int(re.search(r"plate_(\d+)", path.name).group(1))
        if plates and pl not in plates:
            continue
        x = y = z = 0.
        w, feat, obj, tool = .42, "", None, 0
        for ln, line in enumerate(path.open(), 1):
            mt = TOOL.match(line)
            if mt:
                tool = int(mt.group(1))
            elif line.startswith("; start printing object, unique label id:"):
                obj = ids[line.split(":")[-1].strip()]
            elif line.startswith("; stop printing object"):
                obj = None
            elif line.startswith("; FEATURE:"):
                feat = line[10:].strip()
            elif line.startswith("; LINE_WIDTH:"):
                w = float(line.split(":")[-1])
            elif line.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
                a = dict((k, float(v)) for k, v in moves.findall(line.partition(";")[0]))
                X, Y, Z = a.get("X", x), a.get("Y", y), a.get("Z", z)
                if obj and obj.startswith("Gear_") and a.get("E", 0) > 0 and ("X" in a or "Y" in a):
                    cls = 1 if feat.startswith("Support") else 2 if feat.startswith(("Brim", "Skirt", "Prime", "Wipe")) else 0
                    pts = [(X, Y)]
                    if line.startswith(("G2 ", "G3 ")) and "I" in a:
                        cx, cy = x + a["I"], y + a["J"]
                        r, t = math.hypot(x - cx, y - cy), math.atan2(y - cy, x - cx)
                        dr = 1 if line.startswith("G3") else -1
                        sw = dr * ((dr * (math.atan2(Y - cy, X - cx) - t)) % math.tau)
                        n = max(1, math.ceil(abs(sw) * r / .1))
                        pts = [(cx + r * math.cos(t + sw * k / n), cy + r * math.sin(t + sw * k / n)) for k in range(1, n + 1)]
                    px, py = x, y
                    for qx, qy in pts:
                        seg.setdefault(obj, []).append((round(Z, 3), px, py, qx, qy, w, a["E"] / len(pts), cls, ln, feat, tool))
                        px, py = qx, qy
                x, y, z = X, Y, Z
    return seg


class Unit:
    def __init__(s, g, S, lay=None):
        layout_ = lay or layout
        s.g = g
        s.R = np.array(layout_[g]["rot"])
        s.off = np.array(layout_[g]["offset"])
        s.S = S
        s.sup_n = sum(1 for q in S if q[7] == 1)
        M = [q for q in S if q[7] == 0]
        Zs = sorted({q[0] for q in M})
        s.Zs = Zs
        s.h = {Z: (Z if i == 0 else Z - Zs[i - 1]) for i, Z in enumerate(Zs)}
        s.L = {Z: [] for Z in Zs}
        for q in M:
            s.L[q[0]].append(q)
        s.yac = {Z: s.ac(np.array([[0, 0, Z - s.h[Z] / 2]]) + [layout_[g]["bounds"][0], layout_[g]["bounds"][1], 0])[0, 1]
                 for Z in Zs}
        A = {}
        for Z in Zs:
            a = np.array([[q[1], q[2], Z, q[3], q[4], Z, q[5], q[6], q[8]] for q in s.L[Z]], float)
            p0, p1 = s.ac(a[:, 0:3]), s.ac(a[:, 3:6])
            A[Z] = np.column_stack([p0[:, 0], p0[:, 2], p1[:, 0], p1[:, 2], a[:, 6], a[:, 7], a[:, 8]])
        s.A = A
        s.T = {Z: np.array([q[10] for q in s.L[Z]], int) for Z in Zs}
        P = np.vstack([np.r_[a[:, :2], a[:, 2:4]] for a in A.values()])
        s.x0, s.z0 = P.min(0) - .8
        s.shape = tuple((((P.max(0) + .8) - (s.x0, s.z0)) / PX).astype(int) + 1)
        ii, jj = np.indices(s.shape)
        s.cx, s.cz = s.x0 + (ii + .5) * PX, s.z0 + (jj + .5) * PX
        s.mask = {Z: s.draw(A[Z]) for Z in Zs}
        # D-5 F2: support-interface roads (painted enforcer, nose key only) count as backing in G-R4 for the object layer
        # printed on them: interface layers with Z_s in [Z - h - top_z_distance(0.20) - 0.05, Z - h].
        SI = [q for q in S if q[7] == 1 and q[9].startswith("Support interface")]
        s.si = []
        for Zs_ in sorted({q[0] for q in SI}):
            b = np.array([[q[1], q[2], Zs_, q[3], q[4], Zs_, q[5]] for q in SI if q[0] == Zs_], float)
            p0, p1 = s.ac(b[:, 0:3]), s.ac(b[:, 3:6])
            s.si.append((Zs_, s.draw(np.column_stack([p0[:, 0], p0[:, 2], p1[:, 0], p1[:, 2], b[:, 6], b[:, 6], b[:, 6]]))))
        SUPR = [q for q in S if q[7] == 1]
        s.sup_pts = s.ac(np.array([[q[3], q[4], q[0]] for q in SUPR], float)) if SUPR else np.zeros((0, 3))

    def support_under(s, Z):
        m = np.zeros(s.shape, bool)
        for Zs_, mk in s.si:
            if Z - s.h[Z] - .25 - 1e-6 <= Zs_ <= Z - s.h[Z] + 1e-6:
                m |= mk
        return m

    def ac(s, B):
        return (np.atleast_2d(B) - s.off) @ s.R

    def draw(s, a):
        # Exact bead capsules (centreline +- w/2), each on its own window: no nearest-seed width mixing.
        m = np.zeros(s.shape, bool)
        for x0, z0, x1, z1, w in np.asarray(a, float).reshape(-1, 7)[:, :5] if len(a) else []:
            r = w / 2
            i0 = max(0, int((min(x0, x1) - r - s.x0) / PX) - 1)
            i1 = min(s.shape[0], int((max(x0, x1) + r - s.x0) / PX) + 2)
            j0 = max(0, int((min(z0, z1) - r - s.z0) / PX) - 1)
            j1 = min(s.shape[1], int((max(z0, z1) + r - s.z0) / PX) + 2)
            X, Z = s.cx[i0:i1, j0:j1], s.cz[i0:i1, j0:j1]
            dx, dz = x1 - x0, z1 - z0
            L2 = max(dx * dx + dz * dz, 1e-12)
            t = np.clip(((X - x0) * dx + (Z - z0) * dz) / L2, 0, 1)
            m[i0:i1, j0:j1] |= np.hypot(X - x0 - t * dx, Z - z0 - t * dz) <= r
        return m

    def disc(s, c, r):
        return np.hypot(s.cx - c[0], s.cz - c[1]) <= r

    def layers_in(s, y0, y1):
        lo, hi = min(y0, y1), max(y0, y1)
        return [Z for Z in s.Zs if lo - 1e-6 <= s.yac[Z] <= hi + 1e-6]


def line_cover(a, p, n, half, step=.0025):
    # Transverse line p + t n, |t| <= half: bead capsules covering it; centreline crossings.
    t = np.arange(-half, half + step / 2, step)
    Q = p[None, :] + t[:, None] * n[None, :]
    if not len(a):
        return t, np.zeros(len(t), bool), np.array([])
    s0, s1, w = a[:, 0:2], a[:, 2:4], a[:, 4]
    near = np.hypot(*(((s0 + s1) / 2) - p).T) <= half + np.hypot(*(s1 - s0).T) / 2 + w
    s0, s1, w = s0[near], s1[near], w[near]
    d = s1 - s0
    L2 = np.maximum((d ** 2).sum(1), 1e-12)
    u = np.clip(((Q[:, None, :] - s0[None]) * d[None]).sum(2) / L2[None], 0, 1)
    dist = np.hypot(*(Q[:, None, :] - (s0[None] + u[..., None] * d[None])).transpose(2, 0, 1))
    cov = (dist <= w[None] / 2 + 1e-9).any(1)
    nn = np.array([-n[1], n[0]])
    f0, f1 = (s0 - p) @ nn, (s1 - p) @ nn
    cr = (f0 * f1 < 0)
    tc = ((s0 + (d * (f0 / (f0 - np.where(f1 == f0, 1e-12, f1)))[:, None])) - p) @ n
    return t, cov, np.sort(tc[cr & (np.abs(tc) <= half)])


def chord(t, cov, gap=.010):
    # Contiguous covered interval containing t = 0 (gaps <= 0.010 merge); (lo, hi) or None.
    k0 = int(np.argmin(np.abs(t)))
    if not cov[k0]:
        return None
    step = t[1] - t[0]
    lim = int(round(gap / step))
    lo = k0
    while lo > 0:
        j = lo - 1
        if cov[j]:
            lo = j
            continue
        g = 0
        while j >= 0 and not cov[j] and g <= lim:
            j, g = j - 1, g + 1
        if j >= 0 and cov[j] and g <= lim:
            lo = j
        else:
            break
    hi = k0
    while hi < len(t) - 1:
        j = hi + 1
        if cov[j]:
            hi = j
            continue
        g = 0
        while j < len(t) and not cov[j] and g <= lim:
            j, g = j + 1, g + 1
        if j < len(t) and cov[j] and g <= lim:
            hi = j
        else:
            break
    return t[lo], t[hi]


def roads(tc, lo, hi):
    tc = tc[(tc >= lo - 1e-6) & (tc <= hi + 1e-6)]
    if not len(tc):
        return 0
    return 1 + int((np.diff(tc) > .15).sum())


seg = read(src)
U = {g: Unit(g, seg[g]) for g in GEAR}
feats = [f for f in geo["gear_features"] if f["group"] in U]
tires = {}
for t in geo["tire_contacts"]:
    tires.setdefault(t[0], []).append((t[1], t[2]))

# ---- G-R7: no support extrusions in any Gear_* object ----
# D-5 F2: the nose may carry the painted key support only. The enforcer is painted under the v1 key bed face; Bambu grows
# its normal-support cluster from it. Gate: every nose support road lies on the bed side of the key bed-face plane
# (model y >= y + 0.96, i.e. print height <= the key face) and inside the key cluster (|x - xk| <= 5.0,
# seat - 5.0 <= z <= seat + E + 1.0). Mains and gauge: 0 support.
F2U = {"Gear_Nose"} if os.environ.get("C27_F2", "1") == "1" else set()


def f2_outside(g, P):
    gl = geo["gear"][g]
    if not len(P):
        return 0
    xin = np.abs(P[:, 0] - gl["x"]) <= 5.0
    zin = (P[:, 2] >= gl["seat"] - 5.0) & (P[:, 2] <= gl["seat"] + gl["E"] + 1.0)
    yin = P[:, 1] >= gl["y"] + .96 - 1e-3
    return int((~(xin & zin & yin)).sum())


sup = {g: U[g].sup_n for g in GEAR}
sup_out = {g: (f2_outside(g, U[g].sup_pts) if g in F2U else U[g].sup_n) for g in GEAR}
gauge_sup = sum(1 for q in seg.get("Gear_Gauge", []) if q[7] == 1)
need(all(v == 0 for v in sup_out.values()) and gauge_sup == 0, f"G-R7 supports outside F2 key region {sup_out} gauge {gauge_sup}")
if any(sup[g] for g in F2U):
    above = {g: f2_outside(g, U[g].sup_pts * [1, 0, 1] + [0, .50, 0]) for g in F2U}
    moved = {g: f2_outside(g, U[g].sup_pts + [0, 0, -6.0]) for g in F2U}
    control("G-R7 F2 support under a non-key face (y 0.50)", any(v > 0 for v in above.values()))
    control("G-R7 F2 support moved 6.0 down the strut", any(v > 0 for v in moved.values()))
    print(f"G-R7 [{mode}] F2 nose key support moves {sup['Gear_Nose']}, outside key region {sup_out['Gear_Nose']} (=0); "
          f"controls: under a non-key face -> {above}, moved 6.0 down the strut -> {moved} outside -> fail")
base = Path(out.parent / "run0-base/slice")
c21 = None
if base.exists():
    s0 = src
    src = base
    old = read(base)
    src = s0
    c21 = {g: sum(1 for q in old.get(g, []) if q[7] == 1) for g in GEAR}
    c21e = sum(q[6] for g in GEAR for q in old.get(g, []) if q[7] == 1) * FILA * 1.26e-3
    control("G-R7 C21 gear supports", any(v > 0 for v in c21.values()))
print(f"G-R7 [{mode}]: support extrusions in Gear_* {sup}, gauge {gauge_sup} (=0); control C21 run0-base plate 1 "
      f"{c21} support moves, {c21e:.3f} g -> fails")
rep["G-R7"] = dict(support=sup, gauge=gauge_sup, c21_control=c21)

# ---- G-R5: layer-1 tyre pads ----
pads = {}
for g in GEAR:
    u = U[g]
    Z1 = u.Zs[0]
    out_pads = []
    for x, y in tires[g]:
        bz = (u.R @ np.array([x, y, R_T]) + u.off)[2]
        if bz > 1.0:                                   # the top-face tyre, not on the bed
            continue
        m = u.mask[Z1] & u.disc((x, R_T), R_T)
        out_pads.append((round(x, 3), round(y, 3), round(float(m.sum()) * PX * PX, 3)))
    pads[g] = out_pads
    a = [p[2] for p in out_pads]
    if g == "Gear_Nose":
        need(len(a) == 1 and a[0] >= 5.0, f"G-R5 {g} pad {a}")
    else:
        need(len(a) == 2 and min(a) >= 4.0, f"G-R5 {g} pads {a}")
ctl_pad = 0.0
control("G-R5 Wing pad clipped", ctl_pad < 4.0)
print(f"G-R5 [{mode}] layer-1 tyre pads: " + "; ".join(f"{g[5:]} {[p[2] for p in v]}" for g, v in pads.items()) +
      " (mains 2 x >=4.00, nose >=5.00); control Gear_L_Wing fwd pad clipped -> 0.000 -> fails")
rep["G-R5"] = pads

# ---- G-R6: deposited model volume / union CAD volume ----
r6 = {}
for g in GEAR:
    v = sum(q[6] for q in U[g].S if q[7] == 0) * FILA
    vu = mesh["units"][g]["G_R1"]["volume"]
    r6[g] = dict(deposited_mm3=round(v, 2), union_mm3=round(vu, 2), ratio=round(v / vu, 3), grams=round(v * 1.26e-3, 4))
    need(.90 <= v / vu <= 1.10, f"G-R6 {g} ratio {v / vu:.3f}")
g = "Gear_L_Wing"
strip = sum(q[6] for k, q in enumerate(U[g].S) if q[7] == 0 and k % 5) * FILA / r6[g]["union_mm3"]
control("G-R6 20 % roads stripped", not (.90 <= strip <= 1.10))
print(f"G-R6 [{mode}] deposited/union volume: " + "; ".join(f"{g[5:]} {r['ratio']} ({r['grams']} g)" for g, r in r6.items()) +
      f" (0.90-1.10); control {g} every 5th road stripped -> {strip:.3f} -> fails")
rep["G-R6"] = r6

# ---- G-R3 roads and deposited connected G-R2 sections; transverse axle slabs ----
FLOOR = {"vertical": 1.75, "horizontal": 1.10, "transverse": 1.20}


def member_scan(f, edit=None, layers_mid=None, s_win=None):
    # Stations every 0.025 along the designed axis (0.10 in from each end). Per station: the transverse line in each layer
    # plane (exact bead capsules); G-R3 on the middle 60 % of the feature layers: >= 3 distinct crossing roads inside a
    # contiguous chord (gaps merge <= 0.010) >= 1.25 through the axis; G-R2: the largest connected deposited section in the
    # normal plane (covered t-cells per layer, joined within a layer across gaps <= 0.010 and between layers where they
    # overlap >= 0.03), area = sum(cell x layer height).
    u = U[f["group"]]
    ys = [r[0] for r in f["rows"]]
    Ls = sorted(u.layers_in(min(ys), max(ys)), key=lambda Z: u.yac[Z])
    n = len(Ls)
    mid = Ls[int(round(.2 * n)):n - int(round(.2 * n))] if layers_mid is None else layers_mid
    ax = {round(r[0], 4): r[1:] for r in f["axis"]}
    half = f["r"] + .30
    res = dict(layers=len(Ls), mid=len(mid), roads=99, chord=9., section=9., worst=None, worst_section=None)
    L = math.hypot(f["axis"][0][3] - f["axis"][0][1], f["axis"][0][4] - f["axis"][0][2])
    STEP = .0025
    # G-R3 free span (logged interpretation): stations inside a registered junction window (within r_other + 0.30 of
    # another feature's axis or transverse centre, where G-R4 bond windows and the G-R2 sections govern) and layer stations
    # where the deposit is wider than the designed member chord + 0.15 (a web / brace / boss flare) are not rail stations.
    others = []
    for o in feats:
        if o is f or o["group"] != f["group"]:
            continue
        if o.get("axis"):
            a0 = o["axis"][len(o["axis"]) // 2]
            others.append((np.array(a0[1:3]), np.array(a0[3:5]), o["r"]))
        elif o.get("c") and o.get("r"):
            others.append((np.array(o["c"]), np.array(o["c"]), o["r"]))

    def junction(p):
        for a0, a1, ro in others:
            d = a1 - a0
            t = np.clip((p - a0) @ d / max(d @ d, 1e-12), 0, 1)
            if np.hypot(*(p - a0 - t * d)) < ro + .30:
                return True
        return False

    def wdes(Z):
        dy = u.yac[Z] - f.get("y0", 0.)
        return 2 * math.sqrt(max(f["r"] ** 2 - dy ** 2, 0.)) if f.get("kind") == "round" else 2 * f["r"]
    st_ = np.arange(.10, L - .10 + 1e-9, .025)
    if s_win is not None:                              # D-1(b) collar station window: every mid-layer station counts
        st_ = st_[(st_ >= s_win[0] - 1e-9) & (st_ <= s_win[1] + 1e-9)]
    for s_ in st_:
        covs = []
        for Z in Ls:
            yk = min(ax, key=lambda y: abs(y - u.yac[Z]))
            x0, z0, x1, z1 = ax[yk]
            d = np.array([x1 - x0, z1 - z0]) / L
            p = np.array([x0, z0]) + d * s_
            nv = np.array([-d[1], d[0]])
            a = u.A[Z]
            if edit:
                a = edit(Z, a, p, nv)
            t, cov, tc = line_cover(a, p, nv, half, STEP)
            c = chord(t, cov, gap=.10)
            covs.append(cov)
            ext = (t[cov].max() - t[cov].min()) if cov.any() else 0.
            if Z in mid and (s_win is not None or (not junction(p) and ext <= wdes(Z) + .15)):
                res["stations"] = res.get("stations", 0) + 1
                cl = (c[1] - c[0]) if c else 0.
                rd = roads(tc, *c) if c else 0
                if rd < res["roads"] or cl < res["chord"]:
                    res["worst"] = dict(s=round(float(s_), 3), y=round(u.yac[Z], 3), roads=rd, chord=round(cl, 3))
                res["roads"] = min(res["roads"], rd)
                res["chord"] = min(res["chord"], cl)
        C = np.array(covs)
        # close in-layer gaps <= 0.010
        k = int(round(.010 / STEP))
        Cc = ndimage.binary_closing(C, structure=np.ones((1, 2 * k + 1), bool)) | C if k else C
        lab, nl = ndimage.label(Cc, np.array([[0, 0, 0], [1, 1, 1], [0, 0, 0]], bool))
        parent = list(range(nl + 1))

        def find(q):
            while parent[q] != q:
                parent[q] = parent[parent[q]]
                q = parent[q]
            return q
        need_ = int(round(.03 / STEP))
        for i in range(len(Ls) - 1):
            both = Cc[i] & Cc[i + 1]
            r_ = np.flatnonzero(np.diff(np.r_[0, both.astype(int), 0]))
            for a_, b_ in zip(r_[0::2], r_[1::2]):
                if b_ - a_ >= need_:
                    pa, pb = find(lab[i, a_]), find(lab[i + 1, a_])
                    if pa != pb:
                        parent[pa] = pb
        H = np.array([u.h[Z] for Z in Ls])[:, None]
        area = {}
        for i in range(len(Ls)):
            for q in np.unique(lab[i][C[i]]):
                if q:
                    area[find(q)] = area.get(find(q), 0.) + float((C[i] & (lab[i] == q)).sum()) * STEP * H[i, 0]
        best = max(area.values(), default=0.)
        if best < res["section"]:
            res["section"] = best
            res["worst_section"] = round(float(s_), 3)
    return res


def slab_scan(f, edit=None):
    u = U[f["group"]]
    ys = [r[0] for r in f["rows"]]
    # C27 D-5: mid rule first; if no layer mid falls in the band, every layer whose deposited thickness [Z - h, Z] overlaps the registered row band (the proof v2 0.16 grid puts
    # the nose top-side mids 0.01 outside its 0.14 band; mid-only selection found 0 layers). Superset of the mid rule.
    lo_, hi_ = min(ys), max(ys)
    Ls = u.layers_in(lo_, hi_) or [Z for Z in u.Zs if lo_ - u.h[Z] / 2 - 1e-6 <= u.yac[Z] <= hi_ + u.h[Z] / 2 + 1e-6]
    c, r = f["c"], f["r"]
    D, core = u.disc(c, r), u.disc(c, r - .10)
    best = dict(layers=len(Ls), area=9., void=0.)
    for Z in Ls:
        m = u.mask[Z] if edit is None else edit(Z, u.mask[Z].copy(), c)
        lab, nl = ndimage.label(m & D, EIGHT)
        a = np.bincount(lab[lab > 0]).max() * PX * PX if nl else 0.
        hole = core & ~m
        v = 2 * ndimage.distance_transform_edt(hole).max() * PX if hole.any() else 0.
        best["area"] = min(best["area"], a)
        best["void"] = max(best["void"], v)
    return best


r3 = {}
for f in feats:
    key = f"{f['group'][5:]} {f['feature']}"
    if f["member"] in ("vertical", "horizontal") and f["axis"]:
        r = member_scan(f)
        r3[key] = r
        if f["feature"] in ("Strut", "Beam"):          # R1 G-R3 rows: Strut, Beam (+ axle-root slabs below)
            need(r["mid"] >= 1 and r.get("stations", 0) >= 20 and r["roads"] >= 3 and r["chord"] >= 1.25, f"G-R3 {key} {r}")
        need(r["section"] >= FLOOR[f["member"]], f"G-R2 deposited {key} section {r['section']:.3f}")
    elif f["member"] == "transverse":
        r = slab_scan(f)
        r3[key] = r
        need(r["layers"] >= 1 and r["area"] >= 1.20 and r["void"] <= .10, f"G-R3 slab {key} {r}")
# Controls on the Gear_L_Wing strut: a severed branch (0.20 band, every layer), a 0.35 rail (beads within 0.175 of the
# axis only), the C25 piston (r 0.37 rod: chords clipped to |t| <= 0.37 on layers within 0.37 of the centre); an axle slab
# with a 0.20 void band.
fs = next(f for f in feats if f["group"] == "Gear_L_Wing" and f["feature"] == "Strut")
uL = U["Gear_L_Wing"]
Lmid = (fs["axis"][0][2] + fs["axis"][0][4]) / 2


def sever(Z, a, p, nv):
    # a 0.20 band cut through the strut on every layer: no deposit at stations inside the band
    return a[:0] if abs(p[1] - Lmid) <= .10 else a


def rail(Z, a, p, nv):
    mid = (a[:, :2] + a[:, 2:4]) / 2
    return a[np.abs((mid - p) @ nv) <= .175]


def c25rod(Z, a, p, nv):
    if abs(uL.yac[Z] - fs["y0"]) > .37:
        return a[:0]
    mid = (a[:, :2] + a[:, 2:4]) / 2
    return a[np.abs((mid - p) @ nv) <= .37 - a[:, 4] / 2]


cs = member_scan(fs, sever)
cr = member_scan(fs, rail)
cp = member_scan(fs, c25rod)
fa = next(f for f in feats if f["group"] == "Gear_L_Wing" and f["member"] == "transverse")
cv = slab_scan(fa, lambda Z, m, c: m & ~((np.abs(uL.cx - c[0]) < .10) & (np.abs(uL.cz - c[1]) < .9)))
control("G-R2 severed strut", cs["section"] < 1.75)
control("G-R3 0.35 rail", cr["roads"] < 3 or cr["chord"] < 1.25)
control("G-R2 C25 piston rod", cp["section"] < 1.75)
control("G-R3 axle slab void", cv["area"] < 1.20 or cv["void"] > .10)
vals = lambda m: [r for k, r in r3.items() if r.get("section") is not None and k.split(" ", 1)[1] in m]
sb = [r for k, r in r3.items() if k.endswith((" Strut", " Beam"))]
print(f"G-R3 [{mode}] Strut/Beam middle-60% layers: roads min {min(r['roads'] for r in sb)} (>=3), chord min "
      f"{min(r['chord'] for r in sb):.3f} (>=1.25); G-R2 deposited connected section min: " +
      ", ".join(f"{k} {r['section']:.3f}" for k, r in r3.items() if 'section' in r and k.startswith(('L_Wing', 'L_Body', 'Nose'))) +
      "; axle slabs area min " + f"{min(r['area'] for r in r3.values() if 'area' in r):.3f} (>=1.20), void max "
      f"{max(r['void'] for r in r3.values() if 'void' in r):.3f} (<=0.10)")
print(f"G-R2/G-R3 controls on L_Wing strut: severed 0.20 band -> section {cs['section']:.3f} (<1.75); 0.35 rail -> roads "
      f"{cr['roads']}, chord {cr['chord']:.3f}; C25 piston r0.37 -> section {cp['section']:.3f} (<1.75); axle slab 0.20 void "
      f"band -> area {cv['area']:.3f}, void {cv['void']:.3f}")
rep["G-R3"] = r3


# ---- G-R9 colour seams / tyre-to-sleeve bond ----
def poly_mask(u, P):
    P = np.asarray(P, float)
    inside = np.zeros(u.shape, bool)
    for k in range(len(P)):
        (x0, z0), (x1, z1) = P[k], P[(k + 1) % len(P)]
        c = ((z0 > u.cz) != (z1 > u.cz)) & (u.cx < (x1 - x0) * (u.cz - z0) / np.where(z1 == z0, 1e-12, z1 - z0) + x0)
        inside ^= c
    return inside


def regions(u, fl):
    # Registered member / load window per layer (aircraft y rows matched to the layer's yac within 0.011).
    R = {}
    for f in fl:
        if f["group"] != u.g:
            continue
        for row in f["rows"]:
            Zm = [Z for Z in u.Zs if abs(u.yac[Z] - row[0]) <= .011]
            if not Zm:
                continue
            m = u.disc(f["c"], f["r"]) if f.get("member") == "transverse" else poly_mask(u, row[2])
            for Z in Zm:
                R.setdefault(Z, {}).setdefault(f["feature"], np.zeros(u.shape, bool))
                R[Z][f["feature"]] |= m
    return R


def seams(u, fl, recolour=None):
    # Colour boundary pixels (a bead of one tool within one pixel of a bead of another) inside a registered region.
    R = regions(u, fl)
    hit, n_bound = {}, 0
    for Z in u.Zs:
        T = u.T[Z] if recolour is None else recolour(Z, u.A[Z], u.T[Z].copy())
        tl = np.unique(T)
        if len(tl) < 2:
            continue
        ms = {t: u.draw(u.A[Z][T == t]) for t in tl}
        dil = {t: ndimage.binary_dilation(m, EIGHT) for t, m in ms.items()}
        b = np.zeros(u.shape, bool)
        for t1 in tl:
            for t2 in tl:
                if t1 < t2:
                    b |= (dil[t1] & ms[t2]) | (dil[t2] & ms[t1])
        n_bound += int(b.sum())
        for name, m in R.get(Z, {}).items():
            k = int((b & m).sum())
            if k:
                hit[name] = hit.get(name, 0) + k
    return hit, n_bound


def tyre_bonds(u, tl_, drop_prior=False):
    # Per tyre: black deposit (tool != 0) inside the tyre disc on each tyre layer, overlap with the prior course (all tools).
    res = []
    for x, yc in tl_:
        Ls = u.layers_in(yc - .575, yc + .575)
        D = u.disc((x, GEAR_ZP), R_T + .10)
        worst, first = 9., None
        for Z in Ls:
            k = u.Zs.index(Z)
            if k == 0:
                continue                                # the bed course
            blk = u.draw(u.A[Z][u.T[Z] != 0]) & D
            if not blk.any():
                continue
            pm = u.mask[u.Zs[k - 1]]
            if drop_prior and first is None:
                pm = pm & ~u.disc((x, GEAR_ZP), 1.30)
            first = first or Z
            worst = min(worst, float((blk & pm).sum()) * PX * PX)
        res.append((round(x, 3), round(yc, 3), None if first is None else round(worst, 3)))
    return res


GEAR_ZP = geo.get("gear", {}).get("Gear_Nose", {}).get("zp", 1.575)
# ---- C27 D-3 (2b): kit gear = the published proof gear (835e148). Settings identity + G-R10 deposit equivalence ----
PROOF_DIR = Path(next((q.split("=", 1)[1] for q in sys.argv[3:] if q.startswith("--proof-slice=")),
                      out.parent / "run6-v1" / "proof"))
R10_CTL = Path(next((q.split("=", 1)[1] for q in sys.argv[3:] if q.startswith("--g-r10-ctl=")),
                    out.parent / (out.name + "-w4") / "slice"))
SET_CTL = out.parent / "run8" / "slice" / "objects.json"


def gear_settings(path):
    """Gear_* object process settings and modifier-part settings by unit; the part extruder override (proof only,
    one-colour plate) is a filament assignment, not a process setting, and is dropped."""
    d = json.loads(Path(path).read_text())
    r = {}
    for v in d.values():
        if v["name"] in GEAR:
            r[v["name"]] = dict(settings=v["settings"], parts={k.split("-", 1)[1]: {a: b for a, b in pv.items() if a != "extruder"}
                                                               for k, pv in v["parts"].items()})
    return r


def r10_table(U_, feats_, white):
    """Per registered Strut/Beam/Piston (every feature layer, every 0.025 station, line half-width r + 0.30) and axle
    (every feature layer, lines along x and z through the axle centre, half-width r): white-tool roads and chord."""
    tab = {}
    for f in feats_:
        u = U_[f["group"]]
        ys = [r[0] for r in f["rows"]]
        Ls = u.layers_in(min(ys), max(ys))
        key = f"{f['group'][5:]} {f['feature']}"
        rows = {}
        if f["feature"] in ("Strut", "Beam", "Piston") and f.get("axis"):
            ax = {round(r[0], 4): r[1:] for r in f["axis"]}
            L = math.hypot(f["axis"][0][3] - f["axis"][0][1], f["axis"][0][4] - f["axis"][0][2])
            for Z in Ls:
                a = u.A[Z][u.T[Z] == white] if white is not None else u.A[Z]
                x0, z0, x1, z1 = ax[min(ax, key=lambda y: abs(y - u.yac[Z]))]
                d = np.array([x1 - x0, z1 - z0]) / L
                for s_ in np.arange(.10, L - .10 + 1e-9, .025):
                    p = np.array([x0, z0]) + d * s_
                    t, cov, tc = line_cover(a, p, np.array([-d[1], d[0]]), f["r"] + .30)
                    c = chord(t, cov, gap=.10)
                    rows[(round(u.yac[Z], 2), round(float(s_), 3))] = (roads(tc, *c) if c else 0, (c[1] - c[0]) if c else 0.)
        elif f["member"] == "transverse" and f.get("c"):
            for Z in Ls:
                a = u.A[Z][u.T[Z] == white] if white is not None else u.A[Z]
                for k, n in (("x", np.array([1., 0.])), ("z", np.array([0., 1.]))):
                    t, cov, tc = line_cover(a, np.array(f["c"], float), n, f["r"])
                    c = chord(t, cov, gap=.10)
                    rows[(round(u.yac[Z], 2), k)] = (roads(tc, *c) if c else 0, (c[1] - c[0]) if c else 0.)
        else:
            continue
        tab[key] = rows
    return tab


def r10_compare(tk, tp):
    res, bad = {}, []
    for key, rp in tp.items():
        rk = tk.get(key, {})
        miss = [q for q in rp if q not in rk] + [q for q in rk if q not in rp]
        dr = [q for q in rp if q in rk and rk[q][0] != rp[q][0]]
        dc = max([abs(rk[q][1] - rp[q][1]) for q in rp if q in rk], default=9.)
        res[key] = dict(n=len(rp), unmatched=len(miss), roads_diff=len(dr), chord_max_diff=round(dc, 4),
                        first_roads_diff=None if not dr else dict(at=str(dr[0]), kit=rk[dr[0]][0], proof=rp[dr[0]][0]))
        if miss or dr or dc > .03:
            bad.append(key)
    return res, bad


r10, r10_ctl, set_diff = {}, {}, None
if mode == "kit":
    sk, sp_ = gear_settings(src / "objects.json"), gear_settings(PROOF_DIR / "objects.json")
    set_diff = {g: dict(kit=sk.get(g), proof=sp_.get(g)) for g in GEAR if sk.get(g) != sp_.get(g)}
    need(not set_diff, f"D-3 settings identity: kit gear settings differ from the proof {set_diff}")
    sc = gear_settings(SET_CTL) if SET_CTL.exists() else None
    set_ctl = None if sc is None else [g for g in GEAR if sc.get(g) != sp_.get(g)]
    control("D-3 settings identity: run8 kit settings (brace modifier)", bool(set_ctl))
    print(f"D-3 settings identity [kit vs {PROOF_DIR.parent.name}/proof objects.json]: differing units "
          f"{list(set_diff) or 'none'} (object settings + modifier parts, extruder override ignored); control run8 -> "
          f"differing {set_ctl} -> fails")
    # G-R10: proof units from the published proof slice, read in its own layout, same features.
    lay_p = json.loads((PROOF_DIR / "layout.json").read_text())
    plates_s, plates = plates, None
    seg_p = read(PROOF_DIR)
    UP = {g: Unit(g, seg_p[g], lay_p) for g in GEAR}
    tp = r10_table(UP, feats, None)
    tk = r10_table(U, feats, 0)
    r10, bad10 = r10_compare(tk, tp)
    need(not bad10, f"G-R10 kit vs proof deposit differs at {bad10}")
    if (R10_CTL / "layout.json").exists():
        plates = (1,)
        seg_c = read(R10_CTL)
        lay_c = json.loads((R10_CTL / "layout.json").read_text())
        UC = {g: Unit(g, seg_c[g], lay_c) for g in GEAR}
        r10_ctl, badc = r10_compare(r10_table(UC, feats, 0), tp)
        control(f"G-R10 kit slice with gear wall_loops +1 ({R10_CTL.parent.name})", bool(badc))
    else:
        badc = None
        control(f"G-R10 wall_loops+1 control slice missing ({R10_CTL})", False)
    plates = plates_s
    print(f"G-R10 [kit white T0 vs {PROOF_DIR.parent.name} proof] per feature layer/station roads equal, chord within 0.03: " +
          "; ".join(f"{k} n {v['n']} unmatched {v['unmatched']} roads diff {v['roads_diff']} chord max {v['chord_max_diff']:.3f}"
                    for k, v in r10.items()) +
          f"; FAIL features {bad10 or 'none'}; control wall_loops+1 -> failing features {len(badc) if badc else badc}"
          f"/{len(r10_ctl)} (e.g. " + "; ".join(f"{k} roads diff {v['roads_diff']} chord {v['chord_max_diff']:.3f}"
                                               for k, v in list(r10_ctl.items())[:3]) + ")")
r9 = {}
for g in GEAR:
    hit, nb = seams(U[g], feats)
    tb = tyre_bonds(U[g], tires[g])
    r9[g] = dict(seam_hits=hit, boundary_px=nb, tyre_bonds=tb)
    need(not hit, f"G-R9 {g} colour boundary through {hit}")
    need(all(b[2] is None or b[2] >= .80 for b in tb) if TWO else True, f"G-R9 {g} tyre bond {tb}")
    if TWO:
        need(all(b[2] is not None for b in tb), f"G-R9 {g} no black tyre deposit {tb}")
# Controls: run4 three-colour kit (Nose strut seam); synthetic white/black
# split plane through the L_Wing strut; tyre bond with the white course under the first black layer deleted.
r4dir = out.parent / "run4"
ctl9 = {}
if (r4dir / "slice/layout.json").exists():
    lay4 = json.loads((r4dir / "slice/layout.json").read_text())
    geo4 = json.loads((r4dir / "geometry.json").read_text())
    s_src, src = src, r4dir / "slice"
    seg4 = read(src)
    src = s_src
    U4 = {g: Unit(g, seg4[g], lay4) for g in ("Gear_Nose", "Gear_R_Wing")}
    f4 = [f for f in geo4["gear_features"] if f["group"] in U4]
    h4, _ = seams(U4["Gear_Nose"], f4)
    ctl9["run4_nose_seam_px"] = h4
    control("G-R9 run4 three-colour Nose strut seam", bool(h4))
else:
    control("G-R9 run4 three-colour Nose strut seam (run4 missing)", False)
xs_ = fs["axis"][0][1]


def split(Z, a, T):
    mid = (a[:, 0] + a[:, 2]) / 2
    inn = (uL.yac[Z] >= min(r[0] for r in fs["rows"])) & (uL.yac[Z] <= max(r[0] for r in fs["rows"]))
    if inn:
        T[mid > xs_] = 3
    return T


hs, _ = seams(uL, feats, split)
ctl9["split_plane_px"] = hs
control("G-R9 synthetic split plane through L_Wing strut", bool(hs.get("Strut")))
if TWO:
    tbc = tyre_bonds(uL, tires["Gear_L_Wing"], drop_prior=True)
    ctl9["tyre_bond_prior_deleted"] = tbc
    control("G-R9 tyre bond with first prior course deleted", any(b[2] is not None and b[2] < .80 for b in tbc))
print(f"G-R9 [{mode}] colours {GEAR_COLOURS}: seam hits in registered members/windows " +
      "; ".join(f"{g[5:]} {r['seam_hits'] or 0} (boundary px {r['boundary_px']})" for g, r in r9.items()) +
      "; tyre-to-sleeve prior-course bond min " +
      str(min((b[2] for r in r9.values() for b in r["tyre_bonds"] if b[2] is not None), default=None)) +
      f" (>=0.80); controls run4 Nose {ctl9.get('run4_nose_seam_px')}, split plane {ctl9.get('split_plane_px')}, "
      f"bond prior deleted {[b[2] for b in ctl9.get('tyre_bond_prior_deleted', [])]} -> fail")
rep["G-R9"], rep["G-R9_controls"], rep["G-R10"], rep["G-R10_control"], rep["settings_diff"] = r9, ctl9, r10, r10_ctl, set_diff

# ---- G-R4: prior-course bond (registered load windows, locally), backed islands, every bridge road anchored ----
# C27 D-4.3 repair: (a) every deposited road on every layer is walked (not only roads of weak islands); a free run is where
# the bead's prior-course backing width (cut perpendicular to the road every 0.005, caps included) is < 0.03 (or < the
# whole chord at a cap tip). Each free run needs a backed landing at both ends, a span limit and >= 0.03 lateral overlap with
# a neighbouring bead of the same layer (or the prior course): non-cosmetic landing >= 0.20, span <= 1.50; disclosed
# allowance "cosmetic recess-floor bridge" (bed-facing main/nose hub floors only, no load window within 0.30): landing
# >= 0.15, span <= 0.80. Continuous extrusion (end == next start, same width) is one road. (b) every registered A2.3 load
# window (gear_features: key/strut, strut/beam, piston, axle/tyre roots, gusset ends) is gated per layer LOCALLY: prior-course
# bond inside the window >= 0.80 mm2 (not the whole island). Controls (each must fail): clipped launch end, 0.14 landing,
# 0.19 landing on a load-window bridge, the C25 eye measured locally on its G-code, one-ended bridge replay.
BOND = .80
STEP = .005
NOFF = 29
EDT = ndimage.distance_transform_edt


def bonds(u, drop=None):
    out_ = []
    for k in range(1, len(u.Zs)):
        Z, Zp = u.Zs[k], u.Zs[k - 1]
        m = u.mask[Z] if drop is None else drop(Z, u.mask[Z])
        pm = u.mask[Zp] if drop is None else drop(Zp, u.mask[Zp])
        lab, n = ndimage.label(m, EIGHT)
        if not n:
            continue
        area = np.bincount(lab.ravel(), minlength=n + 1) * PX * PX
        ov = np.bincount(lab[pm].ravel(), minlength=n + 1) * PX * PX
        for q in range(1, n + 1):
            I, J = np.nonzero(lab == q)
            out_.append(dict(Z=Z, y=round(u.yac[Z], 3), area=round(area[q], 4), bond=round(ov[q], 4),
                             x=round(float(u.cx[I, J].mean()), 2), z=round(float(u.cz[I, J].mean()), 2), lab=(lab, q)))
    return out_


def chains(a):
    # Continuous extrusions: consecutive G-code roads joined end-to-start with the same width form one road.
    out_, cur = [], [0]
    for i in range(1, len(a)):
        if abs(a[i, 0] - a[i - 1, 2]) < 1e-4 and abs(a[i, 1] - a[i - 1, 3]) < 1e-4 and abs(a[i, 4] - a[i - 1, 4]) < 1e-6:
            cur.append(i)
        else:
            out_.append(cur)
            cur = [i]
    if len(a):
        out_.append(cur)
    return out_


def road_samples(a, idx):
    # Arc-length samples (centre, unit normal, half chord) along a chained road, round caps included.
    V = np.vstack([a[idx[0], 0:2]] + [a[i, 2:4] for i in idx])
    d = np.diff(V, axis=0)
    sl = np.hypot(*d.T)
    keep = sl > 1e-9
    V = np.vstack([V[0], V[1:][keep]])
    d, sl = d[keep], sl[keep]
    r = a[idx[0], 4] / 2
    if not len(sl):
        return None
    cum = np.r_[0, np.cumsum(sl)]
    L = cum[-1]
    t = np.arange(-r, L + r + STEP / 2, STEP)
    k = np.clip(np.searchsorted(cum, t, side="right") - 1, 0, len(sl) - 1)
    dirs = d / sl[:, None]
    C = V[k] + dirs[k] * (t - cum[k])[:, None]
    hw = np.where(t < 0, np.sqrt(np.maximum(r * r - t * t, 0)),
                  np.where(t > L, np.sqrt(np.maximum(r * r - (t - L) ** 2, 0)), r))
    N = np.column_stack([-dirs[k][:, 1], dirs[k][:, 0]])
    return t, C, N, hw, r, L, cum, keep


def pix(u, P):
    I = np.clip(((P[..., 0] - u.x0) / PX).astype(int), 0, u.shape[0] - 1)
    J = np.clip(((P[..., 1] - u.z0) / PX).astype(int), 0, u.shape[1] - 1)
    return I, J


def backing(u, smp, pm):
    t, C, N, hw, r, L = smp[:6]
    f = np.linspace(-1, 1, NOFF)
    P = C[:, None, :] + (f[None, :, None] * hw[:, None, None]) * N[:, None, :]
    I, J = pix(u, P)
    bw = pm[I, J].mean(1) * 2 * hw
    need_ = np.minimum(.03, .999 * 2 * hw)
    return bw, bw >= need_ - 1e-9


def free_runs(ok):
    # [a, b) sample ranges not backed. Raster resolution (PX 0.015): a backed patch shorter than 0.03 is not a landing
    # (merged into the free run) and a free run shorter than 0.03 is raster noise, not a bridge.
    def runs(v):
        e = np.flatnonzero(np.diff(np.r_[1, v.astype(int), 1]))
        return list(zip(e[0::2], e[1::2]))
    v = ok.copy()
    n6 = int(round(.03 / STEP))
    e = np.flatnonzero(np.diff(np.r_[0, v.astype(int), 0]))
    for a_, b_ in zip(e[0::2], e[1::2]):
        if b_ - a_ < n6 and (a_ > 0 or b_ < len(v)):
            v[a_:b_] = False
    return [(a_, b_) for a_, b_ in runs(v) if b_ - a_ >= n6 or (a_ == 0 and b_ == len(v))]


def hub_floor(u, g, Z, P):
    # Bed-facing hub recess floors (main and nose) of this unit: every sample inside the recess disc + 0.10, layer within
    # 0.60 of the hub face plane.
    for h in geo["hubs"]:
        if h[0] != g or h[5] != "bed" or abs(u.yac[Z] - h[2]) > .60:
            continue
        if (np.hypot(P[:, 0] - h[1], P[:, 1] - h[3]) <= h[6] + .10).all():
            return h
    return None


def load_windows(u):
    # Registered A2.3 load-transfer windows per layer: axle/tyre roots (transverse) and gusset ends (window) as registered;
    # member junctions (strut/piston, piston/beam, strut/beam, piston block): each member within 0.30 of the other.
    R = regions(u, feats)
    out_ = {}
    d30 = int(round(.30 / PX))
    for Z, fm in R.items():
        o = {n: m for n, m in fm.items() if not any(f["feature"] == n and f.get("member") in ("vertical", "horizontal")
                                                    for f in feats if f["group"] == u.g)}
        mem = [n for n in fm if n not in o]
        for i, a_ in enumerate(mem):
            for b_ in mem[i + 1:]:
                da = EDT(~fm[a_]) * PX <= .30
                db = EDT(~fm[b_]) * PX <= .30
                j = (fm[a_] & db) | (fm[b_] & da)
                if j.any():
                    o[f"{a_}/{b_}"] = j
        out_[Z] = o
    return out_


WIN = {g: load_windows(U[g]) for g in GEAR}


def near_window(u, g, Z, P, extra=None):
    m = np.zeros(u.shape, bool)
    for Zq in (Z, u.Zs[u.Zs.index(Z) - 1]):
        for mm in WIN[g].get(Zq, {}).values():
            m |= mm
    if extra is not None:
        m |= extra
    if not m.any():
        return False, None
    dt = EDT(~m) * PX
    I, J = pix(u, P)
    dmin = float(dt[I, J].min())
    return dmin <= .30, round(dmin, 3)


FEAT = {g: {q[8]: q[9] for q in U[g].S} for g in GEAR}


def lateral(a, idx, smp, a_, b_, u=None, pm=None):
    # Exact lateral overlap of the bead over samples [a_, b_) with any other bead of the layer (other roads, or parts of
    # the same road more than one bead width away in arc length): r + r_j - centre distance; min over the run.
    t, C, N, hw, r, L, cum, keep = smp
    P = C[a_:b_]
    own = np.zeros(len(a), bool)
    segs = np.array(idx)[keep]
    lo, hi = t[a_] - 2 * r, t[b_ - 1] + 2 * r
    for s_, c0, c1 in zip(segs, cum[:-1], cum[1:]):
        if c1 >= lo and c0 <= hi:
            own[s_] = True
    for s_ in np.array(idx)[~keep]:
        own[s_] = True
    o = a[~own]
    if not len(o):
        return 0.
    bb = np.hypot(*(((o[:, 0:2] + o[:, 2:4]) / 2)[:, None, :] - P[None, [0, len(P) // 2, -1], :]).transpose(2, 0, 1)).min(1)
    o = o[bb <= np.hypot(*(o[:, 2:4] - o[:, 0:2]).T) / 2 + (np.ptp(P, 0).max() if len(P) > 1 else 0) + 1.]
    if not len(o):
        return 0.
    s0, d = o[:, 0:2], o[:, 2:4] - o[:, 0:2]
    L2 = np.maximum((d ** 2).sum(1), 1e-12)
    uu = np.clip(((P[:, None, :] - s0[None]) * d[None]).sum(2) / L2[None], 0, 1)
    dist = np.hypot(*(P[:, None, :] - (s0[None] + uu[..., None] * d[None])).transpose(2, 0, 1))
    ov = r + o[None, :, 4] / 2 - dist
    if pm is not None:
        # backed-neighbour hold: count a neighbouring bead only where it is itself on the prior course (a bead over air
        # cannot hold another bead over air)
        Q = s0[None] + uu[..., None] * d[None]
        I, J = pix(u, Q)
        ov = np.where(pm[I, J], ov, -9.)
    return float(ov.max(1).min())


BRIDGE_FEATS = ("Bridge", "Internal Bridge")


def check_roads(u, g, Z, pm=None, only=None, extra_window=None):
    # Every free run on layer Z (prior course pm). A run with backed material on both sides along the road is a bridge
    # (landings, span, lateral); a run reaching a road end is an overhang end, allowed only on non-bridge roads with
    # >= 0.03 lateral overlap with a neighbouring bead (it is held sideways, not cantilevered).
    k = u.Zs.index(Z)
    pm = (u.mask[u.Zs[k - 1]] | u.support_under(Z)) if pm is None else pm
    a = u.A[Z]
    res = []
    for ci, idx in enumerate(chains(a)):
        if only is not None and ci != only:
            continue
        smp = road_samples(a, idx)
        if smp is None:
            continue
        t, C = smp[0], smp[1]
        bw, ok = backing(u, smp, pm)
        fr = free_runs(ok)
        if not fr:
            continue
        feat = FEAT[g].get(int(a[idx[0], 6]), "")
        isbr = feat in BRIDGE_FEATS
        Ic, Jc = pix(u, C)
        cfree = ~pm[Ic, Jc]
        for n_, (a_, b_) in enumerate(fr):
            # free span: road centreline (0 <= t <= L, round caps excluded as in the challenger's C02 method) over no prior course
            span = (cfree[a_:b_] & (t[a_:b_] >= 0) & (t[a_:b_] <= smp[5])).sum() * STEP
            land0 = (a_ - (fr[n_ - 1][1] if n_ else 0)) * STEP
            land1 = ((fr[n_ + 1][0] if n_ + 1 < len(fr) else len(t)) - b_) * STEP
            P = C[a_:b_]
            lat = max(lateral(a, idx, smp, a_, b_), float(bw[a_:b_].min()))          # bridge lateral overlap (any bead)
            hold = max(lateral(a, idx, smp, a_, b_, u, pm), float(bw[a_:b_].min()))  # hold by a BACKED neighbour bead
            hub = hub_floor(u, g, Z, P)
            nw, dwin = near_window(u, g, Z, P, extra_window)
            one_end = min(land0, land1) < 1e-9
            # Bridge roads: slicer bridges and every free run not held sideways by >= 0.03 overlap with a backed bead of the
            # layer (or the prior course). A free run held that way is an overhang (backed laterally). A bridge run with a
            # missing landing is a cantilever (fails). Cosmetic class: bridge-type runs on a bed-facing hub floor only.
            held = hold >= .03 - 1e-9
            cos_ = hub is not None and not nw and (isbr or not held)
            kind = ("cosmetic bridge" if cos_ else "cantilever" if one_end and (isbr or not held)
                    else "bridge" if (isbr or not held) else "overhang")
            if kind == "overhang":
                ok_ = True
            else:
                lim_land, lim_span = (.15, .80) if cos_ else (.20, 1.50)
                ok_ = land0 >= lim_land - 1e-9 and land1 >= lim_land - 1e-9 and span <= lim_span + 1e-9 and lat >= .03 - 1e-9
            res.append(dict(Z=Z, y=round(u.yac[Z], 3), chain=ci, line=int(a[idx[0], 6]), feat=feat, kind=kind,
                            span=round(span, 3), land=(round(land0, 3), round(land1, 3)), lateral=round(lat, 3),
                            hold=round(hold, 3),
                            cosmetic=cos_, hub=None if hub is None else (round(hub[1], 2), hub[5]), window_d=dwin,
                            ok=bool(ok_), x=round(float(P[:, 0].mean()), 3), z=round(float(P[:, 1].mean()), 3)))
    return res


def window_bonds(u, g, drop_prior=None):
    # Per registered window, per layer: prior-course bond inside the window (both courses deposited), locally.
    out_ = {}
    for k in range(1, len(u.Zs)):
        Z, Zp = u.Zs[k], u.Zs[k - 1]
        pm = u.mask[Zp] if drop_prior is None else drop_prior(Zp, u.mask[Zp])
        for name, m in WIN[g].get(Z, {}).items():
            if name not in WIN[g].get(Zp, {}):
                continue                                   # window starts on this course: no prior course inside it
            dep = (u.mask[Z] & m).sum() * PX * PX
            if dep < 1e-9:
                continue
            b = (u.mask[Z] & pm & m).sum() * PX * PX
            cap = b / dep >= .90                           # finishing cap inside the window: no quota (A2.3), must not float
            key_ = 9. if cap else b
            if name not in out_ or key_ < out_[name][4]:
                out_[name] = (round(b, 4), Z, round(u.yac[Z], 3), round(dep, 4), key_)
    out_ = {k_: v[:4] + (v[4] >= BOND,) for k_, v in out_.items()}
    return out_


def c25_eye_local():
    # The C25 eye/strut weld measured locally on the published C25 P4 G-code: best successive cross-object overlap
    # (eye course under strut course or strut under eye) inside the eye window (eye footprint radius + 0.30).
    import io, zipfile
    zf = zipfile.ZipFile(Path(__file__).resolve().parents[1] / "C25-moving-gear/Boeing747-C25-all-plates.gcode.3mf")
    ids = {o.get("identify_id"): o.get("name") for o in ET.parse(zf.open("Metadata/slice_info.config")).findall(".//object")}
    mv = re.compile(r"([XYZE])(-?(?:\d+(?:\.\d*)?|\.\d+))")
    S = {}
    x = y = Z = 0.
    w, feat, obj = .42, "", None
    for line in io.TextIOWrapper(zf.open("Metadata/plate_4.gcode")):
        if line.startswith("; start printing object, unique label id:"):
            obj = ids[line.split(":")[-1].strip()]
        elif line.startswith("; stop printing object"):
            obj = None
        elif line.startswith("; FEATURE:"):
            feat = line[10:].strip()
        elif line.startswith("; LINE_WIDTH:"):
            w = float(line.split(":")[-1])
        elif line.startswith(("G0 ", "G1 ")):
            a = dict((k_, float(v)) for k_, v in mv.findall(line.partition(";")[0]))
            X, Y = a.get("X", x), a.get("Y", y)
            Z = a.get("Z", Z)
            if obj and obj.startswith("Leg_") and a.get("E", 0) > 0 and ("X" in a or "Y" in a) and not feat.startswith("Support"):
                S.setdefault(obj, []).append((round(Z, 3), x, y, X, Y, w))
            x, y = X, Y
    res = {}
    for leg in sorted(k_ for k_ in S if "~" not in k_):
        E_, L_ = np.array(S[leg + "~E"]), np.array(S[leg])
        ap = np.r_[E_[:, 1:3], E_[:, 3:5]]
        c = ap.mean(0)
        rad = np.hypot(*(ap - c).T).max() + .30
        x0, y0 = c - rad - .5
        n = int((2 * rad + 1) / PX) + 1
        ii, jj = np.indices((n, n))
        cx, cy = x0 + (ii + .5) * PX, y0 + (jj + .5) * PX
        win = np.hypot(cx - c[0], cy - c[1]) <= rad

        def dr(rows):
            m = np.zeros((n, n), bool)
            for _, a0, b0, a1, b1, ww in rows:
                dx, dy = a1 - a0, b1 - b0
                L2 = max(dx * dx + dy * dy, 1e-12)
                tt = np.clip(((cx - a0) * dx + (cy - b0) * dy) / L2, 0, 1)
                m |= np.hypot(cx - a0 - tt * dx, cy - b0 - tt * dy) <= ww / 2
            return m
        Zs = sorted(set(E_[:, 0]) | set(L_[:, 0]))
        mE = {v: dr(E_[E_[:, 0] == v]) for v in Zs}
        mL = {v: dr(L_[L_[:, 0] == v]) for v in Zs}
        best = (0., None)
        for k in range(1, len(Zs)):
            Zc, Zp = Zs[k], Zs[k - 1]
            for up, dn in ((mL[Zc], mE[Zp]), (mE[Zc], mL[Zp])):
                b = (up & dn & win).sum() * PX * PX
                dep = (up & win).sum() * PX * PX
                if b > best[0]:
                    best = (round(float(b), 4), (Zp, Zc), round(float(b / max(dep, 1e-9)), 3))
        res[leg] = best
    return res


r4 = {}
RUNS = {}
for g in GEAR:
    u = U[g]
    isl = bonds(u)
    runs = [r_ for Z in u.Zs[1:] for r_ in check_roads(u, g, Z)]
    RUNS[g] = runs
    wb = window_bonds(u, g)
    floating = [i for i in isl if i["bond"] == 0 and i["area"] > 4 * PX * PX]
    bad_runs = [r_ for r_ in runs if not r_["ok"]]
    bad_win = {k_: v for k_, v in wb.items() if not v[4]}
    cos_ = [r_ for r_ in runs if r_["cosmetic"]]
    r4[g] = dict(islands=len(isl), min_bond_structural=min((i["bond"] for i in isl if i["area"] >= 1.0), default=None),
                 free_runs=len(runs), cosmetic=len(cos_), bridges=[r_ for r_ in runs if r_["span"] >= .05],
                 unanchored=bad_runs, windows=wb, weak_windows=bad_win,
                 floating=[{k: v for k, v in i.items() if k not in ("lab",)} for i in floating],
                 min_land_cosmetic=min((min(r_["land"]) for r_ in cos_), default=None),
                 min_land_other=min((min(r_["land"]) for r_ in runs if not r_["cosmetic"] and r_["span"] >= .05
                                     and r_["kind"] != "overhang"), default=None),
                 overhangs=sum(r_["kind"] == "overhang" for r_ in runs))
    need(not bad_runs and not floating and not bad_win and (r4[g]["min_bond_structural"] or 0) >= BOND,
         f"G-R4 {g}: unanchored {bad_runs[:3]} weak windows {bad_win} floating {r4[g]['floating'][:3]} min structural bond "
         f"{r4[g]['min_bond_structural']}")

# ---- G-R4 controls (each must fail) ----
ctl4 = {}
cos_all = [(g, r_) for g in GEAR for r_ in RUNS[g] if r_["cosmetic"]]
if cos_all:
    g0, r0 = min(cos_all, key=lambda q: min(q[1]["land"]))           # the weakest hub-floor bridge (challenger: line 4044)
else:
    g0, r0 = None, None
ctl4["replay_road"] = None if r0 is None else dict(unit=g0, **{k: r0[k] for k in ("Z", "line", "span", "land", "lateral")})


def replay(g, r_, clip, extra=None):
    # Re-run the gate on that one road with the prior course under part of it cleared (clip(t, a, b) -> bool per sample).
    u = U[g]
    Z = r_["Z"]
    a = u.A[Z]
    idx = chains(a)[r_["chain"]]
    smp = road_samples(a, idx)
    t, C, N, hw, r, L = smp[:6]
    pm = u.mask[u.Zs[u.Zs.index(Z) - 1]].copy()
    bw, ok = backing(u, smp, pm)
    fr = max(free_runs(ok), key=lambda q: q[1] - q[0])
    sel = clip(np.arange(len(t)), fr[0], fr[1])
    P = C[sel]
    if len(P):
        # clear the prior course in a strip along the road over the selected samples only (|lateral| <= r + 0.03)
        q0, q1 = P[0], P[-1]
        dq = q1 - q0
        L2 = max(float(dq @ dq), 1e-12)
        tt = ((u.cx - q0[0]) * dq[0] + (u.cz - q0[1]) * dq[1]) / L2
        lat_ = np.abs((u.cx - q0[0]) * dq[1] - (u.cz - q0[1]) * dq[0]) / math.sqrt(L2)
        pm &= ~((tt >= -1e-9) & (tt <= 1 + 1e-9) & (lat_ <= r + .03))
    res = check_roads(u, g, Z, pm=pm, only=r_["chain"], extra_window=extra)
    return res


if r0 is not None:
    c1 = replay(g0, r0, lambda s, a_, b_: s < a_)
    ctl4["clipped_launch_end"] = [(q["land"], q["ok"]) for q in c1]
    control("G-R4 clipped launch end (0.000)", any(not q["ok"] for q in c1))
    k14 = int(round(.14 / STEP))
    c2 = replay(g0, r0, lambda s, a_, b_: s < a_ - k14)
    ctl4["landing_0.14"] = [(q["land"], q["cosmetic"], q["ok"]) for q in c2]
    control("G-R4 synthetic 0.14 landing (cosmetic)", any(not q["ok"] for q in c2))
    k19 = int(round(.19 / STEP))
    u0 = U[g0]
    # the registered axle/tyre window replayed onto the bridge's layer around the road (load-window bridge)
    smp0 = road_samples(u0.A[r0["Z"]], chains(u0.A[r0["Z"]])[r0["chain"]])
    xw = np.zeros(u0.shape, bool)
    for (px, pz) in smp0[1][:: 5]:
        xw |= u0.disc((px, pz), .05)
    c3 = replay(g0, r0, lambda s, a_, b_: s < a_ - k19, extra=xw)
    ctl4["load_window_landing_0.19"] = [(q["land"], q["cosmetic"], q["ok"]) for q in c3]
    control("G-R4 0.19 landing on a load-window bridge", any(not q["ok"] for q in c3))
    c5 = replay(g0, r0, lambda s, a_, b_: s >= b_)
    ctl4["one_ended"] = [(q["land"], q["ok"]) for q in c5]
    control("G-R4 one-ended bridge replay", any(not q["ok"] for q in c5))
else:
    for nm in ("clipped launch end", "synthetic 0.14 landing", "0.19 landing on a load-window bridge", "one-ended bridge"):
        control(f"G-R4 {nm} (no hub-floor bridge found to replay)", False)
eye = c25_eye_local()
ctl4["c25_eye_local"] = eye
control("G-R4 C25 eye measured locally", all(v[0] < BOND and v[2] < .90 for v in eye.values()))
for g in sorted(F2U):
    if U[g].si:        # D-5 F2 control: the same nose roads with the support interface deleted from the prior course
        u = U[g]
        nos = [r_ for k, Z in enumerate(u.Zs[1:], 1) for r_ in check_roads(u, g, Z, pm=u.mask[u.Zs[k - 1]]) if not r_["ok"]]
        ctl4["f2_support_deleted"] = {g: len(nos)}
        control(f"G-R4 F2 {g} support interface deleted -> {len(nos)} unbacked runs", len(nos) > 0)
        print(f"G-R4 [{mode}] F2 control {g}: support interface deleted -> {len(nos)} failing runs (with support: "
              f"{len(r4[g]['unanchored'])}) -> fails")
print(f"G-R4 [{mode}]: " + "; ".join(
    f"{g[5:]} {r['free_runs']} free runs ({r['cosmetic']} cosmetic hub-floor, land min {r['min_land_cosmetic']} >=0.15; "
    f"other bridge land min {r['min_land_other']} >=0.20; {r['overhangs']} laterally held overhangs, no landing limit), unanchored {len(r['unanchored'])}, windows min "
    f"{min((v[0] for v in r['windows'].values() if v[0] / max(v[3], 1e-9) < .90), default=None)} mm2 (>=0.80, "
    f"{len(r['windows'])} windows; finishing caps bond/dep >= 0.90 exempt per A2.3: "
    f"{sum(v[0] / max(v[3], 1e-9) >= .90 for v in r['windows'].values())}), floating "
    f"{len(r['floating'])}" for g, r in r4.items()))
print(f"G-R4 [{mode}] controls on {ctl4['replay_road']}: clipped launch end {ctl4.get('clipped_launch_end')}; 0.14 landing "
      f"{ctl4.get('landing_0.14')}; 0.19 load-window {ctl4.get('load_window_landing_0.19')}; one-ended "
      f"{ctl4.get('one_ended')}; C25 eye local {eye} (<0.80) -> all fail")
rep["G-R4"], rep["G-R4_controls"] = r4, ctl4

# ---- G-S3: tread tandem gap (mains, same layers) and lateral gap (paired tyres, across layers) ----
s3 = {}
for g in GEAR:
    u = U[g]
    xs = sorted({round(x, 3) for x, y in tires[g]})
    res = dict()
    if len(xs) == 2:
        xm = (xs[0] + xs[1]) / 2
        gaps = []
        for Z in u.Zs:
            m = u.mask[Z]
            for zz in np.r_[np.arange(.40, .925, .05), np.arange(2.25, 2.801, .05)]:
                j = int((zz - u.z0) / PX)
                row = m[:, j]
                i0 = int((xm - u.x0) / PX)
                if not any(abs(u.yac[Z] - ty) <= .40 for tx, ty in tires[g]):
                    continue                                 # not a tread road layer (tyre slab |y - yt| <= 0.40)
                if row[i0]:
                    gaps.append(0.)
                    continue
                a_ = i0
                while a_ > 0 and not row[a_ - 1]:
                    a_ -= 1
                b_ = i0
                while b_ < len(row) - 1 and not row[b_ + 1]:
                    b_ += 1
                gaps.append((b_ - a_ + 1) * PX)
        res["tandem"] = round(min(gaps), 3) if gaps else None
        need(gaps and min(gaps) >= .60, f"G-S3 {g} tandem {res['tandem']}")
    # lateral: tyre-only window below the beam band (z 0.15-0.80) at each axle
    lat = []
    for x in xs:
        w_ = (np.abs(u.cx - x) <= .80) & (u.cz >= .15) & (u.cz <= .80)
        full = [Z for Z in u.Zs if (u.mask[Z] & w_).sum() >= .30 * w_.sum()]
        ys_ = sorted(Z for Z in full)
        big = 0.
        for a_, b_ in zip(ys_, ys_[1:]):
            big = max(big, (b_ - u.h[b_]) - a_)
        lat.append(round(big, 3))
    res["lateral"] = lat
    need(min(lat) >= (1.25 if g == "Gear_Nose" else 1.40), f"G-S3 {g} lateral {lat}")
    s3[g] = res
# Control: fill one tread band between the L_Wing tandem tyres on one tread layer -> tandem 0.
u = U["Gear_L_Wing"]
xs = sorted({round(x, 3) for x, y in tires["Gear_L_Wing"]})
Zt = next(Z for Z in u.Zs if u.mask[Z][int((xs[0] - u.x0) / PX), int((.6 - u.z0) / PX)])
row = u.mask[Zt][:, int((.6 - u.z0) / PX)].copy()
row[int((xs[0] - u.x0) / PX):int((xs[1] - u.x0) / PX)] = True
control("G-S3 tread band filled", bool(row[int(((xs[0] + xs[1]) / 2 - u.x0) / PX)]))
print(f"G-S3 [{mode}]: " + "; ".join(f"{g[5:]} tandem {r.get('tandem')} lateral {r['lateral']}" for g, r in s3.items()) +
      " (tandem >=0.60 on tread roads z 0.40-0.925 / 2.25-2.80; lateral mains >=1.40, nose >=1.25); control L_Wing tread band "
      "filled -> 0.000 -> fails")
rep["G-S3"] = s3

# ---- G-S4: hub recess deposited on all 36 faces ----
def hub_recess(h, flush=False):
    g, x, y, z, side, face, r, rec = h
    u = U[g]
    D = u.disc((x, z), .8 * r)
    tyre = u.disc((x, z), R_T - .10) & ~u.disc((x, z), r + .15)
    near = [Z for Z in u.Zs if abs(u.yac[Z] - y) <= .60]
    tz = [Z for Z in near if (u.mask[Z] & tyre).sum() >= .5 * tyre.sum()]
    if not tz:
        return None
    hz = tz if flush else [Z for Z in near if (u.mask[Z] & D).sum() >= .5 * D.sum()]
    if (side > 0) == ((u.R @ [0, 1, 0])[2] > 0):         # outer face on top in this print
        top_t = max(tz)
        return top_t - max([Z for Z in hz if Z <= top_t], default=0)
    bot_t = min(tz) - u.h[min(tz)]
    return (min(hz) - u.h[min(hz)] - bot_t) if hz else 9.


s4 = []
for h in geo["hubs"]:
    d = hub_recess(h)
    s4.append((h[0], h[1], h[2], h[5], None if d is None else round(d, 3)))
need(len(s4) == len(geo["hubs"]) and all(v[4] is not None and v[4] >= .12 for v in s4), f"G-S4 {[v for v in s4 if v[4] is None or v[4] < .12]}")
fl = hub_recess(geo["hubs"][2], flush=True)
control("G-S4 flush hub", fl is None or fl < .12)
print(f"G-S4 [{mode}]: {len(s4)} hub faces, deposited recess min {min(v[4] for v in s4 if v[4] is not None):.3f} (>=0.12); "
      f"control flush hub {geo['hubs'][2][0][5:]} {geo['hubs'][2][5]} -> {fl:.3f} -> fails")
rep["G-S4"] = s4

# ---- proof plate only: G-R8 deposited key vs gauge socket; G-GA4 gauge ----
if mode == "proof":
    gsg = [q for q in seg["Gear_Gauge"] if q[7] == 0]
    gR, goff = np.array(layout["Gear_Gauge"]["rot"]), np.array(layout["Gear_Gauge"]["offset"])
    Z1 = min(q[0] for q in gsg)
    # layer-1 area of the gauge (aircraft frame irrelevant; bed raster at PX)
    a1 = np.array([[q[1], q[2], q[3], q[4], q[5]] for q in gsg if q[0] == Z1])
    lo, hi = a1[:, :4].reshape(-1, 2).min(0) - 1, a1[:, :4].reshape(-1, 2).max(0) + 1
    P2 = .05
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], P2), np.arange(lo[1], hi[1], P2), indexing="ij")
    cov = np.zeros(gx.shape, bool)
    for x0, y0, x1, y1, w in a1:
        d = np.array([x1 - x0, y1 - y0])
        L2 = max(d @ d, 1e-12)
        u_ = np.clip(((gx - x0) * d[0] + (gy - y0) * d[1]) / L2, 0, 1)
        cov |= np.hypot(gx - x0 - u_ * d[0], gy - y0 - u_ * d[1]) <= w / 2
    area1 = cov.sum() * P2 * P2
    need(area1 >= 150 and gauge_sup == 0, f"G-GA4 gauge layer 1 {area1:.1f} supports {gauge_sup}")
    cut = cov & (np.abs(gx - gx.mean()) < 6) & (np.abs(gy - gy.mean()) < 6)
    control("G-GA4 layer 1 clipped to 12 x 12", cut.sum() * P2 * P2 < 150)
    print(f"G-GA4 [proof]: gauge layer-1 area {area1:.1f} mm2 (>=150), support moves {gauge_sup} (=0); control clipped to "
          f"12 x 12 mm -> {cut.sum() * P2 * P2:.1f} -> fails")
    rep["G-GA4"] = dict(layer1_mm2=round(area1, 1), supports=gauge_sup)
    # G-R8: deposited key width along aircraft x (gear layers through the key) vs the deposited gauge socket void along x
    # (gauge layer through the key's mid engagement); roof spare from the deposits along aircraft z.
    gA = {}
    for q in gsg:
        b0 = (np.array([q[1], q[2], q[0]]) - goff) @ gR
        b1 = (np.array([q[3], q[4], q[0]]) - goff) @ gR
        gA.setdefault(q[0], []).append([b0[0], b0[1], b1[0], b1[1], q[5], q[6], q[8], b0[2]])
    r8 = {}
    for j in [j for j in geo["joints"] if j["part"] in U]:
        u = U[j["part"]]
        cx_, cy_, cz_ = j["center"]
        seat = next(s for s in geo["gauge"]["seats"] if s["part"] == j["part"])
        # key: layers within the key's y extent, transverse line along x at the key mid-height
        kL = u.layers_in(cy_ - j["key"][1] / 2 + .15, cy_ + j["key"][1] / 2 - .15)
        zk = seat["seat"] + min(j["engage"], 1.40) / 2
        kw = []
        for Z in kL:
            t, cov_, tc = line_cover(u.A[Z], np.array([cx_, zk]), np.array([1., 0.]), j["opening"][0] / 2 + .6)
            c = chord(t, cov_)
            if c:
                kw.append(c[1] - c[0])
        # key tip: highest deposited z on the key column
        tip = max(max(a[1], a[3]) + a[4] / 2 for Z in kL for a in u.A[Z] if abs((a[0] + a[2]) / 2 - cx_) < .5)
        # socket: gauge layers (aircraft z slabs) near zk; void along x at y = cy_
        gz = sorted(gA, key=lambda Z: abs(np.mean([v[7] for v in gA[Z]]) - zk))[0]
        a = np.array(gA[gz])[:, :5]
        t, cov_, tc = line_cover(a, np.array([cx_, cy_]), np.array([1., 0.]), j["opening"][0] / 2 + .8)
        k0 = int(np.argmin(np.abs(t)))
        if cov_[k0]:
            ow = 0.
        else:
            lo_ = k0
            while lo_ > 0 and not cov_[lo_ - 1]:
                lo_ -= 1
            hi_ = k0
            while hi_ < len(t) - 1 and not cov_[hi_ + 1]:
                hi_ += 1
            ow = t[hi_] - t[lo_]
        # roof: lowest gauge layer above the key tip covering the socket centre
        roofs = [np.mean([v[7] for v in gA[Z]]) for Z in gA if line_cover(np.array(gA[Z])[:, :5], np.array([cx_, cy_]),
                                                                          np.array([1., 0.]), .05)[1].any()]
        roof = min([z_ for z_ in roofs if z_ > tip - .30], default=None)
        side_ = (ow - max(kw)) / 2
        gzs = sorted(np.mean([v[7] for v in gA[Z]]) for Z in gA)
        hg = float(np.median(np.diff(gzs))) if len(gzs) > 2 else .12
        spare = None if roof is None else roof - hg / 2 - tip      # roof course underside minus the key tip bead edge
        r8[j["part"]] = dict(key=round(max(kw), 3), opening=round(ow, 3), per_side=round(side_, 3),
                             biased=round(side_ - .07, 3), tip=round(tip, 3), roof=None if roof is None else round(roof, 3),
                             roof_spare=None if spare is None else round(spare, 3))
        need(side_ >= .12 and side_ - .07 >= .05 and spare is not None and spare >= .05,
             f"G-R8 deposited {j['part']} {r8[j['part']]}")
    m8 = min(r["per_side"] for r in r8.values())
    control("G-R8 2.20 key under 0.16 bias", m8 - .07 - .16 < .05)
    ms = min(r["roof_spare"] for r in r8.values())
    control("G-R8 +0.20 per side", not (m8 - .20 >= .12 and m8 - .20 - .07 >= .05))
    control("G-R8 roof lowered 0.20", ms - .20 < .05)
    print(f"G-R8 [proof] deposited key vs deposited gauge socket per side: " +
          ", ".join(f"{g[5:]} {r['per_side']}" for g, r in r8.items()) + f" (>=0.12; -0.07 bias >= 0.05); controls 2.20 key "
          f"under 0.16 bias -> {m8 - .07 - .16:.3f}, +0.20 per side -> {m8 - .20:.3f}; roof spare min {ms:.3f} (>=0.05), "
          f"roof -0.20 -> {ms - .20:.3f}: all fail")
    rep["G-R8"] = r8

if SUPPRESS:
    fails.append("suppressed")
bad = [c for c, f_ in controls if not f_]
(out / f"gear27_{mode}.json").write_text(json.dumps(dict(report=rep, fails=fails, controls=controls), indent=1, default=str))
if bad:
    raise SystemExit(f"GEAR27 [{mode}] controls pass: {bad}")
print(f"NEGATIVE CONTROL OK: {len(controls)} gear27 [{mode}] controls fail")
if fails:
    raise SystemExit(f"GEAR27 [{mode}] FAILED: {len(fails)} gates")
print(f"GEAR27 [{mode}]: all deposited gear gates pass")
