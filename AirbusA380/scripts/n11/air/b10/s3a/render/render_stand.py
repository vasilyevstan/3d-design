"""N11 B15 G1(c) render: the shipped AirbusA380.blend (in memory, never saved) with the Stand-scene stand mesh replaced by STL (body frame,
same object matrix = pose T_stand) and optionally moved DZ in scene z (control: aircraft +dz = stand -dz). Then render_views.py 'stand-side'.
usage: Blender -b AirbusA380.blend --factory-startup -P render_stand.py -- OUT STL|keep DZ [hide]"""
import bpy, sys, struct, numpy as np
from pathlib import Path
from mathutils import Matrix
a = sys.argv[sys.argv.index("--") + 1:]; OUT, STL, DZ = a[0], a[1], float(a[2]); HIDE = "hide" in a[3:]
o = next(o for o in bpy.data.scenes["Stand"].objects if o.name.startswith("stand-b10-s2c"))
if STL != "keep":
    raw = open(STL, "rb").read(); n = struct.unpack("<I", raw[80:84])[0]
    T = np.frombuffer(raw[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].reshape(-1, 3).astype(float)
    V, inv = np.unique(T.round(6), axis=0, return_inverse=True)
    me = bpy.data.meshes.new("stand-n11"); me.from_pydata(V.tolist(), [], inv.reshape(-1, 3).tolist()); me.update()
    for m in o.data.materials: me.materials.append(m)
    o.data = me
o.matrix_world = Matrix.Translation((0, 0, -DZ)) @ o.matrix_world
o.hide_render = HIDE   # aircraft-only mask pass for the G1(c) reader
print("STAND", STL, "hidden" if HIDE else "", "dz", DZ, len(o.data.vertices), flush=True)
sys.argv = [sys.argv[0], "--", OUT, "stand-side"]
exec(compile(open(str(Path(__file__).resolve().parent / "render_views.py")).read(), "render_views.py", "exec"))
