#!/usr/bin/env python3
"""N11 measured members (replace the constant-only MIN-MEMBER checks; constants stay INFO in n10_g1_gates.py).
Readers on the round's STLs and on its deposited G-code layers (deposits.pkl, written by n10_g1_gates.py from sliced.3mf):
 N doors (N-leg white body STL / G1W deposits, body frame): Y thickness along lines x = const across the door at every Z;
 W door slab (W?-leg-upper white body STL / G1W deposits): Y thickness over X 165.6..170.6 and the two free-edge X positions;
 hub discs (N-wheel alloy print STL: Z thickness; G1A deposits: layers at z <= 0.44 and disc-footprint cover per layer).
Thresholds (config members): CAD >= 0.65 (MIN-MEMBER rule, n10_g1_gates.py width section), deposited >= 0.45 (G-WIDTH rule, same
section), edge |dX| <= 0.21 (half line_width 0.42, prod/process.json), hub >= 2 layers (first 0.20 + 0.12, process.json) with cover >= 0.90.
Controls (must FAIL): thinned copies below the thresholds (STL vertices squeezed; deposits eroded / layers removed).
usage: g_members.py ROUND_DIR [--json OUT]"""
import json, pickle, sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely import affinity as af
from shapely.geometry import LineString, Polygon, Point, box
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import cfg                                                     # noqa: E402

RD = Path(sys.argv[1]).resolve()
JOUT = Path(sys.argv[sys.argv.index("--json") + 1]) if "--json" in sys.argv else None
M = cfg.get("members")
CAD, DEP, LW = M["cad_min"], M["dep_min"], M["line_width"]
P = {q["name"]: q for q in json.loads((RD / "parts.json").read_text())["parts"]}
D = pickle.loads((RD / "deposits.pkl").read_bytes())
LINES, NF, NB, J = [], [0], [0], {}


def out(s):
    LINES.append(s); print(s, flush=True)


def gate(n, ok, t):
    out("GATE %s %s %s" % (n, "PASS" if ok else "FAIL", t)); NF[0] += not ok


def ctl(n, failed, t):
    out("CONTROL %s %s %s" % (n, "NEGATIVE CONTROL OK (fails as required)" if failed else "CONTROL DID NOT FAIL", t)); NB[0] += not failed


def section(m, z):
    p3 = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if p3 is None:
        return Polygon()
    p2, T = p3.to_planar(to_2D=np.eye(4), check=False)
    g = sh.union_all(list(p2.polygons_full)) if len(p2.polygons_full) else Polygon()
    return af.translate(g, T[0][3], T[1][3]) if np.any(np.abs(T[:2, 3]) > 0) else g


def body_layers(name):
    Mb = np.array(P[name]["maps"]["fixed"]); lay = []
    for d in D.values():
        for (z, h), g in d["layers"].get(name, {}).items():
            lay.append((z + Mb[2][3], h, af.affine_transform(g, [Mb[0][0], Mb[0][1], Mb[1][0], Mb[1][1], Mb[0][3], Mb[1][3]])))
    return sorted(lay, key=lambda t: t[0])


def ythick(g, y0, y1, x0, x1, step=0.02):
    """min over x stations in [x0, x1] of the longest y-run of g inside the band y0..y1 (the slab thickness)"""
    r = []
    for x in np.arange(x0, x1 + 1e-9, step):
        q = g.intersection(LineString([(x, y0), (x, y1)]))
        L = max((p.length for p in sh.get_parts(q)), default=0.0)
        r.append((round(float(x), 3), L))
    return min(r, key=lambda t: t[1]) if r else (None, 0.0)


def door_n(sections, sgn):
    """N door: band |y| 0.70..1.80 on side sgn; x stations over the outer-face run (|y| >= 1.60) minus 0.05 at each end"""
    res = []
    for z, g in sections:
        band = box(-1e3, 0.70, 1e3, 1.80) if sgn > 0 else box(-1e3, -1.80, 1e3, -0.70)
        gb = g.intersection(band)
        if gb.is_empty:
            continue
        yo = gb.bounds[3] if sgn > 0 else -gb.bounds[1]          # outer face |y| (1.625 as designed; lower on a thinned copy)
        if yo < 1.0:
            continue
        face = gb.intersection(box(-1e3, yo - 0.02, 1e3, 1.80) if sgn > 0 else box(-1e3, -1.80, 1e3, -yo + 0.02))
        if face.is_empty or face.area < 1e-4:
            continue
        x0, x1 = face.bounds[0] + 0.05, face.bounds[2] - 0.05
        if x1 <= x0:
            continue
        xs, t = ythick(gb, *((0.70, 1.80) if sgn > 0 else (-1.80, -0.70)), x0, x1)
        res.append((round(float(z), 3), xs, t))
    return min(res, key=lambda r: r[2]) if res else None, len(res), float(np.median([r[2] for r in res])) if res else 0.0


def squeeze(mesh, fn):
    m = mesh.copy(); v = np.asarray(m.vertices).copy(); v = fn(v); m.vertices = v
    return m


# ------------------------------------------------------------------ N doors
nst = trimesh.load(RD / "stl" / "body" / "N-leg__fixed__white.stl", force="mesh", process=False)
vz = nst.vertices[np.abs(np.abs(nst.vertices[:, 1]) - 1.625) < 1e-4][:, 2]   # door outer face (NDOOR y_out 1.625) -> door Z range
zs = np.arange(vz.min() + 0.06, vz.max() - 0.06, 0.10)
def ndoor_cad(m):
    secs = [(z, section(m, z)) for z in zs]
    return [door_n(secs, s) for s in (1, -1)]
rN = ndoor_cad(nst)
tN = min(r[0][2] for r in rN)
gate("MEMBER N doors CAD (N-leg body STL)", tN >= CAD, "door Y thickness min %.4f (+Y at Z %.3f x %.3f, %d sections; -Y min %.4f, %d sections) (>= %.2f MIN-MEMBER; design 0.825)" % (
    rN[0][0][2], rN[0][0][0], rN[0][0][1], rN[0][1], rN[1][0][2], rN[1][1], CAD))
thin = squeeze(nst, lambda v: np.c_[v[:, 0], np.where(np.abs(v[:, 1]) > 0.80 + 1e-4, np.sign(v[:, 1]) * (0.80 + (np.abs(v[:, 1]) - 0.80) * 0.6), v[:, 1]), v[:, 2]])
rNc = ndoor_cad(thin)
ctl("MEMBER N doors CAD thinned copy (|y| > 0.80 squeezed x0.6: 0.825 -> 0.495)", min(r[0][2] for r in rNc) < CAD, "door Y thickness min %.4f, median of the per-section minima %.4f / %.4f over %d / %d sections (>= %.2f must fail)" % (min(r[0][2] for r in rNc), rNc[0][2], rNc[1][2], rNc[0][1], rNc[1][1], CAD))
NL = [(z, g) for z, h, g in body_layers("N-leg") if vz.min() + 0.06 <= z <= vz.max()]
rd = [door_n(NL, s) for s in (1, -1)]
tNd = min(r[0][2] for r in rd)
gate("MEMBER N doors deposited (G1W G-code)", tNd >= DEP, "door Y thickness min %.4f (+Y at Z %.3f x %.3f, %d layers; -Y min %.4f, %d layers) (>= %.2f G-WIDTH; line width %.2f)" % (
    rd[0][0][2], rd[0][0][0], rd[0][0][1], rd[0][1], rd[1][0][2], rd[1][1], DEP, LW))
NLc = [(z, g.buffer(-0.20, join_style="mitre")) for z, g in NL]
rdc = [door_n(NLc, s) for s in (1, -1)]
ctl("MEMBER N doors deposited thinned copy (deposits eroded 0.20/side)", min((r[0][2] for r in rdc if r[0]), default=0.0) < DEP,
    "door Y thickness min %.4f, median of the per-layer minima %.4f / %.4f over %d / %d layers (>= %.2f must fail)" % (min((r[0][2] for r in rdc if r[0]), default=0.0), rdc[0][2], rdc[1][2], rdc[0][1], rdc[1][1], DEP))
J["n_doors"] = dict(cad=rN, cad_ctl=rNc, dep=rd, dep_ctl=rdc)

# ------------------------------------------------------------------ W door slab
X0, X1 = 165.6, 170.6
# N11 re-base (G2 in the round, read from prod/build_args.txt N11_ITEMS): the slab is the G2 door (items/g2_wdoor.spec: t 0.65,
# outer face Y 31.815 + t, 0.30 x 45 deg outer-edge chamfers, tapered free edges xedges(z)). Thresholds are unchanged (CAD >= 0.65,
# deposited >= 0.45, edges 1e-3 / half line width); thickness stations skip the designed chamfer (inset 0.05 + chamfer), edges are
# compared with the design edges at each Z. Without g2 the N10 slab (1.00, X 165.6 / 170.6, inset 0.05) is measured as before.
_ba = (RD / "build_args.txt").read_text() if (RD / "build_args.txt").exists() else ""
_items = [t.split("=", 1)[1] for t in _ba.split() if t.startswith("N11_ITEMS=")]
G2 = "g2" in (_items[-1].split(",") if _items else [])
if G2:
    sys.path.insert(0, str(HERE.parents[2]))
    from items import g2_wdoor as _g2
    WS = _g2.spec(int(dict(t.split("=", 1) for t in _ba.split() if t.startswith("N11_G2_FB=")).get("N11_G2_FB", "0")))
    WT, WCH = WS["t"], WS["ch"]
else:
    WS, WT, WCH = None, 1.00, 0.0
WIN = 0.05 + WCH
def wedges(z, zg):
    return _g2.xedges(z, zg, WS) if G2 else (X0, X1)
def wdoor(secs, ys, zg=None):
    """slab = material in the outboard half band (|y| >= slab mid-plane 32.315; the leg joins inboard): x-extent -> free edges;
    Y thickness = longest y-run over x stations inside that extent (0.05 in from each end); no slab found -> thickness 0 (fails)"""
    y0, y1 = ys; ym = (y0 + y1) / 2
    res, ed = [], []
    for z, g in secs:
        gb = g.intersection(box(X0 - 0.6, y0 - 0.4, X1 + 0.6, y1 + 0.4))
        if gb.is_empty or gb.area < 0.05:
            continue
        face = gb.intersection(box(X0 - 0.6, ym, X1 + 0.6, y1 + 0.4) if y1 > 0 else box(X0 - 0.6, y0 - 0.4, X1 + 0.6, ym))
        if face.is_empty or face.area < 1e-4:
            continue
        xs, t = ythick(gb, y0 - 0.4, y1 + 0.4, face.bounds[0] + WIN, face.bounds[2] - WIN)
        xa, xb = wedges(z, zg)
        res.append((round(float(z), 3), xs, t)); ed.append((round(float(z), 3), face.bounds[0] - xa, face.bounds[2] - xb))
    if not res:
        return (None, None, 0.0), (None, 9.9, 9.9), 0, 0.0
    w = min(res, key=lambda r: r[2]); e = max(ed, key=lambda r: max(abs(r[1]), abs(r[2])))
    return w, e, len(res), float(np.median([r[2] for r in res]))
for gh in ("WR", "WL"):
    st = trimesh.load(RD / "stl" / "body" / ("%s-leg-upper__fixed__white.stl" % gh), force="mesh", process=False)
    yo = 31.815 + WT
    ys = (31.815, yo) if gh == "WR" else (-yo, -31.815)
    vo = st.vertices[np.abs(np.abs(st.vertices[:, 1]) - yo) < 1e-4][:, 2]   # slab outer face -> slab Z range (Zg..17.75)
    zg = float(vo.min())
    zz = np.arange(vo.min() + 0.06, vo.max() - 0.06, 0.10)
    w, e, n, _ = wdoor([(z, section(st, z)) for z in zz], ys, zg)
    # STL vertices are float32: Y 32.465 is stored as 32.4649996, so the 0.65 design reads 0.6499996; same 1e-6 precision
    # allowance as the hub-disc check below (the 0.65 threshold itself is unchanged)
    gate("MEMBER %s door slab CAD (body STL)" % gh, w[2] >= CAD - 1e-6 and max(abs(e[1]), abs(e[2])) <= 1e-3,
         "Y thickness min %.7f at Z %.3f x %.3f over %d sections (>= %.2f, float32 STL precision 1e-6; design %.2f%s); edges X %.4f / %.4f from the design edges %s" % (
             w[2], w[0], w[1], n, CAD, WT, ", stations %.2f in from the free edges past the %.2f chamfer, N11 G2" % (WIN, WCH) if G2 else "", e[1], e[2],
             "(G2 taper xedges(z), Zg %.3f)" % zg if G2 else "165.6 / 170.6"))
    if gh == "WR":
        yc = sum(ys) / 2
        stc = squeeze(st, lambda v: np.c_[v[:, 0], np.where((v[:, 0] > X0 - 1e-4) & (v[:, 0] < X1 + 1e-4) & (np.abs(v[:, 1] - yc) <= WT / 2 + 1e-4), yc + (v[:, 1] - yc) * 0.5, v[:, 1]), v[:, 2]])
        wc, ec, nc, mc = wdoor([(z, section(stc, z)) for z in zz], ys, zg)
        ctl("MEMBER WR door slab CAD thinned copy (slab squeezed x0.5: %.2f -> %.3f)" % (WT, WT / 2), wc[2] < CAD, "Y thickness min %.4f, median of the per-section minima %.4f over %d sections (>= %.2f must fail)" % (wc[2], mc, nc, CAD))
    L = [(z, g) for z, h, g in body_layers("%s-leg-upper" % gh) if vo.min() + 0.06 <= z <= vo.max()]
    wd, edd, nd, _ = wdoor(L, ys, zg)
    gate("MEMBER %s door slab deposited (G1W G-code)" % gh, wd[2] >= DEP and max(abs(edd[1]), abs(edd[2])) <= LW / 2,
         "Y thickness min %.4f at Z %.3f x %.3f over %d layers (>= %.2f); free edges X %.4f / %.4f from CAD (|d| <= %.2f = half line width)" % (
             wd[2], wd[0], wd[1], nd, DEP, edd[1], edd[2], LW / 2))
    if gh == "WR":
        Lc = [(z, g.buffer(-0.30, join_style="mitre")) for z, g in L]
        wdc, edc, ndc, mdc = wdoor(Lc, ys, zg)
        ctl("MEMBER WR door slab deposited thinned copy (eroded 0.30/side)", wdc[2] < DEP or max(abs(edc[1]), abs(edc[2])) > LW / 2,
            "Y thickness min %.4f, median of the per-layer minima %.4f over %d layers, edges %.4f / %.4f (>= %.2f and |d| <= %.2f: must fail)" % (wdc[2], mdc, ndc, edc[1], edc[2], DEP, LW / 2))
    J[gh + "_door"] = dict(cad=(w, e), dep=(wd, edd))

# ------------------------------------------------------------------ hub discs (N wheels; print frame, outer face on the bed)
HL, HMIN, COV = M["first_layer"] + M["layer"] * (M["hub_min_layers"] - 1), M["hub_min_layers"], M["hub_min_cover"]
for nm in ("N-wheel-R", "N-wheel-L"):
    hs = trimesh.load(RD / "stl" / ("%s__alloy.stl" % nm), force="mesh", process=False)
    th = float(np.ptp(hs.vertices[:, 2]))
    gate("MEMBER %s hub disc CAD (alloy STL)" % nm, th >= HL - 1e-6, "disc thickness %.4f (>= %.2f = first layer %.2f + %d x %.2f)" % (th, HL, M["first_layer"], HMIN - 1, M["layer"]))
    if nm == "N-wheel-R":
        hc = squeeze(hs, lambda v: np.c_[v[:, :2], v[:, 2] * (0.24 / th)])
        ctl("MEMBER N-wheel-R hub disc CAD thinned copy (0.44 -> 0.24)", float(np.ptp(hc.vertices[:, 2])) < HL - 1e-6, "disc thickness %.4f (>= %.2f must fail)" % (float(np.ptp(hc.vertices[:, 2])), HL))
    t = P[nm]["t"]; disc = section(hs, 0.10)
    disc = af.translate(disc, 0, 0)
    lay = sorted((z, h, g) for (z, h), g in D["G1A"]["layers"][nm].items())
    def hub_dep(lay):
        rows = [(round(z, 3), float(g.intersection(disc).area / disc.area)) for z, h, g in lay if z <= th + 1e-6]
        ok = len(rows) >= HMIN and all(c >= COV for _, c in rows)
        return ok, rows
    okh, rows = hub_dep(lay)
    gate("MEMBER %s hub disc deposited (G1A G-code)" % nm, okh, "%d layers at z <= %.2f (>= %d) %s; disc footprint cover per layer min %.3f (>= %.2f; colour-blind: the deposits merge the tyre and hub tools)" % (
        len(rows), th, HMIN, [z for z, _ in rows], min(c for _, c in rows), COV))
    if nm == "N-wheel-R":
        okc, rc = hub_dep([r for r in lay if r[0] <= M["first_layer"] + 1e-6])
        ctl("MEMBER N-wheel-R hub disc deposited thinned copy (only the 0.20 first layer)", not okc, "%d layers (>= %d must fail)" % (len(rc), HMIN))

if JOUT:
    JOUT.write_text(json.dumps(dict(J=J, lines=LINES), indent=1, default=str))
out("g_members: %d GATE FAIL, %d CONTROL not failing" % (NF[0], NB[0]))
sys.exit(1 if NF[0] or NB[0] else 0)
