"""C30 FF11 owner pictures (D52 wing pedestals with arrows, D53 pin-assent with the cheek/lug/cheek section).
usage: python c30docfig.py RUN OUT_VIEWS_DIR
Reads RUN/stl (installed C30 frame, mm), RUN/d3.json (pedestal positions) and RUN/geometry.json (joint centres, C29 units x S)."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import trimesh
from matplotlib.patches import Polygon as MPoly
from shapely.geometry import Polygon

S = 1.766575
run, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)


def part(name):
    ms = [trimesh.load(p, force="mesh") for p in sorted((run / "stl").glob(f"{name}_*.stl"))]
    return trimesh.util.concatenate(ms)


def proj(m, drop):
    """outline of the mesh projected along axis `drop` (union of the projected triangles)."""
    keep = [i for i in range(3) if i != drop]
    T = m.vertices[m.faces][:, :, keep]
    polys = [Polygon(t) for t in T if abs(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-9]
    return shapely.union_all(polys).buffer(0)


def draw(ax, g, **kw):
    for p in getattr(g, "geoms", [g]):
        if p.is_empty:
            continue
        ax.add_patch(MPoly(np.asarray(p.exterior.coords), closed=True, **kw))
        for r in p.interiors:
            ax.add_patch(MPoly(np.asarray(r.coords), closed=True, fc="white", ec=kw.get("ec", "k"), lw=kw.get("lw", 0.5)))


# ------------------------------------------------------------------ D52 wing pedestals (underside view)
d3 = json.loads((run / "d3.json").read_text()); geo = json.loads((run / "geometry.json").read_text())
J = {j["part"]: j for j in geo["joints"]}
fig, axs = plt.subplots(1, 2, figsize=(16, 7.6))
for ax, hand in zip(axs, ("L", "R")):
    w = part(f"Wing_{hand}"); g = proj(w, 2)
    draw(ax, g, fc="#c9cdd0", ec="#333", lw=0.6)
    for eng in ("In", "Out"):
        c = np.array(J[f"Engine_{hand}_{eng}"]["center"]) * S
        ax.plot(c[0], c[1], marker="s", ms=10, mfc="none", mec="#1d5fa8", mew=2)
        sg = 1 if hand == "R" else -1
        ax.annotate(f"engine {eng.lower()}board seat\n(NOT a pedestal - keep)", c[:2],
                    xytext=(c[0] + 18, c[1] + 14 * sg) if eng == "Out" else (c[0] + 32, c[1] - 26 * sg),
                    color="#1d5fa8", fontsize=9, arrowprops=dict(arrowstyle="->", color="#1d5fa8"))
    for k, p in enumerate(d3[f"Wing_{hand}"]):
        x, y = p["installed"][0], p["installed"][1]
        lab = "inboard" if p["pedestal_h"] < 1.5 else "outboard"
        ax.annotate(f"PEDESTAL {k + 1} ({lab}, {p['pedestal_h']:.1f} mm tall)\ncut off flush after printing",
                    (x, y), xytext=(x - 70, y - 30 * (1 if hand == "R" else -1)) if k == 0 else (x + 14, y - 18 * (1 if hand == "R" else -1)),
                    color="#c0392b", fontsize=10, fontweight="bold",
                    arrowprops=dict(arrowstyle="-|>", color="#c0392b", lw=2.2, mutation_scale=18))
        ax.plot(x, y, "o", ms=7, mfc="#c0392b", mec="k")
    ax.set_aspect("equal"); ax.autoscale_view(); ax.margins(0.06)
    ax.set_title(f"Wing_{hand} underside (x aft, y {'starboard' if hand == 'R' else 'port'}), 1:200 mm", fontsize=11)
    ax.invert_yaxis() if hand == "L" else None
fig.suptitle("Plate 3 wings: the FOUR break-off pedestals (red). They are sacrificial print anchors fused to the wing.\n"
             "Cut each one flush with a flush cutter or a fresh blade, close to the skin. Never lever on the thin wing skin. "
             "The blue engine seats are real parts of the model.", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(out / "c30-wing-pedestals.png", dpi=130); plt.close(fig)

# ------------------------------------------------------------------ D53 pin assent (truck pivot section)
G = geo["c30"]["gear"]["Gear_L_Body"]
m = part("Gear_L_Body")
side = proj(m, 1)                                         # side view (x, z)
holes = [r for p in getattr(side, "geoms", [side]) for r in p.interiors]
hole = min(holes, key=lambda r: abs(np.sqrt(Polygon(r).area / np.pi) * 2 - G["truck"]["bore"])) if holes else None
fig, axs = plt.subplots(1, 2, figsize=(16, 7.2), gridspec_kw=dict(width_ratios=(1, 1.25)))
draw(axs[0], side, fc="#e9e6dc", ec="#333", lw=0.6)
if hole is not None:
    hc = Polygon(hole).centroid; hd = 2 * np.sqrt(Polygon(hole).area / np.pi)
    axs[0].annotate(f"pivot hole (about {hd:.2f} mm across):\nfeed the 1.75 mm filament here", (hc.x, hc.y), xytext=(hc.x + 6, hc.y + 9),
                    color="#c0392b", fontsize=10, fontweight="bold", arrowprops=dict(arrowstyle="-|>", color="#c0392b", lw=2))
axs[0].set_aspect("equal"); axs[0].autoscale_view(); axs[0].margins(0.1)
axs[0].set_title("Body truck and leg, side view (Gear_L_Body)", fontsize=11)
if hole is not None:
    sec = m.section(plane_origin=[hc.x, 0, 0], plane_normal=[1, 0, 0])
    P2, _ = sec.to_2D(to_2D=np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -hc.x], [0, 0, 0, 1]], float))
    for poly in P2.polygons_full:
        draw(axs[1], poly, fc="#e9e6dc", ec="#333", lw=0.8)
    yb = [b[0] for b in P2.bounds.reshape(-1, 2)] if hasattr(P2, "bounds") else [-3, 3]
    y0, y1 = float(P2.bounds[0][0]), float(P2.bounds[1][0])
    axs[1].plot([y0 - 2, y1 + 2], [hc.y, hc.y], color="#c0392b", lw=4, solid_capstyle="butt", alpha=0.8)
    axs[1].annotate("1.75 mm filament through cheek, lug, cheek.\nThe 30 mm length is HANDLING stock only:\ncut it flush on BOTH outer faces.",
                    (y1 + 2, hc.y), xytext=(y1 + 3, hc.y + 4), fontsize=10, color="#c0392b",
                    arrowprops=dict(arrowstyle="-|>", color="#c0392b"))
    axs[1].annotate("CA: one small drop on each OUTER cheek face only.\nKeep glue out of the middle lug; check the truck\nstill pitches freely after the glue cures.",
                    (y0, hc.y), xytext=(y0 - 12, hc.y + 9), fontsize=10, color="#333", arrowprops=dict(arrowstyle="->", color="#333"))
    low = sorted([pp for pp in P2.polygons_full if pp.centroid.y < hc.y and pp.bounds[3] > hc.y - 2.5], key=lambda pp: pp.centroid.x)
    names = ("cheek", "lug", "cheek") if len(low) == 3 else ["part"] * len(low)
    for k_, (pp, nm) in enumerate(zip(low, names)):
        dx_ = (-2.2 if k_ == 0 else 2.2 if k_ == len(low) - 1 else 0.0)
        axs[1].annotate(nm, (pp.centroid.x, pp.bounds[1]), xytext=(pp.centroid.x + dx_, pp.bounds[1] - (3.2 if nm == "lug" else 1.6)),
                        ha="center", va="top", fontsize=10, fontweight="bold", arrowprops=dict(arrowstyle="-", color="k", lw=0.7))
    axs[1].set_aspect("equal"); axs[1].autoscale_view(); axs[1].margins(0.45, 0.25)
    axs[1].set_title(f"Section across the pivot (x {hc.x:.2f}): cheek | lug | cheek", fontsize=11)
fig.suptitle("PINS NEED YOUR ASSENT (owner item O2). The four main trucks pivot on short pieces of your own 1.75 mm filament.\n"
             "These are small separate pieces. If you do not want them, say so: the fixed-truck version is ready (about -0:20 h, -3 g, no motion).",
             fontsize=11, color="#8a1c1c")
fig.tight_layout(rect=(0, 0, 1, 0.88)); fig.savefig(out / "c30-pin-assent.png", dpi=130); plt.close(fig)
print("WROTE", out / "c30-wing-pedestals.png", out / "c30-pin-assent.png", "hole", None if hole is None else (round(hc.x, 3), round(hc.y, 3), round(hd, 3)))
