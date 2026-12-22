"""C30 G-code path gates shared by proof_gates.py and paths.py.

unbacked_runs(): G5 / G5-gear / G9 floating-start method (challenger E1b/E2/M01): successive extruding commands of one object and
  course linked into chains at <= 0.01 endpoint gap; each chain sampled every 0.005 mm; a sample is BACKED when its bead bites the
  preceding footprint by >= 0.03 (distance from the sample to the footprint <= w/2 - 0.03, FF10 C07: w = the ACTUAL width of the
  upper segment at that sample; the footprint = capsules of the lower roads at their own actual radii).
  Preceding footprint = every road (all extrusion labels) of the immediately preceding course + support/raft/interface roads within
  h + 0.21 below (support Z-gap).  The plate's first course is bed-backed.  A run = contiguous unbacked arclength; FAIL when a run
  > 4.0 or a run reaches a chain end (open chain) without a backed anchor (floating start / end).
  Each run carries its samples ('pts', every ~0.05) so a region filter can use any sample (run_in); anchor_controls() = C07 controls.
Plus deposited section tools (capsule unions) for G6 / G12.
"""
import json
import math
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box as sbox

sys.path.insert(0, str(Path(__file__).parent))
import roads_c26  # noqa: E402

BITE = 0.03
HALF = 0.21
SUP_BACK = 0.21              # support backing window FLOOR below the course bottom (C30: one 0.20 layer gap + 0.01); gate value, not tuned
SUP_WIN = None               # FINAL-L G5-WIN controls only (W-c1 0.49, W-c2 0.21): a fixed window W replacing sup_back(h); None = ruled


def sup_back(h):
    """FINAL-L L-1: one realised support layer in the units of the course's grid: max(SUP_BACK, round(h, 3) + 0.01) - 0.25 at h 0.24,
    0.29 at 0.28, 0.21 (bit-identical to C30) at h <= 0.20.  Admits a one-layer gap (h) and never a two-layer gap (2h)."""
    if SUP_WIN is not None:
        return SUP_WIN
    return max(SUP_BACK, round(float(h), 3) + 0.01)


TIP_MAX = 0.15          # FINAL-G FG2 a(ii): END-TIP length limit (nozzle-orifice radius 0.20 - 0.05)
TIP_ADJ = 0.40          # FINAL-G FG2 a(iii): the adjacent >= 0.40 of the same extrusion must be backed (bite >= BITE)
_MOVE = re.compile(r"^G[0-3] ")


def _continuous(R, a, b):
    """FINAL-G FG2 a(i): rows a -> b are one continuous extrusion: consecutive extrusion rows, no travel / retract / Z move between
    them in the G-code (synthetic R: optional 'brk' flags a break before row b)."""
    if b != a + 1:
        return False
    if "brk" in R:
        return not bool(R["brk"][b])
    if "gcode" not in R:
        return True
    la, lb = int(R["line"][a]), int(R["line"][b])
    if la == lb:
        return True
    if "_lines" not in R:
        R["_lines"] = R["gcode"].splitlines()
    for ln in R["_lines"][la:lb - 1]:           # 1-based line numbers: lines la+1 .. lb-1
        if _MOVE.match(ln):
            body = ln.partition(";")[0]
            if re.search(r"\bE-", body) or re.search(r"\b[XYZ]-?\d", body):
                return False
    return True
SUPPORT_FEATS = ("Support", "Support interface", "Support transition", "Raft")
SKIP_TEST = ("Custom", "Prime tower", "Support", "Support interface", "Support transition", "Raft", "Skirt", "Brim", "Wipe")


def load(project, plate=1):
    with zipfile.ZipFile(project) as z:
        g = z.read(f"Metadata/plate_{plate}.gcode").decode()
        cfg = ET.fromstring(z.read("Metadata/slice_info.config"))
    names = {}
    for p in cfg.findall("plate"):
        idx = [m.get("value") for m in p.findall("metadata") if m.get("key") == "index"]
        if idx and idx[0] == str(plate):
            names = {int(o.get("identify_id")): o.get("name") for o in p.findall("object")}
    R, feats, objs = roads_c26.parse(g, names)
    R["feats"] = [f.strip() for f in feats]
    R["names"] = {i: n for i, n in enumerate(objs)}
    R["gcode"] = g
    return R


def feat_mask(R, labels):
    ids = [i for i, f in enumerate(R["feats"]) if f in labels]
    return np.isin(R["feat"], ids)


def capsule_union(R, m, width=None):
    x, y, X, Y = (R[k][m] for k in ("x0", "y0", "x1", "y1"))
    w = R["w"][m] if width is None else np.full(m.sum(), width)
    w = np.clip(np.where(np.isfinite(w), w, .42), .05, 1.2)
    geoms = [LineString(((a, b), (c, d))).buffer(e / 2, quad_segs=6) if (abs(a - c) + abs(b - d)) > 1e-6
             else Point(a, b).buffer(e / 2, quad_segs=6) for a, b, c, d, e in zip(x, y, X, Y, w)]
    return sh.union_all(geoms) if geoms else sh.Polygon()


def obj_ids(R, pattern):
    return [k for k, v in R["names"].items() if re.search(pattern, v or "")]


def unbacked_runs(R, test_mask, step=0.005, max_run=4.0, pad=1.0):
    """Return list of dict(z, obj, run, anchored_both, start_xy) for every unbacked run in the tested roads."""
    z = np.round(R["ztop"], 4)
    sup = feat_mask(R, SUPPORT_FEATS)
    extr = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
    # C30 dev #51: the course chain is built from NON-support extrusions.  A support-only Z (independent support layer height, e.g.
    # PJ-G 0.47/0.74/1.01 with no prime tower) is not the previous model course; support still backs via the h + 0.21 window below.
    courses = np.unique(z[(z > 0) & extr & ~sup])
    out = []
    first = courses[0] if len(courses) else 0
    for ci, zc in enumerate(courses):
        t = np.where(test_mask & extr & (z == zc))[0]
        if not len(t) or zc == first:
            continue
        h = float(np.median(R["h"][t]))
        zp = courses[ci - 1]
        xs = np.r_[R["x0"][t], R["x1"][t]]; ys = np.r_[R["y0"][t], R["y1"][t]]
        bx0, bx1, by0, by1 = xs.min() - pad, xs.max() + pad, ys.min() - pad, ys.max() + pad
        inb = (np.maximum(R["x0"], R["x1"]) >= bx0) & (np.minimum(R["x0"], R["x1"]) <= bx1) & \
              (np.maximum(R["y0"], R["y1"]) >= by0) & (np.minimum(R["y0"], R["y1"]) <= by1) & extr
        back = inb & ((z == zp) | (sup & (z < zc - 1e-4) & (z >= zc - h - sup_back(h) - 1e-4)))
        fp = capsule_union(R, back)
        # FF10 C07 width-true anchor predicate: a sample of an upper bead of actual width w is BACKED when its bead bites the
        # preceding footprint (every eligible lower road / support at its own radius) by >= BITE: dist(sample, footprint) <= w/2 - BITE.
        wt = np.clip(np.where(np.isfinite(R["w"][t]), R["w"][t], .42), .05, 1.2)
        wlo, whi = float(wt.min()), float(wt.max())
        if not fp.is_empty:
            fp_lo = fp.buffer(wlo / 2 - BITE, quad_segs=6); fp_hi = fp.buffer(whi / 2 - BITE, quad_segs=6)
            sh.prepare(fp_lo); sh.prepare(fp_hi); sh.prepare(fp)
        # chains: file order, same object, endpoint gap <= 0.01
        chains, cur = [], [t[0]]
        for a, b in zip(t[:-1], t[1:]):
            if b == a + 1 and R["obj"][a] == R["obj"][b] and math.hypot(R["x0"][b] - R["x1"][a], R["y0"][b] - R["y1"][a]) <= 0.01:
                cur.append(b)
            elif R["obj"][a] == R["obj"][b] and math.hypot(R["x0"][b] - R["x1"][a], R["y0"][b] - R["y1"][a]) <= 0.01 \
                    and np.all(~extr[a + 1:b] | (z[a + 1:b] != zc)) and b - a < 4:
                cur.append(b)
            else:
                chains.append(cur); cur = [b]
        chains.append(cur)
        for ch in chains:
            pts, ws, rid = [], [], []
            for k_, i in enumerate(ch):
                L = math.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i])
                n = max(2, int(math.ceil(L / step)) + 1)
                s = np.linspace(0, 1, n)
                p = np.column_stack([R["x0"][i] + s * (R["x1"][i] - R["x0"][i]), R["y0"][i] + s * (R["y1"][i] - R["y0"][i])])
                p = p if not pts else p[1:]
                pts.append(p); rid.append(np.full(len(p), k_))
                wi = R["w"][i]
                ws.append(np.full(len(p), min(max(wi if np.isfinite(wi) else .42, .05), 1.2)))
            P = np.vstack(pts); Wd = np.concatenate(ws); RID = np.concatenate(rid)
            if fp.is_empty:
                ok = np.zeros(len(P), bool)
            else:
                ok = sh.contains_xy(fp_lo, P[:, 0], P[:, 1])            # backed even at the narrowest bead of the course
                und = ~ok & sh.contains_xy(fp_hi, P[:, 0], P[:, 1])     # undecided band: exact distance at the actual width
                if und.any():
                    dd = sh.distance(fp, sh.points(P[und]))
                    ok[und] = dd <= Wd[und] / 2 - BITE + 1e-9
            if ok.all():
                continue
            seg = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
            closed = len(P) > 2 and math.hypot(*(P[0] - P[-1])) <= 0.01
            ok0 = ok.copy()
            bad = ~ok
            if closed and ok.any():                   # rotate so the chain starts on a backed sample
                k = int(np.argmax(ok))
                P = np.r_[P[k:], P[1:k + 1]]; bad = ~np.r_[ok[k:], ok[1:k + 1]]; Wd = np.r_[Wd[k:], Wd[1:k + 1]]
                seg = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
            idx = np.flatnonzero(np.diff(np.r_[0, bad.astype(int), 0]))
            for s0, s1 in zip(idx[::2], idx[1::2]):
                a0, a1 = max(s0 - 1, 0), min(s1, len(P) - 1)
                run = seg[a1] - seg[a0]
                anchored = (s0 > 0) and (s1 < len(P))
                end_tip = False
                if not anchored and not closed and ((s0 == 0) != (s1 == len(P))) and run <= TIP_MAX + 1e-9:
                    # FINAL-G FG2: terminal tip held by its own backed strand (i) continuous, (ii) <= 0.15, (iii) next >= 0.40 backed
                    if s0 == 0:
                        j = int(np.searchsorted(seg, seg[s1] + TIP_ADJ - 1e-9))
                        if j < len(P) and ok0[s1:j + 1].all():
                            end_tip = all(_continuous(R, ch[k], ch[k + 1]) for k in range(int(RID[0]), int(RID[j])))
                    else:
                        j = int(np.searchsorted(seg, seg[s0 - 1] - TIP_ADJ + 1e-9, side="right")) - 1
                        if j >= 0 and ok0[j:s0].all():
                            end_tip = all(_continuous(R, ch[k], ch[k + 1]) for k in range(int(RID[j]), int(RID[-1])))
                kk = np.unique(np.r_[np.arange(a0, a1 + 1, 10), a1])          # run samples every ~0.05 (contiguous run)
                out.append(dict(z=float(zc), obj=int(R["obj"][ch[0]]), run=round(float(run), 4), anchored_both=bool(anchored),
                                end_tip=bool(end_tip),
                                xy=[round(float(P[s0, 0]), 3), round(float(P[s0, 1]), 3)], feat=R["feats"][R["feat"][ch[0]]],
                                pts=np.round(P[kk], 3).tolist(), w=round(float(Wd[s0:s1].min()), 4)))
    return out


def run_verdict(runs, max_run=4.0, min_report=0.0):
    worst = max([r["run"] for r in runs], default=0.0)
    floating = [r for r in runs if not r["anchored_both"] and not r.get("end_tip") and r["run"] > min_report]
    tips = [r for r in runs if r.get("end_tip")]
    by = {}
    for r in tips:
        b = by.setdefault(str(r["obj"]), [0, 0.0]); b[0] += 1; b[1] = max(b[1], r["run"])
    long_ = [r for r in runs if r["run"] > max_run]
    return dict(worst_run=round(worst, 4), n_runs=len(runs), n_long=len(long_), n_floating=len(floating),
                n_end_tip=len(tips), max_end_tip=round(max([r["run"] for r in tips], default=0.0), 4),
                end_tip_by_obj={k: dict(n=v[0], max=round(v[1], 4)) for k, v in by.items()},
                ok=(not long_) and (not floating), worst_floating=round(max([r["run"] for r in floating], default=0.0), 4),
                floating_examples=floating[:5], long_examples=sorted(long_, key=lambda r: -r["run"])[:5])


def run_in(r, cond, d, zs):
    """FF10 C07: a run belongs to a region if ANY of its samples lies in it (not only its start point)."""
    p = np.array(r.get("pts") or [r["xy"]], float)
    return bool(np.any(cond(p[:, 0] - d[0], p[:, 1] - d[1], np.full(len(p), r["z"] - zs - d[2]))))


def _synthetic(rows, brk=None):
    """rows: (z_top, h, w, x0, y0, x1, y1) -> minimal R for unbacked_runs (one object, 'Outer wall').
    brk: row indices preceded by a travel/retract (FG2 T4)."""
    A = np.array(rows, float)
    n = len(A)
    extra = {}
    if brk is not None:
        extra["brk"] = np.isin(np.arange(n), list(brk))
    return dict(**extra,obj=np.ones(n, int), feat=np.zeros(n, int), tool=np.zeros(n, int), ztop=A[:, 0], h=A[:, 1], w=A[:, 2],
                x0=A[:, 3], y0=A[:, 4], x1=A[:, 5], y1=A[:, 6], E=np.ones(n), wtag=A[:, 2], line=np.arange(n),
                feats=["Outer wall"], names={0: None, 1: "syn"})


def anchor_controls():
    """FF10 C07 lineal anchor controls on synthetic deposits through the production unbacked_runs/run_verdict.
    Returns [(name, must_fail, verdict)]: C07-a 0.16 bead over a 0.42 road at 0.300 spacing over 4.0 (real 0.010 gap) must FAIL;
    C07-a+ the same with a 0.42 upper bead (bite 0.12) must PASS; C07-b 0.08 lower + 4.0 upper sharing a start (one end) must FAIL."""
    out = []
    ra = _synthetic([(0.2, 0.2, 0.42, 0, 0, 4, 0), (0.4, 0.2, 0.16, 0, 0.30, 4, 0.30)])
    out.append(("C07-a 0.16 bead over a 0.42 road at 0.300 spacing (0.010 gap)", True, run_verdict(unbacked_runs(ra, ra["obj"] > 0))))
    rp = _synthetic([(0.2, 0.2, 0.42, 0, 0, 4, 0), (0.4, 0.2, 0.42, 0, 0.30, 4, 0.30)])
    out.append(("C07-a+ 0.42 bead over a 0.42 road at 0.300 spacing (bite 0.12; positive)", False,
                run_verdict(unbacked_runs(rp, rp["obj"] > 0))))
    rb = _synthetic([(0.2, 0.2, 0.42, 0, 0, 0.08, 0), (0.4, 0.2, 0.42, 0, 0, 4.0, 0)])
    out.append(("C07-b 0.08 lower + 4.0 upper, one end (lineal check)", True, run_verdict(unbacked_runs(rb, rb["obj"] > 0))))
    # FINAL-G FG2 b: END-TIP controls. Lower road 0 -> 3.8 (w 0.42): a 0.42 bead is backed to x 4.19, a 0.31 bead to x 4.135.
    lo = (0.2, 0.2, 0.42, 0, 0, 3.8, 0)
    rpt = _synthetic([lo, (0.4, 0.2, 0.42, 0, 0, 4.19, 0), (0.4, 0.2, 0.42, 4.19, 0, 4.29, 0)])
    out.append(("FG2+ 0.10 terminal tip continuous with a backed 4.19 strand (END-TIP; positive)", False,
                run_verdict(unbacked_runs(rpt, rpt["obj"] > 0))))
    r1 = _synthetic([lo, (0.4, 0.2, 0.31, 0, 0, 4.135, 0), (0.4, 0.2, 0.31, 4.135, 0, 4.335, 0)])
    out.append(("FG2-T1 0.20 terminal tip on a 0.31 bead", True, run_verdict(unbacked_runs(r1, r1["obj"] > 0))))
    r2 = _synthetic([lo, (0.4, 0.2, 0.42, 0, 0, 4.19, 0), (0.4, 0.2, 0.42, 5.0, 0, 5.10, 0)])
    out.append(("FG2-T2 0.10 isolated island, no backed neighbour in its extrusion", True, run_verdict(unbacked_runs(r2, r2["obj"] > 0))))
    # T3: the strand's last 0.40 sits over a road at y 0.40 (bite 0.02 < 0.03); first road 0 -> 3.0 backs a 0.42 bead to x 3.39
    r3 = _synthetic([(0.2, 0.2, 0.42, 0, 0, 3.0, 0), (0.2, 0.2, 0.42, 3.0, 0.40, 4.4, 0.40),
                     (0.4, 0.2, 0.42, 0, 0, 3.79, 0), (0.4, 0.2, 0.42, 3.79, 0, 3.89, 0)])
    out.append(("FG2-T3 0.10 tip whose adjacent 0.40 has bite 0.02", True, run_verdict(unbacked_runs(r3, r3["obj"] > 0))))
    r4 = _synthetic([lo, (0.4, 0.2, 0.42, 0, 0, 4.19, 0), (0.4, 0.2, 0.42, 4.19, 0, 4.29, 0)], brk=[2])
    out.append(("FG2-T4 the 0.10 tip with a travel between it and its strand", True, run_verdict(unbacked_runs(r4, r4["obj"] > 0))))
    return out


if __name__ == "__main__":
    for nm, must_fail, v in anchor_controls():
        res = (not v["ok"]) if must_fail else v["ok"]
        tag = ("NEGATIVE CONTROL OK (gate FAILS)" if res else "CONTROL DID NOT FAIL") if must_fail else \
            ("PASS (positive companion)" if res else "FAIL (positive companion)")
        print(f"{'CONTROL' if must_fail else 'INFO'} {nm}: {tag} worst run {v['worst_run']} floating {v['n_floating']} long {v['n_long']}")
