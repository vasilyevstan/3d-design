#!/usr/bin/env python3
"""N10 G0: WR and BR split-bogie captive-eye pivot screen on DEPOSITED paths (lead ruling N10 §3, §7).

Builds the real 1:200 parts in their print orientations (n10_g0_geom), slices them on the P2S profile
(0.4 nozzle, 0.20 first layer then 0.12, Arachne, PLA Basic) with the Bambu Studio CLI, reconstructs the
positive-E bead capsules per object and layer (challenger coupon method) and runs G-FIT, G-CAP, G-R,
G-STOP and G-FREE, each with an in-domain deposited control that must FAIL. Exit 1 on any failure.
usage: n10_g0_screen.py OUT PROFILE_DIR [--hand R] [--measure-only]
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n10_g0_geom as G                     # noqa: E402
from l2_probe import arc                    # noqa: E402

BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
FIL_AREA = math.pi * (1.75 / 2) ** 2
RHO = 1.26e-3                               # g/mm3, PLA Basic profile density 1.26
MU, RG_MIN = 0.40, 3.0
PROTECT_PID = 92586


def variants(hand, trims=None, fbias=""):
    """Objects on the screen plate: (name, gear, kind, which, side, params).
    trims: per-gear CAD stop trim (deg); fbias: gears whose stop/free controls sit on the bias-fallback geometry."""
    sA, sB = G.side_signs(hand)
    trims = trims or {}
    out = []
    for gear in "WB":
        P = lambda **k: G.params(gear, **dict(dict(stop_trim=trims.get(gear, 0.0)), **k))
        cf = dict(pin_off=2.60, bias=1.0) if gear in fbias else {}
        out += [(f"{gear}-A", gear, "half", "A", sA, P()), (f"{gear}-B", gear, "half", "B", sB, P()),
                (f"{gear}-A-stopctl", gear, "half", "A", sA, P(pad_extra=0.30, **cf)),
                (f"{gear}-A-freectl", gear, "half", "A", sA, P(closed=True, **cf)),
                (f"{gear}-A-F260", gear, "half", "A", sA, P(pin_off=2.60, bias=1.0)),
                (f"{gear}-B-F260", gear, "half", "B", sB, P(pin_off=2.60, bias=1.0)),
                (f"{gear}-P", gear, "paddle", None, None, P()),
                (f"{gear}-P-F284", gear, "paddle", None, None, P(eye_d=2.84)),
                (f"{gear}-P-fitctl250", gear, "paddle", None, None, P(eye_d=2.50)),
                (f"{gear}-P-capctl", gear, "paddle", None, None, P(eye_cut=1.0)),
                (f"{gear}-P-F260", gear, "paddle", None, None, P(pin_off=2.60))]
    return out


def layout(objs):
    pos = {}
    cols = [32, 70, 108, 146, 184, 222]
    row_y = {("W", "half"): 30, ("B", "half"): 62, ("W", "paddle"): 98, ("B", "paddle"): 128}
    cnt = {}
    for name, gear, kind, *_ in objs:
        k = (gear, kind)
        i = cnt.get(k, 0); cnt[k] = i + 1
        pos[name] = (cols[i], row_y[k] + (0 if kind == "half" else 0))
    return pos


def log(msg, R):
    line = "g0 %s %s" % (time.strftime("%H:%M"), msg)
    print(line, flush=True)
    with open(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/gear") / "progress.log", "a") as f:
        f.write(line + "\n")


def build(out, profile, hand, trims=None, fbias=""):
    out.mkdir(parents=True, exist_ok=True)
    objs = variants(hand, trims, fbias)
    pos = layout(objs)
    plate, meta = [], {}
    for i, (name, gear, kind, which, s, p) in enumerate(objs):
        cx, cy = pos[name]
        m = G.half(p, which, s, cx, cy) if kind == "half" else G.paddle(p, cx, cy)
        path = out / f"{name}.stl"
        t = G.mesh_out(m, path)
        bb = t.bounds
        meta[name] = dict(gear=gear, kind=kind, which=which, s=s, cx=cx, cy=cy, bbox=bb.tolist(),
                          params={k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in p.items()},
                          cad_volume=float(m.volume()))
        plate.append(dict(path=str(path), count=1, filaments=[1], assemble_index=[i + 1]))
    (out / "plates.json").write_text(json.dumps(dict(plates=[dict(plate_name="N10 G0 pivot screen",
                                                                  need_arrange=False, objects=plate)])))
    (out / "objects.json").write_text(json.dumps(meta, indent=1))
    for n in ("machine.json", "process.json", "f1.json"):
        shutil.copy(profile / n, out / n)
    pids = []
    for label, cmd in [
        ("assemble", ["--load-settings", "machine.json;process.json", "--load-filaments", "f1.json",
                      "--load-assemble-list", "plates.json", "--arrange", "0", "--orient", "0",
                      "--export-3mf", str(out / "assembled.3mf")]),
        ("slice", ["--slice", "0", "--export-3mf", str(out / "sliced.3mf"), str(out / "assembled.3mf")])]:
        with open(out / f"{label}.log", "wb") as lf:
            pr = subprocess.Popen([BS, *cmd], cwd=out, stdout=lf, stderr=subprocess.STDOUT)
            pids.append(pr.pid)
            rc = pr.wait()
        if rc:
            raise RuntimeError(f"{label} rc {rc}: " + (out / f"{label}.log").read_text(errors="replace")[-2000:])
    (out / "slicer_pids.json").write_text(json.dumps(pids))
    clean_tmp(pids, out)
    return meta


def clean_tmp(pids, out):
    """Delete only leaf folders $TMPDIR/bamboo_model/<date>/<time>#<pid>#<n> of slicer PIDs started here and exited."""
    root = Path(os.environ.get("TMPDIR", "")) / "bamboo_model"
    done = []
    if not root.is_dir():
        return
    date_dir = root / time.strftime("%a_%b_%d")
    for pid in pids:
        if pid == PROTECT_PID or subprocess.run(["ps", "-p", str(pid)], capture_output=True).returncode == 0:
            continue
        if not date_dir.is_dir():
            continue
        for leaf in date_dir.iterdir():
            if re.fullmatch(r"[^#/]+#%d#\d+" % pid, leaf.name) and leaf.is_dir():
                shutil.rmtree(leaf); done.append(str(leaf))
    (out / "tmp_cleaned.json").write_text(json.dumps(done, indent=1))


# ---------------------------------------------------------------- deposits
def read_deposits(out, meta):
    with zipfile.ZipFile(out / "sliced.3mf") as f:
        raw = f.read("Metadata/plate_1.gcode")
    boxes = {n: (np.array(m["bbox"][0][:2]) - 0.8, np.array(m["bbox"][1][:2]) + 0.8) for n, m in meta.items()}
    caps, mass = {}, {n: [0.0, np.zeros(3)] for n in meta}
    z = h = w = 0.0; E = 0.0; rel = True; xy = np.zeros(2); role = ""
    for line in raw.decode().splitlines():
        if line.startswith("; Z_HEIGHT:"): z = float(line.split(":")[1]); continue
        if line.startswith("; LAYER_HEIGHT:"): h = float(line.split(":")[1]); continue
        if line.startswith("; LINE_WIDTH:"): w = float(line.split(":")[1]); continue
        if line.startswith("; FEATURE:"): role = line.split(":", 1)[1].strip().lower(); continue
        line = line.split(";", 1)[0].strip()
        if not line: continue
        cmd = line.split()[0]
        if cmd in ("M82", "M83"): rel = cmd == "M83"; continue
        if cmd not in ("G0", "G1", "G2", "G3", "G92"): continue
        vals = {k: float(v) for k, v in re.findall(r"([XYIJE])\s*(-?\d*\.?\d+)", line)}
        if cmd == "G92":
            if "E" in vals: E = vals["E"]
            continue
        end = np.array([vals.get(k, xy[i]) for i, k in enumerate("XY")])
        e = vals.get("E", 0.) if rel else vals.get("E", E) - E
        if "E" in vals and not rel: E = vals["E"]
        if e > 0 and w > 0 and z > 0 and role and not any(k in role for k in ("prime", "skirt", "brim", "support", "wipe")):
            if cmd in ("G2", "G3") and ("I" in vals or "J" in vals):
                path = arc(xy, end, vals, 1 if cmd == "G3" else -1)
            else:
                path = np.array([xy, end])
            sl = np.linalg.norm(np.diff(path, axis=0), axis=1)
            if sl.sum() <= 1e-6:                            # unretract / prime in place: not a deposit
                xy = end
                continue
            mid = ((path[:-1] + path[1:]) / 2 * sl[:, None]).sum(0) / sl.sum()   # length-weighted path centroid
            for n, (lo, hi) in boxes.items():
                if np.all(mid >= lo) and np.all(mid <= hi):
                    caps.setdefault(n, {}).setdefault((round(z, 3), round(h, 3)), []).append(
                        sh.buffer(LineString(path), w / 2, quad_segs=16))
                    v = e * FIL_AREA
                    mass[n][0] += v
                    mass[n][1] += v * np.array([mid[0], mid[1], z - h / 2])
                    break
        xy = end
    layers = {n: {k: sh.union_all(v) for k, v in sorted(d.items())} for n, d in caps.items()}
    return hashlib.sha256(raw).hexdigest(), layers, mass


def covers(g, pt):
    return g.covers(Point(pt))


def hole_ring(g, c):
    for q in sh.get_parts(g):
        for ring in q.interiors:
            if Polygon(ring).covers(Point(c)):
                return ring
    return None


def comp_at(g, c):
    for q in sh.get_parts(g):
        if q.covers(Point(c)):
            return q
    return None


def eye_layers(L, c):
    rows = []
    for (z, h), g in L.items():
        ring = hole_ring(g, c)
        if ring is None:
            rows.append(dict(z=z, h=h, closed=False)); continue
        P = Polygon(ring); cen = np.array(P.centroid.coords[0])
        pts = np.asarray(ring.coords)
        rows.append(dict(z=z, h=h, closed=True, r_in=float(ring.distance(Point(c))),
                         r_out=float(np.linalg.norm(pts - c, axis=1).max()), centre=cen.tolist(),
                         r_eq=float(math.sqrt(P.area / math.pi))))
    return rows


def axle_layers(L, c, zlo):
    rows = []
    for (z, h), g in L.items():
        if z - h < zlo - 1e-6: continue
        q = comp_at(g, c)
        if q is None or q.area > 8.0: continue                 # merged with the beam: not a free axle layer
        pts = np.asarray(q.exterior.coords)
        rows.append(dict(z=z, h=h, r_in=float(LineString(q.exterior).distance(Point(c))),
                         r_out=float(np.linalg.norm(pts - c, axis=1).max()),
                         centre=list(q.centroid.coords[0])))
    return rows


def top_at(L, pt):
    zs = [z for (z, h), g in L.items() if g.covers(Point(pt))]
    return max(zs) if zs else None


def fit(meta, layers, pname, aname, bname):
    pm, am, bm = meta[pname], meta[aname], meta[bname]
    p = pm["params"]
    ce = np.array([pm["cx"], pm["cy"]]); ca = np.array([am["cx"], am["cy"]])
    eyes = eye_layers(layers[pname], ce)
    t_dep = max(z for z, h in layers[pname])
    sA = am["s"]; sB = bm["s"]
    probe_pocket = lambda m: (m["cx"], m["cy"] + m["s"] * -1.95)
    probe_mate = lambda m: (m["cx"] + (m["params"]["axles"][0] - m["params"]["pin_off"]) + 1.0, m["cy"])
    A_pk, A_top = top_at(layers[aname], probe_pocket(am)), top_at(layers[aname], probe_mate(am))
    B_pk, B_top = top_at(layers[bname], probe_pocket(bm)), top_at(layers[bname], probe_mate(bm))
    axial_total = (A_top - A_pk) + (B_top - B_pk) - t_dep
    axles = axle_layers(layers[aname], ca, A_pk + 0.001)
    rel = axial_total / 2
    rows = []
    for e in eyes:
        if not e["closed"]: continue
        u0, u1 = rel + e["z"] - e["h"], rel + e["z"]
        pair = [a for a in axles if min(u1, a["z"] - A_pk) - max(u0, a["z"] - a["h"] - A_pk) > 0.01]
        if not pair: continue
        rows.append(dict(z=e["z"], u=[u0, u1], cons=e["r_in"] - max(a["r_out"] for a in pair),
                         upper=e["r_out"] - min(a["r_in"] for a in pair), eye_r_out=e["r_out"], eye_r_in=e["r_in"],
                         pin_r_out=max(a["r_out"] for a in pair), pin_r_in=min(a["r_in"] for a in pair)))
    zs = sorted(r["z"] for r in rows)
    gated = [r for r in rows if r["z"] >= 0.36 and r["z"] <= t_dep - 0.12 + 1e-6]   # coupon: skip entry/top planes
    n = len(gated)
    bands = {}
    for name, sub in (("lower", gated[: n // 3]), ("middle", gated[n // 3: 2 * n // 3]), ("upper", gated[2 * n // 3:])):
        if sub:
            bands[name] = dict(z=[sub[0]["z"], sub[-1]["z"]], cons=min(r["cons"] for r in sub),
                               upper=max(r["upper"] for r in sub))
    allrows = dict(first=[r for r in rows if r["z"] < 0.36], top=[r for r in rows if r["z"] > t_dep - 0.12 + 1e-6])
    res = dict(paddle=pname, axle=aname, eye_d=p["eye_d"], n_eye_layers=len(eyes), n_axle_layers=len(axles),
               paddle_t_dep=t_dep, A_pocket=A_pk, A_top=A_top, B_pocket=B_pk, B_top=B_top,
               axial_total=axial_total, axial_side=axial_total / 2,
               radial_cons=min(r["cons"] for r in gated) if gated else None,
               radial_upper=max(r["upper"] for r in gated) if gated else None,
               eye_r_max=max(r["eye_r_out"] for r in gated) if gated else None,
               eye_r_mean=float(np.mean([e["r_eq"] for e in eyes if e["closed"]])) if eyes else None,
               axle_r_mean=float(np.mean([(a["r_in"] + a["r_out"]) / 2 for a in axles])) if axles else None,
               eye_centre=np.mean([e["centre"] for e in eyes if e["closed"]], axis=0).tolist() if any(
                   e["closed"] for e in eyes) else ce.tolist(),
               axle_centre=np.mean([a["centre"] for a in axles], axis=0).tolist() if axles else ca.tolist(),
               bands=bands, excluded_layers=allrows, layers=rows)
    ok = (res["radial_cons"] is not None and res["radial_cons"] >= 0.08 and res["radial_upper"] <= 0.20
          and 0.08 <= res["axial_side"] <= 0.25)
    return ok, res


def capture(meta, layers, pname):
    pm = meta[pname]; c = np.array([pm["cx"], pm["cy"]])
    closed_all, esc, per = True, 0, []
    for (z, h), g in layers[pname].items():
        ring = hole_ring(g, c)
        closed = ring is not None
        closed_all &= closed
        n_esc = 0
        for phi in np.arange(0, 360, 0.5):
            ray = LineString([c, c + 40 * np.array([math.cos(math.radians(phi)), math.sin(math.radians(phi))])])
            if not ray.intersects(g):
                n_esc += 1
        esc += n_esc
        wall = 0.0
        if closed:
            q = next(q for q in sh.get_parts(g) if any(Polygon(r).covers(Point(c)) for r in q.interiors))
            wall = float(q.exterior.distance(ring))
        per.append(dict(z=z, closed=closed, escape_dirs=n_esc, min_wall=wall))
    return closed_all and esc == 0, dict(paddle=pname, all_closed=closed_all, escape_dirs_total=esc, layers=per)


def to_b(meta, name, pts):
    m = meta[name]
    a = np.asarray(pts, dtype=float)
    return np.stack([a[:, 0] - m["cx"], m["s"] * (a[:, 1] - m["cy"])], axis=1)


def cg_b(meta, mass, names):
    M = 0.0; acc = np.zeros(2); rows = {}
    for n in names:
        v, mom = mass[n]
        cgp = mom / v
        cb = to_b(meta, n, [cgp[:2]])[0]
        rows[n] = dict(grams=v * RHO, cg_b=cb.tolist())
        M += v; acc += v * cb
    return M * RHO, acc / M, rows


def bias(meta, mass, fitres, aname, bname):
    p = meta[aname]["params"]
    grams, cg, rows = cg_b(meta, mass, [aname, bname])
    pin = to_b(meta, aname, [fitres["axle_centre"]])[0]
    b, h = pin[0] - cg[0], pin[1] - cg[1]
    pgap, r = fitres["radial_upper"], fitres["eye_r_max"]
    R = lambda bb, a: (bb * math.cos(math.radians(a)) - h * math.sin(math.radians(a)) - pgap) / (MU * r)
    res = dict(halves=[aname, bname], grams=grams, rows=rows, cg_b=cg.tolist(), pin_b=pin.tolist(), b=b, h=h, p=pgap,
               r=r, mu=MU, alpha_world=p["world"], R_world=R(b, p["world"]), R_level=R(b, 0.0),
               ctl_R_world=R(0.0, p["world"]), ctl_R_level=R(0.0, 0.0))
    ok = min(res["R_world"], res["R_level"]) >= RG_MIN and abs(h) <= 0.40
    ctl_ok = min(res["ctl_R_world"], res["ctl_R_level"]) >= RG_MIN and abs(h) <= 0.40
    return ok, ctl_ok, res


# ------------------------------------------------------------- stop / free
def proj_halves(meta, layers, names, pocket):
    gs = []
    for n in names:
        zc = pocket[n]
        sel = [g for (z, h), g in layers[n].items() if z - h >= zc - 1e-6]
        g = sh.union_all(sel)
        q = affinity.translate(g, -meta[n]["cx"], -meta[n]["cy"])
        gs.append(affinity.scale(q, 1.0, meta[n]["s"], origin=(0, 0)))
    return sh.union_all(gs)


def proj_paddle(meta, layers, pname):
    g = sh.union_all(list(layers[pname].values()))
    q = affinity.translate(g, -meta[pname]["cx"], -meta[pname]["cy"])
    return affinity.scale(q, 1.0, -1.0, origin=(0, 0))


def contact_angle(bog, pad, piv_b, eye_body, seat, lo, hi, direction, where=None):
    """first angle (deg, front-low +) from lo toward hi where the rotated bogie touches the paddle."""
    bog = bog.difference(Point(piv_b).buffer(1.9))
    bog = affinity.translate(bog, -piv_b[0], -piv_b[1])
    bog = bog.intersection(Polygon([(-7, -5), (11, -5), (11, 9), (-7, 9)])).simplify(0.002)

    def hit(a):
        q = affinity.rotate(bog, a, origin=(0, 0))
        q = affinity.translate(q, eye_body[0] + seat[0], eye_body[1] + seat[1])
        return q.intersection(pad).area > 1e-6

    if hit(lo):
        return lo, True
    step = 0.5 * direction
    a = lo
    while (a - hi) * direction < 0:
        b = a + step
        if hit(b):
            x0, x1 = a, b
            for _ in range(12):
                m = (x0 + x1) / 2
                if hit(m): x1 = m
                else: x0 = m
            if where is not None:
                q = affinity.translate(affinity.rotate(bog, x1, origin=(0, 0)), eye_body[0] + seat[0], eye_body[1] + seat[1])
                ix = q.intersection(pad)
                c = ix.centroid; xs = [pt[0] for gg in sh.get_parts(ix) for pt in gg.exterior.coords]
                where.update(x=c.x - eye_body[0], z=c.y - eye_body[1], arm=math.hypot(c.x - eye_body[0], c.y - eye_body[1]),
                             x_min=min(xs) - eye_body[0], x_max=max(xs) - eye_body[0])
            return x1, False
        a = b
    return None, False


def stopfree(meta, layers, fitres, aname, bname, pname, pockets, ring_on=True):
    p = meta[aname]["params"]
    bog = proj_halves(meta, layers, [aname, bname], pockets)
    pad = proj_paddle(meta, layers, pname)
    piv_b = to_b(meta, aname, [fitres["axle_centre"]])[0]
    ec = np.array(fitres["eye_centre"]); eye_body = np.array([ec[0] - meta[pname]["cx"], -(ec[1] - meta[pname]["cy"])])
    c = max(fitres["eye_r_mean"] - fitres["axle_r_mean"], 0.0)
    down = np.array([math.sin(math.radians(G.PITCH)), -math.cos(math.radians(G.PITCH))])
    seats = dict(centred=np.zeros(2), hang=c * down, table=-c * down)
    contact = {k: {} for k in seats}
    stop = {k: contact_angle(bog, pad, piv_b, eye_body, v, 0.0, p["stop"] + 10, +1, contact[k])[0] for k, v in seats.items()}
    ring = [contact_angle(bog, pad, piv_b, eye_body, c * np.array([math.cos(t), math.sin(t)]), 0.0, p["stop"] + 10, +1)[0]
            for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)] if ring_on else [None]
    free = {}
    for k, v in seats.items():
        a, at0 = contact_angle(bog, pad, piv_b, eye_body, v, 0.0, -25.0, -1)
        free[k] = 0.0 if at0 else (25.0 if a is None else -a)
    res = dict(halves=[aname, bname], paddle=pname, ruled_body=p["stop"], cad_stop=G.stop_geo(p), seat_c=c, stop=stop,
               contact=contact,
               stop_ring=[min(x for x in ring if x is not None), max(x for x in ring if x is not None)]
               if any(x is not None for x in ring) else None,
               free_past_level=free, free_min=min(free.values()))
    s_hang = stop["hang"]
    ok_stop = s_hang is not None and abs(s_hang - p["stop"]) <= 1.0
    ok_free = res["free_min"] >= 3.0 and (s_hang is not None and s_hang > 0.5)
    return ok_stop, ok_free, res


def f2(x):
    return "none" if x is None else "%.2f" % x


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path); ap.add_argument("profile", type=Path)
    ap.add_argument("--hand", default="R"); ap.add_argument("--measure-only", action="store_true")
    ap.add_argument("--stop-trim", default="", help="e.g. W=-0.56,B=-1.06 (CAD stop trim, deg)")
    ap.add_argument("--bias-fallback", default="", help="gears whose stop/free controls use the pin 2.60 + bias geometry")
    a = ap.parse_args()
    trims = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.stop_trim.split(",") if kv}
    R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
    if not a.measure_only:
        log("building and slicing %s (hand %s)" % (a.out, a.hand), R)
        build(a.out, a.profile, a.hand, trims, a.bias_fallback)
    meta = json.loads((a.out / "objects.json").read_text())
    sha, layers, mass = read_deposits(a.out, meta)
    log("deposits read, plate_1 sha %s, %d objects" % (sha[:12], len(layers)), R)
    lines, fails, results, logged = [], 0, dict(p1_sha256=sha), set()

    def gate(name, ok, txt):
        nonlocal fails
        s = "GATE %s %s %s" % (name, "PASS" if ok else "FAIL", txt)
        lines.append(s); print(s, flush=True)
        return ok

    def ctl(name, passed, txt):
        nonlocal fails
        s = "CONTROL %s %s %s" % (name, "PASSED (BAD)" if passed else "NEGATIVE CONTROL OK", txt)
        lines.append(s); print(s, flush=True)
        if passed: fails += 1

    for gear in "WB":
        g = gear + a.hand
        A, B, P = f"{gear}-A", f"{gear}-B", f"{gear}-P"
        # G-FIT and fallback eye 2.84
        ok, fr = fit(meta, layers, P, A, B)
        results[f"{g}-fit"] = fr
        used = []
        gate(f"G-FIT {g} eye {fr['eye_d']:.2f}", ok, "radial %.3f..%.3f (0.08-0.20) axial/side %.3f (0.08-0.25) "
             "[paddle t %.2f, pockets A %.2f B %.2f]" % (fr["radial_cons"] or -9, fr["radial_upper"] or -9, fr["axial_side"],
                                                         fr["paddle_t_dep"], fr["A_top"] - fr["A_pocket"],
                                                         fr["B_top"] - fr["B_pocket"]))
        fit_final = fr
        if not ok:
            ok2, fr2 = fit(meta, layers, f"{gear}-P-F284", A, B)
            results[f"{g}-fit-F284"] = fr2; used.append("eye 2.84")
            gate(f"G-FIT {g} FALLBACK eye 2.84", ok2, "radial %.3f..%.3f axial/side %.3f" % (
                fr2["radial_cons"], fr2["radial_upper"], fr2["axial_side"]))
            ok, fit_final = ok2, fr2
            if not ok2:
                print("DISPUTE %s G-FIT: two misses (2.76, 2.84); next is F-L, not a fit fix" % g)
        if not ok: fails += 1
        okc, frc = fit(meta, layers, f"{gear}-P-fitctl250", A, B)
        results[f"{g}-fit-ctl"] = frc
        ctl(f"G-FIT {g} eye 2.50", okc, "radial %.3f..%.3f" % (frc["radial_cons"] or -9, frc["radial_upper"] or -9))
        # G-CAP
        okcap, cr = capture(meta, layers, P)
        results[f"{g}-cap"] = cr
        gate(f"G-CAP {g}", okcap, "closed eye on %d/%d layers, escape directions %d" % (
            sum(l["closed"] for l in cr["layers"]), len(cr["layers"]), cr["escape_dirs_total"]))
        if not okcap: fails += 1
        okcc, crc = capture(meta, layers, f"{gear}-P-capctl")
        results[f"{g}-cap-ctl"] = crc
        ctl(f"G-CAP {g} eye cut open 1.0", okcc, "closed on %d/%d layers, escape directions %d" % (
            sum(l["closed"] for l in crc["layers"]), len(crc["layers"]), crc["escape_dirs_total"]))
        # G-R (+ fallback pin 2.60 + forward bias)
        okr, ctl_r, rr = bias(meta, mass, fit_final, A, B)
        results[f"{g}-R"] = rr
        gate(f"G-R {g} pin 2.10", okr, "b %.3f h %.3f p %.3f r %.3f -> R(%.1f) %.2f R(0) %.2f; |h|<=0.40 %s" % (
            rr["b"], rr["h"], rr["p"], rr["r"], rr["alpha_world"], rr["R_world"], rr["R_level"], abs(rr["h"]) <= .4))
        halves = (A, B)
        if not okr:
            fF, frF = fit(meta, layers, f"{gear}-P-F260", f"{gear}-A-F260", f"{gear}-B-F260")
            results[f"{g}-fit-F260"] = frF
            okr2, ctl_r2, rr2 = bias(meta, mass, frF, f"{gear}-A-F260", f"{gear}-B-F260")
            results[f"{g}-R-F260"] = rr2; used.append("pin 2.60 + forward bias")
            gate(f"G-R {g} FALLBACK pin 2.60+bias", okr2, "b %.3f h %.3f p %.3f r %.3f -> R(%.1f) %.2f R(0) %.2f" % (
                rr2["b"], rr2["h"], rr2["p"], rr2["r"], rr2["alpha_world"], rr2["R_world"], rr2["R_level"]))
            gate(f"G-FIT {g} on F260 halves", fF, "radial %.3f..%.3f axial/side %.3f" % (
                frF["radial_cons"], frF["radial_upper"], frF["axial_side"]))
            if okr2:
                halves = (f"{gear}-A-F260", f"{gear}-B-F260"); rr, ctl_r, okr = rr2, ctl_r2, okr2
            else:
                print("DISPUTE %s G-R: two misses (pin 2.10, pin 2.60+bias) b %.3f/%.3f" % (g, rr["b"], rr2["b"]))
            if not fF: fails += 1
        if not okr: fails += 1
        ctl(f"G-R {g} CG moved under the pin", ctl_r, "R(%.1f) %.2f R(0) %.2f" % (
            rr["alpha_world"], rr["ctl_R_world"], rr["ctl_R_level"]))
        # G-STOP / G-FREE
        pk = {n: top_at(layers[n], (meta[n]["cx"], meta[n]["cy"] + meta[n]["s"] * -1.95)) for n in meta if meta[n]["kind"] == "half"}
        Pn = P if halves[0] == A else f"{gear}-P-F260"
        frS = fit_final if halves[0] == A else results[f"{g}-fit-F260"]
        oks, okf, sr = stopfree(meta, layers, frS, halves[0], halves[1], Pn, pk)
        results[f"{g}-stopfree"] = sr
        ch = sr["contact"]["hang"]
        gate(f"G-STOP {g}", oks, "hang %s deg body (ruled %.1f +-1.0; world %s; CAD %.2f), centred %s, play ring %s, "
             "contact arm %s (x %s..%s)" % (
            f2(sr["stop"]["hang"]), sr["ruled_body"], f2(None if sr["stop"]["hang"] is None else sr["stop"]["hang"] - G.PITCH),
            sr["cad_stop"], f2(sr["stop"]["centred"]), "[%s, %s]" % tuple(f2(x) for x in sr["stop_ring"]) if sr["stop_ring"] else "none",
            f2(ch.get("arm")), f2(ch.get("x_min")), f2(ch.get("x_max"))))
        gate(f"G-FREE {g}", okf, "front-up past level %.2f deg min (centred %.2f hang %.2f table %.2f), no 2nd stop" % (
            sr["free_min"], sr["free_past_level"]["centred"], sr["free_past_level"]["hang"], sr["free_past_level"]["table"]))
        if not oks: fails += 1
        if not okf: fails += 1
        ctlA = f"{gear}-A-stopctl"
        _, frC = fit(meta, layers, Pn, ctlA, halves[1])
        oks_c, _, src = stopfree(meta, layers, frC, ctlA, halves[1], Pn, pk, False)
        results[f"{g}-stop-ctl"] = src
        ctl(f"G-STOP {g} +0.30 stock on the pad", oks_c, "hang %s deg (ruled %.1f +-1.0), contact arm %s" % (
            f2(src["stop"]["hang"]), src["ruled_body"], f2(src["contact"]["hang"].get("arm"))))
        ctlF = f"{gear}-A-freectl"
        _, frF2 = fit(meta, layers, Pn, ctlF, halves[1])
        _, okf_c, sfc = stopfree(meta, layers, frF2, ctlF, halves[1], Pn, pk, False)
        results[f"{g}-free-ctl"] = sfc
        ctl(f"G-FREE {g} slot closed at level", okf_c, "free past level %.2f deg (centred %.2f hang %.2f table %.2f)" % (
            sfc["free_min"], sfc["free_past_level"]["centred"], sfc["free_past_level"]["hang"], sfc["free_past_level"]["table"]))
        results[f"{g}-fallbacks"] = used
        for l in lines:
            if (" %s " % g) in l and l not in logged:
                log(l, R); logged.add(l)
    results["lines"] = lines; results["fails"] = fails
    (a.out / "g0-results.json").write_text(json.dumps(results, indent=1, default=float))
    print("G0 %s: %d failures" % ("PASS" if fails == 0 else "FAIL", fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
