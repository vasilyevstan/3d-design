"""Fail-closed check of a review.sh packet (called by review.sh; can be re-run on an existing packet).

  python3 packet_check.py <packet-dir> <blend> [sha256 of the blend when the review started]

FAIL when: zebra, glance, no-glass or topology did not exit 0; views exited other than 0, or 1 with a failing row not
listed in ref/inherited_fails.json; an expected image or report is missing (four photo pairs, owner and palette renders
for every ref/cameras/owner-*.json, two no-glass pairs); the blend changed during the run; the topology export was not
made from this blend. Writes packet.json (blend sha256, git HEAD, exit codes, fails) into the packet.
"""
import glob, hashlib, json, os, subprocess, sys
from pathlib import Path
ANT = Path(__file__).resolve().parent.parent.parent
out, blend = sys.argv[1], str(Path(sys.argv[2]).resolve())
sha = hashlib.sha256(open(blend, "rb").read()).hexdigest()
sha0 = sys.argv[3] if len(sys.argv) > 3 else sha
ref, ant = str(ANT / "agents/ref"), str(ANT)
views = "photo-front photo-side photo-rear-left photo-rear-right"
rc = dict(l.split() for l in open(f"{out}/rc.txt") if l.strip())
fails = []
for k in ("zebra", "glance", "noglass", "topology"):
    if rc.get(k) != "0":
        fails.append(f"{k} exited {rc.get(k)}")
inherited = json.load(open(f"{ref}/inherited_fails.json"))["views"]
if rc.get("views") == "1" and os.path.exists(f"{out}/views/report.json"):
    new = sorted(set(json.load(open(f"{out}/views/report.json"))["failing"]) - set(inherited))
    if new:
        fails.append(f"views: failing rows not in inherited_fails.json: {new}")
elif rc.get("views") != "0":
    fails.append(f"views exited {rc.get('views')}")
owners = sorted(os.path.basename(p)[:-5] for p in glob.glob(f"{ref}/cameras/owner-*.json"))
need = (["views/report.json", "zebra/report.json", "glance/report.json", "noglass/report.json", "topology/topology.json",
         "topology/manifest.json"] + [f"glance/pair_{v}.jpg" for v in views.split()]
        + [f"glance/{k}_{o}.png" for o in owners for k in ("owner", "palette")]
        + [f"noglass/pair_photo-{v}.jpg" for v in ("front", "side")])
missing = [n for n in need if not os.path.exists(f"{out}/{n}")]
if missing:
    fails.append(f"missing {len(missing)} expected outputs, e.g. {missing[:4]}")
if sha != sha0:
    fails.append("the blend changed during the review")
if os.path.exists(f"{out}/topology/manifest.json") and json.load(open(f"{out}/topology/manifest.json"))["blend_sha256"] != sha:
    fails.append("topology export not made from this blend")
head = subprocess.run(["git", "-C", ant, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
dirty = subprocess.run(["git", "-C", ant, "status", "--porcelain", "--", "."], capture_output=True, text=True).stdout.splitlines()
json.dump({"blend": blend, "blend_sha256": sha, "git_head": head, "dirty_paths": len(dirty), "rc": rc,
           "inherited_views_fails": inherited, "owner_views": owners, "fails": fails}, open(f"{out}/packet.json", "w"), indent=1)
for f in fails:
    print("PACKET FAIL", f)
print("PACKET", "PASS" if not fails else "FAIL", f"(blend sha256 {sha[:12]}, views rc {rc.get('views')}, "
      f"{len(inherited)} inherited rows)")
sys.exit(1 if fails else 0)
