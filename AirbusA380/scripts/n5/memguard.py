"""Run a command under a memory/disk guard: kill the whole process group if the summed RSS of the tree exceeds
MAX_GB (default 16) or free space on /System/Volumes/Data drops below MIN_FREE_GB (default 15).
usage: memguard.py [--max-gb 16] [--min-free-gb 15] -- cmd args...   (exit 137 on a guard kill)"""
import os, signal, subprocess, sys, time, shutil

args = sys.argv[1:]
mx, mf = 16., 15.
while args and args[0] != "--":
    if args[0] == "--max-gb":
        mx = float(args[1]); args = args[2:]
    elif args[0] == "--min-free-gb":
        mf = float(args[1]); args = args[2:]
    else:
        raise SystemExit("bad arg " + args[0])
cmd = args[1:]
p = subprocess.Popen(cmd, start_new_session=True)
peak = 0.


def tree_rss_gb(pid):
    out = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,rss="], capture_output=True, text=True).stdout.split("\n")
    kids, rss = {}, {}
    for ln in out:
        f = ln.split()
        if len(f) == 3:
            kids.setdefault(int(f[1]), []).append(int(f[0])); rss[int(f[0])] = int(f[2])
    tot, st = 0, [pid]
    while st:
        q = st.pop(); tot += rss.get(q, 0); st += kids.get(q, [])
    return tot/1048576


why = None
while p.poll() is None:
    g = tree_rss_gb(p.pid); peak = max(peak, g)
    free = shutil.disk_usage("/System/Volumes/Data").free/2**30
    if g > mx:
        why = "RSS %.1f GB > %.1f" % (g, mx)
    elif free < mf:
        why = "free disk %.1f GiB < %.1f" % (free, mf)
    if why:
        os.killpg(p.pid, signal.SIGKILL); p.wait()
        print("MEMGUARD KILL: %s (peak RSS %.2f GB) cmd %s" % (why, peak, " ".join(cmd)), file=sys.stderr, flush=True)
        sys.exit(137)
    time.sleep(1.)
print("MEMGUARD done rc %d peak RSS %.2f GB" % (p.returncode, peak), file=sys.stderr, flush=True)
sys.exit(p.returncode)
