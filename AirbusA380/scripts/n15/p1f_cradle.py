#!/usr/bin/env python3
"""N15 Amendment 13.1: a modelled removable white belly cradle under the P1F fore fuselage (rulings/N15-lead-final.md A13.1).

belly_cradle(src, dst): src = output of p1f_mouths.mouths() (build/p1f/m-padp/fore.3mf, the mesh G-LOCAL-N protects).
  1. S(x, y): lowest Z (print) of the MERIDIAN380-fore aircraft parts (fore-white / fore-charcoal / fore-alloy) on a 0.05 body
     grid (z-buffer of the triangles = the first hit of an upward ray).
  2. Omega: body X 12.0-257.3 (A15.2), |Y| <= 19.0, 0.385 (A15.1) <= S <= 8.00, |grad S| <= 0.4663 (25 deg), minus
     (a) openings (+)0.50: first hit not the outer skin (a back face, or a white triangle outside the outer-skin component), S jump
         > 0.50 within 0.20, the stand socket X 166.9-180.2 |Y| <= 2.6 and the B receivers X 180.7-189.5 |Y| 10.77-14.93;
     (b) (+)1.00 around T1/T2 skin at heights <= S + 0.50 (the lowest charcoal / alloy Z at the plan point);
     (c) F8 m1-m3 and the nose box, each (+)1.00 (plan projection; no overlap expected);
     then opened by 0.60 (erode, dilate) and components < 4.0 mm2 dropped.
  3. Solid {(x, y, z): (x, y) in Omega, 0 <= z <= S - 0.24}, vertical offset. Built as the stair-step of per-course prisms on the
     deposited course grid (course 1 0-0.20, course k >= 2 [0.20 + 0.12 (k - 2), 0.32 + 0.12 (k - 2)], mid m_k): the prism of
     course k is Section_k = Omega & {S - 0.24 >= m_k}, so every slicing mid-plane of the stair solid equals that of the continuous
     solid (the F8 pad precedent; disclosed).
  4. One normal part of MERIDIAN380-fore per connected component, Belly-cradle-<n> in body-X order, through p1f_mouths.add_parts().
  5. Per-part settings: extruder 1, wall_loops 1, sparse_infill_density 10%, top_shell_layers 3, top_shell_thickness 0,
     bottom_shell_layers 1, ironing_type no ironing.
Writes dst, cradle.json (areas, per-course sections WKT in body frame, CAD pre-checks) and Belly-cradle-<n>.stl (body frame).
usage: p1f_cradle.py SRC.3mf OUTDIR [--gap 0.24] [--slope-deg 25] [--smin 0.385]
Amendment 15 (A15.1/A15.2): smin 0.44 -> 0.385 (S >= 0.385 keeps the cradle top >= 0.145, course 1 always in the solid; for
  0.385 <= S < 0.50 the aircraft starts at course 4 over the course-1 cradle, gap 0.24); OMX (45, 232) -> (12.0, 257.3); GX -> (11.0, 258.3).
"""
import sys, re, json, zipfile, hashlib, time, ctypes as CT
import numpy as np
from pathlib import Path
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1f_mouths as PM

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent.parent
ZB = 8.27520751953125                                  # print Z = body Z - ZB
STEP = 0.05
GX, GY = (11.0, 258.3), (-22.0, 22.0)                  # raster window (body), >= 1.0 beyond Omega's box for the (+) dilations (A15.2)
OMX, OMY = (12.0, 257.3), 19.0                         # A15.2: X 12.0-257.3 (J1 258.3 (-) 1.0); A13.1 was 45.0-232.0
SOCKET = dict(x=(166.9, 180.2), y=(-2.6, 2.6))
BREC = [dict(x=(180.7, 189.5), y=(10.77, 14.93)), dict(x=(180.7, 189.5), y=(-14.93, -10.77))]
NOSEBOX = dict(x=(21.5, 30.5), y=(-4.6, 4.6), z=(12.0, 28.6))
REGIONS = {"chin": (12, 53), "fore": (53, 115), "keel": (115, 205), "rear": (205, 257.3)}   # A15.2 reporting only
PART_META = {"extruder": "1", "wall_loops": "1", "sparse_infill_density": "10%", "top_shell_layers": "3", "top_shell_thickness": "0",
             "bottom_shell_layers": "1", "ironing_type": "no ironing"}
AIRCRAFT = ("fore-white", "fore-charcoal", "fore-alloy")

lib = CT.CDLL(str(BUILD / "finish/raster.dylib"))
P_ = np.ctypeslib.ndpointer
lib.lower.argtypes = [P_(np.float64, flags="C_CONTIGUOUS"), CT.c_int, P_(np.float32, flags="C_CONTIGUOUS"), P_(np.int32, flags="C_CONTIGUOUS"),
                      CT.c_int, CT.c_int, CT.c_double, CT.c_double, CT.c_double, CT.c_int]


def course_grid(zmax):
    """deposited course grid (print): [(k, bottom, top, mid)]"""
    out = [(1, 0.0, 0.20, 0.10)]; k = 2
    while True:
        b = 0.20 + 0.12 * (k - 2); t = b + 0.12
        if b > zmax: break
        out.append((k, round(b, 4), round(t, 4), round((b + t) / 2, 4))); k += 1
    return out


def read_parts(src, names=AIRCRAFT):
    z = zipfile.ZipFile(src); cfg = z.read("Metadata/model_settings.config").decode()
    pid = {n: int(i) for i, n in re.findall(r'<part id="(\d+)" subtype="[^"]+">\s*<metadata key="name" value="([^"]+)"', cfg)}
    X = z.read("3D/Objects/object_1.model").decode(); out = {}
    for n in names:
        b = re.search(r'<object id="%d"[^>]*>(.*?)</object>' % pid[n], X, re.S).group(1)
        V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b), float)
        F = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
        with np.errstate(all="ignore"): Vb = (V + PM.C - PM.OFF) @ PM.RB.T   # local -> body (spurious Accelerate matmul warnings)
        assert np.isfinite(Vb).all()
        out[n] = (Vb, F, pid[n])
    del X
    return out


def grid():
    nx = int(round((GX[1] - GX[0]) / STEP)) + 1; ny = int(round((GY[1] - GY[0]) / STEP)) + 1
    xs = GX[0] + STEP * np.arange(nx); ys = GY[0] + STEP * np.arange(ny)
    return nx, ny, xs, ys


def lowest(V, F):
    """z-buffer (print Z) and owner triangle per cell centre (x_i = GX0 + i STEP)"""
    nx, ny, xs, ys = grid()
    T = V[F].copy(); T[..., 2] -= ZB
    keep = (T[:, :, 0].max(1) >= GX[0] - 1) & (T[:, :, 0].min(1) <= GX[1] + 1) & (T[:, :, 1].max(1) >= GY[0] - 1) & (T[:, :, 1].min(1) <= GY[1] + 1)
    idx = np.flatnonzero(keep); tr = np.ascontiguousarray(T[idx].reshape(-1, 9))
    zb = np.full((ny, nx), np.inf, np.float32); who = np.full((ny, nx), -1, np.int32)
    lib.lower(tr, len(tr), zb, who, nx, ny, STEP, GX[0] - STEP / 2, GY[0] - STEP / 2, 0)
    own = np.where(who >= 0, idx[np.maximum(who, 0)], -1)
    return zb.astype(np.float64), own


def disk(r_mm):
    r = int(round(r_mm / STEP)); y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y) <= (r_mm / STEP) ** 2 + 1e-9


def dil(m, r): return ndi.binary_dilation(m, structure=disk(r)) if m.any() else m
def ero(m, r): return ndi.binary_erosion(m, structure=disk(r), border_value=0)


def boxmask(xs, ys, b, pad=0.0):
    X, Y = np.meshgrid(xs, ys)
    return (X >= b["x"][0] - pad) & (X <= b["x"][1] + pad) & (Y >= b["y"][0] - pad) & (Y <= b["y"][1] + pad)


def outer_component(V, F):
    n = len(V); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])
    g = coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(n, n))
    nc, lab = connected_components(g, directed=False)
    flab = lab[F[:, 0]]
    T = V[F]; area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    A = np.bincount(flab, weights=area, minlength=nc)
    return flab, int(np.argmax(A)), nc, A


def omega(parts, gap=0.24, slope_deg=25.0, smin=0.385, smax=8.00, log=print):
    nx, ny, xs, ys = grid(); X, Y = np.meshgrid(xs, ys)
    zs, own, nrm = {}, {}, {}
    for n in AIRCRAFT:
        V, F, _ = parts[n]; t0 = time.time()
        zs[n], own[n] = lowest(V, F)
        T = V[F]; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-15)[:, None]
        nrm[n] = N[:, 2]
        log("INFO lowest %s: %d tris, %d cells hit (%.1f s)" % (n, len(F), int(np.isfinite(zs[n]).sum()), time.time() - t0))
    S = np.minimum(np.minimum(zs["fore-white"], zs["fore-charcoal"]), zs["fore-alloy"])
    firstpart = np.argmin(np.stack([zs[n] for n in AIRCRAFT]), axis=0)
    hit = np.isfinite(S)
    # (a) openings: back-face first hit, or a white first hit outside the outer-skin component
    Vw, Fw, _ = parts["fore-white"]
    flab, outer, ncomp, careas = outer_component(Vw, Fw)
    nz = np.full(S.shape, np.nan)
    for k, n in enumerate(AIRCRAFT):
        m = hit & (firstpart == k) & (own[n] >= 0); nz[m] = nrm[n][own[n][m]]
    backface = hit & (nz >= -1e-6)
    wm = hit & (firstpart == 0) & (own["fore-white"] >= 0)
    inner = np.zeros(S.shape, bool); inner[wm] = flab[own["fore-white"][wm]] != outer
    Sf = np.where(hit, S, 1e3)
    fp = disk(0.20)
    jump = ((ndi.maximum_filter(Sf, footprint=fp) - Sf) > 0.50) | ((Sf - ndi.minimum_filter(Sf, footprint=fp)) > 0.50)
    boxes_ = boxmask(xs, ys, SOCKET) | boxmask(xs, ys, BREC[0]) | boxmask(xs, ys, BREC[1])
    opening = hit & (backface | inner | jump) | boxes_
    # (b) T1 / T2 skin at heights <= S + 0.50
    t12 = (zs["fore-charcoal"] <= S + 0.50) | (zs["fore-alloy"] <= S + 0.50)
    # (c) masks m1-m3 and the nose box (plan)
    mk = np.zeros(S.shape, bool)
    for nm in ("m1", "m2", "m3"):
        for _, xr, yr, zr in PM.boxes(nm): mk |= boxmask(xs, ys, dict(x=xr, y=yr), 1.0)
    mk |= boxmask(xs, ys, NOSEBOX, 1.0)
    gy, gx = np.gradient(Sf, STEP)
    grad = np.hypot(gx, gy)
    tanmax = np.tan(np.radians(slope_deg))
    base = hit & (X >= OMX[0]) & (X <= OMX[1]) & (np.abs(Y) <= OMY) & (S >= smin) & (S <= smax) & (grad <= tanmax)
    ex_a, ex_b = dil(opening, 0.50), dil(t12, 1.00)
    om0 = base & ~ex_a & ~ex_b
    c_overlap = float((om0 & mk).sum() * STEP * STEP)
    om0 &= ~mk
    om1 = dil(ero(om0, 0.60), 0.60) & om0                  # opening; & om0 keeps the opened set inside (binary opening is a subset anyway)
    lab, nl = ndi.label(om1, structure=np.ones((3, 3)))
    ar = np.bincount(lab.ravel(), minlength=nl + 1) * STEP * STEP
    small = np.flatnonzero(ar[1:] < 4.0) + 1
    om = om1 & ~np.isin(lab, small)
    stat = dict(cells_hit=int(hit.sum()), white_components=int(ncomp), white_outer_component_area=round(float(careas[outer]), 2),
                base_mm2=round(float(base.sum()) * STEP * STEP, 2),
                removed_a_mm2=round(float((base & ex_a).sum()) * STEP * STEP, 2), removed_a_backface_cells=int((base & backface).sum()),
                removed_a_inner_cells=int((base & inner).sum()), removed_a_jump_cells=int((base & jump).sum()),
                removed_b_mm2=round(float((base & ~ex_a & ex_b).sum()) * STEP * STEP, 2), masks_c_overlap_mm2=round(c_overlap, 4),
                opening_removed_mm2=round(float((om0 & ~om1).sum()) * STEP * STEP, 2), small_components_dropped=int(len(small)),
                small_dropped_mm2=round(float(ar[small].sum()), 3), omega_mm2=round(float(om.sum()) * STEP * STEP, 2),
                S_min_print=round(float(S[hit & (np.abs(Y) <= 21)].min()), 4))
    return dict(S=S, hit=hit, om=om, grad=grad, xs=xs, ys=ys, X=X, Y=Y, stat=stat, t12=t12, opening=opening)


def field_polys(F, xs, ys):
    """{F >= 0} as shapely (Multi)Polygon via marching squares (contourpy filled, linear interpolation)"""
    import contourpy, shapely
    from shapely.geometry import Polygon
    cg = contourpy.contour_generator(xs, ys, F, fill_type=contourpy.FillType.OuterOffset, name="serial")
    pts, offs = cg.filled(0.0, 1e12)
    polys = []
    for P, O in zip(pts, offs):
        rings = [P[O[i]:O[i + 1]] for i in range(len(O) - 1)]
        if len(rings[0]) < 4: continue
        polys.append(Polygon(rings[0], [r for r in rings[1:] if len(r) >= 4]).buffer(0))
    return shapely.union_all(polys) if polys else Polygon()


def sections(O, gap=0.24):
    """per course k: Section_k = Omega & {S - gap >= m_k} as polygons (body XY). The Omega edge field is a signed distance
    (EDT, +inside) so the boundary lies on the raster edge; the S field boundary is the interpolated contour."""
    S, om, xs, ys = O["S"], O["om"], O["xs"], O["ys"]
    din = ndi.distance_transform_edt(om) * STEP; dout = ndi.distance_transform_edt(~om) * STEP
    sd = np.where(om, din - STEP / 2, -(dout - STEP / 2))
    Sf = np.where(O["hit"], S, -1.0)
    smax = float(S[om].max()) if om.any() else 0.0
    rows = []
    for k, b, t, m in course_grid(smax - gap):
        F = np.minimum(Sf - gap - m, sd)
        if (F >= 0).sum() == 0: continue
        poly = field_polys(F, xs, ys).simplify(0.004).buffer(0)
        if poly.is_empty: continue
        rows.append(dict(k=k, bottom=b, top=t, mid=m, poly=poly, cells=int((F >= 0).sum())))
    return rows


def build_solid(rows):
    import manifold3d as M
    from shapely.geometry.polygon import orient
    prisms = []
    for r in rows:
        g = r["poly"]
        for p in getattr(g, "geoms", [g]):
            p = orient(p, 1.0)
            rings = [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(h.coords)[:-1] for h in p.interiors]
            cs = M.CrossSection([np.ascontiguousarray(q, np.float64) for q in rings])   # Positive fill: CCW outer, CW holes (orient)
            prisms.append(M.Manifold.extrude(cs, r["top"] - r["bottom"]).translate([0, 0, r["bottom"] + ZB]))
    sol = M.Manifold.batch_boolean(prisms, M.OpType.Add)
    comps = sorted(sol.decompose(), key=lambda c: c.bounding_box()[0])
    return sol, comps


def cad_checks(O, rows, gap=0.24):
    """G-CRADLE CAD pre-checks: (2) lateral distance from Section_k to the aircraft plan {S <= m_k}; (3) top below S;
    (5) per course: components, area, width (survives a 0.60 inward offset), strict width (area outside the 0.60 opening)."""
    import shapely
    S, hit, xs, ys = O["S"], O["hit"], O["xs"], O["ys"]
    out = []; lat_min = 1e9; fail5 = []
    for r in rows:
        g = r["poly"]; comps = list(getattr(g, "geoms", [g]))
        ac = (S <= r["mid"]) & hit
        d = ndi.distance_transform_edt(~ac) * STEP
        sec = (np.minimum(np.where(hit, S, -1) - gap - r["mid"], 1) >= 0) & O["om"]
        lat = float(d[sec].min()) if sec.any() else None
        if lat is not None: lat_min = min(lat_min, lat)
        er = g.buffer(-0.60, join_style=2) if not g.is_empty else g
        opened = er.buffer(0.60, join_style=2).intersection(g) if not er.is_empty else er
        strict = g.difference(opened).area if not g.is_empty else 0.0
        dead = [c for c in comps if c.buffer(-0.60, join_style=2).is_empty]
        tiny = [c for c in comps if c.area < 4.0]
        row = dict(k=r["k"], mid=r["mid"], top=r["top"], area=round(g.area, 3), n=len(comps), lat_cad_min=round(lat, 3) if lat is not None else None,
                   comps_not_surviving=len(dead), comps_not_surviving_mm2=round(sum(c.area for c in dead), 3), comps_lt4=len(tiny),
                   comps_lt4_mm2=round(sum(c.area for c in tiny), 3), strict_thin_mm2=round(strict, 3),
                   widest_dead=round(max([2 * c.area / max(c.length, 1e-9) for c in dead], default=0), 3))
        if dead or tiny: fail5.append(row)
        out.append(row)
    return out, lat_min, fail5


def belly_cradle(src, dst, gap=0.24, slope_deg=25.0, smin=0.385, log=print):
    import trimesh, shapely
    src, dst = Path(src), Path(dst); OUT = dst.parent; OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    parts = read_parts(src); log("INFO parsed %s (%.1f s)" % (src, time.time() - t0))
    O = omega(parts, gap, slope_deg, smin, log=log)
    reg = {k: round(float((O["om"] & (O["X"] >= a) & (O["X"] < b)).sum()) * STEP * STEP, 2) for k, (a, b) in REGIONS.items()}
    env = {k: round(float(np.where(O["om"] & (O["X"] >= a) & (O["X"] < b), O["S"] - gap, 0).sum()) * STEP * STEP, 2) for k, (a, b) in REGIONS.items()}
    log("INFO Omega %s mm2 by region %s; envelope bed -> S - %.2f %s mm3" % (O["stat"]["omega_mm2"], reg, gap, env))
    rows = sections(O, gap)
    sol, comps = build_solid(rows)
    cad, lat_min, fail5 = cad_checks(O, rows, gap)
    pl = []; meta = []
    for i, c in enumerate(comps, 1):
        mm = c.to_mesh64(); V = np.asarray(mm.vert_properties)[:, :3]; F = np.asarray(mm.tri_verts).astype(np.int64)
        nm = "Belly-cradle-%d" % i
        pl.append((nm, "normal_part", V, F, dict(PART_META)))
        stl = OUT / (nm + ".stl"); trimesh.Trimesh(V, F, process=False).export(stl)
        bb = np.asarray(c.bounding_box())
        meta.append(dict(name=nm, faces=len(F), volume=round(c.volume(), 3), genus=c.genus(), bounds_body=np.round(bb, 4).tolist(),
                         print_z=[round(bb[2] - ZB, 4), round(bb[5] - ZB, 4)], stl=stl.name, stl_sha256=hashlib.sha256(stl.read_bytes()).hexdigest()))
    first = PM.add_parts(src, dst, pl)
    info = dict(function="p1f_cradle.py::belly_cradle", src=str(src), src_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                dst=str(dst), dst_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(), script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                gap=gap, slope_deg=slope_deg, smin=smin, smax=8.00, step=STEP, zb=ZB, part_meta=PART_META, first_new_object=first,
                omega=O["stat"], omega_by_region_mm2=reg, envelope_mm3=env, solid_volume_mm3=round(sol.volume(), 3), parts=meta,
                stair_step="per-course prisms on the deposited grid; every slicing mid-plane equals the continuous solid's (disclosed)",
                courses=[dict(k=r["k"], bottom=r["bottom"], top=r["top"], mid=r["mid"], area=round(r["poly"].area, 4), wkt=r["poly"].wkt) for r in rows],
                cad_checks=cad, cad_lateral_min=round(lat_min, 3), cad_shape_fail_rows=fail5)
    np.savez_compressed(OUT / "omega.npz", S=O["S"].astype(np.float32), om=O["om"], xs=O["xs"], ys=O["ys"], t12=O["t12"], opening=O["opening"])
    (OUT / "cradle.json").write_text(json.dumps(info, indent=1))
    log("INFO cradle parts %d, solid %.1f mm3 (%.2f g at 1.26 g/cm3 if solid); CAD lateral min %.3f; G-CRADLE(5) CAD rows failing %d; total %.1f s"
        % (len(meta), sol.volume(), sol.volume() * 1.26e-3, lat_min, len(fail5), time.time() - t0))
    return info


# ------------------------------------------------------------------------------------------------------------------------
# A13.4 / A15 order 2: PB-N15 proof coupon segments
PB_SEG = {"K1": dict(x=(152.0, 182.0), cradle="prod"), "K0": dict(x=(152.0, 182.0), cradle=None),
          "K2": dict(x=(152.0, 182.0), cradle="gap012"), "F1": dict(x=(66.0, 96.0), cradle="prod")}
PB_Y, PB_ZCUT = 9.0, 6.00                              # body |Y| <= 9.0, print Z <= 6.00
K2_GAP, K2_SMIN, K2_TAN = 0.12, 0.28, 0.40             # K2: top S - 0.12 on Omega with S >= 0.28 and |grad S| <= 0.40 (21.8 deg)


def read_project(src):
    """every part of the P1F project: [(pid, subtype, name, meta [(k, v)] without name/matrix/source_*, V local, F)],
    object-1000 metadata [(k, v)]"""
    z = zipfile.ZipFile(src); cfg = z.read("Metadata/model_settings.config").decode()
    ob = re.search(r'<object id="1000">(.*?)</object>', cfg, re.S).group(1)
    head = ob.split("<part ", 1)[0]
    ometa = re.findall(r'<metadata key="([^"]+)" value="([^"]*)"/>', head)
    plist = []
    for pid, sub, body_ in re.findall(r'<part id="(\d+)" subtype="([^"]+)">(.*?)</part>', ob, re.S):
        md = re.findall(r'<metadata key="([^"]+)" value="([^"]*)"/>', body_)
        name = dict(md)["name"]
        md = [(k, v) for k, v in md if k not in ("name", "matrix", "source_file", "source_object_id", "source_volume_id")]
        plist.append((int(pid), sub, name, md))
    X = z.read("3D/Objects/object_1.model").decode(); mesh = {}
    for m in re.finditer(r'<object id="(\d+)"[^>]*>(.*?)</object>', X, re.S):
        b = m.group(2)
        V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b), float)
        F = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
        mesh[int(m.group(1))] = (V, F)
    del X
    return [(pid, sub, name, md, mesh[pid][0], mesh[pid][1]) for pid, sub, name, md in plist], ometa


def body_affine():
    """3x4 affine body -> local (local = body @ RB + OFF - C)"""
    return np.hstack([PM.RB.T, (PM.OFF - PM.C)[:, None]])


def pb_box(xr, shift=(0.0, 0.0, 0.0)):
    import manifold3d as M
    b = M.Manifold.cube([xr[1] - xr[0], 2 * PB_Y, PB_ZCUT + 5.0]).translate([xr[0], -PB_Y, ZB - 5.0])
    return b.transform(body_affine())


def proof_coupon(src, outdir, shift_aircraft=0.0, only=None, log=print):
    """A13.4 segments K1 / K0 / K2 / F1 of the P1F project src (A15 cradle project): every part (normal, modifier, blocker)
    intersected with the body box X range x |Y| <= 9.0 x print Z <= 6.00, in the project's local frame (placement is done
    by layout_a380.py::proof_plate). Cradle: K1 / F1 the production cradle parts of src; K0 none; K2 a gap-0.12 cradle
    (omega(smin 0.28, |grad S| <= 0.40) + sections(gap 0.12)). Every volume goes to T0 (extruder 1).
    shift_aircraft: control C-PB-SHIFT, the aircraft parts (fore-white / -charcoal / -alloy) shifted by this in body X before
    the cut. Writes OUTDIR/<seg>/<part>.stl (local frame) and OUTDIR/coupon.json."""
    import manifold3d as M, trimesh
    src, outdir = Path(src), Path(outdir); outdir.mkdir(parents=True, exist_ok=True); t0 = time.time()
    parts, ometa = read_project(src); log("INFO read %d parts of %s (%.1f s)" % (len(parts), src, time.time() - t0))
    aff = body_affine(); R = aff[:, :3]
    segs = [s for s in PB_SEG if (only is None or s in only)]
    k2 = None
    if "K2" in segs:
        bp = read_parts(src)
        O = omega(bp, K2_GAP, float(np.degrees(np.arctan(K2_TAN))), K2_SMIN, log=log)
        rows = sections(O, K2_GAP); sol, _ = build_solid(rows)
        k2 = dict(sol=sol.transform(aff), omega=O["stat"], rows=[dict(k=r["k"], top=r["top"], mid=r["mid"], area=round(r["poly"].area, 4)) for r in rows])
        del bp, O
    info = dict(function="p1f_cradle.py::proof_coupon", src=str(src), src_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), y_half=PB_Y, zcut_print=PB_ZCUT,
                object_meta=ometa, shift_aircraft_body_x=shift_aircraft, segments={})
    mans = {}
    for pid, sub, name, md, V, F in parts:
        Vl = V
        if shift_aircraft and name in AIRCRAFT: Vl = V + R @ np.array([shift_aircraft, 0.0, 0.0])
        m = M.Manifold(M.Mesh64(vert_properties=np.ascontiguousarray(Vl, np.float64), tri_verts=np.ascontiguousarray(F, np.uint64)))
        st = m.status()
        if not (getattr(st, "name", "") == "NoError" or str(st) in ("No error", "Error.NoError")):
            raise RuntimeError("part %s not a manifold: %s" % (name, st))
        mans[pid] = m
    for s in segs:
        spec = PB_SEG[s]; box = pb_box(spec["x"]); sd = outdir / s; sd.mkdir(exist_ok=True); rows = []
        for pid, sub, name, md, V, F in parts:
            crad = name.startswith("Belly-cradle-")
            if crad and spec["cradle"] != "prod": continue
            c = mans[pid] ^ box
            if c.is_empty() or c.num_tri() == 0: continue
            rows.append((name, sub, md, c))
        if spec["cradle"] == "gap012":
            c = k2["sol"] ^ box
            for i, q in enumerate(sorted(c.decompose(), key=lambda q: q.bounding_box()[0]), 1):
                rows.append(("K2-cradle-%d" % i, "normal_part", list(PART_META.items()), q))
        out = []
        for name, sub, md, c in rows:
            mm = c.to_mesh64(); Vc = np.asarray(mm.vert_properties)[:, :3]; Fc = np.asarray(mm.tri_verts).astype(np.int64)
            md2 = [(k, v) for k, v in md if k != "extruder"] + ([("extruder", "1")] if sub in ("normal_part", "support_blocker") else [])
            f = sd / (name + ".stl"); trimesh.Trimesh(Vc, Fc, process=False).export(f)
            np.savez_compressed(sd / (name + ".npz"), V=Vc, F=Fc)      # float64 local frame: proof_plate writes the 3MF from these
            bb = np.asarray(c.bounding_box())
            out.append(dict(name=name, subtype=sub, meta=md2, stl=str(f.relative_to(outdir)), sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                            npz=str((sd / (name + ".npz")).relative_to(outdir)),
                            faces=len(Fc), volume=round(c.volume(), 4), genus=c.genus(), components=len(c.decompose()),
                            bounds_local=np.round(bb, 4).tolist()))
        info["segments"][s] = dict(x=spec["x"], cradle=spec["cradle"], parts=out,
                                   aircraft_volume=round(sum(p["volume"] for p in out if p["subtype"] == "normal_part" and not (p["name"].startswith("Belly-cradle") or p["name"].startswith("K2-cradle"))), 3),
                                   cradle_volume=round(sum(p["volume"] for p in out if p["name"].startswith("Belly-cradle") or p["name"].startswith("K2-cradle")), 3),
                                   zmin_local=round(min(p["bounds_local"][2] for p in out if p["subtype"] == "normal_part"), 4))
        log("INFO segment %s: %d parts, aircraft %.1f mm3, cradle %.1f mm3, z min %.4f" % (s, len(out), info["segments"][s]["aircraft_volume"],
                                                                                           info["segments"][s]["cradle_volume"], info["segments"][s]["zmin_local"]))
    if k2 is not None: info["k2"] = dict(omega=k2["omega"], rows=k2["rows"], gap=K2_GAP, smin=K2_SMIN, tan=K2_TAN)
    (outdir / "coupon.json").write_text(json.dumps(info, indent=1))
    log("INFO proof_coupon done (%.1f s)" % (time.time() - t0))
    return info


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "--proof":                              # p1f_cradle.py --proof SRC.3mf OUTDIR [--shift-aircraft DX] [--only K1,F1]
        sh = float(a[a.index("--shift-aircraft") + 1]) if "--shift-aircraft" in a else 0.0
        on = a[a.index("--only") + 1].split(",") if "--only" in a else None
        proof_coupon(Path(a[2]), Path(a[3]), sh, on); raise SystemExit(0)
    src, outdir = Path(a[1]), Path(a[2])
    gap = float(a[a.index("--gap") + 1]) if "--gap" in a else 0.24
    sd = float(a[a.index("--slope-deg") + 1]) if "--slope-deg" in a else 25.0
    sm = float(a[a.index("--smin") + 1]) if "--smin" in a else 0.385
    outdir.mkdir(parents=True, exist_ok=True)
    belly_cradle(src, outdir / "fore.3mf", gap, sd, sm)
