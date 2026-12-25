"""slice stand b10 plates with the gear G1 driver (P2S profile of n6/t1); temp cleanup disabled (conductor 21:20 stop order)"""
import sys, subprocess, hashlib, zipfile
from pathlib import Path
G = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear/g1/r8/src"); sys.path.insert(0, str(G))
import n10_g1_slice as D
D.PROFILE = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/b10/prof100")   # N11: n6/t1/slice was cleaned; s2c copies (same bytes the driver used)
D.S.clean_tmp = lambda pids, out: (out / "tmp_cleaned.json").write_text("[] (cleanup disabled by conductor order)")
out = Path(sys.argv[1]).resolve()
had = subprocess.run(["defaults", "read", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState"], capture_output=True).returncode == 0
subprocess.run(["defaults", "write", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState", "-bool", "YES"])
try: D.slice_round(out)
finally:
    if not had: subprocess.run(["defaults", "delete", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState"])
with zipfile.ZipFile(out / "sliced.3mf") as f:
    for nm in sorted(n for n in f.namelist() if n.endswith(".gcode")):
        raw = f.read(nm); print(nm, D.plate_stats(raw), hashlib.sha256(raw).hexdigest()[:16])
