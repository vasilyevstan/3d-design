"""N7 kit-21: run Bambu CLI re-slices (`--slice 0 --export-3mf DST SRC`) in kit21/reslice/, recording each slicer PID I start
(reslice/pids.txt) so only those processes' temp folders are cleaned afterwards (kit21_tmpclean.py).
usage: kit21_slice.py LABEL SRC.3mf DST.3mf [LABEL SRC DST ...]   (run in sequence)"""
import subprocess, sys, time
from pathlib import Path

BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
D = Path(__file__).resolve().parents[1]/"reslice"
D.mkdir(exist_ok=True)
a = sys.argv[1:]
rc = 0
for label, src, dst in zip(a[0::3], a[1::3], a[2::3]):
    t0 = time.time()
    with open(D/f"{label}.log", "wb") as log:
        p = subprocess.Popen([BS, "--slice", "0", "--export-3mf", str(Path(dst).resolve()), str(Path(src).resolve())],
                             cwd=D, stdout=log, stderr=subprocess.STDOUT)
        with open(D/"pids.txt", "a") as f:
            f.write(f"{p.pid} {label} {time.strftime('%H:%M:%S')}\n")
        r = p.wait()
    print(f"{label}: pid {p.pid} exit {r} {time.time() - t0:.0f} s -> {dst}", flush=True)
    rc |= r
    if r:
        break
sys.exit(rc)
