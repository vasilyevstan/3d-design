"""C29 FINAL-K K5 G-STAND: aircraft CG from the deposited model roads of P1/P2/P4 (all extrusion inside the model objects,
flush-into-infill included; purge/prime tower, support and brim/raft excluded), mapped bed -> aircraft with the packed
layout (air = (bed - offset - raft lift) @ R; the lift is registered per object: lowest model road bottom == mesh floor).
Gate: |CG offset from the stand peg axis through STAND_PIVOT| <= 0.50; stand (P3, all model roads) <= 18 g.
Controls (must fail): run33 pivot X97.45 with the new CG; pivot displaced +-1.00 along X.
usage: python gstand_k5.py OUT"""
import hashlib, json, math, re, sys, zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))  # roads_c26.py (from C26) lives beside this script
import roads_c26 as rd  # noqa: E402

out = Path(sys.argv[1]).resolve()
geo = json.loads((out / "geometry.json").read_text())
lay = json.loads((out / "slice/layout.json").read_text())
EXCL = ("Support", "Prime tower", "Brim", "Skirt", "Custom", "Raft", "Wipe", "Purge")
DENS = 1.24e-3 * math.pi * 1.75 ** 2 / 4  # g per mm of 1.75 filament (E-weighted; arcs included via E)
kit = zipfile.ZipFile(out / "Boeing747.gcode.3mf")
cfg = kit.read("Metadata/slice_info.config").decode()
names = {int(i): n for i, n in re.findall(r'identify_id="(\d+)" name="([^"]+)"', cfg)}
fails, ctl_ok = [], []
mom, mass, per = np.zeros(3), 0.0, {}
stand_g = None
for plate in (1, 2, 3, 4):
    g = kit.read(f"Metadata/plate_{plate}.gcode")
    print(f"P{plate} G-code SHA-256 {hashlib.sha256(g).hexdigest()}")
    R, feats, objs = rd.parse(g.decode(), names)
    fm = np.array([not any(f.startswith(e) for e in EXCL) for f in feats])[R["feat"]]
    L = np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"])
    V = np.where(R["E"] > 0, R["E"], 0.0)
    pn = re.findall(r'identify_id="\d+" name="([^"]+)"', cfg.split("<plate>")[plate])
    for oi, nm in enumerate(objs):
        if nm is None and len(pn) == 1 and len(objs) == 1:
            nm = pn[0]          # single-object plate: Bambu writes no object labels
        if nm is None:
            continue
        m = fm & (R["obj"] == oi) & (V > 0)
        if not m.any():
            continue
        Ro, o = np.array(lay[nm]["rot"]), np.array(lay[nm]["offset"])
        lift = float((R["ztop"][m] - R["h"][m]).min())
        P = np.c_[(R["x0"][m] + R["x1"][m]) / 2, (R["y0"][m] + R["y1"][m]) / 2, R["ztop"][m] - R["h"][m] / 2 - lift]
        A = (P - o) @ Ro
        gm = float(V[m].sum() * DENS)
        c = (A * V[m][:, None]).sum(0) / V[m].sum()
        per[nm] = (gm, c, lift)
        print(f"  P{plate} {nm}: {gm:.2f} g, CG air ({c[0]:.3f}, {c[1]:+.3f}, {c[2]:.3f}), raft lift {lift:.3f}")
        if nm == "Stand":
            stand_g = gm
        else:
            mom += c * gm; mass += gm
cg = mom / mass
st = geo["stand"]
piv = np.array(st["pivot"], float)
th = math.radians(st["pitch_deg"])
ax = np.array([math.sin(th), 0, -math.cos(th)])          # peg axis, down (0.2588, 0, -0.9659)


def offset(p):
    d = cg - p
    return float(d[2] * ax[0] - d[0] * ax[2])       # signed perpendicular in the XZ plane (+ = CG aft of the axis)


off = offset(piv)
ok = abs(off) <= .50 and stand_g is not None and stand_g <= 18.0
print(f"G-STAND {'PASS' if ok else 'FAIL'}: aircraft {mass:.2f} g deposited, CG air ({cg[0]:.3f}, {cg[1]:+.3f}, {cg[2]:.3f}); "
      f"pivot {piv.round(3).tolist()} axis {ax.round(4).tolist()}: CG offset {off:+.3f} mm (<= 0.50); stand {stand_g:.2f} g (<= 18)")
if not ok:
    fails.append("G-STAND")
for nm, p in (("run33 pivot X97.45", np.array([97.45, 0, 5.40])), ("pivot +1.00 X", piv + [1, 0, 0]),
              ("pivot -1.00 X", piv - [1, 0, 0])):
    o2 = offset(p)
    bad = abs(o2) > .50
    ctl_ok.append(bad)
    print(f"{'NEGATIVE CONTROL OK' if bad else 'NEGATIVE CONTROL FAILED'}: G-STAND {nm} -> CG offset {o2:+.3f} mm")
print(f"G-STAND {'PASS' if not fails else 'FAIL'}; controls {sum(ctl_ok)}/{len(ctl_ok)} fail as required")
sys.exit(1 if fails or not all(ctl_ok) else 0)
