"""N5 G13 cost gate on the shipped print file (or the two gated projects).

    n5_g13.py ARCHIVE.gcode.3mf [ARCHIVE2 ...]

Per plate, from the plate G-code itself:
  time      = Bambu's model printing time (c2_issue.plate_costs)
  grams     = header 'total filament weight' (includes prime tower and flushes)
  changes   = colour changes counted from first_extruder: the T sequence of the plate (first selection T = first_extruder),
              number of x != previous; the first selection is NOT a change.
  tower     = grams check: deposited E of every printed feature (prime tower included) + firmware-flush E, converted at
              1.75 mm / 1.26 g/cm3, must equal the header grams within 2 %.
Caps (ruling A): total <= 36 h / 450 g; P1 <= 19 h / 260 g / 300; P3 <= 7 h / 95 g / 190; gear plates P4,P5 <= 3 h / 10 g / 0
changes each; stand P6 <= 35 g.
Negative controls (each must make the gate FAIL): over-cap archive (P1 grams x1.2); first selection counted as a change;
prime tower omitted from the grams check."""
import sys, re, zipfile, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from c2_issue import plate_costs

FACTOR = np.pi*(1.75/2)**2*1.26/1000
CAPS = {"P1": ((1,), 19*3600, 260., 300), "P3": ((3,), 7*3600, 95., 190), "P4": ((4,), 3*3600, 10., 0), "P5": ((5,), 3*3600, 10., 0),
        "P6": ((6,), None, 35., None), "total": ((1, 2, 3, 4, 5, 6), 36*3600, 450., None)}


def measure(path, names):
    rows, out = plate_costs(path)[0], {}
    with zipfile.ZipFile(path) as z:
        si = z.read("Metadata/slice_info.config").decode()
        blocks = {int(re.search(r'key="index" value="(\d+)"', b)[1]): b for b in si.split("<plate>")[1:]}
        for k, r in enumerate(rows, 1):
            raw = z.read(f"Metadata/plate_{k}.gcode")
            body = raw.split(b"; CHANGE_LAYER", 1)[-1].split(b"; MACHINE_END_GCODE_START", 1)[0]
            seq = [int(t) for t in re.findall(rb"(?m)^T([0-3])\s*$", raw)]
            fil = [int(i)-1 for i in re.findall(r'<filament id="(\d+)"', blocks.get(k, ""))]
            # stated first tool: the first explicit selection, or (single-tool stream, no explicit T0..T3) the plate's one filament
            first = seq[:1] or fil[:1]
            feat, e = b"", {}
            for line in body.splitlines():
                if line.startswith(b"; FEATURE:"):
                    feat = line[10:].strip().decode()
                elif line.startswith(b"G1 ") or line.startswith(b"G2 ") or line.startswith(b"G3 "):
                    cmd = line.split(b";")[0]
                    m = re.search(rb"\bE(-?[\d.]+)", cmd)
                    if m and float(m[1]) > 0 and (b" X" in cmd or b" Y" in cmd):   # deposits only (no un-retracts)
                        e[feat] = e.get(feat, 0.)+float(m[1])
            out[names[k-1]] = dict(seconds=r["seconds"], time=r["time"], grams=r["grams"], seq=seq, first=first,
                                   flush_g=r.get("flush_grams", 0.), feat_g={f: v*FACTOR for f, v in e.items()})
    return out


def changes(p, count_first=False):
    """the selection stream starts at the stated first tool (the initial state, not a change); every later selection that
    differs from the previous one is a change. count_first (control) also counts the initial selection."""
    s = list(p["seq"]) or list(p["first"])
    if p["first"] and s[0] != p["first"][0]:
        s = list(p["first"])+s
    return sum(a != b for a, b in zip(s, s[1:])) + (1 if count_first and s else 0)


EXPECT = {"P1": 279, "P3": 168}     # C06: exact transitions on the shipped P1 / P3 payloads (P1: 280 T0..T3 + 1 T65535 unload)


def fixture():
    """single-selection zero-change stream initialised to the stated first tool (T2, as P4)"""
    return {"seq": [], "first": [2]}


def gate(P, count_first=False, drop_tower=False, scale_p1=1.):
    ok, lines = True, []
    for k, p in P.items():
        g = sum(v for f, v in p["feat_g"].items() if not (drop_tower and f == "Prime tower")) + p["flush_g"]
        dev = abs(g - p["grams"])/p["grams"]
        good = dev <= .02
        ok &= good
        lines.append(f"  {k} grams check: features {g:.2f} g (tower {p['feat_g'].get('Prime tower', 0.):.2f}, flush {p['flush_g']:.2f}) "
                     f"vs header {p['grams']:.2f} g dev {dev*100:.2f}% -> {'ok' if good else 'FAIL'}")
    for name, (js, s, gcap, ccap) in CAPS.items():
        sec = sum(P[f"P{j}"]["seconds"] for j in js)
        gr = sum(P[f"P{j}"]["grams"]*(scale_p1 if j == 1 else 1.) for j in js)
        ch = sum(changes(P[f"P{j}"], count_first) for j in js)
        exact = all(changes(P[f"P{j}"], count_first) == EXPECT[f"P{j}"] for j in js if f"P{j}" in EXPECT) if len(js) == 1 else True
        good = (s is None or sec <= s) and gr <= gcap and (ccap is None or ch <= ccap) and exact
        ok &= good
        lines.append(f"  {name:5s} {int(sec)//3600}h{int(sec)%3600//60:02d}m {gr:.2f} g {ch} changes (cap {'-' if s is None else s//3600}h/"
                     f"{gcap} g/{'-' if ccap is None else ccap}) -> {'PASS' if good else 'FAIL'}")
    return ok, lines


def main(args):
    P = {}
    if len(args) == 1:
        P = measure(args[0], [f"P{j}" for j in range(1, 7)])
    else:    # airframe project (P1,P2,P3,P6) + gear project (P4,P5)
        P.update(measure(args[0], ["P1", "P2", "P3", "P6"]))
        P.update(measure(args[1], ["P4", "P5"]))
    for k in sorted(P):
        p = P[k]
        print(f"{k}: {p['time']} {p['grams']:.2f} g changes {changes(p)} (first selection T{p['first'][0] if p['first'] else '-'})")
    for k, n in EXPECT.items():
        raw_t = len(P[k]["seq"])
        print(f"  {k} exact: {changes(P[k])} transitions (expect {n}), {raw_t} T0..T3 selections incl. the first")
    fx = fixture(); print(f"  fixture single selection T2: changes {changes(fx)} (must be 0), first counted {changes(fx, True)}")
    assert changes(fx) == 0
    ok, lines = gate(P)
    print("\n".join(lines))
    print("GATE G13 cost:", "PASS" if ok else "FAIL")
    ctl = {"over-cap archive (P1 grams x1.2)": gate(P, scale_p1=1.2)[0], "first selection counted as a change": gate(P, count_first=True)[0],
           "first selection counted, single-tool fixture vs 0-change cap": changes(fixture(), True) <= 0,
           "prime tower omitted": gate(P, drop_tower=True)[0]}
    for k, v in ctl.items():
        print(f"  control {k}: gate {'PASS (control NOT caught)' if v else 'FAIL'}")
    print("NEGATIVE CONTROL", "OK" if not any(ctl.values()) else "FAILED")
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "seq"} for k, v in P.items()}, open(Path(args[-1]).with_suffix(".g13.json"), "w"), indent=1)
    sys.exit(0 if ok and not any(ctl.values()) else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
