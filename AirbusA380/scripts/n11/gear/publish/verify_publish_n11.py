"""Verify the N11 staged publish set (PY verify_publish_n11.py <OUT>): every file in publish-files.txt exists, SHA256SUMS lists every one
of them except itself with the right sha, and every other file under OUT is in the declared not-published set. In-memory negative controls:
a flipped sha, a stray unlisted file and a missing listed file must each fail."""
import hashlib, os, sys

OUT = os.path.abspath(sys.argv[1])
NOT_PUBLISHED_PREFIX = ("views/n11/_src/n10/",)
NOT_PUBLISHED = {"scripts/n11/gear/publish/display-geo.npz"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


listed = open(os.path.join(OUT, "publish-files.txt")).read().split()
sums = [l.split("  ", 1) for l in open(os.path.join(OUT, "SHA256SUMS")).read().splitlines()]
disk = sorted(os.path.relpath(os.path.join(d, f), OUT) for d, _, fs in os.walk(OUT) for f in fs if f != ".DS_Store")
actual = {r: sha(os.path.join(OUT, r)) for r in disk}


def check(listed, sums, disk, actual):
    p = []
    sd = dict((f, s) for s, f in sums)
    if len(sd) != len(sums):
        p.append("duplicate SHA256SUMS rows")
    p += ["listed file missing on disk: " + f for f in listed if f not in actual]
    p += ["not in SHA256SUMS: " + f for f in listed if f != "SHA256SUMS" and f not in sd]
    p += ["SHA256SUMS row not listed: " + f for f in sd if f not in listed]
    p += ["sha mismatch: " + f for f, s in sd.items() if f in actual and actual[f] != s]
    p += ["unlisted file: " + f for f in disk if f not in listed and f not in NOT_PUBLISHED and not f.startswith(NOT_PUBLISHED_PREFIX)]
    return p


probs = check(listed, sums, disk, actual)
print("PUBLISH-SET", "PASS" if not probs else "FAIL", "| listed", len(listed), "| SHA256SUMS rows", len(sums), "| files on disk", len(disk),
      "| not published", sum(1 for f in disk if f not in listed), "| SHA256SUMS", actual["SHA256SUMS"])
for x in probs:
    print("PROBLEM", x)
v = next((f for f in listed if f.startswith("views/")), next(f for f in listed if f not in ("AirbusA380.blend", "SHA256SUMS", "publish-files.txt")))
ctl = {
    "flipped sha": (listed, [[("0" if s[0] != "0" else "1") + s[1:], f] if f == "AirbusA380.blend" else [s, f] for s, f in sums], disk, actual),
    "stray unlisted file": (listed, sums, disk + ["views/stray-ctl.png"], dict(actual, **{"views/stray-ctl.png": "0" * 64})),
    "missing listed file": (listed, sums, [f for f in disk if f != v], {k: s for k, s in actual.items() if k != v}),
}
caught = 0
for name, args in ctl.items():
    p = check(*args)
    caught += bool(p)
    print("CONTROL %s: %s" % (name, ("caught -> NEGATIVE CONTROL OK: " + p[0]) if p else "NOT CAUGHT"))
print("CONTROLS %d/%d caught" % (caught, len(ctl)))
sys.exit(0 if not probs and caught == len(ctl) else 1)
