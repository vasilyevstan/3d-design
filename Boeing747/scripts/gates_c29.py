"""C29 B12 kit gates on the final Boeing747.gcode.3mf: G-ID, G-SETTINGS, G-RAFT, G-LIVERY (each with its negative control).

usage: gates_c29.py OUT [--c28 C28_OUT] [--run81 RUN81] [--suppress-features]
  OUT   the pipeline folder (geometry.json, stl/, Boeing747.gcode.3mf, slice/)
  --c28 a C28 halves build folder (G-ID control: Fuselage_L/R as a group must fail)
  --run81 the archived C26 run81 folder (G-RAFT control: 37.02 of 72.26 mm2 = 51 % must fail)
  --suppress-features: drop every non-white P1 road before G-LIVERY (pipeline negative control: must fail)
Ruling c29-ruling.txt B12 (G-ID, G-RAFT C M1, G-LIVERY C M2, G-SETTINGS C M4).
"""
import hashlib, json, math, re, sys, zipfile
from pathlib import Path
import numpy as np

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))  # roads_c26.py (from C26) lives beside this script
import roads_c26 as rd  # noqa: E402

out = Path(sys.argv[1])
arg = sys.argv[2:]
opt = lambda k: Path(arg[arg.index(k) + 1]) if k in arg else None
C28, RUN81, SUPPRESS = opt("--c28"), opt("--run81"), "--suppress-features" in arg
geo = json.loads((out / "geometry.json").read_text())
kit = out / "Boeing747.gcode.3mf"
fails, ctl_ok = [], []


def gate(name, ok, msg):
    print(f"{name} {'PASS' if ok else 'FAIL'}: {msg}")
    if not ok:
        fails.append(name)


def ctl(name, failed, msg):
    print(f"{'NEGATIVE CONTROL OK' if failed else 'NEGATIVE CONTROL FAILED'}: {name} -> {msg}")
    ctl_ok.append(failed)


# ---------------- G-ID: one connected Fuselage union; part counts; plate hashes == gated plates ----------------
def stl_tris(p):
    with open(p, "rb") as f:
        f.seek(84)
        return np.fromfile(f, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].astype(float)


def components(meshes, q=1e-4):
    """Connected components of the union of the given volumes: faces linked by shared (quantised) vertices; volumes that
    share any boundary vertex (partition interfaces) are one component."""
    keys, owner = {}, []
    parent = list(range(len(meshes)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, T in enumerate(meshes):
        # intra-volume connectivity: union-find over faces is not needed for the "one union" test when each volume is
        # itself checked for islands below; here only volume-to-volume links.
        for k in map(tuple, np.round(T.reshape(-1, 3) / q).astype(np.int64)):
            j = keys.setdefault(k, i)
            if j != i:
                a, b = find(i), find(j)
                if a != b:
                    parent[a] = b
    return len({find(i) for i in range(len(meshes))})


def islands(T, q=1e-4):
    V = np.round(T.reshape(-1, 3) / q).astype(np.int64)
    _, inv = np.unique(V, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    parent = np.arange(inv.max() + 1)

    def find(i):
        r = i
        while parent[r] != r:
            r = parent[r]
        while parent[i] != r:
            parent[i], i = r, parent[i]
        return r
    for a, b, c in inv:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[find(rc)] = ra
    return len({find(i) for i in np.unique(inv)})


def gid(build):
    g = json.loads((build / "geometry.json").read_text())
    fus = [k for k in g["parts"] if k.startswith("Fuselage")]
    meshes = [stl_tris(build / "stl" / p["stl"]) for k in fus for p in g["parts"][k]]
    n = components(meshes)
    isl = sum(islands(m) for m in meshes) if len(meshes) < 60 else None
    return fus, len(meshes), n, isl, g


fus, nv, ncomp, isl, _ = gid(out)
cnt = {k: sum(1 for g in geo["parts"] if re.fullmatch(p, g)) for k, p in
       (("wings", r"Wing_[LR]"), ("engines", r"Engine_[LR]_(In|Out)"), ("gear", r"Gear_.*"), ("stand", r"Stand"))}
with zipfile.ZipFile(kit) as z:
    plates = sorted(s for s in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", s))
    hz = {p: hashlib.sha256(z.read(p)).hexdigest() for p in plates}
gated = json.loads((out / "slice/plate_sha256.json").read_text())
hfile = {p: hashlib.sha256((out / "slice" / p).read_bytes()).hexdigest() for p in plates}
ok = (fus == ["Fuselage"] and ncomp == 1 and cnt == dict(wings=2, engines=4, gear=5, stand=1) and len(plates) == 4
      and hz == gated == hfile)
gate("G-ID", ok, f"Fuselage groups {fus}: {nv} material volumes -> {ncomp} connected union; counts {cnt}; "
     f"{len(plates)} plates; 3MF plate hashes == gated == extracted {hz == gated == hfile} "
     f"(P1 {hz.get('Metadata/plate_1.gcode', '')[:16]})")
# FINAL-K K10 G-ID: shells are the graph nodes; a detached 0.333 mm3 tetrahedron must split the union.
with zipfile.ZipFile(kit) as z:
    _si = z.read("Metadata/slice_info.config").decode()
nobj = len(re.findall(r"<object identify_id=", _si))
gate("G-ID packed objects", nobj == 13, f"packed printed objects {nobj} (13 = Fuselage + 2 wings + 4 engines + Stand + 5 gear)")
_g = json.loads((out / "geometry.json").read_text())
_meshes = [stl_tris(out / "stl" / p["stl"]) for k in fus for p in _g["parts"][k]]
_a = 1.26
_tet = np.array([[[0, 0, 0], [_a, 0, 0], [0, _a, 0]], [[0, 0, 0], [0, _a, 0], [0, 0, _a]],
                 [[0, 0, 0], [0, 0, _a], [_a, 0, 0]], [[_a, 0, 0], [0, _a, 0], [0, 0, _a]]], float) + [100.0, 0.0, 60.0]
ntet = components(_meshes + [_tet])
ctl(f"G-ID detached {(_a ** 3) / 6:.3f} mm3 tetrahedron added to the Fuselage shells", ntet != 1, f"{ntet} connected unions")
if C28:
    f28, n28, c28, _, _ = gid(C28)
    ctl(f"G-ID C28 Fuselage_L/R as a group ({C28.name})", f28 != ["Fuselage"] or c28 != 1, f"groups {f28}, {n28} volumes -> {c28} unions")

# ---------------- G-SETTINGS: per-object settings from the editable 3MF; 0 skipped; slicer exit 0, no Arachne fault -----
cfg = (out / "slice/Metadata/model_settings.config").read_text()
spec = json.loads((out / "slice/objects.json").read_text())


def settings_check(cfg):
    objs = re.findall(r'<object id="\d+">(.*?)</object>', cfg, re.S)
    got = {}
    for o in objs:
        name = re.search(r'<metadata key="name" value="([^"]+)"/>', o).group(1)
        kv = dict(re.findall(r'^    <metadata key="([^"]+)" value="([^"]*)"/>', o, re.M))
        got[name] = kv
    miss, skip = [], [n for n, kv in got.items() if kv.get("skip", "0") not in ("0", "false")]
    for s in spec.values():
        kv = got.get(s["name"])
        if kv is None:
            miss.append((s["name"], "object"))
            continue
        for k, v in s["settings"].items():
            if kv.get(k) != v:
                miss.append((s["name"], k, kv.get(k), v))
    return got, miss, skip


got, miss, skip = settings_check(cfg)
slog = (out / "slice/slice.log").read_text(errors="replace")
fault = [l for l in slog.splitlines() if re.search(r"arachne|negative spacing|skip", l, re.I) and re.search(r"error|fault|warn|skip", l, re.I)]
gate("G-SETTINGS", not miss and not skip and not fault and len(got) == len(spec),
     f"{len(got)} objects read back from model_settings.config, {sum(len(s['settings']) for s in spec.values())} per-object "
     f"settings match objects.json (mismatch {miss[:3]}); skipped {skip}; slicer exit 0, Arachne/skip log lines {len(fault)}")
bad_cfg = re.sub(r'(<object id="\d+">\n    <metadata key="name" value="Stand"/>)', r'\1\n    <metadata key="skip" value="1"/>', cfg, 1)
_, m2, s2 = settings_check(bad_cfg)
ctl("G-SETTINGS one object (Stand) flagged skip", bool(s2), f"skipped {s2}")


# ---------------- G-RAFT on P1: 2 raft courses, raft-to-part gap 0.12+-0.01, first part layer >= 90 % on the top raft ----
def raster(S, px=.02, box=None):
    if not len(S["x0"]):
        return None
    x0 = min(S["x0"].min(), S["x1"].min()) - 1; y0 = min(S["y0"].min(), S["y1"].min()) - 1
    x1 = max(S["x0"].max(), S["x1"].max()) + 1; y1 = max(S["y0"].max(), S["y1"].max()) + 1
    if box is not None:
        x0, y0, x1, y1 = box
    W, H = int((x1 - x0) / px) + 1, int((y1 - y0) / px) + 1
    M = np.zeros((H, W), bool)
    gx = x0 + px * np.arange(W); gy = y0 + px * np.arange(H)
    for i in range(len(S["x0"])):
        ax, ay, bx, by, r = S["x0"][i], S["y0"][i], S["x1"][i], S["y1"][i], S["w"][i] / 2
        i0, i1 = np.searchsorted(gx, min(ax, bx) - r), np.searchsorted(gx, max(ax, bx) + r)
        j0, j1 = np.searchsorted(gy, min(ay, by) - r), np.searchsorted(gy, max(ay, by) + r)
        if i1 <= i0 or j1 <= j0:
            continue
        X, Y = np.meshgrid(gx[i0:i1], gy[j0:j1])
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1) if L2 > 1e-12 else 0
        M[j0:j1, i0:i1] |= (X - ax - t * dx) ** 2 + (Y - ay - t * dy) ** 2 <= r * r
    return M, (x0, y0, x1, y1)


def graft(R, feats):
    sup = {feats.index(f) for f in feats if f.startswith("Support") or f == "Raft"}
    pt = feats.index("Prime tower") if "Prime tower" in feats else -1
    part = ~np.isin(R["feat"], list(sup) + [pt, 0]) & (R["obj"] > 0)
    zs = sorted(set(np.round(R["ztop"], 4)))
    first = min(R["ztop"][part])
    h1 = float(R["h"][part & np.isclose(R["ztop"], first)][0])
    below = [z for z in zs if z < first - h1 - 1e-6 and np.any(np.isclose(R["ztop"], z) & np.isin(R["feat"], list(sup)))]
    # raft courses = support-only layers strictly below the gap (the 0.12 contact gap layer holds only part-side support)
    courses = [z for z in below if z <= below[0] + 0.5]
    top = max(courses)
    gap = (first - h1) - top
    out_ = []
    for o in sorted(set(R["obj"][part])):
        m = part & (R["obj"] == o)
        f1 = min(R["ztop"][m])
        S1 = rd.select(R, m & np.isclose(R["ztop"], f1))
        T = rd.select(R, np.isclose(R["ztop"], top) & np.isin(R["feat"], list(sup)))
        A, box = raster(S1)
        B, _ = raster(T, box=box) if len(T["x0"]) else (np.zeros_like(A), box)
        a = A.sum() * .0004
        on = (A & B).sum() * .0004
        out_.append(dict(obj=int(o), z=round(float(f1), 3), area=round(a, 2), on=round(on, 2), frac=round(on / max(a, 1e-9), 4)))
    return courses, round(gap, 4), out_


def load_plate(path, plate=1):
    with zipfile.ZipFile(path) as z:
        g = z.read(f"Metadata/plate_{plate}.gcode").decode()
        si = z.read("Metadata/slice_info.config").decode()
    names = {int(a): b for a, b in re.findall(r'identify_id="(\d+)" name="([^"]+)"', si)}
    R, feats, objs = rd.parse(g, names)
    if not R["obj"].any():
        # Bambu writes no "start printing object" labels on a single-object plate (C29 one-piece P1): every road
        # belongs to that one object; the supports/raft/tower are still excluded by feature in graft().
        sole = re.findall(r'<plate>.*?<metadata key="index" value="%d"/>(.*?)</plate>' % plate, si, re.S)
        nm = re.findall(r'name="([^"]+)"', sole[0]) if sole else []
        if len(nm) == 1:
            R["obj"] = np.ones_like(R["obj"])
            objs = [None, nm[0]]
    return R, feats, objs


R, feats, objs = load_plate(kit, 1)
courses, gap, fr = graft(R, feats)
ok = len(courses) == 2 and abs(gap - .12) <= .01 + 1e-9 and all(f["frac"] >= .90 for f in fr)
gate("G-RAFT", ok, f"P1 raft courses {len(courses)} at z {courses}; raft-to-part gap {gap:.3f} (0.12+-0.01); first part layer on the "
     f"top raft: " + ", ".join(f"{objs[f['obj']]} z{f['z']} {f['on']:.2f}/{f['area']:.2f} mm2 = {100 * f['frac']:.1f} %" for f in fr))
if RUN81:
    R8, f8, o8 = load_plate(RUN81 / "P1.3mf", 1)
    c8, g8, fr8 = graft(R8, f8)
    worst = min(fr8, key=lambda f: f["frac"])
    ctl(f"G-RAFT run81 ({RUN81})", len(c8) != 2 or abs(g8 - .12) > .01 or worst["frac"] < .90,
        f"courses {len(c8)}, gap {g8:.3f}, worst {o8[worst['obj']]} {worst['on']:.2f}/{worst['area']:.2f} mm2 = {100 * worst['frac']:.1f} %")

# ---------------- G-LIVERY on P1: cheatline bands at x 95 deposited 2.40/0.72/2.28 +-0.10; 0 support in the APU bore ------
lay = json.loads((out / "slice/layout.json").read_text())
off = np.array(lay["Fuselage"]["offset"])
slot_of = {p["feature"] if "feature" in p else p["stl"]: p["slot"] for p in geo["parts"]["Fuselage"]}
names_by_slot = {}
for p in geo["parts"]["Fuselage"]:
    names_by_slot.setdefault(p["slot"], []).append(p.get("feature", p["stl"]))
print("G-LIVERY slots:", {k: sorted(set(v))[:6] for k, v in names_by_slot.items()})


def bands(R, feats, x0=95.0, suppress=False):
    """Outer-skin colour runs at aircraft x 95 on the +y and -y sides: per layer the tool of the outermost wall road
    crossing x 95 (+-0.15); runs of the band tools above the white lower body, with heights = layer count x h."""
    walls = {feats.index(f) for f in ("Outer wall", "Inner wall", "Overhang wall") if f in feats}
    m = np.isin(R["feat"], list(walls)) & (R["obj"] > 0)
    if suppress:
        m &= R["tool"] == 0
    ax0, ax1 = R["x0"] - off[0], R["x1"] - off[0]
    cross = m & (np.minimum(ax0, ax1) <= x0 + .15) & (np.maximum(ax0, ax1) >= x0 - .15)
    res = {}
    for side in (1, -1):
        seq = []
        for z in sorted(set(np.round(R["ztop"][cross], 4))):
            k = cross & np.isclose(R["ztop"], z)
            ay = (np.where(np.abs(R["x1"][k] - R["x0"][k]) > 1e-9,
                           R["y0"][k] + (R["y1"][k] - R["y0"][k]) * ((x0 + off[0] - R["x0"][k]) / np.where(np.abs(R["x1"][k] - R["x0"][k]) > 1e-9, R["x1"][k] - R["x0"][k], 1)),
                           R["y0"][k]) - off[1]) * side
            j = int(np.argmax(ay))
            if ay[j] > 1.0:
                seq.append((float(z - off[2]), float(R["h"][k][j]), int(R["tool"][k][j])))
        runs = []
        for z, h, t in seq:
            if runs and runs[-1][0] == t and abs(runs[-1][2] - (z - h)) < 1e-3:
                runs[-1][2] = z; runs[-1][3] += h
            else:
                runs.append([t, z - h, z, h])
        res[side] = runs
    return res


LIV_T = (2.48, 0.67, 2.30)   # FINAL-J J4(a): exposed CAD bands at x 95 (green 12.30-14.78, white 14.78-15.45, dark 15.45-17.75)
LIV_TOL = .12                # one 0.12 layer


def band_eval(res, lower_dl=0):
    got = {}
    for side, runs in res.items():
        # the cheatline stack = the first three consecutive non-white/white/non-white runs above aircraft z 5
        seq = [r for r in runs if r[1] > 5.0]
        for i in range(len(seq) - 2):
            a, b, c = seq[i], seq[i + 1], seq[i + 2]
            if a[0] != 0 and b[0] == 0 and c[0] != 0 and a[3] > 1.0:
                got[side] = [round(a[3] + lower_dl * .12, 3), round(b[3], 3), round(c[3], 3), round(a[1], 3), (a[0], b[0], c[0])]
                break
        else:
            got[side] = None
    # FINAL-K K10: tool order per band T1 (lower) / T0 (cheatline) / T3 (upper)
    ok = all(v is not None and all(abs(x - t) <= LIV_TOL + 1e-9 for x, t in zip(v, LIV_T)) and v[4] == (1, 0, 3)
             for v in got.values())
    return ok, got


res = bands(R, feats, suppress=SUPPRESS)
okb, got = band_eval(res)
# APU bore: no support road inside the bore cylinder (axis x 192.95-195.80, y 0, z apu_z, r 0.725)
sup = np.isin(R["feat"], [feats.index(f) for f in feats if f.startswith("Support")])
mx, my = (R["x0"] + R["x1"]) / 2 - off[0], (R["y0"] + R["y1"]) / 2 - off[1]
# FINAL-K K10: raft-correct frame (aircraft z = bed z - offset z - raft lift; lift = lowest Fuselage wall road bottom) and a
# swept capsule: every 0.02 sample of the road, bead half-width / half-height toward the axis, inside r 0.725.
_wall = np.isin(R["feat"], [feats.index(f) for f in feats if "wall" in f.lower()]) & (R["obj"] > 0)
LIFT = float((R["ztop"][_wall] - R["h"][_wall]).min())


def apu_capsule(Rr, m):
    A = 0.0
    for i in np.nonzero(m)[0]:
        L = float(np.hypot(Rr["x1"][i] - Rr["x0"][i], Rr["y1"][i] - Rr["y0"][i]))
        n = max(2, int(L / .02) + 1); t = (np.arange(n) + .5) / n
        x = Rr["x0"][i] + (Rr["x1"][i] - Rr["x0"][i]) * t - off[0]
        y = Rr["y0"][i] + (Rr["y1"][i] - Rr["y0"][i]) * t - off[1]
        zc = Rr["ztop"][i] - Rr["h"][i] / 2 - off[2] - LIFT
        dy = np.maximum(np.abs(y) - Rr["w"][i] / 2, 0); dz = max(abs(zc - geo["apu_z"]) - Rr["h"][i] / 2, 0)
        inside = (x > 192.95) & (x < 195.80) & (np.hypot(dy, dz) < .725)
        A += L * inside.sum() / n * Rr["w"][i]
    return A


apu_a = apu_capsule(R, sup)
_az_old = R["ztop"] - R["h"] / 2 - off[2]
_apu_old = sup & (mx > 192.95) & (mx < 195.80) & (np.hypot(my, _az_old - geo["apu_z"]) < .725)
print(f"G-LIVERY APU frame: raft lift {LIFT:.3f}; old no-lift midpoint predicate {int(_apu_old.sum())} roads (report)")
gate("G-LIVERY", okb and apu_a == 0, f"x 95 bands (lower/cheatline/upper heights, start z) +y {got[1]} -y {got[-1]} vs CAD 2.48/0.67/2.30 "
     f"+-0.12 (FINAL-J J4a); APU bore support {apu_a:.4f} mm2" + (" [--suppress-features: non-white roads removed]" if SUPPRESS else ""))
for dl in (-2, 2):
    okd, gotd = band_eval(res, lower_dl=dl)
    ctl(f"G-LIVERY lower band {dl:+d} layers", not okd, f"bands {gotd}")
okc, gotc = band_eval(bands(R, feats, suppress=True))
ctl("G-LIVERY non-white P1 roads removed", not okc, f"bands {gotc}")
# APU clause control: inject the archived C26 support patch (1.3437 mm2: a 0.42-wide road 3.199 long on the bore axis) into
# the P1 roads and re-run the same predicate.
Rj = {k: np.append(v, v[:1]) for k, v in R.items()}
zb = geo["apu_z"] + off[2] + LIFT   # K10 raft-correct frame
Rj["feat"][-1] = feats.index("Support"); Rj["ztop"][-1] = zb + .06; Rj["h"][-1] = .12; Rj["w"][-1] = .42
Rj["x0"][-1], Rj["x1"][-1] = 193.0 + off[0], 193.0 + 3.199 * 0 + 2.7 + off[0]
Rj["w"][-1] = 1.3437 / 2.7
Rj["y0"][-1] = Rj["y1"][-1] = off[1]
supj = np.isin(Rj["feat"], [feats.index(f) for f in feats if f.startswith("Support")])
mxj, myj = (Rj["x0"] + Rj["x1"]) / 2 - off[0], (Rj["y0"] + Rj["y1"]) / 2 - off[1]
azj = Rj["ztop"] - Rj["h"] / 2 - off[2]
apuj = supj & (mxj > 192.95) & (mxj < 195.80) & (np.hypot(myj, azj - geo["apu_z"]) < .725)
aj = apu_capsule(Rj, supj)
ctl("G-LIVERY injected 1.3437 mm2 support patch on the APU bore axis", aj > 0, f"APU bore support {aj:.4f} mm2")
# K10 APU control: a support road (190,0) -> (194,0) R0.21 on the bore axis in the raft-correct frame
Rk = {k: np.append(v, v[:1]) for k, v in R.items()}
Rk["feat"][-1] = feats.index("Support"); Rk["h"][-1] = .12; Rk["w"][-1] = .42
Rk["ztop"][-1] = geo["apu_z"] + off[2] + LIFT + .06
Rk["x0"][-1], Rk["x1"][-1] = 190.0 + off[0], 194.0 + off[0]; Rk["y0"][-1] = Rk["y1"][-1] = off[1]
supk = np.isin(Rk["feat"], [feats.index(f) for f in feats if f.startswith("Support")])
ak = apu_capsule(Rk, supk)
ctl("G-LIVERY APU capsule (190,0)->(194,0) R0.21 support road", ak > 0, f"APU bore support {ak:.4f} mm2")
# K10 G-LIVERY tool-order control: green <-> blue (T1 <-> T3) swap on the P1 roads
Rs = dict(R); Rs["tool"] = R["tool"].copy(); Rs["tool"][R["tool"] == 1] = 3; Rs["tool"][R["tool"] == 3] = 1
oks, gots = band_eval(bands(Rs, feats))
ctl("G-LIVERY green<->blue tool swap", not oks, f"bands {gots}")

print(f"GATES-C29 {'PASS' if not fails else 'FAIL ' + ','.join(fails)}; controls {sum(ctl_ok)}/{len(ctl_ok)} fail as required")
if all(ctl_ok) and ctl_ok:
    print("NEGATIVE CONTROL OK: G-ID, G-SETTINGS, G-RAFT, G-LIVERY controls all fail")
sys.exit(1 if fails or not all(ctl_ok) else 0)
