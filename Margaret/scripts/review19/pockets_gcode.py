"""Printed width of the chainplate pockets and the stemhead pocket (plate 1 toolpaths), vs. the tabs that drop in.
Wall edge = toolpath centre -/+ w/2 (Bambu flow model, as review14/fits_gcode.py). Usage: python3 review19/pockets_gcode.py v7o"""
import json, math, re, sys, statistics as S
V = sys.argv[1]; D = f"yacht-build/{V}"
st = json.load(open(f"{D}/stats.json")); lay = json.load(open(f"{D}/plate/layout.json"))
o = lay["Hull_upper"]["offset"]; A = math.pi*(1.75/2)**2
fu = st["furler"]; F = fu["axis_foot"]; H = fu["axis_head"]
ux, uz = H[0]-F[0], H[2]-F[2]; n = math.hypot(ux, uz); ux, uz = ux/n, uz/n
P = {}
for c in st["rig"]["chainplates"]:
    P["chainplate_%s" % ("port" if c["y"] > 0 else "stbd")] = (lambda z, c=c: (c["x"], c["y"]), c["top_z"]-c["pocket_depth"]+0.3, c["top_z"]-0.3)
P["stemhead"] = (lambda z: (F[0]+ux*(z-F[2])/uz, 0.0), F[2]-2.4+0.3, F[2]+1.0)   # along the stay line
num = re.compile(r"([XYZE])(-?[\d.]+)")
res = {k: {"x": [], "y": []} for k in P}
x = y = 0.0; z = h = None; feat = ""; zprev = 0.0
for line in open(f"{D}/plate/x/Metadata/plate_1.gcode"):
    if line.startswith("; Z_HEIGHT:"):
        zn = float(line.split(":")[1]); h = zn-zprev if zn > zprev else h; z = zn; zprev = zn
        lay_pts = {}; continue
    if line.startswith("; FEATURE:"): feat = line.split(":", 1)[1].strip(); continue
    if not line.startswith("G1"): continue
    d = dict((a, float(b)) for a, b in num.findall(line)); nx, ny = d.get("X", x), d.get("Y", y); e = d.get("E", 0)
    L = math.hypot(nx-x, ny-y)
    if e > 0 and L > 0.02 and z is not None and "wall" in feat.lower():
        w = e*A/L/h+h*(1-math.pi/4); mz = z-o[2]-h/2
        for k, (cen, z0, z1) in P.items():
            if not (z0 < mz < z1): continue
            cx, cy = cen(mz); cx += o[0]; cy += o[1]
            for q in (i/8 for i in range(9)):
                px, py = x+(nx-x)*q, y+(ny-y)*q
                if abs(px-cx) < 0.25 and abs(py-cy) < 1.6: res[k]["y"].append((round(z, 2), py-cy, w))
                if abs(py-cy) < 0.25 and abs(px-cx) < 1.6: res[k]["x"].append((round(z, 2), px-cx, w))
    x, y = nx, ny
out = {}
for k, ax in res.items():
    out[k] = {}
    for a, pts in ax.items():
        widths = []
        for zz in sorted({p[0] for p in pts}):
            pos = [d-w/2 for z_, d, w in pts if z_ == zz and d > 0]; neg = [d+w/2 for z_, d, w in pts if z_ == zz and d < 0]
            if pos and neg: widths.append(min(pos)-max(neg))
        out[k][a] = {"layers": len(widths), "median_mm": round(S.median(widths), 3) if widths else None,
                     "min_mm": round(min(widths), 3) if widths else None}
out["tabs_mm"] = {"shroud_tab": [1.2, 1.2], "furler_foot_tab": fu["foot_tab"][:2]}
out["model_pocket_mm"] = {"chainplate_seat": st["rig"]["chainplates"][0]["pocket_seat"], "stemhead": fu["stemhead_pocket"]}
print(json.dumps(out, indent=1)); json.dump(out, open(f"{D}/pockets_gcode.json", "w"), indent=1)
