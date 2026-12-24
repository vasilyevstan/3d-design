"""B4 perimeter diff (query 0.05 / reference 0.01), geometric: per layer and class, deposits sampled every 0.05 mm over body X 6-100; two-sided nearest distance to the other slice's
same-class deposits. Classes: WALL (outer/inner/overhang wall), OUTER (outer wall only = visible surface), SKIN (top/bottom surface, bridge, internal solid,
floating vertical shell, gap infill). Pass: OUTER and WALL max <= 0.02 and length equal within 0.5 % per class; SKIN reported.
usage: perim_geo.py A B LABEL [--ctl]  (control: outer wall of B at layer z~30 moved +0.05 in bed X)"""
import sys, re, json, zipfile, collections, numpy as np
from scipy.spatial import cKDTree
A_, B_, lab = sys.argv[1:4]; CTL = "--ctl" in sys.argv
CL = {"outer wall": "OUTER", "inner wall": "WALL", "overhang wall": "WALL", "top surface": "SKIN", "bottom surface": "SKIN", "bridge": "SKIN",
      "internal solid infill": "SKIN", "floating vertical shell": "SKIN", "gap infill": "SKIN"}
def read(d, pert=False, step=0.05):
    sp = json.load(open(f"{d}/a0-spec.json"))["place"]["fore"]; RB = np.array(sp["bed_rot_body_to_bed"]); off = np.array(sp["bed_offset"])
    raw = zipfile.ZipFile(f"{d}/fore.gcode.3mf").read("Metadata/plate_1.gcode").decode(errors="ignore")
    pts = collections.defaultdict(list); xy = np.zeros(2); z = 0.; role = ""
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); continue
        if not l.startswith(("G1 ", "G0 ")): continue
        v = dict(re.findall(r"([XYE])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        c = CL.get(role)
        if c and "E" in v and float(v["E"]) > 0:
            L = np.linalg.norm(n-xy)
            if L > 1e-9:
                t = np.linspace(0, 1, max(2, int(L/step)+1)); s = xy+(n-xy)*t[:, None]
                if pert and c == "OUTER" and abs(z-30.0) < 0.15: s = s+[0.05, 0]
                bx = (np.c_[s, np.full(len(s), z)]-off)@RB.T
                k = (bx[:, 0] >= 6) & (bx[:, 0] <= 100)
                if k.any():
                    pts[(z, c)].append(s[k])
                    if c == "OUTER": pts[(z, "WALL")].append(s[k])
        xy = n
    return {k: np.concatenate(v) for k, v in pts.items()}
a = read(A_); b = read(B_, CTL); a1 = read(A_, step=0.01); b1 = read(B_, CTL, step=0.01)   # queries at 0.05, references densified to 0.01 (point-to-path error <= 0.005)
res = {}
for c in ("OUTER", "WALL", "SKIN"):
    mx = 0.; nlay = 0; worst = None; la = lb = 0; miss = 0; nbad = 0; nall = 0
    for z in sorted({k[0] for k in list(a)+list(b) if k[1] == c}):
        pa = a.get((z, c)); pb = b.get((z, c))
        if pa is None or pb is None: miss += 1; worst = worst or z; mx = max(mx, 9.99); continue
        la += len(pa); lb += len(pb)
        q1 = cKDTree(b1[(z, c)]).query(pa)[0]; q2 = cKDTree(a1[(z, c)]).query(pb)[0]; d = max(q1.max(), q2.max()); nbad += int((q1 > .02).sum()+(q2 > .02).sum()); nall += len(q1)+len(q2)
        if d > mx: mx, worst = d, z
        nlay += 1
    res[c] = dict(max=float(mx), worst_z=worst, layers=nlay, layers_one_sided=miss, len_ratio=la/max(lb, 1), frac_over_002=nbad/max(nall, 1), n_over_002=nbad)
ok = all(res[c]["max"] <= 0.02 and abs(res[c]["len_ratio"]-1) <= 0.005 for c in ("OUTER", "WALL"))
line = "PERIM-GEO %s: X 6-100 two-sided path distance  OUTER >0.02: %d samples (%.4f %%)  WALL >0.02: %d (%.4f %%)  OUTER max %.4f (z %s, len %.4f)  WALL max %.4f (z %s, len %.4f)  [SKIN max %.3f z %s, len %.4f, one-sided layers %d, reported]  (OUTER/WALL <= 0.02, len +-0.5 %%) -> %s" % (
    lab, res["OUTER"]["n_over_002"], 100*res["OUTER"]["frac_over_002"], res["WALL"]["n_over_002"], 100*res["WALL"]["frac_over_002"], res["OUTER"]["max"], res["OUTER"]["worst_z"], res["OUTER"]["len_ratio"], res["WALL"]["max"], res["WALL"]["worst_z"], res["WALL"]["len_ratio"],
    res["SKIN"]["max"], res["SKIN"]["worst_z"], res["SKIN"]["len_ratio"], res["SKIN"]["layers_one_sided"], "PASS" if ok else "FAIL")
print(line)
if CTL: print("NEGATIVE CONTROL OK PERIM-GEO %s" % lab if not ok else "NEGATIVE CONTROL BROKEN PERIM-GEO %s" % lab)
json.dump(dict(line=line, res=res), open(f"a2/perim-geo-{lab}.json", "w"), indent=1)
