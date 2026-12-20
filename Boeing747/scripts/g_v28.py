"""G-V28 stale-view gate (C28-8 c) on a staged or published Boeing747 folder (flat layout).
Pass: every PNG listed in views/MANIFEST.json with matching image SHA; every source SHA equals the staged file; required
views present; units.png shows black tyres (slot-4 #243542 pixels >= 1.0 %). Control: the C27 units.png
(white tyres; git show 31262d2:Boeing747/C27-gear-proof/views/units.png) substituted must fail the manifest SHA and the black-tyre check. Prints NEGATIVE CONTROL OK."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
from PIL import Image

K = Path(sys.argv[1]).resolve()
c27_units = Path(sys.argv[2]).resolve()
REQ = ["cover.png", "front.png", "plan.png", "profile.png", "tail-cone.png", "gear-side.png", "before-after.png",
       "owner.png", "underside.png", "front-gear.png", "nose-gear.png", "stand.png", "units.png", "ns1c-contact-map.png"]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dark(p):
    a = np.asarray(Image.open(p).convert("RGB")).astype(int)
    return float(((a.max(-1) <= 40) & (a[..., 2] >= a[..., 0])).mean())     # Workbench-lit Blue-black tyre faces


def check(units_png):
    man = json.loads((K / "views" / "MANIFEST.json").read_text())["views"]
    pngs = sorted(p.name for p in (K / "views").glob("*.png"))
    bad = [v for v in pngs if v not in man]
    bad += [v for v, m in man.items() if sha(units_png if v == "units.png" else K / "views" / v) != m["image_sha256"]]
    bad += [f"{v}:{r}" for v, m in man.items() for r, s in m["source_sha256"].items() if sha(K / r) != s]
    bad += [f"missing {v}" for v in REQ if v not in pngs]
    d = dark(units_png)
    if d < .01:
        bad.append(f"units.png black-tyre px {d:.4f} < 0.01")
    return bad, d


bad, d = check(K / "views" / "units.png")
cbad, cd = check(c27_units)
print(f"G-V28: {len(json.loads((K/'views'/'MANIFEST.json').read_text())['views'])} views, failures {bad or 'none'}; units.png "
      f"black-tyre px {d:.4f} (>=0.01); control C27 units.png {sha(c27_units)[:12]} -> {cbad} (black px {cd:.4f})")
if bad:
    sys.exit("G-V28 FAILED")
if not cbad or not any("units.png" in b for b in cbad if "black" in b) or "units.png" not in cbad:
    sys.exit("G-V28 control passes")
print("NEGATIVE CONTROL OK: G-V28 C27 units.png fails the manifest SHA and the black-tyre check")
