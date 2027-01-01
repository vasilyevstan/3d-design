"""N15 gear dir for the unchanged N12 stand gates (g2_gates_b10_world.py / g_lift_v4d.py copies in this folder).
Writes OUT/stl/body/<name>__<table|hang|fixed>__<colour>.stl in the N12 body frame (table Z 0 = N12 table; N15 tyres at -1.80)
and OUT/n15shift.json = the env for the copied g2_common (pivot Z 1.70, per-gear table->hang pin-play offset).
Trucks: the bogie halves A (inboard row, |Y| < |Ys|) and B (outboard) split at the truck centreline Y = Ys.
Hang = table truck shifted by d_hang - d_table and rotated about the shifted pin by the solved hang (gates_cad.json stops).
usage: mk_gear15.py RUN OUT dep|cad"""
import sys, json, math
from pathlib import Path
import numpy as np, trimesh

ZP, DROP = 3.50, 1.80
run, out, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
B = run / "stl/body"; (out / "stl/body").mkdir(parents=True, exist_ok=True)
U = json.loads((run / "build.json").read_text())["units"]
DROP = float(json.loads((run / "build.json").read_text())["args"].get("drop", DROP))
# optional 4th arg: take the solved hang angles from another run's gates_cad.json (image-only +3.10 alternative: same truck/stops)
ST = json.loads(((Path(sys.argv[4]) if len(sys.argv) > 4 else run) / "gates_cad.json").read_text())["res"]
o = out / "stl/body"


def ld(p): return trimesh.load(p, process=False, force="mesh")


def half(m, y0, keep_lo):
    n = np.array([0, 1.0 if keep_lo else -1.0, 0]) * -1  # slice_plane keeps the side the normal points to
    return m.slice_plane([0, y0, 0], [0, -1.0, 0] if keep_lo else [0, 1.0, 0], cap=True)


def rot(v, c, deg):
    t = math.radians(deg); ct, s = math.cos(t), math.sin(t)
    x = v[:, 0] - c[0]; z = v[:, 2] - c[2]; w = v.copy()
    w[:, 0] = c[0] + x * ct - z * s; w[:, 2] = c[2] + x * s + z * ct
    return w


shift = {}; rec = {}
for h in ("WR", "WL", "BR", "BL"):
    u = U[h]; g = h[0]
    dt = np.array(u["d_table" if mode == "dep" else "d_table_cad"]); dh = np.array(u["d_hang" if mode == "dep" else "d_hang_cad"])
    sh = dh - dt; shift[g] = [float(sh[0]), float(sh[1])]
    ang = ST[h]["stops"]["hang_" + mode][0]
    pin = np.array([u["Xpin"] + sh[0], 0, ZP - DROP + sh[1]])
    ys = u["Ys"]
    for col in ("charcoal", "alloy"):
        m = ld(B / ("%s-truck__%s.stl" % (h, col)))
        inb_lo = ys > 0  # inboard = smaller |Y|
        for hf, lo in (("A", inb_lo), ("B", not inb_lo)):
            t = half(m, ys, lo)
            t.export(o / ("%s-bogie-%s__table__%s.stl" % (h, hf, col)))
            hv = t.vertices + np.array([sh[0], 0, sh[1]])
            trimesh.Trimesh(rot(hv, pin, ang), t.faces, process=False).export(o / ("%s-bogie-%s__hang__%s.stl" % (h, hf, col)))
            rec["%s-%s-%s" % (h, hf, col)] = dict(faces=len(t.faces), zmin_table=float(t.vertices[:, 2].min()), hang=ang)
    ld(B / ("%s-leg__white.stl" % h)).export(o / ("%s-leg-upper__fixed__white.stl" % h))
    ld(B / ("%s-leg__alloy.stl" % h)).export(o / ("%s-leg-lower__fixed__alloy.stl" % h))
nc = ld(B / "N__charcoal.stl"); na = ld(B / "N__alloy.stl"); nw = ld(B / "N__white.stl")
nw.export(o / "N-leg__fixed__white.stl")
na.slice_plane([0, 1.4, 0], [0, -1, 0], cap=True).slice_plane([0, -1.4, 0], [0, 1, 0], cap=True).export(o / "N-leg__fixed__alloy.stl")
for s, sg in (("L", -1), ("R", 1)):
    nc.slice_plane([0, 0, 0], [0, sg, 0], cap=True).export(o / ("N-wheel-%s__fixed__charcoal.stl" % s))
    na.slice_plane([0, sg * 1.4, 0], [0, sg, 0], cap=True).export(o / ("N-wheel-%s__fixed__alloy.stl" % s))
env = dict(N15_PIV_Z=ZP - DROP, N15_SHIFT=shift)
(out / "n15shift.json").write_text(json.dumps(dict(env=env, mode=mode, run=str(run.resolve()), parts=rec), indent=1))
print("GEAR15 %s %s: %d files; shift %s; pivot Z %.2f" % (out, mode, len(list(o.glob("*.stl"))), shift, ZP - DROP))
