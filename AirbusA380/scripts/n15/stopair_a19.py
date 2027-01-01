#!/usr/bin/env python3
"""A19 G-STOP-AIR presence hardening (conductor 15:29, from the A19 challenger re-check C07; stricter, no re-slice).
G-STOP-AIR-P = G-STOP-AIR (gear_a2.stop_air, unchanged: merged-tool deposited air >= 0.20 between leg-side and truck-side
components, a component on both CAD sections is a weld = 0) AND a presence predicate read first: on every stop-window course
counted by the gate (zm inside the land z range +-0.15 and both CAD sections non-empty in the window), the merged deposit must
have CAD-overlapping area > 0.002 mm2 (the gate's own weld threshold) on the leg section AND on the truck section. The old rule
skipped an empty side through its 9.9 sentinel, so a deleted stop top could pass on clearance.
Control C-STOP-TOP-DEL: on WR, every road of the highest counted over-travel course whose capsule overlaps the truck CAD section
in the window is deleted (the challenger's C07 site, the fore bearing course); the gate must FAIL. The old rule is also read on
the plant (INFO) to show the hole it closes. Regression: the clearance part equals paths-gear.log G-STOP-AIR[G1].
usage: stopair_a19.py LAYOUT RUN [--log FILE]      (gear_a2.py, paths_gear.py, gates_cad.py unchanged)"""
import sys, re, json, zipfile, hashlib, argparse
from pathlib import Path
import numpy as np
from shapely import wkt
from shapely.geometry import box
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/Boeing747/scripts")
import c30paths as P                     # noqa: E402
import gates_cad as G                    # noqa: E402
import gear_a2 as A2                     # noqa: E402
import paths_gear as PG                  # noqa: E402
from common_a380 import *                # noqa: E402,F401

PRES = 2e-3
MAINS = ("WR", "WL", "BR", "BL")


def stop_air_p(R, mu, T, cad, meta, need=0.20):
    """gear_a2.stop_air's clearance read, verbatim, plus per-course presence on both CAD sides"""
    z, cs = A2.courses(R, mu)
    leg, truck = A2.cad_leg_truck(cad, meta["us"])
    out = {}
    for nm in ("over", "hang"):
        land = wkt.loads(meta["land2d"][nm])
        if land.is_empty: out[nm] = dict(air=-1, at=None, n=0, pres=0, miss=[], rows=[]); continue
        lb = land.bounds
        win = box(lb[0] - 0.80, -1.90, lb[2] + 0.80, 1.90)
        worst, at, n, pres, miss, rows = 9.9, None, 0, 0, [], []
        for zc in cs:
            h = A2.course_h(R, mu, z, zc); zm = zc - 0.5 * h
            if zm < lb[1] - 0.15 or zm > lb[3] + 0.15: continue
            S = A2.merged_course(R, mu, z, zc, T).intersection(win)
            Ls = G.section(leg, zm).intersection(win); Ts = G.section(truck, zm).intersection(win)
            if Ls.is_empty or Ts.is_empty: continue
            n += 1
            aL = S.intersection(Ls).area; aT = S.intersection(Ts).area
            ok_p = aL > PRES and aT > PRES
            pres += ok_p
            if not ok_p: miss.append((float(zc), round(aL, 4), round(aT, 4)))
            rows.append(dict(z=float(zc), aL=aL, aT=aT, Ts=Ts, Ls=Ls, win=win))
            lc, tc = [], []
            air = None
            for q in A2.polys(S):
                al, at_ = q.intersection(Ls).area, q.intersection(Ts).area
                if al > 2e-3 and at_ > 2e-3: air = 0.0; break
                (lc if al >= at_ else tc).append(q)
            if air is None:
                air = min((a.distance(b) for a in lc for b in tc), default=9.9)
            if air < worst: worst, at = air, zc
        out[nm] = dict(air=worst, at=at, n=n, pres=pres, miss=miss, rows=rows)
    ok_air = all(v["n"] > 0 and v["air"] >= need for v in out.values())          # the G-STOP-AIR predicate as coded
    ok_pres = all(v["pres"] == v["n"] for v in out.values())
    return ok_air, ok_pres, out


def fmt(o):
    return "; ".join("%s presence %d/%d courses (leg and truck CAD-overlapping deposit > %.3f mm2)%s, air %.3f at z %s" % (
        nm, o[nm]["pres"], o[nm]["n"], PRES, (" MISSING " + str(o[nm]["miss"][:4])) if o[nm]["miss"] else "", o[nm]["air"], o[nm]["at"])
        for nm in ("over", "hang"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("layout"); ap.add_argument("run"); ap.add_argument("--log", default=None)
    a = ap.parse_args()
    lay, run = Path(a.layout).resolve(), Path(a.run).resolve()
    LOGF[0] = a.log or str(lay / "stop-air-p.log"); open(LOGF[0], "w").close()
    g3 = lay / "G1/G1.gcode.3mf"
    with zipfile.ZipFile(g3) as zf:
        gm = [n_ for n_ in zf.namelist() if re.match(r"Metadata/plate_\d+\.gcode$", n_)]
        psha = hashlib.sha256(zf.read(gm[0])).hexdigest()
    info("stopair_a19.py sha %s; gear_a2.py sha %s (unchanged); G1 %s sha %s, plate G-code %s sha %s" % (
        sha(__file__)[:12], sha(Path(A2.__file__))[:12], g3, sha(g3)[:16], gm[0], psha[:16]))
    R = PG.load_stream(g3)
    laj = json.loads((lay / "layout.json").read_text()); U = {u["unit"]: u for u in laj["units"]}
    build = json.loads((run / "build.json").read_text())
    ref = {}
    pg = lay / "paths-gear.log"
    for ln in pg.read_text().splitlines():
        m = re.match(r"GATE G-STOP-AIR\[G1\] (\w+) (PASS|FAIL): .*over-travel ([\d.]+) at z ([\d.]+) \((\d+) courses\), hang ([\d.]+) at z ([\d.]+) \((\d+) courses\)", ln)
        if m: ref[m.group(1)] = m.groups()[1:]
    res, allok, tot_p, tot_n = {}, True, 0, 0
    for name in MAINS:
        u = U[name]; T = np.asarray(u["vols"][0]["translate"]); k = u["index"]
        mu = R["model"] & (R["obj"] == PG.obj_of(R, k))
        cad = PG.cad_parts(run, name); meta = build["units"][name]
        ok_air, ok_pres, o = stop_air_p(R, mu, T, cad, meta)
        res[name] = dict(T=T, k=k, mu=mu, cad=cad, meta=meta, o=o)
        tot_p += o["over"]["pres"] + o["hang"]["pres"]; tot_n += o["over"]["n"] + o["hang"]["n"]
        r_ = ref.get(name)
        mine = ("PASS" if ok_air else "FAIL", "%.3f" % o["over"]["air"], "%.2f" % o["over"]["at"], str(o["over"]["n"]),
                "%.3f" % o["hang"]["air"], "%.2f" % o["hang"]["at"], str(o["hang"]["n"]))
        same = r_ is not None and tuple(r_) == mine
        info("REGRESSION G-STOP-AIR[G1] %s clearance part equals paths-gear.log: %s (log %s, this read %s)" % (name, same, r_, mine))
        allok &= gate("G-STOP-AIR-P[G1] %s" % name, ok_air and ok_pres and same,
                      "presence then merged-tool deposited air (>=0.20): %s; stop %.2f body" % (fmt(o), meta.get("over", -1.5)))
    info("presence total %d/%d stop-window courses (challenger count on the packed lay_v01 plate: 124/124)" % (tot_p, tot_n))
    # ---- control C-STOP-TOP-DEL: delete the WR truck-side stop top at the highest counted over-travel course
    w = res["WR"]; rows = w["o"]["over"]["rows"]; top = max(rows, key=lambda r_: r_["z"])
    zc = top["z"]; T = w["T"]; mu = w["mu"]
    z = np.round(R["ztop"], 4)
    idx = np.where(mu & (z == zc))[0]
    Tz = top["Ts"].intersection(top["win"])
    dele = []
    for i in idx:
        m1 = np.zeros(len(mu), bool); m1[i] = True
        cap = A2.merged_course(R, m1, z, zc, T)
        if not cap.is_empty and cap.intersection(Tz).area > 0.0: dele.append(i)
    mu2 = mu.copy(); mu2[dele] = False
    S2 = A2.merged_course(R, mu2, z, zc, T).intersection(top["win"])
    info("C-STOP-TOP-DEL construction: WR over-travel top counted course z %.2f: %d of %d roads overlap the truck CAD section in the window and are deleted; truck-side CAD-overlapping deposit %.4f -> %.4f mm2, leg side %.4f -> %.4f mm2" % (
        zc, len(dele), len(idx), top["aT"], S2.intersection(top["Ts"]).area, top["aL"], S2.intersection(top["Ls"]).area))
    ok_air2, ok_pres2, o2 = stop_air_p(R, mu2, T, w["cad"], w["meta"])
    info("C-STOP-TOP-DEL on the G-STOP-AIR rule as coded (no presence): %s (over air %.3f at z %s) - the hole the predicate closes" % (
        "PASS" if ok_air2 else "FAIL", o2["over"]["air"], o2["over"]["at"]))
    ctl("C-STOP-TOP-DEL WR", ok_air2 and ok_pres2, "WR truck-side stop top deleted at z %.2f -> G-STOP-AIR-P: %s" % (zc, fmt(o2)))
    info("G-STOP-AIR-P summary: %s" % ("PASS on all four mains" if allok else "FAIL"))
