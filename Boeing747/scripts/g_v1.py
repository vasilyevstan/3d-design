"""G-V1 (D-4.2): stale-view gate on a staged C27 release.
usage: python g_v1.py RELEASE [--control-units=PNG]
Pass when, for C27/views and C27-gear-proof/views:
  - every PNG is listed in views/MANIFEST.json and its SHA-256 equals the manifest's image_sha256;
  - every manifest source_sha256 equals the SHA-256 of that staged release file (the build/3MF it was rendered from);
  - the required views exist (units, gear-side, plan, tail-cone, cover, before-after);
  - units.png has 0 dark-slot tyre pixels (|rgb - #243542|inf <= 12; gear/tyres must be Porcelain white as printed).
Control: the control units.png (old dark-tyre render, d167d7dd...) substituted into a copy of the views must fail both
the manifest-SHA check and the dark-pixel check. Prints NEGATIVE CONTROL OK.
"""
import hashlib, json, sys, shutil, tempfile
from pathlib import Path
import numpy as np
from PIL import Image

rel = Path(sys.argv[1]).resolve()
opt = dict(a.split("=", 1) for a in sys.argv[2:] if a.startswith("--") and "=" in a)
root = rel / "Boeing747"
REQ = ["units.png", "gear-side.png", "plan.png", "tail-cone.png", "cover.png", "before-after.png"]
DARK = np.array([0x24, 0x35, 0x42])
TOL = 12


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dark_frac(p):
    a = np.asarray(Image.open(p).convert("RGB")).astype(int)
    n = int((np.abs(a - DARK).max(-1) <= TOL).sum())
    return n, 100.0 * n / (a.shape[0] * a.shape[1])


def check(views, base, req):
    errs = []
    man = json.loads((views / "MANIFEST.json").read_text())["views"]
    for png in sorted(views.glob("*.png")):
        m = man.get(png.name)
        if m is None:
            errs.append(f"{png.name} not in manifest")
            continue
        if sha(png) != m["image_sha256"]:
            errs.append(f"{png.name} image sha {sha(png)[:8]} != manifest {m['image_sha256'][:8]}")
        for r, s in m["source_sha256"].items():
            f = base / r
            if not f.exists() or sha(f) != s:
                errs.append(f"{png.name} source {r} sha mismatch / missing")
    for r in req:
        if not (views / r).exists():
            errs.append(f"required view {r} missing")
    n, fr = dark_frac(views / "units.png")
    if n:
        errs.append(f"units.png dark-slot pixels {n} ({fr:.3f}%)")
    return errs, n, fr


ok = True
for views, base, req in [(root / "C27" / "views", root, REQ), (root / "C27-gear-proof" / "views", root / "C27-gear-proof",
                                                              ["units.png", "gauge-seated.png", "proof-plate.png"])]:
    errs, n, fr = check(views, base, req)
    nv = len(list(views.glob("*.png")))
    print(f"G-V1 {views.relative_to(rel)}: {nv} views in manifest with release-SHA sources; units.png dark-slot pixels "
          f"{n} ({fr:.3f}%, =0) -> {'PASS' if not errs else 'FAIL ' + '; '.join(errs)}")
    ok &= not errs

ctl = Path(opt.get("--control-units", rel.parent / "ctl" / "units-d167d7dd.png"))
with tempfile.TemporaryDirectory() as td:
    cv = Path(td) / "views"
    shutil.copytree(root / "C27" / "views", cv)
    shutil.copy2(ctl, cv / "units.png")
    errs, n, fr = check(cv, root, REQ)
    sha_fail = any("units.png image sha" in e for e in errs)
    pix_fail = n > 0
    print(f"G-V1 control {ctl.name} ({sha(ctl)[:8]}): manifest sha check {'fails' if sha_fail else 'PASSES'}, "
          f"dark-slot pixels {n} ({fr:.3f}%) {'fails' if pix_fail else 'PASSES'}")
    if sha_fail and pix_fail:
        print("NEGATIVE CONTROL OK: G-V1 stale dark-tyre units.png fails both checks")
    else:
        ok = False
        print("G-V1 CONTROL DID NOT FAIL")
print("G-V1 PASS" if ok else "G-V1 FAILED")
sys.exit(0 if ok else 1)
