"""c4 Item 0 negative controls for packet_check.py (lead-fixes C2, C3); run as `packet_check.py <packet> <blend> --controls`.

The packet must PASS unchanged (checked on a linked copy, so its packet.json is not rewritten). Each control links the
packet into a scratch folder, replaces one file with a mutated copy and must FAIL with every failure on its own target row:
the four wiper objects removed from the topology manifest, one wiper object removed (3 left), a guard ID duplicated with
the guard row count held, the sentinel row replaced (count held), the G-wiper receipt naming another blend, the receipt
without its controls. Then face.guard_rows is recomputed from the packet's face report: it must reproduce the report's
guard rows, pass at the b6 witness and FAIL lens L photo-u at -0.00780 (the executed no-worse-than rule).

Under guard.json wiper_scope "excluded" (c6 Item 0, the owner excludes headlamp wipers and badges) the wiper controls are
a blade, an arm and the oval badge put back into the manifest, each failing on the excluded row; the G-wiper receipt
controls are retired with the stage, and lens L photo-u must still FAIL at -0.00780 (the wiper-only witness allowance no
longer governs, so the witness pass is not required).
"""
import json, math, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF = HERE.parent / "ref"
SENT = "guard: base rows missing or repeated in this report"
LENS_L = "IoU lens L photo-u"


def linked(src, dst, edit):
    """dst mirrors src by symlinks; the file `edit[0]` (relative) is a real copy rewritten by edit[1](json)."""
    rel, fn = edit
    dst.mkdir(parents=True)
    for e in os.listdir(src):
        if e != "packet.json" and e != rel.split("/")[0]:
            os.symlink(src / e, dst / e)
    parts = rel.split("/")
    s, d = src, dst
    for p in parts[:-1]:
        s, d = s / p, d / p
        d.mkdir()
        for e in os.listdir(s):
            if e != parts[parts.index(p) + 1]:
                os.symlink(s / e, d / e)
    j = json.load(open(src / rel))
    fn(j)
    json.dump(j, open(dst / rel, "w"), indent=1)


def check(pkt, blend):
    p = subprocess.run([sys.executable, str(HERE / "packet_check.py"), str(pkt), str(blend)], capture_output=True, text=True)
    return p.returncode, [l[len("PACKET FAIL "):] for l in p.stdout.splitlines() if l.startswith("PACKET FAIL ") and "(blend" not in l]


def drop(names):
    return lambda j: j.update(objects=[o for o in j["objects"] if o not in names])


def dup_guard(j):
    g = [i for i, r in enumerate(j["checks"]) if r["check"].startswith("guard ") and r["check"] != SENT]
    j["checks"][g[1]] = dict(j["checks"][g[0]])


def swap_sentinel(j):
    i = next(i for i, r in enumerate(j["checks"]) if r["check"] == SENT)
    j["checks"][i] = {"check": "guard extra: not the sentinel", "value": 0.0, "gate": "== 0", "pass": True}


def other_blend(j):
    j["provenance"]["blend_sha256"] = "48e232b44906ab62b96b1d94db2869d0e9ecf49df46dc2adcda2cd7418e9c920"


def no_controls(j):
    j["provenance"]["controls"] = False


def add(names):
    return lambda j: j.update(objects=sorted(set(j["objects"]) | set(names)))


SCOPE = json.load(open(REF / "guard.json")).get("wiper_scope")
EXCLUDED = [
    ("wiper_blade_present", "topology/manifest.json", add({"R headlamp wiper"}), "wiper_scope excluded: headlamp wiper objects"),
    ("wiper_arm_present", "topology/manifest.json", add({"L headlamp wiper arm"}), "wiper_scope excluded: headlamp wiper objects"),
    ("oval_badge_present", "topology/manifest.json", add({"Rear oval badge"}), "wiper_scope excluded: badge objects"),
    ("guard_id_duplicated", "face/report.json", dup_guard, "face: guard IDs not exactly once"),
    ("sentinel_replaced", "face/report.json", swap_sentinel, "face: guard sentinel row"),
]
CONTROLS = [
    ("wipers_absent", "topology/manifest.json", drop({"R headlamp wiper", "R headlamp wiper arm", "L headlamp wiper",
                                                      "L headlamp wiper arm"}), "wiper_scope active: wiper objects"),
    ("three_wipers", "topology/manifest.json", drop({"L headlamp wiper arm"}), "wiper_scope active: wiper objects"),
    ("guard_id_duplicated", "face/report.json", dup_guard, "face: guard IDs not exactly once"),
    ("sentinel_replaced", "face/report.json", swap_sentinel, "face: guard sentinel row"),
    ("receipt_other_blend", "wiper/wiper.json", other_blend, "wiper receipt not made from this blend"),
    ("receipt_no_controls", "wiper/wiper.json", no_controls, "wiper receipt controls"),
]


def nwt_control(pkt):
    sys.path.insert(0, str(HERE))
    import face as F
    g = json.load(open(REF / "guard.json"))
    rep = json.load(open(pkt / "face/report.json"))
    names = json.load(open(pkt / "topology/manifest.json"))["objects"]
    rows = [(r["check"], r["value"], r["gate"], r["pass"]) for r in rep["checks"] if not r["check"].startswith("guard")]
    got = [(n, v, ok) for n, v, _, ok in F.guard_rows(rows, names, g)[0]]
    want = [(r["check"], r["value"], r["pass"]) for r in rep["checks"] if r["check"].startswith("guard")]
    eq = lambda x, y: x == y or (isinstance(x, float) and isinstance(y, float) and math.isnan(x) and math.isnan(y))
    same = len(got) == len(want) and all(a[0] == b[0] and a[2] == b[2] and eq(a[1], b[1]) for a, b in zip(got, want))
    ch = g["face"]["changed"][LENS_L]
    out = {"reproduces_report": same}
    for tag, delta in (("at_witness", ch["no_worse_than"]["delta"]), ("at_-0.00780", -0.00780)):
        r2 = [(n, ch["base_value"] + delta if F.stable_id(n) == LENS_L else v, gt, ok) for n, v, gt, ok in rows]
        hit = [(n, ok) for n, _, _, ok in F.guard_rows(r2, names, g)[0] if n.startswith(f"guard {LENS_L}: ")]
        out[tag] = hit[0][1] if len(hit) == 1 else None
    out["ok"] = same and out["at_-0.00780"] is False and (SCOPE == "excluded" or out["at_witness"] is True)
    return out


def run(args):
    pkt, blend = Path(args[0]).resolve(), Path(args[1]).resolve()
    tmp = Path(tempfile.mkdtemp(prefix="pktctl_"))
    ok = True
    try:
        base = tmp / "baseline"
        linked(pkt, base, ("face/report.json", lambda j: None))
        rc, fl = check(base, blend)
        print(f"BASELINE {'PASS' if rc == 0 else 'FAIL'} {fl[:3]}")
        ok &= rc == 0
        for name, rel, fn, want in (EXCLUDED if SCOPE == "excluded" else CONTROLS):
            d = tmp / name
            linked(pkt, d, (rel, fn))
            rc, fl = check(d, blend)
            alone = rc == 1 and fl and all(f.startswith(want) for f in fl)
            ok &= bool(alone)
            print(f"CONTROL {name}: {'FAIL as required, on its own row' if alone else 'NOT AS REQUIRED'} (rc {rc}) {fl[:3]}")
        n = nwt_control(pkt)
        ok &= n["ok"]
        print(f"CONTROL no_worse_than -0.00780: {'FAIL as required' if n['ok'] else 'NOT AS REQUIRED'} {n}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("CONTROLS", "PASS" if ok else "FAIL")
    return 0 if ok else 1
