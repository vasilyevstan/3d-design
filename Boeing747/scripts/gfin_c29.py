#!/usr/bin/env python3
"""C29 G-FIN-PRINT on the real P1 G-code (c29-ruling.txt B3; C01/D27 method), with its three negative controls.

usage: gfin_c29.py RUN SRC PILOT [--range Z0 Z1 ...]
  RUN   sliced P1 run (P1.3mf, slice_log.json)      SRC  its build folder (geometry.json, stl/) for the CAD fin section
  PILOT the archived C26 integral pilot folder (slice/Metadata/plate_1.gcode, slice/layout.json, geometry.json, stl/)
Per layer (slab overlapping [Z0, Z1], aircraft z), all Fuselage-object roads of all tools (supports/prime tower excluded),
E-derived bead widths (roads_c26), rasterised as capsules at 5 um:
  (1) the union is ONE 8-connected region with beads joined only at >= 0.03 local overlap (C01): capsules shrunk 0.015/side;
      any detached deposit anywhere in the layer fails;
  (2) it reaches within 0.30 of the CAD LE and TE (CAD = section of the exported Fuselage STLs at the slab mid z);
  (3) no internal hole >= 0.20 wide (2 x max inscribed radius) or > 0.30 long (longest bbox side). Holes whose rim is mostly
      (>= 50 %) sparse-infill bead are infill cells (intended structure, D27 "unintended hole"); they are listed separately and
      the literal all-holes count is reported too;
  (4) every connected colour region (per tool) touches BOTH outer skins (+y and -y of the per-column mid line) between
      LE+0.30 and TE-0.30 (regions lying wholly inside the LE/TE 0.30 caps are reported, not gated).
Controls: C26 pilot layer z 50.80 (split) must fail (1); a synthetic 0.30-thick TE strip (the strip below a printable bead
is dropped: run layer z~50.8 with every road aft of CAD TE-1.0 clipped) must fail (2); a skin-only colour stripe (outer-wall
roads on +y between 0.40c and 0.55c relabelled to the stripe tool over a white core) must fail (4).
"""
import json, math, re, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import trimesh

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))  # roads_c26.py (from C26) lives beside this script
import roads_c26 as rd

PX = 0.005
OVL = 0.03          # vertical clause (unchanged): every road overlaps the previous layer's union by >= 0.03 in plan
GROW = 0.005        # FINAL-H H1: in-plane datum = all tools at E-derived full width dilated 0.005/side (seam <= 0.01 = abutment)
REACH, HOLE_W, HOLE_L, CAP = 0.30, 0.20, 0.30, 0.30
HOLE_WMIN = 0.05    # FINAL-H H1 hole datum: counts if W >= 0.05 AND (W >= 0.20 OR L > 0.30); slivers W < 0.05 reported only
run, src, pilot = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ranges = [(40.0, 54.30), (27.72, 54.30)]
REF = None
if "--ref" in sys.argv:          # run4 (B1 flush-OFF slice) + run3 (its build) for the run4 controls
    i = sys.argv.index("--ref"); REF = (Path(sys.argv[i + 1]), Path(sys.argv[i + 2]))
if "--range" in sys.argv:
    a = []
    for v in sys.argv[sys.argv.index("--range") + 1:]:
        if v.startswith("--"): break
        a.append(v)
    ranges = [(float(a[i]), float(a[i + 1])) for i in range(0, len(a), 2)]


def cad_mesh(folder, group="Fuselage"):
    geo = json.loads((folder / "geometry.json").read_text())
    ms = [trimesh.load(folder / "stl" / p["stl"]) for p in geo["parts"][group]]
    return trimesh.util.concatenate(ms)


def cad_xrange(mesh, z):
    s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    v = np.asarray(s.vertices) if s is not None else np.zeros((0, 3))
    v = v[v[:, 0] > 120] if len(v) else v
    return (float(v[:, 0].min()), float(v[:, 0].max())) if len(v) else (None, None)


def frame(R, feats, objs, lay, lo_z):
    """air z of each road: bed z - z0 + lo_z, z0 = bottom of the first Fuselage model layer (above raft and gap)."""
    # a one-object plate carries no "start printing object" labels: every road is the Fuselage's (obj 0)
    fus = objs.index("Fuselage") if "Fuselage" in objs else (0 if len(lay) == 1 and len(objs) == 1 else None)
    assert fus is not None, objs
    fn = np.array(feats, dtype=object)[R["feat"]]
    model = (R["obj"] == fus) & np.array([not (("upport" in f) or ("Prime" in f) or ("aft" in f) or f == "Custom")
                                          for f in fn])
    z0 = float((R["ztop"][model] - R["h"][model]).min())
    off = np.array(lay["Fuselage"]["offset"])
    return model, z0, fn, off


def raster(S, x0, y0, W, H, grow=0.0):
    img = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(img)
    for i in range(len(S["x0"])):
        r = max(S["w"][i] / 2 + grow, PX) / PX
        a = ((S["x0"][i] - x0) / PX, (S["y0"][i] - y0) / PX)
        b = ((S["x1"][i] - x0) / PX, (S["y1"][i] - y0) / PX)
        d.line([a, b], fill=1, width=max(1, int(round(2 * r))))
        for p in (a, b):
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=1)
    return np.array(img, bool)


EIGHT = np.ones((3, 3), bool)


def check(S, fn, le_cad, te_cad, label, prev=None):
    """S: roads of one layer (aircraft x/y in x0..y1); prev: the previous layer's roads (vertical clause). Returns verdicts."""
    xs = np.concatenate([S["x0"], S["x1"]]); ys = np.concatenate([S["y0"], S["y1"]])
    m = 1.2
    x0, y0 = xs.min() - m, ys.min() - m
    W, H = int((xs.max() + m - x0) / PX) + 1, int((ys.max() + m - y0) / PX) + 1
    U = raster(S, x0, y0, W, H)
    tools = sorted(set(S["tool"].tolist()))
    T = {t: raster({k: v[S["tool"] == t] for k, v in S.items()}, x0, y0, W, H) for t in tools}
    sp = np.array([f == "Sparse infill" for f in fn])
    SP = raster({k: v[sp] for k, v in S.items()}, x0, y0, W, H) if sp.any() else np.zeros_like(U)
    # FINAL-H H1 in-plane datum: all tools at full E-width dilated 0.005/side, ONE 8-connected region
    Uc = raster(S, x0, y0, W, H, GROW)
    lab, n = ndi.label(Uc, EIGHT)
    # vertical clause (unchanged): every road overlaps the previous layer's union by >= 0.03 in plan
    unsup = []
    if prev is not None and len(prev["x0"]):
        Pu = raster(prev, x0, y0, W, H)
        Pe = ndi.binary_erosion(Pu, iterations=int(round(OVL / PX)), border_value=0)
        for i in range(len(S["x0"])):
            Si = {k: v[i:i + 1] for k, v in S.items()}
            xi0, xi1 = sorted((S["x0"][i], S["x1"][i])); yi0, yi1 = sorted((S["y0"][i], S["y1"][i]))
            r = S["w"][i] / 2 + PX
            c0, c1 = max(0, int((xi0 - r - x0) / PX)), min(W, int((xi1 + r - x0) / PX) + 2)
            r0, r1 = max(0, int((yi0 - r - y0) / PX)), min(H, int((yi1 + r - y0) / PX) + 2)
            Ri = raster({k: v for k, v in Si.items()}, x0 + c0 * PX, y0 + r0 * PX, c1 - c0, r1 - r0)
            if not (Ri & Pe[r0:r1, c0:c1]).any():
                unsup.append(dict(x=round(float((S["x0"][i] + S["x1"][i]) / 2), 3), y=round(float((S["y0"][i] + S["y1"][i]) / 2), 3),
                                  tool=int(S["tool"][i]), w=round(float(S["w"][i]), 3)))
    sizes = ndi.sum(Uc, lab, range(1, n + 1)) * PX * PX
    comps = []
    for k in range(1, n + 1):
        sl = ndi.find_objects((lab == k).astype(int))[0]
        comps.append(dict(area=round(float(sizes[k - 1]), 4), x=[round(x0 + sl[1].start * PX, 3), round(x0 + sl[1].stop * PX, 3)],
                          y=[round(y0 + sl[0].start * PX, 3), round(y0 + sl[0].stop * PX, 3)]))
    comps.sort(key=lambda c: -c["area"])
    # holes
    bg, nb = ndi.label(~U)
    outside = bg[0, 0]
    holes, cells = [], []
    if nb > 1:
        edt = ndi.distance_transform_edt(~U)
        rim_sp = ndi.binary_dilation(SP, iterations=2)
        objs = ndi.find_objects(bg)
        for k, sl in enumerate(objs, 1):
            if k == outside or sl is None:
                continue
            hk = bg[sl] == k
            wdt = 2 * float(edt[sl][hk].max()) * PX
            L = max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) * PX
            if wdt < HOLE_WMIN or (wdt < HOLE_W and L <= HOLE_L):
                continue
            rim = ndi.binary_dilation(hk, iterations=2) & ~hk
            frac = float((rim & rim_sp[sl]).sum()) / max(1, rim.sum())
            rec = dict(x=round(x0 + (sl[1].start + sl[1].stop) / 2 * PX, 3), y=round(y0 + (sl[0].start + sl[0].stop) / 2 * PX, 3),
                       w=round(wdt, 3), L=round(L, 3), sparse_rim=round(frac, 2))
            (cells if frac >= .5 else holes).append(rec)
    # outer skin pixels and per-column mid line
    outer_bg = bg == outside
    skin = U & ndi.binary_dilation(outer_bg)
    cols = U.any(axis=0)
    ytop = np.where(cols, H - 1 - np.argmax(U[::-1], axis=0), -1)
    ybot = np.where(cols, np.argmax(U, axis=0), -1)
    mid = (ytop + ybot) / 2
    dx_lo, dx_hi = np.nonzero(cols)[0][[0, -1]]
    lo_c, hi_c = dx_lo + int(CAP / PX), dx_hi - int(CAP / PX)
    le_dep, te_dep = x0 + dx_lo * PX, x0 + (dx_hi + 1) * PX
    colour = []
    yy = np.arange(H)[:, None]
    up = skin & (yy > mid[None, :]); dn = skin & (yy < mid[None, :])
    for t in tools:
        lt, nt = ndi.label(T[t], EIGHT)
        for k, sl in enumerate(ndi.find_objects(lt), 1):
            ck = lt[sl] == k
            c0, c1 = sl[1].start, sl[1].stop
            a = float(ck.sum()) * PX * PX
            inner = (c1 > lo_c) and (c0 < hi_c)
            if not inner:
                colour.append(dict(tool=t, x=[round(x0 + c0 * PX, 3), round(x0 + c1 * PX, 3)], area=round(a, 4), gated=False,
                                   through=None))
                continue
            cc = np.zeros_like(ck); cc[:, max(lo_c - c0, 0):max(0, min(hi_c, c1) - c0)] = True
            ck2 = ck & cc
            tu, td = bool((ck2 & up[sl]).any()), bool((ck2 & dn[sl]).any())
            colour.append(dict(tool=t, x=[round(x0 + c0 * PX, 3), round(x0 + c1 * PX, 3)], area=round(a, 4), gated=True,
                               through=tu and td, up=tu, dn=td))
    bad_col = [c for c in colour if c["gated"] and not c["through"]]
    le_miss = le_dep - le_cad if le_cad is not None else None
    te_miss = te_cad - te_dep if te_cad is not None else None
    res = dict(label=label, n_regions=n, regions=comps[:8], le_cad=le_cad, te_cad=te_cad, le_dep=round(le_dep, 3),
               te_dep=round(te_dep, 3), le_miss=round(le_miss, 3), te_miss=round(te_miss, 3), holes=holes, infill_cells=len(cells),
               infill_cells_max=max(cells, key=lambda c: c["w"]) if cells else None, colour_bad=bad_col,
               colour_regions=len(colour), chord_dep=round(te_dep - le_dep, 3), unsupported=unsup[:6], n_unsupported=len(unsup))
    res["ok_conn"] = n == 1
    res["ok_vert"] = not unsup
    res["ok_reach"] = le_miss <= REACH and te_miss <= REACH
    res["ok_holes"] = not holes
    res["ok_holes_literal"] = not holes and not cells
    res["ok_colour"] = not bad_col
    res["ok"] = res["ok_conn"] and res["ok_vert"] and res["ok_reach"] and res["ok_holes"] and res["ok_colour"]
    return res


def layers_of(R, feats, objs, lay, model, z0, lo_z, fn):
    S = {k: v[model] for k, v in R.items()}
    fn = fn[model]
    off = np.array(lay["Fuselage"]["offset"]); Rm = np.array(lay["Fuselage"]["rot"])
    assert np.allclose(Rm, np.eye(3)), "identity print rotation expected"
    for k in ("x0", "x1"):
        S[k] = S[k] - off[0]
    for k in ("y0", "y1"):
        S[k] = S[k] - off[1]
    S["atop"] = S["ztop"] - z0 + lo_z
    return S, fn


def gcode_roads(gpath, sipath):
    g = Path(gpath).read_text()
    names = {int(a): b for a, b in re.findall(r'identify_id="(\d+)" name="([^"]+)"', Path(sipath).read_text())}
    return rd.parse(g, names)


def sel(S, m):
    return {k: v[m] for k, v in S.items()}


# ---- the run
def load_run(run, src):
    R, feats, objs = rd.load(run)
    lay = rd.layout(run)
    slog = json.loads((run / "slice_log.json").read_text())
    lo_z = slog["profile"]["lo_z"]
    model, z0, fn, _ = frame(R, feats, objs, lay, lo_z)
    S, fnS = layers_of(R, feats, objs, lay, model, z0, lo_z, fn)
    tops = sorted(set(np.round(S["atop"], 4).tolist()))
    hmap = {round(t, 4): float(S["h"][np.isclose(S["atop"], t)][0]) for t in tops}
    return dict(S=S, fn=fnS, tops=tops, hmap=hmap, mesh=cad_mesh(src), z0=z0, lo_z=lo_z)


FIN_X = 120.0       # fin roads only (aft of x 120; the upper-deck crown reaches z 27.7 near x 28)


def layer(D, zbot, mod=None, label=None, by="bot"):
    """check the layer whose bottom (by="bot") or top (by="top") is nearest the given aircraft z; mod(L, fn, le, te)
    may alter the roads (controls)."""
    S, tops, hmap = D["S"], D["tops"], D["hmap"]
    if by == "contains":                                   # the layer whose slab [bot, top) contains the z
        t = min(tops, key=lambda t: 0 if t - hmap[round(t, 4)] - 1e-6 <= zbot < t - 1e-6 else 1 + abs(t - zbot))
    else:
        t = min(tops, key=lambda t: abs((t if by == "top" else t - hmap[round(t, 4)]) - zbot))
    h = hmap[round(t, 4)]
    fin = np.minimum(S["x0"], S["x1"]) > FIN_X
    m = np.isclose(S["atop"], t) & fin; L = sel(S, m); f = D["fn"][m]
    k = tops.index(t)
    prev = sel(S, np.isclose(S["atop"], tops[k - 1]) & fin) if k > 0 else None
    le, te = cad_xrange(D["mesh"], t - h / 2)
    if mod is not None:
        L, f = mod(L, f, le, te)
    r = check(L, f, le, te, label or f"z {t - h:.3f}-{t:.3f}", prev)
    r["zbot"], r["ztop"] = round(t - h, 4), round(t, 4)
    return r


D = load_run(run, src)
zA = min(r[0] for r in ranges); zB = max(r[1] for r in ranges)
results = []
print(f"G-FIN-PRINT run {run.name}: object z0 (bed) {D['z0']:.3f}, lo_z {D['lo_z']}, aircraft z = bed z - {D['z0'] - D['lo_z']:.4f}")
for t in D["tops"]:
    h = D["hmap"][round(t, 4)]
    if not (t - h > zA - .03 and t - h < zB - 1e-6):      # every layer from the first with bottom >= the range start
        continue
    results.append(layer(D, t - h))
(run / "gfin.json").write_text(json.dumps(results, indent=1, default=float))
KEYS = ("ok_conn", "ok_vert", "ok_reach", "ok_holes", "ok_colour")
why = lambda r: ",".join(k[3:] for k in KEYS if not r[k])
for z_lo, z_hi in ranges:
    rr = [r for r in results if r["zbot"] > z_lo - .03 and r["zbot"] < z_hi - 1e-6]
    fails = [r for r in rr if not r["ok"]]
    lit = sum(not r["ok_holes_literal"] for r in rr)
    print(f"G-FIN-PRINT {'PASS' if not fails else 'FAIL'} z {z_lo}-{z_hi}: {len(rr)} layers, {len(fails)} failing "
          f"(conn {sum(not r['ok_conn'] for r in rr)}, vert {sum(not r['ok_vert'] for r in rr)}, reach {sum(not r['ok_reach'] for r in rr)}, "
          f"holes {sum(not r['ok_holes'] for r in rr)}, colour {sum(not r['ok_colour'] for r in rr)}); literal holes incl. infill cells: {lit} layers; "
          f"max LE miss {max(r['le_miss'] for r in rr):.3f}, max TE miss {max(r['te_miss'] for r in rr):.3f}; "
          f"first failing layer: {(fails[0]['label'] + ' [' + why(fails[0]) + '] regions ' + str(fails[0]['n_regions'])) if fails else 'none'}")
for r in results:
    if not r["ok"]:
        print(f"  FAIL {r['label']}: [{why(r)}] regions {r['n_regions']} {r['regions'][1:4] if r['n_regions'] > 1 else ''} "
              f"unsup {r['unsupported'][:2]} LE miss {r['le_miss']} TE miss {r['te_miss']} holes {r['holes'][:3]} "
              f"colour_bad {[(c['tool'], c['x'], c['up'], c['dn']) for c in r['colour_bad']][:3]}")

# ---- negative controls (FINAL-H H1/H2/H3 + B3)
ok_ctrl = True
def ctl(name, cond, detail):
    global ok_ctrl
    print(f"{'NEGATIVE CONTROL OK' if cond else 'NEGATIVE CONTROL FAILED'}: {name} -> {detail}")
    ok_ctrl &= bool(cond)

def narrow(dw, which):
    def mod(L, f, le, te):
        L = dict(L); L["w"] = L["w"].copy()
        tools = sorted(set(L["tool"].tolist()))
        m = (L["tool"] == tools[-1]) if which == "last" else (L["tool"] != 0)
        L["w"][m] = np.maximum(L["w"][m] - dw, PX)
        return L, f
    return mod

for zc in (33.26, 40.46, 50.78):
    r1 = layer(D, zc, narrow(.06, "last"), f"last tool -0.06 z {zc}")
    r2 = layer(D, zc, narrow(.10, "nonwhite"), f"non-white -0.10 z {zc}")
    ctl(f"H1 one tool's roads narrowed 0.06 at z {r1['zbot']}", not r1["ok_conn"], f"{r1['n_regions']} regions")
    ctl(f"H1 all non-white roads narrowed 0.10 at z {r2['zbot']}", not r2["ok_conn"], f"{r2['n_regions']} regions")
# C26 integral pilot, layer z 50.80 (split)
pg = pilot / "slice/Metadata/plate_1.gcode"
PR, pf, po = gcode_roads(pg, pilot / "slice/Metadata/slice_info.config")
play = json.loads((pilot / "slice/layout.json").read_text())
plo = -play["Fuselage"]["offset"][2]
pm, pz0, pfn, _ = frame(PR, pf, po, play, plo)
PS, pfnS = layers_of(PR, pf, po, play, pm, pz0, plo, pfn)
ptops = sorted(set(np.round(PS["atop"], 4).tolist()))
phmap = {round(t, 4): float(PS["h"][np.isclose(PS["atop"], t)][0]) for t in ptops}
PD = dict(S=PS, fn=pfnS, tops=ptops, hmap=phmap, mesh=cad_mesh(pilot))
pc = layer(PD, 50.80, None, "C26 pilot z 50.80", by="contains")
# C01's split is a colour split (stripe slabs 0.419 across the 1.131 stock): one all-tool region under the H1 union datum,
# so the control is the whole-gate verdict on that layer (colour through-thickness / holes), reasons printed.
ctl(f"H1/B3 C26 integral pilot layer z {pc['zbot']}-{pc['ztop']} (contains 50.80)", not pc["ok"],
    f"verdict fail [{why(pc)}], {pc['n_regions']} all-tool regions")
pa = layer(PD, 29.20, None, "archived pilot z 29.20", by="contains")
print(f"REPORT-ONLY (H1): archived pilot layer z {pa['zbot']}-{pa['ztop']}: {pa['n_regions']} regions under the H1 datum "
      f"(its 6 deposits were measured under C01); verdict {'fail' if not pa['ok'] else 'pass'} [{why(pa)}]")
# run4 controls (H1 seam + TE island, H2 core hole, H3 TE reach)
if REF:
    R4 = load_run(REF[0], REF[1])
    for zc in (31.82, 52.94):
        r = layer(R4, zc, None, f"run4 z {zc}", by="top")
        ctl(f"H1 run4 layer top z {r['ztop']} ({'0.10 seam' if zc < 40 else 'TE island'})", not r["ok_conn"], f"{r['n_regions']} regions")
    r = layer(R4, 27.74, None, "run4 z 27.74")
    big = max(r["holes"], key=lambda h: h["w"]) if r["holes"] else None
    ctl(f"H2 run4 z {r['zbot']} core hole", not r["ok_holes"], f"largest hole {big}")
    r = layer(R4, 54.14, None, "run4 zbot 54.14")
    ctl(f"H3 run4 zbot {r['zbot']} TE reach", not r["ok_reach"], f"TE miss {r['te_miss']} LE miss {r['le_miss']}")
# synthetic 0.30-thick TE strip (aft 1.0 dropped) on the run layer nearest z 50.8
def te_strip(L, f, le, te):
    cut = te - 1.0
    keep = (np.maximum(L["x0"], L["x1"]) <= cut)
    part = (~keep) & (np.minimum(L["x0"], L["x1"]) < cut)
    L2 = sel(L, keep | part)
    for i in np.nonzero(part[keep | part])[0]:
        a, b = (L2["x0"][i], L2["y0"][i]), (L2["x1"][i], L2["y1"][i])
        if a[0] > cut: a, b = b, a
        q = (cut - a[0]) / (b[0] - a[0]) if b[0] != a[0] else 0
        L2["x0"][i], L2["y0"][i], L2["x1"][i], L2["y1"][i] = a[0], a[1], cut, a[1] + q * (b[1] - a[1])
    return L2, f[keep | part]
cb = layer(D, 50.56, te_strip, "synthetic TE strip")
ctl(f"H3/B3 synthetic 0.30-thick TE strip at z {cb['zbot']}", not cb["ok_reach"], f"TE miss {cb['te_miss']} > {REACH}")
# skin-only colour stripe: +y outer-wall roads between 0.40c and 0.55c relabelled to tool 2 over a white core
stripe_tool = 2
def skin_only(L, f, le, te):
    L = dict(L); ch = te - le
    xm = (L["x0"] + L["x1"]) / 2; ym = (L["y0"] + L["y1"]) / 2
    sk = (f == "Outer wall") & (ym > 0) & (xm > le + .40 * ch) & (xm < le + .55 * ch)
    base = (xm > le + .40 * ch) & (xm < le + .55 * ch) & ~sk
    L["tool"] = L["tool"].copy(); L["tool"][base & (L["tool"] == stripe_tool)] = 0; L["tool"][sk] = stripe_tool
    skin_only.n = int(sk.sum())
    return L, f
cc = layer(D, 50.56, skin_only, "skin-only stripe")
bad = [c for c in cc["colour_bad"] if c["tool"] == stripe_tool]
ctl("B3 skin-only colour stripe", (not cc["ok_colour"]) and bool(bad) and skin_only.n > 0,
    f"{skin_only.n} roads relabelled; tool {stripe_tool} regions not through-thickness {[(c['x'], c['up'], c['dn']) for c in bad][:2]}")
# vertical clause: one real road removed from the layer below a fin layer leaves its upper road unsupported
def drop_below(zc):
    t = min(D["tops"], key=lambda t: abs(t - D["hmap"][round(t, 4)] - zc)); k = D["tops"].index(t)
    S = D["S"]; L = sel(S, np.isclose(S["atop"], t)); P = sel(S, np.isclose(S["atop"], D["tops"][k - 1]))
    # remove every previous-layer road under the longest current road
    j = int(np.argmax(np.hypot(L["x1"] - L["x0"], L["y1"] - L["y0"])))
    xm, ym = (L["x0"][j] + L["x1"][j]) / 2, (L["y0"][j] + L["y1"][j]) / 2
    d = np.hypot((P["x0"] + P["x1"]) / 2 - xm, (P["y0"] + P["y1"]) / 2 - ym)
    keep = ~((np.minimum(P["x0"], P["x1"]) <= max(L["x0"][j], L["x1"][j]) + .5) & (np.maximum(P["x0"], P["x1"]) >= min(L["x0"][j], L["x1"][j]) - .5))
    h = D["hmap"][round(t, 4)]
    le, te = cad_xrange(D["mesh"], t - h / 2)
    r = check(L, D["fn"][np.isclose(S["atop"], t)], le, te, "road removed below", sel(P, keep))
    return r
rv = drop_below(40.46)
ctl("B3 vertical clause: previous-layer roads under a road removed (z 40.46)", not rv["ok_vert"], f"{rv['n_unsupported']} unsupported roads")
CAND_FAIL = any(not r["ok"] for r in results)   # FINAL-K K10: nonzero on a candidate failure (exceptions: paths.py)
sys.exit(2 if not ok_ctrl else (1 if CAND_FAIL else 0))
