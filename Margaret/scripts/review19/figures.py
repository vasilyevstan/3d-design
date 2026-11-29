"""Figure for REVIEW Step 19: lug-hole support before/after (G-code section) and furler tab vs mast height.
Usage: python3 review19/figures.py <before_plate_dir> <out_png>"""
import json, re, sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
before, OUT = sys.argv[1], sys.argv[2]; D = "yacht-build/v7o"
o = json.load(open(f"{D}/plate/layout.json"))["Hull_upper"]["offset"]
lx, ly = json.load(open(f"{D}/stats.json"))["lugs"][2]
cx, cy = lx + o[0], ly + o[1]


def section(gc):
    part, sup = [], []; z = 0; feat = ""; x = y = 0.0
    for line in open(gc):
        if line.startswith("; Z_HEIGHT:"): z = float(line.split(":")[1]); continue
        if line.startswith("; FEATURE:"): feat = line.split(":", 1)[1].strip(); continue
        if not line.startswith("G1"): continue
        mx = re.search(r" X([-\d.]+)", line); my = re.search(r" Y([-\d.]+)", line); me = re.search(r" E([-\d.]+)", line)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if me and float(me.group(1)) > 0 and z < 6.5:
            for q in np.linspace(0, 1, 8):
                px, py = x + (nx - x) * q, y + (ny - y) * q
                if abs(py - cy) < 0.2 and abs(px - cx) < 3.5:
                    (sup if "upport" in feat else part).append((px - cx, z))
        x, y = nx, ny
    return np.array(part).reshape(-1, 2), np.array(sup).reshape(-1, 2)


fig, axs = plt.subplots(1, 3, figsize=(15, 4.6), gridspec_kw={"width_ratios": [1, 1, 1.5]})
for ax, (title, gc) in zip(axs[:2], (("Lug hole, v7o as first delivered", f"{before}/x/Metadata/plate_1.gcode"),
                                     ("Lug hole, rev 19 (support blocked)", f"{D}/plate/x/Metadata/plate_1.gcode"))):
    p, s = section(gc)
    ax.scatter(p[:, 0], p[:, 1], s=5, c="#99aaaa", label="hull")
    if len(s): ax.scatter(s[:, 0], s[:, 1], s=8, c="#dd3333", label="slicer support")
    ax.add_patch(Rectangle((-1.0, 0), 2.0, 3.25, fill=False, ec="#15499D", lw=2, ls="--", label="Ø2 pin, 3.25 mm in"))
    ax.set_xlim(-3.5, 3.5); ax.set_ylim(0, 6.5); ax.set_aspect("equal"); ax.set_title(title, fontsize=10)
    ax.set_xlabel("mm across the hole (upper half, seam face on the bed)"); ax.set_ylabel("mm above the bed")
    ax.legend(loc="upper right", fontsize=7)
ax = axs[2]
for tag, c, path in (("v7m", "#dd3333", "slide_on_sideways"), ("v7o", "#15499D", "readme_full_path")):
    fp = json.load(open(f"yacht-build/{tag}/assembly.json"))["11_furler"]
    es = sorted(float(k.split("_")[-1]) for k in fp if k.startswith("mast_high"))
    ax.plot(es, [fp["mast_high_%.1f" % e][path]["grow_0.00"]["tab_in_pocket_at_end_mm"] for e in es], "o-", c=c,
            label=f"{tag} furler: foot tab depth in its deck pocket")
ax.axhline(0, c="k", lw=1)
ax.axvspan(-0.1, 0.3, color="#88cc88", alpha=.35, label="mast fully home (gauge 19.5–19.8 mm)")
ax.axvline(5.8, c="#dd3333", ls=":", lw=1)
ax.text(5.65, 1.0, "your v7m print:\nsupport column held\nthe mast 5.8 mm high", ha="right", fontsize=8, color="#dd3333")
ax.set_xlabel("mast standing above its seat, mm"); ax.set_ylabel("tab depth, mm (below 0 = out of the pocket)")
ax.set_title("Why the old furler would not hold", fontsize=10); ax.legend(fontsize=7, loc="upper right"); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(OUT, dpi=110); print("FIG", OUT)
