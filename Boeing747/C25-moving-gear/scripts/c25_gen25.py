"""§25.12a effectiveness gate (12.x): is the split-part generator honoured? Proven from the G-code.

usage: c25_gen25.py P4DIR [--ref7 PILOT7DIR] [--c21 C21DIR]
Signals per leg, on Inner/Outer wall roads:
  loops = maximal chains of consecutive extrusion segments (start == previous end, same object/feature/z);
  variable fraction = length share of loops whose width varies along the loop by > .002 (Arachne signature; Classic = constant).
INSIDE (eye part: segment midpoint r <= .90 from the pivot axis, pivot-frame z -.355..+.29):
  - every wall width in [.395, .465] (constant .40-.46 Classic widths);
  - variable fraction <= pilot 7 inside + .02;
  - per course, width quantiles (0, .25, .5, .75, 1) match pilot 7 within .01.
OUTSIDE (r > 1.2: strut, braces, rods, key):
  - variable fraction >= 0.5 x the C21 gear unit's (same family), i.e. Arachne like C21.
Controls (must FAIL): pilot 7 OUTSIDE (Classic leg); pilot 4 INSIDE (Arachne eye).
"""
import collections, json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve()
SRC = HERE.with_name("paths.py").read_text().split("def to_bed")[0].replace("sweep)*r/.25", "sweep)*r/.005")
D = Path(sys.argv[1]).resolve(); a = sys.argv[2:]
K = Path("/Volumes/BigMac_Ext/copilot_tmp/antares_tmp/c25-kit")
R7 = Path(a[a.index("--ref7") + 1]) if "--ref7" in a else K / "p4-pilot7"
C21 = Path(a[a.index("--c21") + 1]) if "--c21" in a else K / "c21g"
P4c = K / "p4-pilot4"
ns = {}; sys.argv = [sys.argv[0], str(D)]; exec(SRC, ns); paths = ns["paths"]
WALL = ("Inner wall", "Outer wall")


def loops(d, objs):
    out = collections.defaultdict(list); cur = None; prev = None
    for k, f, t, z, w, x, y, X, Y, e in paths(d):
        if k.split("~")[0] not in objs or f not in WALL or (x == X and y == Y): prev = None; continue
        key = (k, f, round(z, 4)); k = k.split("~")[0]   # §25.13: "<leg>~E" roads merge under the leg; loops stay per object
        if prev is None or prev[0] != key or abs(prev[1] - x) > 1e-4 or abs(prev[2] - y) > 1e-4:
            cur = []; out[k].append((key, cur))
        cur.append((w, x, y, X, Y)); prev = (key, X, Y)
    return out


def stats(lps, sel):
    """sel(z, xm, ym) -> bool on segment midpoints; returns variable fraction, widths per course, all widths."""
    tot = var = 0.; per = collections.defaultdict(list); allw = []
    for (k, f, z), segs in lps:
        s = [q for q in segs if sel(z, (q[1] + q[3]) / 2, (q[2] + q[4]) / 2)]
        if not s: continue
        ws = np.array([q[0] for q in segs]); L = sum(math.hypot(q[3] - q[1], q[4] - q[2]) for q in s)
        tot += L; var += L if ws.max() - ws.min() > .002 else 0
        per[z] += [q[0] for q in s]; allw += [q[0] for q in s]
    return dict(frac=var / tot if tot else float("nan"), length=tot, per=per, w=np.array(allw))


def leg_sel(d, k, inside):
    L = json.loads((d / "slice/layout.json").read_text())[k]; ox, oy, oz = L["offset"]
    if inside: return lambda z, x, y: math.hypot(x - ox, y - oy) <= .90 and -.355 < z - oz <= .29 + 1e-6
    return lambda z, x, y: math.hypot(x - ox, y - oy) > 1.2


def quant_match(p, r):
    worst = 0.; zs = sorted(set(p) & set(r))
    for z in zs:
        worst = max(worst, float(np.max(np.abs(np.quantile(p[z], [0, .25, .5, .75, 1]) - np.quantile(r[z], [0, .25, .5, .75, 1])))))
    return worst, len(zs), sorted(set(p) ^ set(r))


WELD = any("~" in k for k in json.loads((D / "slice/layout.json").read_text()))
legs = [k for k in json.loads((D / "slice/layout.json").read_text()) if k.startswith("Leg_") and "~" not in k]
lp = loops(D, set(legs)); l7 = loops(R7, set(legs)); l4 = loops(P4c, set(legs))
l21 = loops(C21, {f"Gear_{k[4:]}" for k in legs})
res = {}; ok = True
for k in legs:
    fam = k.split("_")[-1]
    i8, i7, i4 = (stats(x[k], leg_sel(dd, k, True)) for x, dd in ((lp, D), (l7, R7), (l4, P4c)))
    o8, o7 = (stats(x[k], leg_sel(dd, k, False)) for x, dd in ((lp, D), (l7, R7)))
    c = stats(l21[f"Gear_{k[4:]}"], lambda z, x, y: True)
    qm, nz, unmatched = quant_match(i8["per"], i7["per"])
    rng = (float(i8["w"].min()), float(i8["w"].max())) if len(i8["w"]) else (0, 0)
    if WELD:   # §25.13d: inside E = pilot 7 +-.01 (range and per-course quantiles), variable fraction 0
        r7 = (float(i7["w"].min()), float(i7["w"].max()))
        in_ok = bool(len(i8["w"]) and r7[0] - .01 <= rng[0] and rng[1] <= r7[1] + .01 and i8["frac"] == 0 and qm <= .01 and not unmatched)
        print(f"  (§25.13) pilot 7 inside range {r7[0]:.4f}..{r7[1]:.4f} +-.01; variable fraction must be 0")
    else:
        in_ok = bool(len(i8["w"]) and .395 <= rng[0] and rng[1] <= .465 and i8["frac"] <= i7["frac"] + .02 and qm <= .01 and not unmatched)
    out_ok = bool(o8["frac"] >= .5 * c["frac"])
    print(f"{k}: 12.x INSIDE {'PASS' if in_ok else 'FAIL'} widths {rng[0]:.4f}..{rng[1]:.4f} (.395-.465) variable {i8['frac']:.4f} "
          f"(pilot 7 {i7['frac']:.4f} +.02) quantiles vs pilot 7 max {qm:.4f} over {nz} courses (<=.01) unmatched courses {unmatched}")
    print(f"  12.x OUTSIDE {'PASS' if out_ok else 'FAIL'} variable {o8['frac']:.4f} >= .5 x C21 {c['frac']:.4f} (Arachne)")
    # controls
    c7 = o7["frac"] >= .5 * c["frac"]
    qm4, _, un4 = quant_match(i4["per"], i7["per"])
    r4 = (float(i4["w"].min()), float(i4["w"].max()))
    c4 = (.395 <= r4[0] and r4[1] <= .465 and i4["frac"] <= i7["frac"] + .02 and qm4 <= .01 and not un4) if not WELD else \
        (r7[0] - .01 <= r4[0] and r4[1] <= r7[1] + .01 and i4["frac"] == 0 and qm4 <= .01 and not un4)
    assert not c7 and not c4, (k, o7["frac"], c["frac"], r4, i4["frac"], qm4)
    print(f"  NEGATIVE CONTROL OK pilot 7 (Classic leg) OUTSIDE variable {o7['frac']:.4f} < .5 x C21 -> FAIL; "
          f"pilot 4 (Arachne eye) INSIDE widths {r4[0]:.4f}..{r4[1]:.4f} variable {i4['frac']:.4f} quantiles {qm4:.4f} -> FAIL")
    res[k] = dict(inside_ok=in_ok, outside_ok=out_ok, inside=dict(range=rng, frac=i8["frac"], quant=qm, courses=nz, unmatched=unmatched),
                  outside=dict(frac=o8["frac"], c21=c["frac"]), control7=o7["frac"], control4=dict(range=r4, frac=i4["frac"], quant=qm4))
    ok &= in_ok and out_ok
print(f"12.x GENERATOR {'HONOURED' if ok else 'NOT HONOURED'}")
(D / "gen25.json").write_text(json.dumps(res, indent=1, default=float))
sys.exit(0 if ok else 1)
