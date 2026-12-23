"""u11b Bambu temp cleanup: remove ONLY leaf folders <TMPDIR>/bamboo_model/<day>/<time>#<pid>#<n> whose <pid> is a slicer
process this u11b run started (gate P4 slice, off06 twin slice, kit-21 reslices) and that ps -p shows has exited.
Day folders, other PIDs, running PIDs and the GUI PID 92586 are never touched; no wildcards over dates."""
import os, shutil, subprocess
from pathlib import Path

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/u11b")
DAY = Path(os.environ.get("TMPDIR", "/var/folders/yf/8_qxcyx15k38c_n31fdbhcj40000gn/T/")) / "bamboo_model" / "Wed_Dec_23"
mine = set()
for f in (R / "gates/slice.log.slicerpids.raw", R / "gates/slice-off06.inner.log.slicerpids.raw"):
    mine |= {int(l) for l in f.read_text().split() if l.strip().isdigit()}
mine |= {int(l.split()[0]) for l in (R / "kit21/reslice/pids.txt").read_text().splitlines() if l.strip()}
mine -= {92586}
removed, running, others = [], [], 0
for leaf in sorted(DAY.iterdir()) if DAY.is_dir() else []:
    parts = leaf.name.split("#")
    if not (leaf.is_dir() and len(parts) == 3 and parts[1].isdigit()) or int(parts[1]) not in mine:
        others += 1
        continue
    if subprocess.run(["ps", "-p", parts[1]], capture_output=True).returncode == 0:
        running.append(leaf.name)
        continue
    shutil.rmtree(leaf)
    removed.append(leaf.name)
print(f"u11b bambu tmp cleanup: own exited slicer PIDs {sorted(mine)}; removed {len(removed)} {removed}; "
      f"kept (own, running) {running}; untouched other leaves {others}; day folder kept: {DAY.is_dir()} {DAY}")
