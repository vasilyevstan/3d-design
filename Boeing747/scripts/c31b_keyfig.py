"""C31b seam-key figure (D-C31b-KEY1W item 7): views/c31b-seam-key.png from the G-KEY-1WAY result JSON (c31key1way.py "figure",
"cad_sweep" and "deposited" records).  Nothing is measured here: every number printed on the figure is read from the gate JSON.

  (a) upright (0 deg): the male key section (s = KEY_LEN - 0.01) inside the receiver mouth (s 0.05), aircraft y / z.
  (b) rolled 180 deg about the key axis and moved to the free (dy, dz) placement that the sweep found best: the part of the male
      that still lies outside the mouth is shaded; its depth is g(180).
  (c) g(theta), the certified-band lower bound per degree (CAD full section; deposited KIT s 17.5), with the ruled thresholds.

usage: PY c31b_keyfig.py KEY1WAY_JSON OUT_PNG
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon as MPoly  # noqa: E402
from shapely import affinity  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402

src, out = Path(sys.argv[1]), Path(sys.argv[2])
D = json.loads(src.read_text())
F, SW = D["figure"], D["cad_sweep"]
KZ = G.KEY_Z


def poly(rings):
    return Polygon(rings[0], rings[1:]) if rings else Polygon()


def draw(ax, p, **kw):
    geoms = getattr(p, "geoms", [p])
    for g in geoms:
        if g.is_empty:
            continue
        ax.add_patch(MPoly(list(g.exterior.coords), closed=True, **kw))
        for r in g.interiors:
            ax.add_patch(MPoly(list(r.coords), closed=True, fc="white", ec=kw.get("ec", "k"), lw=kw.get("lw", 1)))


male, mouth = poly(F["male_full"]), poly(F["mouth"])
b = SW["bands"]
fig, axs = plt.subplots(1, 3, figsize=(15.3, 5.6), dpi=120, gridspec_kw=dict(width_ratios=[1, 1, 1.55]))
for ax in axs[:2]:
    ax.set_aspect("equal")
    ax.set_xlim(-10.5, 10.5)
    ax.set_ylim(KZ - 11.5, KZ + 11.5)
    ax.set_xlabel("y (mm, aircraft)")
    ax.grid(alpha=0.25)
axs[0].set_ylabel("z (mm, aircraft)")

# (a) upright fit
draw(axs[0], mouth, fc="#d9dde3", ec="#2b3a4a", lw=1.2)
draw(axs[0], male, fc="#f2b84b", ec="#7a5200", lw=1.0, alpha=0.95)
full = [v for v in D["cad_fit"].values() if v.get("lead") in (False, "False") and v.get("min") is not None]
cmin, cmax = min(v["min"] for v in full), max(v["min"] for v in full)
axs[0].set_title("(a) right way up: slides home\nflat top, pointed underneath", fontsize=10)
crng = f"{cmin:.2f}" if f"{cmin:.2f}" == f"{cmax:.2f}" else f"{cmin:.2f}\u2013{cmax:.2f}"
axs[0].text(0, KZ - 10.6, f"CAD clearance {crng} mm a side, {len(full)} stations",
            ha="center", fontsize=9)

# (b) rolled 180 deg, best free placement
dy, dz = SW["best180"]
rolled = affinity.translate(affinity.rotate(male, 180.0, origin=(0.0, KZ)), dy, dz)
outside = rolled.difference(mouth)
draw(axs[1], mouth, fc="#d9dde3", ec="#2b3a4a", lw=1.2)
draw(axs[1], rolled, fc="none", ec="#7a5200", lw=1.0)
draw(axs[1], outside, fc="#d43d2f", ec="#8a1d14", lw=0.8, alpha=0.9)
axs[1].set_title(f"(b) rolled 180\u00b0, best free placement (dy {dy:+.2f}, dz {dz:+.2f})\n"
                 f"red: still outside the mouth, {SW['g180']:.2f} mm deep \u2192 blocked", fontsize=10)
t180 = SW["tip180"]
axs[1].text(0, KZ - 10.6, f"key tip at 180\u00b0: certified \u2265 {t180['certified']:.2f} mm outside",
            ha="center", fontsize=9)

# (c) g(theta)
ax = axs[2]
th = [c[0] for c in SW["curve"]]
ax.plot(th, [c[1] for c in SW["curve"]], color="#2b3a4a", lw=1.4, label="CAD full section, sampled g(\u03b8)")
if F.get("dep_curve"):
    ax.plot([c[0] for c in F["dep_curve"]], [c[1] for c in F["dep_curve"]], color="#3c8d5a", lw=1.0, ls="--",
            label="deposited KIT P1/P2, s 17.5")
for name, lo, hi, col in (("5-355", 5, 355, "#999999"), ("20-340", 20, 340, "#d48a1f"), ("160-200", 160, 200, "#d43d2f")):
    v = b[name]
    ax.hlines(v["thr"], lo, hi, colors=col, lw=1.4, label=f"{name}\u00b0: need \u2265 {v['thr']:.2f}, certified {v['certified']:.2f}")
ax.axhline(0.0, color="k", lw=0.6)
ax.set_xlim(0, 360)
ax.set_xticks(range(0, 361, 45))
ax.set_xlabel("roll \u03b8 about the key axis (deg)")
ax.set_ylabel("g(\u03b8): male depth outside the mouth at the best (dy, dz) (mm)")
ax.set_title("(c) any roll from 20\u00b0 to 340\u00b0 is blocked by \u2265 1 mm", fontsize=10)
ax.grid(alpha=0.25)
ax.legend(fontsize=8, loc="center", bbox_to_anchor=(0.5, 0.27))
fig.suptitle("Boeing 747 C31b seam key: one way only (G-KEY-1WAY, D-C31b-KEY1W)", fontsize=12)
fig.tight_layout()
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out)
print(f"c31b_keyfig: {out} from {src.name}; g180 {SW['g180']}; bands " +
      ", ".join(f"{k} {v['certified']}" for k, v in b.items()))
