"""C29 G-COST: header totals == independent recount; caps P1 <= 16:45:00, <= 240 g, <= 480 changes (FINAL-H H4).
usage: gcost_c29.py RUN|FILE.3mf [plate]   (prints the gate line; negative control: C26 integral pilot 608 / 21:23:58 / 308.55 g must fail)"""
import re, sys, zipfile, math
from pathlib import Path
CAP = dict(sec=16*3600+45*60, g=240.0, ch=480)
# FINAL-C per-plate caps (slice.py CAPS); None = no cap. FINAL-K K10: P2/P4 and the kit are gated separately.
PCAPS = {1: (16*3600+45*60, 240.0, 480), 2: (4*3600+30*60, None, 300), 3: (None, 18.0, 0), 4: (3600+15*60, None, None)}
KIT = (22*3600+45*60, 320.0)
def sec(s): return sum(int(v)*{"d":86400,"h":3600,"m":60,"s":1}[u] for v,u in re.findall(r"(\d+)([dhms])", s))
def caps(s, g, c, cap=None):
    cs, cg, cc = cap or (CAP["sec"], CAP["g"], CAP["ch"])
    bad = [n for n, ok in (("time", cs is None or s <= cs), ("grams", cg is None or g <= cg+1e-9), ("changes", cc is None or c <= cc)) if not ok]
    return bad


def changes(T, first):
    # FINAL-K K10: transitions seeded from the packed first_extruder (Metadata/plate_N.json)
    T = [first] + T
    return sum(a != b for a, b in zip(T, T[1:]))
run = Path(sys.argv[1]); PL = int(sys.argv[2]) if len(sys.argv) > 2 else 1
z = zipfile.ZipFile(run if run.suffix == ".3mf" else run/"P1.3mf"); g = z.read(f"Metadata/plate_{PL}.gcode").decode()
si = z.read("Metadata/slice_info.config").decode()
si = next(b for b in re.findall(r"<plate>.*?</plate>", si, re.S) if re.search(r'key="index" value="%d"' % PL, b))
h_t = re.search(r"total estimated time: ([^;\n]+)", g).group(1).strip()
h_w = [float(v) for v in re.search(r"total filament weight \[g\] : ([\d.,]+)", g).group(1).split(",")]
dens = [float(v) for v in re.search(r"; filament_density: ([\d.,]+)", g).group(1).split(",")]
dia = float(re.search(r"; filament_diameter: ([\d.]+)", g).group(1))
assert "M83" in g
tool, E, T, vf = 0, [0.0]*4, [], False
for ln in g.splitlines():
    m = re.match(r"^T([0-3])\s*$", ln)
    if m: tool = int(m.group(1)); T.append(tool); continue
    if ln.startswith("; VFLUSH_START"): vf = True
    elif ln.startswith("; VFLUSH_END"): vf = False
    if vf and ln.startswith(";VG1 "):   # firmware-executed purge of the P2S change macro (VFLUSH block only)
        ln = ln[1:].replace("VG1", "G1", 1)
    if ln[:3] in ("G1 ", "G2 ", "G3 ") or ln.startswith("G0 "):
        me = re.search(r"\bE(-?[\d.]+)", ln.split(";")[0])
        if me: E[tool] += float(me.group(1))
area = math.pi*(dia/2)**2
r_w = [e*area*d/1000 for e, d in zip(E, dens)]
import json as _json
first = int(_json.loads(z.read(f"Metadata/plate_{PL}.json"))["first_extruder"])
ch = changes(T, first)
ch_old = sum(a != b for a, b in zip(T, T[1:]))
si_t = int(re.search(r'key="prediction" value="(\d+)"', si).group(1))
si_w = float(re.search(r'key="weight" value="([\d.]+)"', si).group(1))
r_used = [v for v in r_w if v > 0.005] if len(h_w) < len(r_w) else r_w   # header lists the used filaments only
ok_tool = len(r_used) == len(h_w) and all(abs(a-b) <= max(0.02*a, 0.3) for a, b in zip(h_w, r_used)) and abs(sum(h_w)-si_w) < 0.05
# D-K10-COST: P1 keeps the per-tool equality; on P2/P4 (flush-into-infill) Bambu books the infill flush to another tool,
# so the plate gate there is the total (header == recount == slice_info within 0.3 g) and the per-tool split is reported.
ok_w = (ok_tool if PL == 1 else abs(sum(h_w) - sum(r_w)) <= 0.3) and abs(sum(h_w)-si_w) < 0.05
ok_t = abs(sec(h_t)-si_t) <= 60
bad = caps(sec(h_t), sum(h_w), ch, PCAPS[PL])
print(f"G-COST {'PASS' if ok_w and ok_t and not bad else 'FAIL'}: header {h_t} {sum(h_w):.2f} g ({','.join(map(str,h_w))}) {ch} changes (seeded from first_extruder T{first}; unseeded {ch_old}); "
      f"recount E-integral (G-code + VFLUSH purge) {sum(r_w):.2f} g ({','.join(f'{v:.2f}' for v in r_w)}), slice_info {si_t} s / {si_w} g; "
      f"header==recount {ok_w and ok_t} (per tool {ok_tool}); P{PL} caps {PCAPS[PL]} exceeded: {bad or 'none'}")
fails = [] if ok_w and ok_t and not bad else [f"P{PL}"]
fx = [0, 1] * 240 + [0, 1]            # 481 swaps after the T0 seed? seed 0 -> 0,1,0,1...: 481 transitions
n481 = changes(fx[1:], fx[0]) if changes(fx[1:], fx[0]) == 481 else changes(fx, 1)
assert n481 == 481, n481
nb481 = caps(0, 0, n481, PCAPS[1])
print(f"{'NEGATIVE CONTROL OK' if nb481 == ['changes'] else 'NEGATIVE CONTROL FAILED'}: G-COST 481-swap fixture -> {n481} changes, P1 caps exceeded {nb481}")
if nb481 != ["changes"]:
    fails.append("481 control")
if PL == 1 and run.suffix == ".3mf":   # kit gate (all plates of the file)
    ts, gs = 0, 0.0
    for k in range(1, 5):
        try:
            gk = z.read(f"Metadata/plate_{k}.gcode").decode()
        except KeyError:
            continue
        ts += sec(re.search(r"total estimated time: ([^;\n]+)", gk).group(1))
        gs += sum(float(v) for v in re.search(r"total filament weight \[g\] : ([\d.,]+)", gk).group(1).split(","))
    kb = [n for n, ok in (("time", ts <= KIT[0]), ("grams", gs <= KIT[1])) if not ok]
    print(f"G-COST kit {'PASS' if not kb else 'FAIL'}: {ts//3600}:{ts%3600//60:02d}:{ts%60:02d} {gs:.2f} g (caps 22:45:00 / 320 g) exceeded {kb or 'none'}")
    if kb:
        fails.append("kit")
nb = caps(sec("21h23m58s"), 308.55, 608)  # control
assert nb == ["time", "grams", "changes"], nb
print(f"NEGATIVE CONTROL OK: C26 integral pilot 608 / 21:23:58 / 308.55 g fails P1 caps on {nb} (by 4:38:58, 68.55 g, 128 changes)")
sys.exit(1 if fails else 0)
