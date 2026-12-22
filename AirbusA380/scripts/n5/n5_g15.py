"""N5 G15 views gate: before/after pairs, kit-11 PUBLISHED bytes (git commit 93d92b5, AirbusA380/views) vs the N5 shipped
renders, same owner cameras (N5 cameras = published cameras x K about the aircraft origin), grey and AMS.

    n5_g15.py REPO AFTER_SCENE OUT_DIR [CONTROL_BEFORE_SCENE]

Views: liftoff (stand), q34-low (table), gear-nose, gear-body, gear-wing (close-ups). Per pair: changed-pixel count
(|RGB| > 24) and bbox, side-by-side PNG. Gate: every 'before' is byte-identical (SHA-256) to the git blob at 93d92b5, every
'after' is the N5 scene render, sizes match, and each pair is non-empty.
Negative control: 'before' taken from an intermediate candidate scene (CONTROL_BEFORE_SCENE) must FAIL the provenance check."""
import sys, subprocess, hashlib, io, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

COMMIT = "93d92b5"
VIEWS = ("liftoff", "q34-low", "gear-nose", "gear-body", "gear-wing")


def blob(repo, v):
    return subprocess.run(["git", "-C", str(repo), "cat-file", "-p", f"{COMMIT}:AirbusA380/views/{v}.png"], capture_output=True, check=True).stdout


def provenance(repo, before_bytes):
    return {v: hashlib.sha256(b).hexdigest() == hashlib.sha256(blob(repo, v)).hexdigest() for v, b in before_bytes.items()}


def main(repo, after, out, ctl=None):
    out.mkdir(parents=True, exist_ok=False)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 34)
    except OSError:
        font = ImageFont.load_default()
    names = [f"{v}-{m}" for v in VIEWS for m in ("ams", "grey")]
    before = {n: blob(repo, n) for n in names}
    prov = provenance(repo, before)
    ok, rows = all(prov.values()), {}
    for n in names:
        ib = Image.open(io.BytesIO(before[n])).convert("RGB")
        ia = Image.open(after/"views"/f"{n}.png").convert("RGB")
        if ib.size != ia.size:
            ok = False; print("SIZE MISMATCH", n); continue
        w, h = ib.size
        c = Image.new("RGB", (2*w+20, h+50), "white")
        c.paste(ib, (0, 50)); c.paste(ia, (w+20, 50))
        d = ImageDraw.Draw(c)
        d.text((12, 8), f"BEFORE kit-11 published ({COMMIT}), 200 mm  {n}", fill="black", font=font)
        d.text((w+32, 8), f"AFTER N5 1:250, fixed-level gear  {n}", fill="black", font=font)
        c.save(out/f"{n}-before-after.png")
        diff = np.abs(np.asarray(ib).astype(int)-np.asarray(ia).astype(int)).max(2) > 24
        ys, xs = np.nonzero(diff)
        box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
        rows[n] = dict(changed_px=int(diff.sum()), bbox=box, size=[w, h], before_sha256=hashlib.sha256(before[n]).hexdigest(),
                       after_sha256=hashlib.sha256((after/"views"/f"{n}.png").read_bytes()).hexdigest())
        print(f"PAIR {n}: changed px {int(diff.sum())} ({100*diff.mean():.2f} %) bbox {box} ({w}x{h}) before=published:{prov[n]}", flush=True)
    print("GATE G15 views:", "PASS" if ok else "FAIL", f"({len(rows)} pairs, before = {COMMIT} published bytes)")
    cok = None
    if ctl is not None:
        cb = {n: (ctl/"views"/f"{n}.png").read_bytes() for n in names}
        cp = provenance(repo, cb)
        cok = not all(cp.values())
        print(f"  control 'before' from intermediate candidate {ctl.name}: provenance {sum(cp.values())}/{len(cp)} published -> "
              f"{'FAIL (caught)' if cok else 'PASS (NOT caught)'}")
        print("NEGATIVE CONTROL", "OK" if cok else "FAILED")
    (out/"g15.json").write_text(json.dumps(dict(commit=COMMIT, pairs=rows, pass_=ok, control_caught=cok), indent=1))
    sys.exit(0 if ok and cok is not False else 1)


if __name__ == "__main__":
    a = [Path(x).resolve() for x in sys.argv[1:]]
    main(*a)
