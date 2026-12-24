"""W-SKIN step 2 (S3/N11-lead-fixes.md, Amendment C05-WSKIN): deposit-to-CAD fidelity against N10 in the re-route domain only.
For every W-SKIN v6 event of the candidate (events_big, the 'top >0.055' list and the (iii) chain location; clustered per layer
within 1.5 mm), the event is classified:
  A  same object (tool) and same layer loop (contiguous outer-wall run) as a ruled item's zone edge (a loop sample inside the W-SKIN v6
     item zone), and the CAD within 4 mm of the event equals N10 (vertex-to-surface both ways <= 2 ULP_f32 = 6.1e-5);
  B  within 3.0 mm (3D) of a ruled item's end (tail-line end points; T6 lines in stabilizer XY);
  none: the ORIGINAL bead-to-bead bands bind (the event keeps its W-SKIN v6 verdict).
Metric in A/B: per outer-wall sample on the event layers +-1 (same tool, in-plane distance <= 3.0 from the event = a superset of the
+-3.0 arc window), the exterior-facing envelope edge (c +- n w/2, whichever lies further outside the CAD) -> signed distance to the
slice's OWN CAD skin (union of the colour objects; positive = outward of the skin, union sdf = max of per-object inside-positive sdf).
PASS per event: cand outward max <= N10 outward max + 0.02, cand inward max <= N10 inward max + 0.02, and every cand exterior edge
|d| <= 0.30.  A chain in the domain passes only if every layer passes.
Controls (--ctl): K-BUMP / K-DENT +-0.10 x 3 layers x 2.0 at body (329, 0, 49) (P1A); K-RUNOUT -0.10 x 3 layers x 1.0, 2.0 past the T5R end
(P2); applied to the candidate's exterior edge positions (moved along the in-plane normal) before the sdf.
usage: wskin_fid.py P1A|P2 CAND.gcode.3mf:plate REF.gcode.3mf:plate CAND_WSKIN.json CAND_WSKIN.log LABEL [--ctl K]"""
import sys, re, json, math, zipfile, collections, numpy as np, trimesh
from scipy.spatial import cKDTree
PL, CG, RG, WJ, WL, LAB = sys.argv[1:7]; A = sys.argv; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
T1D = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/t1/"
N10 = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air/"
# ---- zone() and body() exactly as W-SKIN v6 (exec the definitions block of wskin6_aft.py)
src = open(T1D + "c05/wskin6_aft.py").read(); cut = src.index("def bedxy")
sys.argv = ["wskin6_aft.py", "x", "y", "z", "--plate", PL]; G = {"__name__": "wsk"}; exec(compile(src[:cut], "wskin6_aft_defs", "exec"), G); sys.argv = A
zone, body, L1, L2, SP2 = G["zone"], G["body"], G["L1"], G["L2"], G["SP2"]
FA = math.pi * 0.875 ** 2
def read(d):
    fz, kp = d.rsplit(":", 1); raw = zipfile.ZipFile(fz).read("Metadata/plate_%s.gcode" % kp).decode(errors="ignore")
    mv = collections.defaultdict(list); xy = np.zeros(2); z = 0.; role = ""; w = 0.42; tool = 0; inloop = False; loop = -1
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); inloop = False; continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); inloop = False; continue
        if l[:1] == "T" and l[1:].strip().isdigit(): tool = int(l[1:]); continue
        if not l.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
        v = dict(re.findall(r"([XYEIJ])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        ext = "E" in v and float(v["E"]) > 0 and np.linalg.norm(n - xy) > 1e-9
        if role == "outer wall" and ext:
            if not inloop: loop += 1; inloop = True
            if l.startswith(("G2", "G3")):
                c = xy + np.array([float(v.get("I", 0)), float(v.get("J", 0))]); r = np.linalg.norm(xy - c)
                a0 = math.atan2(*(xy - c)[::-1]); a1 = math.atan2(*(n - c)[::-1]); cw = l.startswith("G2")
                da = (a1 - a0) % (2 * math.pi); da = da - 2 * math.pi if cw else da
                if abs(da) < 1e-9: da = -2 * math.pi if cw else 2 * math.pi
                k = max(2, int(abs(da) * r / 0.05) + 1); ang = a0 + da * np.linspace(0, 1, k); P = c + r * np.c_[np.cos(ang), np.sin(ang)]
            else: P = np.r_[[xy], [n]]
            for p0, p1 in zip(P[:-1], P[1:]):
                d = p1 - p0; L = np.linalg.norm(d)
                if L < 1e-9: continue
                u = d / L; k = max(2, int(L / 0.05) + 1); s = np.linspace(0, 1, k)
                for q in p0 + d * s[:, None]: mv[z].append((q[0], q[1], -u[1], u[0], w, tool, loop))
        elif np.linalg.norm(n - xy) > 1e-9: inloop = False
        xy = n
    return {z: np.array(v) for z, v in mv.items()}
MC, MR = read(CG), read(RG); ZC = sorted(MC)
# ---- CAD (own skins)
if PL == "P1A":
    CADC = [trimesh.load(T1D + "run10/aft-body-%d.stl" % i) for i in (1, 2, 3, 4)]
    CADR = [trimesh.load(N10 + "a2/b11/c120/aft-body-%d.stl" % i) for i in (1, 2, 3, 4)]
    def tobody(P, z): return body(P, z)
    ENDS = [L["pts"][e] for L in L1 if "pts" in L for e in (0, -1)]
    ENDS += [list(np.array(L["centre"]) + sg * L["a"] * np.array(L["u"])) for L in L1 if L["item"] == "M5" and L["side"] == "stbd" for sg in (-1, 1)]   # M5 stbd only (port withdrawn, F1)
    ENDS = np.array(ENDS, float); ENDS_XY = np.zeros((0, 3))
else:
    CADC = {s: trimesh.load(T1D + "vis/Stabilizer-%s-3.stl" % s) for s in "LR"}
    CADR = {s: trimesh.load(N10 + "a3/blend/airframe/Stabilizer-%s-3.stl" % s) for s in "LR"}
    TD = SP2["tail_detail"]
    def tobody(P, z):
        W = np.c_[P, np.full(len(P), z)]; out = np.zeros_like(W); best = np.full(len(W), np.inf)
        for s in "LR":
            R_ = np.array(TD["Stabilizer-" + s]["R"]); t_ = np.array(TD["Stabilizer-" + s]["t"]); q = (W - t_) @ R_.T
            lo, hi = CADC[s].bounds; dd = np.linalg.norm(np.maximum(np.maximum(lo - q, q - hi), 0), axis=1); k = dd < best; out[k] = q[k]; best[k] = dd[k]
        return out
    ENDS = np.array([L["pts"][e] for L in L2 if L["item"].startswith("T5") for e in (0, -1)], float)
    ENDS_XY = np.array([L["pts"][e] for L in L2 if L["item"].startswith("T6") for e in (0, -1)], float)
def side_of(b): return "R" if b[1] > 0 else "L"
def sdf_union(meshes, Pb):   # inside-positive, union = max over the colour objects
    if PL == "P1A": ms = meshes
    else: ms = [meshes[side_of(Pb.mean(0))]]
    return np.max([_sd(m, Pb) for m in ms], axis=0)
def _crop(m, c, r):
    tc = m.triangles_center; rad = np.linalg.norm(m.triangles - tc[:, None, :], axis=2).max(1)   # triangle bounding sphere (large N10 facets)
    k = np.linalg.norm(tc - c, axis=1) <= r + rad
    return m.submesh([np.nonzero(k)[0]], append=True) if k.any() else None
def _sd(m, Pb):   # inside-positive signed distance on a local crop (closest point; sign from the closest face's normal, pseudo-normal at the face)
    c = Pb.mean(0); r = float(np.linalg.norm(Pb - c, axis=1).max()) + 2.0; sm = _crop(m, c, r)
    if sm is None: return np.full(len(Pb), -9.0)
    cp, d, tri = trimesh.proximity.closest_point(sm, Pb); sg = np.sign(np.einsum("ij,ij->i", Pb - cp, sm.face_normals[tri]))
    return -sg * d
def cad_equal(pb, r=4.0):
    if PL == "P1A": pairs = list(zip(CADC, CADR))
    else: pairs = [(CADC[side_of(pb)], CADR[side_of(pb)])]
    worst = 0.0
    for a, b in pairs:
        for x, y in ((a, b), (b, a)):
            k = np.linalg.norm(x.vertices - pb, axis=1) <= r
            ym = _crop(y, pb, r + 2.0)
            if k.any(): worst = max(worst, float(np.max(trimesh.proximity.closest_point(ym, x.vertices[k])[1])) if ym is not None else 9.0)
    return worst
# ---- events
J = json.load(open(WJ)); EV = [(e["z"], np.array(e["body"]), e["max"]) for e in J["events_big"]]
for l in open(WL):
    m = re.search(r"top >0.055: d ([\d.]+) layer z ([\d.]+) body \[([-\d., ]+)\]", l)
    if m: EV.append((float(m.group(2)), np.array([float(x) for x in m.group(3).split(",")]), float(m.group(1))))
ch = J["chain"]; CHAIN = None
if ch[0] >= 3: CHAIN = (ch[1][0], np.array(ch[1][1:3], float))
def bed_of(z, bxyz):   # events carry body coords (P1A) / bed coords (P2); return the nearest candidate sample on layer z
    S = MC[z]; Bb = tobody(S[:, :2], z); i = int(np.argmin(np.linalg.norm(Bb - bxyz, axis=1))) if PL == "P1A" else int(np.argmin(np.linalg.norm(S[:, :2] - bxyz[:2], axis=1)))
    return i
clusters = []
for z, b, d in sorted(EV, key=lambda e: (e[0], -e[2])):
    if z not in MC: continue
    for c in clusters:
        if c["z"] == z and np.linalg.norm(c["b"] - b) <= 1.5: c["max"] = max(c["max"], d); break
    else: clusters.append(dict(z=z, b=b, max=d))
if CHAIN:   # every chain layer is an event (the chain passes only if every layer passes)
    zc, xy = CHAIN; i0 = ZC.index(zc); L = int(ch[0])
    for z in ZC[max(0, i0 - L - 1): i0 + 1]:
        S = MC[z]; k = np.linalg.norm(S[:, :2] - xy, axis=1).argmin()
        if np.linalg.norm(S[k, :2] - xy) < 1.5: clusters.append(dict(z=z, b=(tobody(S[k:k+1, :2], z)[0] if PL == "P1A" else np.r_[S[k, :2], z]), max=-1, chain=True))
# ---- controls (candidate edge moves)
KC = {"K-BUMP": ("P1A", np.array([329.0, 0.0, 49.0]), +0.10, 3, 2.0), "K-DENT": ("P1A", np.array([329.0, 0.0, 49.0]), -0.10, 3, 2.0)}
if PL == "P2":
    e = np.array(L2[[L["item"] for L in L2].index("T5R")]["pts"]); u = (e[-1] - e[-2]) / np.linalg.norm(e[-1] - e[-2]); KC["K-RUNOUT"] = ("P2", e[-1] + 2.0 * u, -0.10, 3, 1.0)
INJ = {}
if CTL:
    _, tgt, off, nl, ln = KC[CTL]
    if PL == "P2":   # stabilizer body -> bed
        R_ = np.array(TD["Stabilizer-R"]["R"]); t_ = np.array(TD["Stabilizer-R"]["t"]); tb = tgt @ R_ + t_
        zl = sorted(ZC, key=lambda z: abs(z - tb[2]))[:nl]; INJ = {z: (tb[:2], off, ln) for z in zl}
        clusters.append(dict(z=zl[0], b=np.r_[tb[:2], zl[0]], max=-1, ctl=True))
    else:
        zl = sorted(ZC, key=lambda z: abs(body(MC[z][:1, :2], z)[0, 2] - tgt[2]))[:nl]; INJ = {z: (tgt, off, ln) for z in zl}
        clusters.append(dict(z=zl[0], b=tgt, max=-1, ctl=True))
def ext_edges(S, z, meshes, inj=None):
    C, N, W = S[:, :2], S[:, 2:4], S[:, 4]; E1 = C + N * (W / 2)[:, None]; E2 = C - N * (W / 2)[:, None]
    B1, B2 = tobody(E1, z), tobody(E2, z); s1, s2 = sdf_union(meshes, B1), sdf_union(meshes, B2)
    out1 = s1 < s2; E = np.where(out1[:, None], E1, E2); Nv = np.where(out1[:, None], N, -N)
    if inj is not None:
        t, off, ln = inj; Bc = tobody(C, z)
        sel = (np.linalg.norm(Bc - t, axis=1) <= ln / 2) if PL == "P1A" else (np.linalg.norm(C - t, axis=1) <= ln / 2)
        k = int(sel.sum())
        if k: E = E.copy(); E[sel] += off * Nv[sel]
        sd = sdf_union(meshes, tobody(E, z)); return -sd, k
    return -np.where(out1, s1, s2), 0
rows = []; ok_all = True
for c in clusters:
    z = c["z"]; i = bed_of(z, c["b"]); S0 = MC[z]; xy = S0[i, :2]; tool, loop = S0[i, 5], S0[i, 6]; pb = tobody(S0[i:i+1, :2], z)[0]
    lp = S0[(S0[:, 5] == tool) & (S0[:, 6] == loop)]; inz = bool(zone(body(lp[:, :2], z)).any()); ceq = cad_equal(pb)   # zone(): P1A body frame / P2 bed frame
    dA = inz and ceq <= 6.1e-5
    dB = (len(ENDS) and np.min(np.linalg.norm(ENDS - pb, axis=1)) <= 3.0) or (len(ENDS_XY) and np.min(np.linalg.norm(ENDS_XY[:, :2] - pb[:2], axis=1)) <= 3.0)
    dom = "A" if dA else ("B" if dB else "none")
    if dom == "none" and not c.get("ctl"):
        rows.append(dict(z=z, body=pb.round(2).tolist(), ev=c["max"], dom=dom, loop_in_zone=inz, cad=ceq, verdict="original bands (FAIL)")); ok_all = False; continue
    i0 = ZC.index(z); lay = ZC[max(0, i0 - 1): i0 + 2]; fo = {"C": [0.0, 0.0, 0.0], "R": [0.0, 0.0]}; nk = 0
    for zz in lay:
        for key, M, cad in (("C", MC, CADC), ("R", MR, CADR)):
            if zz not in M: continue
            S = M[zz]; S = S[(np.linalg.norm(S[:, :2] - xy, axis=1) <= 3.0)]
            if key == "C": S = S[S[:, 5] == tool]
            if not len(S): continue
            d, k = ext_edges(S, zz, cad, INJ.get(zz) if key == "C" else None); nk += k
            fo[key][0] = max(fo[key][0], float(d.max())); fo[key][1] = max(fo[key][1], float((-d).max()))
            if key == "C": fo["C"][2] = max(fo["C"][2], float(np.abs(d).max()))
    p = fo["C"][0] <= fo["R"][0] + 0.02 and fo["C"][1] <= fo["R"][1] + 0.02 and fo["C"][2] <= 0.30
    ok_all &= p
    rows.append(dict(z=z, body=pb.round(2).tolist(), ev=c["max"], dom=dom, chain=c.get("chain", False), ctl=c.get("ctl", False), loop_in_zone=inz, cad=round(ceq, 6),
                     n10_out=round(fo["R"][0], 4), n10_in=round(fo["R"][1], 4), cand_out=round(fo["C"][0], 4), cand_in=round(fo["C"][1], 4), cand_absmax=round(fo["C"][2], 4), injected=nk,
                     verdict="PASS" if p else "FAIL"))
for r in rows: print("EVENT", LAB, json.dumps(r))
txt = "W-SKIN step-2 %s (%s): %d events/clusters, domain A %d, B %d, none %d; failing %d" % (LAB, PL, len(rows), sum(r["dom"] == "A" for r in rows), sum(r["dom"] == "B" for r in rows),
      sum(r["dom"] == "none" for r in rows), sum(r["verdict"] != "PASS" for r in rows))
if CTL:
    ok_all = all(r["verdict"] == "PASS" for r in rows if r.get("ctl"))   # the control verdict is the planted cluster's own reading
    print("CONTROL %s %s -> %s" % (CTL, txt, "PASS" if ok_all else "FAIL")); print("NEGATIVE CONTROL OK" if not ok_all else "NEGATIVE CONTROL BROKEN")
else: print("GATE %s -> %s" % (txt, "PASS" if ok_all else "FAIL"))
json.dump(rows, open(T1D + "ws/r/fid-%s%s.json" % (LAB, "-" + CTL if CTL else ""), "w"), indent=1)
