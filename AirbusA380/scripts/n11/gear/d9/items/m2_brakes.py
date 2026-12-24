"""N11 M2 (addendum A1 §M2): bogie brake discs. On every braked axle an alloy disc coaxial with the wheel, R 2.30, print Z (bed)
2.65 -> 3.25 (the cheek band, on the tyre's inner face), unioned into the bogie-half alloy (GEOM half() hook "brake").
Braked: W both axles; B xa[0], xa[1]; B xa[2] (aft) unbraked = 16 braked wheels, 4 unbraked. No scallops.
Fallback 1: R 2.10; then drop. Control variant: N11_M2_AFT=1 brakes the B aft axle too (the absence clause must FAIL).
Gate G-BRAKE (deposited G1A = kit P6): per wheel (axis from the charcoal tyre STL), on every layer with mid-Z in 2.65..3.25,
72 rays from the axis: the alloy deposit's outer edge (last alloy sample scanning r 2.80 -> 1.60) is a hit when it lies in
R +- 0.08; rays with alloy at r >= 2.70 (beam/cheek) are excluded. A layer carries the disc when >= 75 % of >= 24 counted rays
hit. Braked wheel: >= 4 such layers. Unbraked (B aft): 0 such layers and every layer's hit fraction <= 0.25.
Controls (must FAIL): the N10 G1A (r9e prod); the N11_M2_AFT=1 variant round (--ctl-aft PROD).
usage: python -m items.m2_brakes gate PROD [--json OUT] [--ctl-aft PROD_AFT]"""
import json
import math
import sys
from pathlib import Path

import numpy as np

R11 = Path(__file__).resolve().parents[1]
D = dict(R=2.30, z0=2.65, z1=3.25, aft=0.0)
ALLOY_T = 2


def spec(fb=0, over=None):
    s = dict(D, fb=fb)
    if fb >= 1:
        s["R"] = 2.10
    s.update({k: v for k, v in (over or {}).items() if k in s})
    return s


def braked(xa, s):
    xs = sorted(xa)
    if len(xs) == 2:                      # W (4-wheel bogie)
        return xs
    return xs if s["aft"] else xs[:2]     # B (6-wheel): aft axle unbraked


def build(parts, cfg):
    K = cfg["K"]
    s = spec(cfg["fb"], cfg["over"])

    def brake(p, xa, cx, cy):
        out = None
        for x in braked(xa, s):
            d = K.G.cyl((x + cx, cy), s["R"], s["z0"], s["z1"])
            out = d if out is None else out + d
        return out
    parts["brake"] = brake
    return dict(spec=s)


# ------------------------------------------------------------------------------------------------ gate
def wheels(prod):
    from items import g1_wheels as G1
    pj, ws = G1.wheel_centres(prod)
    P = {r["name"]: r for r in pj["parts"]}
    out = []
    for w in ws:
        if w["kind"] != "bogie_half":
            continue
        M = np.array(P[w["part"]]["maps"]["table"], float)
        Xb = float(M[0][0] * w["c"][0] + M[0][1] * w["c"][1] + M[0][3])
        out.append(dict(w, Xb=Xb, gear=w["part"][0]))
    for part in {w["part"] for w in out}:
        ws_ = sorted([w for w in out if w["part"] == part], key=lambda w: w["Xb"])
        for i, w in enumerate(ws_):
            w["axle"] = i
            w["n_axles"] = len(ws_)
    return pj, out


def g1a_layers(prod, pj):
    sys.path.insert(0, str(R11 / "g1" / "r9" / "n11" / "val"))
    import n10_val_deposit as Dv
    parts = {r["name"]: dict(bbox=r["bbox"]) for r in pj["parts"] if r["plate"] == "G1A"}
    sha, layers, supp, mass = Dv.gear_plate(Path(prod) / "sliced.3mf", 2, parts)
    return sha, layers


def wheel_rows(w, lay_part, R):
    """per band layer: (z_mid, hit fraction, counted rays)"""
    from shapely.geometry import Point
    from shapely.prepared import prep
    rows = []
    zs = sorted({(z, h) for (z, h, t) in lay_part})
    for z, h in zs:
        zm = z - h / 2
        if not (2.65 <= zm <= 3.25):
            continue
        g = lay_part.get((z, h, ALLOY_T))
        if g is None or g.is_empty:
            rows.append((round(zm, 3), 0.0, 72))
            continue
        pg = prep(g.intersection(Point(w["c"]).buffer(3.0, quad_segs=32)))
        hit = cnt = 0
        for t in np.linspace(0, 2 * np.pi, 72, endpoint=False):
            dx, dy = math.cos(t), math.sin(t)
            inside = lambda r: pg.contains(Point(w["c"][0] + r * dx, w["c"][1] + r * dy))
            if inside(2.70) or inside(2.75):
                continue
            cnt += 1
            edge = None
            for r in np.arange(2.68, 1.599, -0.01):
                if inside(r):
                    edge = r
                    break
            if edge is not None and abs(edge - R) <= 0.08:
                hit += 1
        rows.append((round(zm, 3), hit / cnt if cnt else 0.0, cnt))
    return rows


def evaluate(prod, R=None, unbraked_override=None):
    pj, ws = wheels(prod)
    it = (pj.get("n11_items") or {}).get("m2")
    s = it["info"]["spec"] if it else spec(0)
    R = R if R is not None else s["R"]
    sha, layers = g1a_layers(prod, pj)
    res = []
    for w in ws:
        unb = (w["gear"] == "B" and w["axle"] == 2) if unbraked_override is None else unbraked_override(w)
        rows = wheel_rows(w, layers.get(w["part"], {}), R)
        n = sum(1 for r in rows if r[2] >= 24 and r[1] >= 0.75)
        fmax = max([r[1] for r in rows] or [0.0])
        ok = (n == 0 and fmax <= 0.25) if unb else n >= 4
        res.append(dict(part=w["part"], axle=w["axle"], gear=w["gear"], unbraked=unb, layers=n, fmax=round(fmax, 3), ok=ok, rows=rows))
    return sha, res, R


def line(kind, tag, prod, J, key):
    sha, res, R = evaluate(prod)
    br = [r for r in res if not r["unbraked"]]
    ub = [r for r in res if r["unbraked"]]
    okb = len(br) == 16 and all(r["ok"] for r in br)
    oku = len(ub) == 4 and all(r["ok"] for r in ub)
    ok = okb and oku
    word = ("PASS" if ok else "FAIL") if kind == "GATE" else ("NEGATIVE CONTROL OK (fails as required)" if not ok else "CONTROL DID NOT FAIL")
    J[key] = dict(sha=sha, R=R, res=res)
    bad = ["%s/a%d(%d layers, f %.2f)" % (r["part"], r["axle"], r["layers"], r["fmax"]) for r in res if not r["ok"]]
    return "%s %s %s: disc perimeter at r %.2f +- 0.08: braked %d/%d wheels carry it on >= 4 band layers (min %s layers); B aft unbraked " \
           "%d/%d absent (max hit fraction %.2f <= 0.25) %s [G1A %s]" % (
               kind, tag, word, R, sum(r["ok"] for r in br), len(br), min([r["layers"] for r in br] or [0]),
               sum(r["ok"] for r in ub), len(ub), max([r["fmax"] for r in ub] or [0.0]), ("failing: " + ", ".join(bad[:6])) if bad else "",
               sha[:12])


def gate(prod, jout=None, ctl_aft=None):
    sys.path.insert(0, str(R11 / "tools")); import cfg
    ref = Path(cfg.get("ref.prod"))
    J = {}
    out = [line("GATE", "G-BRAKE", prod, J, "gate"), line("CONTROL", "G-BRAKE N10 G1A (r9e prod)", ref, J, "ctl_n10")]
    if ctl_aft:
        out.append(line("CONTROL", "G-BRAKE B-aft-braked variant (%s)" % Path(ctl_aft).parent.name, ctl_aft, J, "ctl_aft"))
    print("\n".join(out), flush=True)
    if jout:
        Path(jout).write_text(json.dumps(dict(lines=out, J=J), indent=1, default=str))
    return out


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "gate":
        gate(a[2], a[a.index("--json") + 1] if "--json" in a else None, a[a.index("--ctl-aft") + 1] if "--ctl-aft" in a else None)
