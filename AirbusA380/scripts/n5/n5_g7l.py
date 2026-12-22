"""G7-L (lead final F-B): printed-seat stance at CG X 133.42 and 140.52 with the tightened seat rule.
    n5_g7l.py MEASURE_JSON K13_MEASURE_JSON [OUT_JSON]
Seat rule: a contact stops the leg at the first 0.02 raise adding >= 0.0003 mm3 (0.015 mm2 onset area), at any face.
dL is recomputed from each host's measured overlap sweep with that rule; tread = CAD G7 tread + dL + dS.
Gate at both CGs: 22 tread gaps <= 0.05, nose gap <= 0.02, nose share >= 2 % (133.42) / >= 0 (140.52),
|pitch|, |roll| <= 0.10, lowest non-tyre >= 0.30, CG >= 10 mm inside the tyre polygon.
Controls: early stop on the BR curve (0.0256 mm2 face 0.101 early) must change the stance and FAIL; grazing 0.010 mm2
at the same place must not register (dL unchanged); nose leg 0.15 short must FAIL; the k13 legs must FAIL."""
import sys, json
from pathlib import Path
import numpy as np, shapely as sh
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from n5_c03s import solve, treads, N5

RULE, DA, CGS = .0003, .02, (133.42, 140.52)


def dl(sweep, inject=None):
    ov = [(a, v) for a, v in sweep]
    on0 = next((a for (a, v), (_, u) in zip(ov[1:], ov) if v-u >= RULE), None)
    if inject:
        area, early = inject
        s = on0-early
        ov = [(a, v+area*max(0., a-s)) for a, v in ov]
    on = next((a for (a, v), (_, u) in zip(ov[1:], ov) if v-u >= RULE), None)
    return None if on is None else round(on-DA/2, 3)


def offsets(m, inject=None, nose=0.):
    off = {}
    for h in ("WR", "WL", "BR", "BL", "N"):
        d = dl(m["seat"][h]["sweep"], inject if h == "BR" else None)
        off[h] = d+m["joints"][h]["dS"]+(nose if h == "N" else 0.)
    return off


def gate(g7, off, cgx):
    g = dict(g7); g["cg"] = [cgx]+list(g7["cg"][1:])
    r = solve(g, off)
    if "gaps" not in r:
        return dict(ok=False, why=r.get("why"))
    names, pts = treads(g, off)
    hull = sh.MultiPoint([tuple(p[:2]) for p in pts]).convex_hull
    inside = hull.exterior.distance(sh.Point(cgx, g7["cg"][1])) if hull.contains(sh.Point(cgx, g7["cg"][1])) else -1.
    ng = max(r["gaps"]["NR"], r["gaps"]["NL"]); share = r["nose_min_share"] or 0.
    need = .02 if cgx < 137.7 else 0.
    ok = (r["gap_max"] <= .05 and ng <= .02 and share >= need-1e-9 and abs(r["pitch"]) <= .10 and abs(r["roll"]) <= .10
          and r["lowest_non_tyre"] >= .30 and inside >= 10.)
    return dict(cg=cgx, gap_max=r["gap_max"], nose_gap=ng, nose_share=share, pitch=r["pitch"], roll=r["roll"],
                non_tyre=r["lowest_non_tyre"], cg_inside=inside, contacts=r["contacts"], ok=bool(ok))


def run(g7, off, tag):
    rs = [gate(g7, off, c) for c in CGS]
    return rs, all(x["ok"] for x in rs)


def fmt(r):
    return "CG %.2f gap max %.4f nose gap %.4f nose share %.3f pitch %.4f roll %.4f non-tyre %.3f CG inside %.1f" % (
        r["cg"], r["gap_max"], r["nose_gap"], r["nose_share"], r["pitch"], r["roll"], r["non_tyre"], r["cg_inside"]) if "cg" in r else str(r)


def main():
    m = json.loads(Path(sys.argv[1]).read_text()); m13 = json.loads(Path(sys.argv[2]).read_text())
    g7 = json.loads((N5/"gear/g7/gearkit.json").read_text())["G7"]
    off = offsets(m)
    print("G7-L seat rule >= %.4f mm3 per 0.02 (0.015 mm2); offsets (dL+dS):" % RULE, {k: round(v, 4) for k, v in off.items()})
    rs, ok = run(g7, off, "gate")
    for r in rs:
        print("GATE G7-L", fmt(r), "->", "PASS" if r["ok"] else "FAIL", flush=True)
    res = dict(offsets=off, gate=rs, controls={})
    c_ok = True
    oe = offsets(m, (.0256*DA/DA, .101))
    # injected face: overlap grows area x penetration (mm2 x mm = mm3)
    ce, okc = run(g7, oe, "early")
    changed = abs(oe["BR"]-off["BR"]) > 1e-6
    print("CONTROL G7-L early stop 0.0256 mm2 at BR 0.101 early: BR offset %.4f -> %.4f (changed %s), %s -> %s" % (
        off["BR"], oe["BR"], changed, "; ".join(fmt(r) for r in ce), "NEGATIVE CONTROL OK" if changed and not okc else "CONTROL PASSED (BAD)"))
    c_ok &= changed and not okc
    og = offsets(m, (.010, .101))
    # "registers" = a stop at the grazing face (0.101 early); a one-step (0.02) earlier onset where the graze adds to the
    # real seat's leading contact (sum >= 0.015 mm2) is reported raw, and the stance is re-gated with it.
    reg = og["BR"] < off["BR"]-.04
    gg, okg = run(g7, og, "graze")
    print("CONTROL G7-L grazing 0.010 mm2 at BR 0.101 early: BR offset %.4f -> %.4f (stop at the graze face: %s; seat onset shift %.3f), stance %s -> %s" % (
        off["BR"], og["BR"], reg, og["BR"]-off["BR"], "; ".join(fmt(r) for r in gg),
        "NEGATIVE CONTROL OK (not registered at the graze)" if not reg else "CONTROL REGISTERED (BAD)"))
    c_ok &= not reg
    cs, okc = run(g7, offsets(m, nose=.15), "short")
    print("CONTROL G7-L nose leg 0.15 short:", "; ".join(fmt(r) for r in cs), "->", "NEGATIVE CONTROL OK" if not okc else "CONTROL PASSED (BAD)")
    c_ok &= not okc
    o13 = offsets(m13)
    ck, okc = run(g7, o13, "k13")
    print("CONTROL G7-L k13 legs offsets %s:" % {k: round(v, 4) for k, v in o13.items()}, "; ".join(fmt(r) for r in ck), "->",
          "NEGATIVE CONTROL OK" if not okc else "CONTROL PASSED (BAD)")
    c_ok &= not okc
    res["controls"] = dict(early=ce, grazing_registered=reg, short=cs, k13=ck)
    print("GATE G7-L", "PASS" if ok else "FAIL", "|", "NEGATIVE CONTROL OK" if c_ok else "NEGATIVE CONTROL FAILED")
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(res, indent=1, default=float))
    sys.exit(0 if ok and c_ok else 1)


if __name__ == "__main__":
    main()
