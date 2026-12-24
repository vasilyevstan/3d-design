"""r9/e SHA proof (r9/d/r9d_shas.py with the r9/e names): per-plate G-code SHA-256 (sliced.3mf entries vs deposits.pkl), 3MF/STL SHAs,
STL manifest digest, per-plate totals (G-code header: total estimated time / filament g / filament changes from result.json) -> r9/e/SHA256SUMS,
r9/d/r9e-shas.json.  usage: r9e_shas.py R9E_DIR ROUND"""
import hashlib, json, pickle, re, sys, zipfile
from pathlib import Path

G = Path(sys.argv[1]); RN = sys.argv[2]; D = G / RN
h = lambda b: hashlib.sha256(b).hexdigest()
dep = pickle.loads((D / "deposits.pkl").read_bytes())
res = json.loads((D / "result.json").read_text())
chg = {p["id"]: p.get("filament_change_times") for p in res.get("sliced_plates", [])}
out = {"plates": {}, "totals": {}}
with zipfile.ZipFile(D / "sliced.3mf") as z:
    for n in sorted(n for n in z.namelist() if n.endswith(".gcode")):
        b = z.read(n); out["plates"][n] = h(b)
        hd = b[:8000].decode(errors="replace")
        t = re.search(r"total estimated time: ([^\n;]+)", hd).group(1).strip()
        g = sum(float(x) for x in re.search(r"total filament weight \[g\] : ([\d.,]+)", hd).group(1).split(","))
        pid = int(re.search(r"plate_(\d+)", n).group(1))
        out["totals"][n] = dict(time=t, g=round(g, 2), changes=chg.get(pid))
for p, v in dep.items():
    print("deposits plate %s sha %s" % (p, v["sha"]))
for n, s in out["plates"].items():
    print("sliced.3mf %s sha256 %s  totals %s" % (n, s, out["totals"][n]))
dep_shas = sorted(v["sha"] for v in dep.values()); gz = sorted(out["plates"].values())
print("G-code entries == deposits.pkl plate SHAs:", dep_shas == gz)
lines = []
for f in sorted(D.rglob("*")):
    if f.is_file() and (f.suffix in (".stl", ".3mf") or f.name in ("deposits.pkl", "parts.json", "plates.json", "process.json", "machine.json", "result.json") or (f.name.startswith("f") and f.suffix == ".json" and len(f.stem) == 2)):
        lines.append("%s  %s/%s" % (h(f.read_bytes()), RN, f.relative_to(D).as_posix()))
stl = [l for l in lines if l.endswith(".stl")]
dig = h(("\n".join(stl) + "\n").encode())
print("print-byte files %d (STL %d); STL manifest digest %s" % (len(lines), len(stl), dig))
for n in ("assembly-ready.ok", "masses.json", "gate-lines.txt", "asmcheck_r6_prod.log", "insert_reg_f136j.log", "joint_f136j.log", "seat/g-rearlow-b10.json", "seat/gate_c02.json", "seat/gate_c02_v3b.json", "sock-f136j/deposited-fore.json", "sock_dep_f136j.log", "mouth_v2_f136j_prod.log", "mouth_v2_f136j_prod.json",
          "gather_lines_r9e.py", "g_insert_reg.py", "g_r9e.py", "g_r9e.json", "g_r9e.log", "g_r9e_seat.py", "g_r9e_seat.log", "p5_gcode3mf.log", "work/mk_p5.py", "work/splice_r9e.py", "splice_r9e.log", "reslice-raw/sliced.3mf", "chain_e.sh", "build_e.sh", "build_e_prod.out", "srcp/n10_g1_build.py", "ctl_z1980/stl/body/N-leg__fixed__white.stl", "ctl_k5deg/stl/body/N-leg__fixed__white.stl", "work/mk_gather_r9e.py",
          "g_ridge_r9e.py", "g_ridge_r9e.log",
          "srcp/n10_g1_geom.py", "seat/g1-gates.json", "prod/g1-gates.json"):
    f = G / n
    if f.is_file(): lines.append("%s  %s" % (h(f.read_bytes()), n))
(G / "SHA256SUMS").write_text("\n".join(lines) + "\n")
json.dump(dict(round=RN, plates=out["plates"], totals=out["totals"], deposits={p: v["sha"] for p, v in dep.items()}, stl_manifest_digest=dig,
               n_files=len(lines), gcode_eq_deposits=dep_shas == gz), open(G / "r9e-shas.json", "w"), indent=1)
for l in lines:
    if not l.endswith(".stl"): print(l)
