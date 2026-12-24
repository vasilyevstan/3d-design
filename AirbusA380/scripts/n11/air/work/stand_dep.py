"""A2 S-AXIS gate on deposits: stand socket axis 10.0 +-0.5 deg (dX/dZ of the deposited front and rear walls), opening <= 14 x 10,
open (no deposits inside) from the bed layer up to the roof.  usage: stand_dep.py DIR LABEL [T_REF]"""
import sys, json, numpy as np
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab = sys.argv[1], sys.argv[2]; TR = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
a, sha, tr, spec = parse(d, "fore", (160, 186))
keep = np.array([not any(k in r.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush")) for r in a["role"]])
sup = a[~keep]; a = a[keep]; W = wid(a)
rows = []
for L in np.unique(a["L"]):
    m = a["L"] == L; b = a[m]; ww = W[m]; z = L/1000
    n = np.maximum(2, (np.hypot(b["x1"]-b["x0"], b["y1"]-b["y0"])/0.04).astype(int))
    P = np.concatenate([np.c_[r["x0"]+np.linspace(0, 1, k)*(r["x1"]-r["x0"]), r["y0"]+np.linspace(0, 1, k)*(r["y1"]-r["y0"])] for r, k in zip(b, n)])
    E = np.concatenate([np.full(k, w/2) for w, k in zip(ww, n)])
    c = 173.615-np.tan(np.radians(TR))*(z-8.3)
    sel = (np.abs(P[:, 1]) < 4.5) & (P[:, 0] > c-9) & (P[:, 0] < c+9); P, E = P[sel], E[sel]
    if not len(P): continue
    cy = np.abs(P[:, 1]) < 1.2      # clear of the 1.6 x 1.55 aft-port chamfer (y < -1.327)
    fr = P[cy & (P[:, 0] < c), 0]+E[cy & (P[:, 0] < c)]; re_ = P[cy & (P[:, 0] > c), 0]-E[cy & (P[:, 0] > c)]
    cx = np.abs(P[:, 0]-c) < 3.5
    yp = P[cx & (P[:, 1] > 0), 1]-E[cx & (P[:, 1] > 0)]; yn = P[cx & (P[:, 1] < 0), 1]+E[cx & (P[:, 1] < 0)]
    inside = ((np.abs(P[:, 0]-c) < 2.0) & (np.abs(P[:, 1]) < 1.0)).sum()
    rows.append(dict(z=z, front=float(fr.max()) if len(fr) else None, rear=float(re_.min()) if len(re_) else None,
                     yp=float(yp.min()) if len(yp) else None, yn=float(yn.max()) if len(yn) else None, inside=int(inside)))
op = [r for r in rows if r["inside"] == 0 and None not in (r["front"], r["rear"], r["yp"], r["yn"]) and r["rear"]-r["front"] < 15]
z = np.array([r["z"] for r in op]); fr = np.array([r["front"] for r in op]); rr = np.array([r["rear"] for r in op])
# walls fitted on the full-section range (exclude the roof layers where the front wall is cut by the roof): use z below 17.0
f = z < 17.0
sf = np.polyfit(z[f], fr[f], 1)[0]; sr = np.polyfit(z[f], rr[f], 1)[0]
ang = float(np.degrees(np.arctan(-(sf+sr)/2)))
bot = op[0]; mouth = (bot["rear"]-bot["front"], bot["yp"]-bot["yn"])
supin = ((sup["x0"] > 160) & (sup["x0"] < 186) & (np.abs(sup["y0"]) < 3)).sum()
ok = abs(ang-10.0) <= 0.5 and mouth[0] <= 14 and mouth[1] <= 10 and bot["z"] < 8.6
line = "S-AXIS %s: deposited stand-socket axis %.2f deg (front %.2f, rear %.2f; 10.0 +-0.5), open layers %d z %.3f..%.3f, mouth %.2f x %.2f (<= 14 x 10), section at z 12: %s, support segments in socket %d -> %s" % (
    lab, ang, np.degrees(np.arctan(-sf)), np.degrees(np.arctan(-sr)), len(op), z.min(), z.max(), mouth[0], mouth[1],
    next(("%.3f x %.3f" % (r["rear"]-r["front"], r["yp"]-r["yn"]) for r in op if r["z"] >= 12), "-"), supin, "PASS" if ok else "FAIL")
print(line)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK S-AXIS %s" % lab) if not ok else "NEGATIVE CONTROL BROKEN S-AXIS %s" % lab)
json.dump(dict(line=line, slice_sha256=sha, angle=ang, rows=rows), open("a2/s-axis-%s.json" % lab, "w"), indent=0)
