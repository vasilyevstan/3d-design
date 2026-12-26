"""N12 amend1 A1.1 CAPS gate, read-only on a packed kit's totals JSON (a3_kit.py -totals.json, re-derived from the packed members).
P3 <= 9:25 / 128.0 g / 235; kit (costed plates) <= 68 h / 920 g / 800 changes / 4 colours; G1W+G1A+P0 <= 3:35 / 40.2 / 78; STAND <= 1:45 / 30 g / 0.
Control (must FAIL): the same totals with P3 planted at 128.5 g. usage: caps_a1.py TOTALS.json KIT.gcode.3mf"""
import sys, json, zipfile, re, copy, hashlib
T = json.load(open(sys.argv[1])); kit = sys.argv[2]
ksha = hashlib.sha256(open(kit, "rb").read()).hexdigest()
assert ksha == T["out_sha256"], ("totals not for this kit", ksha[:12], T["out_sha256"][:12])
z = zipfile.ZipFile(kit); cols = json.loads(z.read("Metadata/project_settings.config"))["filament_colour"]
def check(T):
    P = {p["slot"]: p for p in T["plates"]}; cost = [p for p in T["plates"] if p["slot"] != "C1"]
    rows = []
    p3 = P["P3"]; rows.append(("P3", p3["time_h"], p3["grams"], p3["changes"], (9 + 25 / 60, 128.0, 235)))
    g = [P[s] for s in ("G1W", "G1A", "P0")]
    rows.append(("G1W+G1A+P0", sum(x["time_h"] for x in g), sum(x["grams"] for x in g), sum(x["changes"] for x in g), (3 + 35 / 60, 40.2, 78)))
    s = P["STAND"]; rows.append(("STAND", s["time_h"], s["grams"], s["changes"], (1.75, 30.0, 0)))
    rows.append(("KIT", sum(x["time_h"] for x in cost), sum(x["grams"] for x in cost), sum(x["changes"] for x in cost), (68.0, 920.0, 800)))
    ok = all(t <= c[0] + 1e-9 and gr <= c[1] + 1e-9 and ch <= c[2] for _, t, gr, ch, c in rows) and len(set(cols)) <= 4
    return ok, rows
ok, rows = check(T)
for n, t, gr, ch, c in rows: print("  %-11s %7.3f h %7.2f g %4d ch  cap %.3f h / %.1f g / %d -> %s" % (n, t, gr, ch, c[0], c[1], c[2], "PASS" if (t <= c[0] + 1e-9 and gr <= c[1] + 1e-9 and ch <= c[2]) else "FAIL"))
print("GATE CAPS-A1 kit %s: colours %d (<= 4); %s -> %s" % (ksha[:12], len(set(cols)), "all rows within caps" if ok else "a row over cap", "PASS" if ok else "FAIL"))
C = copy.deepcopy(T); [p.update(grams=128.5) for p in C["plates"] if p["slot"] == "P3"]
okc, _ = check(C)
print("CONTROL CAPS-A1-P3-128.5g: P3 planted at 128.5 g -> %s" % ("PASS -> NEGATIVE CONTROL BROKEN" if okc else "FAIL (as required) NEGATIVE CONTROL OK"))
