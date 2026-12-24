"""G-ENGR-N11: match engr_meas components to the tail_detail line list; per-line PASS rule from N11 ruling s4.
usage: g_engr.py LABEL P1A|P2 ENGR_JSON LINES_JSON [PLATES_SPEC P2_3MF] [--expect-fail]"""
import sys, json, numpy as np, re, zipfile
lab, plate, ej, lj = sys.argv[1:5]; EXPF = "--expect-fail" in sys.argv
E = json.load(open(ej))["lines"]; L = [l for l in json.load(open(lj)) if "pts" in l]   # M5 pockets are judged by G-APU-OPEN
def xz_p1a(l): P = np.array(l["pts"]); return P[:, [0, 2]]
if plate == "P2":
    spec = json.load(open(sys.argv[5]))["tail_detail"]
    z = zipfile.ZipFile(sys.argv[6]); top = z.read("3D/3dmodel.model").decode(); om = z.read("3D/Objects/object_1.model").decode()
    names = [n for n in re.findall(r'key="name" value="([^"]*)"', z.read("Metadata/model_settings.config").decode()) if not n.startswith("P2-")]
    items = re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', top); B = {}
    for (oid, tr), (mid, body), nm in zip(items, re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', om, re.S), names):
        V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float)+np.array(tr.split(), float)[9:]; B[nm] = (V.min(0), V.max(0))
    wb = np.load(sys.argv[7]) if len(sys.argv) > 7 and not sys.argv[7].startswith("--") else None
def xz_p2(l):
    nm = "Stabilizer-L" if l["item"][2] == "L" else "Stabilizer-R"; R = np.array(spec[nm]["R"]); t = np.array(spec[nm]["t"])
    P = np.array(l["pts"], float)
    if l["item"].startswith("T6"):   # chordwise at fixed |Y|: z placeholder -> any z (the bed x,z frame does not use body z)
        P[:, 2] = 0.0
    Q = P@R+t+SHIFT[nm]
    return Q[:, [0, 2]], nm
def shift_for(nm):
    R = np.array(spec[nm]["R"]); t = np.array(spec[nm]["t"]); V = wb[nm+"-3"].reshape(-1, 3)@R+t
    lo, hi = V.min(0), V.max(0); blo, bhi = B[nm]; return ((blo+bhi)/2-(lo+hi)/2)
if plate == "P2": SHIFT = {nm: (shift_for(nm) if wb is not None and nm+"-3" in wb else np.zeros(3)) for nm in ("Stabilizer-L", "Stabilizer-R")}; print("layout shift", {k: np.round(v, 3).tolist() for k, v in SHIFT.items()})
res = []; allpass = True
for l in L:
    l.setdefault("depth_axis", 1 if plate == "P1A" else 2)
    if plate == "P1A": XZ, obj = xz_p1a(l), "P1A aft body"; side = "+y" if l["side"] == "+" else "-y"; sides = [side]
    else:
        XZ, obj = xz_p2(l); n = np.zeros(3); n[l["depth_axis"]] = 1.0 if l["side"] == "+" else -1.0
        nb = n@np.array(spec[obj]["R"]); sides = ["+y" if nb[1] > 0 else "-y"]; obj = "P2 "+obj
    llen = float(np.linalg.norm(np.diff(XZ, axis=0), axis=1).sum())
    dxz = XZ[-1]-XZ[0]; lang = np.degrees(np.arctan2(abs(dxz[0]), abs(dxz[1])))   # line angle from vertical in the measure (x, z) frame
    m = []
    if plate == "P2" and l["item"].startswith("T6"):   # T6 crosses T5 and can merge into its CAD component: read on the probe at the line itself
        m = [c for c in E if c.get("axis") == "probe" and c.get("probe") == l["item"] and c["side"] in sides]
        if m and m[0]["cad_cols_share"] < 0.5: m = []
    for c in ([] if (plate == "P2" and l["item"].startswith("T6")) else E):
        if c.get("axis") == "probe": continue
        if c["object"] != obj or c["side"] not in sides: continue
        if abs(c["angle_from_vertical_deg"]-lang) > 20: continue   # same direction only (a crossing line is not this line)
        sel = (XZ[:, 0] >= c["x"][0]-0.2) & (XZ[:, 0] <= c["x"][1]+0.2)
        if sel.sum() < 2: continue
        zz = XZ[sel, 1]
        ok = (zz >= c["z"][0]-0.5) & (zz <= c["z"][1]+0.5)
        if ok.mean() >= 0.6: m.append(c)
    cl = sum(c["length"] for c in m)
    if not m:
        r = dict(item=l["item"], side=l["side"], matched=0, coverage=0, held=0, PASS=False); res.append(r); allpass = False; continue
    w = np.array([c["length"] for c in m]); held = float((np.array([c["held"] for c in m])*w).sum()/w.sum())
    dd = float(np.median(np.repeat([c["dep_depth"]["med"] for c in m], np.maximum(1, (w*10).astype(int)))))
    cd = float(np.median(np.repeat([c["cad_depth"]["med"] for c in m], np.maximum(1, (w*10).astype(int)))))
    dw = float(np.median(np.repeat([c["dep_width"]["med"] for c in m], np.maximum(1, (w*10).astype(int)))))
    need = max(0.15, 0.6*cd)
    zt = float(np.median([np.mean(c["z"]) for c in m]))
    if l["item"] == "T1" and dd < need:   # ruling: >= 0.12 on T1 above Z 105 -> judge the part below 105 on the 0.15 rule, above on 0.12
        lo_ = [c for c in m if c["z"][1] <= 105.5]; hi_ = [c for c in m if c["z"][1] > 105.5]
        dlo = min([c["dep_depth"]["med"] for c in lo_], default=1); dhi = min([c["dep_depth"]["med"] for c in hi_], default=1)
        if dlo >= need and dhi >= 0.12: need = dd
    ok = held >= 0.90 and dd >= need and dw >= 0.30 and cl >= 0.5*llen
    r = dict(item=l["item"], side=l["side"], matched=len(m), cov=round(cl/max(llen, 1e-9), 2), held=round(held, 3), cad_d=round(cd, 3), dep_d=round(dd, 3), need=round(need, 3), dep_w=round(dw, 3), PASS=ok)
    res.append(r); allpass &= ok
for r in res: print("LINE", lab, r)
verdict = "PASS" if allpass else "FAIL"
tag = "CONTROL" if EXPF else "GATE"
print("%s G-ENGR-N11 %s %s: %d lines, %d pass -> %s" % (tag, plate, lab, len(res), sum(r["PASS"] for r in res), verdict))
if EXPF: print("NEGATIVE CONTROL OK" if not allpass else "NEGATIVE CONTROL BROKEN")
