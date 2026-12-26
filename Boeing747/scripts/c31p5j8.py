"""C31 FINAL-J J-8 (C24) P5 print invariants on the SLICED P5 G-code: FIRST per tyre / ZSCHED per object / MATERIAL mask audit.

usage: c31p5j8.py OUT --p5=DIR [--drumctl=ARCHIVE.gcode.3mf] [--nlo=CTLDIR]
  DIR       a c31p5.py output folder (design/ holds C31_P5_gear.gcode.3mf + p5_info.json)
  drumctl   the archived white-drum P5 bytes (bc7b8602), read against THIS design's CAD masks (control 5)

CAD masks come from the shipped 3MF normal parts, split by part extruder (1 = white / tool 0, 4 = Charcoal / tool 3), sectioned at
each course mid-height (z - h/2) in the G-code bed frame (c31p5g.cad_parts registration, CAD-REG <= 0.6).

Gates
  J8-FIRST     per tyre: the CAD tyre flats at the first course (Charcoal section at z 0.10) each hold exactly ONE deposited first-
               course tyre island; centroid within 0.30 of the CAD flat; area >= 0.95 x CAD; no extra islands (mains 4, nose 2).
  J8-ZSCHED    per object: model roads on every 0.16 course from the object's first z to its last (no missing course); FINAL-N N-6:
               first course 0.20 and last course = the max P5 course z (0.20, then +0.16) with z - h/2 < CAD z_top - 0.001, both
               +-0.002 (trucks 6.92, legs 3.40, nose 27.56; z_top from the shipped 3MF normal parts).
  J8-MATERIAL  per object: Charcoal (tool 3) road length outside the Charcoal mask dilated 0.25 <= 1 %; white (tool 0) road length
               outside the white mask (dilated 0.25, the same rule) <= 1 % (undilated printed as INFO); 0 model-road length in the
               void masks eroded 0.15 (void = section hull - section: cups, cheek holes, eye bore, slot, corridor; the J-11 drum is
               in the Charcoal mask).
Controls (each must FAIL its gate and print NEGATIVE CONTROL OK)
  1 FIRST     the z 0.20 roads of one L-wing tyre removed (ruled count 15); also delete its CAD flat (3/3 still fails)
  2 ZSCHED    the z 2.12 roads of that truck removed (ruled count 361)
  3 MATERIAL  one L-wing tyre recoloured white (all courses)
  4 MATERIAL  the L-wing cheek hole filled (white roads along v at the pivot, cheek + boss spans, |w| <= 0.45)
  5 MATERIAL  the J-11 drum left in slot 1 (archive bytes) while the mask says Charcoal
  6..9 ZSCHED (FINAL-N N-6) last-course roads of truck_Gear_L_Wing deleted (ruled 36; last 6.76); nose 27.56 deleted (27.40);
              leg_Gear_L_Body 3.40 deleted (3.24); one truck road copied to 7.08
J-12a (triggered, conductor 11:45; OLEO_NOSE 1.75 / 2.05)
  J12-OLEO     nose deposited oleo section >= 0.95 x CAD on EVERY course whose mid-plane lies on the oleo (unit w from the oleo
               floor -AR to the chamfer start H): white (tool 0) capsule union vs the CAD white section (ray-parity containment),
               both inside the disc r = up_r + 0.25 about the oleo axis, counted on one 0.01 grid.
  control      --nlo=DIR: a c31p5.py controls folder whose plate 'nlo140' carries the design with the LOWER nose oleo O1.40
               (2 roads with a gap), read against its own CAD (must FAIL).
"""
import json
import math
import os
import sys
import zipfile
import hashlib
from pathlib import Path

import numpy as np

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OPTS = {a.split("=", 1)[0][2:]: a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--") and "=" in a}
OUT = Path(ARGS[0]).resolve()
_sv = sys.argv
sys.argv = [_sv[0], str(OUT / "_p5g")]
import c31p5g as G  # noqa: E402
sys.argv = _sv
import shapely as sh  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

P, C = G.P, G.C
TW_, TT_ = G.TW_, G.TT_
FIRST_DC, FIRST_AREA = 0.30, 0.95
MAT_DIL, MAT_MAX, VOID_ERO = 0.25, 0.01, 0.15
ZSTEP = 0.16
FAILS, BAD, RES = [], [], {}


def gate(name, ok, msg):
    print(f"GATE {name}: {'PASS' if ok else 'FAIL'} {msg}", flush=True)
    if not ok:
        FAILS.append(name)
    return ok


def control(name, gate_ok, msg):
    print(f"CONTROL {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if not gate_ok else 'BROKEN (gate PASSES)'} {msg}", flush=True)
    if gate_ok:
        BAD.append(name)


def info(name, msg):
    print(f"INFO {name}: {msg}", flush=True)


# ------------------------------------------------------------------ CAD by extruder
def cad_by_ext(prj, plate=1):
    """name -> {extruder: [(V, F)]} of the NORMAL parts, bed frame (same transforms as c31p5g.cad_parts)."""
    import xml.etree.ElementTree as ET
    _NS3, _NSP = G._NS3, G._NSP
    with zipfile.ZipFile(prj) as z:
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
        root = ET.fromstring(z.read("3D/3dmodel.model"))
        meta = lambda e, k: next((m.get("value") for m in e.findall("metadata") if m.get("key") == k), None)  # noqa: E731
        names, pext = {}, {}
        for ob in cfg.findall("object"):
            oid = ob.get("id"); names[oid] = meta(ob, "name")
            oext = int(meta(ob, "extruder") or 1)
            for p in ob.findall("part"):
                if p.get("subtype") == "normal_part":
                    pext[(oid, p.get("id"))] = int(meta(p, "extruder") or oext)
        plates = cfg.findall("plate")
        on = {meta(mi, "object_id") for pl in plates if int(meta(pl, "plater_id")) == plate for mi in pl.findall("model_instance")}
        cols = max(1, math.ceil(math.sqrt(len(plates))))
        k = plate - 1
        org = np.array([(k % cols) * G.BED_W * G.PLATE_GAP, -(k // cols) * G.BED_W * G.PLATE_GAP, 0.0])
        items = {it.get("objectid"): G._tf3(it.get("transform")) for it in root.iter(_NS3 + "item")}
        files, out_ = {}, {}
        for ob in root.iter(_NS3 + "object"):
            oid = ob.get("id")
            if oid not in on or oid not in items:
                continue
            Ti = items[oid]
            d = {}
            for c in ob.iter(_NS3 + "component"):
                key = (oid, c.get("objectid"))
                if key not in pext:
                    continue
                path = c.get(_NSP + "path").lstrip("/")
                if path not in files:
                    files[path] = {o.get("id"): o for o in ET.fromstring(z.read(path)).iter(_NS3 + "object")}
                mo = files[path][c.get("objectid")]
                V = np.array([[float(v.get(a)) for a in "xyz"] for v in mo.iter(_NS3 + "vertex")])
                F = np.array([[int(t.get(a)) for a in ("v1", "v2", "v3")] for t in mo.iter(_NS3 + "triangle")])
                Tc = G._tf3(c.get("transform"))
                V = (V @ Tc[:3] + Tc[3]) @ Ti[:3] + Ti[3] - org
                d.setdefault(pext[key], []).append((V, F))
            out_[names[oid]] = d
    return out_


class Masks:
    """per course mid-height: CAD plane-section SEGMENTS per extruder (c31p5g.Cad.segs); containment by even-odd ray parity per
    part (c31p5g.Cad.inside, union over parts) and distance to the section boundary (shapely), so no polygonisation is needed."""
    def __init__(self, parts):
        self.c = {e: G.Cad(p) for e, p in parts.items()}
        self.cache = {}

    def at(self, zm):
        k = round(float(zm), 4)
        if k not in self.cache:
            from shapely.geometry import MultiLineString, MultiPoint
            d = {}
            allp = []
            for e, c in self.c.items():
                S = [s for s in c.segs(k) if len(s)]
                d[e] = MultiLineString([[tuple(a), tuple(b)] for s in S for a, b in s]) if S else None
                allp += [s.reshape(-1, 2) for s in S]
            hull = MultiPoint(np.vstack(allp)).convex_hull if allp else Polygon()
            self.cache[k] = dict(bnd=d, hull=hull, z=k)
        return self.cache[k]

    def inside(self, e, x, y, zm, dil=0.0):
        mk = self.at(zm)
        if e not in self.c or mk["bnd"].get(e) is None:
            return np.zeros(len(x), bool)
        ins = self.c[e].inside(np.c_[x, y], mk["z"])
        if dil > 0 and (~ins).any():
            j = np.flatnonzero(~ins)
            ins[j] = sh.distance(sh.points(x[j], y[j]), mk["bnd"][e]) <= dil
        return ins

    def void(self, x, y, zm, ero=VOID_ERO):
        """in the hull of the section, outside every part, and farther than `ero` from every section boundary."""
        mk = self.at(zm)
        if mk["hull"].is_empty:
            return np.zeros(len(x), bool)
        out_ = sh.contains_xy(mk["hull"], x, y)
        for e, c in self.c.items():
            if mk["bnd"].get(e) is None or not out_.any():
                continue
            j = np.flatnonzero(out_)
            out_[j] &= ~c.inside(np.c_[x[j], y[j]], mk["z"])
        for e in self.c:
            if mk["bnd"].get(e) is None or not out_.any():
                continue
            j = np.flatnonzero(out_)
            out_[j] &= sh.distance(sh.points(x[j], y[j]), mk["bnd"][e]) > ero
        return out_

    def section(self, e, zm):
        # J8-FIRST only. Adjacent triangles can interpolate the same edge
        # crossing one ULP apart, silently losing a whole flat in polygonize.
        # Join at 1e-9 mm; reject open rings. Test parity on the raw segments.
        faces = []
        for segs in self.c[e].segs(zm):
            if not len(segs):
                continue
            rings, cuts, dangles, invalid = sh.polygonize_full(sh.linestrings(segs.round(9)))
            if not (cuts.is_empty and dangles.is_empty and invalid.is_empty):
                raise ValueError(f"Open or invalid CAD flat at z={zm}")
            for poly in rings.geoms:
                if G.Cad._inside_part(segs, np.asarray(poly.representative_point().coords))[0]:
                    faces.append(poly)
        return sh.union_all(faces) if faces else Polygon()


def samples(R, idx, step=0.05):
    """(x, y, weight-length, row) samples along each road centre line."""
    xs, ys, ws, rs = [], [], [], []
    for i in idx:
        L = math.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i])
        n = max(1, int(math.ceil(L / step)))
        t = (np.arange(n) + 0.5) / n
        xs.append(R["x0"][i] + t * (R["x1"][i] - R["x0"][i])); ys.append(R["y0"][i] + t * (R["y1"][i] - R["y0"][i]))
        ws.append(np.full(n, L / n)); rs.append(np.full(n, i))
    if not xs:
        return np.zeros(0), np.zeros(0), np.zeros(0), np.zeros(0, int)
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ws), np.concatenate(rs)


# ------------------------------------------------------------------ gates
def first_tyre(R, o, M):
    zf = float(R["courses"][0])
    h = G.hcourse(R, zf)
    return match_flats(R, o, zf, M.section(4, zf - h / 2))


def match_flats(R, o, zf, cad):
    isl = [g for g in getattr(cad, "geoms", [cad]) if g.area > 0.5]
    m = G.om(R, o, TT_) & (R["zr"] == zf)
    dep = P.capsule_union(R, m) if m.any() else Polygon()
    dps = [g for g in getattr(dep, "geoms", [dep]) if not g.is_empty and g.area > 0.05]
    rows, ok = [], True
    used = set()
    for ci in isl:
        hit = [j for j, d in enumerate(dps) if d.intersects(ci)]
        used |= set(hit)
        if len(hit) != 1:
            rows.append(dict(cad_area=round(ci.area, 3), islands=len(hit), ok=False)); ok = False
            continue
        d = dps[hit[0]]
        dc = float(np.hypot(d.centroid.x - ci.centroid.x, d.centroid.y - ci.centroid.y))
        okk = dc <= FIRST_DC and d.area >= FIRST_AREA * ci.area
        ok &= okk
        rows.append(dict(cad_area=round(ci.area, 3), dep_area=round(d.area, 3), ratio=round(d.area / ci.area, 4), dc=round(dc, 3),
                         ok=okk, cxy=(round(ci.centroid.x, 3), round(ci.centroid.y, 3))))
    extra = len(dps) - len(used)
    ok &= extra == 0 and len(isl) == len(dps) == (2 if o.kind == "nose" else 4)
    return ok, dict(n_cad=len(isl), n_dep=len(dps), extra=extra, cad_total=round(sum(g.area for g in isl), 3), flats=rows), isl


def zexp(part):
    """FINAL-N N-6: expected (first, last) course of an object from its CAD (all normal parts, bed frame): first 0.20 (z_bot 0);
    last = max P5 course z (0.20, then +0.16) with z - h/2 < z_top - 0.001."""
    V = np.vstack([v for L in part.values() for v, _ in L])
    zb, zt = float(V[:, 2].min()), float(V[:, 2].max())
    assert abs(zb) < 1e-3, ("z_bot", zb)
    z, h, last = 0.20, 0.20, None
    while z - h / 2 < zt - 0.001:
        last = round(z, 4)
        z, h = z + ZSTEP, ZSTEP
    return dict(first=0.20, last=last, z_top=round(zt, 4), z_bot=round(zb, 4))


def zsched_obj(R, o, exp=None):
    zs = np.unique(R["zr"][G.om(R, o)])
    if not len(zs):
        return False, dict(missing="no roads")
    grid = np.round(np.arange(zs[0], zs[-1] + 1e-6, ZSTEP), 4)
    have = set(np.round(zs, 4).tolist())
    miss = [float(z) for z in grid if not any(abs(z - h) < 0.002 for h in have)]
    off = [float(z) for z in zs if abs(((z - 0.20) / ZSTEP) - round((z - 0.20) / ZSTEP)) * ZSTEP > 0.002]
    ok = not miss and not off
    d = dict(first=round(float(zs[0]), 4), last=round(float(zs[-1]), 4), n=len(zs), missing=miss[:6], n_missing=len(miss), off_grid=off[:4])
    if exp is not None:
        okt = abs(zs[0] - exp["first"]) <= 0.002 and abs(zs[-1] - exp["last"]) <= 0.002
        ok &= bool(okt)
        d.update(exp_first=exp["first"], exp_last=exp["last"], z_top=exp["z_top"], terminal_ok=bool(okt))
    return ok, d


def material(R, o, M):
    tot = {TW_: 0.0, TT_: 0.0}; outd = {TW_: 0.0, TT_: 0.0}; out0 = {TW_: 0.0, TT_: 0.0}
    vlen, vex = 0.0, []
    m_all = G.om(R, o)
    for zc in np.unique(R["zr"][m_all]):
        h = G.hcourse(R, zc)
        zm = float(zc) - h / 2
        for t_, e in ((TW_, 1), (TT_, 4)):
            idx = np.flatnonzero(m_all & (R["zr"] == zc) & (R["tool"] == t_))
            if not len(idx):
                continue
            x, y, w, _ = samples(R, idx)
            ins0 = M.inside(e, x, y, zm)
            insd = ins0.copy()
            if (~ins0).any():
                j = np.flatnonzero(~ins0)
                insd[j] = M.inside(e, x[j], y[j], zm, MAT_DIL)
            tot[t_] += w.sum(); outd[t_] += w[~insd].sum(); out0[t_] += w[~ins0].sum()
        idx = np.flatnonzero(m_all & (R["zr"] == zc))
        x, y, w, r = samples(R, idx)
        if len(x):
            iv = M.void(x, y, zm)
            if iv.any():
                vlen += float(w[iv].sum())
                u, v, ww = o.unit(x[iv], y[iv], np.full(iv.sum(), zm))
                vex.append(f"z{float(zc):.2f} {R['feats'][R['feat'][r[iv][0]]]} u{u[0]:.2f} v{v[0]:.2f} w{ww[0]:.2f} L{w[iv].sum():.3f}")
    fr = {t_: (outd[t_] / tot[t_] if tot[t_] else 0.0) for t_ in tot}
    fr0 = {t_: (out0[t_] / tot[t_] if tot[t_] else 0.0) for t_ in tot}
    ok = fr[TT_] <= MAT_MAX and fr[TW_] <= MAT_MAX and vlen == 0.0
    return ok, dict(charcoal_out=round(fr[TT_], 5), white_out=round(fr[TW_], 5), charcoal_out_undil=round(fr0[TT_], 5),
                    white_out_undil=round(fr0[TW_], 5), L_charcoal=round(tot[TT_], 1), L_white=round(tot[TW_], 1),
                    void_len=round(vlen, 4), void_ex=vex[:3])


OLEO_MIN, OLEO_GRID, OLEO_RWIN = 0.95, 0.01, 0.25


def oleo_section(R, o, M, ni):
    """J-12a: per course (mid-plane w in [oleo floor, H]) deposited / CAD white area inside the oleo disc."""
    lo_r, up_r = ni["oleo"][0] / 2, ni["oleo"][1] / 2
    w0, w1 = float(ni["oleo_floor_w"]), float(ni["H"])
    rw = up_r + OLEO_RWIN
    gx = np.arange(-rw, rw + 1e-9, OLEO_GRID)
    GX, GY = np.meshgrid(gx, gx)
    k = GX ** 2 + GY ** 2 <= rw * rw
    xg, yg = o.ox + GX[k], o.oy + GY[k]
    cell = OLEO_GRID ** 2
    rows, worst = [], None
    m_all = G.om(R, o)
    for zc in np.unique(R["zr"][m_all]):
        h = G.hcourse(R, zc)
        zm = float(zc) - h / 2
        w = zm - o.oz - o.utp
        if w < w0 - 1e-6 or w > w1 + 1e-6:
            continue
        cad = M.inside(1, xg, yg, zm)
        mw = m_all & (R["zr"] == zc) & (R["tool"] == TW_)
        dep = sh.contains_xy(P.capsule_union(R, mw), xg, yg) if mw.any() else np.zeros(len(xg), bool)
        a_c, a_d, a_dc = cad.sum() * cell, dep.sum() * cell, (dep & cad).sum() * cell
        ratio = a_d / a_c if a_c > 0 else 0.0
        r_ = dict(z=round(float(zc), 3), w=round(w, 3), cad=round(a_c, 4), dep=round(a_d, 4), dep_in_cad=round(a_dc, 4),
                  ratio=round(ratio, 4), ref=round(math.pi * (lo_r if w < 0.40 * w1 else up_r) ** 2, 4))
        rows.append(r_)
        if worst is None or ratio < worst["ratio"]:
            worst = r_
    ok = bool(rows) and all(r_["ratio"] >= OLEO_MIN for r_ in rows)
    return ok, dict(n=len(rows), w_range=[round(w0, 3), round(w1, 3)], worst=worst, oleo=ni["oleo"], rows=rows)


def oleo_line(d):
    wr = d["worst"] or {}
    return (f"oleo {d['oleo']} courses {d['n']} (w {d['w_range'][0]}..{d['w_range'][1]}), worst ratio {wr.get('ratio')} at z "
            f"{wr.get('z')} (w {wr.get('w')}: dep {wr.get('dep')} / CAD {wr.get('cad')} mm2, circle ref {wr.get('ref')})")


def run_all(R, objs, masks, tag, quiet=False, exps=None):
    res = {}
    okF, okZ, okM = True, True, True
    rF, rZ, rM, isl = {}, {}, {}, {}
    for k, o in objs.items():
        if o.kind in ("truck", "nose"):
            a, b, c_ = first_tyre(R, o, masks[k]); okF &= a; rF[k] = b; isl[k] = c_
        a, b = zsched_obj(R, o, (exps or {}).get(k)); okZ &= a; rZ[k] = b
        a, b = material(R, o, masks[k]); okM &= a; rM[k] = b
    res = dict(first=rF, zsched=rZ, material=rM)
    return (okF, okZ, okM), res, isl


def lines(tag, oks, res):
    okF, okZ, okM = oks
    l1 = "; ".join(f"{k}: {v['n_dep']}/{v['n_cad']} islands, CAD {v['cad_total']}, ratio min "
                   f"{min((f.get('ratio', 0) for f in v['flats']), default=0)}, dc max {max((f.get('dc', 9) for f in v['flats']), default=9)}"
                   f", extra {v['extra']}" for k, v in res["first"].items())
    l2 = "; ".join(f"{k}: {v.get('first')}-{v.get('last')} (exp {v.get('exp_first')}-{v.get('exp_last')}) n {v.get('n')} missing "
                   f"{v.get('n_missing')} {v.get('missing')}" for k, v in res["zsched"].items())
    l3 = "; ".join(f"{k}: C {v['charcoal_out']} W {v['white_out']} (undil {v['charcoal_out_undil']}/{v['white_out_undil']}) "
                   f"void {v['void_len']}{(' ' + str(v['void_ex'])) if v['void_ex'] else ''}" for k, v in res["material"].items())
    return l1, l2, l3


def load_set(prj, info_objs, tag):
    R, objs = G.load(prj, 1, info_objs)
    return R, objs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ddir = Path(OPTS["p5"]) / "design"
    inf = json.loads((ddir / "p5_info.json").read_text())
    prj = Path(inf["project"]);  prj = prj if prj.exists() else ddir / prj.name
    R, objs = G.load(prj, 1, inf["objects"])
    G.load_cads(prj, 1, objs, R, "j8")                                         # CAD-REG <= 0.6 (asserts)
    parts = cad_by_ext(prj, 1)
    masks = {k: Masks(parts[k]) for k in objs}
    sha_g = G.gcode_sha(prj, 1)
    RES.update(project=str(prj), gcode_sha256=sha_g, manifest_sha256=os.environ.get("C31_CASE_SHA"),
               script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    print(f"== J-8 design {prj} gcode {sha_g[:12]}: {len(R['x0'])} rows, courses {len(R['courses'])}", flush=True)
    EXPS = {k: zexp(parts[k]) for k in objs}
    RES["zsched_expected"] = EXPS
    oks, res, isl = run_all(R, objs, masks, "design", exps=EXPS)
    RES["design"] = res
    l1, l2, l3 = lines("design", oks, res)
    gate(f"J8-FIRST per tyre: 1 island per CAD flat, centroid <= {FIRST_DC}, area >= {FIRST_AREA} x CAD, no extra", oks[0], l1)
    gate("J8-ZSCHED per object: every 0.16 course from first to last z; first 0.20 and last = the CAD-derived last course (z - h/2 < "
         "z_top - 0.001) +-0.002 (FINAL-N N-6)", oks[1], l2)
    gate(f"J8-MATERIAL per object: Charcoal / white road length outside its mask (dil {MAT_DIL}) <= {MAT_MAX:.0%}; void (eroded "
         f"{VOID_ERO}) length 0", oks[2], l3)
    # J-12a nose oleo section
    nk = next(k for k, o_ in objs.items() if o_.kind == "nose")
    okn, rn = oleo_section(R, objs[nk], masks[nk], objs[nk].ni)
    RES["oleo"] = rn
    gate(f"J12-OLEO nose deposited oleo section >= {OLEO_MIN} x CAD on every course", okn, oleo_line(rn))
    # ---------------------------------------------------------------- controls
    tk = "truck_Gear_L_Wing"
    o = objs[tk]
    zf = float(R["courses"][0])
    ci = isl[tk][0]
    m1 = G.om(R, o, TT_) & (R["zr"] == zf)
    xm, ym = 0.5 * (R["x0"] + R["x1"]), 0.5 * (R["y0"] + R["y1"])
    rem = m1 & sh.contains_xy(ci.buffer(0.30), xm, ym)
    S = G.sub(R, ~rem)
    okc, rc, _ = first_tyre(S, o, masks[tk])
    control(f"J8-FIRST z {zf} roads of one L-wing tyre removed ({int(rem.sum())} roads; ruled 15)", okc,
            f"{rc['n_dep']}/{rc['n_cad']} islands")
    okc, rc, _ = match_flats(S, o, zf, sh.union_all(isl[tk][1:]))
    assert rc["n_dep"] == rc["n_cad"] == 3 and all(f["ok"] for f in rc["flats"])
    control("J8-FIRST same tyre and CAD flat removed", okc, "3/3 islands; expected 4")
    rem2 = G.om(R, o) & (np.abs(R["zr"] - 2.12) < 0.002)
    S = G.sub(R, ~rem2)
    okz, rz = zsched_obj(S, o, EXPS[tk])
    control(f"J8-ZSCHED z 2.12 roads of {tk} removed ({int(rem2.sum())} roads; ruled 361)", okz, json.dumps(rz))
    # FINAL-N N-6 terminal-course controls J8-c6 .. c9
    nk0 = next(k for k, o_ in objs.items() if o_.kind == "nose")
    for cn, k, zdel, ruled in (("J8-c6", tk, EXPS[tk]["last"], "ruled 36; last 6.76"), ("J8-c7", nk0, EXPS[nk0]["last"], "last 27.40"),
                               ("J8-c8", "leg_Gear_L_Body", EXPS["leg_Gear_L_Body"]["last"], "last 3.24")):
        remk = G.om(R, objs[k]) & (np.abs(R["zr"] - zdel) < 0.002)
        okk, rk = zsched_obj(G.sub(R, ~remk), objs[k], EXPS[k])
        control(f"{cn} J8-ZSCHED the {zdel:.2f} last-course roads of {k} deleted ({int(remk.sum())} roads; {ruled})", okk, json.dumps(rk))
    i9 = int(np.flatnonzero(G.om(R, o) & (np.abs(R["zr"] - EXPS[tk]["last"]) < 0.002))[0])
    n_ = len(R["x0"])
    S = {kk: (np.r_[v, v[i9:i9 + 1]] if isinstance(v, np.ndarray) and v.shape[:1] == (n_,) else v) for kk, v in R.items()}
    S.pop("_lines", None)
    z9 = round(EXPS[tk]["last"] + ZSTEP, 4)
    for kk in ("zr", "ztop"):
        if kk in S:
            S[kk] = S[kk].copy(); S[kk][-1] = z9
    ok9, r9 = zsched_obj(S, o, EXPS[tk])
    control(f"J8-c9 J8-ZSCHED one {tk} road (row {i9}) copied to {z9:.2f}", ok9, json.dumps(r9))
    # 3: one tyre recoloured white (all courses): the tyre's xy footprint = its first-course flat swept along u over the tyre OD
    u_c, v_c, _ = o.unit(ci.centroid.x, ci.centroid.y, 0.0)
    uu, vv, _ = o.unit(xm, ym, R["ztop"])
    tw = C.TW / 2 + 0.10
    sel = G.om(R, o, TT_) & (np.abs(vv - float(v_c)) <= tw) & (np.abs(uu - float(u_c)) <= C.TR + 0.10)
    S = dict(R); S["tool"] = R["tool"].copy(); S["tool"][sel] = TW_
    okm, rm = material(S, o, masks[tk])
    control(f"J8-MATERIAL one L-wing tyre recoloured white ({int(sel.sum())} roads, v {float(v_c):+.2f})", okm,
            f"C {rm['charcoal_out']} W {rm['white_out']} void {rm['void_len']}")
    # 4: cheek hole filled
    rows = []
    fid = G.feat_id(R, "Inner wall")
    for zc in R["courses"]:
        h = G.hcourse(R, zc)
        wmid = float(zc) - h / 2 - o.oz - o.utp
        if abs(wmid) > 0.45 or not (G.om(R, o) & (R["zr"] == zc)).any():
            continue
        for s_ in (-1, 1):
            rows.append(dict(x0=o.ox, y0=o.oy + s_ * (C.CHEEK_V0 + 0.05), x1=o.ox, y1=o.oy + s_ * (C.BOSS_V1 - 0.05), ztop=float(zc),
                             h=h, w=0.42, E=0.02, feat=fid, obj=o.oids[0], tool=TW_))
    S = G.add_rows(R, rows)
    okv, rv = material(S, o, masks[tk])
    control(f"J8-MATERIAL L-wing cheek hole filled ({len(rows)} white roads, |w| <= 0.45)", okv,
            f"void {rv['void_len']} {rv['void_ex'][:1]} W {rv['white_out']}")
    # 5: drum in slot 1 (archive bytes) vs this design's masks
    if OPTS.get("drumctl"):
        prj5 = Path(OPTS["drumctl"])
        R5, objs5 = G.load(prj5, 1, inf["objects"])
        G.load_cads(prj, 1, objs5, R5, "j8-drumctl (design CAD vs archive deposit)")
        ok5, r5 = True, {}
        for k, o5 in objs5.items():
            if o5.kind == "truck":
                a, b = material(R5, o5, masks[k]); ok5 &= a; r5[k] = b
        control(f"J8-MATERIAL J-11 drum left in slot 1 ({prj5.name} sha {G.gcode_sha(prj5, 1)[:12]}) vs the Charcoal drum mask", ok5,
                "; ".join(f"{k}: C {v['charcoal_out']} W {v['white_out']} void {v.get('void_len')}" for k, v in r5.items()))
        RES["drumctl"] = r5
    else:
        info("J8 control 5", "no --drumctl given (not run)")
    if OPTS.get("nlo"):
        cdir = Path(OPTS["nlo"]) / "controls"
        cinf = json.loads((cdir / "p5_controls_info.json").read_text())
        cprj = Path(cinf["project"]);  cprj = cprj if cprj.exists() else cdir / cprj.name
        pk = next(int(k) for k, v in cinf["plates"].items() if v["var"] == "nlo140")
        Rn, objn = G.load(cprj, pk, cinf["plates"][str(pk)]["objects"])
        cpart = cad_by_ext(cprj, pk)
        nkc = next(k for k, o_ in objn.items() if o_.kind == "nose")
        okc6, rc6 = oleo_section(Rn, objn[nkc], Masks(cpart[nkc]), objn[nkc].ni)
        RES["oleo_ctl_nlo140"] = rc6
        control(f"J12-OLEO nose lower oleo O1.40 (plate {pk} nlo140, own CAD; sha {G.gcode_sha(cprj, pk)[:12]})", okc6, oleo_line(rc6))
    else:
        info("J12-OLEO control", "no --nlo given (not run)")
    RES.update(fails=FAILS, controls_broken=BAD, result="PASS" if not FAILS and not BAD else "FAIL")
    (OUT / "c31p5j8.json").write_text(json.dumps(RES, indent=1, default=str))
    print(f"SUMMARY c31p5j8: gate fails {len(FAILS)}, controls passing (BAD) {len(BAD)} -> {RES['result']}", flush=True)
    sys.exit(0 if RES["result"] == "PASS" else 1)


if __name__ == "__main__":
    main()
