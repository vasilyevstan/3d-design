"""G-INSTALL (B14h §2 gate 1; replaces g_insert_reg for the N-leg).
The COMPLETE packed deposited P5 N-leg (every slab, both colours, brace; moves whose length-weighted centroid lies in the
N-leg print bbox +-0.30, aux/tower excluded) moves rigidly on ONE straight path at DEG (8.5 = ruled socket axis; withdrawal
dx = -t sin, dz = -t cos) from the seated assembly pose (t = 0, parts.json maps.fixed) to fully clear (the moved leg's top
slab below the min Z of ALL packed P1F stock = no leg capsule inside P1F's stock bbox), step <= 0.02, Z continuous (no layer
snapping). Every axially overlapping (overlap > 1e-5) male/host slab pair is tested against ALL packed P1F stock (every
role except aux/tower: walls, key, roof, land, bay, brace notch, infill) clipped to the swept window (window >= 1 mm beyond
every moved male bbox, so the clip never creates a gap < 1 mm).
  PASS = 0 intersecting pairs (area > 1e-6 mm^2) AND min lateral gap >= 0.02 at every step (gap = XY distance between the
  moved male slab and the host slab, over pairs whose bboxes are within 0.5).
Options: --male ARCH:PLATE --parts PARTS.json --host ARCH:PLATE --spec A0SPEC.json --deg D --male-shear DEG (K3: male slabs
above body Z 19.935 re-sheared from 8.5 deg to DEG: dx = (tan DEG - tan 8.5)(zmid - 19.935)) --tmax T (seated-pose-only
runs use --tmax 0) --tag NAME --json OUT --witness t,x,y,z,area (reproduce a known collision at that pose, 1 % / 0.02 mm)"""
import sys, json, math, zipfile, hashlib, time
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path
import numpy as np, shapely as sh
from shapely import affinity as af
sys.path.insert(0, str(Path(__file__).parent))
from dep_read import moves, is_aux, capsule

def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
MA, MP = arg("--male").rsplit(":", 1); HA, HP = arg("--host").rsplit(":", 1)
PARTS, SPEC = Path(arg("--parts")), Path(arg("--spec")); DEG = float(arg("--deg", "8.5"))
SHEAR = arg("--male-shear"); TMAX = arg("--tmax"); TAG = arg("--tag", "G-INSTALL"); OUT = arg("--json"); WIT = arg("--witness")
STEP, EPS, GAPMIN, ZL = 0.02, 1e-6, 0.02, 19.935
t0 = time.time()
rawm = zipfile.ZipFile(MA).read("Metadata/plate_%s.gcode" % MP); rawh = zipfile.ZipFile(HA).read("Metadata/plate_%s.gcode" % HP)
shm, shh = hashlib.sha256(rawm).hexdigest(), hashlib.sha256(rawh).hexdigest()
part = next(x for x in json.loads(PARTS.read_text())["parts"] if x["name"] == "N-leg")
pb = np.asarray(part["bbox"])[:, :2]; tx, ty, tz = np.asarray(part["maps"]["fixed"])[:3, 3]
pl = json.loads(SPEC.read_text())["place"]["fore"]; R, T = np.asarray(pl["bed_rot_body_to_bed"]), np.asarray(pl["bed_offset"])
ML = defaultdict(list); nm = 0; tools = set()
for i, obj, z, h, role, tool, w, e, pts in moves(rawm):
    if is_aux(role) or b"tower" in role.lower(): continue
    d = np.linalg.norm(np.diff(pts, axis=0), axis=1); q = (d @ ((pts[1:] + pts[:-1]) / 2)) / d.sum()
    if np.all(q >= pb[0] - .30) and np.all(q <= pb[1] + .30):
        ML[round(z + tz, 5), h].append(capsule(pts + [tx, ty], w)); nm += 1; tools.add(tool)
MALE = []
for (z, h), g in sorted(ML.items()):
    g = sh.union_all(g)
    if SHEAR is not None and z - h / 2 > ZL:
        g = af.translate(g, (math.tan(math.radians(float(SHEAR))) - math.tan(math.radians(8.5))) * (z - h / 2 - ZL), 0)
    MALE.append((z, h, g, g.bounds))
mtop = max(m[0] for m in MALE); mbot = min(m[0] - m[1] for m in MALE)
mb = np.array([m[3] for m in MALE])
# host: pass 1 = global P1F stock min Z (fully-clear criterion); window from the stroke
HC = []; hzmin = 1e9
for i, obj, z, h, role, tool, w, e, pts in moves(rawh):
    if is_aux(role) or b"tower" in role.lower(): continue
    zz = z - T[2]; hzmin = min(hzmin, zz - h)
    HC.append((round(zz, 5), h, w, (pts - T[:2]) @ R[:2, :2].T))
s8, c8 = math.sin(math.radians(DEG)), math.cos(math.radians(DEG))
STROKE = (mtop - hzmin) / c8 + 0.10 if TMAX is None else float(TMAX)
sx = STROKE * s8
WIN = (mb[:, 0].min() - sx - 1.5, mb[:, 1].min() - 1.5, mb[:, 2].max() + 1.5, mb[:, 3].max() + 1.5)
WB = sh.box(*WIN); HL = defaultdict(list); nh = 0
for zz, h, w, P in HC:
    if zz - h > mtop + 1.0: continue
    lo, hi = P.min(0), P.max(0)
    if hi[0] < WIN[0] or lo[0] > WIN[2] or hi[1] < WIN[1] or lo[1] > WIN[3]: continue
    HL[zz, h].append(sh.LineString(P).buffer(w / 2, quad_segs=24)); nh += 1
del HC
HOST = []
for (z, h), g in sorted(HL.items()):
    g = sh.union_all(g).intersection(WB)
    if not g.is_empty: sh.prepare(g); HOST.append((z, h, g, g.bounds))
htop = [x[0] for x in HOST]; hmax = max(x[1] for x in HOST)
print("%s INPUT male %s:%s sha %s N-leg %d moves %d slabs tools %s body Z %.4f..%.4f%s | host %s:%s sha %s %d capsules %d slabs, P1F stock min Z %.4f | "
      "deg %.2f stroke %.4f (fully clear: leg top %.4f below %.4f) | window X %.2f..%.2f Y %.2f..%.2f (%.0f s)" % (
      TAG, Path(MA).name, MP, shm[:12], nm, len(MALE), sorted(tools), mbot, mtop, (" SHEARED to %s deg above Z %.3f" % (SHEAR, ZL)) if SHEAR else "",
      Path(HA).name, HP, shh[:12], nh, len(HOST), hzmin, DEG, STROKE, mtop - STROKE * c8, hzmin, WIN[0], WIN[2], WIN[1], WIN[3], time.time() - t0), flush=True)
assert len(MALE) > 100 and len(HOST) > 20 and len(tools) >= 2, ("incomplete input", len(MALE), len(HOST), tools)


def pose(t):
    dx, dz = -t * s8, -t * c8; worst = dict(area=0.0); gap = dict(gap=9.0); n = 0
    for mz, mh, g, b in MALE:
        z1, z0 = mz + dz, mz - mh + dz
        j = bisect_left(htop, z0 + 1e-5); mv = None
        while j < len(HOST) and HOST[j][0] - hmax < z1:
            hz, hh, hg, hb = HOST[j]; j += 1
            ov = min(z1, hz) - max(z0, hz - hh)
            if ov <= 1e-5: continue
            if b[2] + dx < hb[0] - .5 or b[0] + dx > hb[2] + .5 or b[3] < hb[1] - .5 or b[1] > hb[3] + .5: continue
            if mv is None: mv = af.translate(g, dx, 0.)
            if sh.intersects(hg, mv):
                v = mv.intersection(hg); a = v.area
                if a > EPS:
                    n += 1
                    if a > worst["area"]:
                        p = v.representative_point()
                        worst = dict(area=float(a), at=[round(p.x, 5), round(p.y, 5), round(min(z1, hz), 5)], male_top=mz, host_top=hz, dz=round(ov, 5))
                    continue
            d = sh.distance(hg, mv)
            if d < gap["gap"]:
                a_, b_ = sh.shortest_line(mv, hg).coords
                gap = dict(gap=float(d), male_xy=[round(a_[0], 5), round(a_[1], 5)], host_xy=[round(b_[0], 5), round(b_[1], 5)],
                           z=round(min(z1, hz), 5), male_top=mz, host_top=hz)
    return n, worst, gap


res = dict(tag=TAG, male=MA, male_plate=MP, male_sha=shm, host=HA, host_plate=HP, host_sha=shh, deg=DEG, shear=SHEAR, stroke=STROKE)
if WIT:
    tw, *wv = [float(v) for v in WIT.split(",")]
    n, w, g = pose(tw)
    # reproduction: the stated witness point lies inside a colliding pair at that pose (area of that pair reported)
    p = sh.Point(wv[0], wv[1]); hit = None
    dx, dz = -tw * s8, -tw * c8
    for mz, mh, gg, b in MALE:
        z1, z0 = mz + dz, mz - mh + dz
        if not (z0 - 1e-6 <= wv[2] <= z1 + 1e-6): continue
        for hz, hh, hg, hb in HOST:
            if not (hz - hh - 1e-6 <= wv[2] <= hz + 1e-6) or min(z1, hz) - max(z0, hz - hh) <= 1e-5: continue
            v = af.translate(gg, dx, 0).intersection(hg)
            if v.area > EPS and v.buffer(1e-4).contains(p) and (hit is None or v.area > hit[0]): hit = (float(v.area), mz, hz)
    print("%s WITNESS t %.4f: stated (%.5f, %.5f, %.5f) %.5f mm^2 -> %s; pose: %d intersecting pairs, worst %.5f at %s" % (
        TAG, tw, *wv[:3], wv[3], ("INSIDE a colliding pair area %.5f (male top %.4f, host top %.4f) REPRODUCED" % hit) if hit else "NOT inside any colliding pair",
        n, w["area"], w.get("at")), flush=True)
    res["witness"] = dict(t=tw, stated=wv, hit=hit, pairs=n, worst=w)
TS = sorted(set(list(np.round(np.arange(0, STROKE - 1e-9, STEP), 6)) + [0.0, STROKE]))
tot = 0; bad_steps = []; W = dict(area=0.0); G = dict(gap=9.0); ends = {}
for t in TS:
    n, w, g = pose(t); tot += n
    if n or g["gap"] < GAPMIN: bad_steps.append(round(t, 3))
    if (n or g["gap"] < GAPMIN) and "--verbose" in sys.argv: print("STEP t %.3f pairs %d worst %.5f at %s mtop %s htop %s | gap %.5f male %s z %s" % (t, n, w["area"], w.get("at"), w.get("male_top"), w.get("host_top"), g["gap"], g.get("male_xy"), g.get("z")), flush=True)
    if w["area"] > W["area"]: W = dict(w, t=round(t, 4))
    if g["gap"] < G["gap"]: G = dict(g, t=round(t, 4))
    if t in (0.0, STROKE): ends[t] = dict(pairs=n, area=w["area"], gap=round(g["gap"], 5), gap_at=g.get("male_xy"), z=g.get("z"))
ok = tot == 0 and G["gap"] >= GAPMIN
print("GATE %s %s: complete packed N-leg vs all packed P1F stock on one straight %.2f deg path, %d poses t 0..%.4f step %.2f; intersecting pairs %d "
      "over %d steps (t %s..%s); worst %.5f mm^2 at t %s %s (male top %s host top %s dz %s); min lateral gap %.5f (>= %.2f) at t %s male %s host %s z %s; "
      "endpoints: seated %s | fully clear %s" % (
      TAG, "PASS" if ok else "FAIL", DEG, len(TS), STROKE, STEP, tot, len(bad_steps), bad_steps[0] if bad_steps else "-", bad_steps[-1] if bad_steps else "-",
      W["area"], W.get("t"), W.get("at"), W.get("male_top"), W.get("host_top"), W.get("dz"), G["gap"], GAPMIN, G.get("t"), G.get("male_xy"), G.get("host_xy"),
      G.get("z"), ends.get(0.0), ends.get(STROKE)), flush=True)
res.update(ok=ok, pairs=tot, bad_steps=len(bad_steps), worst=W, min_gap=G, ends={str(k): v for k, v in ends.items()}, poses=len(TS), seconds=round(time.time() - t0))
if OUT: Path(OUT).write_text(json.dumps(res, indent=1, default=float))
print("%s DONE %.0f s" % (TAG, time.time() - t0))
sys.exit(0 if ok else 1)
