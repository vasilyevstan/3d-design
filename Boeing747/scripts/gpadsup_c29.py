"""FINAL-I I4 P2 check: support roads inside each outboard pylon pad footprint <= run30's count (no new support).
usage: gpadsup_c29.py RUN REF_RUN"""
import json, re, sys, zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))  # roads_c26.py (from C26) lives beside this script
import roads_c26 as rd  # noqa: E402


def count(run, inject=False):
    run = Path(run)
    lay = json.loads((run / "slice/layout.json").read_text())
    geo = json.loads((run / "geometry.json").read_text())
    with zipfile.ZipFile(run / "Boeing747.gcode.3mf") as z:
        g = z.read("Metadata/plate_2.gcode").decode(); si = z.read("Metadata/slice_info.config").decode()
    names = {int(a): b for a, b in re.findall(r'identify_id="(\d+)" name="([^"]+)"', si)}
    R, feats, objs = rd.parse(g, names)
    sup = np.isin(R["feat"], [feats.index(f) for f in feats if f.startswith("Support")])
    res = {}
    for j in geo["joints"]:
        if not (j["part"].startswith("Engine_") and j["part"].endswith("_Out")):
            continue
        L = lay[j["part"]]; Rm, off = np.array(L["rot"]), np.array(L["offset"])
        b = np.stack([(R["x0"] + R["x1"]) / 2, (R["y0"] + R["y1"]) / 2, R["ztop"] - R["h"] / 2], 1)
        p = np.einsum("ni,ij->nj", b - off, Rm)                       # aircraft = R^T (bed - off)
        kx, yc, zc = j["center"]
        m = sup & (p[:, 0] >= kx - 3.8) & (p[:, 0] <= kx + 4.85) & (np.abs(p[:, 1] - yc) <= 2.30) & (np.abs(p[:, 2] - zc) <= 1.2)
        if inject:                               # control: one pad road relabelled as support
            box = ~sup & (p[:, 0] >= kx - 3.8) & (p[:, 0] <= kx + 4.85) & (np.abs(p[:, 1] - yc) <= 2.30) & (np.abs(p[:, 2] - zc) <= 1.2)
            m = m | (box & (np.cumsum(box) == 1))
        res[j["part"]] = int(m.sum())
    return res


a, r = count(sys.argv[1]), count(sys.argv[2])
ok = all(a[k] <= r[k] for k in a)
print(f"G-PAD-SUP {'PASS' if ok else 'FAIL'}: P2 support roads in the outboard pad footprint {a} vs run30 {r} (<=)")
c = count(sys.argv[1], inject=True)
okc = not all(c[k] <= r[k] for k in c)
print(f"NEGATIVE CONTROL {'OK' if okc else 'FAILED'}: G-PAD-SUP one pad road relabelled as support -> {c}")
sys.exit(0 if ok and okc else 1)
