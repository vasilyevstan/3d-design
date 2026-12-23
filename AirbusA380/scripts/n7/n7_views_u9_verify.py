"""Independent re-check of a saved N7 views blend (u9 as-seated run).
usage: Blender -b --factory-startup VIEWS/AirbusA380-N7.blend --python-exit-code 1 -P n7_views_u9_verify.py -- \
       SEATED_UNITS DESIGN_UNITS d5.json seats-used.json P1_DIR P1_LABEL
Checks: rig == D5 and pitch 5.0; stand base level on z 0; the 15 unit meshes == SEATED npz; blend - DESIGN npz == (0, 0, dz)
with dz = seats-used.json applied_dz (control: dz sign-reversed must fail); P1 meshes and labels; collection; READ FIRST;
shading (shadows off). Exit 1 on any failure."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

a = sys.argv[sys.argv.index("--")+1:]
SU, DU, DJ, SJ, P1, PL = Path(a[0]), Path(a[1]), json.load(open(a[2])), json.load(open(a[3])), Path(a[4]), a[5]
DZ = SJ["applied_dz"]
errs = []
dev = lambda A, B: max(abs(A[i][j]-B[i][j]) for i in range(4) for j in range(4))
rig = bpy.data.objects["Display rig (stand base level)"]
d = dev(rig.matrix_world, Matrix(DJ["D5"]))
pitch = math.degrees(math.atan2(-rig.matrix_world[2][0], rig.matrix_world[0][0]))
print("VERIFY rig-D5 dev %.2e pitch %.4f" % (d, pitch))
if d > 1e-5 or abs(pitch-5.0) > 1e-3:
    errs.append("rig")
st = bpy.data.objects["Stand"]
mw = np.array(st.matrix_world)
v = np.empty((len(st.data.vertices), 3))
st.data.vertices.foreach_get("co", v.ravel())
vw = v @ mw[:3, :3].T + mw[:3, 3]
base = vw[vw[:, 2] < 0.05]
print("VERIFY stand '%s' base min z %.5f, base ptp %.2e over %d verts" % (st.data.name, vw[:, 2].min(), np.ptp(base[:, 2]), len(base)))
if abs(vw[:, 2].min()) > 1e-4 or len(base) < 3 or np.ptp(base[:, 2]) > 1e-4:
    errs.append("stand base")
ok_all, ctl_fail_all = True, True
for u in ("N", "WR", "WL", "BR", "BL"):
    row = []
    for col in ("white", "alloy", "charcoal"):
        ob = bpy.data.objects["N7 %s-stand %s" % (u, col)]
        if ob.parent is not rig or dev(ob.matrix_world, rig.matrix_world) > 1e-6:
            errs.append("%s %s not at rig identity" % (u, col))
        bv = np.empty((len(ob.data.vertices), 3))
        ob.data.vertices.foreach_get("co", bv.ravel())
        zs = np.load(SU/"parts"/("%s-stand-%s.npz" % (u, col)))
        zd = np.load(DU/"parts"/("%s-stand-%s.npz" % (u, col)))
        vs, vd = np.asarray(zs["v"], float), np.asarray(zd["v"], float)
        same_n = len(bv) == len(vs) == len(vd)
        m_s = float(np.abs(bv-vs).max()) if same_n else 1e9
        sh = (bv-vd) if same_n else None
        exp = np.array([0.0, 0.0, float(DZ[u])])
        m_d = float(np.abs(sh-exp).max()) if same_n else 1e9
        m_c = float(np.abs(sh+exp).max()) if same_n else 1e9  # control: sign-reversed seat
        ok = m_s < 1e-4 and m_d < 1e-4
        ctl = m_c < 1e-4 and abs(DZ[u]) > 1e-4
        ok_all &= ok
        ctl_fail_all &= not ctl
        row.append("%s %d v: vs seated %.1e, (blend-design)-(0,0,%+.3f) %.1e, control (0,0,%+.3f) %.3f -> %s" % (
            col, len(bv), m_s, DZ[u], m_d, -DZ[u], m_c, "ok" if ok else "FAIL"))
    print("VERIFY %s-stand: %s | %s" % (u, ob["n7_unit"], "; ".join(row)))
print("VERIFY all 15 unit meshes == %s npz and == %s npz + seat dz: %s" % (SU.name, DU.name, ok_all))
print("VERIFY control (seat dz sign-reversed) fails for every unit with |dz| > 1e-4: %s -> %s" % (
    ctl_fail_all, "NEGATIVE CONTROL OK" if ctl_fail_all else "NEGATIVE CONTROL FAILED"))
if not ok_all:
    errs.append("unit meshes")
if not ctl_fail_all:
    errs.append("seat control")
for n in range(1, 5):
    o, t = bpy.data.objects["Fuselage-%d" % n], bpy.data.objects["Fuselage-%d.001" % n]
    good = o.data is t.data and o.data.name == "P1 Fuselage-%d (%s)" % (n, P1.name) and o["P1"].startswith(PL+": ") and str(P1) in o["P1"]
    print("VERIFY Fuselage-%d mesh '%s' shared %s | P1 prop: %s -> %s" % (n, o.data.name, o.data is t.data, o["P1"], "ok" if good else "FAIL"))
    if not good:
        errs.append("P1 %d" % n)
gcs = [c.name for c in bpy.data.collections if c.name.startswith("Gear | N7")]
print("VERIFY collections:", gcs)
if gcs != ["Gear | N7 stand set (%s, D5, glued)" % SU.name]:
    errs.append("collection")
rf = bpy.data.texts["READ FIRST"].as_string()
print("VERIFY READ FIRST:\n" + rf.rstrip())
if "stand set %s" % SU.name not in rf or ("P1 body: %s (" % PL) not in rf:
    errs.append("READ FIRST")
shd = [(s.name, s.display.shading.show_shadows, s.display.shading.light, s.display.shading.studio_light) for s in bpy.data.scenes]
print("VERIFY scene shading:", shd)
if any(x[1] for x in shd):
    errs.append("shadows on")
print("VERIFY RESULT", "FAIL %s" % errs if errs else "PASS")
if errs:
    raise RuntimeError("VERIFY FAIL %s" % errs)
