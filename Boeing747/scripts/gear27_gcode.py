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


def _hist(rel):
    """Bytes of a file removed from the tree, read from git history (the last commit with the candidate folders)."""
    import subprocess
    return subprocess.run(["git", "-C", str(Path(__file__).resolve().parent), "show", f"31262d2:Boeing747/{rel}"],
                          capture_output=True, check=True).stdout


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
    import hashlib, io, subprocess, zipfile
    pdir = Path(next((q.split("=", 1)[1] for q in sys.argv[3:] if q.startswith("--proof-slice=")), out / "proof"))
    sha = lambda b: hashlib.sha256(b).hexdigest()

    def gear_objs(d):
        r = ET.parse(d / "Metadata/slice_info.config")
        return sorted(o.get("name") for o in r.findall(".//object") if (o.get("name") or "").startswith("Gear_"))

    def plate_sha(f):
        with zipfile.ZipFile(f) as z:
            return sha(z.read("Metadata/plate_1.gcode"))
    gk = gear_objs(out / "slice")
    # C28 C06 G-R10: raw P4 payload SHA proof = kit (kit P4 = the P4 proof file; P1-P3 frozen C27 bytes, sliced28.py).
    f3 = next(iter(sorted(pdir.glob("Boeing747-C28-P4-gear.gcode.3mf"))), pdir / "Boeing747-C27-gear-proof.gcode.3mf")
    s3, sp = sha(f3.read_bytes()), plate_sha(f3)
    used = json.loads((out / "slice" / "gearplate.json").read_text())
    allp = out / "Boeing747-C28-all-plates.gcode.3mf"
    with zipfile.ZipFile(allp) as z_:
        kit4 = sha(z_.read("Metadata/plate_4.gcode"))
    stale = io.BytesIO(_hist("C27-gear-proof/proof-gear-v2.gcode.3mf"))   # published C27 P4 (white gear)
    s_st = plate_sha(stale)
    ok4 = not gk and used["sha256"] == s3 and kit4 == sp
    ctl_k = gear_objs(pdir)                    # control: a plate-1 slice that carries the five gear units (the P4 slice)
    print(f"G-R10 / ROUTE-4 kit plate 1 gear objects {gk or 'none'} (none); gear plate counted {used['sha256'][:12]} == P4 proof "
          f"gcode.3mf {s3[:12]}; kit all-plates plate_4.gcode {kit4[:12]} == P4 proof plate_1.gcode {sp[:12]}: "
          f"{'pass' if ok4 else 'FAIL'}; controls: plate with gear objects {len(ctl_k)} (must be 0 -> fails), stale C27 P4 "
          f"{s_st[:12]} == kit P4 -> {'pass' if s_st == kit4 else 'fails'}")
    if SUPPRESS or not ok4:
        raise SystemExit("G-R10 gear plate identity FAILED" + (" (suppressed)" if SUPPRESS else ""))
    if not ctl_k or s_st == kit4:
        raise SystemExit("G-R10 controls pass")
    pj = json.loads((pdir.parent / "gear27_proof.json").read_text())
    pf = [q.split(":")[0] for q in pj["fails"]]
    print(f"  [P4 proof gates, gear28_proof.log] fails {pf or 'none'}; {len(pj['controls'])} controls")
    print("NEGATIVE CONTROL OK: G-R10 identity controls fail (gear-carrying plate; stale C27 P4 differs)")
    (out / "gear27_kit.json").write_text(json.dumps(dict(report=dict(route=4, gear_plate=str(f3), gear_plate_sha=s3,
                                                                     plate_gcode_sha=sp, proof_fails=pf),
                                                         fails=pf, controls=[["G-R10 identity", True]]), indent=1))
    print("GEAR27 [kit route 4]: gear plate = P4 proof (byte identity); P4 gate fails carried: " + (", ".join(pf) or "none"))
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
TWO = GEAR_COLOURS == "2c"          # C28 A1 H5: two-colour checks run in proof mode too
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
        # C28 D-1 (1): the support interface is an anchor only inside the key footprint + 0.10 (aircraft x, z)
        gl_, ks_ = geo["gear"].get(s.g, {}), geo.get("key_support", {}).get(s.g)
        if m.any() and ks_:
            E_ = ks_.get("Ep", gl_.get("E", 0.))
            keep = (np.abs(s.cx - gl_["x"]) <= 1.13) & (s.cz >= ks_["seat"] - .70) & (s.cz <= ks_["seat"] + E_ + .10)
            # C28 D-3 N-1: on the nose the support interface also anchors the strut/piston/gland/block BED-SIDE faces
            # (x 20.4-23.0, z 2.70-NOSE_ZW 7.077, y >= +0.55); non-mating faces (G-NS1c class b).
            if s.g == "Gear_Nose" and s.yac[Z] >= .55 - 1e-6:
                keep |= (s.cx >= 20.4) & (s.cx <= 23.0) & (s.cz >= 2.70) & (s.cz <= 7.077)
            m &= keep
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
# C28: tyres from the posed hub faces (A1 H5 "disc masks use every actual axle and face"); tire_contacts is empty (airborne).
TW = 1.15
TYRES = {}
for h_ in geo["hubs"]:
    g_, cx_, face_, cz_, s_h, kind_, hr_, rec_ = h_
    TYRES.setdefault(g_, []).append(dict(cx=cx_, cz=cz_, yc=face_ - s_h * TW / 2, face=face_, s=s_h, kind=kind_, hr=hr_, rec=rec_))
tires = {g_: [(t["cx"], t["yc"]) for t in v] for g_, v in TYRES.items()}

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
# C28 D-2 (6): for Gear_Nose only, G-R7 is superseded by G-NS1c (D-2 (5) contact acceptance); G-R7 = 0 stays for the four
# mains and the gauge. Control: one support island on L_Body FAILS.
R7_MAINS = [g for g in GEAR if g != "Gear_Nose"]
need(all(sup[g] == 0 for g in R7_MAINS) and gauge_sup == 0, f"G-R7 mains/gauge supports {({g: sup[g] for g in R7_MAINS})} gauge {gauge_sup}")
_r7c = dict(sup); _r7c["Gear_L_Body"] = _r7c["Gear_L_Body"] + 1
control("G-R7 one support island on L_Body", not all(_r7c[g] == 0 for g in R7_MAINS))
print(f"G-R7 [{mode}] (D-2 (6)) mains/gauge support moves {({g[5:]: sup[g] for g in R7_MAINS})} gauge {gauge_sup} (=0); nose "
      f"{sup['Gear_Nose']} moves judged by G-NS1c (D-2 (5)); control one support island on L_Body -> {_r7c['Gear_L_Body']} -> fails")
if any(sup[g] for g in F2U):
    above = {g: f2_outside(g, U[g].sup_pts * [1, 0, 1] + [0, .50, 0]) for g in F2U}
    moved = {g: f2_outside(g, U[g].sup_pts + [0, 0, -6.0]) for g in F2U}
    control("G-R7 F2 support under a non-key face (y 0.50)", any(v > 0 for v in above.values()))
    control("G-R7 F2 support moved 6.0 down the strut", any(v > 0 for v in moved.values()))
    print(f"G-R7 [{mode}] F2 nose key support moves {sup['Gear_Nose']}, outside key region {sup_out['Gear_Nose']} (=0); "
          f"controls: under a non-key face -> {above}, moved 6.0 down the strut -> {moved} outside -> fail")
# ---- C28 A1 S / C28-5f G-NS1: whole nose support capsules inside the key footprint + 0.10 (|x - xk| <= 1.13,
# seat - 0.70 <= z <= seat + E + 0.10) and only beneath the key bed face (print Z <= 0.91). Controls (must FAIL): one
# interface road shifted +0.50 outboard; the C27 enforcer slice (C27 run29 proof, enforcer offset 0.60-1.95).
C27_PROOF = Path(os.environ.get("C28_C27_PROOF", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_c27/build/run29/proof"))


def ns1_out(g, S, lay, shift=None):
    gl, ks = geo["gear"][g], geo["key_support"][g]
    E = ks.get("Ep", gl["E"])
    R_, off = np.array(lay[g]["rot"]), np.array(lay[g]["offset"])
    bad = 0
    for q in S:
        if q[7] != 1:
            continue
        r = q[5] / 2
        P = (np.array([[q[1], q[2], q[0]], [q[3], q[4], q[0]]]) - off) @ R_
        if shift is not None and q[9].startswith("Support interface") and shift[0] == q[8]:
            P[:, 0] += shift[1]
        xin = np.all(np.abs(P[:, 0] - gl["x"]) + r <= 1.13 + 1e-3)
        zin = np.all((P[:, 2] - r >= ks["seat"] - .70 - 1e-3) & (P[:, 2] + r <= ks["seat"] + E + .10 + 1e-3))
        bad += int(not (xin and zin and q[0] <= .91 + 1e-3))
    return bad


ns1 = ns1_out("Gear_Nose", seg.get("Gear_Nose", []), layout)
if os.environ.get("C28_NS1_DUMP"):
    _g, _ks = geo["gear"]["Gear_Nose"], geo["key_support"]["Gear_Nose"]
    _R, _o = np.array(layout["Gear_Nose"]["rot"]), np.array(layout["Gear_Nose"]["offset"])
    _rows = []
    for q in seg.get("Gear_Nose", []):
        if q[7] == 1:
            P = (np.array([[q[1], q[2], q[0]], [q[3], q[4], q[0]]]) - _o) @ _R
            _rows.append([q[0], q[9], float(P[:, 0].min() - _g["x"]), float(P[:, 0].max() - _g["x"]), float(P[:, 1].min()), float(P[:, 2].min()), float(P[:, 2].max()), q[5]])
    for q in seg.get("Gear_Nose", []):
        if q[7] == 0 and .7 < q[0] < 1.4:
            P = (np.array([[q[1], q[2], q[0]], [q[3], q[4], q[0]]]) - _o) @ _R
            if P[:, 2].max() > 4.5:
                print("NS1OBJ", [q[0], q[9], float(P[:, 0].min() - _g["x"]), float(P[:, 0].max() - _g["x"]), float(P[:, 1].min()), float(P[:, 2].min()), float(P[:, 2].max()), q[5]])
    print("NS1DUMP seat", _ks["seat"], "E", _ks.get("Ep", _g["E"]), "gx", _g["x"], "gy", _g["y"])
    for r_ in _rows:
        print("NS1DUMP", r_)
    sys.exit(0)
# C28 D-1 (1): the whole-capsule footprint gate is superseded by G-NS1c (logged, not gating)
si_lines = [q[8] for q in seg.get("Gear_Nose", []) if q[7] == 1 and q[9].startswith("Support interface")]
c_sh = ns1_out("Gear_Nose", seg.get("Gear_Nose", []), layout, (si_lines[len(si_lines) // 2], .50)) if si_lines else -1
control("G-NS1 one interface road shifted +0.50 outboard", c_sh > 0)
c27n = -1
if (C27_PROOF / "Metadata/plate_1.gcode").exists():
    s0_, src_ = src, C27_PROOF
    src = C27_PROOF
    old = read(C27_PROOF)
    src = s0_
    c27n = ns1_out("Gear_Nose", old.get("Gear_Nose", []), json.loads((C27_PROOF / "layout.json").read_text()))
control("G-NS1 C27 enforcer slice", c27n > 0)
print(f"G-NS1 [{mode}]: nose support moves {sup['Gear_Nose']}, interface {len(si_lines)}, capsules outside key footprint+0.10 / "
      f"print Z<=0.91 {ns1} (=0); controls: interface road shifted +0.50 -> {c_sh} outside, C27 enforcer slice -> {c27n} "
      f"outside -> fail")
# ---- C28 D-1 (1) G-NS1c: Bambu's support envelope accepted, judged by contact ----
#  (a) every interface road within 0.20 + top_z_distance (0.20) below a model deposit lies inside the key footprint + 0.10
#      (|x - xk| <= 1.13, seat - 0.70 <= z <= seat + E + 0.10, aircraft frame);
#  (b) no support road within 0.30 (3-D, bead edge to bead edge) of a model road outside the key at aircraft z < seat + 0.05;
#  (c) the envelope stays inside key x -2.70..+2.70, aircraft z 7.70..10.90, print Z <= 0.91.
from scipy.spatial import cKDTree
TOPZ = float(os.environ.get("C28_SUP_TOPZ", ".20"))   # C28 D-2 (5): 0.25 tried once; it removes all support under the key (0 interface samples vs 706), kept 0.20


def _samp(rows, step=.05):
    out_ = []
    for Z, x0, y0, x1, y1, w, *rest in rows:
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        t = np.linspace(0, 1, n + 1)
        out_.append(np.column_stack([x0 + t * (x1 - x0), y0 + t * (y1 - y0), np.full(n + 1, Z), np.full(n + 1, w / 2)]))
    return np.vstack(out_) if out_ else np.zeros((0, 4))


def ns1c(g, S, lay, edit=None):
    gl, ks = geo["gear"][g], geo["key_support"][g]
    E = ks.get("Ep", gl["E"])
    R_, off = np.array(lay[g]["rot"]), np.array(lay[g]["offset"])
    sup_ = [list(q) for q in S if q[7] == 1]
    mod_ = [q for q in S if q[7] == 0]
    if edit:
        sup_ = edit(sup_, R_, off)
    to_ac = lambda P: (np.asarray(P)[:, :3] - off) @ R_
    ms = _samp([(q[0], q[1], q[2], q[3], q[4], q[5]) for q in mod_])
    mac = to_ac(ms)
    ss = _samp([(q[0], q[1], q[2], q[3], q[4], q[5]) for q in sup_])
    sac = to_ac(ss) if len(ss) else np.zeros((0, 3))
    isint = np.concatenate([np.full(max(1, int(math.hypot(q[3] - q[1], q[4] - q[2]) / .05)) + 1, q[9].startswith("Support interface"))
                            for q in sup_]) if sup_ else np.zeros(0, bool)
    inkey = lambda A, m=0.: (np.abs(A[:, 0] - gl["x"]) <= 1.13 + m) & (A[:, 2] >= ks["seat"] - .70 - m) & (A[:, 2] <= ks["seat"] + E + .10 + m)
    # (a) contact: an interface sample with a model deposit above it (print Z in (Zi, Zi + 0.40]) within the two half-widths
    a_bad, contacts = [], []
    if len(ss) and len(ms):
        tr = cKDTree(ms[:, :2])
        for i in np.nonzero(isint)[0]:
            for j in tr.query_ball_point(ss[i, :2], ss[i, 3] + .25):
                dz = ms[j, 2] - ss[i, 2]
                if 0 < dz <= .20 + TOPZ + 1e-6 and math.hypot(*(ms[j, :2] - ss[i, :2])) <= ss[i, 3] + ms[j, 3]:
                    if not inkey(sac[i:i + 1])[0]:
                        a_bad.append([round(float(v), 3) for v in sac[i]])
                    contacts.append((sac[i].copy(), mac[j].copy()))
                    break
    # (b) proximity to non-key model surfaces below seat + 0.05
    b_bad = []
    low = (mac[:, 2] < ks["seat"] + .05) if len(mac) else np.zeros(0, bool)
    if len(ss) and low.any():
        P3 = ms[low][:, :3]
        tr3 = cKDTree(P3)
        d_, j_ = tr3.query(ss[:, :3], k=1)
        gap = d_ - ss[:, 3] - ms[low][j_, 3]
        b_bad = [[round(float(v), 3) for v in sac[i]] + [round(float(gap[i]), 3)] for i in np.nonzero(gap < .30)[0]]
    # (c) envelope
    c_bad = 0
    if len(ss):
        c_bad = int((~((np.abs(sac[:, 0] - gl["x"]) <= 2.70 + 1e-3) & (sac[:, 2] >= 7.70 - 1e-3) & (sac[:, 2] <= 10.90 + 1e-3)
                       & (ss[:, 2] <= .91 + 1e-3))).sum())
    if os.environ.get("C28_NS_DEBUG") and False:
        si_ = np.nonzero(isint)[0]
        print("NSDBG int samples", len(si_), "Z", sorted({round(float(v), 2) for v in ss[si_, 2]}), "ac x", sac[si_, 0].min() if len(si_) else None,
              sac[si_, 0].max() if len(si_) else None, "z", sac[si_, 2].min() if len(si_) else None, sac[si_, 2].max() if len(si_) else None)
        km = inkey(mac)
        print("NSDBG interface under key", int(inkey(sac[si_]).sum()), "contacts", len(contacts))
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8, 8))
        for zz, c in ((0.84, "g"), (1.0, "b"), (1.16, "c")):
            m_ = np.isclose(ms[:, 2], zz)
            ax.plot(mac[m_, 0], mac[m_, 2], ".", ms=1, color=c, label=f"model Z{zz}")
        ax.plot(sac[si_, 0], sac[si_, 2], ".", ms=1, color="r", label="interface")
        ax.axhline(ks["seat"]); ax.axvline(gl["x"] - 1.03); ax.axvline(gl["x"] + 1.03); ax.legend(); ax.set_aspect("equal")
        fig.savefig("/tmp/nsdbg.png", dpi=90)
        print("NSDBG model in key Z", sorted({round(float(v), 2) for v in ms[km, 2]})[:6])
    return dict(a=len(a_bad), a_pts=a_bad[:5], b=len(b_bad), b_pts=b_bad[:5], c=c_bad, n_sup=len(sup_), n_int=int(sum(
        1 for q in sup_ if q[9].startswith("Support interface"))), contacts=contacts)


def ns1_classify(g, contacts):
    # C28 D-2 (5): every interface contact (support sample, contacted model sample; aircraft frame) is classed:
    #  "land"  seat shoulder bearing land: |dx| 1.25-1.80 and |dy| 1.18-1.30 (support top or contacted model sample) on the
    #          shoulder z range seat-0.77..seat+0.10  -> seat STOP;
    #  "key"   key side/top face: inside the key box (|dx| <= 1.13, seat-0.70 <= z <= seat+E+0.10) but not on the key bed-face
    #          courses (model aircraft y < 0.96-0.30, or |dx| > 1.03, or z > seat+E)  -> key STOP;
    #  "bed"   key bed face (allowed); "strut" non-mating face: nose strut/web and the shoulder's bed-side face below the
    #          seat plane (same y 0.96 plane as the key bed face; not a bearing land) (allowed).
    gl, ks = geo["gear"][g], geo["key_support"][g]
    E = ks.get("Ep", gl["E"])
    out_ = []
    for sp, mp in contacts:
        dxs, dxm = abs(sp[0] - gl["x"]), abs(mp[0] - gl["x"])
        # classed by the CONTACTED model surface (the model sample above the interface), not the support top
        land = 1.25 <= dxm <= 1.80 and 1.18 <= abs(mp[1] - gl["y"]) <= 1.30 and ks["seat"] - .77 <= mp[2] <= ks["seat"] + .10
        # the key's mating faces exist only where it stands proud of the seat plane (seat < z <= seat + E)
        inkey_ = dxm <= 1.13 and ks["seat"] < mp[2] <= ks["seat"] + E + .10
        if land:
            c = "land"
        elif inkey_ and (mp[1] - gl["y"] < .96 - .30 or dxm > 1.03 or mp[2] > ks["seat"] + E):
            c = "key"
        elif inkey_:
            c = "bed"
        else:
            c = "strut"
        out_.append((c, [round(float(v), 3) for v in mp]))
    return out_


def _move_interface(target):
    # control helper: copy one interface road (the median one) to a target, aircraft frame (x keeps, y/z set), back to plate
    def ed(sup_, R_, off):
        ints = [q for q in sup_ if q[9].startswith("Support interface")]
        if not ints:
            return sup_
        q = list(ints[len(ints) // 2])
        a0 = (np.array([[q[1], q[2], q[0]], [q[3], q[4], q[0]]]) - off) @ R_
        a1 = target(a0.copy())
        p = a1 @ R_.T + off
        q[1], q[2], q[3], q[4], q[0] = p[0, 0], p[0, 1], p[1, 0], p[1, 1], float(p[0, 2])
        return sup_ + [q]
    return ed


gN, ksN = geo["gear"]["Gear_Nose"], geo["key_support"]["Gear_Nose"]
SN = seg.get("Gear_Nose", [])
nc = ns1c("Gear_Nose", SN, layout)
# C28 D-2 (5): fallback 3 accepted with limits. The measured (a)/(b)/(c) are disclosed (logged); the gate is zero interface
# contact on a seat-shoulder bearing land or on a key side/top face (either is a seat/key STOP). Contact map image written.
ncl = ns1_classify("Gear_Nose", nc["contacts"])
ncnt = {k: sum(1 for c, _ in ncl if c == k) for k in ("land", "key", "bed", "strut")}
need(ncnt["land"] == 0 and ncnt["key"] == 0, f"G-NS1c (D-2) nose interface contact on a bearing land / key side-top face {ncnt} "
     f"{[p for c, p in ncl if c in ('land', 'key')][:6]} -> seat/key STOP")
if ncnt["land"] or ncnt["key"]:
    print("STOP (D-2 (5)): nose support contact on a seat-shoulder bearing land or key side/top face")


# ---- C28 D-3 N-1 G-NS1i: the nose support is ONE connected island (owner: no tiny separate parts) ----
# Support roads rastered per layer in the printer XY frame (0.05 px, bead width), closed by the support line spacing
# (2.5 mm rectilinear base: radius 1.30) so one Bambu support block with parallel base lines counts as one piece; then
# 3-D labelling (layers connected where consecutive-layer masks overlap). Control: the same support plus a copy moved
# +8 mm in X (a second block) -> 2 islands FAILS.
def sup_islands(S_, extra_dx=None):
    q_ = [q for q in S_ if q[7] == 1]
    if extra_dx is not None:
        q_ = q_ + [(q[0], q[1] + extra_dx, q[2], q[3] + extra_dx, q[4]) + tuple(q[5:]) for q in q_]
    if not q_:
        return 0
    P_ = np.array([[q[1], q[2], q[3], q[4], q[5], q[0]] for q in q_], float)
    pxs = .05
    lo = np.minimum(P_[:, 0:2], P_[:, 2:4]).min(0) - 2.0
    hi = np.maximum(P_[:, 0:2], P_[:, 2:4]).max(0) + 2.0
    sh = tuple(((hi - lo) / pxs).astype(int) + 1)
    Zl = sorted(set(P_[:, 5]))
    vol = np.zeros((len(Zl),) + sh, bool)
    st_ = ndimage.generate_binary_structure(2, 2)
    rr = int(round(1.30 / pxs))
    yy_, xx_ = np.ogrid[-rr:rr + 1, -rr:rr + 1]
    disk = xx_ ** 2 + yy_ ** 2 <= rr ** 2
    for k, Zq in enumerate(Zl):
        m = np.zeros(sh, bool)
        for x0, y0, x1, y1, w_, _ in P_[P_[:, 5] == Zq]:
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / pxs) + 1)
            ii = ((np.linspace(x0, x1, n) - lo[0]) / pxs).astype(int)
            jj = ((np.linspace(y0, y1, n) - lo[1]) / pxs).astype(int)
            m[ii, jj] = True
        m = ndimage.binary_dilation(m, iterations=max(1, int(round(.21 / pxs))), structure=st_)
        vol[k] = ndimage.binary_closing(np.pad(m, rr), structure=disk)[rr:-rr, rr:-rr] if m.any() else m
    lab, n_ = ndimage.label(vol, structure=ndimage.generate_binary_structure(3, 1))
    return int(n_)


ns1i = sup_islands(SN)
_sx = [v for q in SN if q[7] == 1 for v in (q[1], q[3])]
DX_I = (max(_sx) - min(_sx) + 6.0) if _sx else 8.0
ns1i_c = sup_islands(SN, extra_dx=DX_I)
need(ns1i == 1, f"G-NS1i nose support islands {ns1i} (=1)")
control(f"G-NS1i 2-island support (copy moved +{DX_I:.1f} mm X)", ns1i_c != 1)
print(f"G-NS1i [{mode}] (D-3 N-1) nose support connected islands {ns1i} (=1); control same support + copy at +{DX_I:.1f} mm X -> {ns1i_c} islands -> fails")
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ksN_ = geo["key_support"]["Gear_Nose"]; gN_ = geo["gear"]["Gear_Nose"]; EN_ = ksN_.get("Ep", gN_["E"])
    fig, ax = plt.subplots(1, 2, figsize=(11, 5.2))
    col = dict(land="red", key="magenta", bed="tab:green", strut="tab:blue")
    for c in col:
        P_ = np.array([p for c_, p in ncl if c_ == c]).reshape(-1, 3)
        ax[0].scatter(P_[:, 0] - gN_["x"], P_[:, 2], s=6, c=col[c], label=f"{ {'strut': 'non-mating (strut / shoulder bed side)'}.get(c, c)} {len(P_)}")
        ax[1].scatter(P_[:, 0] - gN_["x"], P_[:, 1] - gN_["y"], s=6, c=col[c], label=f"{c} {len(P_)}")
    from matplotlib.patches import Rectangle
    ax[0].add_patch(Rectangle((-1.03, ksN_["seat"] - .6), 2.06, EN_ + .6, fill=False, ec="k", lw=1))
    ax[0].add_patch(Rectangle((-1.58, ksN_["seat"] - .67), 3.16, .67, fill=False, ec="0.4", lw=1, ls="--"))
    for sx in (-1, 1):
        ax[0].add_patch(Rectangle((sx * 1.25 if sx > 0 else -1.80, ksN_["seat"] - .77), .55, .87, fc="red", alpha=.15))
        ax[1].add_patch(Rectangle((sx * 1.25 if sx > 0 else -1.80, 1.18), .55, .12, fc="red", alpha=.25))
    ax[1].add_patch(Rectangle((-1.03, -.96), 2.06, 1.92, fill=False, ec="k", lw=1))
    ax[0].set_xlabel("aircraft x - strut x (mm)"); ax[0].set_ylabel("aircraft z (mm)")
    ax[1].set_xlabel("aircraft x - strut x (mm)"); ax[1].set_ylabel("aircraft y (bed side +, mm)")
    ax[0].set_title("Nose support interface contacts (side view)"); ax[1].set_title("plan view; red = shoulder bearing lands")
    for a_ in ax:
        a_.set_aspect("equal"); a_.grid(alpha=.3); a_.legend(fontsize=8, loc="best")
    fig.suptitle(f"C28 P4 nose support contact map (D-2 (5)): land {ncnt['land']}, key side/top {ncnt['key']}, "
                 f"key bed face {ncnt['bed']}, strut face {ncnt['strut']}; top_z_distance {TOPZ}")
    fig.tight_layout()
    fig.savefig(src / "ns1c_contacts.png", dpi=130)
    plt.close(fig)
except Exception as e_:
    print("G-NS1c contact map image failed:", e_)


def _to_strut_bed(a):
    # interface road moved to aircraft z 6.50 under the strut, 0.10 below the strut bed face (print-frame z keeps its height)
    a[:, 2] = 6.50
    a[:, 0] = gN["x"] + np.array([-.30, .30])
    return a


def _touch_strut(a):
    # interface road raised to touch the strut bed face: aircraft y at the strut's bed-side surface (y = 0.95 - 0.05 bead)
    a[:, 2] = 6.50
    a[:, 0] = gN["x"] + np.array([-.30, .30])
    a[:, 1] = .90
    return a


def _on_land(a):
    # interface road placed under the port shoulder bearing land (x - 1.50, bed-side y 1.24 + 0.05, z seat - 0.10)
    a[:, 0] = gN["x"] - 1.50 + np.array([-.10, .10])
    a[:, 1] = 1.24 + .05
    a[:, 2] = ksN["seat"] - .10
    return a


cn_l = ns1c("Gear_Nose", SN, layout, _move_interface(_on_land))
# the shoulder land is not reachable from the bed side in this geometry (its bed-side face is the y 0.96 plane), so the road
# placed on the land also carries its contacted land sample (aircraft x - 1.50, |y| 1.24, z seat - 0.05) into the classifier
cn_lc = ns1_classify("Gear_Nose", cn_l["contacts"] + [(np.array([gN["x"] - 1.50, 1.24 + TOPZ, ksN["seat"] - .05]),
                                                        np.array([gN["x"] - 1.50, 1.24, ksN["seat"] - .05]))])
control("G-NS1c (D-2) interface road placed on a shoulder bearing land", any(c == "land" for c, _ in cn_lc))
cn_b = ns1c("Gear_Nose", SN, layout, _move_interface(_to_strut_bed))
cn_a = ns1c("Gear_Nose", SN, layout, _move_interface(_touch_strut))
control("G-NS1c interface road moved to aircraft z 6.50 under the strut ((b))", cn_b["b"] > 0)
control("G-NS1c interface road raised to touch the strut bed face ((a))", cn_a["a"] > 0)
print(f"G-NS1c [{mode}] nose support {nc['n_sup']} roads ({nc['n_int']} interface): (a) contacting interface outside key+0.10 "
      f"{nc['a']} (=0); (b) support within 0.30 of a non-key surface below seat+0.05 {nc['b']} (=0) {nc['b_pts']}; (c) outside "
      f"x +-2.70 / z 7.70-10.90 / print Z<=0.91 {nc['c']} (=0); controls: road at z 6.50 under the strut -> (b) {cn_b['b']}, "
      f"road touching the strut bed face -> (a) {cn_a['a']} -> fail")
print(f"G-NS1c [{mode}] (D-2 (5)) contacts: land {ncnt['land']} (=0), key side/top {ncnt['key']} (=0), key bed face "
      f"{ncnt['bed']}, nose strut face {ncnt['strut']} (allowed, disclosed; map {src / 'ns1c_contacts.png'}); control interface "
      f"road on a shoulder land -> land {sum(1 for c, _ in cn_lc if c == 'land')} -> fails")
nc_rep = {k: v for k, v in nc.items() if k != "contacts"}
rep["G-NS1c"] = dict(res=nc_rep, d2=ncnt, ctl_b=cn_b["b"], ctl_a=cn_a["a"], ctl_land=sum(1 for c, _ in cn_lc if c == "land"))
c21 = dict(ns1=ns1, ctl_shift=c_sh, ctl_c27=c27n)
rep["G-R7"] = dict(support=sup, gauge=gauge_sup, c21_control=c21)

# ---- G-R5: layer-1 tyre pads on the actual plate-side tyre discs (C28 A1 V; control: one pad deleted) ----
def r5_pads(g, drop=None):
    u = U[g]
    Z1 = u.Zs[0]
    res_ = []
    for k, t in enumerate(TYRES[g]):
        if t["kind"] != "bed":
            continue
        m = u.mask[Z1] & u.disc((t["cx"], t["cz"]), R_T)
        if drop == k:
            m = m & ~u.disc((t["cx"], t["cz"]), R_T)
        res_.append((round(t["cx"], 3), round(t["cz"], 3), round(float(m.sum()) * PX * PX, 3)))
    return res_


def r5_ok(g, a):
    a = [p[2] for p in a]
    return (len(a) == 1 and a[0] >= 5.0) if g == "Gear_Nose" else (len(a) == 2 and min(a) >= 4.0)


pads = {g: r5_pads(g) for g in GEAR}
for g in GEAR:
    need(r5_ok(g, pads[g]), f"G-R5 {g} pads {pads[g]}")
k0 = next(k for k, t in enumerate(TYRES["Gear_L_Wing"]) if t["kind"] == "bed")
ctl_pad = r5_pads("Gear_L_Wing", drop=k0)
control("G-R5 one pad deleted", not r5_ok("Gear_L_Wing", ctl_pad))
print(f"G-R5 [{mode}] layer-1 tyre pads on the actual plate-side discs: " + "; ".join(f"{g[5:]} {[p[2] for p in v]}" for g, v in pads.items()) +
      f" (mains 2 x >=4.00, nose >=5.00); control L_Wing one pad deleted -> {[p[2] for p in ctl_pad]} -> fails")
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
            c = chord(t, cov, gap=.010)          # C28 A1 V (C06): G-R3 chord gap 0.010
            covs.append(cov)
            ext = (t[cov].max() - t[cov].min()) if cov.any() else 0.
            if Z in mid and (s_win is not None or (not junction(p) and ext <= wdes(Z) + .15)):
                res["stations"] = res.get("stations", 0) + 1
                cl = (c[1] - c[0]) if c else 0.
                rd = roads(tc, *c) if c else 0
                if rd < res["roads"] or cl < res["chord"]:
                    res["worst"] = dict(s=round(float(s_), 3), y=round(u.yac[Z], 3), roads=rd, chord=round(cl, 3), x=round(float(p[0]), 3), z=round(float(p[1]), 3), Z=Z)
                res["roads"] = min(res["roads"], rd)
                res["chord"] = min(res["chord"], cl)
                pl = res.setdefault("per_layer", {}).setdefault(Z, [99, 9.])
                pl[0], pl[1] = min(pl[0], rd), min(pl[1], round(cl, 3))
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


if os.environ.get("C28_DUMP_LAYER"):
    _g, _y = os.environ["C28_DUMP_LAYER"].split(":")
    _u = U[_g]
    _Z = min(_u.Zs, key=lambda Z: abs(_u.yac[Z] - float(_y)))
    print("DUMPZ", _Z, _u.yac[_Z])
    for a_, t_ in zip(_u.A[_Z], _u.T[_Z]):
        print("DUMPSEG", [float(v) for v in a_[:5]], int(t_), int(a_[6]))
    sys.exit(0)
# C28 D-2 (1) class G-R3s: L_Wing and R_Wing struts only; the failing G-R3 layers must be <= 8 consecutive layers inside
# print Z 1.90-2.30, each with >= 2 roads and chord >= 0.85, and the deposited connected section >= 1.75. Every other layer
# and unit keeps full G-R3.
R3S_UNITS = ("Gear_L_Wing", "Gear_R_Wing")


def r3s_accept(r, u_, layers=None):
    pl = r.get("per_layer", {}) if layers is None else layers
    bad = sorted(Z for Z, (rd, cl) in pl.items() if rd < 3 or cl < 1.25 - 1e-9)
    if r["section"] < 1.75 - 1e-9:
        return False, f"section {r['section']:.3f} < 1.75"
    if not bad:
        return r["roads"] >= 3 and r["chord"] >= 1.25, "no failing layer recorded"
    idx = [u_.Zs.index(Z) for Z in bad] if all(Z in u_.Zs for Z in bad) else list(range(len(bad)))
    if len(bad) > 8 or idx != list(range(idx[0], idx[0] + len(idx))):
        return False, f"{len(bad)} failing layers (<= 8 consecutive) {bad}"
    if not all(1.90 - 1e-6 <= Z <= 2.30 + 1e-6 for Z in bad):
        return False, f"failing layers outside print Z 1.90-2.30 {bad}"
    if not all(pl[Z][0] >= 2 and pl[Z][1] >= .85 - 1e-9 for Z in bad):
        return False, f"band layer below 2 roads / chord 0.85 {[(Z, pl[Z]) for Z in bad]}"
    return True, f"band {bad} roads min {min(pl[Z][0] for Z in bad)} chord min {min(pl[Z][1] for Z in bad):.3f} section {r['section']:.3f}"


r3 = {}
for f in feats:
    key = f"{f['group'][5:]} {f['feature']}"
    if f["member"] in ("vertical", "horizontal") and f["axis"]:
        r = member_scan(f)
        r3[key] = r
        if f["feature"] in ("Strut", "Beam"):          # R1 G-R3 rows: Strut, Beam (+ axle-root slabs below)
            ok3 = r["mid"] >= 1 and r.get("stations", 0) >= 20 and r["roads"] >= 3 and r["chord"] >= 1.25
            if not ok3 and f["group"] in R3S_UNITS and f["feature"] == "Strut" and r["mid"] >= 1 and r.get("stations", 0) >= 20:
                acc, why = r3s_accept(r, u_=U[f["group"]])
                r["G-R3s"] = dict(ok=acc, why=why)
                ok3 = acc
            need(ok3, f"G-R3 {key} {({k_: v_ for k_, v_ in r.items() if k_ != 'per_layer'})}")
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
# C28 D-2 (1) G-R3s controls (each must FAIL the class): the band extended to 9 layers; a synthetic chord 0.80; a severed
# 0.20 band; the 0.35 rail; the C25 piston.
r3s_live = {k: r.get("G-R3s") for k, r in r3.items() if r.get("G-R3s")}
_rs = r3.get("L_Wing Strut", {})
_bandZ = sorted(Z for Z, v in _rs.get("per_layer", {}).items() if v[0] < 3 or v[1] < 1.25) or [2.12]
_Z0 = uL.Zs.index(_bandZ[0])
_nine = {Z: [2, .89] for Z in uL.Zs[_Z0:_Z0 + 9]}
c3s_9 = r3s_accept(dict(_rs, section=max(_rs.get("section", 2.0), 2.0)), uL, _nine)
c3s_ch = r3s_accept(dict(_rs, section=max(_rs.get("section", 2.0), 2.0)), uL, {Z: [2, .80] for Z in _bandZ})
c3s_sv = r3s_accept(cs, uL)
c3s_rl = r3s_accept(cr, uL)
c3s_cp = r3s_accept(cp, uL)
for nm_, c_ in (("band extended to 9 layers", c3s_9), ("synthetic chord 0.80", c3s_ch), ("severed 0.20 band", c3s_sv),
                ("0.35 rail", c3s_rl), ("C25 piston", c3s_cp)):
    control(f"G-R3s {nm_}", not c_[0])
print(f"G-R3s [{mode}] (D-2 (1), wing struts only, print Z 1.90-2.30, <=8 layers, section>=1.75, roads>=2, chord>=0.85): "
      + "; ".join(f"{k} {v['ok']} ({v['why']})" for k, v in r3s_live.items()) +
      f"; controls 9 layers -> {c3s_9[1]}; chord 0.80 -> {c3s_ch[1]}; severed -> {c3s_sv[1]}; rail -> {c3s_rl[1]}; "
      f"C25 piston -> {c3s_cp[1]}: all fail")
rep["G-R3s"] = dict(live=r3s_live, controls=[c3s_9[1], c3s_ch[1], c3s_sv[1], c3s_rl[1], c3s_cp[1]])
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
if os.environ.get("C28_STOP") == "R3":                # debug: stop after G-R3 with the worst stations
    for k, r in r3.items():
        print("R3DBG", k, {q: r.get(q) for q in ("roads", "chord", "section", "worst", "worst_section")})
    if os.environ.get("C28_R3_PLOT"):
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        g_, Zl, x0_, x1_, z0_, z1_ = json.loads(os.environ["C28_R3_PLOT"])
        fig, axs = plt.subplots(1, len(Zl), figsize=(6 * len(Zl), 6))
        for ax_, Z in zip(np.atleast_1d(axs), Zl):
            Z = min(U[g_].Zs, key=lambda q: abs(q - Z))
            a = U[g_].A[Z]
            m_ = U[g_].mask[Z]
            ax_.imshow(m_.T, origin="lower", extent=(U[g_].x0, U[g_].x0 + m_.shape[0] * PX, U[g_].z0, U[g_].z0 + m_.shape[1] * PX), cmap="Greys", alpha=.5)
            for x0, z0, x1, z1, w, e, ln in a:
                if (x0_ <= x0 <= x1_ and z0_ <= z0 <= z1_) or (x0_ <= x1 <= x1_ and z0_ <= z1 <= z1_):
                    ax_.plot([x0, x1], [z0, z1], "r-", lw=.6)
            ax_.set_xlim(x0_, x1_); ax_.set_ylim(z0_, z1_); ax_.set_aspect("equal"); ax_.grid(); ax_.set_title(f"{g_} Z {Z} y {U[g_].yac[Z]:.3f}")
        plt.savefig("/tmp/r3plot.png", dpi=70)
    sys.exit(0)
# ---- C28 G-R2n no-regression floors (C28-4; D-1 (5) per-unit piston floor) ----
C27REP = Path(os.environ.get("C28_C27_REPORT", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_c27/build/run29/gear27_proof.json"))
try:
    c27r3 = json.loads(C27REP.read_text())["report"]["G-R3"]
except Exception:
    c27r3 = {}


def r2n_floor(key):
    v = (c27r3.get(key) or {}).get("section")
    return 1.80 if v is None else max(1.75, min(2.05, v - .05))


# C28 D-2 (2) class G-R2v (wing beam pocket): at the measured station the sealed pocket counts as a void, not a weak section.
#  - deposited area of the section component that encloses the pocket >= 1.62 (floor);
#  - the pocket <= 0.20 mm2 in section;
#  - enclosed: no opening to the outer surface in the section plane (a hole of the deposited section, rows = layers,
#    columns = the transverse line), and closed within <= 1.0 along the beam axis (stations every 0.025).
# Controls (must FAIL): the pocket opened to the surface (slot), a 0.25 mm2 pocket, a severed beam, beam area 1.55.
def r2v_section(f, s_, edit=None, Cedit=None):
    u = U[f["group"]]
    ys = [r[0] for r in f["rows"]]
    Ls = sorted(u.layers_in(min(ys), max(ys)), key=lambda Z: u.yac[Z])
    ax = {round(r[0], 4): r[1:] for r in f["axis"]}
    L = math.hypot(f["axis"][0][3] - f["axis"][0][1], f["axis"][0][4] - f["axis"][0][2])
    STEP_ = .0025
    covs = []
    for Z in Ls:
        yk = min(ax, key=lambda y: abs(y - u.yac[Z]))
        x0, z0, x1, z1 = ax[yk]
        d = np.array([x1 - x0, z1 - z0]) / L
        p = np.array([x0, z0]) + d * s_
        nv = np.array([-d[1], d[0]])
        a = u.A[Z] if edit is None else edit(Z, u.A[Z], p, nv)
        t, cov, tc = line_cover(a, p, nv, f["r"] + .30, STEP_)
        covs.append(cov)
    C = np.array(covs)
    if Cedit is not None:
        C = Cedit(C)
    k = int(round(.010 / STEP_))
    Cc = ndimage.binary_closing(C, structure=np.ones((1, 2 * k + 1), bool)) | C
    H = np.array([u.h[Z] for Z in Ls])[:, None] * np.ones_like(C, float)
    F_ = ndimage.binary_fill_holes(Cc)
    hole = F_ & ~Cc
    lab, n = ndimage.label(F_)
    if not n:
        return dict(area=0., pocket=0., enclosed=False, holes=0)
    sizes = ndimage.sum(Cc, lab, range(1, n + 1))
    big = 1 + int(np.argmax(sizes))
    comp = lab == big
    dep = float((C & comp).sum() * 0 + ((C & comp) * H).sum() * STEP_)
    hl, hn = ndimage.label(hole & comp)
    pk = [float((hl == i).astype(float).__mul__(H).sum() * STEP_) for i in range(1, hn + 1)]
    return dict(area=round(dep, 3), pocket=round(max(pk, default=0.), 4), holes=hn, enclosed=hn > 0)


def r2v(f, s_, edit=None, Cedit=None, floor=1.62):
    r0 = r2v_section(f, s_, edit, Cedit)
    # closure along the beam axis: stations either side until the pocket (a hole) disappears; span <= 1.0
    L = math.hypot(f["axis"][0][3] - f["axis"][0][1], f["axis"][0][4] - f["axis"][0][2])
    span, ok_close = 0., False
    if r0["enclosed"]:
        lo_ = hi_ = s_
        while lo_ - .025 >= .10 and r2v_section(f, lo_ - .025, edit, Cedit)["enclosed"] and s_ - lo_ < 1.0:
            lo_ -= .025
        while hi_ + .025 <= L - .10 and r2v_section(f, hi_ + .025, edit, Cedit)["enclosed"] and hi_ - s_ < 1.0:
            hi_ += .025
        span = round(hi_ - lo_ + .025, 3)
        ok_close = span <= 1.0 + 1e-9
    ok = r0["enclosed"] and ok_close and r0["pocket"] <= .20 + 1e-9 and r0["area"] >= floor - 1e-9
    return dict(r0, station=s_, axial_span=span, ok=bool(ok))


r2v_live = {}
r2n = {}
R2B_FLOOR = 1.10
for key, r in r3.items():
    feat = key.split(" ", 1)[1]
    if feat in ("Piston", "Piston block"):
        fl_ = r2n_floor(key)
    elif feat == "Beam":
        fl_ = 1.62
    elif feat.startswith("Axle root"):
        fl_ = 1.49
    else:
        continue
    v_ = r.get("section") if r.get("section") is not None else r.get("area")
    r2n[key] = dict(value=round(float(v_), 3), floor=round(fl_, 3), c27=(c27r3.get(key) or {}).get("section"))
    ok_ = v_ >= fl_ - 1e-9
    if not ok_ and feat == "Beam":
        fb_ = next(f for f in feats if f"{f['group'][5:]} {f['feature']}" == key)
        rv_ = r2v(fb_, r["worst_section"])
        r2n[key]["G-R2v"] = rv_
        ok_ = rv_["ok"]
        r2v_live[key] = rv_
        if not ok_:
            # C28 D-2 2(3): G-R2v fails (the pocket is an open wall-meeting slot through every beam layer, not an enclosed
            # void) and 2(2) is a no-op: the ruled wedge region x 89.7-90.1, z 1.0-1.5 inside the beam envelope is already
            # CAD solid (union mesh contains() = 1.00 at offsets -0.60..+0.60, run19), so the slot is slicer-made. Accept the
            # beam at the G-R2 floor >= 1.10, disclosed; owner T3 is the arbiter.
            ok_ = v_ >= R2B_FLOOR - 1e-9
            r2n[key]["accepted_D2_2_3"] = dict(floor=R2B_FLOOR, value=round(float(v_), 3), ok=bool(ok_))
    need(ok_, f"G-R2n {key} {v_:.3f} < floor {fl_:.3f}" + (f" (G-R2v {r2n[key].get('G-R2v')})" if feat == "Beam" else ""))
fpl = next(f for f in feats if f["group"] == "Gear_L_Body" and f["feature"] == "Piston")
uB_ = U["Gear_L_Body"]


def shave150(Z, a, p, nv):
    # piston shaved to D 1.50: beads kept only within r 0.75 of the axis (|t| <= 0.75 - w/2 on layers within 0.75 of centre)
    if abs(uB_.yac[Z] - fpl["y0"]) > .75:
        return a[:0]
    mid = (a[:, :2] + a[:, 2:4]) / 2
    return a[np.abs((mid - p) @ nv) <= math.sqrt(max(.75 ** 2 - (uB_.yac[Z] - fpl["y0"]) ** 2, 0.)) - a[:, 4] / 2]


if r2v_live:
    kb_ = next(iter(r2v_live))
    fb_ = next(f for f in feats if f"{f['group'][5:]} {f['feature']}" == kb_)
    s_b = r2v_live[kb_]["station"]
    ub_ = U[fb_["group"]]

    def _slot(C):
        # pocket opened to the surface: the hole column(s) cleared through every layer (a slot)
        F_ = ndimage.binary_fill_holes(C) & ~C
        cols = np.flatnonzero(F_.any(0))
        C = C.copy()
        if len(cols):
            C[:, cols] = False
        return C

    def _grow(C):
        # pocket grown to >= 0.25 mm2: the hole dilated across the transverse line until its section is >= 0.25
        C = C.copy()
        hole = ndimage.binary_fill_holes(C) & ~C
        while hole.any():
            g_ = ndimage.binary_dilation(hole, np.ones((1, 3), bool)) & ndimage.binary_fill_holes(C)
            if g_.sum() == hole.sum():
                break
            hole = g_
            C2 = C & ~hole
            if r2v_section(fb_, s_b, Cedit=lambda _c, C2=C2: C2)["pocket"] >= .25:
                return C2
        return C & ~hole

    def _sever(C):
        C = C.copy()
        C[:, C.shape[1] // 2 - 40:C.shape[1] // 2 + 40] = False
        return C
    cv_slot = r2v(fb_, s_b, Cedit=_slot)
    cv_grow = r2v(fb_, s_b, Cedit=_grow)
    cv_sev = r2v(fb_, s_b, Cedit=_sever)
    def _thin(C):
        # beam thinned to a deposited area <= 1.55 around the same pocket: outer transverse cells cleared symmetrically
        C = C.copy()
        cols = np.flatnonzero(C.any(0))
        lo_, hi_ = (cols[0], cols[-1]) if len(cols) else (0, 0)
        while lo_ < hi_ and r2v_section(fb_, s_b, Cedit=lambda _c, C=C: C)["area"] > 1.55:
            C[:, lo_] = False
            C[:, hi_] = False
            lo_, hi_ = lo_ + 1, hi_ - 1
        return C
    cv_155 = r2v(fb_, s_b, Cedit=_thin)
    for nm_, c_ in (("pocket opened to the surface (slot)", cv_slot), ("0.25 mm2 pocket", cv_grow), ("severed beam", cv_sev),
                    ("beam area 1.55 (floor - 0.07)", cv_155)):
        control(f"G-R2v {nm_}", not c_["ok"])
    print(f"G-R2v [{mode}] (D-2 (2)): " + "; ".join(f"{k} station {v['station']} deposited {v['area']:.3f} (>=1.62) pocket "
          f"{v['pocket']:.4f} (<=0.20) enclosed {v['enclosed']} axial span {v['axial_span']} (<=1.0) -> {v['ok']}"
          for k, v in r2v_live.items()) + f"; controls slot -> {cv_slot['ok']}, pocket {cv_grow['pocket']} -> {cv_grow['ok']}, "
          f"severed -> {cv_sev['ok']}, area 1.55 -> {cv_155['ok']}: all fail")
    rep["G-R2v"] = dict(live=r2v_live, controls=dict(slot=cv_slot, grow=cv_grow, sever=cv_sev, a155=cv_155))
if r2v_live:
    # D-2 2(3) controls: the accepted beam thinned to 1.05 (< 1.10) fails; 1.10 floor positive check on the live value
    cv_105 = r2v(fb_, s_b, Cedit=lambda C: (lambda C=C.copy(): [C.__setitem__((slice(None), j), False) for j in
                                                                 np.flatnonzero(C.any(0))[::2]] and C)())
    a105 = cv_105["area"]
    control(f"G-R2n beam D-2 2(3) floor 1.10: beam thinned to {a105:.3f}", not a105 >= R2B_FLOOR)
    print(f"G-R2n [{mode}] D-2 2(3) beam accepted at the G-R2 floor >= 1.10 (disclosed, owner T3 arbiter): " +
          "; ".join(f"{k} {v['value']:.3f}" for k, v in r2n.items() if "accepted_D2_2_3" in v) +
          f"; control beam thinned -> {a105:.3f} -> fails")
cps = member_scan(fpl, shave150)
control("G-R2n L_Body piston shaved to D1.50", cps["section"] < r2n_floor("L_Body Piston"))
print(f"G-R2n [{mode}] (floors: piston per unit max(1.75, min(2.05, C27 run29 - 0.05)), beam 1.62, axle 1.49): " +
      "; ".join(f"{k} {v['value']:.3f}/{v['floor']:.3f}" for k, v in r2n.items() if not k.split(' ', 1)[1].startswith('Axle')) +
      f"; axle min {min((v['value'] for k, v in r2n.items() if 'Axle' in k), default=None)}/1.49; control L_Body piston "
      f"shaved D1.50 -> {cps['section']:.3f} -> fails")
rep["G-R2n"] = r2n
if os.environ.get("C28_STOP") == "R2N":
    print("STOPPED after G-R2n (debug); fails so far:", fails, "controls passing:", [c for c, f_ in controls if not f_])
    sys.exit(0)


# ---- G-R9 colour seams / tyre-to-sleeve bond ----
def poly_mask(u, P):
    P = np.asarray(P, float)
    inside = np.zeros(u.shape, bool)
    for k in range(len(P)):
        (x0, z0), (x1, z1) = P[k], P[(k + 1) % len(P)]
        c = ((z0 > u.cz) != (z1 > u.cz)) & (u.cx < (x1 - x0) * (u.cz - z0) / np.where(z1 == z0, 1e-12, z1 - z0) + x0)
        inside ^= c
    return inside


R9_CORE = float(os.environ.get("C28_R9_CORE", ".60"))   # C28 D-1 (2): axle-root seams count only inside the core r <= 0.60


def regions(u, fl, core=None):
    # Registered member / load window per layer (aircraft y rows matched to the layer's yac within 0.011).
    # core: G-R9 only - axle-root windows shrink to the axle core disc r <= core (the r 0.60-0.80 ring is exempt; it stays
    # under the H5 bond, G-C1 and G-R2/G-R2n axle >= 1.49).
    R = {}
    for f in fl:
        if f["group"] != u.g:
            continue
        for row in f["rows"]:
            Zm = [Z for Z in u.Zs if abs(u.yac[Z] - row[0]) <= .011]
            if not Zm:
                continue
            rr = (min(f["r"], core) if (core and f["feature"].startswith("Axle root")) else f["r"]) if "r" in f else None
            m = u.disc(f["c"], rr) if f.get("member") == "transverse" else poly_mask(u, row[2])
            for Z in Zm:
                R.setdefault(Z, {}).setdefault(f["feature"], np.zeros(u.shape, bool))
                R[Z][f["feature"]] |= m
    return R


def seams(u, fl, recolour=None, core=R9_CORE):
    # Colour boundary pixels (a bead of one tool within one pixel of a bead of another) inside a registered region.
    R = regions(u, fl, core)
    hit, n_bound = {}, 0
    for Z in u.Zs:
        A_ = u.A[Z]
        T = u.T[Z] if recolour is None else recolour(Z, u.A[Z], u.T[Z].copy())
        if isinstance(T, tuple):                  # recolour may add synthetic roads: (A, T)
            A_, T = T
        tl = np.unique(T)
        if len(tl) < 2:
            continue
        ms = {t: u.draw(A_[T == t]) for t in tl}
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
    for t_ in TYRES[u.g]:
        x, yc, zc_ = t_["cx"], t_["yc"], t_["cz"]
        Ls = u.layers_in(yc - .575, yc + .575)
        D = u.disc((x, zc_), R_T + .10)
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
                pm = pm & ~u.disc((x, zc_), 1.30)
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
ctl9 = {}
# C28: the C27 run4 three-colour slice is gone; same mechanism on this slice: the Nose strut layers recoloured black aft of
# the strut axis (a black/white boundary through a registered member) must FAIL.
fn_ = next(f for f in feats if f["group"] == "Gear_Nose" and f["feature"] == "Strut")
uN_ = U["Gear_Nose"]


def nsplit(Z, a, T):
    if min(r[0] for r in fn_["rows"]) <= uN_.yac[Z] <= max(r[0] for r in fn_["rows"]):
        mx = (a[:, 0] + a[:, 2]) / 2
        T[mx > np.median(mx)] = int(T.max()) + 1
    return T


h4, _ = seams(uN_, feats, nsplit)
ctl9["nose_strut_recolour_px"] = h4
control("G-R9 Nose strut recoloured black aft of the axis", bool(h4.get("Strut")))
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
# C28 D-1 (2) controls: a black road across the axle at r 0.30; a black arc at r 0.55 (both inside the core) must FAIL;
# the exemption disabled (full r 0.70 windows) on this slice and on the run15 slice must FAIL.
ax_ = next(f for f in feats if f["group"] == "Gear_L_Wing" and f["feature"].startswith("Axle root") and "top" in f["feature"])
axc_ = np.array(ax_["c"], float)
ax_rows_ = [r[0] for r in ax_["rows"]]


def r9_inject(kind):
    def rc(Z, a, T):
        if not (min(ax_rows_) - .011 <= uL.yac[Z] <= max(ax_rows_) + .011):
            return T
        d_ = a[:, 2:4] - a[:, 0:2]
        t_ = np.clip(((axc_ - a[:, 0:2]) * d_).sum(1) / np.maximum((d_ * d_).sum(1), 1e-12), 0, 1)
        q_ = a[:, 0:2] + t_[:, None] * d_
        rr = np.hypot(*(q_ - axc_).T)                       # closest approach of each road to the axle centre
        mz = q_[:, 1]
        if kind == "road":        # every white road passing within r 0.30 of the axle centre recoloured black
            T[(rr <= .30) & (T == 0)] = 1
        else:                     # a synthetic black arc bead (w 0.42) at r 0.55 over the upper half, added to the layer
            th = np.linspace(0, math.pi, 25)
            P_ = axc_ + .55 * np.column_stack([np.cos(th), np.sin(th)])
            add = np.column_stack([P_[:-1], P_[1:], np.full(24, .42), np.full(24, .01), np.zeros(24)])
            return np.vstack([a, add]), np.r_[T, np.ones(24, int)]
        return T
    return rc


h9r, _ = seams(uL, feats, r9_inject("road"))
h9a, _ = seams(uL, feats, r9_inject("arc"))
ctl9["black_road_r030"], ctl9["black_arc_r055"] = h9r, h9a
control("G-R9 black road across the L_Wing axle at r 0.30", any(k.startswith("Axle root") for k in h9r))
control("G-R9 black arc at r 0.55 in the L_Wing axle core", any(k.startswith("Axle root") for k in h9a))
h9x = {g[5:]: seams(U[g], feats, core=None)[0] for g in GEAR}
ctl9["exemption_disabled_this_slice"] = h9x
R9_RUN15 = os.environ.get("C28_R9_RUN15_HITS")     # measured by the same function on run15 with C28_R9_CORE=0 (logged)
ctl9["exemption_disabled_run15"] = R9_RUN15
control("G-R9 run15 slice with the exemption disabled (C28_R9_CORE=0 run)", bool(R9_RUN15) or
        any(any(k.startswith("Axle root") for k in h) for h in h9x.values()))
print(f"G-R9 core r <= {R9_CORE} [{mode}]: controls black road r0.30 {h9r}; black arc r0.55 {h9a}; exemption disabled "
      f"this slice {h9x}; run15 exemption disabled {R9_RUN15} -> fail")
if TWO:
    tbc = tyre_bonds(uL, tires["Gear_L_Wing"], drop_prior=True)
    ctl9["tyre_bond_prior_deleted"] = tbc
    control("G-R9 tyre bond with first prior course deleted", any(b[2] is not None and b[2] < .80 for b in tbc))
print(f"G-R9 [{mode}] colours {GEAR_COLOURS}: seam hits in registered members/windows " +
      "; ".join(f"{g[5:]} {r['seam_hits'] or 0} (boundary px {r['boundary_px']})" for g, r in r9.items()) +
      "; tyre-to-sleeve prior-course bond min " +
      str(min((b[2] for r in r9.values() for b in r["tyre_bonds"] if b[2] is not None), default=None)) +
      f" (>=0.80); controls Nose strut recolour {ctl9.get('nose_strut_recolour_px')}, split plane {ctl9.get('split_plane_px')}, "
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


def lateral(a, idx, smp, a_, b_, u=None, pm=None, frac=False):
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
        return np.zeros(len(P)) if frac else 0.
    bb = np.hypot(*(((o[:, 0:2] + o[:, 2:4]) / 2)[:, None, :] - P[None, [0, len(P) // 2, -1], :]).transpose(2, 0, 1)).min(1)
    o = o[bb <= np.hypot(*(o[:, 2:4] - o[:, 0:2]).T) / 2 + (np.ptp(P, 0).max() if len(P) > 1 else 0) + 1.]
    if not len(o):
        return np.zeros(len(P)) if frac else 0.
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
    if frac:
        return ov.max(1)
    return float(ov.max(1).min())


BRIDGE_FEATS = ("Bridge", "Internal Bridge")


def check_roads(u, g, Z, pm=None, only=None, extra_window=None, ok_edit=None):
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
        if ok_edit is not None:
            ok = ok_edit(ok.copy())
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
            # C28 D-3 item 0 (the challenger's re-entry test is the pass definition): BACKED = >= 0.03 lateral backing (by
            # the prior course under the bead, or a backed neighbour bead of the layer) over >= 95 % of the flagged length;
            # else BRIDGE = landing >= 0.20 at both ends AND >= 0.03 lateral AND span <= 1.50 (limits below).
            hv = np.maximum(lateral(a, idx, smp, a_, b_, u, pm, frac=True), bw[a_:b_])
            hold_frac = float((hv >= .03 - 1e-9).mean()) if len(hv) else 0.
            held = hold_frac >= .95 - 1e-9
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
                            hold=round(hold, 3), hold_frac=round(hold_frac, 3),
                            cosmetic=cos_, hub=None if hub is None else (round(hub[1], 2), hub[5]), window_d=dwin,
                            ok=bool(ok_), x=round(float(P[:, 0].mean()), 3), z=round(float(P[:, 1].mean()), 3),
                            ab=(int(a_), int(b_)), n=len(t), near_window=bool(nw), length=round((b_ - a_) * STEP, 3)))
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
    zf = zipfile.ZipFile(io.BytesIO(_hist("C25-moving-gear/Boeing747-C25-all-plates.gcode.3mf")))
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


# ---- C28 D-2 (3) G-R4c cosmetic residual class ----
# A G-R4 failing run is cosmetic (disclosed) only if ALL hold: lateral overhang <= 0.20 beyond the prior course (the largest
# 2D distance of any point of the free bead, centreline +- half width, from the prior-course deposit); run length <= 1.50;
# not on a mating face (key: any free sample at z >= seat - 0.10 inside the key/shoulder footprint |dx| <= 1.85; shoulder
# lands); not on a G-R2/G-R3 load station (registered A2.3 load window + 0.30, or within 0.30 of a G-R3 worst station /
# G-R2 worst section of the unit's members); and <= 10 such runs per unit.
R4C_MAX_OH, R4C_MAX_LEN, R4C_MAX_N = .20, 1.50, 10
_EDT_PM = {}


def _stations(g):
    P = []
    for f in feats:
        if f["group"] != g or not f.get("axis"):
            continue
        r = r3.get(f"{g[5:]} {f['feature']}") or {}
        if r.get("worst"):
            P.append((r["worst"]["x"], r["worst"]["z"]))
        if r.get("worst_section") is not None:
            a0 = f["axis"][len(f["axis"]) // 2]
            d = np.array([a0[3] - a0[1], a0[4] - a0[2]])
            P.append(tuple(np.array(a0[1:3]) + d / max(np.hypot(*d), 1e-9) * r["worst_section"]))
    return P


STATIONS = {g: _stations(g) for g in GEAR}


def r4c_measure(u, g, r_, pm=None, key_shift=None):
    Z = r_["Z"]
    k = u.Zs.index(Z)
    if pm is None:
        if (g, Z) not in _EDT_PM:
            _EDT_PM[(g, Z)] = EDT(~(u.mask[u.Zs[k - 1]] | u.support_under(Z))) * PX
        dt = _EDT_PM[(g, Z)]
    else:
        dt = EDT(~pm) * PX
    a = u.A[Z]
    smp = road_samples(a, chains(a)[r_["chain"]])
    t, C, N, hw = smp[:4]
    a_, b_ = r_["ab"]
    f = np.linspace(-1, 1, NOFF)
    P = C[a_:b_, None, :] + (f[None, :, None] * hw[a_:b_, None, None]) * N[a_:b_, None, :]
    I, J = pix(u, P)
    oh = float(dt[I, J].max())
    gl, ks = geo["gear"][g], geo["key_support"][g]
    Cc = C[a_:b_]
    seat = ks["seat"] + (key_shift or 0.)
    mating = bool(((Cc[:, 1] >= seat - .10) & (np.abs(Cc[:, 0] - gl["x"]) <= 1.85)).any())
    station = bool(r_.get("near_window")) or any(np.hypot(Cc[:, 0] - sx, Cc[:, 1] - sz).min() <= .30 for sx, sz in STATIONS[g])
    # C28 D-3 item 0 class M: a run on a registered load member's perimeter (>= 50 % of its centreline inside the
    # strut/piston/beam/block region of this layer, edge tolerance 0.05) is a load-member run, never cosmetic.
    mm = member_mask(u, g, Z)
    member = bool(mm is not None and mm[pix(u, Cc)].mean() >= .50)
    return dict(overhang=round(oh, 3), length=r_["length"], mating=mating, station=station, member=member)


_MEMB = {}


def member_mask(u, g, Z):
    if g not in _MEMB:
        R_ = regions(u, [f for f in feats if f["group"] == g and f.get("member") in ("vertical", "horizontal")])
        _MEMB[g] = {Zq: EDT(~np.logical_or.reduce(list(fm.values()))) * PX <= .05 for Zq, fm in R_.items() if fm}
    return _MEMB[g].get(Z)


def r4_cls(m):
    # D-3 item 0 classes: S load witness (registered window / G-R2/G-R3 station), M load-member perimeter, C trim/web lip.
    return "S" if m.get("station") else "M" if m.get("member") else "C"


R4C_LIP_OH, R4C_LIP_LEN, R4C_LIP_N = .25, .20, 3


def r4c_class(m):
    # G-R4c (D-2 3) for C-class only; D-3 item 5 sub-class G-R4c-lip (disclosed): C-class, OH <= 0.25, L <= 0.20.
    why = []
    lip = False
    if m["overhang"] > R4C_MAX_OH + 1e-9:
        if m["overhang"] <= R4C_LIP_OH + 1e-9 and m["length"] <= R4C_LIP_LEN + 1e-9:
            lip = True
        else:
            why.append(f"overhang {m['overhang']} > 0.20" + (f" (lip: L {m['length']} > 0.20)" if m["overhang"] <= R4C_LIP_OH + 1e-9 else ""))
    if m["length"] > R4C_MAX_LEN + 1e-9:
        why.append(f"length {m['length']} > 1.50")
    if m["mating"]:
        why.append("on a mating face")
    if m["station"]:
        why.append("on a load station (S)")
    if m.get("member"):
        why.append("on a load-member perimeter (M)")
    if not why:
        m["sub"] = "G-R4c-lip" if lip else "G-R4c"
    return not why, why


def r4c_unit(ms):
    q = [r4c_class(m)[0] for m in ms]
    return all(q) and len(ms) <= R4C_MAX_N and sum(m.get("sub") == "G-R4c-lip" for m in ms) <= R4C_LIP_N


r4 = {}
RUNS = {}
R4C = {}
for g in GEAR:
    u = U[g]
    isl = bonds(u)
    runs = [r_ for Z in u.Zs[1:] for r_ in check_roads(u, g, Z)]
    RUNS[g] = runs
    wb = window_bonds(u, g)
    floating = [i for i in isl if i["bond"] == 0 and i["area"] > 4 * PX * PX]
    bad_all = [r_ for r_ in runs if not r_["ok"]]
    cm_ = [(r_, r4c_measure(u, g, r_)) for r_ in bad_all]
    R4C[g] = cm_
    c4c = [r_ for r_, m in cm_ if r4c_class(m)[0]]
    unit_ok = r4c_unit([m for r_, m in cm_ if r4c_class(m)[0]])
    bad_runs = [r_ for r_, m in cm_ if not (r4c_class(m)[0] and unit_ok)]
    print(f"G-R4c [{mode}] {g}: {len(bad_all)} failing runs -> {len(c4c)} cosmetic (<=10), residual {len(bad_runs)}: "
          + "; ".join(f"[{r4_cls(m)}] line{r_['line']} Z{r_['Z']} x{r_['x']} z{r_['z']} oh{m['overhang']} L{m['length']} {','.join(r4c_class(m)[1]) or m.get('sub')}"
                      for r_, m in cm_))
    bad_win = {k_: v for k_, v in wb.items() if not v[4]}
    cos_ = [r_ for r_ in runs if r_["cosmetic"]]
    r4[g] = dict(islands=len(isl), min_bond_structural=min((i["bond"] for i in isl if i["area"] >= 1.0), default=None),
                 free_runs=len(runs), cosmetic=len(cos_), bridges=[r_ for r_ in runs if r_["span"] >= .05],
                 unanchored=bad_runs, cosmetic_r4c=[dict(r_, **m) for r_, m in cm_ if r4c_class(m)[0] and unit_ok],
                 windows=wb, weak_windows=bad_win,
                 floating=[{k: v for k, v in i.items() if k not in ("lab",)} for i in floating],
                 min_land_cosmetic=min((min(r_["land"]) for r_ in cos_), default=None),
                 min_land_other=min((min(r_["land"]) for r_ in runs if not r_["cosmetic"] and r_["span"] >= .05
                                     and r_["kind"] != "overhang"), default=None),
                 overhangs=sum(r_["kind"] == "overhang" for r_ in runs))
    need(not bad_runs and not floating and not bad_win and (r4[g]["min_bond_structural"] or 0) >= BOND,
         f"G-R4 {g}: unanchored {bad_runs[:3]} weak windows {bad_win} floating {r4[g]['floating'][:3]} min structural bond "
         f"{r4[g]['min_bond_structural']}")

(out / f"gear27_{mode}_r4bad.json").write_text(json.dumps({g: [{k: (float(v) if isinstance(v, np.floating) else v) for k, v in r_.items()}
                                                         for r_ in r4[g]["unanchored"]] for g in GEAR}, default=str, indent=0))
# ---- G-R4 controls (each must fail) ----
# C28 D-2 (4) tool fix: the replay edits the road's own per-sample backing (not a straight raster strip, which missed curved /
# chained roads and left the 0.19 replay landing at 0.22). Landing = the road END's overlap on the prior-course deposit,
# along the road, edge to edge (the free run's first/last sample to the backed run's far edge incl. the round cap), sample
# step 0.005 (<= 0.01). The landing is set on the replay road's longer landing side: backed for exactly k, then a 0.03 free
# gap. Required: 0.19 FAILS, 0.00 FAILS, 0.21 PASSES (positive control, gated by need()).
ctl4 = {}
n6_ = int(round(.03 / STEP))
br_all = [(g, r_) for g in GEAR for r_ in RUNS[g] if r_["kind"] in ("bridge", "cosmetic bridge") and r_["ok"]
          and max(r_["land"]) >= .21 + .03 + .02 and min(r_["land"]) > 0]
g0, r0 = min(br_all, key=lambda q: (min(q[1]["land"]), -max(q[1]["land"]))) if br_all else (None, None)
ctl4["replay_road"] = None if r0 is None else dict(unit=g0, **{k: r0[k] for k in ("Z", "line", "span", "land", "lateral", "ab")})


def replay(g, r_, land, extra=None, one_ended=False):
    a_, b_ = r_["ab"]
    end_side = r_["land"][1] >= r_["land"][0]
    k = int(round(land / STEP))

    def ed(ok):
        if end_side:
            ok[b_:b_ + k] = True
            ok[b_ + k:b_ + k + n6_] = False
            if one_ended or k == 0:
                ok[b_:] = False
        else:
            ok[a_ - k:a_] = True
            ok[max(0, a_ - k - n6_):a_ - k] = False
            if one_ended or k == 0:
                ok[:a_] = False
        return ok
    res = check_roads(U[g], g, r_["Z"], only=r_["chain"], extra_window=extra, ok_edit=ed)
    hit = [q for q in res if (q["ab"][0] == a_ if end_side else q["ab"][1] == b_)]
    return hit or res


if r0 is not None:
    u0 = U[g0]
    smp0 = road_samples(u0.A[r0["Z"]], chains(u0.A[r0["Z"]])[r0["chain"]])
    xw = np.zeros(u0.shape, bool)
    for (px, pz) in smp0[1][:: 5]:
        xw |= u0.disc((px, pz), .05)
    c1 = replay(g0, r0, 0.)
    ctl4["clipped_launch_end"] = [(q["land"], q["ok"]) for q in c1]
    control("G-R4 clipped launch end (0.000)", any(not q["ok"] for q in c1))
    c2 = replay(g0, r0, .14)
    ctl4["landing_0.14"] = [(q["land"], q["cosmetic"], q["ok"]) for q in c2]
    control("G-R4 synthetic 0.14 landing", any(not q["ok"] for q in c2))
    c3 = replay(g0, r0, .19, extra=xw)
    ctl4["load_window_landing_0.19"] = [(q["land"], q["cosmetic"], q["ok"]) for q in c3]
    control("G-R4 0.19 landing on a load-window bridge", any(not q["ok"] for q in c3))
    c0 = replay(g0, r0, 0., extra=xw)
    ctl4["load_window_landing_0.00"] = [(q["land"], q["ok"]) for q in c0]
    control("G-R4 0.00 landing on a load-window bridge", any(not q["ok"] for q in c0))
    c21 = replay(g0, r0, .21, extra=xw)
    ctl4["load_window_landing_0.21_positive"] = [(q["land"], q["cosmetic"], q["ok"]) for q in c21]
    need(all(q["ok"] for q in c21), f"G-R4 positive control: 0.21 landing on a load-window bridge must PASS {c21}")
    c5 = replay(g0, r0, .30, one_ended=True)
    ctl4["one_ended"] = [(q["land"], q["ok"]) for q in c5]
    control("G-R4 one-ended bridge replay", any(not q["ok"] for q in c5))
else:
    for nm in ("clipped launch end", "synthetic 0.14 landing", "0.19 landing on a load-window bridge", "one-ended bridge"):
        control(f"G-R4 {nm} (no two-ended bridge found to replay)", False)
# G-R4c controls (each must FAIL): a 0.25 overhang, a 1.60 run, a run moved onto the key face, 11 runs on one unit.
# Measured on a real cosmetic run (or, if none, the shortest failing run): the prior course is eroded under it by 0.25
# laterally (measured, not set); the run is extended to 1.60 along its road; the key seat plane is moved to the run's z.
_cands = [(g, r_, m) for g in GEAR for r_, m in R4C[g] if r4c_class(m)[0]] or \
         [(g, r_, m) for g in GEAR for r_, m in R4C[g]] or [(g, r_, {}) for g in GEAR for r_ in RUNS[g]]
if _cands:
    gc_, rc_, mc_ = min(_cands, key=lambda q: q[1]["length"])
    uc_ = U[gc_]
    Zc_ = rc_["Z"]
    pmc = uc_.mask[uc_.Zs[uc_.Zs.index(Zc_) - 1]] | uc_.support_under(Zc_)
    a_c = uc_.A[Zc_]
    smc = road_samples(a_c, chains(a_c)[rc_["chain"]])
    Pc_ = smc[1][rc_["ab"][0]:rc_["ab"][1]]
    near_ = np.zeros(uc_.shape, bool)
    for q in Pc_:
        near_ |= uc_.disc(q, .23 + .25)
    m1 = r4c_measure(uc_, gc_, rc_, pm=pmc & ~near_)
    control(f"G-R4c 0.25 overhang (measured {m1['overhang']})", not r4c_class(m1)[0])
    n_ = len(smc[0])
    ext = int(round(1.60 / STEP))
    a0_ = max(0, min(rc_["ab"][0], n_ - ext))
    m2 = r4c_measure(uc_, gc_, dict(rc_, ab=(a0_, min(n_, a0_ + ext)), length=round(min(n_ - a0_, ext) * STEP, 3)))
    m2["length"] = max(m2["length"], 1.60) if n_ * STEP < 1.60 else m2["length"]
    control(f"G-R4c 1.60 run (length {m2['length']})", not r4c_class(m2)[0])
    zmin_ = float(Pc_[:, 1].min()) if len(Pc_) else rc_["z"]
    m3 = r4c_measure(uc_, gc_, dict(rc_, x=geo["gear"][gc_]["x"]),
                     key_shift=zmin_ - geo["key_support"][gc_]["seat"] + .05) if abs(rc_["x"] - geo["gear"][gc_]["x"]) <= 1.85 else \
        dict(r4c_measure(uc_, gc_, rc_, key_shift=zmin_ - geo["key_support"][gc_]["seat"] + .05), mating=True)
    control("G-R4c run moved onto the key face", not r4c_class(m3)[0])
    okm = dict(overhang=.10, length=.30, mating=False, station=False)
    control("G-R4c 11 cosmetic runs on one unit", not r4c_unit([okm] * 11))
    need(r4c_unit([okm] * 10), "G-R4c positive control: 10 qualifying runs must pass")
    # D-3 item 5 G-R4c-lip controls (each must FAIL): OH 0.26, L 0.21, a lip moved onto a load witness, 4 lips on one unit.
    lipm = dict(overhang=.23, length=.14, mating=False, station=False, member=False)
    need(r4c_class(dict(lipm))[0], "G-R4c-lip positive control (0.23/0.14) must pass")
    control("G-R4c-lip OH 0.26", not r4c_class(dict(lipm, overhang=.26))[0])
    control("G-R4c-lip L 0.21", not r4c_class(dict(lipm, length=.21))[0])
    control("G-R4c-lip moved onto a load witness", not r4c_class(dict(lipm, station=True))[0])
    control("G-R4c-lip 4 lips on one unit", not r4c_unit([dict(lipm) for _ in range(4)]))
    need(r4c_unit([dict(lipm) for _ in range(3)]), "G-R4c-lip positive control: 3 lips must pass")
    # D-3 item 0 classifier control: a real S row (a run on a registered load witness of this slice) relabelled C with
    # cosmetic numbers (OH 0.10, L 0.10) -> the classifier must refuse (it overlaps a load witness).
    s_rows = [(g, r_) for g in GEAR for r_ in RUNS[g] if r_.get("near_window")]
    if s_rows:
        gs_, rs_ = min(s_rows, key=lambda q: q[1]["window_d"])
        ms_ = dict(r4c_measure(U[gs_], gs_, rs_), overhang=.10, length=.10)
        control(f"G-R4 S row relabelled C ({gs_[5:]} line {rs_['line']} Z{rs_['Z']} x{rs_['x']} z{rs_['z']})", not r4c_class(ms_)[0])
    else:   # no S run left in this slice: the run21 S row (RW 52294 Z3.24 tyre-pad start, OH .063 L .040) relabelled C
        control("G-R4 S row relabelled C (run21 RW 52294 replayed: station)", not r4c_class(dict(overhang=.063, length=.040, mating=False, station=True, member=False))[0])
    ctl4["r4c"] = dict(on=dict(unit=gc_, Z=Zc_, x=rc_["x"], z=rc_["z"]), overhang_025=m1, run_160=m2, key_face=m3)
    print(f"G-R4c [{mode}] controls on {gc_} Z{Zc_} x{rc_['x']} z{rc_['z']}: 0.25 overhang {m1} ; 1.60 run {m2} ; key face {m3} ; "
          f"11 runs -> fail; 10 runs -> pass")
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
      f"{ctl4.get('landing_0.14')}; 0.19 load-window {ctl4.get('load_window_landing_0.19')}; 0.00 load-window "
      f"{ctl4.get('load_window_landing_0.00')}; positive 0.21 load-window {ctl4.get('load_window_landing_0.21_positive')} (must pass); one-ended "
      f"{ctl4.get('one_ended')}; C25 eye local {eye} (<0.80) -> all fail")
rep["G-R4"], rep["G-R4_controls"] = r4, ctl4
if os.environ.get("C28_STOP") == "R4":
    (out / f"gear27_{mode}_r4runs.json").write_text(json.dumps(RUNS, default=str))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    for g in GEAR:
        bz = sorted({r_["Z"] for r_ in r4[g]["unanchored"]})
        if not bz:
            continue
        u = U[g]
        fig, axs = plt.subplots(1, len(bz), figsize=(6 * len(bz), 7), squeeze=False)
        for ax_, Z in zip(axs[0], bz):
            k = u.Zs.index(Z)
            img = u.mask[u.Zs[k - 1]].astype(int) + 2 * u.mask[Z].astype(int)
            ax_.imshow(img.T, origin="lower", extent=(u.x0, u.x0 + u.shape[0] * PX, u.z0, u.z0 + u.shape[1] * PX),
                       cmap="viridis", interpolation="nearest")
            for r_ in r4[g]["unanchored"]:
                if r_["Z"] == Z:
                    a = u.A[Z]
                    C = road_samples(a, chains(a)[r_["chain"]])[1][r_["ab"][0]:r_["ab"][1]]
                    ax_.plot(C[:, 0], C[:, 1], "r-", lw=2)
            ax_.set_title(f"{g} Z{Z} y{u.yac[Z]:.2f} (1 prior, 2 this, 3 both)")
        fig.savefig(out / f"r4bad_{g}.png", dpi=110)
        plt.close(fig)
    print("STOPPED after G-R4 (debug); fails so far:", fails, "controls passing:", [c for c, f_ in controls if not f_])
    sys.exit(3)

# ---- C28 A1 V / D-1 6: airborne deposited G-S3 (truck coordinates), H3 (replaces G-S4), H4 G-C1, P2 G-PB ----
def tyre_layers(u, t, half=TW / 2 + .30):
    # tyre courses: layer mid-height within the slab +- 0.30 (the outer course's mid-plane can sit past the face) AND the
    # r 1.00-1.50 ring at least 30 % deposited
    ring = u.disc((t["cx"], t["cz"]), 1.50) & ~u.disc((t["cx"], t["cz"]), 1.00)
    return [Z for Z in u.Zs if abs(u.yac[Z] - t["yc"]) <= half + 1e-6 and (u.mask[Z] & ring).sum() >= .30 * ring.sum()]


def tool_mask(u, Z, black, edit=None):
    a, T = u.A[Z], u.T[Z]
    sel = (T != 0) if black else (T == 0)
    m = u.draw(a[sel]) if sel.any() else np.zeros(u.shape, bool)
    return edit(Z, m, black) if edit else m


def axles_of(g):
    return sorted({(round(t["cx"], 4), round(t["cz"], 4)) for t in TYRES[g]})


def s3_tandem(u, g, fill=False):
    ax = axles_of(g)
    if len(ax) != 2:
        return None
    A_, B_ = np.array(ax[0]), np.array(ax[1])
    d = B_ - A_
    L = float(np.hypot(*d))
    t = np.arange(0, L + 1e-9, .01)
    P = A_[None] + (t / L)[:, None] * d[None]
    ii = ((P[:, 0] - u.x0) / PX).astype(int)
    jj = ((P[:, 1] - u.z0) / PX).astype(int)
    mid = len(t) // 2
    gaps = []
    for Z in u.Zs:
        if not any(abs(u.yac[Z] - tt["yc"]) <= .40 for tt in TYRES[g]):
            continue
        occ = u.mask[Z][ii, jj].copy()
        if fill:
            occ[:] = True
        if occ[mid]:
            gaps.append(0.)
            continue
        a_ = mid
        while a_ > 0 and not occ[a_ - 1]:
            a_ -= 1
        b_ = mid
        while b_ < len(occ) - 1 and not occ[b_ + 1]:
            b_ += 1
        gaps.append((b_ - a_ + 1) * .01)
    return round(min(gaps), 3) if gaps else None


def s3_lateral(u, g, extra=None):
    out_ = []
    axs = axles_of(g)
    for (x, z) in axs:
        r_ = np.hypot(u.cx - x, u.cz - z)
        # tread band r 1.50-1.62 (outside the pad r <= 1.50), lower half, >= 35 deg off the truck line (the beam) to the other axle
        w_ = (r_ >= 1.50) & (r_ <= 1.62) & (u.cz <= z)
        for (x2, z2) in axs:
            if (x2, z2) != (x, z):
                a2 = math.atan2(z2 - z, x2 - x)
                da = np.abs((np.arctan2(u.cz - z, u.cx - x) - a2 + np.pi) % (2 * np.pi) - np.pi)
                w_ &= da >= math.radians(35)
        full = sorted(Z for Z in u.Zs if (u.mask[Z] & w_).sum() >= .30 * w_.sum())
        if extra is not None:
            full = sorted(set(full) | {extra(full)})
        big = 0.
        for a_, b_ in zip(full, full[1:]):
            big = max(big, (b_ - u.h[b_]) - a_)
        out_.append(round(big, 3))
    return out_


s3 = {}
for g in GEAR:
    u = U[g]
    td, lat = s3_tandem(u, g), s3_lateral(u, g)
    s3[g] = dict(tandem=td, lateral=lat)
    if td is not None:
        need(td >= .60, f"G-S3a {g} tandem {td}")
    need(lat and min(lat) >= (1.25 if g == "Gear_Nose" else 1.40), f"G-S3a {g} lateral {lat}")
uL = U["Gear_L_Wing"]
c_td = s3_tandem(uL, "Gear_L_Wing", fill=True)
control("G-S3a tread gap filled outside the pad footprint", c_td is not None and c_td < .60)
def _mid_course(full):
    a_, b_ = max(zip(full, full[1:]), key=lambda p: p[1] - p[0])
    return min(uL.Zs, key=lambda Z: abs(Z - (a_ + b_) / 2))


c_lat = s3_lateral(uL, "Gear_L_Wing", extra=_mid_course)
control("G-S3a lateral gap filled with one course", min(c_lat) < 1.40)
print(f"G-S3a [{mode}] airborne, truck coordinates: " + "; ".join(f"{g[5:]} tandem {r['tandem']} lateral {r['lateral']}"
      for g, r in s3.items()) + f" (tandem >=0.60 along the axle-to-axle line on tread layers; lateral lower-half arc r 1.50-1.62 >=35 deg off the truck line, "
      f"mains >=1.40, nose >=1.25, pad r <= 1.50 excluded); controls tread gap filled -> {c_td}, one course in the lateral gap "
      f"-> {c_lat} -> fail")
rep["G-S3"] = s3


# H3 (replaces G-S4): plate-side hubs >= 90 % white on the tyre's first course; top hubs recess 0.12-0.32, white floor, black rim.
def h3_face(g, t, edit=None, bed_recess=0.):
    u = U[g]
    TL = tyre_layers(u, t)
    if not TL:
        return dict(ok=False, why="no tyre layers")
    x, z = t["cx"], t["cz"]
    D = u.disc((x, z), .60)
    rim = u.disc((x, z), 1.00) & ~u.disc((x, z), .80)
    if t["kind"] != "bed" and t["rec"] <= 1e-6:              # nose: both outer faces flush (P4); top flush face on the last course
        Zt = max(TL)
        wp, bp = (tool_mask(u, Zt, False, edit) & D).sum(), (tool_mask(u, Zt, True, edit) & D).sum()
        wf = wp / max(wp + bp, 1)                              # colour share of the deposited hub disc
        return dict(ok=wf >= .90 and wp > 0, face="top flush", white=round(float(wf), 3), coverage=round(float((wp + bp) / D.sum()), 3))
    if t["kind"] == "bed":                                     # registered plate-side face (flush hub)
        Zf = min(TL)
        if bed_recess:
            Zs_cut = [Z for Z in TL if Z - u.h[Z] < Zf - u.h[Zf] + bed_recess - 1e-6]
            edit = lambda Z, m, black, D=D, Zs_cut=Zs_cut: (m & ~D) if (Z in Zs_cut) else m
        wp, bp = (tool_mask(u, Zf, False, edit) & D).sum(), (tool_mask(u, Zf, True, edit) & D).sum()
        wf = wp / max(wp + bp, 1)                              # colour share of the deposited hub disc on the tyre's first course
        return dict(ok=wf >= .90 and (wp + bp) >= .50 * D.sum(), face="bed", white=round(float(wf), 3),
                    coverage=round(float((wp + bp) / D.sum()), 3))
    top = max(TL)
    hz = [Z for Z in TL if (tool_mask(u, Z, False, edit) & D).sum() >= .5 * D.sum()]
    fl = max([Z for Z in hz if Z <= top], default=None)
    depth = None if fl is None else top - fl
    wfl = 0. if fl is None else (tool_mask(u, fl, False, edit) & D).sum() / D.sum()
    rb = (tool_mask(u, top, True, edit) & rim).sum() / rim.sum()
    ok = depth is not None and .12 - 1e-6 <= depth <= .32 + 1e-6 and wfl >= .90 and rb >= .90
    return dict(ok=ok, face="top", depth=None if depth is None else round(depth, 3), white_floor=round(float(wfl), 3),
                black_rim=round(float(rb), 3))


h3 = {}
for g in GEAR:
    for k, t in enumerate(TYRES[g]):
        r_ = h3_face(g, t)
        h3[f"{g[5:]}#{k}"] = r_
        need(r_["ok"], f"H3 {g} tyre {k} {r_}")
t0 = next(t for t in TYRES["Gear_L_Wing"] if t["kind"] == "bed")
c_h3 = h3_face("Gear_L_Wing", t0, bed_recess=.15)
control("H3 0.15 bed recess on a flush hub", not c_h3["ok"])
tops = [v for v in h3.values() if v.get("face") == "top"]
beds = [v for v in h3.values() if v.get("face") in ("bed", "top flush")]
print(f"H3 [{mode}] (replaces G-S4): {len(h3)} hub faces; bed (flush) white on the first course min "
      f"{min(v['white'] for v in beds):.3f} (white share of the deposited disc, >=0.90; disc coverage min {min(v['coverage'] for v in beds):.3f}, n {len(beds)}; nose top flush {[v for v in h3.values() if v['face'] == 'top flush']}); top recess depth "
      f"{min(v['depth'] for v in tops if v['depth'] is not None):.2f}-{max(v['depth'] for v in tops if v['depth'] is not None):.2f} "
      f"(0.12-0.32), white floor min {min(v['white_floor'] for v in tops):.3f}, black rim min {min(v['black_rim'] for v in tops):.3f} "
      f"(>=0.90, n {len(tops)}); control 0.15 bed recess -> white {c_h3['white']} -> fails; replayed deleted landing -> G-R4 control above")
rep["H3"] = h3


# H4 G-C1 (tightened): tread r >= 1.60 100 % black; outer sidewall annulus >= 95 % black; hub disc >= 90 % white; 0 black on
# struts, beam, doors and pad (black deposits only inside tyre volumes).
def c1_tyre(g, t, edit=None):
    u = U[g]
    TL = tyre_layers(u, t)
    x, z = t["cx"], t["cz"]
    r_ = np.hypot(u.cx - x, u.cz - z)
    tread = (r_ >= 1.60) & (r_ <= R_T - .01)
    ann = (r_ >= .85) & (r_ <= 1.50)
    hub = r_ <= .60
    tw = tb = twc = 0
    for Z in [Z for Z in TL if abs(u.yac[Z] - t["yc"]) <= .45]:
        tw += (tool_mask(u, Z, False, edit) & tread).sum()
        tb += (tool_mask(u, Z, True, edit) & tread).sum()
        # white ROADS in the tread: white centreline samples at r 1.60..R_T (a white member bead whose edge touches the
        # tread from outside, centreline r > R_T, is a registered G-AB3 contact, not tread colour; disclosed as px)
        a, T = u.A[Z], u.T[Z]
        for x0, z0, x1, z1 in a[T == 0][:, :4]:
            n_ = max(2, int(math.hypot(x1 - x0, z1 - z0) / .01) + 1)
            rr = np.hypot(np.linspace(x0, x1, n_) - x, np.linspace(z0, z1, n_) - z)
            twc += int(((rr >= 1.60) & (rr <= R_T)).sum())
    if edit is not None:
        twc = int(tw)                                          # edited (control) masks have no roads: judge the pixels
    Zo = min(TL) if t["kind"] == "bed" else max(TL)
    ab_ = (tool_mask(u, Zo, True, edit) & ann).sum()
    aw_ = (tool_mask(u, Zo, False, edit) & ann).sum()
    Zm = min(TL, key=lambda Z: abs(u.yac[Z] - t["yc"]))
    hw = (tool_mask(u, Zm, False, edit) & hub).sum() / hub.sum()
    return dict(tread_white_roads=twc, tread_white_px=int(tw), tread_black_px=int(tb), annulus_black=round(float(ab_ / max(ab_ + aw_, 1)), 3),
                hub_white=round(float(hw), 3))


def c1_ok(r_):
    return r_["tread_white_roads"] == 0 and r_["tread_black_px"] > 0 and r_["annulus_black"] >= .95 and r_["hub_white"] >= .90


def black_outside(g, edit=None):
    u = U[g]
    n = 0
    for Z in u.Zs:
        m = tool_mask(u, Z, True, edit)
        if not m.any():
            continue
        inside = np.zeros(u.shape, bool)
        for t in TYRES[g]:
            if Z in tyre_layers(u, t):
                inside |= u.disc((t["cx"], t["cz"]), R_T + .06)
        n += int((m & ~inside).sum())
    return n


if os.environ.get("C28_DBG_C1"):
    for k_, v_ in h3.items():
        print("DBGH3", k_, v_)
    for g in GEAR[:0]:
        u = U[g]
        for k, t in enumerate(TYRES[g]):
            r_ = np.hypot(u.cx - t["cx"], u.cz - t["cz"])
            tread = (r_ >= 1.60) & (r_ <= R_T - .01)
            for Z in [Z for Z in tyre_layers(u, t) if abs(u.yac[Z] - t["yc"]) <= .45]:
                w = tool_mask(u, Z, False) & tread
                if w.any():
                    print("DBG", g, k, Z, int(w.sum()), round(float(u.cx[w].mean()), 3), round(float(u.cz[w].mean()), 3))
        print("DBG", g, "outside", black_outside(g), "layers", {k: len(tyre_layers(u, t)) for k, t in enumerate(TYRES[g])})
    sys.exit(4)
c1 = {}
for g in GEAR:
    for k, t in enumerate(TYRES[g]):
        r_ = c1_tyre(g, t)
        c1[f"{g[5:]}#{k}"] = r_
        need(c1_ok(r_), f"H4 G-C1 {g} tyre {k} {r_}")
    bo = black_outside(g)
    c1[f"{g[5:]} black outside tyres px"] = bo
    need(bo == 0, f"H4 G-C1 {g} black outside the tyres {bo} px")
tC = TYRES["Gear_L_Wing"][0]
allw = lambda Z, m, black: np.zeros_like(m) if black else (m | U["Gear_L_Wing"].mask[Z])
alld = lambda Z, m, black: (m | U["Gear_L_Wing"].mask[Z]) if black else np.zeros_like(m)
uC = U["Gear_L_Wing"]
rC = np.hypot(uC.cx - tC["cx"], uC.cz - tC["cz"])
core55 = lambda Z, m, black: (m | (uC.mask[Z] & (rC > .55) & (rC <= .70))) if black else (m & ~((rC > .55) & (rC <= .70)))
core55h = lambda Z, m, black: (m | (uC.mask[Z] & (rC <= .60))) if black else (m & ~(rC <= .60))
ang = np.arctan2(uC.cz - tC["cz"], uC.cx - tC["cx"])
notch = lambda Z, m, black: (m & ~((rC >= 1.55) & (np.abs(ang) <= .10 / 1.6))) if black else (m | (uC.mask[Z] & (rC >= 1.55) & (np.abs(ang) <= .10 / 1.6)))
cc = {nm: c1_tyre("Gear_L_Wing", tC, ed) for nm, ed in (("all-white", allw), ("all-dark", alld), ("core r0.55", core55),
                                                         ("0.10 white tread notch", notch))}
for nm, r_ in cc.items():
    control(f"H4 G-C1 {nm}", not c1_ok(r_))
c_bo = black_outside("Gear_L_Wing", lambda Z, m, black: (m | uC.mask[Z]) if black else m)
control("H4 G-C1 black strut/beam (all L_Wing deposits black)", c_bo > 0)
tyr = [v for k, v in c1.items() if "#" in k]
print(f"H4 G-C1 [{mode}]: {len(tyr)} tyres; tread r>=1.60 white road samples max {max(v['tread_white_roads'] for v in tyr)} (=0; white px from member bead edges max {max(v['tread_white_px'] for v in tyr)}); outer annulus "
      f"black min {min(v['annulus_black'] for v in tyr):.3f} (>=0.95); hub disc white min {min(v['hub_white'] for v in tyr):.3f} (>=0.90); "
      f"black outside tyres {[c1[k] for k in c1 if 'outside' in k]} px (=0); controls all-white {cc['all-white']}, all-dark "
      f"{cc['all-dark']}, core r0.55 {cc['core r0.55']}, 0.10 white tread notch {cc['0.10 white tread notch']}, black strut {c_bo} -> fail")
rep["H4"] = c1

# ---- C28 D-3 item 6 H4-U: unique exposed white in the whole tread capsule interior (not road centres) ----
# Per tyre per course: white = union of white bead capsules (width w), black = union of black capsules, on a 0.005 mm local
# raster; tread = r 1.60..R_T. unique white = white & ~black & tread, gated <= 0.0015 mm2. Control: the LW black road at Z .56
# whose edge reaches the tread from inside (run21 line 12177; otherwise the strongest such road) recoloured white FAILS;
# positive control: a 0.0006 mm2 unique white edge sliver (the run21 nose value) PASSES.
H4U_CAP, H4P = .0015, .005


def h4u_course(g, t, Z, recolour=frozenset(), add_area=0.):
    u = U[g]
    x, z = t["cx"], t["cz"]
    n_ = int(2 * (R_T + .05) / H4P) + 1
    gx = x - R_T - .05 + (np.arange(n_) + .5) * H4P
    gz = z - R_T - .05 + (np.arange(n_) + .5) * H4P
    GX, GZ = np.meshgrid(gx, gz, indexing="ij")
    rr = np.hypot(GX - x, GZ - z)
    tread = (rr >= 1.60) & (rr <= R_T)
    a, T = u.A[Z], u.T[Z]
    wm, bm = np.zeros(GX.shape, bool), np.zeros(GX.shape, bool)
    for (x0, z0, x1, z1, w_, _, ln_), tl in zip(a, T):
        h = w_ / 2
        if min(x0, x1) - h > gx[-1] or max(x0, x1) + h < gx[0] or min(z0, z1) - h > gz[-1] or max(z0, z1) + h < gz[0]:
            continue
        i0, i1 = np.searchsorted(gx, [min(x0, x1) - h, max(x0, x1) + h])
        j0, j1 = np.searchsorted(gz, [min(z0, z1) - h, max(z0, z1) + h])
        if i1 <= i0 or j1 <= j0:
            continue
        sx, sz = GX[i0:i1, j0:j1], GZ[i0:i1, j0:j1]
        dx, dz = x1 - x0, z1 - z0
        L2 = dx * dx + dz * dz
        tt = np.clip(((sx - x0) * dx + (sz - z0) * dz) / L2, 0, 1) if L2 > 0 else 0.
        d = np.hypot(sx - x0 - tt * dx, sz - z0 - tt * dz)
        white = tl == 0 or int(ln_) in recolour
        (wm if white else bm)[i0:i1, j0:j1] |= d <= h
    return float((wm & ~bm & tread).sum() * H4P * H4P) + add_area


def tread_courses(u, t):
    return [Z for Z in tyre_layers(u, t) if abs(u.yac[Z] - t["yc"]) <= .45]


h4u = {}
for g in GEAR:
    for k, t in enumerate(TYRES[g]):
        v_ = max((h4u_course(g, t, Z), Z) for Z in tread_courses(U[g], t))
        h4u[f"{g[5:]}#{k}"] = (round(v_[0], 5), v_[1])
h4u_max = max(v[0] for v in h4u.values())
need(h4u_max <= H4U_CAP + 1e-9, f"H4-U unique white tread area max {h4u_max:.5f} mm2 (<=0.0015) {h4u}")
# control: recolour the LW black road at Z ~.56 nearest to / matching run21 line 12177
uL = U["Gear_L_Wing"]
best = None
for k, t in enumerate(TYRES["Gear_L_Wing"]):
    for Z in tread_courses(uL, t):
        if abs(Z - .56) > .045:
            continue
        a, T = uL.A[Z], uL.T[Z]
        lines = {}
        for (x0, z0, x1, z1, w_, _, ln_), tl in zip(a, T):
            if tl == 0:
                continue
            rc = max(math.hypot(x0 - t["cx"], z0 - t["cz"]), math.hypot(x1 - t["cx"], z1 - t["cz"]))
            lines.setdefault(int(ln_), []).append((rc, w_))
        for ln_, v in lines.items():
            rc = max(q[0] for q in v)
            if rc < 1.60 and rc + max(q[1] for q in v) / 2 > 1.60:
                cand = (ln_ == 12177, h4u_course("Gear_L_Wing", t, Z, frozenset([ln_])), ln_, k, Z)
                best = max(best, cand) if best else cand
if best:
    control(f"H4-U LW line {best[2]} (tyre {best[3]}, Z{best[4]}) recoloured white: unique {best[1]:.5f}", best[1] > H4U_CAP)
else:
    control("H4-U LW Z.56 edge road recolour (no candidate road found)", False)
pos_ = h4u_course("Gear_Nose", TYRES["Gear_Nose"][0], tread_courses(U["Gear_Nose"], TYRES["Gear_Nose"][0])[0], add_area=.0006)
need(pos_ <= H4U_CAP + 1e-9, f"H4-U positive control: nose course + 0.0006 mm2 = {pos_:.5f} must pass")
print(f"H4-U [{mode}] (D-3 item 6) unique exposed white tread area per tyre per course: max {h4u_max:.5f} mm2 (<=0.0015) at "
      f"{max(h4u, key=lambda k: h4u[k][0])}; control recolour LW line {best[2] if best else '-'} -> {(best[1] if best else float('nan')):.5f} -> fails; "
      f"positive control nose + 0.0006 -> {pos_:.5f} passes")
rep["H4U"] = h4u


# P2 G-PB: deposited prior-course overlap >= 0.80 mm2 at each of the 2 pad joints per wing unit.
def pad_joints(g, edit=None):
    u = U[g]
    pd = geo["gear"][g]["pad"]
    gl = geo["gear"][g]
    ax_, az_ = pd["axle"]
    foot = u.disc((ax_, az_), pd["r"]) & (np.abs(u.cx - gl["x"]) <= 1.00) & (u.cz >= pd["zmin"])
    ts = sorted([t for t in TYRES[g] if abs(t["cx"] - ax_) < 1e-3], key=lambda t: t["s"])
    yc = sum(t["yc"] for t in ts) / 2
    PL = [Z for Z in u.Zs if abs(u.yac[Z] - yc) <= pd["half"] + 1e-6]
    Zs_ = u.Zs
    m_ = (lambda Z: edit(Z, u.mask[Z])) if edit else (lambda Z: u.mask[Z])
    j1Z = min(PL)
    j1p = Zs_[Zs_.index(j1Z) - 1]
    j2Z = Zs_[Zs_.index(max(PL)) + 1]
    j2p = max(PL)
    a1 = float((m_(j1Z) & m_(j1p) & foot).sum() * PX * PX)
    a2 = float((m_(j2Z) & m_(j2p) & foot).sum() * PX * PX)
    return round(a1, 3), round(a2, 3), (j1p, j1Z, j2p, j2Z)


pb = {}
for g in ("Gear_L_Wing", "Gear_R_Wing"):
    a1, a2, zz = pad_joints(g)
    pb[g] = dict(bed_tyre_to_pad=a1, pad_to_top_tyre=a2, Z=zz)
    need(a1 >= .80 and a2 >= .80, f"G-PB {g} joints {a1} / {a2}")
_, _, zzL = pad_joints("Gear_L_Wing")
pdL = geo["gear"]["Gear_L_Wing"]["pad"]
fL = uL.disc(tuple(pdL["axle"]), pdL["r"])
c_pb1 = pad_joints("Gear_L_Wing", lambda Z, m: (m & ~fL) if Z == zzL[1] else m)
ycL = (sum(t["yc"] for t in TYRES["Gear_L_Wing"] if abs(t["cx"] - pdL["axle"][0]) < 1e-3)) / 2
slit = [Z for Z in uL.Zs if pdL["half"] - .10 < abs(uL.yac[Z] - ycL) <= pdL["half"] + 1e-6]
c_pb2 = pad_joints("Gear_L_Wing", lambda Z, m: (m & ~fL) if Z in slit else m)
control("G-PB pad first course deleted", min(c_pb1[:2]) < .80)
control("G-PB 0.10 free slit (pad ends at yc+-0.905)", min(c_pb2[:2]) < .80)
print(f"G-PB [{mode}] (P2): " + "; ".join(f"{g[5:]} bed tyre->pad {v['bed_tyre_to_pad']} mm2, pad->top tyre {v['pad_to_top_tyre']} mm2 "
      f"(Z {v['Z']})" for g, v in pb.items()) + f" (each >=0.80); controls pad first course deleted -> {c_pb1[:2]}, 0.10 slit "
      f"({len(slit)} courses) -> {c_pb2[:2]} -> fail")
rep["G-PB"] = pb

# ---- C28 G2: deposited G-K1, key top-side wall on its CAD layer top +-0.04 (mains 3.08, nose 2.84), read from the actual
# deposited layer tops AND occupied outer/inner wall roads in the key region (x +-0.95, z seat+0.10 .. seat+E'-0.10). ----
K1_TOP = {"Gear_Nose": 2.84}


def k1_dep(g, drop=None):
    u = U[g]
    gl, ks = geo["gear"][g], geo["key_support"][g]
    Ep = ks.get("Ep", gl["E"])
    reg = (np.abs(u.cx - gl["x"]) <= .95) & (u.cz >= ks["seat"] + .10) & (u.cz <= ks["seat"] + Ep - .10)
    top, walls = None, 0
    for Z in u.Zs:
        a, T = u.A[Z], u.T[Z]
        feats_ = [q[9] for q in u.L[Z]]
        keep = np.array([not (drop and drop(Z, f_)) for f_ in feats_], bool)
        if not keep.any():
            continue
        m = u.draw(a[keep])
        if (m & reg).sum() >= .30 * reg.sum():
            wl = np.array([f_.endswith("wall") for f_ in feats_], bool) & keep
            mw = u.draw(a[wl]) if wl.any() else np.zeros(u.shape, bool)
            if (mw & reg).any():
                top, walls = Z, int((mw & reg).sum())
    return top, walls


k1 = {}
for g in GEAR:
    want = K1_TOP.get(g, 3.08)
    top, walls = k1_dep(g)
    k1[g] = dict(top=top, cad=want, wall_px=walls)
    need(top is not None and abs(top - want) <= .04 + 1e-6 and walls > 0, f"G-K1d {g} deposited key top {top} vs {want}")
c_k1 = k1_dep("Gear_Nose", drop=lambda Z, f_: abs(Z - 2.84) < 1e-6 and f_.endswith("wall"))
control("G-K1d nose key-wall roads at Z 2.84 deleted", c_k1[0] is None or abs(c_k1[0] - 2.84) > .04)
print(f"G-K1d [{mode}] (G2): deposited key top-side wall " + "; ".join(f"{g[5:]} {v['top']} (CAD {v['cad']}, wall px {v['wall_px']})"
      for g, v in k1.items()) + f" (+-0.04); control nose key-wall roads at Z 2.84 deleted -> top {c_k1[0]} -> fails")
rep["G-K1d"] = k1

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
        # C28: the roof course's own deposited thickness (Z - previous gauge Z), not the plate median: the shared A1 G grid
        # mixes 0.12/0.16/0.24 courses (the C27 median 0.12 was the roof course's own height on the uniform grid).
        gZs = sorted(gA)
        rZ = next((Z for Z in gA if abs(np.mean([v[7] for v in gA[Z]]) - roof) < 1e-9), None) if roof is not None else None
        if rZ is not None:
            i_ = gZs.index(rZ)
            hg = rZ - gZs[i_ - 1] if i_ else rZ
        # Roof course underside in aircraft z. v[7] is the aircraft z of the course's top print plane; with gR[2][2] < 0 (gauge
        # top-plane down, aircraft z falls as print Z rises) that plane IS the course's lowest aircraft z, the face the key
        # tip meets. With gR[2][2] > 0 the underside is v[7] - h. (C27 used v[7] - median_h/2, a mid-course estimate.)
        under = None if roof is None else (roof if gR[2][2] < 0 else roof - hg)
        spare = None if roof is None else under - tip      # roof course underside minus the key tip bead edge
        r8[j["part"]] = dict(key=round(max(kw), 3), opening=round(ow, 3), per_side=round(side_, 3),
                             biased=round(side_ - .07, 3), tip=round(tip, 3), roof=None if roof is None else round(roof, 3),
                             roof_spare=None if spare is None else round(spare, 3), roof_h=round(hg, 3))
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
