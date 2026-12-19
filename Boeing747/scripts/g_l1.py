"""C27 D-4.1 gate G-L1: no fuselage livery on the alloy stabiliser roots or beside the APU nozzle.
usage: python g_l1.py OUT [--rings=RUN/paint_rings.json] [--control=RUN] (trimesh)
On Fuselage_{L,R} livery STLs (slots Blue black + Porcelain), box x 170-193.5, z 21.0-24.2:
  (1) max(|y| - w_fuse(x, z)) <= 0.12, w_fuse from the shell rings (OUT/paint_rings.json; the shell is linear between rings);
  (2) the stabiliser upper surface in the box (top-most upward face, |y| > w_fuse + 0.12) is 100 % Alloy;
  (3) no livery solid beside the APU nozzle: |y| > w_fuse + 0.12 at x 192-194.3 (box z; the fin above 24.3 is livery).
Control (--control): the same gate on a build with the constant 2.35 paint slab (run21) must fail."""
import json, sys
from pathlib import Path
import numpy as np
import trimesh

out = Path(sys.argv[1]).resolve()
opt = dict(a.split("=", 1) for a in sys.argv[2:] if a.startswith("--") and "=" in a)
rings = np.array(json.loads(Path(opt.get("--rings", out / "paint_rings.json")).read_text())).reshape(-1, 72, 3)
RX = rings[:, 0, 0]
LIVERY = ("Blue black", "Porcelain")


def w_fuse(x, z):
    k = int(np.clip(np.searchsorted(RX, x) - 1, 0, len(RX) - 2))
    t = np.clip((x - RX[k]) / (RX[k + 1] - RX[k]), 0, 1)
    P = rings[k] * (1 - t) + rings[k + 1] * t
    y, zz = P[:, 1], P[:, 2]
    y2, z2 = np.roll(y, -1), np.roll(zz, -1)
    c = (zz - z) * (z2 - z) <= 0
    with np.errstate(divide="ignore", invalid="ignore"):
        yi = np.where(z2 != zz, y + (y2 - y) * (z - zz) / (z2 - zz), np.maximum(abs(y), abs(y2)))
    return float(np.abs(yi[c]).max()) if c.any() else 0.


def gate(run):
    stl = Path(run) / "stl"
    meshes = {p.name: trimesh.load(p) for p in sorted(stl.glob("Fuselage_[LR]_*.stl"))}
    worst, apu, pts = -9., [], 0
    for n, m in meshes.items():
        if not n[:-4].endswith(LIVERY):
            continue
        for x in np.arange(170, 194.3 + 1e-9, .05):
            sec = trimesh.intersections.mesh_plane(m, [1, 0, 0], [x, 0, 0])
            if not len(sec):
                continue
            P = np.concatenate([sec.reshape(-1, 3), sec.mean(1)])
            for _, y, z in P:
                d = abs(y) - w_fuse(x, z)
                if x <= 193.5 and 21.0 <= z <= 24.2:
                    pts += 1
                    if d > worst:
                        worst = d
                        at = (round(x, 2), round(y, 3), round(z, 3), n)
                if 192 <= x <= 194.3 and 21.0 <= z <= 24.2 and d > .12:
                    apu.append((round(x, 2), round(y, 3), round(z, 3), round(d, 3), n))
    # (2) upward-facing top surface of the stabiliser root (all fuselage parts, by slot)
    allm = trimesh.util.concatenate(list(meshes.values()))
    slot = np.concatenate([[n[:-4].split("_", 3)[-1]] * len(m.faces) for n, m in meshes.items()])
    O, D = [], []
    for x in np.arange(170, 193.5 + 1e-9, .25):
        for y in np.r_[-np.arange(.3, 8, .1), np.arange(.3, 8, .1)]:
            O.append((x, y, 40.)), D.append((0, 0, -1.))
    loc, ri, fi = allm.ray.intersects_location(np.array(O), np.array(D), multiple_hits=True)
    top = {}
    for p, r, f in zip(loc, ri, fi):
        if 21.0 <= p[2] <= 24.2 and allm.face_normals[f][2] > .05 and abs(p[1]) > w_fuse(p[0], p[2]) + .12:
            if r not in top or p[2] > top[r][0][2]:
                top[r] = (p, slot[f])
    bad = [(round(p[0], 2), round(p[1], 2), round(p[2], 2), s) for p, s in top.values() if s != "Alloy"]
    frac = 1 - len(bad) / max(len(top), 1)
    return dict(max_dev=round(worst, 3), at=at if worst > -9 else None, samples=pts, stab_top=len(top),
                alloy_frac=round(frac, 4), not_alloy=bad[:4], apu_livery=len(apu), apu_first=apu[:2])


r = gate(out)
ok = r["max_dev"] <= .12 and r["alloy_frac"] == 1 and r["apu_livery"] == 0 and r["stab_top"] > 100
print(f"G-L1 {out.name}: livery max(|y| - w_fuse) {r['max_dev']:+.3f} at {r['at']} (<=0.12, {r['samples']} section points); "
      f"stabiliser root top {r['stab_top']} rays, alloy {100 * r['alloy_frac']:.1f}% (=100) {r['not_alloy']}; livery beside "
      f"APU {r['apu_livery']} (=0) {r['apu_first']} -> {'PASS' if ok else 'FAIL'}")
rc = 0 if ok else 1
if "--control" in opt:
    c = gate(opt["--control"])
    cf = c["max_dev"] > .12 or c["alloy_frac"] < 1 or c["apu_livery"] > 0
    print(f"G-L1 control {Path(opt['--control']).name} (constant 2.35 paint slab): max {c['max_dev']:+.3f} at {c['at']}, "
          f"alloy {100 * c['alloy_frac']:.1f}%, APU livery {c['apu_livery']} -> {'fails' if cf else 'PASSES'}")
    if cf:
        print("NEGATIVE CONTROL OK: G-L1 constant-slab paint form fails")
    else:
        rc = 1
(out / "g_l1.json").write_text(json.dumps(dict(gate=r, ok=ok), indent=1, default=str))
sys.exit(rc)
