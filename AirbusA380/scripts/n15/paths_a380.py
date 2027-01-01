#!/usr/bin/env python3
"""N15 P1F deposited gates not covered by the mouth/nose readers (N15-lead-final F9 and F11.3), streamed course by course.

G-NEARBED (F9, P1F only; courses Z 0.32 and 0.44). Reader = the lead's probe (reviews/lead-work/probe_nearbed_anchor.py):
  a chain is a run of consecutive extruding moves with no travel and no retraction; samples every 0.025 along it; a sample
  is backed when its distance to a prior-course extrusion centreline of any kind (object, brim, support, tower) is <= 0.25;
  the bed does not count. (1) 0 islands (every chain has backed samples); (2) every unbacked run reaching > 1.20 is anchored
  by backed samples at both ends; (3) a free tail (anchored at one end) reaches <= 1.20 and is <= 2.00 long.
  Reach = the run's max distance from prior roads. Report: every unbacked run reaching > 0.80 (N12 parity: 22 = 8 + 14).
  Controls (must fail): C-NB-ROAD2.0 a 2.0 road planted at Z 0.32 >= 3.0 from any prior road ((1)); C-NB-SPLIT a travel
  inserted mid-way along the longest Z 0.44 unbacked run (N12 chain 824, 25.15 long) ((2)/(3)); C-NB-Z0.56 the same 2.0
  road at Z 0.56 is not eligible: the ordinary G-MOUTH sag reader (no exemption) must FAIL it.
G-DRIFT (F11.3; A5 reader): every P1F road outside the nose box and the F8 masks m1, m2, m3 (body frame; a road is masked
  when it touches a box) has a point-sampled Hausdorff <= 0.050 (samples every 0.05 incl. both ends, distance to the nearest
  N12 centreline of the same course) and |dE| <= 0.002 mm filament against the N12 road it matches (E per mm x its length);
  the same both ways. Read per role and split permanent (object) / support roads. The earlier endpoint matching (max endpoint
  distance of a single N12 segment) failed every road the slicer split at a different point and is retired. Prime-tower,
  flush and wipe roads are counted per course (tower course counts equal), not matched; gap fill is counted from roads.
  Controls: C-DRIFT-T0.10 every N15 road +0.10 X must fail; C-DRIFT-OBJ-T0.10 only the permanent roads +0.10 X must fail the
  permanent-road reading.
usage: paths_a380.py N15_P1F.gcode.3mf[:plate] N12_KIT.gcode.3mf[:plate] --log F [--nearbed-only]"""
import sys, re, math, zipfile, argparse, json
from pathlib import Path
import numpy as np
import shapely
from shapely import STRtree
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "mouth"))
from common_a380 import gate, ctl, info, LOGF  # noqa: E402
import mouth_lib as M  # noqa: E402

NUM = re.compile(r"([XYZEFIJ])([-+]?(?:[0-9]*\.)?[0-9]+)")
NOSEBOX = dict(x=(21.5, 30.5), y=(-4.6, 4.6), z=(12.0, 28.6))
from p1f_mouths import boxes as _boxes  # noqa: E402
MASKS = [NOSEBOX] + [dict(x=tuple(xr), y=tuple(sorted(yr)), z=tuple(zr)) for m in ("m1", "m2", "m3") for _, xr, yr, zr in _boxes(m)]
ARCS = [0]


def open_plate(spec):
    p, _, k = spec.partition(":")
    z = zipfile.ZipFile(p)
    return z.open("Metadata/plate_%d.gcode" % int(k or 1))


def courses(fh, zmax=None):
    """yield (z_height, roads) per '; Z_HEIGHT' course. roads: list of (x0,y0,x1,y1,E,role,chain,line).
    chain = probe rule (counted from the file start): consecutive extruding moves with no travel and no retraction.
    Extruding G2/G3 arcs are taken as chords (the probe's rule) and counted in ARCS."""
    x = y = 0.0; role = ""; chain = 0; ext = False; cur = []; zcur = None; ln = 0
    for raw in fh:
        ln += 1
        s = raw.decode("ascii", "ignore")
        if s.startswith("; Z_HEIGHT:"):
            zn = round(float(s[11:]), 4)
            if zcur is not None and cur: yield zcur, cur
            if zmax is not None and zn > zmax + 1e-6: return
            zcur, cur = zn, []
            continue
        if s.startswith("; FEATURE:"): role = s[10:].strip(); continue
        if s[0] != "G": continue
        if s.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
            q = dict(NUM.findall(s.split(";", 1)[0]))
            nx, ny = float(q.get("X", x)), float(q.get("Y", y))
            e = float(q.get("E", 0.0)); moved = nx != x or ny != y
            if e > 0 and moved and s[1] != "0":
                if not ext: chain += 1
                if s[1] != "1": ARCS[0] += 1
                if zcur is not None: cur.append((x, y, nx, ny, e, role, chain, ln))
                ext = True
            elif moved or e < 0:
                ext = False
            x, y = nx, ny
        elif s.startswith(("G10", "G11")):
            ext = False
    if zcur is not None and cur: yield zcur, cur


_MPOLY = None
def masked(seg, zplate):
    """seg (n,4) plate -> bool: the road (segment, body frame) touches a mask box whose Z range holds the course mid-height"""
    global _MPOLY
    if _MPOLY is None: _MPOLY = [(shapely.box(m["x"][0], m["y"][0], m["x"][1], m["y"][1]), m["z"]) for m in MASKS]
    bz = zplate + M.DZ - 0.06
    a = M.to_body(seg[:, 0:2]); b = M.to_body(seg[:, 2:4])
    L = shapely.linestrings(np.stack([a, b], 1))
    out = np.zeros(len(seg), bool)
    for poly, zr in _MPOLY:
        if zr[0] <= bz <= zr[1]: out |= shapely.intersects(L, poly)
    return out


# ------------------------------------------------------------------------------------------------ G-NEARBED
# A18.2 F9 scope: F9 judges aircraft roads only. Subjects are the chains whose roads are neither a non-aircraft role (Support,
# Support interface, Brim, Skirt, Prime tower, Wipe, Custom) nor cradle-classified (cradle_class.classify, the A13.3 definition:
# every 0.05 sample within the Belly-cradle section (+) 0.25). A chain with any aircraft road stays a subject (mixed chains are
# counted). Backing is unchanged: every prior-course road of any kind backs (cradle roads included); 0.25 / 0.025 / 1.20 / 2.00,
# the Z 0.32 / 0.44 courses and the chain rule are unchanged. "--f9-scope all" restores the A17 reading (C-F9-SCOPE-ALL).
F9_NONAC = ("Support", "Brim", "Skirt", "Prime tower", "Wipe", "Custom")
F9_SCOPE = ["air"]
F9_CRADLE = [str(Path(__file__).resolve().parents[2] / "p1f/a15-cradle")]
F9_EXCL = []            # excluded roads of the last nearbed() call: (z, x0, y0, x1, y1, role, chain, line, is_cradle)
F9_PROJ = [None]
F9_STAT = {}            # z -> dict(chains, excluded chains, mixed chains, excluded roads by class)
_CRD = {}


def _cradle():
    d = F9_CRADLE[0]
    if d not in _CRD:
        import cradle_class as CC
        _CRD[d] = CC.Cradle(d)
    return _CRD[d]


def f9_excluded(rd, zc):
    """A18.2: set of chain ids of course zc that are not F9 subjects (scope 'air'); records the excluded roads"""
    by = {}
    for k, r in enumerate(rd): by.setdefault(r[6], []).append(k)
    if F9_SCOPE[0] == "all" or not rd:
        F9_STAT[zc] = dict(scope=F9_SCOPE[0], chains=len(by), excluded=0, mixed=0, roads={}); return set()
    seg = np.array([r[:4] for r in rd], float)
    iscr = _cradle().classify(seg, zc)[0]
    nonac = np.array([str(r[5]).startswith(F9_NONAC) for r in rd], bool)
    exr = nonac | iscr
    ex = {c for c, ks in by.items() if exr[ks].all()}
    mixed = sum(1 for c, ks in by.items() if exr[ks].any() and not exr[ks].all())
    cls = {}
    for c in ex:
        for k in by[c]:
            r = rd[k]; lab = "cradle" if (iscr[k] and not nonac[k]) else str(r[5]) + (" (cradle)" if iscr[k] else "")
            cls[lab] = cls.get(lab, 0) + 1
            F9_EXCL.append((zc, r[0], r[1], r[2], r[3], r[5], r[6], r[7], bool(iscr[k])))
    F9_STAT[zc] = dict(scope="air", chains=len(by), excluded=len(ex), mixed=mixed, roads=cls)
    return ex


def f9_sanity(spec, proj):
    """A18.2 sanity (binding): 0 excluded roads with a midpoint inside the aircraft P1F mesh section at that course (mesh = the
    project's fore-white / fore-charcoal / fore-alloy parts, section at the course mid-height); also read against the G-BRIM-KEEL
    footprint construction (caps of the course's own aircraft roads, half line width). Returns (ok, text)."""
    import trimesh
    import cradle_class as CC
    import p1f_cradle as PC
    parts = PC.read_parts(proj)
    meshes = [trimesh.Trimesh(V, F, process=False) for V, F, _ in parts.values()]
    byz = {}
    for e in F9_EXCL: byz.setdefault(e[0], []).append(e)
    # deposited aircraft footprint per course (with LINE_WIDTH) for Z <= 0.44
    fh = open_plate(spec); x = y = 0.0; role = ""; w = 0.42; zc = None; dep = {}
    for raw in fh:
        s = raw.decode("ascii", "ignore")
        if s.startswith("; Z_HEIGHT:"):
            zc = round(float(s[11:]), 4)
            if zc > 0.44 + 1e-6: break
            continue
        if s.startswith("; FEATURE:"): role = s[10:].strip(); continue
        if s.startswith("; LINE_WIDTH:"): w = float(s[13:]); continue
        if s.startswith(("G1 ", "G2 ", "G3 ", "G0 ")):
            q = dict(NUM.findall(s.split(";", 1)[0])); nx, ny = float(q.get("X", x)), float(q.get("Y", y)); e = float(q.get("E", 0.0))
            if zc is not None and e > 0 and (nx != x or ny != y) and s[1] != "0" and not role.startswith(F9_NONAC):
                dep.setdefault(zc, []).append((x, y, nx, ny, w))
            x, y = nx, ny
    fh.close()
    out = {}; ok = True
    for z in sorted(F9_STAT):
        ex = byz.get(z, [])
        sec = shapely.union_all([CC._section(m, z - 0.06 + M.DZ) for m in meshes])
        rows = dep.get(z, [])
        if rows:
            seg = np.array([r[:4] for r in rows]); iscr = _cradle().classify(seg, z)[0]
            keep = [r for r, c in zip(rows, iscr) if not c]
            a = M.to_body(np.array([r[:2] for r in keep])); b = M.to_body(np.array([r[2:4] for r in keep]))
            cap = shapely.union_all(shapely.buffer(shapely.linestrings(np.stack([a, b], 1)), np.array([r[4] for r in keep]) / 2, quad_segs=6))
        else:
            cap = shapely.Polygon()
        if ex:
            mid = M.to_body(np.array([[(e[1] + e[3]) / 2, (e[2] + e[4]) / 2] for e in ex]))
            im = shapely.contains_xy(sec, mid[:, 0], mid[:, 1]) if not sec.is_empty else np.zeros(len(ex), bool)
            ic = shapely.contains_xy(cap, mid[:, 0], mid[:, 1]) if not cap.is_empty else np.zeros(len(ex), bool)
        else:
            im = ic = np.zeros(0, bool)
        ok = ok and not im.any()
        out[z] = dict(excluded_roads=len(ex), mesh_section_mm2=round(float(sec.area), 2), in_mesh=int(im.sum()), footprint_mm2=round(float(cap.area), 2),
                      in_footprint=int(ic.sum()), first_in_mesh=[dict(role=e[5], line=e[7], cradle=e[8]) for e, f in zip(ex, im) if f][:3],
                      first_in_footprint=[dict(role=e[5], line=e[7], cradle=e[8]) for e, f in zip(ex, ic) if f][:3])
    return ok, out


def nearbed_course(prior, rd, zc, eligible=True):
    """prior: list of (x0,y0,x1,y1) of every earlier course; rd: roads of the course. Returns (islands, runs)"""
    tree = STRtree(shapely.linestrings(np.asarray(prior, float).reshape(-1, 2, 2)))
    chains = {}
    skip = f9_excluded(rd, zc)
    for r in rd:
        if r[6] not in skip: chains.setdefault(r[6], []).append(r)
    islands, runs = [], []
    for cid, rs in chains.items():
        pts, lns = [], []
        for x0, y0, x1, y1, e, role, c, ln in rs:
            L = math.hypot(x1 - x0, y1 - y0); n = max(2, int(math.ceil(L / 0.025)) + 1)
            t = np.linspace(0, 1, n)[:, None]; seg = np.array([x0, y0]) + t * np.array([x1 - x0, y1 - y0])
            if pts: seg = seg[1:]
            pts.append(seg); lns += [ln] * len(seg)
        P = np.vstack(pts); lns = np.asarray(lns)
        _, d = tree.query_nearest(shapely.points(P), return_distance=True, all_matches=False)
        d = np.asarray(d, float); bk = d <= 0.25
        step = np.r_[0.0, np.hypot(*np.diff(P, axis=0).T)]
        if not bk.any():
            islands.append(dict(z=zc, chain=cid, line=int(lns[0]), length=round(float(step.sum()), 3), xy=[round(v, 3) for v in P[0]], reach=round(float(d.max()), 3)))
            continue
        i = 0; n = len(P)
        while i < n:
            if bk[i]: i += 1; continue
            j = i
            while j < n and not bk[j]: j += 1
            a0, a1 = i > 0, j < n
            ln_ = float(step[max(i, 1):min(j + 1, n)].sum())
            k = i + int(np.argmax(d[i:j]))
            runs.append(dict(z=zc, chain=cid, line=int(lns[k]), i=i, j=j, xy=[round(v, 3) for v in P[k]], reach=round(float(d[k]), 3),
                             length=round(ln_, 3), both=a0 and a1, ends=(a0, a1), eligible=eligible))
            i = j
    return islands, runs


def nearbed_verdict(islands, runs):
    bad2 = [r for r in runs if r["reach"] > 1.20 and not r["both"]]
    bad3 = [r for r in runs if (r["ends"][0] != r["ends"][1]) and (r["reach"] > 1.20 or r["length"] > 2.00)]
    return (not islands and not bad2 and not bad3), bad2, bad3


def nearbed(spec, plant=None, split=None):
    """courses Z 0.32 and 0.44. plant: (z, [(x0,y0,x1,y1)]) planted as a new chain; split: (z, chain, arc length) -> a travel
    inserted there (the chain is split in two)."""
    fh = open_plate(spec); prior = []; islands = []; runs = []; zs = []
    del F9_EXCL[:]; F9_STAT.clear()
    for zc, rd in courses(fh, zmax=0.44):
        if plant and abs(zc - plant[0]) < 1e-4:
            rd = rd + [(a, b, c, d_, 0.01, "planted", -1, -1) for a, b, c, d_ in plant[1]]
        if split and abs(zc - split[0]) < 1e-4:
            rd = split_chain(rd, split[1], split[2])
        if any(abs(zc - zz) < 1e-4 for zz in (0.32, 0.44)):
            isl, rn = nearbed_course(prior, rd, zc); islands += isl; runs += rn; zs.append(zc)
        prior += [r[:4] for r in rd]
    fh.close()
    return islands, runs, zs


def split_chain(rd, cid, at_len):
    """insert a travel at arc length at_len along chain cid (the second half gets a new chain id)"""
    out = []; s = 0.0; done = False; new = 10 ** 7 + cid
    for r in rd:
        if r[6] != cid: out.append(r); continue
        x0, y0, x1, y1, e, role, c, ln = r; L = math.hypot(x1 - x0, y1 - y0)
        if done: out.append((x0, y0, x1, y1, e, role, new, ln)); s += L; continue
        if s + L >= at_len:
            f = (at_len - s) / L; xm, ym = x0 + f * (x1 - x0), y0 + f * (y1 - y0)
            out.append((x0, y0, xm, ym, e * f, role, c, ln)); out.append((xm, ym, x1, y1, e * (1 - f), role, new, ln)); done = True
        else: out.append(r)
        s += L
    return out


def fmt_runs(runs, n=30):
    return "; ".join("z %.2f chain %d line %d at (%.2f, %.2f) reach %.3f len %.3f ends %s" % (
        r["z"], r["chain"], r["line"], r["xy"][0], r["xy"][1], r["reach"], r["length"],
        "both" if r["both"] else ("start" if r["ends"][0] else ("end" if r["ends"][1] else "none"))) for r in runs[:n])


def far_site(spec, z_below, need=3.0, length=2.0):
    """a length-long X-road (default 2.0) whose nearest prior road (courses <= z_below) is need..need+1.0 away, inside the bed"""
    fh = open_plate(spec); prior = []
    for zc, rd in courses(fh, zmax=z_below): prior += [r[:4] for r in rd]
    fh.close()
    PR = np.asarray(prior); tree = STRtree(shapely.linestrings(PR.reshape(-1, 2, 2)))
    xs = np.r_[PR[:, 0], PR[:, 2]]; ys = np.r_[PR[:, 1], PR[:, 3]]
    for yy in np.arange(max(ys.min(), 10) + 5, min(ys.max(), 245) - 5, 1.0):
        for xx in np.arange(10.0, 245.0, 0.5):
            g = shapely.linestrings([[xx, yy], [xx + length, yy]])
            dmin = float(np.asarray(tree.query_nearest(g, return_distance=True)[1]).min())
            if need <= dmin <= need + 1.0: return xx, yy, dmin
    raise SystemExit("no control site")


def plant_gcode(spec, z, road, ztrunc):
    """G-code text of the plate truncated after course ztrunc with an Outer-wall road planted at the end of course z
    (E 0.04 per mm: E .08 on the 2.0 road as before)"""
    fh = open_plate(spec); out = []; cur = None; done = False
    Lr = math.hypot(road[2] - road[0], road[3] - road[1])
    blk = ("; FEATURE: Outer wall\n; LINE_WIDTH: 0.42\n; OBJECT_ID: 900\nG1 X%.3f Y%.3f F12000\nG1 X%.3f Y%.3f E%.4f F1200 ; F9-control planted\n"
           % (tuple(road) + (0.04 * Lr,)))
    for raw in fh:
        s = raw.decode("ascii", "ignore")
        if s.startswith("; Z_HEIGHT:"):
            zn = round(float(s[11:]), 4)
            if cur is not None and abs(cur - z) < 1e-4 and not done: out.append(blk); done = True
            if zn > ztrunc + 1e-6: break
            cur = zn
        out.append(s)
    fh.close()
    return "".join(out)


def run_nearbed(n15, n12, controls=True):
    keep = None
    for spec, lab in ((n12, "N12"), (n15, "N15")):
        ARCS[0] = 0
        isl, runs, zs = nearbed(spec)
        ok, b2, b3 = nearbed_verdict(isl, runs)
        r08 = sorted([r for r in runs if r["reach"] > 0.80], key=lambda r: (r["z"], r["chain"], r["i"]))
        per = {z: sum(1 for r in r08 if abs(r["z"] - z) < 1e-4) for z in (0.32, 0.44)}
        chs = {z: len({r["chain"] for r in runs if abs(r["z"] - z) < 1e-4}) for z in (0.32, 0.44)}
        info("%s near-bed courses %s (extruding arcs taken as chords: %d): chains with unbacked samples Z0.32 %d / Z0.44 %d; unbacked runs reaching > 0.80: %d (Z 0.32 %d, Z 0.44 %d); > 1.20: %d, of which anchored at both ends %d" % (
            lab, zs, ARCS[0], chs[0.32], chs[0.44], len(r08), per[0.32], per[0.44], sum(1 for r in runs if r["reach"] > 1.20), sum(1 for r in runs if r["reach"] > 1.20 and r["both"])))
        info("%s REPORT runs reaching > 0.80: %s" % (lab, fmt_runs(r08, 60)))
        info("%s F9 scope (A18.2) %s: per course {z: chains, excluded chains, mixed chains kept as subjects, excluded roads by class} %s" % (
            lab, F9_SCOPE[0], {z: (v["chains"], v["excluded"], v["mixed"], v["roads"]) for z, v in sorted(F9_STAT.items())}))
        if lab == "N15" and F9_SCOPE[0] == "air" and F9_PROJ[0]:
            sok, sv = f9_sanity(spec, F9_PROJ[0])
            gate("F9-SCOPE-SANITY[%s]" % lab, sok, "(A18.2, binding) excluded roads with a midpoint inside the aircraft P1F mesh section at that course (%s fore-white/-charcoal/-alloy, section at the course mid-height): %s (must be 0); against the G-BRIM-KEEL footprint construction (caps of the course's aircraft roads): %s; excluded roads per course %s; detail %s" % (
                Path(F9_PROJ[0]).name, {z: v["in_mesh"] for z, v in sv.items()}, {z: v["in_footprint"] for z, v in sv.items()}, {z: v["excluded_roads"] for z, v in sv.items()}, json.dumps(sv)))
        gate("G-NEARBED[%s]" % lab, ok, "(F9 scope %s) (1) islands %d %s; (2) runs reaching > 1.20 not anchored at both ends %d %s; (3) free tails reaching > 1.20 or longer than 2.00: %d %s" % (
            F9_SCOPE[0], len(isl), isl[:3], len(b2), fmt_runs(b2, 3), len(b3), fmt_runs(b3, 3)))
        if lab == "N15": keep = (isl, runs)
    if not controls: return
    isl, runs = keep
    # C-NB-ROAD2.0
    x0, y0, dmin = far_site(n15, 0.20)
    road = (x0, y0, x0 + 2.0, y0)
    i1, r1, _ = nearbed(n15, plant=(0.32, [road]))
    ok1, _, _ = nearbed_verdict(i1, r1)
    ctl("C-NB-ROAD2.0", ok1, "2.0 road planted at Z 0.32 from plate (%.2f, %.2f), %.2f from any prior road: islands %d %s" % (x0, y0, dmin, len(i1), i1[:2]))
    # C-NB-SPLIT: travel mid-way along the longest Z 0.44 run anchored at both ends (N12: chain 824, 25.15 long)
    lr = max([r for r in runs if abs(r["z"] - 0.44) < 1e-4 and r["both"]], key=lambda r: r["length"])
    fh = open_plate(n15); rd44 = None
    for zc, rd in courses(fh, zmax=0.44):
        if abs(zc - 0.44) < 1e-4: rd44 = rd
    fh.close()
    ch = [r for r in rd44 if r[6] == lr["chain"]]
    cum = 0.0; ns = 0; at = None; mid = (lr["i"] + lr["j"]) // 2
    for r in ch:
        L = math.hypot(r[2] - r[0], r[3] - r[1]); n = max(2, int(math.ceil(L / 0.025)) + 1); m_ = n - (1 if ns else 0)
        if ns + m_ > mid:
            k = mid - ns + (1 if ns else 0); at = cum + L * k / (n - 1); break
        ns += m_; cum += L
    i2, r2, _ = nearbed(n15, split=(0.44, lr["chain"], at))
    ok2, b2, b3 = nearbed_verdict(i2, r2)
    tails = [r for r in r2 if abs(r["z"] - 0.44) < 1e-4 and r["ends"][0] != r["ends"][1] and r["chain"] in (lr["chain"], 10 ** 7 + lr["chain"])]
    ctl("C-NB-SPLIT", ok2, "travel at arc %.2f of chain %d (its unbacked run: reach %.3f, length %.3f, line %d): free tails %s; (2) fails %d, (3) fails %d" % (
        at, lr["chain"], lr["reach"], lr["length"], lr["line"], fmt_runs(tails, 3), len(b2), len(b3)))
    # C-NB-Z0.56: the same planted road at Z 0.56 is not eligible -> ordinary G-MOUTH sag rule (no near-bed exemption) must fail
    c_nb_z056(n15)


def c_nb_z056(n15):
    """C-NB-Z0.56 as written (the same 2.0 road at Z 0.56; the G-MOUTH sag reader must FAIL it) and, because that reader
    only reads runs >= 4.0 long (sag_capsules: L >= 4 and a deep span >= 4.0 beyond 1.5 of prior roads), C-NB-Z0.56-L6.0:
    a 6.0 road at Z 0.56, >= 3.0 from any prior road (A5 deviation, reported; DISPUTE-8)."""
    for lab, Lr in (("C-NB-Z0.56", 2.0), ("C-NB-Z0.56-L6.0", 6.0)):
        x5, y5, d5 = far_site(n15, 0.44, length=Lr)
        road5 = (x5, y5, x5 + Lr, y5)
        t = plant_gcode(n15, 0.56, road5, 0.68)
        rows = M.run_sag(t)
        hit = [d for d in rows if d["status"] == "FAIL" and abs(d["z"] - 0.56) < 1e-3 and x5 - 0.3 <= d["xy"][0] <= x5 + Lr + 0.3 and abs(d["xy"][1] - y5) <= 0.3]
        base = [d for d in rows if d["status"] == "FAIL"]
        ctl(lab, not hit, "%.1f Outer-wall road planted at Z 0.56 from plate (%.2f, %.2f), %.2f from any prior road; G-MOUTH sag reader (.46 .006 0 -1 0 0 0 1 1, courses <= 0.68; reads runs >= 4.0 only): FAIL rows on the planted road %d %s (G-MOUTH new non-exempt FAIL); all FAIL rows %d" % (
            Lr, x5, y5, d5, len(hit), [(d["z"], d["xy"], d["kind"], d["max"], d["deep"]) for d in hit[:2]], len(base)))


# ------------------------------------------------------------------------------------------------ G-DRIFT
SKIPM = ("Prime tower", "Flush", "Wipe", "Custom")


DRIFT_JSON = [None]
SUPPORT = ("Support",)     # Support, Support interface, Support transition: removed after printing (not permanent roads)


def _hd_dir(X, Y, step=0.05):
    """directed point-sampled Hausdorff of every road of X (n,5) to the road set Y of the same course: samples every <= step
    along each road incl. both ends; per-road max distance to the nearest Y centreline. Also per-road filament reference: the
    Y road nearest the road midpoint gives E per mm; dE = |E_X - (E_Y / L_Y) * L_X|."""
    Ys = shapely.linestrings(Y[:, :4].reshape(-1, 2, 2)); tree = STRtree(Ys)
    L = np.hypot(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1]); n = np.maximum(2, np.ceil(L / step).astype(int) + 1)
    own = np.repeat(np.arange(len(X)), n); t = np.concatenate([np.linspace(0.0, 1.0, k) for k in n])
    P = np.c_[X[own, 0] + t * (X[own, 2] - X[own, 0]), X[own, 1] + t * (X[own, 3] - X[own, 1])]
    ii, d = tree.query_nearest(shapely.points(P), return_distance=True, all_matches=False)
    dd = np.zeros(len(P)); dd[ii[0]] = d
    h = np.zeros(len(X)); np.maximum.at(h, own, dd)
    mid = shapely.points(0.5 * (X[:, 0] + X[:, 2]), 0.5 * (X[:, 1] + X[:, 3]))
    jj = tree.query_nearest(mid, all_matches=False)
    k = np.zeros(len(X), int); k[jj[0]] = jj[1]
    LY = np.hypot(Y[k, 2] - Y[k, 0], Y[k, 3] - Y[k, 1])
    dE = np.abs(X[:, 4] - Y[k, 4] / np.maximum(LY, 1e-9) * L)
    return h, dE


def drift(n15, n12, dx=0.0, label="G-DRIFT", quiet=False, dx_roles=None):
    """F11.3 drift (A5 reader): every P1F road outside the nose box and m1/m2/m3 (prime tower/flush/wipe counted, not
    matched) has a point-sampled Hausdorff <= 0.050 to the N12 roads of the same course and |dE| <= 0.002 mm filament against
    the N12 road it matches (E per mm x its length, so a road split differently is compared on the same length); and every
    N12 road outside the masks reads the same way against N15. Results are kept per role and split permanent (object) /
    support roads. dx: translate N15 roads +dx X (dx_roles: only roads whose role starts with one of these, else all)."""
    fa, fb = open_plate(n15), open_plate(n12)
    ga, gb = courses(fa), courses(fb)
    tcz = [0, 0]; tower = []; gap = [0, 0]; ncourse = 0; un = []; FAILS = []; SUPF = []
    from collections import defaultdict
    st = defaultdict(lambda: dict(n=0, bad=0, ebad=0, h=0.0, e=0.0, ex=[], eex=[]))
    while True:
        a = next(ga, None); b = next(gb, None)
        if a is None or b is None:
            if (a is None) != (b is None): un.append(("course count differs", a and a[0], b and b[0]))
            break
        za, ra = a; zb, rb = b
        if abs(za - zb) > 1e-4: un.append(("course z", za, zb)); break
        ncourse += 1
        ta = sum(1 for r in ra if r[5].startswith(SKIPM[0])); tb = sum(1 for r in rb if r[5].startswith(SKIPM[0]))
        tcz[0] += ta > 0; tcz[1] += tb > 0
        if ta != tb: tower.append((za, ta, tb))
        gap[0] += sum(1 for r in ra if r[5].startswith("Gap")); gap[1] += sum(1 for r in rb if r[5].startswith("Gap"))
        ra = [r for r in ra if not r[5].startswith(SKIPM)]; rb = [r for r in rb if not r[5].startswith(SKIPM)]
        A = np.array([r[:5] for r in ra], float).reshape(-1, 5); B = np.array([r[:5] for r in rb], float).reshape(-1, 5)
        roA = np.array([r[5] for r in ra]); roB = np.array([r[5] for r in rb])
        if dx:
            sel = np.ones(len(A), bool) if dx_roles is None else np.array([r.startswith(dx_roles) for r in roA], bool)
            A[np.ix_(sel, [0, 2])] += dx
        ka = ~masked(A[:, :4], za) if len(A) else np.zeros(0, bool); kb = ~masked(B[:, :4], zb) if len(B) else np.zeros(0, bool)
        for X, Y, ro, kx, side in ((A, B, roA, ka, "N15"), (B, A, roB, kb, "N12")):
            if not kx.any(): continue
            if not len(Y):
                un.append((side, za, "no roads on the other side")); continue
            Xk = X[kx]; rk = ro[kx]
            h, dE = _hd_dir(Xk, Y)
            perm = ~np.array([r.startswith(SUPPORT) for r in rk], bool)
            fall = np.where((h > 0.050) | (dE > 0.002))[0] if not quiet else np.zeros(0, int)
            if len(fall):
                mid = M.to_body(np.c_[0.5 * (Xk[fall, 0] + Xk[fall, 2]), 0.5 * (Xk[fall, 1] + Xk[fall, 3])])
                bz = za + M.DZ - 0.06
                dm = np.full(len(fall), 1e9)
                for m_ in MASKS:
                    poly = shapely.box(m_["x"][0], m_["y"][0], m_["x"][1], m_["y"][1])
                    dxy = np.asarray(shapely.distance(poly, shapely.points(mid)))
                    dz = max(0.0, m_["z"][0] - bz, bz - m_["z"][1])
                    dm = np.minimum(dm, np.hypot(dxy, dz))
                sp_ = ~perm[fall]
                if sp_.any():
                    SUPF.append(np.c_[np.full(int(sp_.sum()), 0 if side == "N15" else 1), mid[sp_], np.full(int(sp_.sum()), bz), h[fall][sp_], dm[sp_],
                                      np.array([r.startswith("Support interface") for r in rk[fall][sp_]], float)])
                pk = np.where(~sp_)[0]
                fi = fall[pk]; mid = mid[pk]; dm = dm[pk]
                for q, j in enumerate(fi):
                    FAILS.append(dict(side=side, role=str(rk[j]), z=round(float(za), 2), body=[round(float(mid[q, 0]), 2), round(float(mid[q, 1]), 2), round(float(bz), 2)],
                                      L=round(float(np.hypot(Xk[j, 2] - Xk[j, 0], Xk[j, 3] - Xk[j, 1])), 3), h=round(float(h[j]), 4), dE=round(float(dE[j]), 5), E=round(float(Xk[j, 4]), 5),
                                      dmask=round(float(dm[q]), 2)))
            for role in np.unique(rk):
                m = rk == role; s_ = st[(side, str(role))]
                s_["n"] += int(m.sum()); hb = h[m] > 0.050; eb = (~hb) & (dE[m] > 0.002)
                s_["bad"] += int(hb.sum()); s_["ebad"] += int(eb.sum())
                s_["h"] = max(s_["h"], float(h[m].max())); s_["e"] = max(s_["e"], float(dE[m][~hb].max()) if (~hb).any() else 0.0)
                if hb.any() and len(s_["ex"]) < 6:
                    q = np.where(m)[0][np.argmax(h[m])]
                    s_["ex"].append((za, [round(v, 2) for v in M.to_body([Xk[q, :2]])[0]], round(float(h[q]), 3)))
                if eb.any() and len(s_["eex"]) < 6:
                    q = np.where(m)[0][np.where(eb)[0][np.argmax(dE[m][eb])]]
                    s_["eex"].append((za, [round(v, 2) for v in M.to_body([Xk[q, :2]])[0]], round(float(Xk[q, 4]), 5), round(float(dE[q]), 5)))
    fa.close(); fb.close()
    raft = [cfg(n15, "raft_layers"), cfg(n12, "raft_layers")]
    def part(sup):
        keys = [k for k in st if k[1].startswith(SUPPORT) == sup]
        return dict(n=sum(st[k]["n"] for k in keys), bad=sum(st[k]["bad"] for k in keys), ebad=sum(st[k]["ebad"] for k in keys),
                    h=max([st[k]["h"] for k in keys] or [0.0]), e=max([st[k]["e"] for k in keys] or [0.0]))
    po, ps = part(False), part(True)
    ok_o = po["bad"] == 0 and po["ebad"] == 0; ok_s = ps["bad"] == 0 and ps["ebad"] == 0
    ok = ok_o and ok_s and not un and raft[0] == raft[1] and tcz[0] == tcz[1]
    if not quiet:
        for k in sorted(st):
            s_ = st[k]
            info("%s %s %-26s roads %7d: Hausdorff max %.4f, > 0.050: %6d %s; |dE| max %.5f, > 0.002: %d %s" % (
                label, k[0], k[1], s_["n"], s_["h"], s_["bad"], s_["ex"][:3], s_["e"], s_["ebad"], s_["eex"][:3]))
        info("%s: %d courses; gap fill roads N15 %d / N12 %d; raft_layers %s / %s; tower courses %d / %d; tower road counts differ on %d courses %s; structural %s" % (
            label, ncourse, gap[0], gap[1], raft[0], raft[1], tcz[0], tcz[1], len(tower), tower[:4], un[:4]))
    if not quiet and FAILS:
        bins = [(0, 1), (1, 3), (3, 10), (10, 1e9)]
        for side in ("N15", "N12"):
            F = [f for f in FAILS if f["side"] == side]
            info("%s %s permanent roads failing (H > 0.050 or |dE| > 0.002) by 3D distance from the nearest mask box: %s; |dE|-only %d" % (
                label, side, ", ".join("%g-%g: %d" % (a_, b_, sum(1 for f in F if a_ <= f["dmask"] < b_)) for a_, b_ in bins),
                sum(1 for f in F if f["h"] <= 0.050)))
            far = sorted([f for f in F if f["dmask"] >= 3.0], key=lambda f: -f["h"])
            info("%s %s permanent failing roads >= 3.0 from any mask box: %d, e.g. %s" % (label, side, len(far), [(f["role"], f["z"], f["body"], f["L"], f["h"], f["dE"]) for f in far[:8]]))
        if DRIFT_JSON[0]: Path(DRIFT_JSON[0]).write_text(json.dumps(FAILS))
    if not quiet and SUPF:
        S_ = np.concatenate(SUPF)          # side, bodyX, bodyY, bodyZ, H, dmask, is_interface
        if DRIFT_JSON[0]: np.save(str(DRIFT_JSON[0]).replace(".json", "-support.npy"), S_)
        for sd, side in ((0, "N15"), (1, "N12")):
            T = S_[S_[:, 0] == sd]
            if not len(T): continue
            info("%s %s support roads failing (H > 0.050): %d (interface %d); in any F11.3 mask box 0 (masked roads are not read); 3D distance from the nearest mask box: %s" % (
                label, side, len(T), int(T[:, 6].sum()), ", ".join("%g-%g: %d" % (a_, b_, int(((T[:, 5] >= a_) & (T[:, 5] < b_)).sum())) for a_, b_ in ((0, 1), (1, 3), (3, 10), (10, 30), (30, 1e9)))))
            info("%s %s support failing by H: %s; body Z %.2f-%.2f" % (label, side, ", ".join("%g-%g: %d" % (a_, b_, int(((T[:, 4] > a_) & (T[:, 4] <= b_)).sum())) for a_, b_ in ((0.05, 0.2), (0.2, 0.5), (0.5, 1.0), (1.0, 3.0))), T[:, 3].min(), T[:, 3].max()))
            xb = np.floor(T[:, 1] / 20.0) * 20
            rows = []
            for x0 in np.unique(xb):
                u = T[xb == x0]
                rows.append("X %d-%d: %d (max %.2f; Y %.1f..%.1f; Z %.1f-%.1f)" % (x0, x0 + 20, len(u), u[:, 4].max(), u[:, 2].min(), u[:, 2].max(), u[:, 3].min(), u[:, 3].max()))
            info("%s %s support failing by body X (20 mm bins): %s" % (label, side, "; ".join(rows)))
    return ok, dict(o=po, s=ps, ok_o=ok_o, ok_s=ok_s, un=un, tower=tower, gap=gap, raft=raft, tcz=tcz, fails=FAILS, st=dict(st))


def cfg(spec, key):
    fh = open_plate(spec)
    for i, raw in enumerate(fh):
        s = raw.decode("ascii", "ignore")
        if s.startswith("; %s = " % key): fh.close(); return s.split("=", 1)[1].strip()
        if i > 5000: break
    fh.close(); return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("n15"); ap.add_argument("n12"); ap.add_argument("--log")
    ap.add_argument("--nearbed-only", action="store_true"); ap.add_argument("--drift-only", action="store_true"); ap.add_argument("--no-controls", action="store_true")
    ap.add_argument("--z056-only", action="store_true"); ap.add_argument("--drift-json"); ap.add_argument("--self-check", action="store_true")
    ap.add_argument("--f9-scope", choices=("air", "all"), default="air", help="A18.2: F9 subjects = aircraft chains (default) or every chain (C-F9-SCOPE-ALL)")
    ap.add_argument("--f9-cradle", default=F9_CRADLE[0]); ap.add_argument("--f9-proj", help="P1F project for the A18.2 sanity count (aircraft mesh section)")
    a = ap.parse_args()
    F9_SCOPE[0] = a.f9_scope; F9_CRADLE[0] = a.f9_cradle; F9_PROJ[0] = a.f9_proj
    if a.log: LOGF[0] = a.log; open(a.log, "w").close()
    DRIFT_JSON[0] = a.drift_json
    if a.z056_only:
        c_nb_z056(a.n15); sys.exit(0)
    info("N15 P1F %s; N12 P1F %s; masks (body) %s" % (a.n15, a.n12, MASKS))
    if not a.drift_only:
        run_nearbed(a.n15, a.n12, controls=not a.no_controls)
    if not a.nearbed_only:
        ok, d = drift(a.n15, a.n12)
        o, sp = d["o"], d["s"]
        gate("G-DRIFT", ok, "P1F roads outside the nose box and m1/m2/m3 vs N12 (point-sampled Hausdorff every 0.05 to the same-course road set, both directions; |dE| per matched road on its length): permanent (object) roads %d: > 0.050 %d (max %.4f), |dE| > 0.002 %d (max %.5f) -> %s; support roads (Support/interface, tree(auto), removed after printing) %d: > 0.050 %d (max %.4f), |dE| > 0.002 %d (max %.5f) -> %s; raft_layers %s / %s, tower courses %d / %d; gap fill roads N15 %d / N12 %d; structural %s" % (
            o["n"], o["bad"], o["h"], o["ebad"], o["e"], "PASS" if d["ok_o"] else "FAIL", sp["n"], sp["bad"], sp["h"], sp["ebad"], sp["e"], "PASS" if d["ok_s"] else "FAIL",
            d["raft"][0], d["raft"][1], d["tcz"][0], d["tcz"][1], d["gap"][0], d["gap"][1], d["un"][:3] or "equal"))
        clean = sorted(k[1] for k in d["st"] if k[0] == "N15" and not k[1].startswith(SUPPORT) and d["st"][k]["bad"] == 0 and d["st"][k]["ebad"] == 0
                       and d["st"][("N12", k[1])]["bad"] == 0 and d["st"][("N12", k[1])]["ebad"] == 0)
        cs = lambda dd: (sum(dd["st"][(sd, r)]["bad"] + dd["st"][(sd, r)]["ebad"] for sd in ("N15", "N12") for r in clean if (sd, r) in dd["st"]),
                         max(dd["st"][(sd, r)]["h"] for sd in ("N15", "N12") for r in clean if (sd, r) in dd["st"]),
                         sum(dd["st"][(sd, r)]["n"] for sd in ("N15", "N12") for r in clean if (sd, r) in dd["st"]))
        c0 = cs(d)
        info("G-DRIFT candidate-clean roles (0 failing on both sides, used to show the controls discriminate): %s; failing %d of %d roads, max H %.4f" % (clean, c0[0], c0[2], c0[1]))
        if not a.no_controls:
            ok2, d2 = drift(a.n15, a.n12, dx=0.10, label="C-DRIFT-T0.10", quiet=True)
            c2 = cs(d2)
            ctl("C-DRIFT-T0.10", ok2 or c2[0] == 0, "F11.3 control, a 0.10 translation of an unchanged object (P1F object id 500, every N15 road +0.10 X): the gate fails AND the candidate-clean roles go from %d to %d failing of %d (max H %.4f -> %.4f, limit 0.050); permanent > 0.050 %d (max %.4f), support > 0.050 %d" % (
                c0[0], c2[0], c2[2], c0[1], c2[1], d2["o"]["bad"], d2["o"]["h"], d2["s"]["bad"]))
            ok3, d3 = drift(a.n15, a.n12, dx=0.10, label="C-DRIFT-OBJ-T0.10", quiet=True, dx_roles=("Outer wall", "Inner wall", "Sparse infill", "Internal solid infill", "Top surface", "Bottom surface", "Overhang wall", "Bridge", "Floating vertical shell", "Gap infill", "Brim"))
            c3 = cs(d3)
            ctl("C-DRIFT-OBJ-T0.10", d3["ok_o"] or c3[0] == 0, "only the permanent (object) roads +0.10 X, support untouched: the permanent reading fails AND the candidate-clean roles go from %d to %d failing (max H %.4f -> %.4f); permanent partition > 0.050 %d (max %.4f)" % (
                c0[0], c3[0], c0[1], c3[1], d3["o"]["bad"], d3["o"]["h"]))
        if a.self_check:
            ok4, d4 = drift(a.n12, a.n12, label="S-DRIFT-SELF", quiet=True)
            info("S-DRIFT-SELF (reader sanity, not a negative control): N12 P1F against itself -> %s: permanent > 0.050 %d, |dE| %d (max H %.4f); support > 0.050 %d; structural %s" % (
                "PASS" if ok4 else "FAIL", d4["o"]["bad"], d4["o"]["ebad"], d4["o"]["h"], d4["s"]["bad"], d4["un"][:3] or "equal"))
