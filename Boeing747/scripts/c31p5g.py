"""C31 Z10 P5 print gates on the SLICED P5 G-code (R16 / Z10 / C-M2 G-BEAD subset / FINAL-E deposited oleo / FINAL-G Z10-AX).

usage: c31p5g.py OUT --p5=DIR [--controls=DIR] [--run9=PRJ] [--axctl=DIR] [--carry=DATA --fnscope=JSON] [--only=design,controls,run9,axctl]
  DIR = a c31p5.py output folder (design/ holds C31_P5_gear.gcode.3mf + p5_info.json, controls/ the control plates).

Gates (every gate prints its numbers; every control must FAIL and print NEGATIVE CONTROL OK):
  TIPS     R16: zero floating tips on the load path (ALL white roads count as load path: eye, cheeks, bosses, rails, axles, oleo,
           keel, brake); white runs inside the Z10-AX window/footprint are judged by Z10-AX. Tyre (tool 3): <= 2 non-anchored runs
           per truck / nose, each <= 1.0, every sample at AR + 0.25 < r < TR - 0.25 from its axle (away from tread and axle;
           operational band of "non-load tyre shell", recorded).  Control: run9 P5 (8 x 0.03 tips per truck); railA.
  BRIDGE   R16: anchored bridges (>= 0.03 bite both ends = c30paths width-true predicate) span <= 6.0.  Control: cup O6.6.
  EYE      R16: per leg, every lug course: wall >= 0.90 made of >= 2 roads (FB5 counter).  Control: synthetic inner road removed.
  CUP      R16: the 0.88 cup section audited on tyre roads near the axle line: chord >= 0.84 (2 x 0.42) and >= 2 roads, radial
           (fwd / aft) and outboard side wall.  Control: cup O6.6.
  RAIL     Z10: >= 2 white roads across each rail (u' 1.80 .. A' + rail_end - 0.30, |w - axle| <= 0.90).  Control: rail1.
  COLOUR   C-M2 colour continuity: deposited tyre (tool 3) and white (tool 0) volume >= 0.80 x CAD per truck / nose.  Control: mono.
  BEAD-*   C-M2 subset: FIRST (trucks / nose first course tyre-only, legs white), HASH (shipped bytes), ZSCHED (0.20 + k 0.16),
           SUPFIT (no support within 0.30 of the pivot fit / on the legs), VOID (cups, wing corridor), CLIP (tyre extents),
           FORGED (bridge with its anchor removed).  Controls: stale hash, shifted Z, injected support, injected roads, clipped tyre,
           forged bridge, mono (first course).
  OLEO     FINAL-E F1 on the DEPOSITED leg: lower-oleo Z_min over 36 directions >= 0.710 mm3 (stacked course strips along the
           station line, clipped r <= lo_r + 0.004).  Controls: +v 0.20 flat, +u 0.20 flat, -0.60 waist on the deposited section.
  Z10-AX   FINAL-G G4: every road in the axle / stub / floor footprint, from the lowest axle/floor layer to +0.40: over deposit
           (bite rule) OR a bridge road whose both ends land within 0.50 of previous-layer deposit or same-layer anchored deposit
           printed earlier; span <= 5.0; zero free-ended roads.  Control: floor_v 1.50 (ruled) + floor_v 1.30 + synthetic.
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import hashlib
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, MultiLineString, Point, Polygon

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]


def opt(k, d=None):
    for a in sys.argv[1:]:
        if a.startswith(f"--{k}="):
            return a.split("=", 1)[1]
    return d


OUT = Path(ARGS[0]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).parent))
_sv = sys.argv
sys.argv = [_sv[0], str(OUT)]
import proof_gates as PG  # noqa: E402
sys.argv = _sv
import c30paths as P  # noqa: E402
import c31geo as C  # noqa: E402
from roads_c26 import FA  # noqa: E402
from shapely.ops import polylabel  # noqa: E402


def _jdef(o):
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return round(float(o), 4)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


_dumps = json.dumps
json.dumps = lambda o, **k: _dumps(o, **{"default": _jdef, **k})

TW_, TT_ = 0, 3                                   # tool 0 = white (slot 1), tool 3 = tyre (slot 4)
AR, TR, A, YIN, YOUT, HUB_R = C.AR, C.TR, C.A, C.YIN, C.YOUT, C.HUB_R
R_CUP, V_CUP = C.TR - C.CUP_WALL, C.YOUT - C.CUP_WALL
DUAL = C.DUAL
BODY_FLOOR = dict(u0=3.341, u1=5.337, w0=-0.906)  # FB1 floor solid bbox (unit frame, run13fbG); |v| <= floor_v
TIP_TYRE_N, TIP_TYRE_L = 2, 1.0
SPAN_MAX = 6.0
AX_SPAN, AX_LAND, AX_H = 5.0, 0.50, 0.40
EYE_WALL, EYE_ROADS = 0.90, 2
CUP_CHORD, CUP_ROADS = 0.84, 2
RAIL_ROADS = 2
COL_MIN = 0.80
Z_MIN_FLOOR = 0.710
A11_M3 = 15.78
LINES, RES = [], {}


def r4(x):
    return None if x is None else round(float(x), 4)


def out(s):
    LINES.append(s)
    print(s, flush=True)


def gate(name, ok, msg):
    out(f"GATE {name}: {'PASS' if ok else 'FAIL'} {msg}")
    return ok


def control(name, gate_ok, msg):
    out(f"CONTROL {name}: {'PASS' if gate_ok else 'FAIL'} {msg}  "
        f"{'NEGATIVE CONTROL BAD (control passed)' if gate_ok else 'NEGATIVE CONTROL OK'}")
    return not gate_ok


def info(name, msg):
    out(f"INFO {name}: {msg}")


# ------------------------------------------------------------------ section modulus (c31gt2.zsec, exact polygon moments)
def _ring_m(xy):
    x, y = xy[:, 0], xy[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    return np.array([cr.sum() / 2, ((x + x1) * cr).sum() / 6, ((y + y1) * cr).sum() / 6,
                     ((x * x + x * x1 + x1 * x1) * cr).sum() / 12, ((y * y + y * y1 + y1 * y1) * cr).sum() / 12,
                     ((x * y1 + 2 * x * y + 2 * x1 * y1 + x1 * y) * cr).sum() / 24])


def zsec(pl, ndir=36):
    from shapely.geometry.polygon import orient
    if pl.is_empty:
        return 0.0
    M, pts = np.zeros(6), []
    for p in (pl.geoms if hasattr(pl, "geoms") else [pl]):
        if p.geom_type != "Polygon" or p.area < 1e-9:
            continue
        p = orient(p, 1.0)
        for ring in [p.exterior] + list(p.interiors):
            xy = np.asarray(ring.coords)[:-1]
            M += _ring_m(xy)
            pts.append(xy)
    A_, Sx, Sy, Ixx, Iyy, Ixy = M
    cx, cy = Sx / A_, Sy / A_
    J = np.array([[Ixx - A_ * cx * cx, Ixy - A_ * cx * cy], [Ixy - A_ * cx * cy, Iyy - A_ * cy * cy]])
    Pp = np.vstack(pts) - [cx, cy]
    zs = []
    for k in range(ndir):
        a = math.pi * k / ndir
        n = np.array([math.cos(a), math.sin(a)])
        zs.append(float(n @ J @ n) / float(np.abs(Pp @ n).max()))
    return min(zs)


# ------------------------------------------------------------------ plate model
class Obj:
    def __init__(self, name, inf, oids, ref=None):
        self.name, self.kind = name, inf["kind"]
        self.ox, self.oy, self.oz = (float(v) for v in inf["bed_offset"])
        self.utp = float((inf.get("unit_to_print") or [0, 0, 0])[2])
        self.ti, self.li, self.ni = inf.get("ti"), inf.get("li"), inf.get("ni")
        self.fam = inf.get("fam")
        self.var = inf.get("var", "design")
        self.vol = {str(k): float(v) for k, v in inf["volumes"].items()}
        self.ref = ref or {}
        self.oids = oids

    def unit(self, x, y, z):
        x, y, z = np.asarray(x, float), np.asarray(y, float), np.asarray(z, float)
        if self.kind == "leg":
            return x - self.ox, z - self.oz - 0.64, -(y - self.oy)
        return x - self.ox, y - self.oy, z - self.oz - self.utp

    def pz(self, w):
        return w + self.oz + self.utp


def load(prj, plate, objs_info, ref_info=None):
    R = P.load(str(prj), plate)
    L = np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"])
    R["extr"] = (L > 1e-5) & (R["feat"] >= 0)
    R["model"] = R["extr"] & ~P.feat_mask(R, P.SKIP_TEST)
    R["sup"] = R["extr"] & P.feat_mask(R, P.SUPPORT_FEATS)
    R["zr"] = np.round(R["ztop"], 4)
    objs = {}
    for nm, inf in objs_info.items():
        oids = [k for k, v in R["names"].items() if v == nm]
        assert oids, (nm, R["names"])
        objs[nm] = Obj(nm, inf, oids, (ref_info or {}).get(nm))
    R["courses"] = np.unique(R["zr"][R["model"]])
    return R, objs


def om(R, o, tool=None):
    m = R["model"] & np.isin(R["obj"], o.oids)
    return m if tool is None else m & (R["tool"] == tool)


def hcourse(R, zc):
    m = R["model"] & (R["zr"] == zc)
    return float(np.median(R["h"][m])) if m.any() else 0.16


def sub(R, keep):
    """Row-filtered copy of R (all per-row arrays)."""
    n = len(R["x0"])
    S = {k: (v[keep] if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v) for k, v in R.items()}
    S.pop("_lines", None)
    return S


def add_rows(R, rows):
    """Append synthetic rows: dicts with x0,y0,x1,y1,ztop,h,w,E,feat,obj,tool (line = after the last row of its course)."""
    S = dict(R)
    for k in ("x0", "y0", "x1", "y1", "ztop", "h", "w", "E", "feat", "obj", "tool", "line", "extr", "model", "sup", "zr"):
        vals = []
        for r in rows:
            if k == "line":
                vals.append(int(R["line"].max()) + 10)
            elif k == "extr":
                vals.append(True)
            elif k == "model":
                vals.append(R["feats"][r["feat"]] not in P.SKIP_TEST)
            elif k == "sup":
                vals.append(R["feats"][r["feat"]] in P.SUPPORT_FEATS)
            elif k == "zr":
                vals.append(round(r["ztop"], 4))
            else:
                vals.append(r[k])
        S[k] = np.concatenate([R[k], np.asarray(vals, dtype=R[k].dtype)])
    S.pop("_lines", None)
    return S


def feat_id(R, name):
    return R["feats"].index(name) if name in R["feats"] else 0


# ------------------------------------------------------------------ CAD from the shipped 3MF (FINAL-H H5 T2 TIPS scope / INTGAP)
_NS3 = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
_NSP = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
BED_W, PLATE_GAP = 256.0, 1.2              # Bambu plate grid: pitch = bed x 1.2 (307.2), cols = ceil(sqrt(n plates))


def _tf3(s):
    a = np.array([float(x) for x in s.split()]) if s else np.r_[np.eye(3).ravel(), np.zeros(3)]
    return a.reshape(4, 3)


def cad_parts(prj, plate):
    """name -> list of (V, F) NORMAL parts (modifiers, enforcers and blockers excluded) of every object on `plate`, in the
    G-code bed frame (3MF build item x component transforms minus the plate-grid origin)."""
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(prj) as z:
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
        root = ET.fromstring(z.read("3D/3dmodel.model"))
        meta = lambda e, k: next((m.get("value") for m in e.findall("metadata") if m.get("key") == k), None)  # noqa: E731
        names, normal = {}, {}
        for ob in cfg.findall("object"):
            names[ob.get("id")] = meta(ob, "name")
            normal[ob.get("id")] = {p.get("id") for p in ob.findall("part") if p.get("subtype") == "normal_part"}
        plates = cfg.findall("plate")
        on = set()
        for pl in plates:
            if int(meta(pl, "plater_id")) == plate:
                for mi in pl.findall("model_instance"):
                    on.add(meta(mi, "object_id"))
        n = len(plates)
        cols = max(1, math.ceil(math.sqrt(n)))
        k = plate - 1
        org = np.array([(k % cols) * BED_W * PLATE_GAP, -(k // cols) * BED_W * PLATE_GAP, 0.0])
        items = {it.get("objectid"): _tf3(it.get("transform")) for it in root.iter(_NS3 + "item")}
        files = {}
        out_ = {}
        for ob in root.iter(_NS3 + "object"):
            oid = ob.get("id")
            if oid not in on or oid not in items:
                continue
            Ti = items[oid]
            parts = []
            for c in ob.iter(_NS3 + "component"):
                if c.get("objectid") not in normal.get(oid, set()):
                    continue
                path = c.get(_NSP + "path").lstrip("/")
                if path not in files:
                    files[path] = {o.get("id"): o for o in ET.fromstring(z.read(path)).iter(_NS3 + "object")}
                mo = files[path][c.get("objectid")]
                V = np.array([[float(v.get(a)) for a in "xyz"] for v in mo.iter(_NS3 + "vertex")])
                F = np.array([[int(t.get(a)) for a in ("v1", "v2", "v3")] for t in mo.iter(_NS3 + "triangle")])
                Tc = _tf3(c.get("transform"))
                V = V @ Tc[:3] + Tc[3]
                V = V @ Ti[:3] + Ti[3] - org
                parts.append((V, F))
            out_[names[oid]] = parts
    return out_


class Cad:
    """Plane sections of an object's normal parts; even-odd point containment per part (union over parts)."""

    def __init__(self, parts):
        import trimesh
        self.ms = [trimesh.Trimesh(V, F, process=False) for V, F in parts]
        self.cache = {}

    def segs(self, z):
        z = round(float(z), 4)
        if z not in self.cache:
            import trimesh
            s = []
            for m in self.ms:
                try:
                    g = trimesh.intersections.mesh_plane(m, [0, 0, 1], [0, 0, z])
                except Exception:
                    g = np.zeros((0, 2, 3))
                s.append(np.asarray(g)[:, :, :2] if len(g) else np.zeros((0, 2, 2)))
            self.cache[z] = s
        return self.cache[z]

    def inside(self, xy, z):
        xy = np.atleast_2d(np.asarray(xy, float))
        res = np.zeros(len(xy), bool)
        for S in self.segs(z):
            if len(S):
                res |= Cad._inside_part(S, xy)
        return res

    def section(self, z, clip=None):
        from shapely.ops import polygonize, unary_union
        polys = []
        for S in self.segs(z):
            if not len(S):
                continue
            ls = [LineString(s) for s in S if np.hypot(*(s[1] - s[0])) > 1e-9]
            if clip is not None:
                ls = [l_ for l_ in ls if l_.intersects(clip)]
                ls += [LineString(np.asarray(clip.exterior.coords))]       # close faces cut by the clip window
            faces = list(polygonize(unary_union(ls)))
            if not faces:
                continue
            rp = np.array([f.representative_point().coords[0] for f in faces])
            keep = Cad._inside_part(S, rp)
            polys += [f for f, k_ in zip(faces, keep) if k_]
        u = sh.union_all(polys) if polys else Polygon()
        return u.intersection(clip) if clip is not None else u

    @staticmethod
    def _inside_part(S, xy):
        x0, y0, x1, y1 = S[:, 0, 0], S[:, 0, 1], S[:, 1, 0], S[:, 1, 1]
        py, px = xy[:, 1][:, None], xy[:, 0][:, None]
        cond = (y0[None, :] > py) != (y1[None, :] > py)
        dy = np.where(np.abs(y1 - y0) < 1e-12, 1e-12, y1 - y0)
        xi = x0[None, :] + (py - y0[None, :]) * (x1 - x0)[None, :] / dy[None, :]
        return ((cond & (xi > px)).sum(1) % 2) == 1


SCOPE_DZ = (0.005, 0.04, 0.08, 0.12, 0.155)     # FINAL-H H5 T2: "void within 0.16 below" sampled below the course bottom


def run_samples(r):
    """Free-part samples of an unbacked run: centre line + both bead edges inset by BITE (bead-true width)."""
    p = np.array(r.get("pts") or [r["xy"]], float)
    half = max(float(r.get("w") or .42) / 2 - P.BITE, 0.0)
    if len(p) >= 2 and half > 0:
        t = np.gradient(p, axis=0)
        n_ = np.linalg.norm(t, axis=1, keepdims=True)
        t = t / np.where(n_ < 1e-12, 1, n_)
        nn = np.c_[-t[:, 1], t[:, 0]]
        return np.vstack([p, p + half * nn, p - half * nn])
    return p


def scope_void(cad, r, h):
    """(over_void, depth): True when the CAD part has void within 0.16 below the run (any sample, any depth)."""
    if cad is None:
        return True, None
    S = run_samples(r)
    zb = float(r["z"]) - h
    for dz in SCOPE_DZ:
        z = zb - dz
        if z <= 1e-4:
            continue                      # the bed
        if not cad.inside(S, z).all():
            return True, dz
    return False, None


# ------------------------------------------------------------------ TIPS / BRIDGE
def runs_tools(R, objs, tools=(TW_, TT_)):
    tm = np.isin(R["obj"], sum((o.oids for o in objs), []))
    return {t: P.unbacked_runs(R, R["model"] & tm & (R["tool"] == t)) for t in tools}


def ax_def(o):
    ti = o.ti
    aw = float(ti["axle_w"])
    wb = aw - AR
    fps = []
    for ua in ti["axles_u"]:
        fps.append((ua - AR, ua + AR, -(YIN + 0.30), YIN + 0.30))
    if o.fam == "body":
        wb = min(wb, BODY_FLOOR["w0"])
        fps.append((BODY_FLOOR["u0"], BODY_FLOOR["u1"], -1.60, 1.60))
    return wb, fps


def in_fps(u, v, fps):
    u, v = np.asarray(u), np.asarray(v)
    m = np.zeros(u.shape, bool)
    for u0, u1, v0, v1 in fps:
        m |= (u >= u0) & (u <= u1) & (v >= v0) & (v <= v1)
    return m


def ax_window(R, o):
    wb, fps = ax_def(o)
    zb = o.pz(wb)
    cs = [float(z) for z in np.unique(R["zr"][om(R, o)]) if z > zb + 1e-4 and z - hcourse(R, z) < zb + AX_H - 1e-4]
    return wb, zb, fps, cs


def ax_sig(R, o):
    """FINAL-G2 floor-control validity: the deposited roads in the AX window (model rows, window courses, midpoint in the
    footprints), as a set of rounded (z, x0, y0, x1, y1, tool, feature) tuples."""
    wb, zb, fps, cs = ax_window(R, o)
    t = np.flatnonzero(om(R, o) & np.isin(R["zr"], cs))
    if not len(t):
        return frozenset()
    u, v, _ = o.unit((R["x0"][t] + R["x1"][t]) / 2, (R["y0"][t] + R["y1"][t]) / 2, R["zr"][t])
    t = t[in_fps(u, v, fps)]
    return frozenset((float(R["zr"][i]), round(float(R["x0"][i]), 3), round(float(R["y0"][i]), 3), round(float(R["x1"][i]), 3),
                      round(float(R["y1"][i]), 3), int(R["tool"][i]), int(R["feat"][i])) for i in t)


AXSIG = {}
AXFREE = {}


def _same_road(a, b, tol=0.05):
    return a["z"] == b["z"] and all(abs(x - y) <= tol for x, y in zip(a["u"] + a["v"], b["u"] + b["v"]))


def run_unit(o, r):
    p = np.array(r.get("pts") or [r["xy"]], float)
    u, v, w = o.unit(p[:, 0], p[:, 1], np.full(len(p), r["z"] - 0.08))
    return u, v, w


def tips_gate(R, objs, runs, tag, frames=True, ctl=None, cads=None):
    """R16 TIPS + BRIDGE per object. Returns (tips_ok, bridge_ok, rows).
    FINAL-H H5 T2 scope (cads given): a free part counts as a TIP only when the CAD part has void within 0.16 below it
    (centre line + bead edges inset by BITE, 5 depths); free parts over CAD-solid go to BEAD-INTGAP (rows[nm]['intgap_runs']).
    FINAL-H H2 BRIDGE: anchored spans <= 6.0 AND every 'Bridge' road anchored at both ends (bite >= 0.03)."""
    res, ok_t, ok_b = {}, True, True
    for nm, o in objs.items():
        oid = set(o.oids)
        cad = (cads or {}).get(nm) if cads is not None else None
        ax_cs, fps = [], []
        if frames and o.kind == "truck":
            _, _, fps, ax_cs = ax_window(R, o)
        wr = [r for r in runs[TW_] if r["obj"] in oid]
        tr = [r for r in runs.get(TT_, []) if r["obj"] in oid]
        w_bad, w_ax, gap = [], [], []
        for r in wr:
            if r["anchored_both"]:
                continue
            if ax_cs and any(abs(r["z"] - z) < 1e-3 for z in ax_cs):
                u, v, w = run_unit(o, r)
                if in_fps(u, v, fps).any():
                    w_ax.append(r)
                    continue
            if cads is not None:
                ov, dz = scope_void(cad, r, hcourse(R, r["z"]))
                if not ov:
                    gap.append(r)
                    continue
                r["void_dz"] = dz
            w_bad.append(r)
        t_bad = []
        for r in tr:
            if r["anchored_both"]:
                continue
            if cads is not None:
                ov, dz = scope_void(cad, r, hcourse(R, r["z"]))
                if not ov:
                    gap.append(r)
                    continue
            t_bad.append(r)
        band_bad = []
        if frames and o.kind in ("truck", "nose") and t_bad:
            if o.kind == "truck":
                axes = [(ua, float(o.ti["axle_w"])) for ua in o.ti["axles_u"]]
            else:
                axes = [(0.0, 0.0)]
            for r in t_bad:
                u, v, w = run_unit(o, r)
                rr = np.min([np.hypot(u - a, w - b) for a, b in axes], axis=0)
                if not np.all((rr > AR + 0.25) & (rr < TR - 0.25)):
                    band_bad.append(dict(z=r["z"], run=r["run"], r_min=r4(rr.min()), r_max=r4(rr.max())))
        t_long = [r for r in t_bad if r["run"] > TIP_TYRE_L]
        okt = not w_bad and (o.kind == "leg" or (len(t_bad) <= TIP_TYRE_N and not t_long and not band_bad))
        anch = [r for r in wr + tr if r["anchored_both"]]
        span = max([r["run"] for r in anch], default=0.0)
        br_free = [r for r in wr + tr if not r["anchored_both"] and r["feat"] == "Bridge"]
        okb = span <= SPAN_MAX and not br_free
        ok_t &= okt
        ok_b &= okb

        def ex(rs):
            o_ = []
            for r in rs[:4]:
                u, v, w = run_unit(o, r)
                o_.append(f"z{r['z']} {r['feat']} {'TIP' if r.get('end_tip') else 'FREE'} {r['run']} @u{r4(u[0])} v{r4(v[0])} "
                          f"w{r4(w[0])}" + (f" void@-{r['void_dz']}" if r.get("void_dz") is not None else ""))
            return o_
        res[nm] = dict(white_free=len(w_bad), white_ax=len(w_ax), tyre_free=len(t_bad), tyre_max=r4(max([r["run"] for r in t_bad], default=0)),
                       tyre_band_bad=band_bad[:4], anchored=len(anch), span_max=r4(span), ok_tips=okt, ok_bridge=okb,
                       white_ex=ex(w_bad), tyre_ex=ex(t_bad), intgap=len(gap), intgap_ex=ex(gap), intgap_runs=gap,
                       bridge_free=len(br_free), bridge_free_ex=ex(br_free))
    return ok_t, ok_b, res


INTGAP_W, INTGAP_L, INTGAP_WIN = 0.10, 0.50, 0.60


def intgap_meas(R, o, runs, cad):
    """FINAL-H H5 T2 BEAD-INTGAP: for each free part over CAD-solid, the previous-course deposit gap under it =
    (CAD section at the previous course mid-height n buffer(free line, 0.6)) - previous-course footprint (all tools, all
    objects), bead-true widths and forced 0.42. Components touching the free bead: width = 2 x inscribed radius, length =
    long side of the min rotated rectangle. Returns list of rows (worst width/length over the two width models)."""
    cs = list(np.unique(R["zr"][om(R, o)]))
    rows = []
    for r in runs:
        zc = round(float(r["z"]), 4)
        if zc not in cs or cs.index(zc) == 0:
            continue
        zp = cs[cs.index(zc) - 1]
        p = np.array(r.get("pts") or [r["xy"]], float)
        fl = LineString(p) if len(p) > 1 else Point(p[0])
        win = fl.buffer(INTGAP_WIN)
        bead = fl.buffer(max(float(r.get("w") or .42) / 2, 0.05))
        sec = cad.section(zp - hcourse(R, zp) / 2, clip=sh.box(*win.bounds)) if cad is not None else win
        sec = sec.intersection(win)
        cx, cy = p[:, 0].mean(), p[:, 1].mean()
        near = R["extr"] & (R["zr"] == zp) & (np.hypot(0.5 * (R["x0"] + R["x1"]) - cx, 0.5 * (R["y0"] + R["y1"]) - cy) < 4)
        best = None
        per = {}
        for lab, wid in (("bead-true", None), ("0.42", 0.42)):
            fp = P.capsule_union(R, near, width=wid)
            reg = sec.difference(fp)
            comps = [g for g in getattr(reg, "geoms", [reg]) if not g.is_empty and g.area > 1e-6 and g.intersects(bead)]
            wmax = lmax = amax = 0.0
            for g in comps:
                c = polylabel(g, 0.0005)
                rin = g.exterior.distance(c)
                for hh in g.interiors:
                    rin = min(rin, hh.distance(c))
                xy = np.asarray(g.minimum_rotated_rectangle.exterior.coords)
                L_ = max(math.dist(xy[i], xy[i + 1]) for i in range(4)) if len(xy) >= 5 else 0.0
                wmax, lmax, amax = max(wmax, 2 * rin), max(lmax, L_), max(amax, g.area)
            per[lab] = (r4(wmax), r4(lmax), r4(amax), len(comps))
            best = (max(best[0], wmax), max(best[1], lmax)) if best else (wmax, lmax)
        u, v, w = run_unit(o, r)
        rows.append(dict(z=zc, zp=zp, feat=r["feat"], run=r4(r["run"]), u=r4(np.mean(u)), v=r4(np.mean(v)), w=r4(np.mean(w)),
                         width=r4(best[0]), length=r4(best[1]), per=per,
                         ok=bool(best[0] <= INTGAP_W + 1e-9 and best[1] <= INTGAP_L + 1e-9), cxy=(cx, cy)))
    return rows


def intgap_line(nm, rows):
    return f"{nm}: " + (", ".join(f"z{d['z']} {d['feat']} free {d['run']} @u{d['u']} v{d['v']} w{d['w']} gap(prev z{d['zp']}) "
                                  f"{d['width']} x {d['length']} [bead-true {d['per']['bead-true'][:2]} a{d['per']['bead-true'][2]}"
                                  f" / 0.42 {d['per']['0.42'][:2]}]" for d in rows) if rows else "no free part over CAD-solid")


def cut_disc(R, keep_mask, cxy, rad):
    """Rows in keep_mask clipped to outside the disc (centre cxy, radius rad): returns (R', n_rows_cut)."""
    disc = Point(*cxy).buffer(rad, quad_segs=24)
    hit = np.where(keep_mask)[0]
    hit = [i for i in hit if LineString(((R["x0"][i], R["y0"][i]), (R["x1"][i], R["y1"][i]))).intersects(disc)]
    rows = []
    for i in hit:
        seg = LineString(((R["x0"][i], R["y0"][i]), (R["x1"][i], R["y1"][i])))
        rest = seg.difference(disc)
        L0 = max(seg.length, 1e-9)
        for g in getattr(rest, "geoms", [rest]):
            if g.is_empty or g.length < 1e-4:
                continue
            (a, b), (c, d) = g.coords[0], g.coords[-1]
            rows.append(dict(x0=a, y0=b, x1=c, y1=d, ztop=float(R["ztop"][i]), h=float(R["h"][i]), w=float(R["w"][i]),
                             E=float(R["E"][i]) * g.length / L0, feat=int(R["feat"][i]), obj=R["obj"][i], tool=R["tool"][i]))
    keep = np.ones(len(R["x0"]), bool)
    keep[hit] = False
    S = sub(R, keep)
    return (add_rows(S, rows) if rows else S), len(hit)


def bridge_synth(R, o):
    """FINAL-H H2 synthetics on object o (white, feat 'Bridge') in empty bed space 15 mm beyond the plate's model bbox:
    two pads ('Sparse infill', 1.0 long x 0.42) on the first course, the bridge road on the second course.
    Pad footprint = centre +- (0.5 + 0.21); a sample is backed at <= w/2 - BITE = 0.18 from it, so the measured run between
    the last and first backed samples = pad-centre distance - 1.78.
    B-c1: pad centres 8.28 apart -> anchored run 6.50 > 6.0 -> span FAIL.
    B-c2: a 4.00 road starting 0.11 outside pad A's footprint edge (bite 0.21 - 0.11 = 0.10) and ending 0.20 outside pad B's
    footprint edge (bite 0.01 < 0.03) -> free-ended Bridge road -> anchoring FAIL."""
    m = R["model"]
    cs = list(R["courses"])
    z1, z2 = cs[0], cs[1]
    h1, h2 = hcourse(R, z1), hcourse(R, z2)
    x0 = float(max(R["x0"][m].max(), R["x1"][m].max())) + 15.0
    y0 = float(np.median(R["y0"][om(R, o)]))
    oid, fb, fs = o.oids[0], feat_id(R, "Bridge"), feat_id(R, "Sparse infill")
    assert R["feats"][fb] == "Bridge", R["feats"]
    PADL, RB = 1.0, 0.21

    def pad(xc, yc):
        return [dict(x0=xc - PADL / 2, y0=yc, x1=xc + PADL / 2, y1=yc, ztop=z1, h=h1, w=0.42, E=0.02, feat=fs, obj=oid, tool=TW_)]

    def road(xa, xb, yc):
        return dict(x0=xa, y0=yc, x1=xb, y1=yc, ztop=z2, h=h2, w=0.42, E=0.1, feat=fb, obj=oid, tool=TW_)
    ya = y0
    xB = x0 + 6.50 + 2 * (PADL / 2 + RB + RB - P.BITE)
    c1 = pad(x0, ya) + pad(xB, ya) + [road(x0, xB, ya)]
    yb = y0 + 4.0
    xs = x0 + PADL / 2 + RB + 0.11
    xe = xs + 4.00
    xB2 = xe + 0.20 + PADL / 2 + RB
    c2 = pad(x0, yb) + pad(xB2, yb) + [road(xs, xe, yb)]
    return c1, c2


def tips_lines(tag, ok_t, ok_b, res, ctl_t=None, ctl_b=None):
    s = "; ".join(f"{nm}: white free {d['white_free']} (AX-scope {d['white_ax']}, INTGAP-scope {d.get('intgap', 0)}), "
                  f"tyre {d['tyre_free']} max {d['tyre_max']}"
                  f"{' band-bad ' + str(len(d['tyre_band_bad'])) if d['tyre_band_bad'] else ''}" for nm, d in res.items())
    bad = {nm: d["white_ex"] + d["tyre_ex"] for nm, d in res.items() if not d["ok_tips"]}
    sb = "; ".join(f"{nm}: {d['anchored']} anchored, max span {d['span_max']}"
                   + (f", FREE-ENDED bridge roads {d['bridge_free']} {d['bridge_free_ex']}" if d.get("bridge_free") else "")
                   for nm, d in res.items() if d["anchored"] or d.get("bridge_free"))
    msg_t = f"{s}{' | failing: ' + json.dumps(bad) if bad else ''}"
    msg_b = f"(span <= {SPAN_MAX}; every Bridge road anchored both ends, bite >= {P.BITE}) {sb}"
    if ctl_t:
        control(f"Z10-TIPS {ctl_t}", ok_t, msg_t)
    elif ctl_t is None and ctl_b is None:
        gate(f"Z10-TIPS {tag} (scoped, FINAL-H H5 T2) zero white tips over CAD void (load path) / tyre <= {TIP_TYRE_N} x <= "
             f"{TIP_TYRE_L} in band", ok_t, msg_t)
    if ctl_b:
        control(f"Z10-BRIDGE {ctl_b}", ok_b, msg_b)
    elif ctl_t is None and ctl_b is None:
        gate(f"Z10-BRIDGE {tag} anchored bridges span <= {SPAN_MAX}, Bridge roads anchored (bite >= {P.BITE})", ok_b, msg_b)


# ------------------------------------------------------------------ EYE
def eye_meas(R, o, drop_inner=None):
    li = o.li
    m = om(R, o, TW_)
    dx, dy = o.ox, o.oy - float(li["eye_centre_w"])
    er = float(li["eye_od"]) / 2
    res = []
    for zc in np.unique(R["zr"][m]):
        h = hcourse(R, zc)
        if zc - h >= float(li["lug"]) + o.oz - 1e-3:
            break
        mm = m & (R["zr"] == zc)
        if drop_inner is not None and abs(zc - drop_inner) < 1e-3:
            # omitted-feature control: the bore-side wall loop of this course deleted (both ends of the road within the bore
            # radius + 0.30; the eye ring of the Classic leg is two outer-wall loops + gap infill, no inner wall -> run22 control
            # that deleted "Inner wall" deleted nothing)
            rb = float(np.atleast_1d(li["bore"])[0]) / 2 + 0.30
            near = mm & (np.hypot(R["x0"] - dx, R["y0"] - dy) < rb) & (np.hypot(R["x1"] - dx, R["y1"] - dy) < rb)
            mm = mm & ~near
        U = P.capsule_union(R, mm) & Point(dx, dy).buffer(er + 0.6, quad_segs=32)
        holes = [Polygon(r) for g in getattr(U, "geoms", [U]) for r in g.interiors]
        hole = [p for p in holes if p.contains(Point(dx, dy))]
        if not hole:
            res.append(dict(z=float(zc), wall=0.0, roads=0, bore=0.0))
            continue
        hole = hole[0]
        c = polylabel(hole, 0.0005)
        paths = PG.paths_of(R, mm)
        walls, roads = [], []
        for t in np.linspace(0, math.pi, 181):
            p1 = (c.x + (er + 0.4) * math.cos(t), c.y + (er + 0.4) * math.sin(t))
            segs = PG.chord(U, (c.x, c.y), p1, None)
            first = [s for s in segs if s[0] > 1e-6]
            if not first:
                walls.append(0.0); roads.append(0); continue
            a, b = first[0]
            walls.append(b - a)
            seg = LineString([(c.x + a * math.cos(t), c.y + a * math.sin(t)), (c.x + b * math.cos(t), c.y + b * math.sin(t))])
            roads.append(PG.count_roads(paths, seg, U, None)[0])
        res.append(dict(z=float(zc), wall=r4(min(walls)), roads=int(min(roads)), bore=r4(2 * hole.exterior.distance(c))))
    return res


# ------------------------------------------------------------------ probes (chord + road count) for CUP / RAIL
def probe(R, mm, p0, p1, U=None):
    if U is None:
        U = P.capsule_union(R, mm)
    seg = LineString([p0, p1])
    x = seg.intersection(U)
    chord = x.length if not x.is_empty else 0.0
    n = PG.count_roads(PG.paths_of(R, mm), seg, U, None)[0]
    return chord, n


def cup_meas(R, o, r_cup=R_CUP):
    ti = o.ti
    aw, uf = float(ti["axle_w"]), float(ti["axles_u"][0])
    m3 = om(R, o, TT_)
    rows = []
    for zc in np.unique(R["zr"][m3]):
        h = hcourse(R, zc)
        wc = zc - h / 2 - o.oz - o.utp
        if abs(wc - aw) > 0.40:
            continue
        mm = m3 & (R["zr"] == zc)
        U = P.capsule_union(R, mm)
        for s in (1, -1):
            y = o.oy + s * 3.0
            for nm, a, b in (("fwd", uf + r_cup - 0.30, uf + TR + 0.30), ("aft", uf - TR - 0.30, uf - r_cup + 0.30)):
                ch, n = probe(R, mm, (o.ox + a, y), (o.ox + b, y), U)
                rows.append(dict(z=float(zc), side=s, probe=nm, chord=r4(ch), roads=n))
            for du in (2.1, -2.1):
                x = o.ox + uf + du
                ch, n = probe(R, mm, (x, o.oy + s * (V_CUP - 0.30)), (x, o.oy + s * (YOUT + 0.30)), U)
                rows.append(dict(z=float(zc), side=s, probe=f"side{du:+.1f}", chord=r4(ch), roads=n))
    return rows


def rail_meas(R, o):
    ti = o.ti
    aw, uf = float(ti["axle_w"]), float(ti["axles_u"][0])
    cor, re_ = float(ti["cor_hw"]), float(ti["rail_end"])
    m0 = om(R, o, TW_)
    st = np.arange(1.80, uf + re_ - 0.30 + 1e-9, 0.15)
    rows = []
    for zc in np.unique(R["zr"][m0]):
        h = hcourse(R, zc)
        wc = zc - h / 2 - o.oz - o.utp
        if abs(wc - aw) > 0.90:
            continue
        mm = m0 & (R["zr"] == zc)
        U = P.capsule_union(R, mm)
        for s in (1, -1):
            for u in st:
                x = o.ox + u
                ch, n = probe(R, mm, (x, o.oy + s * (cor - 0.30)), (x, o.oy + s * (YIN + 0.15)), U)
                rows.append(dict(z=float(zc), side=s, u=r4(u), chord=r4(ch), roads=n))
    return rows


RAIL_CHORD = 0.45
RAIL_OUT = AR + 0.21                      # FINAL-H H6: road count only at probes with min |u - u_axle| > AR + 0.21


def rail_eval(yr, objs):
    """FINAL-H H6: chord >= 0.45 at every probe; >= 2 roads at probes outside every axle circle; inside = INFO."""
    res, ok = {}, True
    for k, v in yr.items():
        ax = [float(a) for a in objs[k].ti["axles_u"]]
        outp = [r for r in v if min(abs(r["u"] - a) for a in ax) > RAIL_OUT + 1e-9]
        inp = [r for r in v if r not in outp]
        cmin = min(r["chord"] for r in v)
        rout = min((r["roads"] for r in outp), default=None)
        rin = min((r["roads"] for r in inp), default=None)
        okk = cmin >= RAIL_CHORD and (rout is None or rout >= RAIL_ROADS)
        ok &= okk
        res[k] = dict(n=len(v), n_out=len(outp), chord_min=r4(cmin), roads_out_min=rout, roads_in_min=rin, ok=okk,
                      worst_chord=min(v, key=lambda r: r["chord"]))
    return ok, res


def rail_line(res):
    return "; ".join(f"{k}: {d['n']} probes chord min {d['chord_min']} (at u {d['worst_chord']['u']} z {d['worst_chord']['z']}), "
                     f"outside-circle probes {d['n_out']} roads min {d['roads_out_min']} [INFO inside-circle roads min "
                     f"{d['roads_in_min']}]" for k, d in res.items())


# ------------------------------------------------------------------ COLOUR / FIRST / ZSCHED / SUPFIT / VOID / CLIP
def colour_meas(R, o):
    d0 = float(R["E"][om(R, o, TW_)].sum() * FA)
    d3 = float(R["E"][om(R, o, TT_)].sum() * FA)
    c1 = o.ref.get("1", o.vol.get("1", 0.0))
    c4 = o.ref.get("4", o.vol.get("4", 0.0))
    return dict(white=r4(d0), tyre=r4(d3), cad_white=r4(c1), cad_tyre=r4(c4),
                r_white=r4(d0 / c1) if c1 else None, r_tyre=r4(d3 / c4) if c4 else None)


def first_meas(R, objs):
    zf = float(R["courses"][0])
    res, ok = {}, True
    for nm, o in objs.items():
        mm = om(R, o) & (R["zr"] == zf)
        tools = sorted(set(int(t) for t in R["tool"][mm]))
        want = [TW_] if o.kind == "leg" else [TT_]
        area = P.capsule_union(R, mm).area if mm.any() else 0.0
        okk = tools == want
        ok &= okk
        res[nm] = dict(tools=tools, want=want, rows=int(mm.sum()), area=r4(area), ok=okk)
    return zf, ok, res


def zsched(courses):
    c = np.asarray(courses, float)
    k = (c - 0.20) / 0.16
    dev = np.abs(k - np.round(k)) * 0.16
    gaps = np.diff(c)
    return dict(first=r4(c[0]), max_dev=r4(dev.max()), max_gap=r4(gaps.max() if len(gaps) else 0), n=len(c),
                ok=abs(c[0] - 0.20) < 0.002 and dev.max() <= 0.002 and (gaps.max() if len(gaps) else 0) <= 0.161)


def supfit(R, objs):
    sup = R["sup"]
    res, ok = {}, True
    for nm, o in objs.items():
        if o.kind == "truck":
            xm, ym = 0.5 * (R["x0"] + R["x1"]), 0.5 * (R["y0"] + R["y1"])
            u, v, w = o.unit(xm, ym, R["ztop"] - R["h"] / 2)
            rr = 0.525 + 0.30
            m = sup & (np.abs(u) <= rr) & (np.abs(w) <= rr) & (np.abs(v) <= C.BOSS_V1 + 0.30)
            n = int(m.sum())
        elif o.kind == "leg":
            mm = om(R, o)
            x0, x1 = min(R["x0"][mm].min(), R["x1"][mm].min()), max(R["x0"][mm].max(), R["x1"][mm].max())
            y0, y1 = min(R["y0"][mm].min(), R["y1"][mm].min()), max(R["y0"][mm].max(), R["y1"][mm].max())
            xm, ym = 0.5 * (R["x0"] + R["x1"]), 0.5 * (R["y0"] + R["y1"])
            n = int((sup & (xm >= x0 - 0.3) & (xm <= x1 + 0.3) & (ym >= y0 - 0.3) & (ym <= y1 + 0.3)).sum())
        else:
            continue
        res[nm] = n
        ok &= n == 0
    return ok, res


def sample_rows(R, idx, step=0.05):
    out_ = []
    for i in idx:
        L = math.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i])
        n = max(2, int(math.ceil(L / step)) + 1)
        s = np.linspace(0, 1, n)
        out_.append((i, R["x0"][i] + s * (R["x1"][i] - R["x0"][i]), R["y0"][i] + s * (R["y1"][i] - R["y0"][i])))
    return out_


def keel_profile(uf, aw, w_fill):
    """(u, w) profile of the FINAL-H H5 T1 hub keel (c31geo.hub_keels): boss circle r CUP_BOSS_R + 45 deg teardrop apex down +
    web uf +- KEEL_HU down to w_fill - KEEL_EMB."""
    r = C.CUP_BOSS_R
    circ = [(uf + r * math.sin(t), aw - r * math.cos(t)) for t in np.radians(np.linspace(45, 315, 55))]
    apex = (uf, aw - r * math.sqrt(2))
    td = Polygon([apex] + circ)
    hu = C.KEEL_HU
    wj = apex[1] + hu + 0.02
    web = sh.box(uf - hu, w_fill - C.KEEL_EMB, uf + hu, wj)
    return sh.union_all([td, web, Point(uf, aw).buffer(r, quad_segs=24)])


def void_meas(R, objs, r_cup=R_CUP, cup_fill_w=None, keel=True):
    res, ok = {}, True
    anyx = R["extr"]
    for nm, o in objs.items():
        if o.kind != "truck":
            continue
        ti = o.ti
        aw, uf = float(ti["axle_w"]), float(ti["axles_u"][0])
        hp = float(ti["h_p"])
        floor_u = C.CUP_FLOOR - hp
        if cup_fill_w is not None:
            floor_u = max(floor_u, cup_fill_w)
        x_lo, x_hi = o.ox + uf - TR - 6, o.ox + uf + TR + 1
        y_lo, y_hi = o.oy - YOUT - 0.5, o.oy + YOUT + 0.5
        xm, ym = 0.5 * (R["x0"] + R["x1"]), 0.5 * (R["y0"] + R["y1"])
        cand = np.flatnonzero(anyx & (xm > x_lo) & (xm < x_hi) & (ym > y_lo) & (ym < y_hi))
        hits_c, hits_k = [], []
        kp = keel_profile(uf, aw, floor_u).buffer(0.20) if keel else None      # FINAL-H H5 T1: the ruled keel, inset 0.20
        kv0, kv1 = YIN - 0.20, YOUT - C.HUB_D - C.CUP_WALL + C.KEEL_EMB + 0.20
        for i, xs, ys in sample_rows(R, cand):
            u, v, w = o.unit(xs, ys, np.full(len(xs), R["ztop"][i] - R["h"][i] / 2))
            r = np.hypot(u - uf, w - aw)
            inc = (r >= HUB_R + 0.20) & (r <= r_cup - 0.20) & (np.abs(v) >= YIN + 0.20) & (np.abs(v) <= V_CUP - 0.20) & \
                  (w >= floor_u + 0.20)
            if kp is not None and inc.any():
                inc &= ~(sh.contains_xy(kp, u, w) & (np.abs(v) >= kv0) & (np.abs(v) <= kv1))
            if inc.any():
                hits_c.append(int(i))
            if o.fam == "wing":
                ink = (np.abs(v) <= 0.10) & (u >= 2.10) & (u <= uf + TR) & (w >= float(ti["table_w"]) + 0.30)
                if ink.any():
                    hits_k.append(int(i))
        res[nm] = dict(cup_rows=len(hits_c), corridor_rows=len(hits_k),
                       ex=[f"{R['feats'][R['feat'][i]]} z{R['ztop'][i]}" for i in (hits_c + hits_k)[:3]])
        ok &= not hits_c and not hits_k
    return ok, res


def clip_meas(R, o):
    ti = o.ti
    m3 = om(R, o, TT_)
    if not m3.any():
        return dict(ok=False, zmax=0, front=0, aft=0)
    zmax = float(R["ztop"][m3].max())
    xs = np.r_[R["x0"][m3], R["x1"][m3]] - o.ox
    top = o.pz(float(ti["axle_w"]) + TR)
    uf, ua = float(ti["axles_u"][0]), float(ti["axles_u"][1])
    okk = zmax >= top - 0.20 and xs.max() >= uf + TR - 0.30 and xs.min() <= ua - TR + 0.30
    return dict(ok=bool(okk), zmax=r4(zmax), top=r4(top), front=r4(xs.max()), front_cad=r4(uf + TR), aft=r4(xs.min()),
                aft_cad=r4(ua - TR))


# ------------------------------------------------------------------ OLEO (FINAL-E F1, deposited)
def oleo_sections(R, o, step=0.08):
    li = o.li
    lo_r = float(li["oleo"][0]) / 2
    z_os, z_tr = float(li["z_os"]), float(li["z_trans"])
    m = om(R, o, TW_)
    ylo, yhi = o.oy - z_tr - 0.5, o.oy - z_os + 0.5
    ym0, ym1 = np.minimum(R["y0"], R["y1"]), np.maximum(R["y0"], R["y1"])
    m = m & (ym1 >= ylo) & (ym0 <= yhi)
    Us = []
    for zc in np.unique(R["zr"][m]):
        mm = m & (R["zr"] == zc)
        Us.append((float(zc), hcourse(R, zc), P.capsule_union(R, mm)))
    disk = Point(0.0, 0.64).buffer(lo_r + 0.004, quad_segs=96)
    secs = []
    for w in np.arange(z_os + 0.02, z_tr - 0.02 + 1e-9, step):
        y = o.oy - w
        ln = LineString([(o.ox - 3.0, y), (o.ox + 3.0, y)])
        rects = []
        for zc, h, U in Us:
            x = ln.intersection(U)
            for g in getattr(x, "geoms", [x]):
                if g.is_empty or g.length < 1e-6:
                    continue
                xa, _, xb, _ = g.bounds
                rects.append(sh.box(xa - o.ox, zc - h - o.oz, xb - o.ox, zc - o.oz))
        sec = sh.union_all(rects).intersection(disk) if rects else Polygon()
        secs.append((float(w), sec))
    return secs, lo_r


ZONE_W = 0.25                            # FINAL-H H7 (a): shoulder zone w z_os .. z_os + 0.25


def z_req(w, h_piv):
    """FINAL-H H7 (a): local service-moment floor in the shoulder zone, 3 x [1.9692 + 0.145864 (h_piv + w)] / 22.2."""
    return 3.0 * (1.9692 + 0.145864 * (h_piv + w)) / 22.2


def oleo_gate(R, o, h_piv=None):
    """Per station: in the zone Z >= Z_req(w); outside Z >= 0.710. Returns (summary, worst-outside section, lo_r, stations)."""
    secs, lo_r = oleo_sections(R, o)
    z_os = float(o.li["z_os"])
    st = []
    for w, s in secs:
        zz = zsec(s)
        zone = w <= z_os + ZONE_W + 1e-9
        req = z_req(w, h_piv) if (zone and h_piv is not None) else Z_MIN_FLOOR
        st.append(dict(w=r4(w), Z=r4(zz), zone=bool(zone), req=r4(req), ok=bool(zz >= req - 1e-9), sec=s))
    outz = [d for d in st if not d["zone"]]
    zon = [d for d in st if d["zone"]]
    wo = min(outz, key=lambda d: d["Z"])
    wz = min(zon, key=lambda d: d["Z"] - d["req"]) if zon else None
    zmin = min(d["Z"] for d in st)
    summ = dict(zmin=r4(zmin), out_min=wo["Z"], out_at=wo["w"], zone_min=(wz["Z"] if wz else None),
                zone_at=(wz["w"] if wz else None), zone_req=(wz["req"] if wz else None), n=len(st), n_zone=len(zon),
                ok=all(d["ok"] for d in st), sigma=r4(A11_M3 / wo["Z"]) if wo["Z"] > 0 else None, area=r4(wo["sec"].area),
                h_piv=h_piv)
    return summ, wo["sec"], lo_r, st


# ------------------------------------------------------------------ Z10-AX (FINAL-G G4)
def _caps(R, idx):
    return P.capsule_union(R, np.isin(np.arange(len(R["x0"])), idx)) if len(idx) else Polygon()


def ax_meas(R, o, step=0.02):
    """Per truck: roads in the footprint over the window courses; bite-backed samples; straight roads (turn > 30 deg splits);
    each road with unbacked samples is a bridge road: both ends within AX_LAND of previous-layer deposit (or support) or of
    same-layer anchored deposit printed earlier; span = longest contiguous unbacked stretch."""
    wb, zb, fps, cs = ax_window(R, o)
    courses = list(R["courses"])
    allm = R["model"]
    mo = om(R, o)
    rows_out, roads_all = [], []
    for zc in cs:
        ci = courses.index(zc)
        zp = courses[ci - 1]
        h = hcourse(R, zc)
        t = np.flatnonzero(mo & (R["zr"] == zc))
        if not len(t):
            continue
        xs = np.r_[R["x0"][t], R["x1"][t]]; ys = np.r_[R["y0"][t], R["y1"][t]]
        bx0, bx1, by0, by1 = xs.min() - 1, xs.max() + 1, ys.min() - 1, ys.max() + 1
        inb = (np.maximum(R["x0"], R["x1"]) >= bx0) & (np.minimum(R["x0"], R["x1"]) <= bx1) & \
              (np.maximum(R["y0"], R["y1"]) >= by0) & (np.minimum(R["y0"], R["y1"]) <= by1) & R["extr"]
        back = inb & (((R["zr"] == zp) & allm) | (R["sup"] & (R["zr"] < zc - 1e-4) & (R["zr"] >= zc - h - 0.21 - 1e-4)))
        fp = P.capsule_union(R, back)
        sh.prepare(fp)
        # chains (file order, same object, endpoint gap <= 0.01)
        chains, cur = [], [t[0]]
        for a, b in zip(t[:-1], t[1:]):
            if b == a + 1 and math.hypot(R["x0"][b] - R["x1"][a], R["y0"][b] - R["y1"][a]) <= 0.01:
                cur.append(b)
            else:
                chains.append(cur); cur = [b]
        chains.append(cur)
        # straight roads
        roads = []
        for ch in chains:
            rd = [ch[0]]
            for a, b in zip(ch[:-1], ch[1:]):
                da = np.array([R["x1"][a] - R["x0"][a], R["y1"][a] - R["y0"][a]])
                db = np.array([R["x1"][b] - R["x0"][b], R["y1"][b] - R["y0"][b]])
                cosv = float(da @ db / max(np.linalg.norm(da) * np.linalg.norm(db), 1e-12))
                if cosv < math.cos(math.radians(30.0)):
                    roads.append(rd); rd = [b]
                else:
                    rd.append(b)
            roads.append(rd)
        anchored = []          # capsules of same-layer anchored deposit printed earlier
        anch_u = Polygon()
        for rd in roads:
            pts = [np.array([R["x0"][rd[0]], R["y0"][rd[0]]])]
            ws = []
            for i in rd:
                L = math.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i])
                n = max(2, int(math.ceil(L / step)) + 1)
                s = np.linspace(0, 1, n)[1:]
                pts.append(np.column_stack([R["x0"][i] + s * (R["x1"][i] - R["x0"][i]), R["y0"][i] + s * (R["y1"][i] - R["y0"][i])]))
                wi = R["w"][i]
                ws.append(np.full(n - 1, min(max(wi if np.isfinite(wi) else .42, .05), 1.2)))
            Pp = np.vstack([pts[0][None, :]] + pts[1:])
            Wd = np.r_[ws[0][:1], np.concatenate(ws)]
            u, v, _ = o.unit(Pp[:, 0], Pp[:, 1], np.full(len(Pp), zc - h / 2))
            infp = in_fps(u, v, fps)
            if fp.is_empty:
                ok = np.zeros(len(Pp), bool)
            else:
                dd = sh.distance(fp, sh.points(Pp))
                ok = dd <= Wd / 2 - P.BITE + 1e-9
            seg = np.r_[0, np.cumsum(np.hypot(*np.diff(Pp, axis=0).T))]
            caps = sh.union_all([LineString([(R["x0"][i], R["y0"][i]), (R["x1"][i], R["y1"][i])]).buffer(
                max(float(R["w"][i]) if np.isfinite(R["w"][i]) else .42, .05) / 2, quad_segs=6) for i in rd])
            if ok.all():
                anchored.append(caps); anch_u = sh.union_all([anch_u, caps])
                if infp.any():
                    roads_all.append(dict(z=zc, n=len(rd), bridge=False, L=r4(seg[-1])))
                continue
            bad = ~ok
            idx = np.flatnonzero(np.diff(np.r_[0, bad.astype(int), 0]))
            spans = [seg[min(s1, len(Pp) - 1)] - seg[max(s0 - 1, 0)] for s0, s1 in zip(idx[::2], idx[1::2])]
            span = max(spans)

            def land(k):
                if ok[k]:
                    return True, 0.0
                p = Point(*Pp[k])
                d1 = fp.distance(p) if not fp.is_empty else 9.9
                d2 = anch_u.distance(p) if not anch_u.is_empty else 9.9
                return min(d1, d2) <= AX_LAND + 1e-9, min(d1, d2)
            l0, d0 = land(0)
            l1, d1 = land(len(Pp) - 1)
            anch = l0 and l1 and span <= AX_SPAN
            if anch:
                anchored.append(caps); anch_u = sh.union_all([anch_u, caps])
            if infp.any():
                uu = u[bad]; vv = v[bad]
                roads_all.append(dict(z=zc, n=len(rd), bridge=True, span=r4(span), bridged=r4(sum(spans)), L=r4(seg[-1]),
                                      free=not (l0 and l1), land=[r4(d0), r4(d1)],
                                      ends=[[float(Pp[0][0]), float(Pp[0][1])], [float(Pp[-1][0]), float(Pp[-1][1])]],
                                      vabs=[r4(float(np.abs(v).min())), r4(float(np.abs(v).max()))],
                                      u=[r4(uu.min()), r4(uu.max())], v=[r4(vv.min()), r4(vv.max())],
                                      feat=R["feats"][R["feat"][rd[0]]], tool=int(R["tool"][rd[0]])))
        rows_out.append(dict(z=zc, roads=len([r for r in roads_all if r["z"] == zc])))
    br = [r for r in roads_all if r["bridge"]]
    free = [r for r in br if r["free"]]
    span = max([r["span"] for r in br], default=0.0)
    return dict(w_b=r4(wb), z_b=r4(zb), courses=cs, roads=len(roads_all), bridge_roads=len(br),
                bridged=r4(sum(r["bridged"] for r in br)), max_span=r4(span), free=len(free),
                ok=not free and span <= AX_SPAN, free_ex=[{k: v for k, v in r.items() if k != "ends"} for r in free[:4]],
                free_all=free, long_ex=[{k: v for k, v in r.items() if k != "ends"} for r in sorted(br, key=lambda r: -r["span"])[:2]],
                bridges=br)


def ax_line(nm, d):
    return (f"{nm}: window w {d['w_b']}..+{AX_H} (z {d['courses']}), roads {d['roads']}, bridge roads {d['bridge_roads']}, "
            f"bridged {d['bridged']}, max span {d['max_span']} (<= {AX_SPAN}), free-ended {d['free']}"
            + (f" e.g. {json.dumps(d['free_ex'][:2])}" if d["free"] else ""))


# ------------------------------------------------------------------ FINAL-H1 helpers
def end_backing(R, ends, zc, rad):
    """FINAL-H1 H1-2 / H1-1 mechanism: rows of the previous course (all objects, extruded) and all support rows below zc whose
    segment lies within `rad` of an end point. Returns (drop mask, per-end row counts)."""
    courses = list(R["courses"])
    zp = courses[courses.index(round(zc, 4)) - 1]
    ax_, ay_ = R["x0"], R["y0"]
    bx_, by_ = R["x1"] - R["x0"], R["y1"] - R["y0"]
    ll = np.maximum(bx_ * bx_ + by_ * by_, 1e-12)
    cand = ((R["zr"] == zp) & R["extr"]) | (R["sup"] & (R["zr"] < zc - 1e-4))
    near, per = np.zeros(len(R["x0"]), bool), []
    for e in ends:
        tt = np.clip(((e[0] - ax_) * bx_ + (e[1] - ay_) * by_) / ll, 0, 1)
        ne = np.hypot(ax_ + tt * bx_ - e[0], ay_ + tt * by_ - e[1]) < rad
        per.append(int((ne & cand).sum()))
        near |= ne
    return near & cand, per


T3_GAP = 0.05
FORGED_R = 1.50                 # FINAL-H1 H1-2
WSTUB_R = 1.50                  # FINAL-H1 H1-1
WAIST = float(opt("waist", "0.70"))   # FINAL-H1 H1-7 (fallback 0.80)
NSIG = {}


def sup_sig(R, o):
    m = np.flatnonzero(R["sup"] & np.isin(R["obj"], o.oids))
    return frozenset((float(R["zr"][i]), round(float(R["x0"][i]) - o.ox, 3), round(float(R["y0"][i]) - o.oy, 3),
                      round(float(R["x1"][i]) - o.ox, 3), round(float(R["y1"][i]) - o.oy, 3)) for i in m)


def t3gap_meas(R, o):
    """FINAL-H1 H1-6 T3-GAP: per layer on the nose, min distance between any support road bead edge and any tyre (black) road bead
    edge (= support centre line to the tyre capsule union - w_s/2). Support rows = support features labelled with the nose object
    (bbox +-2 fallback if the slicer labels none)."""
    mt = om(R, o, TT_)
    ms = R["sup"] & np.isin(R["obj"], o.oids)
    how = "object label"
    if not ms.any():
        xs = np.r_[R["x0"][om(R, o)], R["x1"][om(R, o)]]; ys = np.r_[R["y0"][om(R, o)], R["y1"][om(R, o)]]
        xm, ym = 0.5 * (R["x0"] + R["x1"]), 0.5 * (R["y0"] + R["y1"])
        ms = R["sup"] & (xm > xs.min() - 2) & (xm < xs.max() + 2) & (ym > ys.min() - 2) & (ym < ys.max() + 2)
        how = "bbox +-2"
    best, nl = None, 0
    for zc in np.unique(R["zr"][ms]):
        t = np.flatnonzero(mt & (R["zr"] == zc))
        si = np.flatnonzero(ms & (R["zr"] == zc))
        if not len(t) or not len(si):
            continue
        nl += 1
        fp = P.capsule_union(R, np.isin(np.arange(len(R["x0"])), t))
        lines = [LineString(((R["x0"][i], R["y0"][i]), (R["x1"][i], R["y1"][i]))) if
                 math.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i]) > 1e-6 else Point(R["x0"][i], R["y0"][i]) for i in si]
        d = sh.distance(fp, np.array(lines, dtype=object))
        ws = np.array([min(max(float(R["w"][i]) if np.isfinite(R["w"][i]) else .42, .05), 1.2) for i in si])
        g = d - ws / 2
        k = int(np.argmin(g))
        if best is None or g[k] < best["gap"]:
            i = si[k]
            u, v, w = o.unit(np.array([0.5 * (R["x0"][i] + R["x1"][i])]), np.array([0.5 * (R["y0"][i] + R["y1"][i])]),
                             np.array([zc - 0.08]))
            best = dict(gap=r4(float(g[k])), z=float(zc), feat=R["feats"][R["feat"][i]], u=r4(float(u[0])), v=r4(float(v[0])),
                        w=r4(float(w[0])), w_sup=r4(float(ws[k])))
    best = best or dict(gap=9.9)
    best.update(layers=nl, rows_sup=int(ms.sum()), how=how, ok=bool(best["gap"] >= T3_GAP - 1e-9))
    return best


def t3_line(d):
    return (f"min support-to-tyre bead gap {d['gap']} (>= {T3_GAP}) at z {d.get('z')} {d.get('feat')} nose u {d.get('u')} v {d.get('v')} "
            f"w {d.get('w')} (support bead {d.get('w_sup')}); {d['layers']} shared layers, {d['rows_sup']} support rows ({d['how']})")


# ------------------------------------------------------------------ runners
EYE_BORE = (1.23, 1.26)
DSIG, DFREE = {}, {}


def load_cads(prj, plate, objs, R=None, tag=""):
    """Cad per object name; the bed-frame CAD bbox is checked against the deposit bbox (x, y within 0.6)."""
    parts = cad_parts(prj, plate)
    cads, dev = {}, {}
    for k in objs:
        if k not in parts or not parts[k]:
            continue
        V = np.vstack([v for v, _ in parts[k]])
        cads[k] = Cad(parts[k])
        cads[k].bbox = (V.min(0), V.max(0))
        if R is not None:
            m = R["model"] & np.isin(R["obj"], objs[k].oids if hasattr(objs[k], "oids") else objs[k])
            if m.any():
                xs, ys = np.r_[R["x0"][m], R["x1"][m]], np.r_[R["y0"][m], R["y1"][m]]
                dev[k] = r4(max(abs(xs.min() - V[:, 0].min()), abs(xs.max() - V[:, 0].max()), abs(ys.min() - V[:, 1].min()),
                                abs(ys.max() - V[:, 1].max())))
    if R is not None:
        ok = bool(dev) and max(dev.values()) <= 0.6
        info(f"CAD-REG {tag} plate {plate}: 3MF normal-part bbox vs deposit bbox (x, y) max |d| <= 0.6", f"{ok}: {dev}")
        assert ok, (tag, dev)
    return cads


def road_sig(R, o, nd=2):
    """Unit-frame road signature of an object: {(z, tool, u0, v0, u1, v1)} rounded to 0.01."""
    m = om(R, o)
    u0, v0, _ = o.unit(R["x0"][m], R["y0"][m], R["ztop"][m])
    u1, v1, _ = o.unit(R["x1"][m], R["y1"][m], R["ztop"][m])
    return set(zip(np.round(R["ztop"][m], 3), R["tool"][m].astype(int), np.round(u0, nd), np.round(v0, nd), np.round(u1, nd),
                   np.round(v1, nd)))


def free_key(o, r):
    u, v, w = run_unit(o, r)
    return (round(float(r["z"]), 3), float(u[0]), float(v[0]))


def new_free(o, runs, base):
    """Free-ended runs (white or tyre) not present in the base (same z, start u/v within 0.05)."""
    out_ = []
    for r in runs:
        if r["anchored_both"]:
            continue
        k = free_key(o, r)
        if not any(abs(k[0] - b[0]) < 1e-3 and abs(k[1] - b[1]) <= 0.05 and abs(k[2] - b[2]) <= 0.05 for b in base):
            out_.append(r)
    return out_


def gcode_sha(prj, plate):
    with zipfile.ZipFile(prj) as z:
        return hashlib.sha256(z.read(f"Metadata/plate_{plate}.gcode")).hexdigest()


def run_design(ddir, tag="design"):
    inf = json.loads((ddir / "p5_info.json").read_text())
    prj = Path(inf["project"])
    if not prj.exists():
        prj = ddir / Path(inf["project"]).name
    R, objs = load(prj, 1, inf["objects"])
    trucks = {k: o for k, o in objs.items() if o.kind == "truck"}
    legs = {k: o for k, o in objs.items() if o.kind == "leg"}
    tn = {k: o for k, o in objs.items() if o.kind in ("truck", "nose")}
    rc_ = inf.get("recipe") or {}
    cup_fill = rc_.get("cup_fill_w", (rc_.get("final_h") or {}).get("cup_fill_w", C.CUP_FILL_W_SHIP))
    out(f"== {tag}: {prj} plate 1, {len(R['x0'])} rows, {len(R['courses'])} model courses; cup fill w {cup_fill}")
    cads = load_cads(prj, 1, objs, R, tag)
    DSIG.update({k: road_sig(R, o) for k, o in objs.items()})
    D = RES.setdefault(tag, {})
    # HASH
    sha_p = hashlib.sha256(prj.read_bytes()).hexdigest()
    sha_g = gcode_sha(prj, 1)
    okh = sha_p == inf["sha256"] and sha_g == inf["costs"]["1"]["sha256"]
    gate(f"BEAD-HASH {tag} shipped bytes", okh, f"project {sha_p[:12]} (info {inf['sha256'][:12]}), plate gcode {sha_g[:12]} "
         f"(costs {inf['costs']['1']['sha256'][:12]})")
    D["sha"] = dict(project=sha_p, gcode=sha_g)
    # ZSCHED
    zs = zsched(R["courses"])
    gate(f"BEAD-ZSCHED {tag} model courses 0.20 + k 0.16", zs["ok"], json.dumps(zs))
    # FIRST
    zf, okf, rf = first_meas(R, objs)
    gate(f"BEAD-FIRST {tag} first course z {zf}: trucks/nose tyre-only, legs white", okf,
         "; ".join(f"{k}: tools {v['tools']} rows {v['rows']} area {v['area']}" for k, v in rf.items()))
    # COLOUR
    cl = {k: colour_meas(R, o) for k, o in tn.items()}
    okc = all(v["r_white"] >= COL_MIN and v["r_tyre"] >= COL_MIN for v in cl.values())
    gate(f"Z10-COLOUR {tag} deposited / CAD >= {COL_MIN} per colour", okc,
         "; ".join(f"{k}: white {v['r_white']} tyre {v['r_tyre']}" for k, v in cl.items()))
    # SUPFIT
    oks, rs = supfit(R, objs)
    gate(f"BEAD-SUPFIT {tag} no support within 0.30 of the pivot fit / on legs", oks, json.dumps(rs))
    # VOID
    okv, rv = void_meas(R, objs, cup_fill_w=cup_fill)
    gate(f"BEAD-VOID {tag} cups (ruled hub keel + 0.20 subtracted, FINAL-H H5 T1) + wing corridor open (inset 0.20)", okv,
         json.dumps(rv))
    # CLIP
    rc = {k: clip_meas(R, o) for k, o in trucks.items()}
    gate(f"BEAD-CLIP {tag} tyre deposit reaches CAD top / fore / aft (0.20 / 0.30)", all(v["ok"] for v in rc.values()),
         "; ".join(f"{k}: zmax {v['zmax']} (top {v['top']}) fore {v['front']} ({v['front_cad']}) aft {v['aft']} ({v['aft_cad']})"
                   for k, v in rc.items()))
    # TIPS (scoped) / BRIDGE / INTGAP
    runs = runs_tools(R, list(objs.values()))
    ok_t, ok_b, rt = tips_gate(R, objs, runs, tag, cads=cads)
    tips_lines(tag, ok_t, ok_b, rt)
    DFREE.update({k: [free_key(objs[k], r) for r in d["intgap_runs"]] for k, d in rt.items()})
    for k, o in objs.items():
        DFREE.setdefault(k, [])
        DFREE[k] += [free_key(o, r) for t_ in (TW_, TT_) for r in runs.get(t_, []) if r["obj"] in o.oids and not r["anchored_both"]]
    yg = {k: intgap_meas(R, objs[k], d["intgap_runs"], cads.get(k)) for k, d in rt.items()}
    okg = all(x["ok"] for v in yg.values() for x in v)
    gate(f"BEAD-INTGAP {tag} previous-course gap under free parts over CAD-solid <= {INTGAP_W} wide x <= {INTGAP_L} long "
         f"(FINAL-H H5 T2)", okg, " | ".join(intgap_line(k, v) for k, v in yg.items() if v) or "no free part over CAD-solid")
    D["tips"] = {k: {kk: vv for kk, vv in d.items() if kk != "intgap_runs"} for k, d in rt.items()}
    D["intgap"] = {k: [{kk: vv for kk, vv in x.items() if kk != "cxy"} for x in v] for k, v in yg.items()}
    # EYE
    ye = {}
    for k, o in legs.items():
        ye[k] = eye_meas(R, o)
    oke = all(min(r["wall"] for r in v) >= EYE_WALL and min(r["roads"] for r in v) >= EYE_ROADS and
              EYE_BORE[0] <= min(r["bore"] for r in v) and max(r["bore"] for r in v) <= EYE_BORE[1] for v in ye.values())
    gate(f"Z10-EYE {tag} lug courses wall >= {EYE_WALL} of >= {EYE_ROADS} roads, bore {EYE_BORE[0]}-{EYE_BORE[1]}", oke,
         "; ".join(f"{k}: {len(v)} courses wall min {min(r['wall'] for r in v)} roads min {min(r['roads'] for r in v)} "
                   f"bore {min(r['bore'] for r in v)}-{max(r['bore'] for r in v)}" for k, v in ye.items()))
    D["eye"] = ye
    # CUP
    yc = {k: cup_meas(R, o) for k, o in trucks.items()}
    okcup = all(min(r["chord"] for r in v) >= CUP_CHORD and min(r["roads"] for r in v) >= CUP_ROADS for v in yc.values())
    gate(f"Z10-CUP {tag} 0.88 cup section: chord >= {CUP_CHORD}, >= {CUP_ROADS} roads", okcup,
         "; ".join(f"{k}: {len(v)} probes chord min {min(r['chord'] for r in v)} roads min {min(r['roads'] for r in v)}"
                   for k, v in yc.items()))
    # RAIL
    yr = {k: rail_meas(R, o) for k, o in trucks.items()}
    okr, rr_ = rail_eval(yr, objs)
    gate(f"Z10-RAIL {tag} (FINAL-H H6) deposited chord >= {RAIL_CHORD} at every probe; >= {RAIL_ROADS} white roads at probes "
         f"outside the axle circles (min |u - u_axle| > AR + 0.21 = {r4(RAIL_OUT)})", okr, rail_line(rr_))
    # OLEO (FINAL-H H7: shoulder zone Z_req(w) with h_piv measured, 0.710 elsewhere)
    hpiv = {}
    for k, o in legs.items():
        tk = "truck_" + k.split("leg_", 1)[1]
        hpiv[k] = r4(-float(objs[tk].ti["table_w"])) if tk in objs else None
    yo = {}
    for k, o in legs.items():
        d, smin, lo_r, st = oleo_gate(R, o, hpiv[k])
        yo[k] = (d, smin, lo_r, st)
    oko = all(v[0]["ok"] for v in yo.values())
    gate(f"FINAL-E/H7 OLEO {tag} deposited lower-oleo Z: zone w z_os..z_os+{ZONE_W} >= Z_req(w) "
         f"= 3[1.9692 + 0.145864 (h_piv + w)]/22.2, elsewhere >= {Z_MIN_FLOOR} mm3 (36 dirs)", oko,
         "; ".join(f"{k}: h_piv {v[0]['h_piv']} | zone ({v[0]['n_zone']} st) Z min {v[0]['zone_min']} @w {v[0]['zone_at']} "
                   f"req {v[0]['zone_req']} | outside Z_min {v[0]['out_min']} @w {v[0]['out_at']} sigma(3x) {v[0]['sigma']} MPa "
                   f"({v[0]['n']} stations)" for k, v in yo.items()))
    for k, v in yo.items():
        info(f"OLEO {k} per-station Z (w: Z / req)", " ".join(f"{d['w']}:{d['Z']}/{d['req']}{'' if d['ok'] else '!'}"
                                                             for d in v[3]))
    zr5, zr6 = z_req(3.28 + 0.12, 5.0), z_req(3.28 + 0.12, 6.0)
    info("OLEO H7 h_piv note", f"measured h_piv (pivot above the table, table pose) = -truck table_w: {hpiv}; Z_req at w 3.40 "
         f"= {r4(z_req(3.40, min(x for x in hpiv.values() if x)))}..{r4(z_req(3.40, max(x for x in hpiv.values() if x)))}; "
         f"the lead's assumed h_piv 5.0-6.0 gives {r4(zr5)}-{r4(zr6)}; leg w is measured from the eye centre "
         f"(eye_centre_w {[float(o.li.get('eye_centre_w', 0)) for o in legs.values()]}), i.e. about from the pivot")
    # Z10-AX
    ya = {k: ax_meas(R, o) for k, o in trucks.items()}
    AXSIG.update({k: ax_sig(R, o) for k, o in trucks.items()})
    AXFREE.update({k: v["free_all"] for k, v in ya.items()})
    gate(f"Z10-AX {tag} axle/stub/floor anchoring (FINAL-G G4)", all(v["ok"] for v in ya.values()),
         " | ".join(ax_line(k, v) for k, v in ya.items()))
    # T3-GAP (FINAL-H1 H1-6)
    on_ = next(o for o in objs.values() if o.kind == "nose")
    t3 = t3gap_meas(R, on_)
    gate(f"T3-GAP {tag} nose support-to-tyre bead gap (FINAL-H1 H1-6)", t3["ok"], t3_line(t3))
    NSIG.update(sup=sup_sig(R, on_), road=road_sig(R, on_))
    D.update(colour=cl, first=rf, zsched=zs, supfit=rs, void=rv, clip=rc, cup=yc, rail=yr, ax=ya,
             oleo={k: v[0] for k, v in yo.items()}, t3gap=t3)
    # ---------------- synthetic controls on the design bytes
    control(f"BEAD-HASH stale hash (run9 project vs {tag} info)", STALE_SHA == inf["sha256"], f"run9 {STALE_SHA[:12]}")
    Rz = dict(R)
    cz = np.where(R["courses"] > 1.0, R["courses"] + 0.08, R["courses"])
    zs2 = zsched(cz)
    control("BEAD-ZSCHED shifted Z (+0.08 above z 1.0)", zs2["ok"], json.dumps(zs2))
    # injected support row at the L body pivot
    ob = objs["truck_Gear_L_Body"]
    zp = ob.pz(0.0) + 0.08
    zc = float(R["courses"][np.argmin(np.abs(R["courses"] - zp))])
    Rs = add_rows(R, [dict(x0=ob.ox - 0.3, y0=ob.oy + 1.2, x1=ob.ox + 0.3, y1=ob.oy + 1.2, ztop=zc, h=0.16, w=0.42, E=0.02,
                           feat=feat_id(R, "Support"), obj=ob.oids[0], tool=TW_)])
    control("BEAD-SUPFIT injected support road at the L body pivot", supfit(Rs, objs)[0], json.dumps(supfit(Rs, objs)[1]))
    # injected roads in a cup and in the wing corridor
    ow = objs["truck_Gear_L_Wing"]
    uf, aw = float(ow.ti["axles_u"][0]), float(ow.ti["axle_w"])
    zc = float(R["courses"][np.argmin(np.abs(R["courses"] - ow.pz(aw + 2.1)))])
    Rv = add_rows(R, [dict(x0=ow.ox + uf - 0.3, y0=ow.oy + 3.0, x1=ow.ox + uf + 0.3, y1=ow.oy + 3.0, ztop=zc, h=0.16, w=0.42,
                           E=0.02, feat=feat_id(R, "Sparse infill"), obj=ow.oids[0], tool=TT_)])
    control("BEAD-VOID injected tyre road inside the L wing front cup", void_meas(Rv, objs, cup_fill_w=cup_fill)[0], "")
    zc = float(R["courses"][np.argmin(np.abs(R["courses"] - ow.pz(aw)))])
    Rk = add_rows(R, [dict(x0=ow.ox + 3.0, y0=ow.oy - 0.05, x1=ow.ox + 4.0, y1=ow.oy + 0.05, ztop=zc, h=0.16, w=0.42, E=0.02,
                           feat=feat_id(R, "Sparse infill"), obj=ow.oids[0], tool=TW_)])
    control("BEAD-VOID injected white road in the L wing corridor (filled corridor)", void_meas(Rk, objs, cup_fill_w=cup_fill)[0], "")
    # clipped tyre: tyre roads above z 6.0 deleted on the L wing truck
    Rcl = sub(R, ~(np.isin(R["obj"], ow.oids) & (R["tool"] == TT_) & (R["ztop"] > 6.0)))
    v = clip_meas(Rcl, ow)
    control("BEAD-CLIP clipped tyre (L wing tyre roads above z 6.0 deleted)", v["ok"], json.dumps(v))
    # mono-like wrong tool: L body tyre roads relabelled white
    Rt = dict(R)
    Rt["tool"] = np.where(np.isin(R["obj"], ob.oids) & (R["tool"] == TT_), TW_, R["tool"])
    v = colour_meas(Rt, ob)
    control("Z10-COLOUR wrong tool (L body tyre roads on the white tool)", v["r_tyre"] >= COL_MIN and v["r_white"] >= COL_MIN,
            json.dumps(v))
    # EYE: inner wall roads deleted around the bore on one lug course of the L wing leg
    ol = objs["leg_Gear_L_Wing"]
    zc = ye["leg_Gear_L_Wing"][2]["z"]
    ec = eye_meas(R, ol, drop_inner=zc)
    okc_ = min(r["wall"] for r in ec) >= EYE_WALL and min(r["roads"] for r in ec) >= EYE_ROADS
    control(f"Z10-EYE bore-side wall loop removed at z {zc} (L wing leg)", okc_,
            f"wall min {min(r['wall'] for r in ec)} roads min {min(r['roads'] for r in ec)}")
    # OLEO deposited-section controls on each leg's worst OUTSIDE-zone station (floor 0.710)
    for k, (d, smin, lo_r, st) in yo.items():
        for nm, cut in (("+v 0.20 flat", sh.box(-9, -9, 9, 0.64 + lo_r - 0.20)),
                        ("+u 0.20 flat", sh.box(-9, -9, lo_r - 0.20, 9)),
                        ("-0.60 waist", Point(0.0, 0.64).buffer(lo_r - 0.30, quad_segs=96))):
            z_ = zsec(smin.intersection(cut))
            control(f"FINAL-E OLEO {k} deposited {nm} at the worst outside-zone station w {d['out_at']}", z_ >= Z_MIN_FLOOR,
                    f"Z_min {r4(z_)} (design {d['out_min']})")
        break                     # one leg carries the section controls (the section code is shared)
    # FINAL-H1 H1-7 control: waist -0.70 (fallback -0.80) centred at z_os + 0.12 (zone stations within +-0.12), against Z_req(w),
    # every leg; clear-margin rule: it must FAIL by >= 5 % below Z_req at >= 1 station (otherwise the control is BAD)
    for k, (d, smin, lo_r, st) in yo.items():
        z_os = float(legs[k].li["z_os"])
        wc = z_os + 0.12
        cut = Point(0.0, 0.64).buffer(lo_r - WAIST / 2, quad_segs=96)
        rows_, rat = [], []
        okw = True
        for x in st:
            if x["zone"] and abs(x["w"] - wc) <= 0.12 + 1e-9:
                z_ = zsec(x["sec"].intersection(cut))
                rat.append(z_ / x["req"])
                rows_.append(f"w {x['w']}: Z {r4(z_)} vs req {x['req']} ({r4(100 * (z_ / x['req'] - 1))}%; design {x['Z']})")
                okw &= z_ >= x["req"] - 1e-9
        clear = bool(rat) and min(rat) <= 0.95 + 1e-9
        control(f"FINAL-H1 H1-7 OLEO {k} shoulder waist -{WAIST:.2f} centred at w {r4(wc)} (h_piv {hpiv[k]}; must fail by >= 5 %)",
                (okw or not clear) and bool(rows_),
                f"worst {r4(100 * (min(rat) - 1)) if rat else None}% vs Z_req (clear margin {'MET' if clear else 'NOT MET'}): "
                + ("; ".join(rows_) or "no zone station"))
    # BEAD-INTGAP control (FINAL-H H5 T2): a 0.60 run of the previous-course infill under T2 deleted (L body)
    ob_ = objs["truck_Gear_L_Body"]
    t2 = [x for x in yg.get("truck_Gear_L_Body", [])]
    if t2:
        x = max(t2, key=lambda x: x["width"])
        zc, zp, cxy = x["z"], x["zp"], x["cxy"]
    else:                          # T2 healed: the run35p5 location (u -5.065, v 0.20, course z 3.40 / prev 3.24)
        cs_ = list(np.unique(R["zr"][om(R, ob_)]))
        zc = min(cs_, key=lambda z: abs(z - 3.40))
        zp = cs_[cs_.index(zc) - 1]
        cxy = (ob_.ox - 5.065, ob_.oy + 0.20)
    inf_ids = [i for i, f in enumerate(R["feats"]) if "infill" in f.lower()]
    pm = R["extr"] & (R["zr"] == zp) & np.isin(R["feat"], inf_ids)
    pi = np.flatnonzero(pm)
    dd = np.hypot(0.5 * (R["x0"][pi] + R["x1"][pi]) - cxy[0], 0.5 * (R["y0"][pi] + R["y1"][pi]) - cxy[1])
    i0 = pi[int(np.argmin(dd))]
    a_, b_ = np.array([R["x0"][i0], R["y0"][i0]]), np.array([R["x1"][i0], R["y1"][i0]])
    ab = b_ - a_
    tt = float(np.clip(np.dot(np.array(cxy) - a_, ab) / max(np.dot(ab, ab), 1e-12), 0, 1))
    pc = tuple(a_ + tt * ab)
    Rg, ncut = cut_disc(R, pm, pc, 0.30)
    rg = runs_tools(Rg, [ob_])
    _, _, rtg = tips_gate(Rg, {"truck_Gear_L_Body": ob_}, rg, "intgap-ctl", cads=cads)
    gg = intgap_meas(Rg, ob_, rtg["truck_Gear_L_Body"]["intgap_runs"], cads.get("truck_Gear_L_Body"))
    gg = [g for g in gg if abs(g["z"] - zc) < 1e-3] or gg
    okc_ = bool(gg) and all(g["ok"] for g in gg)
    control(f"BEAD-INTGAP previous-course infill (z {zp}) deleted over a 0.60 run under T2 (L body, {ncut} roads clipped at "
            f"({r4(pc[0] - ob_.ox)}, {r4(pc[1] - ob_.oy)}) unit u,v)", okc_, intgap_line("L body", gg))
    # BRIDGE synthetics (FINAL-H H2)
    for nm_, rows_ in zip(("B-c1 6.50 anchored bridge", "B-c2 4.00 bridge, end bite 0.01"), bridge_synth(R, ow)):
        Rb = add_rows(R, rows_)
        mb = Rb["model"] & np.isin(Rb["obj"], ow.oids) & (Rb["tool"] == TW_) & (Rb["feat"] == feat_id(R, "Bridge"))
        rb = {TW_: [r for r in P.unbacked_runs(Rb, mb) if abs(r["xy"][0] - rows_[-1]["x0"]) < 10], TT_: []}
        _, okb_, rtb = tips_gate(Rb, {"truck_Gear_L_Wing": ow}, rb, nm_, frames=False)
        d_ = rtb["truck_Gear_L_Wing"]
        control(f"Z10-BRIDGE synthetic {nm_} (L wing, white 'Bridge')", okb_,
                f"anchored {d_['anchored']} span max {d_['span_max']}, free-ended Bridge roads {d_['bridge_free']} "
                f"{d_['bridge_free_ex']}")
    # FORGED bridge: longest anchored bridge run, its previous-course backing within 0.6 of both ends removed
    best = None
    for nm, o in trucks.items():
        for t_ in (TW_, TT_):
            for r in runs[t_]:
                if r["obj"] in o.oids and r["anchored_both"] and (best is None or r["run"] > best[1]["run"]):
                    best = (o, r)
    if best:
        o, r = best
        zc = r["z"]
        ci = list(R["courses"]).index(round(zc, 4))
        zp = R["courses"][ci - 1]
        p = np.array(r["pts"], float)
        ends = [p[0], p[-1]]
        mid = 0.5 * np.c_[R["x0"] + R["x1"], R["y0"] + R["y1"]]
        near = np.zeros(len(R["x0"]), bool)
        ax_, ay_ = R["x0"], R["y0"]
        bx_, by_ = R["x1"] - R["x0"], R["y1"] - R["y0"]
        ll = np.maximum(bx_ * bx_ + by_ * by_, 1e-12)
        fres = {}
        for rad in (0.80, FORGED_R):   # FINAL-H1 H1-2: radius 1.50 (0.80 = the validity reference)
            drop, per = end_backing(R, ends, zc, rad)
            Rf = sub(R, ~drop)
            tm = Rf["model"] & np.isin(Rf["obj"], o.oids) & (Rf["zr"] == round(zc, 4))
            rr = P.unbacked_runs(Rf, tm)
            fr = [x for x in rr if not x["anchored_both"]]
            sp = max([x["run"] for x in rr if x["anchored_both"]], default=0.0)
            fres[rad] = dict(n=int(drop.sum()), per=per, free=len(fr), frmax=r4(max([x["run"] for x in fr], default=0)), sp=r4(sp),
                             ok=not fr and sp <= SPAN_MAX)
        a, b = fres[0.80], fres[FORGED_R]
        val = all(pb > pa for pa, pb in zip(a["per"], b["per"])) and b["free"] >= 1
        u0, v0, w0 = o.unit(np.array([p[0][0], p[-1][0]]), np.array([p[0][1], p[-1][1]]), np.array([zc - 0.08] * 2))
        msg = (f"r {FORGED_R}: {b['n']} rows dropped (per end {b['per']}) -> {b['free']} non-anchored runs (max {b['frmax']}), "
               f"anchored span max {b['sp']} || validity: r 0.80 drops {a['n']} (per end {a['per']}) -> free {a['free']}, span "
               f"{a['sp']}; >= 1 more backing row at each end AND the run becomes free -> {'VALID' if val else 'INVALID'}; "
               f"ends u {[r4(x) for x in u0]} v {[r4(x) for x in v0]} w {[r4(x) for x in w0]}")
        if val:
            control(f"BEAD-FORGED bridge {o.name} z {zc} run {r['run']}, end backing removed within {FORGED_R} (FINAL-H1 H1-2)",
                    b["ok"], msg)
        else:
            out(f"CONTROL-INVALID BEAD-FORGED r {FORGED_R} {o.name} z {zc}: {msg}")
    # AX-WSTUB (FINAL-H1 H1-1): each wing truck, longest z 1.8 stub road, end backing removed within 1.50 (validity r 0.50)
    for nm, o in trucks.items():
        if o.fam != "wing":
            continue
        st_ = [x for x in ya[nm]["bridges"] if abs(x["z"] - 1.8) < 1e-3 and x["vabs"][1] >= C.COR_HW - 0.05
               and x["vabs"][0] <= C.YIN + 0.05]
        if not st_:
            out(f"CONTROL-INVALID AX-WSTUB {nm}: no z 1.8 stub bridge road in the AX window "
                f"({[(x['z'], x['vabs'], x['span']) for x in ya[nm]['bridges']][:6]})")
            continue
        x = max(st_, key=lambda x: (x["span"], x["L"]))
        xr = {}
        for rad in (0.50, WSTUB_R):
            drop, per = end_backing(R, x["ends"], 1.8, rad)
            dx = ax_meas(sub(R, ~drop), o)
            xr[rad] = dict(n=int(drop.sum()), per=per, d=dx)
        a, b = xr[0.50], xr[WSTUB_R]
        val = a["d"]["ok"] and b["n"] > a["n"]
        msg = (f"road z 1.8 {x['feat']} u {x['u']} v {x['v']} span {x['span']} land {x['land']} | r {WSTUB_R}: {b['n']} rows dropped "
               f"(per end {b['per']}) -> {ax_line(nm, b['d'])} || validity r 0.50: {a['n']} dropped (per end {a['per']}) -> free "
               f"{a['d']['free']} span {a['d']['max_span']} ({'PASS' if a['d']['ok'] else 'FAIL'}); "
               f"{'VALID' if val else 'INVALID'}")
        if val:
            control(f"AX-WSTUB {nm} stub road end backing removed within {WSTUB_R} (FINAL-H1 H1-1)", b["d"]["ok"], msg)
        else:
            out(f"CONTROL-INVALID AX-WSTUB {nm}: {msg}")
    # AX synthetic: previous-course deposit under every AX bridge end removed on the first AX course (L body)
    d = ya["truck_Gear_L_Body"]
    if d["courses"]:
        zc = d["courses"][0]
        ci = list(R["courses"]).index(zc)
        zp = R["courses"][ci - 1]
        u, v, w = ob.unit(0.5 * (R["x0"] + R["x1"]), 0.5 * (R["y0"] + R["y1"]), R["ztop"])
        _, fps = ax_def(ob)[0], ax_def(ob)[1]
        big = [(a - 1.0, b + 1.0, c - 1.0, e + 1.0) for a, b, c, e in fps]
        drop = ((np.isin(R["obj"], ob.oids) & (R["zr"] == zp)) |
                (R["sup"] & (R["zr"] < zc - 1e-4) & (R["zr"] >= zc - 0.16 - 0.21 - 1e-4))) & in_fps(u, v, big)
        Rax = sub(R, ~drop)
        dx = ax_meas(Rax, ob)
        control("Z10-AX synthetic: L body previous-course deposit under the AX footprint (+1.0) removed", dx["ok"], ax_line("L body", dx))
    return R, objs, inf


def run_controls(cdir, ref):
    inf = json.loads((cdir / "p5_controls_info.json").read_text())
    prj = Path(inf["project"])
    if not prj.exists():
        prj = cdir / Path(inf["project"]).name
    refv = {k: v["volumes"] for k, v in ref["objects"].items()}
    for pk, pv in inf["plates"].items():
        var = pv["var"]
        R, objs = load(prj, int(pk), pv["objects"], refv)
        trucks = {k: o for k, o in objs.items() if o.kind == "truck"}
        out(f"== control plate {pk} {var}: {len(R['x0'])} rows")
        if var.startswith("floor"):
            ya = {k: ax_meas(R, o) for k, o in trucks.items() if o.fam == "body"}
            ok = all(v["ok"] for v in ya.values())
            # FINAL-G2 (5): valid only if the AX-window roads differ from the base AND >= 1 unanchored island road
            dif = {}
            for k, o in trucks.items():
                if o.fam != "body":
                    continue
                kb = next((b for b in AXSIG if b.split("_")[-1] == k.split("_")[-1] and "body" in b), None) \
                    if k not in AXSIG else k
                sg = ax_sig(R, o)
                dif[k] = None if kb is None else len(sg ^ AXSIG[kb])
            # island roads = free-ended roads that are NOT already free-ended in the base (same z, u/v extents within 0.05)
            isl = sum(1 for k, v in ya.items() for r in v["free_all"]
                      if not any(_same_road(r, b) for b in AXFREE.get(k, [])))
            info(f"Z10-AX {var} free-ended roads (all / new vs base)",
                 f"{sum(v['free'] for v in ya.values())} / {isl}")
            valid = all(d for d in dif.values()) and isl >= 1
            line = (" | ".join(ax_line(k, v) for k, v in ya.items()) +
                    f" || validity: window roads differing from base {dif}, new unanchored island roads {isl} -> "
                    f"{'VALID' if valid else 'INVALID (FINAL-G2: paths equal base or no new island)'}")
            if valid:
                control(f"Z10-AX {var} (floor_v island, FINAL-G2 (5))", ok, line)
            else:
                out(f"CONTROL-INVALID Z10-AX {var} (floor_v island, FINAL-G2 (5)): {line}")
            RES.setdefault("controls", {})[var] = dict(ax=ya, diff=dif, islands=isl, valid=valid)
        elif var == "cup66":
            validity(R, objs, var)
            runs = runs_tools(R, list(trucks.values()))
            ok_t, ok_b, rt = tips_gate(R, trucks, runs, var)
            yc = {k: cup_meas(R, o, r_cup=3.30) for k, o in trucks.items()}
            okcup = all(min(r["chord"] for r in v) >= CUP_CHORD and min(r["roads"] for r in v) >= CUP_ROADS for v in yc.values())
            info("cup66 Z10-BRIDGE (FINAL-H H2: not a BRIDGE control - the O6.6 roof prints as an arch; Z10-CUP carries it)",
                 f"{ok_b}: " + "; ".join(f"{k}: max span {d['span_max']}" for k, d in rt.items()))
            control("Z10-CUP cup O6.6 (0.356 ring)", okcup,
                    "; ".join(f"{k}: chord min {min(r['chord'] for r in v)} roads min {min(r['roads'] for r in v)}"
                              for k, v in yc.items()))
            info("cup66 TIPS (context, unscoped)", f"{ok_t}: " + "; ".join(f"{k}: white {d['white_free']} tyre {d['tyre_free']}"
                                                                           for k, d in rt.items()))
        elif var == "railA":
            cads = load_cads(prj, int(pk), objs, R, var)
            vok = validity(R, objs, var)
            runs = runs_tools(R, list(trucks.values()))
            ok_t, ok_b, rt = tips_gate(R, trucks, runs, var, cads=cads)
            yr = {k: rail_meas(R, o) for k, o in trucks.items()}
            okr, rr_ = rail_eval(yr, objs)
            ya = {k: ax_meas(R, o) for k, o in trucks.items()}
            if vok:
                tips_lines(var, ok_t, ok_b, rt, ctl_t="railA (rail ending at the axle, unbacked boss; scoped)")
                control("Z10-RAIL railA (FINAL-H H6)", okr, rail_line(rr_))
            else:
                info("railA (INVALID control, measured for the dispute) scoped TIPS", f"{ok_t}: " + "; ".join(
                    f"{k}: white {d['white_free']} (INTGAP-scope {d['intgap']}) tyre {d['tyre_free']}" for k, d in rt.items()))
                info("railA (INVALID control, measured for the dispute) Z10-RAIL H6", f"{okr}: " + rail_line(rr_))
            info("railA Z10-AX (context)", " | ".join(ax_line(k, v) for k, v in ya.items()))
        elif var == "rail1":
            validity(R, objs, var)
            yr = {k: rail_meas(R, o) for k, o in trucks.items()}
            okr, rr_ = rail_eval(yr, objs)
            control("Z10-RAIL rail1 single-road 0.40 neck (FINAL-H H6: chord < 0.45)", okr, rail_line(rr_))
        elif var == "mono":
            # FINAL-H1 H1-8: mono x2 = the COLOUR and FIRST controls (a tool change, not a deposited-road control): its validity is
            # the tool change itself (no tyre-tool roads on the trucks / nose), not the H1 free-road rule
            tn = {k: o for k, o in objs.items() if o.kind in ("truck", "nose")}
            ntt = {k: int((om(R, o) & (R["tool"] == TT_)).sum()) for k, o in tn.items()}
            info("mono validity (FINAL-H1 H1-8: colour control; tyre-tool rows per truck / nose must be 0)",
                 f"{ntt} -> {'VALID' if not any(ntt.values()) else 'INVALID'}")
            cl = {k: colour_meas(R, o) for k, o in tn.items()}
            okc = all((v["r_white"] or 0) >= COL_MIN and (v["r_tyre"] or 0) >= COL_MIN for v in cl.values())
            control("Z10-COLOUR mono (one colour deleted)", okc,
                    "; ".join(f"{k}: white {v['r_white']} tyre {v['r_tyre']}" for k, v in cl.items()))
            zf, okf, rf = first_meas(R, objs)
            control("BEAD-FIRST mono (first course not tyre)", okf,
                    "; ".join(f"{k}: tools {v['tools']}" for k, v in rf.items() if v["want"] == [TT_]))
        elif var == "nogus":
            wt = {k: o for k, o in trucks.items() if o.fam == "wing"}
            ya = {k: ax_meas(R, o) for k, o in wt.items()}
            if validity(R, objs, var, fam="wing", ax=ya):
                control("Z10-AX nogus (wing stub gussets removed, FINAL-H H4)", all(v["ok"] for v in ya.values()),
                        " | ".join(ax_line(k, v) for k, v in ya.items()))
            else:
                info("nogus (INVALID control, measured for the dispute) Z10-AX", " | ".join(ax_line(k, v) for k, v in ya.items()))
        elif var in ("nxy35", "nxy20"):
            nk, on_ = next((k, o) for k, o in objs.items() if o.kind == "nose")
            cads = load_cads(prj, int(pk), objs, R, var)
            nd_r = len(road_sig(R, on_) ^ NSIG.get("road", set()))
            nd_s = len(sup_sig(R, on_) ^ NSIG.get("sup", set()))
            t3 = t3gap_meas(R, on_)
            runs = runs_tools(R, [on_])
            ok_t, ok_b, rt = tips_gate(R, {nk: on_}, runs, var, cads=cads)
            if var == "nxy35":
                vok = validity(R, objs, var, kinds=("nose",))
                if vok:
                    tips_lines(var, ok_t, ok_b, rt, ctl_t="NOSE-XY35 (nose support_object_xy_distance 0.35; FINAL-H1 H1-3)")
                else:
                    info("NOSE-XY35 (INVALID) nose TIPS", f"{ok_t}")
                info("NOSE-XY35 T3-GAP", t3_line(t3))
            else:
                vok = nd_s > 0
                line = (t3_line(t3) + f" || validity: nose support rows differing from the design {nd_s}, nose model roads {nd_r} -> "
                        f"{'VALID' if vok else 'INVALID'}")
                if vok:
                    control("T3-GAP-c nose support_object_xy_distance 0.20 (FINAL-H1 H1-6)", t3["ok"], line)
                else:
                    out(f"CONTROL-INVALID T3-GAP-c: {line}")
                info("T3-GAP-c nose TIPS (context)", f"{ok_t}: " + "; ".join(
                    f"{k}: white {d['white_free']} tyre {d['tyre_free']}" for k, d in rt.items()))
            for k, d in rt.items():
                info(f"{var} {k} TIPS detail", f"white {d['white_free']} {d['white_ex']} tyre {d['tyre_free']} {d['tyre_ex']}")
        elif var == "intgapn1":
            cads = load_cads(prj, int(pk), objs, R, var)
            sup_ = "run40p5" not in str(prj) and _n1_superseded()
            sup_by = ("the carried run40p5 verdict (D-C31b-CTL-P5 b)" if CARRY is not None else "the ruled run40p5 plate (D-C31-N4-1)")
            vok = validity(R, objs, var, invalid_tag=(f"INFO INTGAP-N1 re-slice on the current design (narrow on) SUPERSEDED by "
                                                      f"{sup_by}, not a control:") if sup_ else "CONTROL-INVALID")
            runs = runs_tools(R, list(trucks.values()))
            ok_t, ok_b, rt = tips_gate(R, trucks, runs, var, cads=cads)
            yg = {k: intgap_meas(R, objs[k], d["intgap_runs"], cads.get(k)) for k, d in rt.items()}
            okg = all(x["ok"] for v in yg.values() for x in v)
            line = " | ".join(intgap_line(k, v) for k, v in yg.items() if v) or "no free part over CAD-solid"
            if vok:
                control("BEAD-INTGAP INTGAP-N1 (trucks detect_narrow_internal_solid_infill on; FINAL-H1 H1-5)", okg, line)
            else:
                info("INTGAP-N1 (INVALID) BEAD-INTGAP", f"{okg}: {line}")
        elif var == "nokeel":
            cads = load_cads(prj, int(pk), objs, R, var)
            if validity(R, objs, var):
                runs = runs_tools(R, list(trucks.values()))
                ok_t, ok_b, rt = tips_gate(R, trucks, runs, var, cads=cads)
                tips_lines(var, ok_t, ok_b, rt, ctl_t="nokeel (hub keels removed; scoped, FINAL-H H5 T1)")


REQ_ROOTS = {"intgap_meas", "intgap_line", "tips_gate", "load_cads", "cad_parts", "Cad", "run_run9", "runs_tools", "scope_void"}


def _carry():
    """D-C31b-CTL-P5 (b) at function scope: --carry=DATA.json (data/c31b_p5_carry.json: the sealed C31 verdict lines and input
    SHA-256 of the deleted run40p5 INTGAP-N1 and run9-P5 controls) + --fnscope=FN.json (c31fnscope.py on THIS code: the BEAD-INTGAP
    path PATH-IDENTICAL to 8caf095 with both its controls FAILING).  Returns the carry dict when valid, None when not supplied;
    supplied but invalid -> CONTROL-INVALID (the run FAILs)."""
    a, f = opt("carry"), opt("fnscope")
    if not a and not f:
        return None
    why = []
    try:
        d = json.loads(Path(a).read_text())
        fn = json.loads(Path(f).read_text())
        pth = fn["path"]
        if not pth["ok"] or pth["forbidden_hit"]:
            why.append(f"path not identical (ok {pth['ok']}, forbidden {pth['forbidden_hit']})")
        if pth["ref"] != d["ref"]:
            why.append(f"ref {pth['ref']} != {d['ref']}")
        if not REQ_ROOTS <= set(pth["roots"]) or set(d["roots"]) - set(pth["roots"]):
            why.append(f"roots {pth['roots']} do not cover {sorted(REQ_ROOTS | set(d['roots']))}")
        if Path(pth["script"]).name != Path(__file__).name:
            why.append(f"fnscope script {pth['script']}")
        cn = {c["name"]: c["passed"] for c in fn.get("controls", [])}
        if cn != {"expect-changed": False, "mutate": False}:
            why.append(f"fnscope controls {cn} (both must FAIL)")
        for k, v in d["carried"].items():
            if "NEGATIVE CONTROL OK" not in v["verdict"] or ": FAIL" not in v["verdict"] or \
                    any(len(x) != 64 for x in v["inputs"].values()):
                why.append(f"{k}: sealed record incomplete")
    except Exception as e:                                       # noqa: BLE001
        why.append(f"{type(e).__name__}: {e}")
    if why:
        out(f"CONTROL-INVALID carry (D-C31b-CTL-P5): {why}")
        return None
    d["fnscope_sha256"] = hashlib.sha256(Path(f).read_bytes()).hexdigest()
    return d


def carried_lines(d, keys):
    for k in keys:
        v = d["carried"][k]
        ins = "; ".join(f"{Path(p).parent.name}/{Path(p).name} {s[:12]}" for p, s in v["inputs"].items())
        out(f"CARRIED {k} (D-C31b-CTL-P5 b, function identity vs {d['ref']}; fnscope {d['fnscope_sha256'][:12]}; sealed case "
            f"{d['sealed_case']['sha256'][:12]}, inputs {ins}): {v['verdict']}")


def _n1_superseded():
    """FINAL-N N-4 (D-C31-N4-1): the ruled INTGAP-N1 control is the run40p5 design plate (FINAL-H1 H1-5), supplied through --axctl.
    When it is supplied, the run65p5 'intgapn1' re-slice (narrow on over the J-11 design: no hole, invalid as a control) is INFO.
    C31b (D-C31b-CTL-P5 b): the run40p5 bytes are deleted; its sealed verdict is carried by function identity (--carry/--fnscope)."""
    if CARRY is not None:
        return True
    a = opt("axctl")
    if not a or not (Path(a) / "p5_controls_info.json").exists():
        return False
    inf = json.loads((Path(a) / "p5_controls_info.json").read_text())
    return any(pv["var"] == "intgapn1" for pv in inf["plates"].values()) and "run40p5" in inf["project"]


def validity(R, objs, var, fam=None, ax=None, kinds=("truck",), invalid_tag="CONTROL-INVALID"):
    """FINAL-H H1 validity rule (every deposited-road control): the control's roads differ from the design (unit frame, per
    truck) AND it has >= 1 NEW free-ended road vs the design. Free-ended = a non-anchored unbacked run (TIPS sense, white or tyre)
    or a Z10-AX free-ended road (AX sense, when `ax` is given). Returns valid (and prints the line)."""
    dif, nf, na = {}, {}, {}
    for k, o in objs.items():
        if o.kind not in kinds or (fam and o.fam != fam):
            continue
        sg = road_sig(R, o)
        dif[k] = len(sg ^ DSIG.get(k, set()))
        rr = runs_tools(R, [o])
        nf[k] = len(new_free(o, rr.get(TW_, []) + rr.get(TT_, []), DFREE.get(k, [])))
        if ax is not None and k in ax:
            na[k] = sum(1 for r in ax[k]["free_all"] if not any(_same_road(r, b) for b in AXFREE.get(k, [])))
    differ = all(v > 0 for v in dif.values())
    newf = sum(nf.values()) + sum(na.values())
    valid = differ and newf >= 1
    line = f"{var}: roads differing from design per truck {dif}; new free-ended roads TIPS-sense {nf}" + \
           (f" AX-sense {na}" if ax is not None else "") + " (FINAL-H H1 rule: differ AND >= 1 new free-ended road)"
    if valid:
        info(f"CONTROL-VALID {var}", line)
    else:
        out(f"{invalid_tag} {var}: {line}")
    return valid


class _Raw:
    """Bed-frame stand-in for an Obj (run9 has no p5 info): unit = identity."""
    kind = "raw"

    def __init__(self, oids):
        self.oids = oids
        self.ox = self.oy = self.oz = self.utp = 0.0

    def unit(self, x, y, z):
        return np.asarray(x, float), np.asarray(y, float), np.asarray(z, float)


def run_run9(prj):
    with zipfile.ZipFile(prj) as z:
        n = len([x for x in z.namelist() if x.startswith("Metadata/plate_") and x.endswith(".gcode")])
    plate = 5 if n >= 5 else n
    R = P.load(str(prj), plate)
    L = np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"])
    R["extr"] = (L > 1e-5) & (R["feat"] >= 0)
    R["model"] = R["extr"] & ~P.feat_mask(R, P.SKIP_TEST)
    R["sup"] = R["extr"] & P.feat_mask(R, P.SUPPORT_FEATS)
    R["zr"] = np.round(R["ztop"], 4)
    gear = {k: v for k, v in R["names"].items() if v and any(s in v for s in ("truck", "leg", "nose"))}
    legs = [k for k, v in gear.items() if "leg" in v]
    tools = sorted(set(int(t) for t in R["tool"][R["model"] & np.isin(R["obj"], list(gear))]))
    lm = R["model"] & np.isin(R["obj"], legs)
    tw = int(np.bincount(R["tool"][lm], weights=R["E"][lm]).argmax()) if lm.any() else TW_
    out(f"== run9 control: {prj.name} plate {plate}: gear objects {sorted(gear.values())}, tools {tools}, white tool {tw}")
    tm = np.isin(R["obj"], list(gear))
    runs = {t: P.unbacked_runs(R, R["model"] & tm & (R["tool"] == t)) for t in tools}
    # FINAL-H H5 T2 scope: CAD from the run9 3MF plate (normal parts, plate-grid origin, bbox-registered against the deposit)
    byname = {}
    for k, nm in gear.items():
        byname.setdefault(nm, []).append(k)
    cads = load_cads(prj, plate, byname, R, "run9")
    nscope = {}

    R["courses"] = np.unique(R["zr"][R["model"]])
    gapr = {}

    def tip(r, nm):
        ov, _ = scope_void(cads.get(nm), r, hcourse(R, round(r["z"], 4)))
        nscope[nm] = nscope.get(nm, 0) + (0 if ov else 1)
        if not ov:
            gapr.setdefault(nm, []).append(r)
        return ov
    bad = {}
    for k, nm in gear.items():
        wfree = [r for r in runs.get(tw, []) if r["obj"] == k and not r["anchored_both"] and tip(r, nm)]
        tfree = [r for t in tools if t != tw for r in runs[t] if r["obj"] == k and not r["anchored_both"] and tip(r, nm)]
        okk = not wfree and ("leg" in nm or (len(tfree) <= TIP_TYRE_N and all(r["run"] <= TIP_TYRE_L for r in tfree)))
        bad[nm] = dict(white=len(wfree), other=len(tfree), ok=okk, ex=[f"z{r['z']} {r['feat']} {r['run']}" for r in (wfree + tfree)[:3]])
    ok = all(v["ok"] for v in bad.values())
    yg = {nm: intgap_meas(R, _Raw(byname[nm]), rs, cads.get(nm)) for nm, rs in gapr.items()}
    okg = all(x["ok"] for v in yg.values() for x in v)
    control("BEAD-INTGAP run9 P5 (its out-of-scope free parts over CAD-solid)", okg,
            " | ".join(f"{nm}: {len(v)} parts, worst {max((x['width'] for x in v), default=0)} x "
                       f"{max((x['length'] for x in v), default=0)}" for nm, v in yg.items()) or "none")
    info(f"Z10-TIPS run9 P5 (FINAL-H1 H1-3: INFO, not a TIPS control; scoped tips {'none' if ok else 'present'})",
            "; ".join(f"{k}: white {v['white']} other {v['other']} (over CAD-solid, out of scope {nscope.get(k, 0)})"
                      for k, v in bad.items()))
    return bad


STALE_SHA = ""
CARRY = None


def main():
    global STALE_SHA
    p5 = Path(opt("p5"))
    run9 = Path(opt("run9", str(CP.c30("build/run9/Boeing747_v5.gcode.3mf"))))
    if run9.exists():
        STALE_SHA = hashlib.sha256(run9.read_bytes()).hexdigest()
    else:
        # D-C31b-CTL (R): the C30 run9 scratch is gone; the BEAD-HASH control needs only its sealed SHA-256, which the
        # repo carries in data/c30_run9_stale_sha256.json (source: sealed C31 case 553076c3 inputs)
        sd = json.loads((Path(__file__).resolve().parent.parent / "data" / "c30_run9_stale_sha256.json").read_text())
        STALE_SHA = sd["run9"]["Boeing747_v5.gcode.3mf"]
        out(f"INFO BEAD-HASH stale SHA from data/c30_run9_stale_sha256.json (run9 v5 3MF {STALE_SHA[:12]}; D-C31b-CTL R)")
    global CARRY
    CARRY = _carry()
    only = (opt("only") or "design,controls,run9").split(",")
    ref = None
    dsub = opt("design", "design")
    if "design" in only:
        R, objs, ref = run_design(p5 / dsub, tag=dsub)
    else:
        ref = json.loads((p5 / dsub / "p5_info.json").read_text())
    if "controls" in only and (p5 / "controls").exists():
        run_controls(p5 / "controls", ref)
    if opt("axctl"):
        run_controls(Path(opt("axctl")), ref)
    if "run9" in only:
        if run9.exists():
            RES["run9"] = run_run9(run9)
        elif CARRY is not None:
            carried_lines(CARRY, ["run9-P5"])
        else:
            out(f"CONTROL-INVALID run9 P5: {run9} absent and no --carry/--fnscope (D-C31b-CTL-P5)")
    if CARRY is not None and "controls" in only:
        carried_lines(CARRY, ["INTGAP-N1"])
    gates = [s for s in LINES if s.startswith("GATE")]
    ctls = [s for s in LINES if s.startswith("CONTROL")]
    gf = [s.split(":")[0] for s in gates if ": FAIL" in s]
    cb = [s.split(":")[0] for s in ctls if "NEGATIVE CONTROL BAD" in s]
    ci = [s.split(":")[0] for s in LINES if s.startswith("CONTROL-INVALID")]
    if ci:
        out(f"INVALID controls (FINAL-G2 validity): {ci}")
    car = [s.split(" (")[0] for s in LINES if s.startswith("CARRIED")]
    out(f"SUMMARY c31p5g: gates {len(gates)} (FAIL {len(gf)}: {gf}); controls {len(ctls)} (passing = BAD {len(cb)}: {cb})"
        + (f"; carried {len(car)} {car}" if car else ""))
    res_ = "PASS" if not gf and not cb and not ci else "FAIL"      # FINAL-N N-4 (c)/(d)
    (OUT / "c31p5g.json").write_text(json.dumps(dict(lines=LINES, res=RES, result=res_, controls_broken=cb + ci), indent=1))
    (OUT / "c31p5g.txt").write_text("\n".join(LINES) + "\n")
    return 0 if res_ == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
