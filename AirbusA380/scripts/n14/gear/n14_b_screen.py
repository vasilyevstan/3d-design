#!/usr/bin/env python3
"""N14 S1 B screen (N14-lead-ruling R1 + final A2/A3): re-runs the N13 v6-final B solver (n13_b_a4e.py source, gate code unchanged)
at the N14 numbers: stroke S 2.40 -> N14_B_STROKE (3.10), chamber floor / head bottom at extension Zhb 14.282 -> N14_B_FLOOR (13.582),
moving set = the N14 CAD rod + fork (body STLs from PARTS, uniform density = the N12 lower's) + the carried N12 bogie, per-hand pad
re-angle (world BLG deg, N14_B_PAD) and seat flat (G8B_SEAT) as in n13_g8_bdir. Carried gates: G-EXTEND (+ half-L control), G-SEAT-SEQ,
G-SEAT-LOAD, G-YAW/TILT, G-RETAIN, BOGIE-DIR(cocked) + G-ROBUST (+ controls). Scratch: OUT/<hand>.
usage: n14_b_screen.py PARTS_DIR OUT   env N14_HAND (BR|BL), N14_B_STROKE, N14_B_FLOOR, N14_B_PAD, G8B_SEAT"""
import math, os, sys
from pathlib import Path
import numpy as np
import trimesh
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PARTS, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HAND = os.environ.get("N14_HAND", "BR")
SC = OUT / HAND; SC.mkdir(parents=True, exist_ok=True)
import n13_b_slider as B  # noqa: E402
for h in ("BR", "BL"):
    d = SC / ("p1f_%s_crop.stl" % h)
    if not d.exists() and not d.is_symlink():
        d.symlink_to(B.OUT / ("p1f_%s_crop.stl" % h))
B.OUT = SC
S_N14, FLOOR = float(os.environ["N14_B_STROKE"]), float(os.environ["N14_B_FLOOR"])
src = (HERE / "n13_b_a4e.py").read_text()


def rep(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


src = rep(src, "S, CAP_ENG, TIP, LMAX_ADD = 2.40, 0.80, 0.15, 0.40", "S, CAP_ENG, TIP, LMAX_ADD = %r, 0.80, 0.15, 0.40" % S_N14)
src = rep(src, "Zhb = math.ceil((Zt + rho_f - OD_VIS / 2 + T * r2) * 1000) / 1000",
          "Zhb = %r   # N14 R1/A2: B FLOOR (was ceil(Zt + rho_f - OD/2 + T*sqrt2) = 14.282)" % FLOOR)
if os.environ.get("G8B_SEAT"):
    src = rep(src, "seat_span = 2 * (A - (H_HEAD - END_T))", "seat_span = %s" % os.environ["G8B_SEAT"])
if os.environ.get("N14_B_PAD"):
    o = "def judge(cases, tau_f, seat_err, base_off=0.0):\n"
    src = rep(src, o, o + "    base_off = base_off + %s\n" % os.environ["N14_B_PAD"])
# moving set from the N14 CAD rod + fork (BR frame; BL mirrored in Y), density of the N12 lower; bogie carried (N12)
rod = trimesh.load(PARTS / ("stl/body/%s-rod__body.stl" % HAND)); frk = trimesh.load(PARTS / ("stl/body/%s-fork__body.stl" % HAND))
lw = B.masses["parts"]["BR-leg-lower"]; rho = lw["grams"]["total"] / lw["volume_mm3"]
bm = B.masses["bogies_moving"]["BR"]
# the rod STL is the compressed pose, the frame a4e moving2() uses (head at zc - H_HEAD); the solver applies the stroke itself.
mr, cr = rod.volume * rho, rod.center_mass.copy(); mf, cf = frk.volume * rho, frk.center_mass.copy()
cr[1], cf[1] = abs(cr[1]), abs(cf[1])
m_l = mr + mf; cg_l = (mr * cr + mf * cf) / m_l
a = src.index("def moving2(extra=0.0):"); b = src.index("mov = moving2()")
new = ("def moving2(extra=0.0):\n    return dict(m_b=%r, cg_b_table=np.array(%r), m_l=%r, cg_l=np.array(%r), rho=%r, v_head=0.0, "
       "m_head=0.0)\n\n\n" % (bm["grams"], list(bm["cg_body"]["table"]), m_l, cg_l.tolist(), rho))
src = src[:a] + new + src[b:]
src = src.replace('emit("# N13 B recompute', 'emit("# N14 S1 B screen %s stroke %.2f floor %.3f (N14 CAD rod %.4f g + fork %.4f g) of' % (
    HAND, S_N14, FLOOR, mr, mf))
os.environ["HO_NAME"] = "handoff-B-n14-%s.json" % HAND
g = dict(__name__="n14bscreen", __file__=str(HERE / "n13_b_a4e.py"))
exec(compile(src, "n13_b_a4e[n14]", "exec"), g)
