"""G-NLG-TRAJ (final challenger item 2; B13 G-NLG-BRACE(e), B13a, B14a 8.5 deg socket-axis stroke).
One continuous registered trajectory of the COMPLETE production N-leg (every deposited slab of the N-leg read from the
PACKED kit plate 5 = G1W, all tools, all roles except aux/tower) moved rigidly against ALL packed P1F (kit plate 1)
deposits (walls, key, land, roof, bay) inside the leg's swept window, along the 8.5 deg socket axis
(withdrawal = -X sin8.5, -Z cos8.5; insertion is the same path reversed).
Registration: N-leg print->body by parts.json maps.fixed (pure translation); P1F bed->body by a0-spec place.fore.
Stroke: t = 0 (seated) .. STROKE = (male top - 19.875)/cos8.5 + 0.10 (tenon tip below the land underside = entry pose),
step 0.02 plus both endpoint poses exactly. Each male slab [z-h, z] is intersected with every host slab it overlaps
axially (overlap > 1e-5); capsule stock = bead-width buffers.
  GATE G-NLG-TRAJ: max collision area over the whole stroke == 0 (<= 1e-6 mm^2 numerical) -> PASS, else FAIL with witness.
  CONTROLS (trajectory-sensitive, must reproduce the challenger's packed-stock witnesses on the b15F kit; reader
  restricted to the challenger's scope: male body Z > 13.3, host box X 24..31 Y -4..4, host Z 13.30..24.31):
    K-TRAJ-8p5 : t = 4.32 at 8.5 deg -> 1.29962 mm^2 at (26.06754, 0.02714, 19.89245), male slab top 24.165, host 19.9952
    K-TRAJ-0   : t = 4.32 at 0 deg   -> 0.13154 mm^2 at (28.01195, 0.00625, 13.63521), male slab top 18.045
    reproduced = area within 1 % and witness within 0.02 mm; a reproduced witness is a COLLISION (FAIL) by construction.
  INFO: the 0 deg (vertical) full stroke on the complete leg, for reference (the ruled path is 8.5 deg).
usage: nlg_traj.py KIT.gcode.3mf FORE_SPEC(a0-spec.json) GEAR_PARTS(parts.json) [--controls-only] [--json OUT]"""
import sys, json, math, zipfile, hashlib, time
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path
import numpy as np, shapely as sh
from shapely import affinity as af
sys.path.insert(0, str(Path(__file__).parent))
from dep_read import moves, is_aux, capsule

A = [x for x in sys.argv[1:] if not x.startswith("--")]
KIT, SPEC, PARTS = Path(A[0]), Path(A[1]), Path(A[2])
OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
CTL_ONLY = "--controls-only" in sys.argv
LAND, STEP, EPS = 19.875, 0.02, 1e-6
t0 = time.time()
zf = zipfile.ZipFile(KIT)
raw5 = zf.read("Metadata/plate_5.gcode"); raw1 = zf.read("Metadata/plate_1.gcode")
sha5, sha1 = hashlib.sha256(raw5).hexdigest(), hashlib.sha256(raw1).hexdigest()
part = next(x for x in json.loads(PARTS.read_text())["parts"] if x["name"] == "N-leg")
pb = np.asarray(part["bbox"])[:, :2]
tx, ty, tz = np.asarray(part["maps"]["fixed"])[:3, 3]
pl = json.loads(SPEC.read_text())["place"]["fore"]
R, T = np.asarray(pl["bed_rot_body_to_bed"]), np.asarray(pl["bed_offset"])

# ---- male: the complete N-leg, every slab of packed plate 5 (centroid inside the part bbox +-0.30, as the gear reader)
ML = defaultdict(list); nmv = 0
for i, obj, z, h, role, tool, w, e, pts in moves(raw5):
    if is_aux(role) or b"tower" in role.lower(): continue
    d = np.linalg.norm(np.diff(pts, axis=0), axis=1); q = (d @ ((pts[1:] + pts[:-1]) / 2)) / d.sum()
    if np.all(q >= pb[0] - .30) and np.all(q <= pb[1] + .30):
        ML[round(z + tz, 5), h].append(capsule(pts + [tx, ty], w)); nmv += 1
MALE = sorted((z, h, sh.union_all(g)) for (z, h), g in ML.items())
MALE = [(z, h, g, g.bounds) for z, h, g in MALE]
mtop = max(z for z, h, g, b in MALE); mbot = min(z - h for z, h, g, b in MALE)
STROKE = (mtop - LAND) / math.cos(math.radians(8.5)) + 0.10
mb = np.array([b for *_, b in MALE]); mxy = (mb[:, 0].min(), mb[:, 1].min(), mb[:, 2].max(), mb[:, 3].max())
print("MALE N-leg packed plate 5 sha %s: %d moves, %d slabs, body Z %.4f..%.4f, XY %s; seated slab top %.4f; STROKE %.4f" % (
    sha5[:12], nmv, len(MALE), mbot, mtop, np.round(mxy, 3).tolist(), mtop, STROKE), flush=True)

# ---- host: every packed P1F deposit (all roles except aux/tower) inside the swept window
sx = STROKE * math.sin(math.radians(8.5))
WIN = (mxy[0] - sx - 1.0, mxy[1] - 1.0, mxy[2] + 1.0, mxy[3] + 1.0); ZW = (mbot - STROKE - 0.5, mtop + 1.0)
HL = defaultdict(list); HC = defaultdict(list); nh = 0
CB = sh.box(24., -4., 31., 4.)
for i, obj, z, h, role, tool, w, e, pts in moves(raw1):
    zz = round(z - T[2], 5)
    if zz < ZW[0] or zz - h > ZW[1] or is_aux(role) or b"tower" in role.lower(): continue
    P = (pts - T[:2]) @ R[:2, :2].T
    lo, hi = P.min(0), P.max(0)
    if hi[0] < WIN[0] or lo[0] > WIN[2] or hi[1] < WIN[1] or lo[1] > WIN[3]: continue
    c = sh.LineString(P).buffer(w / 2, quad_segs=24); HL[zz, h].append(c); nh += 1
    if 13.30 <= zz <= 24.31 and not (np.any(hi < [23.5, -4.5]) or np.any(lo > [31.5, 4.5])): HC[zz, h].append(c.intersection(CB))
HOST = sorted((z, h, sh.union_all(g)) for (z, h), g in HL.items()); HOST = [(z, h, g, g.bounds) for z, h, g in HOST]
HCTL = sorted((z, h, sh.union_all(g)) for (z, h), g in HC.items()); HCTL = [(z, h, g, g.bounds) for z, h, g in HCTL]
print("HOST P1F packed plate 1 sha %s: %d capsules, %d slabs in window X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f (%.0f s)" % (
    sha1[:12], nh, len(HOST), WIN[0], WIN[2], WIN[1], WIN[3], ZW[0], ZW[1], time.time() - t0), flush=True)


def pose(t, deg, male, host, zmin=None):
    """all axially overlapping slab-pair intersections at withdrawal t along deg; returns the worst pair dict."""
    s, c = math.sin(math.radians(deg)), math.cos(math.radians(deg)); dx, dz = -t * s, -t * c
    htop = [x[0] for x in host]; hmax = max(x[1] for x in host); best = dict(area=0.0); n = 0
    for mz, mh, g, b in male:
        if zmin is not None and mz <= zmin: continue
        z1, z0 = mz + dz, mz - mh + dz
        j = bisect_left(htop, z0 + 1e-5)
        moved = None
        while j < len(host) and host[j][0] - hmax < z1:
            hz, hh, hg, hb = host[j]; j += 1
            ov = min(z1, hz) - max(z0, hz - hh)
            if ov <= 1e-5: continue
            if b[2] + dx < hb[0] or b[0] + dx > hb[2] or b[3] < hb[1] or b[1] > hb[3]: continue
            if moved is None: moved = af.translate(g, dx, 0.)
            v = moved.intersection(hg)
            if v.area > EPS: n += 1
            if v.area > best["area"]:
                p = v.representative_point()
                try: dep = 2 * sh.maximum_inscribed_circle(v, 1e-4).length
                except Exception: dep = float("nan")
                best = dict(area=float(v.area), t=float(t), deg=deg, at=[round(p.x, 5), round(p.y, 5), round(min(z1, hz), 5)],
                            male_top_seated=mz, host_top=hz, host_h=hh, dz=float(ov), depth_xy=float(dep))
    best["pairs"] = n
    return best


res = {}
# ---- controls: reproduce the challenger's witnesses at t = 4.32 in the challenger's scope
REF = {8.5: (1.29962, (26.06754, 0.02714, 19.89245), 24.165), 0.0: (0.13154, (28.01195, 0.00625, 13.63521), 18.045)}
for deg, (ar, wt, mt) in REF.items():
    b = pose(4.32, deg, MALE, HCTL, zmin=13.3)
    rep = b["area"] > 0 and abs(b["area"] - ar) <= 0.01 * ar and np.linalg.norm(np.subtract(b["at"], wt)) <= 0.02
    print("CONTROL K-TRAJ-%s: t 4.32 along %.1f deg, challenger scope: area %.5f mm^2 at %s male seated top %.4f host top %.4f dz %.4f xy-depth %.4f "
          "(challenger %.5f at %s, male %.3f) -> %s" % (("8p5" if deg else "0"), deg, b["area"], b.get("at"), b.get("male_top_seated", 0),
          b.get("host_top", 0), b.get("dz", 0), b.get("depth_xy", 0), ar, wt, mt,
          "REPRODUCED, collision -> gate FAIL (NEGATIVE CONTROL OK)" if rep else "NOT REPRODUCED (CONTROL BROKEN)"), flush=True)
    res["ctl_%s" % deg] = dict(b, reproduced=bool(rep))
if not CTL_ONLY:
    TS = list(np.round(np.arange(0, STROKE - 1e-9, STEP), 5)) + [STROKE]
    for deg in (8.5, 0.0):
        worst = dict(area=0.0); hits = []; ends = {}
        for t in TS:
            b = pose(t, deg, MALE, HOST)
            if b["area"] > EPS: hits.append((round(t, 3), round(b["area"], 5)))
            if b["area"] > worst["area"]: worst = b
            if t in (0.0, STROKE): ends[t] = b["area"]
        ok = worst["area"] <= EPS
        tag = "GATE G-NLG-TRAJ" if deg == 8.5 else "INFO G-NLG-TRAJ-0deg"
        print("%s %s: complete packed N-leg (plate 5 %s) vs all packed P1F (plate 1 %s) along %.1f deg, %d poses t 0..%.4f step %.2f + endpoints; "
              "endpoint areas seated %.5f / entry %.5f; colliding poses %d (t %s..%s); worst %.5f mm^2 at t %s witness %s male seated top %s host top %s dz %s xy-depth %s" % (
              tag, "PASS" if ok else "FAIL", sha5[:12], sha1[:12], deg, len(TS), STROKE, STEP, ends.get(0.0, 0), ends.get(STROKE, 0), len(hits),
              hits[0][0] if hits else "-", hits[-1][0] if hits else "-", worst["area"], worst.get("t"), worst.get("at"),
              worst.get("male_top_seated"), worst.get("host_top"), round(worst.get("dz", 0), 4), round(worst.get("depth_xy", 0), 4)), flush=True)
        res["traj_%s" % deg] = dict(worst, ok=ok, poses=len(TS), hits=hits, ends={str(k): v for k, v in ends.items()})
res.update(kit=str(KIT), plate5=sha5, plate1=sha1, stroke=STROKE, seconds=round(time.time() - t0))
if OUT: Path(OUT).write_text(json.dumps(res, indent=1, default=float))
print("NLG-TRAJ-DONE %.0f s" % (time.time() - t0))
