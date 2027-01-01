"""A13 G-FINISH read harness (no metric code): runs the copied audit reader build/finish (edits i-iii only) with CLI
inputs into an output folder, optionally on a planted (control) road table. The reader's own functions do all metrics.

usage: finish_run.py OUT --kit K --sha S [--source P1F=proj.3mf] [--cradle DIR] [--plant NAME] [--link-cache DIR]
                     [--steps scan080,verify,surface095]
"""
import argparse, json, os, shutil, sys, time
from pathlib import Path
import numpy as np

B = Path(__file__).resolve().parents[2]            # n15/build
FIN = B / "finish"
sys.path.insert(0, str(FIN))
import a380 as a          # noqa: E402
import verify as V        # noqa: E402
import finish_plants as PL  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("out"); a.cli(p)
p.add_argument("--plate", default="P1F")
p.add_argument("--plant"); p.add_argument("--link-cache")
p.add_argument("--steps", default="scan080,verify,surface095")
p.add_argument("--no-wn", action="store_true", help="A15.2: skip the W_N location record (default: record)")
x = p.parse_args(); a.cli_apply(x)
# A15.2 W_N split: the scans run through finish/diag/measure_diag.py, a copy of measure.py whose only change is that it
# records the A45 cells (body XY) and N45 runs (body endpoints) it already counts (no metric change; diff = 3 lines).
# finish_gate.py splits the chin Z>=0.56 rows at W_N = body X 16.5-31.5, |Y| <= 5.6 from these records.
WN = not x.no_wn
if WN:
    sys.path.insert(0, str(FIN / "diag")); import measure_diag as qd  # noqa: E402
    a.q = qd
out = Path(x.out).resolve(); out.mkdir(parents=True, exist_ok=True)
assert a.digest(a.KIT.read_bytes()) == a.SHA, "kit sha"
a.HERE = out
if x.link_cache:
    for f in (f"{x.plate}-roads.npz",):
        if not (out / f).exists(): os.symlink(Path(x.link_cache).resolve() / f, out / f)
    f = f"{x.plate}-stream.json"
    if not (out / f).exists(): shutil.copy(Path(x.link_cache) / f, out / f)
if x.plant:
    orig, orig_prep = a.load, a.prepare
    memo = {}
    def load(plate):
        r, info, txt = orig(plate)
        if plate == x.plate:
            if "r" not in memo:
                memo["r"], memo["note"] = PL.apply(x.plant, r, info, a.CRADLE)
                json.dump(memo["note"], open(out / "plant.json", "w"), indent=1, default=float)
                print("PLANT", json.dumps(memo["note"], default=float)[:600], flush=True)
            r = memo["r"]; info = dict(info, plant=x.plant)
        return r, info, txt
    def prepare(plate):
        # planted rows keep the identity the plant gave them (cradle_flag); the reader's geometric classification is
        # otherwise unchanged (edit ii).
        r, info, role, cut, v, rad, z, m, s, br = orig_prep(plate)
        if plate == x.plate and "cradle_flag" in r:
            f = r["cradle_flag"].astype(bool); base = np.array(info["roles"], dtype="U32")[r["role"]]
            geo = (role == "Removable stock") & ~f
            m[f] = False; s[f] = True; role[f] = "Removable stock"
            role[geo] = base[geo]; m[geo] = ~np.isin(base[geo], a.q.A.NONPART); s[geo] = np.isin(base[geo], a.q.A.SUP)
            info["cradle_roads"] = int(f.sum())
        return r, info, role, cut, v, rad, z, m, s, br
    a.load, a.prepare = load, prepare
t0 = time.time()
run = dict(kit=str(a.KIT), sha=a.SHA, sources={k: str(v) for k, v in a.SOURCES.items()}, cradle=x.cradle, plant=x.plant,
           reader={f: a.digest((FIN / f).read_bytes()) for f in ("a380.py", "verify.py", "measure.py", "exact.py", "cad.py", "gcode_reader.py", "diag/measure_diag.py")},
           wn_record=WN)
json.dump(run, open(out / "run.json", "w"), indent=1)
for st in x.steps.split(","):
    print("STEP", st, round(time.time() - t0, 1), flush=True)
    if WN: qd.DIAG_A45.clear(); qd.DIAG_OV.clear()
    if st == "scan080": a.scan(x.plate, a.SCAN[x.plate])
    elif st == "verify": V.audit(x.plate, a.SCAN[x.plate], True)
    elif st == "surface095": a.scan(x.plate, .095, None, True)
    else: raise SystemExit(st)
    if WN and st in ("scan080", "surface095"):
        stp = a.SCAN[x.plate] if st == "scan080" else .095
        json.dump(dict(a45=qd.DIAG_A45, ov=qd.DIAG_OV, cell=stp * stp), open(out / f"diag-{stp:.3f}.json", "w"))
print("DONE", round(time.time() - t0, 1), flush=True)
