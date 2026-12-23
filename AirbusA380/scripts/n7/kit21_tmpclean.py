"""Remove the Bambu temp leaf folders <TMPDIR>/bamboo_model/Wed_Dec_23/<time>#<pid>#<n> of the slicer processes this kit started
(reslice/pids.txt) once ps -p shows they exited. Day folders, other PIDs, running PIDs and the GUI PID 92586 are never touched.
usage: kit21_tmpclean.py (run from kit21/)"""
import shutil, subprocess
from pathlib import Path

DAY = Path("/var/folders/yf/8_qxcyx15k38c_n31fdbhcj40000gn/T/bamboo_model/Wed_Dec_23")
mine = {int(l.split()[0]) for l in Path("reslice/pids.txt").read_text().splitlines() if l.strip()} - {92586}
removed, kept_running, others = [], [], []
for leaf in sorted(DAY.iterdir()) if DAY.is_dir() else []:
    parts = leaf.name.split("#")
    if not (leaf.is_dir() and len(parts) == 3 and parts[1].isdigit()):
        others.append(leaf.name); continue
    pid = int(parts[1])
    if pid not in mine:
        others.append(leaf.name); continue
    if subprocess.run(["ps", "-p", str(pid)], capture_output=True).returncode == 0:
        kept_running.append(leaf.name); continue
    shutil.rmtree(leaf)
    removed.append(leaf.name)
print(f"bambu tmp cleanup (leaf <time>#<pid>#<n> only, own exited slicer PIDs {sorted(mine)} only, 92586/running PIDs/day folders "
      f"never touched): removed {len(removed)} {removed} kept (own, still running) {len(kept_running)} {kept_running} "
      f"untouched (other PIDs) {len(others)} {others}")
print("day folder left:", DAY.is_dir(), DAY.name)
