"""Append '<tag> HH:MM <msg>' to R11/progress.log (usage: plog.py TAG MSG...)."""
import sys, time
from pathlib import Path

LOG = Path(__file__).resolve().parents[1] / "progress.log"
line = "%s %s %s" % (sys.argv[1], time.strftime("%H:%M"), " ".join(sys.argv[2:]))
with open(LOG, "a") as f:
    f.write(line + "\n")
print(line)
