"""§25.16c / §25.17d full-kit cost gate over P1-P5.
usage: c25_kitgate25.py RUN1 [RUN2]   (RUN = dir with p123/ (C21 slice.py output), p4/, p5/)
Gate per run: kit <= 17h45m and <= 251.05 g; transitions P1 <= 281, P2 <= 141, P3 0, P4 0, P5 0 (C21 counter: adjacent
differing T0-T3 lines); P1-P3 objects = C21 (same source STLs, layout bounds identical to C21 data/layout.json for every
kept group; only the 4 main Gear_* units removed). With RUN2: totals (s, g) agree within 1%.
Controls (must FAIL): the P1 G-code scored against the P4 cap 0; the comparator fed run1 with +1.5% time."""
import json, re, sys, zipfile, hashlib, subprocess
from pathlib import Path
C21 = Path("/Users/stanvasilyev/projects/pet/3d_design/Boeing747")
CAP_S, CAP_G = 17 * 3600 + 45 * 60, 251.05
CAPS = {"P1": 281, "P2": 141, "P3": 0, "P4": 0, "P5": 0}
sec = lambda s: sum(int(v) * {"h": 3600, "m": 60, "s": 1}[u] for v, u in re.findall(r"(\d+)([hms])", s))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def trans(txt):
    T = re.findall(r"(?m)^\s*T([0-3])\s*$", txt); return sum(a != b for a, b in zip(T, T[1:]))

def gcodes(tmf):
    with zipfile.ZipFile(tmf) as z:
        return {int(re.search(r"plate_(\d+)", n).group(1)): z.read(n).decode(errors="replace")
                for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}

def run(R):
    R = Path(R); ok = True; rows = {}
    t123 = json.loads((R / "p123/times.json").read_text())
    g123 = gcodes(R / "p123/Boeing747-P2S.3mf")
    for k in (1, 2, 3):
        rows[f"P{k}"] = dict(s=sec(t123[str(k)]["total"]), g=sum(t123[str(k)]["grams"]), tr=trans(g123[k]),
                             sha=sha(R / "p123/Boeing747-P2S.3mf"))
    for P, sub, f in (("P4", "p4", "P4-legs.3mf"), ("P5", "p5", "P5-trucks.3mf")):
        t = json.loads((R / sub / "times.json").read_text())["1"]
        rows[P] = dict(s=sec(t["total"]), g=sum(t["grams"]), tr=trans(gcodes(R / sub / f)[1]), sha=sha(R / sub / f))
    for P, r in rows.items():
        good = r["tr"] <= CAPS[P]; ok &= good
        print(f"  {P}: {r['s']} s ({r['s']//3600}h{r['s']%3600//60:02d}m{r['s']%60:02d}s) {r['g']:.2f} g transitions {r['tr']} "
              f"(<= {CAPS[P]}) {'PASS' if good else 'FAIL'} sha {r['sha']}")
    S = sum(r["s"] for r in rows.values()); G = sum(r["g"] for r in rows.values())
    good = S <= CAP_S and G <= CAP_G; ok &= good
    print(f"  KIT {S} s ({S//3600}h{S%3600//60:02d}m{S%60:02d}s) {G:.2f} g (<= 17h45m00s / 251.05 g) {'PASS' if good else 'FAIL'}")
    # P1-P3 = C21 minus the 4 main gear units
    lay = json.loads((R / "p123/slice/layout.json").read_text()); ref = json.loads((C21 / "data/layout.json").read_text())
    want = {k for k in ref if not re.fullmatch(r"Gear_[LR]_(Wing|Body)", k)}
    same = set(lay) == want and all(lay[k]["plate"] == ref[k]["plate"] and
                                    max(abs(a - b) for a, b in zip(lay[k]["bounds"], ref[k]["bounds"])) < 1e-6 for k in want)
    st = (R / "p123/stl").resolve() == (C21 / "stl").resolve()
    dirty = subprocess.run(["git", "-C", str(C21.parent), "status", "--porcelain", "Boeing747/stl", "Boeing747/data/geometry.json"],
                           capture_output=True, text=True).stdout.strip()
    dirty += subprocess.run(["git", "-C", str(C21.parent), "diff", "--stat", "2bd6acd", "HEAD", "--", "Boeing747/stl",
                             "Boeing747/data/geometry.json", "Boeing747/scripts/slice.py"], capture_output=True, text=True).stdout.strip()
    good = same and st and not dirty; ok &= good
    print(f"  P1-P3 = C21 objects minus main gears: groups {sorted(set(ref) - set(lay))} removed, layout identical {same}, "
          f"source stl = C21 {st}, C21 stl/geometry/slice.py = git 2bd6acd and clean {not dirty} -> {'PASS' if good else 'FAIL'}")
    return ok, S, G, g123

res = [run(r) for r in sys.argv[1:]]
for r, x in zip(sys.argv[1:], res): print(f"KIT RUN {Path(r).name} {'PASS' if x[0] else 'FAIL'}")
ok = all(x[0] for x in res)
agree = lambda a, b: abs(a[1] - b[1]) <= .01 * max(a[1], b[1]) and abs(a[2] - b[2]) <= .01 * max(a[2], b[2])
if len(res) == 2:
    good = agree(res[0], res[1]); ok &= good
    print(f"KIT AGREE {'PASS' if good else 'FAIL'} time {res[0][1]} vs {res[1][1]} s, mass {res[0][2]:.2f} vs {res[1][2]:.2f} g (within 1%)")
c1 = trans(res[0][3][1])
print(f"  {'NEGATIVE CONTROL OK' if c1 > CAPS['P4'] else 'CONTROL DID NOT FAIL'} P1 G-code scored at the P4 cap: {c1} transitions > 0 -> FAIL")
fake = (True, int(res[0][1] * 1.015), res[0][2], None)
cf = not agree(res[0], fake)
print(f"  {'NEGATIVE CONTROL OK' if cf else 'CONTROL DID NOT FAIL'} agreement with run time +1.5% ({res[0][1]} vs {fake[1]} s) -> FAIL")
ok &= c1 > 0 and cf
print("KITGATE25", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
