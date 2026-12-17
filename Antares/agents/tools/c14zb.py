"""c14 z-buffer gates (C14-2-BAND, C14-3-END, the fog witness) and the mesh checks from c14dump.py's json.
  python3 c14zb.py <dump.pkl> <dump.json> [out.json]
First-hit object per pixel: the lead's r18/c14/lead/zbuf.py rasteriser, photo-side window U 300-700, V 1280-1460; the fog
witness runs the same rasteriser at the photo-front camera."""
import sys, json, pickle, numpy as np
TOOLS = '/Users/stanvasilyev/projects/pet/3d_design-antares/Antares/agents'
sys.path.insert(0, TOOLS + '/tools'); import compare as C
FIN = 1.02002
def cam(n): return json.load(open(TOOLS + '/ref/cameras/%s.json' % n))
def zbuf(D, cm, U0, U1, V0, V1, names=None):
    W, H = U1 - U0, V1 - V0; Z = np.full((H, W), np.inf); ID = np.full((H, W), -1); keys = list(D)
    for k, nm in enumerate(keys):
        if names and nm not in names: continue
        V, T = D[nm]
        if len(T) == 0: continue
        uv, dep = C.project(cm, V); uv = uv - [U0, V0]
        for t in T:
            p = uv[t]; d = dep[t]
            a, b = np.floor(p.min(0)).astype(int), np.ceil(p.max(0)).astype(int)
            if b[0] < 0 or b[1] < 0 or a[0] >= W or a[1] >= H: continue
            a = np.maximum(a, 0); b = np.minimum(b, [W - 1, H - 1])
            xs, ys = np.meshgrid(np.arange(a[0], b[0] + 1) + .5, np.arange(a[1], b[1] + 1) + .5)
            (x0, y0), (x1, y1), (x2, y2) = p; den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-12: continue
            l0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / den; l1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / den; l2 = 1 - l0 - l1
            m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            if not m.any(): continue
            dz = l0 * d[0] + l1 * d[1] + l2 * d[2]
            yy = (ys[m] - .5).astype(int); xx = (xs[m] - .5).astype(int); dd = dz[m]
            sub = Z[yy, xx] > dd; Z[yy[sub], xx[sub]] = dd[sub]; ID[yy[sub], xx[sub]] = k
    return ID, keys
def runs(col, keys, v0):
    r, prev = [], None
    for v, i in enumerate(col):
        if i != prev: r.append((v + v0, keys[i] if i >= 0 else '-')); prev = i
    return r
D = pickle.load(open(sys.argv[1], 'rb')); J = json.load(open(sys.argv[2])); res = {}
# --- photo-side: C14-2-BAND and C14-3-END
U0, U1, V0, V1 = 300, 700, 1280, 1460
ID, keys = zbuf(D, cam('photo-side'), U0, U1, V0, V1)
LB, LIP = keys.index("Front lower bumper") if "Front lower bumper" in keys else -9, keys.index("Front spoiler lip") if "Front spoiler lip" in keys else -9
band = {}
for u, tt, tb in ((430, 1386, 1426), (460, 1390, 1430), (490, 1394, 1434)):
    c = ID[:, u - U0]; R = runs(c, keys, V0)
    tr = next((v for v in range(1, len(c)) if c[v] == LIP and c[v - 1] == LB), None)
    lv = [v for v in range(len(c)) if c[v] == LIP]
    bot = (max(lv) + 1 + V0) if lv else None
    band[u] = {"runs": R, "transition": tr + V0 if tr is not None else None, "target": tt, "bottom": bot, "bottom_target": tb}
okT = all(b["transition"] is not None and abs(b["transition"] - b["target"]) <= 5 for b in band.values())
okB = all(b["bottom"] is not None and abs(b["bottom"] - b["bottom_target"]) <= 6 for b in band.values())
lipv = J["lip_visible_y0"][0]; okF = 1.6 <= lipv <= 2.3
res["C14-2-BAND"] = {"cols": band, "transition_ok": okT, "bottom_ok": okB, "lip_visible_y0": J["lip_visible_y0"], "front_ok": okF, "PASS": okT and okB and okF}
print("C14-2-BAND transition", [(u, b["transition"], b["target"]) for u, b in band.items()], "PASS" if okT else "FAIL")
print("C14-2-BAND lip bottom", [(u, b["bottom"], b["bottom_target"]) for u, b in band.items()], "PASS" if okB else "FAIL")
print("C14-2-BAND lip visible height at y 0 (finished)", J["lip_visible_y0"], "in [1.6, 2.3]", "PASS" if okF else "FAIL")
print("C14-2-BAND", "PASS" if res["C14-2-BAND"]["PASS"] else "FAIL")
for u, b in band.items(): print("  zbuf column u%d:" % u, b["runs"])
end = {}
for v in range(1370, 1426, 5):
    row = ID[v - V0]; us = [u + U0 for u in range(len(row)) if row[u] in (LB, LIP)]
    end[v] = max(us) if us else None
okE = all(e is not None and abs(e - 550) <= 6 for e in end.values())
res["C14-3-END"] = {"rows": end, "PASS": okE}
print("C14-3-END max u of {lower bumper, lip} per row", end, "550 +- 6, no missing row:", "PASS" if okE else "FAIL")
for v in (1370, 1400, 1425):
    row = ID[v - V0]; print("  zbuf row v%d:" % v, runs(row, keys, U0)[-6:])
# --- fog/intake set
sp = J["spans_design_z_fin_x"]
fr = [sp[n] for n in ("L fog lamp frame", "R fog lamp frame") if n in sp]
okW = len(fr) == 2 and all(7.40 - 1e-3 <= f[0] and f[1] <= 9.55 + 1e-3 for f in fr)
lb = sp.get("Front lower bumper", [None])[0]
# photo-front witness: fog-lamp centre minus rubbing-strip centre, in photo px, at the photo's columns, converted to mm
PH = {1920: (1606.0, 1767.0), 1980: (1598.0, 1764.0), 2040: (1593.0, 1757.0)}   # photo-front: strip bright band and lamp lens centres (luminance read, raw photo)
cf = cam('photo-front'); FU0, FU1, FV0, FV1 = 1850, 2110, 1480, 1860
IDf, kf = zbuf(D, cf, FU0, FU1, FV0, FV1)
fog = {}
for u, (ps, pl) in PH.items():
    c = IDf[:, u - FU0]
    sv = [v + FV0 for v in range(len(c)) if c[v] >= 0 and "rubbing strip" in kf[c[v]]]
    lv = [v + FV0 for v in range(len(c)) if c[v] >= 0 and kf[c[v]].endswith("fog lamp")]
    fog[u] = {"strip": (min(sv), max(sv)) if sv else None, "lamp": (min(lv), max(lv)) if lv else None, "runs": runs(c, kf, FV0)}
    if lv: fog[u]["abs_px"] = (min(lv) + max(lv) + 1) / 2 - pl   # c14 dispute ruling: absolute datum (lamp centre vs the photo's), + = model low
    if sv and lv: fog[u]["d_model_px"] = (min(lv) + max(lv) + 1) / 2 - (min(sv) + max(sv) + 1) / 2; fog[u]["d_photo_px"] = pl - ps
fl = [n for n in D if n.endswith("fog lamp")]
cands = []
for n in fl:
    Vn = D[n][0]; c0 = Vn.mean(0); uv, _ = C.project(cf, np.array([c0, c0 + [0, 0, 1.0]])); cands.append((n, uv))
seen = [(n, uv) for n, uv in cands if FU0 <= uv[0][0] <= FU1]
pxmm = abs(seen[0][1][1][1] - seen[0][1][0][1]) if seen else None
for u in fog:
    if "d_model_px" in fog[u]: fog[u]["err_mm"] = (fog[u]["d_model_px"] - fog[u]["d_photo_px"]) / pxmm
    if "abs_px" in fog[u]: fog[u]["abs_mm"] = fog[u]["abs_px"] / pxmm
errs = [fog[u].get("err_mm") for u in fog]
okR = all(e is not None and abs(e) <= .4 for e in errs)   # relative to the strip: reported only (the strip carries the frozen 0.90 OPEN offset)
aerr = {u: fog[u]["abs_mm"] for u in fog if "abs_mm" in fog[u]}
okP = len(aerr) >= 2 and all(abs(e) <= .4 for e in aerr.values())   # gate: absolute, at every column where the lamp is seen
print("FOG photo-front witness ABSOLUTE (lamp centre - photo lamp centre), mm", {u: round(e, 3) for u, e in aerr.items()}, "+-0.4:", "PASS" if okP else "FAIL")
res["FOG"] = {"frame_spans_design": fr, "dam_bottom_design": lb, "window_ok": okW, "photo_front": fog, "px_per_mm": pxmm, "lamp_seen": [n for n, _ in seen], "witness_ok": okP, "PASS": okW and okP, "facing": J["facing"], "spans": sp}
print("FOG frame z-span design", fr, "inside [7.40, 9.55]:", "PASS" if okW else "FAIL", "; dam bottom design", lb)
print("FOG photo-front witness (lamp centre - strip centre), px/mm %.2f" % (pxmm or 0), {u: (f.get("d_model_px"), f.get("d_photo_px"), None if f.get("err_mm") is None else round(f["err_mm"], 3)) for u, f in fog.items()}, "+-0.4 mm (relative, reported only):", "PASS" if okR else "FAIL")
print("FOG facing (insert x - dam x)", {n: f["insert_minus_dam"] for n, f in J["facing"].items()})
print("FOG", "PASS" if res["FOG"]["PASS"] else "FAIL")
if len(sys.argv) > 3: json.dump(res, open(sys.argv[3], 'w'), indent=1, default=str)
