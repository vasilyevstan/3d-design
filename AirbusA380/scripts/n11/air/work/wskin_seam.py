"""B5 W-SKIN seam analysis: for each outer-wall sample > 0.02 (both directions), path distance to its loop's start/end (seam) in its own file,
and whether that is <= 0.80; also body-frame position of the differing samples and of the two seams.  usage: wskin_seam.py VAR REF LABEL"""
import sys, re, json, zipfile, collections, numpy as np
from scipy.spatial import cKDTree
V, Rf, lab = sys.argv[1:4]
def read(d, step):
    sp = json.load(open(f"{d}/a0-spec.json"))["place"]["fore"]; RB = np.array(sp["bed_rot_body_to_bed"]); off = np.array(sp["bed_offset"])
    raw = zipfile.ZipFile(f"{d}/fore.gcode.3mf").read("Metadata/plate_1.gcode").decode(errors="ignore")
    P = collections.defaultdict(list); S = collections.defaultdict(list); xy = np.zeros(2); z = 0.; role = ""; loop = None
    def close():
        nonlocal loop
        if loop and len(loop[0]):
            pts = np.concatenate(loop[0]); s = np.concatenate(loop[1]); Ltot = s.max()
            P[loop[2]].append(pts); S[loop[2]].append(np.minimum(s, Ltot-s))
        loop = None
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): close(); z = round(float(l.split(":")[1]), 3); continue
        if l.startswith("; FEATURE:"): close(); role = l.split(":", 1)[1].strip().lower(); continue
        if not l.startswith(("G1 ", "G0 ", "G2", "G3")): continue
        v = dict(re.findall(r"([XYE])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        ext = "E" in v and float(v["E"]) > 0 and np.linalg.norm(n-xy) > 1e-9
        if role == "outer wall" and ext:
            if loop is None: loop = [[], [], z, 0.]
            L = np.linalg.norm(n-xy); t = np.linspace(0, 1, max(2, int(L/step)+1))
            loop[0].append(xy+(n-xy)*t[:, None]); loop[1].append(loop[3]+L*t); loop[3] += L
        elif np.linalg.norm(n-xy) > 1e-9 and loop is not None: close()   # travel ends the loop
        xy = n
    close()
    return {k: (np.concatenate(P[k]), np.concatenate(S[k])) for k in P}, RB, off
(a, RB, off), (b, _, _) = read(V, .05), read(Rf, .05); a1, _, _ = read(V, .01); b1, _, _ = read(Rf, .01)
rows = []
for z in sorted(set(a) & set(b)):
    for (pq, sq), ref, side in ((a[z], b1[z][0], "var"), (b[z], a1[z][0], "ref")):
        d = cKDTree(ref).query(pq)[0]; k = d > .02
        for p, s, dd in zip(pq[k], sq[k], d[k]):
            B = (np.r_[p, z]-off)@RB.T; rows.append(dict(z=z, side=side, d=float(dd), seam_dist=float(s), body=np.round(B, 2).tolist()))
n = len(rows); ns = sum(r["seam_dist"] <= .80 for r in rows)
far = [r for r in rows if r["seam_dist"] > .80]
print("W-SKIN-SEAM %s: %d samples > 0.02; within 0.80 of the loop seam %d; beyond %d (max d beyond %.4f, seam dist max %.2f)" % (
    lab, n, ns, len(far), max([r["d"] for r in far] or [0]), max([r["seam_dist"] for r in far] or [0])))
for r in far[:12]: print("   beyond:", r)
json.dump(rows, open(f"a2/wskin-seam-{lab}.json", "w"), indent=0)
