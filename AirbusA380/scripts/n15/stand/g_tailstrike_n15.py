#!/usr/bin/env python3
"""N15 G-TAILSTRIKE (A2 G-STAND-SET: the unchanged stand's gates rerun with N15 gear; >= +2.00, N12 +2.377).
Port of the N12 reader (n12/gear/.../publish/blend_read_n12.py synthetic path + fin/ts-test repose): delta = min z_world(external
airframe at body X >= the rearmost main-tread vertex X in that state, the aft set clipped at the cut plane: vertices aft of it plus
every edge crossing) - min z_world(main tread). World = body pitched nose-up about Y (g2_common.b2w), so delta is translation
invariant. Main tread = every '*-bogie-*__*__charcoal' mesh of the gear dir; external airframe = the N12 kit-row body STLs except
gear (bogie, leg, N-wheel, N-doors), stand and spar pins (N15 changes the airframe only inside the nose box and m1..m3, all
forward of X 130, so the aft set is N12's). States: every pitch 9.700..10.250 step 0.005 plus --pitch extras x bogie hang
dh -0.5 / 0 / +0.5 about the pin (dh 0 = the gear dir's hung meshes; dh +-0.5 = the table meshes rotated to the fitted hang
+- 0.5 about the N15 pin, N15_PIV_Z / N15_SHIFT from the gear dir's n15shift.json).
Checks: --calib (N12 kit gear) must reproduce the N12 reader (10.250 dh 0 +2.529, dh -0.5 +2.432; <= 0.01); +10 mm world Z
shift invariance (<= 0.001). Control (must FAIL, this reader): the gear dir at the N11 pose pitch 14.88. The N11 scene as saved
is read by the N12 blend reader (separate Blender run, n11-blend-read.json) and checked here: -5.47 +- 0.05 and < +2.00.
usage: g_tailstrike_n15.py GEARDIR --log F [--calib] [--n11-json J] [--dep-gap 0.0556]"""
import os, sys, json, argparse
from pathlib import Path
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("gear"); ap.add_argument("--log", required=True); ap.add_argument("--calib", action="store_true")
ap.add_argument("--n11-json"); ap.add_argument("--label", default="N15"); ap.add_argument("--pitch", action="append", type=float, default=[])
ap.add_argument("--calib-blend", help="N12 blend-read JSON (blend-read-n12.json): with --calib, pose each hand's table tread at the blend-measured "
                "body hang about its Kabsch pivot (xp, zp), as the N12 reader did (the kit-row __hang__ meshes are the 4.0 deg stop pose, not the blend pose)")
ap.add_argument("--dep-gap", type=float, default=0.0556, help="N12 measured |final blend - deposit replay| at the worst state (fin/ts-test)")
A = ap.parse_args()
GD = Path(A.gear)
SJ = GD / "n15shift.json"
if SJ.exists() and not A.calib:
    e = json.loads(SJ.read_text())["env"]; os.environ["N15_PIV_Z"] = str(e["N15_PIV_Z"]); os.environ["N15_SHIFT"] = json.dumps(e["N15_SHIFT"])
sys.path.insert(0, str(Path(__file__).resolve().parent))
import g2_common as GC  # noqa: E402
import trimesh  # noqa: E402

KIT12 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear/kitrows/kit-n12")
MIN = 2.00
LOG = open(A.log, "w")


def say(s):
    print(s); LOG.write(s + "\n"); LOG.flush()


def load(p):
    return trimesh.load(p, force="mesh", process=False)


# ---------------------------------------------------------------- airframe (body frame, N12 kit rows)
GEAR_TAGS = ("bogie", "leg", "N-wheel", "N-doors")
air = []
for p in sorted(KIT12.glob("*.stl")):
    n = p.stem
    if any(t in n for t in GEAR_TAGS) or n.startswith("stand") or "spar" in n.lower(): continue
    m = load(p); air.append((n, np.asarray(m.vertices, float), np.asarray(m.edges_unique, int)))
say("INFO airframe: %d exterior objects from %s: %s" % (len(air), KIT12, ", ".join(a[0] for a in air)))

# ---------------------------------------------------------------- tread (bogie charcoal) table + hang, per bogie half
body = GD / "stl/body" if (GD / "stl/body").exists() else GD
TR = {}
for p in sorted(body.glob("*-bogie-*__table__charcoal.stl")):
    nm = p.stem.split("__")[0]
    hp = Path(str(p).replace("__table__", "__hang__"))
    TR[nm] = (np.asarray(load(p).vertices, float), np.asarray(load(hp).vertices, float))
assert len(TR) == 8, sorted(TR)


def fit_hang(nm, tb, hv):
    xpin = GC.W_PIN if nm[0] == "W" else GC.B_PIN; sub = slice(None, None, max(1, len(tb) // 3000))
    rms = lambda al: float(np.sqrt(((GC.bogie_rot(tb[sub], xpin, al) - hv[sub]) ** 2).sum(1).mean()))
    a0 = min(np.arange(-40, 40.001, 0.5), key=rms)
    return min((rms(al), al) for al in np.arange(a0 - 0.6, a0 + 0.6001, 0.01))[::-1]


AH = {nm: fit_hang(nm, *TR[nm]) for nm in TR}
say("INFO gear %s (PIV_Z %.3f, shift %s): hang fitted table->hang (deg, rms mm): %s" % (
    GD, GC.PIV_Z, json.dumps(GC.N15_SHIFT), json.dumps({k: [round(v[0], 2), round(v[1], 4)] for k, v in AH.items()})))


CB = json.loads(Path(A.calib_blend).read_text())["stand"]["hands"] if (A.calib and A.calib_blend) else None
if CB is not None:
    say("INFO calibration pose from %s: per hand body hang (deg) about pivot (xp, zp): %s (N12 roty(-(hang+dh)) == bogie_rot(+(hang+dh)))" % (
        A.calib_blend, json.dumps({g: [round(CB[g]["body_hang"], 4), round(CB[g]["xp"], 4), round(CB[g]["zp"], 4)] for g in sorted(CB)})))


def rot_about(v, xp, zp, a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); out = v.copy(); dx, dz = v[:, 0] - xp, v[:, 2] - zp
    out[:, 0] = xp + dx * c - dz * s; out[:, 2] = zp + dx * s + dz * c
    return out


def tread(dh):
    if CB is not None:
        return np.vstack([rot_about(TR[nm][0], CB[nm[:2]]["xp"], CB[nm[:2]]["zp"], CB[nm[:2]]["body_hang"] + dh) for nm in TR])
    if dh == 0.0: return np.vstack([TR[nm][1] for nm in TR])
    return np.vstack([GC.bogie_rot(TR[nm][0], GC.W_PIN if nm[0] == "W" else GC.B_PIN, AH[nm][0] + dh) for nm in TR])


def delta(th, tb, zshift=0.0):
    tw = GC.b2w(tb, 0.0, th); g = float(tw[:, 2].min()) + zshift
    xcut = float(tb[:, 0].max())
    best = (1e9, None, None)
    for n, V, E in air:
        Vw = GC.b2w(V, 0.0, th); Vw[:, 2] += zshift
        m = V[:, 0] >= xcut
        if m.any():
            i = int(np.argmin(np.where(m, Vw[:, 2], 1e9)))
            if Vw[i, 2] < best[0]: best = (float(Vw[i, 2]), n, V[i])
        xa, xb = V[E[:, 0], 0], V[E[:, 1], 0]
        cr = (xa - xcut) * (xb - xcut) < 0
        if cr.any():
            t = ((xcut - xa[cr]) / (xb[cr] - xa[cr]))[:, None]
            P = V[E[cr, 0]] + t * (V[E[cr, 1]] - V[E[cr, 0]])
            Pw = GC.b2w(P, 0.0, th); Pw[:, 2] += zshift
            i = int(np.argmin(Pw[:, 2]))
            if Pw[i, 2] < best[0]: best = (float(Pw[i, 2]), n, P[i])
    return dict(delta=best[0] - g, witness=best[1], body=[round(float(v), 3) for v in best[2]], xcut=xcut)


pitches = sorted(set([round(9.70 + 0.005 * k, 3) for k in range(111)] + [round(p, 3) for p in A.pitch]))
TB = {dh: tread(dh) for dh in (-0.5, 0.0, 0.5)}
rows = []
for dh in (-0.5, 0.0, 0.5):
    rr = [(th,) + (delta(th, TB[dh]),) for th in pitches]
    lo = min(rr, key=lambda r: r[1]["delta"])
    say("REPOSE %s dh %+.1f: %d states, min %+.5f at pitch %.3f [%s at body %s] cut X %.4f; band ends 9.700 %+.5f, 10.250 %+.5f" % (
        A.label, dh, len(rr), lo[1]["delta"], lo[0], lo[1]["witness"], lo[1]["body"], lo[1]["xcut"], rr[0][1]["delta"], rr[-1][1]["delta"]))
    rows += [(th, dh, d) for th, d in rr]
lo = min(rows, key=lambda r: r[2]["delta"])
inv = max(abs(delta(th, TB[dh], 10.0)["delta"] - d["delta"]) for th, dh, d in rows[::37])
okI = inv <= 0.001
say("CHECK G-TAILSTRIKE %s +10 mm world Z shift invariance: max change %.2e over %d states (<= 0.001) -> %s" % (A.label, inv, len(rows[::37]), "PASS" if okI else "FAIL"))
if A.calib:
    d0 = [r[2]["delta"] for r in rows if abs(r[0] - 10.25) < 1e-6 and r[1] == 0.0][0]
    dm = [r[2]["delta"] for r in rows if abs(r[0] - 10.25) < 1e-6 and r[1] == -0.5][0]
    ok = abs(d0 - 2.52937) <= 0.01 and abs(dm - 2.43220) <= 0.01
    say("CHECK G-TAILSTRIKE calibration (N12 kit gear, this reader) at 10.250: dh 0 %+.5f vs N12 final-blend repose +2.52937 (diff %+.5f); dh -0.5 %+.5f vs +2.43220 (diff %+.5f); <= 0.01 -> %s" % (
        d0, d0 - 2.52937, dm, dm - 2.43220, "PASS" if ok else "FAIL"))
    sys.exit(0)
est = lo[2]["delta"] - A.dep_gap
ok = lo[2]["delta"] >= MIN and est >= MIN and okI
say("GATE G-TAILSTRIKE[%s] %s: unchanged stand, gear %s: %d pitches 9.700..10.250 x dh -0.5/0/+0.5 = %d states: min %+.5f at pitch %.3f dh %+.1f [%s at body %s, cut X %.4f] (>= +2.00; N12 +2.377); "
    "deposit-airframe equivalent (aft airframe roads = N12; N12 measured blend - deposit gap %.4f at the worst state) %+.5f (>= +2.00)" % (
        A.label, "PASS" if ok else "FAIL", GD.name, len(pitches), len(rows), lo[2]["delta"], lo[0], lo[1], lo[2]["witness"], lo[2]["body"], lo[2]["xcut"], A.dep_gap, est))
c = min((delta(14.88, TB[dh]) for dh in (-0.5, 0.0, 0.5)), key=lambda d: d["delta"])
cmax = max(delta(14.88, TB[dh])["delta"] for dh in (-0.5, 0.0, 0.5))
say("CONTROL G-TAILSTRIKE-P14.88 %s: this gear at the N11 pose pitch 14.88, dh -0.5/0/+0.5: max %+.5f, min %+.5f [%s] -> %s" % (
    A.label, cmax, c["delta"], c["witness"], "FAIL (as required) NEGATIVE CONTROL OK" if cmax < MIN else "PASSES -> CONTROL BROKEN"))
if A.n11_json:
    J = json.loads(Path(A.n11_json).read_text()); d = J["stand"]["tail"]["delta"]
    okA = abs(d - (-5.47)) <= 0.05 and d < MIN
    say("CONTROL G-TAILSTRIKE-N11 actual N11 scene as saved (%s, pitch %.2f; N12 blend reader rerun): delta %+.3f (expect -5.47 +- 0.05) -> %s" % (
        J["blend"], J["stand"]["pitch"], d, "FAIL (as required) NEGATIVE CONTROL OK" if okA else "BAD -> CONTROL BROKEN"))
