"""B5 W-SKIN: outer-wall deposits (feature 'Outer wall', every tool) of the variant vs the no-modifier slice over the WHOLE fore part.
Query samples every 0.05, references densified to 0.01 (point-to-path error <= 0.005). PASS: 0 samples > 0.02 both ways, no seam allowance.
usage: wskin.py VAR_DIR REF_DIR LABEL"""
import sys, re, json, zipfile, collections, numpy as np
from scipy.spatial import cKDTree
V, Rf, lab = sys.argv[1:4]
def read(d, step):
    raw = zipfile.ZipFile(f"{d}/fore.gcode.3mf").read("Metadata/plate_1.gcode").decode(errors="ignore")
    pts = collections.defaultdict(list); seams = {}; xy = np.zeros(2); z = 0.; role = ""
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); continue
        if not l.startswith("G1 "): continue
        v = dict(re.findall(r"([XYE])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        if role == "outer wall" and "E" in v and float(v["E"]) > 0:
            L = np.linalg.norm(n-xy)
            if L > 1e-9:
                t = np.linspace(0, 1, max(2, int(L/step)+1)); pts[z].append(xy+(n-xy)*t[:, None])
        xy = n
    return {k: np.concatenate(v) for k, v in pts.items()}
a = read(V, .05); b = read(Rf, .05); a1 = read(V, .01); b1 = read(Rf, .01)
nb = 0; nall = 0; mx = 0.; lay = []; one = 0
for z in sorted(set(a) | set(b)):
    if z not in a or z not in b: one += 1; continue
    q1 = cKDTree(b1[z]).query(a[z])[0]; q2 = cKDTree(a1[z]).query(b[z])[0]
    k = int((q1 > .02).sum()+(q2 > .02).sum()); nb += k; nall += len(q1)+len(q2); mx = max(mx, q1.max(), q2.max())
    if k: lay.append((z, k, round(float(max(q1.max(), q2.max())), 3)))
ok = nb == 0 and one == 0
line = "W-SKIN %s: outer-wall paths vs no-modifier over the whole fore part: %d of %d samples > 0.02 (= 0), max %.4f, layers differing %d, one-sided layers %d -> %s" % (lab, nb, nall, mx, len(lay), one, "PASS" if ok else "FAIL")
print(line)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK W-SKIN %s" % lab) if not ok else "NEGATIVE CONTROL BROKEN W-SKIN %s" % lab)
json.dump(dict(line=line, layers=lay), open(f"a2/wskin-{lab}.json", "w"), indent=1)
