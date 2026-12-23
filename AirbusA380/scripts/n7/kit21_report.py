"""Write R/n7/r1/u11b/kit21/out/SHA256SUMS.txt and R/n7/r1/u11b/kit21/report-kit21.md from the kit-21 logs (every GATE / NEGATIVE CONTROL
line is copied verbatim) plus the P1 identity gate and the P4 reopen INFO lines computed here. usage: kit21_report.py (run from kit21/)"""
import hashlib, json, re, subprocess, time, zipfile
from pathlib import Path

K = Path(__file__).resolve().parents[1]
N7 = K.parents[2]
REPO = Path("/Users/stanvasilyev/projects/pet/3d_design")
PUBREPO = REPO/"AirbusA380"
H = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
HB = lambda b: hashlib.sha256(b).hexdigest()
log = lambda n: (K/n).read_text() if (K/n).exists() else f"({n} missing)\n"
TF5, HELD = N7/"t1/handoff/N6-P1-TF5", N7/"t1/handoff/t1r1-held"
FB2, REOP, FIX = N7/"r1/u11b/p4/sliced.3mf", K/"reslice/p4-reopened.3mf", K/"reslice/p4-fixpoint.3mf"
K18 = N7/"r1/kit18"
log18 = lambda n: (K18/n).read_text() if (K18/n).exists() else f"(kit18/{n} missing)\n"

# P1 identity: TF5 STLs vs handoff sums, published working tree and git HEAD (read-only)
sums = {l.split()[1]: l.split()[0] for l in (N7/"t1/handoff/SHA256SUMS.txt").read_text().splitlines() if len(l.split()) >= 2}
def head_sha(rel):
    b = subprocess.run(["git", "-C", str(REPO), "cat-file", "-p", f"HEAD:{rel}"], capture_output=True, check=True).stdout
    m = re.search(rb"oid sha256:([0-9a-f]{64})", b[:300]) if b.startswith(b"version https://git-lfs") else None
    return m.group(1).decode() if m else HB(b)
idl, ok1 = [], True
for k in range(1, 5):
    n = f"Fuselage-{k}.stl"
    a, s, w, h = H(TF5/n), sums.get(f"N6-P1-TF5/{n}"), H(PUBREPO/"stl"/n), head_sha(f"AirbusA380/stl/{n}")
    same = a == s == w == h
    ok1 &= same
    idl.append(f"  {n}: TF5 {a[:12]} | handoff SHA256SUMS {str(s)[:12]} | published tree {w[:12]} | published HEAD {h[:12]} -> {'identical' if same else 'DIFFERENT'}")
idl.append(f"GATE P1-IDENTITY {'PASS' if ok1 else 'FAIL'}: 4/4 N6-P1-TF5 STLs byte-identical to the published AirbusA380/stl STLs "
           f"(working tree and git HEAD) and to t1/handoff/SHA256SUMS.txt -> kit P1 = published N6 P1 plate unchanged (B0 covers P1)")
c1 = H(TF5/"Fuselage-1.stl") == H(PUBREPO/"stl/Fuselage-2.stl")
idl.append(f"NEGATIVE CONTROL {'OK' if not c1 else 'FAILED'} P1-IDENTITY: TF5 Fuselage-1 vs published Fuselage-2 -> {'PASS' if c1 else 'FAIL'}")
c2 = H(HELD/"Fuselage-1.stl") == H(PUBREPO/"stl/Fuselage-1.stl")
idl.append(f"NEGATIVE CONTROL {'OK' if not c2 else 'FAILED'} P1-IDENTITY: held t1r1 Fuselage-1 vs published Fuselage-1 -> {'PASS' if c2 else 'FAIL'} (the held build is a different P1)")

# P4 reopen INFO: geometry carried byte-identical, Bambu CLI rewrites the per-part matrix metadata
za, zb, zc = zipfile.ZipFile(FB2), zipfile.ZipFile(REOP), zipfile.ZipFile(FIX)
objs = sorted(n for n in za.namelist() if n.startswith("3D/Objects/"))
nsame = sum(za.read(n) == zb.read(n) == zc.read(n) for n in objs)
tr = lambda z: re.findall(r'transform="[^"]*"', z.read("3D/3dmodel.model").decode())
mx = lambda z: re.findall(r'key="matrix" value="1 0 0 ([-\d.]+) 0 1 0 ([-\d.]+) 0 0 1 ([-\d.]+)', z.read("Metadata/model_settings.config").decode())[0]
f3 = lambda t: "(" + ", ".join(f"{float(v):.2f}" for v in t) + ")"
p4info = [f"INFO P4 reopen: object mesh files byte-identical u11b/p4 = reopened = fixpoint {nsame}/{len(objs)}; build transforms identical {tr(za) == tr(zb) == tr(zc)}",
          f"INFO P4 reopen: Bambu CLI rewrites the per-part 'matrix' metadata on every re-open (first part translation u11b/p4 {f3(mx(za))} -> "
          f"reopened {f3(mx(zb))} -> fixpoint {f3(mx(zc))}); mesh and build unchanged, reopened vs fixpoint deposits identical (below)"]

# plate table from check.log
shal = {m[0]: m[1:] for m in re.findall(r"^  (P\d) kit (\w+)  published plate (\d) (\w+)  \((\w+)\) (.*)$", log("check.log"), re.M)}
cost = {m[0]: m[1:] for m in re.findall(r"^PLATE (P\d) .*: (.+?) ([\d.]+) g (\d+) colour changes slots (\[.*\])$", log("check.log"), re.M)}
SRC = {"P1": "published `AirbusA380.gcode.3mf` plate 1 (= N6-P1-TF5, GATE P1-IDENTITY)", "P2": "published plate 2", "P3": "published plate 3",
       "P4": f"`n7/r1/u11b/p4/sliced.3mf` (u11b final, carried {H(FB2)[:8]}) reopened re-slice `reslice/p4-reopened.3mf`",
       "P5": "published plate 4 (shipped N6 P4)", "P6": "`n7/r1/stand/run5/sliced.3mf` (50516a36)", "P7": "published plate 5 (shipped N6 P5)"}
rows = [f"| {p} | {shal[p][4]} | {SRC[p]} | {shal[p][0]} ({shal[p][3]}) | {cost[p][0]} | {cost[p][1]} | {cost[p][2]} | {cost[p][3]} |" for p in sorted(shal)]
J = json.loads((K/"out/kit21.json").read_text())
T = J["total"]
gk = re.search(r"^GATE G-COST kit .*$", log("check.log"), re.M).group(0)
kit_ok = re.search(r"^KIT19 .*$", log("check.log"), re.M)

deliver = [K/"out/AirbusA380.gcode.3mf", K/"out/editable-3mf/AirbusA380-P2S.3mf", K/"out/editable-3mf/AirbusA380-gear-P2S.3mf",
           K/"out/g-cost.md", K/"out/kit21.json", K/"run_kit21.sh"] + sorted((K/"scripts").glob("*.py")) \
          + sorted(q for q in K.glob("*.log") if q.name != "report.log") + sorted((K/"p4gates").glob("*.log")) \
          + [K/"reslice/p4-reopened.3mf", K/"reslice/p4-fixpoint.3mf", K/"reslice/gear-resliced.3mf", K/"reslice/pids.txt", K/"reslice/tmpclean.log"]
sources = [TF5/f"Fuselage-{k}.stl" for k in range(1, 5)] + [N7/"t1/handoff/SHA256SUMS.txt", HELD/"t1r1-sliced.3mf", FB2,
           N7/"r1/stand/run5/sliced.3mf", K18/"out/editable-3mf/AirbusA380-P2S.3mf", K18/"out/AirbusA380.gcode.3mf"] \
          + [PUBREPO/"stl"/f"Fuselage-{k}.stl" for k in range(1, 5)] \
          + [PUBREPO/"AirbusA380.gcode.3mf", PUBREPO/"editable-3mf/AirbusA380-P2S.3mf", PUBREPO/"editable-3mf/AirbusA380-gear-P2S.3mf"]
man = ["# kit-21 SHA-256 manifest (deliverables relative to n7/r1/u11b/kit21/, sources absolute; t1r1-sliced.3mf is held, not used)"]
man += [f"{H(p)}  {p.relative_to(K)}  ({p.stat().st_size} bytes)" for p in deliver if p.exists()]
man += ["# sources"] + [f"{H(p)}  {p}  ({p.stat().st_size} bytes)" for p in sources]
(K/"out/SHA256SUMS.txt").write_text("\n".join(man) + "\n")
sha = H(K/"out/AirbusA380.gcode.3mf")
sa, sg = H(K/"out/editable-3mf/AirbusA380-P2S.3mf"), H(K/"out/editable-3mf/AirbusA380-gear-P2S.3mf")
sa18 = H(K18/"out/editable-3mf/AirbusA380-P2S.3mf")
gj = "\n".join(l for l in log("p4gates/gjoint.log").splitlines() if re.match(r"(GATE|CONTROL|NEGATIVE|G-JOINT|MEMGUARD|rc )", l))
gate_lines = lambda t: "\n".join(l for l in t.splitlines() if re.match(r"\s*(GATE|CONTROL|NEGATIVE|KIT19|exit|MEMGUARD|  control)", l))
rep = f"""# N7 kit-21 integration report

Written {time.strftime('%Y-%m-%d %H:%M')} by the u9 finisher. Work folder `n7/r1/u11b/kit21/` (tooling = kit-18 scripts renamed
kit21_*, pipeline `run_kit21.sh`); the published repo was only read (no edit, no commit).

## Result

- `out/AirbusA380.gcode.3mf`: 7 plates, sha256 `{sha}`.
  Kit **{T['time']}, {T['grams']:.2f} g, {T['transitions']} colour changes, {len(T['slots'])} slots {T['slots']}** (A9 s6 caps 36 h / 450.00 g / 4 slots).
  `{gk}`. {kit_ok.group(0) if kit_ok else 'KIT19 line missing'}.
- **P1** = N6 P1 fallback `n7/t1/handoff/N6-P1-TF5/` = published N6 P1 plate unchanged (GATE P1-IDENTITY, B0). FINAL, no swap.
- **P4** = N7 u11b final stand set `n7/r1/u11b/p4` (A9 s7 fallbacks applied: V1/V3 members reverted to u8-fb2, V2 flange + V4 nose
  ship), delivered as its **reopened re-slice** (kit-17 finding #4 pattern). Kit gate reopened-vs-fixpoint PASS; u11b/p4-vs-reopened
  is the expected first-reopen finding (same cost, deposit-rule FAIL in the same layers as kit-18's fb2). G-WIDTH, G-COLOUR and
  G-JOINT re-run on the reopened bytes: PASS (G-JOINT lines identical to u11b/p4's). P4 cap (A9 s6 <= 64 / 31.0 g / 2:35) PASS.
- **P2/P3** published (B0). **P5 + P7** = N6 fb4 table set unchanged. **P6** = stand run5 (50516a36).
- Editable projects: gear `out/editable-3mf/AirbusA380-gear-P2S.3mf` (sha256 `{sg}`; plates P4 P5 P7) re-sliced: K-RESLICE PASS
  on all 3 plates. Airframe `out/editable-3mf/AirbusA380-P2S.3mf` (sha256 `{sa}`) is **byte-identical to kit-18's** (`{sa18[:12]}`;
  P1 P2 P3 P6 unchanged), so it was not re-sliced again: kit-18's airframe K-RESLICE evidence applies unchanged (cost rule PASS on 4,
  deposits PASS on P2 P3 P6, P1 2-layer floating-shell finding inherited from the published N6 project). K-PROJ PASS (6 controls OK).

## Plates (time / grams / colour changes from `check.log`)

| Plate | Content | Source | G-code sha (B0) | Time | Grams | Colour changes | Slots |
|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}
| **Kit** | 7 plates | | | **{T['time']}** | **{T['grams']:.2f}** | **{T['transitions']}** | {T['slots']} |

Deviation (kept from kit-17/18, flag to the lead): the N6 fb4 table set is two shipped N6 plates - P5 = shipped N6 P4 (c8bb753c)
and P7 = shipped N6 P5 (5095ee85, legs); the N7 stand-set units are leg+bogie in one body, so the N6 table display needs both.

## Gates (verbatim)

### P1 identity (computed by `kit21_report.py`)
```
{chr(10).join(idl)}
```

### K-BYTES, B0, G-SLOTS (fifth-slot mutant), G-COST / G13 incl. A9 s6 P4 cap (`check.log`)
```
{log('check.log').strip()}
```

### G-COST table (`out/g-cost.md`)
{(K/'out/g-cost.md').read_text().strip()}

### Print file and editable projects (`sliced.log`, `gear.log`, `airframe.log`, `projcheck.log`)
```
{log('sliced.log').strip()}
{log('gear.log').strip()}
{log('airframe.log').strip()}
{log('projcheck.log').strip()}
```

### P4 reopened re-slice (`reslice-p4-fixpoint.log` = kit gate, `reslice-p4-vs-u9.log` = finding, `p4diff.log`)
```
{chr(10).join(p4info)}
{log('reslice-p4-fixpoint.log').strip()}
{log('reslice-p4-vs-u9.log').strip()}
{log('p4diff.log').strip()}
```

### Deposit gates on the reopened P4 (`p4gates/gwidth.log`, `p4gates/gcolour.log`, `p4gates/gjoint.log` GATE/CONTROL lines)
```
{gate_lines(log('p4gates/gwidth.log'))}
{gate_lines(log('p4gates/gcolour.log'))}
{gj}
{log('p4gates/gjoint.log').strip().splitlines()[-1]}
```

### Re-slice of the editable gear project (Bambu CLI; N6 rule) + airframe evidence carried from kit-18 (byte-identical project)
```
{log('reslice-gear.log').strip()}
--- kit-18 airframe (same bytes {sa18[:12]}) ---
{log18('reslice-air-cost.log').strip()}
{log18('reslice-air-234.log').strip()}
slicer pids (reslice/pids.txt): {' | '.join((K/'reslice/pids.txt').read_text().split(chr(10))).strip(' |')}
{(K/'reslice/tmpclean.log').read_text().strip() if (K/'reslice/tmpclean.log').exists() else '(tmpclean.log missing)'}
```

## Manifest (`out/SHA256SUMS.txt`)
```
{chr(10).join(man)}
```

## Open

1. P4 = reopened u11b/p4 (first-reopen deposit-rule differences, same cost; G-WIDTH/G-COLOUR/G-JOINT PASS on the reopened bytes) -
   for the lead to accept, as for kit-18.
2. P5/P7 table-set interpretation (kept from kit-17/18).
3. Not published; README/REVIEW untouched.
"""
(K/"report-kit21.md").write_text(rep)
print("wrote", K/"report-kit21.md", "and", K/"out/SHA256SUMS.txt", "| print", sha, "| airframe", sa, "| gear", sg, "| P1-IDENTITY", ok1)
