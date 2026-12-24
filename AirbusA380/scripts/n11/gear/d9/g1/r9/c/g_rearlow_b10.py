"""r9 (B14 s1.2 / s1.3): G-STOP v2 summary and G-REARLOW on the deposited gear, with the B14 controls.
G-STOP v2: deposited hang seat (G-STOP of ROUND/gates.log, gravity at the stand pitch) at body 4.0 +-1.0 on all four.
  Controls (must fail): r8/f pads (r8/f deposited seats); +0.30 stock on the new pad (the CTL lines of ROUND/gates.log).
G-REARLOW: deposited tyres of each bogie (every layer outline of the charcoal/alloy halves, print -> body by parts.json 'table'),
  rotated about the pin by the deposited hang seat, then the body pitched nose-up by the stand pitch (15.0 nominal; b10 S-AXIS
  not in yet). theta_w = world pitch of the front-to-rear axle line from the lowest deposited points of the front and rear tyres:
  sin(theta_w) = -(drop) / L, L = front-to-rear axle-centre distance (charcoal STL axle stations, re-measured).
  PASS: theta_w in [-12.0, -9.0] on WR, WL, BR, BL (rear-tyre drop in [L sin 9, L sin 12]).
  Controls (each must fail): K1 r8/f at 15; K2 r8/f at 10 (b9 stand); K3 the +6.5 edge pad (round k3pad) at 15.
usage: g_rearlow_r9.py ROUND --r8f DIR --k3 DIR [--pitch 15.0] [--json OUT]   exit 0 = all gates pass and all controls fail"""
import sys, json, pickle, math, re, argparse
from pathlib import Path
import numpy as np, shapely as sh, trimesh

ap = argparse.ArgumentParser(); ap.add_argument("round"); ap.add_argument("--r8f", required=True); ap.add_argument("--k3", required=True)
ap.add_argument("--pitch", type=float, default=15.0); ap.add_argument("--json", default=None)
A = ap.parse_args()
PIN = {"W": 169.975, "B": 186.355}; PZ = 3.50; RULED = 4.0; TOL = 1.0; LO, HI = -12.0, -9.0
LINES, BAD, OUTJ = [], [], {}


def log(s): LINES.append(s); print(s, flush=True)


def gate(n, ok, m): log("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", m)); (None if ok else BAD.append(n))


def control(n, failed, m): log("CONTROL %s: %s -> %s" % (n, m, "NEGATIVE CONTROL OK (fails as required)" if failed else "CONTROL BROKEN (passes)")); (None if failed else BAD.append("ctl " + n))


def seats(gd):
    S = {}
    for l in (Path(gd) / "gates.log").read_text().splitlines():
        if l.startswith("GATE G-STOP ") and "hang seat" in l:
            gh = l.split()[2]; S[gh] = dict(seat=float(l.split("hang seat ")[1].split()[0]), line=l)
            m = re.search(r"contact arm ([\d.]+)", l); S[gh]["arm"] = float(m.group(1)) if m else None
            m = re.search(r"sector (\S+) hang ([\d.]+)\.\.([\d.]+)", l); S[gh]["sector"] = (m.group(1), float(m.group(2)), float(m.group(3))) if m else None
    assert len(S) == 4, (gd, S)
    return S


def tyres(gd):
    gd = Path(gd); J = json.loads((gd / "parts.json").read_text()); P = {r["name"]: r for r in J["parts"]}
    D = pickle.loads((gd / "deposits.pkl").read_bytes()); LAY = {}
    for d in D.values(): LAY.update(d["layers"])
    out = {}
    for gh in ("WR", "WL", "BR", "BL"):
        ax = {}
        for half in ("A", "B"):
            n = "%s-bogie-%s" % (gh, half); M = np.asarray(P[n]["maps"]["table"], float); pts = []
            for (z, h), g in LAY[n].items():
                if g.is_empty: continue
                q = sh.get_coordinates(sh.segmentize(g.boundary, 0.05))
                for zz in (z, z - h): pts.append(np.c_[q, np.full(len(q), zz)])
            p = np.vstack(pts) @ M[:3, :3].T + M[:3, 3]
            comps = sorted(trimesh.load(gd / "stl/body" / ("%s__table__charcoal.stl" % n)).split(only_watertight=False), key=lambda m: m.bounds[0][0])
            cx = np.array([c.bounds.mean(0)[0] for c in comps]); cz = np.array([c.bounds.mean(0)[2] for c in comps])
            k = np.argmin(np.abs(p[:, 0][:, None] - cx[None]), 1)
            near = np.hypot(p[:, 0] - cx[k], p[:, 2] - cz[k]) <= 3.9
            for i in range(len(cx)):
                q = p[(k == i) & near]; q = q[q[:, 2] < cz[i] - 2.0]
                ax.setdefault(round(float(cx[i]), 1), []).append(dict(pts=q, x=float(cx[i]), z=float(cz[i])))
        st = sorted(ax)
        out[gh] = dict(front=ax[st[0]], rear=ax[st[-1]], n_axles=len(st),
                       L=float(np.hypot(np.mean([t["x"] for t in ax[st[-1]]]) - np.mean([t["x"] for t in ax[st[0]]]),
                                        np.mean([t["z"] for t in ax[st[-1]]]) - np.mean([t["z"] for t in ax[st[0]]]))))
    return out


def rot(p, xc, zc, a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a); dx, dz = p[:, 0] - xc, p[:, 2] - zc
    q = p.copy(); q[:, 0] = xc + dx * c - dz * s; q[:, 2] = zc + dx * s + dz * c; return q


def rearlow(TY, S, pitch):
    """per bogie: theta_w (deg, rear-low negative), rear-tyre drop (front bottom - rear bottom, world), L"""
    res = {}
    for gh in ("WR", "WL", "BR", "BL"):
        t = TY[gh]; a = S[gh]["seat"]; xp = PIN[gh[0]]
        low = {}
        for k in ("front", "rear"):
            zs = []
            for ty in t[k]:
                q = rot(rot(ty["pts"], xp, PZ, a), 0.0, 0.0, -pitch); zs.append(q[:, 2].min())
            low[k] = float(np.mean(zs))
        drop = low["front"] - low["rear"]; th = -math.degrees(math.asin(max(-1.0, min(1.0, drop / t["L"]))))
        res[gh] = dict(theta_w=th, drop=drop, L=t["L"], seat=a, analytic=a - pitch, n_axles=t["n_axles"])
    return res


def fmt(r, gh):
    d = r[gh]; L = d["L"]
    return "theta_w %+.2f deg (seat %.2f body - pitch -> %+.2f analytic), rear-tyre drop %.3f (L %.3f from the axle centres, %d axles: band %.3f..%.3f = L sin 9..12)" % (
        d["theta_w"], d["seat"], d["analytic"], d["drop"], L, d["n_axles"], L * math.sin(math.radians(9)), L * math.sin(math.radians(12)))


ok_rl = lambda d: LO <= d["theta_w"] <= HI
RD = Path(A.round).resolve(); S9 = seats(RD); SF = seats(A.r8f); SK = seats(A.k3)
log("# B14 s4 re-read: G-STOP v2 / G-REARLOW on %s at the b10 deposited S-AXIS world pitch %.2f (air/b10/gates/gates-sock.json:20 pitch_world 14.880000000000003 = socket seat 9.88 + 5.0; hang seats re-run with G1_PITCH=%.2f; K1/K3 control seats as on file, placed at %.2f)" % (RD, A.pitch, A.pitch, A.pitch))
# ---------------------------------------------------------------- G-STOP v2
for gh in ("WR", "WL", "BR", "BL"):
    s = S9[gh]
    gate("G-STOP v2 %s" % gh, abs(s["seat"] - RULED) <= TOL, "deposited hang seat %.2f deg body (4.0 +-1.0), world %+.2f at b10 pitch %.2f; contact arm %.2f; sector %s hang %.2f..%.2f" % (
        s["seat"], s["seat"] - A.pitch, A.pitch, s["arm"], *s["sector"]))
control("G-STOP v2 r8/f pads", all(abs(SF[g]["seat"] - RULED) > TOL for g in SF),
        "r8/f deposited seats %s deg body vs 4.0 +-1.0" % ", ".join("%s %.2f" % (g, SF[g]["seat"]) for g in ("WR", "WL", "BR", "BL")))
ctl30 = [l for l in (RD / "gates.log").read_text().splitlines() if l.startswith("CONTROL G-STOP") and "+0.30 stock" in l]
for l in ctl30:
    m = re.match(r"CONTROL G-STOP (\S+) \+0\.30 stock.*? hang ([\d., -]+) deg", l); hs = [float(x) for x in m.group(2).split(",")]
    control("G-STOP v2 %s +0.30 stock on the new pad" % m.group(1), all(abs(h - RULED) > TOL for h in hs),
            "hang %.2f..%.2f deg body over the sector (from %s/gates.log)" % (min(hs), max(hs), RD.name))
if len(ctl30) < 2: BAD.append("ctl +0.30 lines missing"); log("CONTROL G-STOP v2 +0.30 stock: lines missing -> CONTROL BROKEN")
# ---------------------------------------------------------------- G-REARLOW
T9 = tyres(RD); R9 = rearlow(T9, S9, A.pitch); OUTJ["round"] = R9
for gh in ("WR", "WL", "BR", "BL"):
    gate("G-REARLOW %s" % gh, ok_rl(R9[gh]), fmt(R9, gh) + " (pass -12.0..-9.0)")
TF = tyres(A.r8f)
for tag, pitch, nm in (("K1 old stop: r8/f on the b10 %.2f deg stand" % A.pitch, A.pitch, "K1"), ("K2 front-low: r8/f on the b9 10 deg stand", 10.0, "K2")):
    RF = rearlow(TF, SF, pitch); OUTJ[nm] = RF
    for gh in ("WR", "WL", "BR", "BL"):
        control("G-REARLOW %s %s" % (nm, gh), not ok_rl(RF[gh]), "%s: %s" % (tag, fmt(RF, gh)))
TK = tyres(A.k3); RK = rearlow(TK, SK, A.pitch); OUTJ["K3"] = RK
for gh in ("WR", "WL", "BR", "BL"):
    control("G-REARLOW K3 %s" % gh, not ok_rl(RK[gh]), "K3 edge: pad for body +6.5 (%s) on the b10 %.2f deg stand: %s" % (Path(A.k3).name, A.pitch, fmt(RK, gh)))
log("G-STOP v2 / G-REARLOW %s: %d failure(s) %s" % (RD.name, len(BAD), BAD))
if A.json:
    Path(A.json).write_text(json.dumps(dict(pitch=A.pitch, seats={k: v["seat"] for k, v in S9.items()}, results=OUTJ, lines=LINES, bad=BAD), indent=1))
sys.exit(1 if BAD else 0)
