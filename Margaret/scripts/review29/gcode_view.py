"""Rev 29: draw a sliced hull's toolpaths - side view of the supports and YZ sections at given x (model mm).
usage: python3 gcode_view.py <plate_N.gcode> <offset.json> <out.png> [x1,x2,...]
offset.json: {"offset": [dx, dy, dz]} (model -> bed translation of the object)."""
import json, re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

g, offp, out = sys.argv[1:4]
XS = [float(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 else [-40.0, 0.0, 26.0, 60.0]
off = json.load(open(offp))["offset"]
COL = {"Outer wall": "#555555", "Inner wall": "#888888", "Sparse infill": "#d62728", "Internal solid infill": "#1f77b4",
       "Bridge": "#ff7f0e", "Top surface": "#2ca02c", "Support": "#9467bd", "Support interface": "#e377c2",
       "Overhang wall": "#8c564b", "Floating vertical shell": "#17becf"}
segs = {}
x = y = z = 0.0; feat = None
for ln in open(g):
    if ln.startswith("; FEATURE:"):
        feat = ln.split(":", 1)[1].strip(); continue
    if ln.startswith("; Z_HEIGHT:"):
        z = float(ln.split(":")[1]); continue
    if ln[:3] == "G1 " or ln[:3] == "G0 ":
        c = ln.split(";")[0]
        mx = re.search(r"X(-?[\d.]+)", c); my = re.search(r"Y(-?[\d.]+)", c); me = re.search(r"E(-?[\d.]+)", c)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if me and float(me.group(1)) > 0 and (mx or my) and feat in COL:
            segs.setdefault(feat, []).append((x-off[0], y-off[1], nx-off[0], ny-off[1], z-off[2]))
        x, y = nx, ny
fig, axes = plt.subplots(1+len(XS), 1, figsize=(12, 4+3.2*len(XS)))
ax = axes[0]
for f in ("Outer wall", "Support", "Support interface"):
    s = segs.get(f, [])
    ax.add_collection(LineCollection([((a, e), (c, e)) for a, b, c, d, e in s if abs(b) < 40], colors=COL[f], linewidths=0.3,
                                     label=f))
ax.set_xlim(-105, 105); ax.set_ylim(-16, 30); ax.set_aspect("equal"); ax.legend(loc="upper right", fontsize=7)
ax.set_title("side view (all y): hull outer wall and the tree supports under it, model mm")
for ax, x0 in zip(axes[1:], XS):
    for f, s in segs.items():
        par = [((b, e), (d, e)) for a, b, c, d, e in s if abs(a-x0) <= 0.25 and abs(c-x0) <= 0.25]
        pts = [(b+(d-b)*(x0-a)/(c-a), e) for a, b, c, d, e in s if (a-x0)*(c-x0) < 0 and abs(c-a) > 1e-6]
        if par:
            ax.add_collection(LineCollection(par, colors=COL[f], linewidths=1.2))
        if pts or par:
            ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=1.5, c=COL[f], label=f, linewidths=0)
    ax.set_xlim(-36, 36); ax.set_ylim(-16, 30); ax.set_aspect("equal")
    ax.set_title("section x = %.0f mm (paths crossing x +/- 0.25)" % x0); ax.legend(loc="upper right", fontsize=6, ncol=2)
plt.tight_layout(); plt.savefig(out, dpi=110)
print("VIEW", out, {k: len(v) for k, v in segs.items()})
