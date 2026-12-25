"""N12 R2.6 proportions reader (headless Blender, read-only: the blend is never saved).
usage: Blender -b X.blend --factory-startup -P proportions_n12.py -- OUT.json
Table scene (pitch 0, 22 tyres down, body frame: nose x 0, +X aft, port -Y, tyres on z 0; model mm at 1:200), evaluated world vertices:
  airframe = every mesh except gear ('bogie', 'leg', 'N-wheel', 'N-doors'), the stand, the spar pins and cameras;
  length / span = x / y extent of the airframe; VT = airframe max z (fin top); BF1 = min z of the fuselage ('fore-*', 'aft-*') with
  160 <= x <= 180 (AC p37 BF1 station band, as the critic measured it); N1 / N2 = min z of the inboard / outboard GP7270 nacelles (port and
  starboard); static-leg chrome (the critic's definition) = min z of the white upper leg (gland) - max z of that unit's tyres (tyre top)."""
import bpy, sys, json
import numpy as np

OUT = sys.argv[sys.argv.index("--") + 1]
sc = bpy.data.scenes["Table"]
sc.view_layers[0].update()
dg = sc.view_layers[0].depsgraph
V = {}
for o in sc.objects:
    if o.type != "MESH":
        continue
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3)
    M = np.array(e.matrix_world)
    V[o.name.split(" [")[0]] = a @ M[:3, :3].T + M[:3, 3]
    e.to_mesh_clear()
GEAR = ("bogie", "leg", "N-wheel", "N-doors")
air = {k: v for k, v in V.items() if not any(t in k for t in GEAR) and not k.startswith(("stand", "Forward-spar", "Aft-spar", "Tail-spar"))}
A = np.vstack(list(air.values()))
fus = np.vstack([v for k, v in air.items() if k.startswith(("fore-", "aft-"))])
band = fus[(fus[:, 0] >= 160) & (fus[:, 0] <= 180)]
nac = lambda s: min(float(v[:, 2].min()) for k, v in V.items() if k.startswith("GP7270-" + s))
r = dict(blend=bpy.data.filepath, airframe_objects=sorted(air), length=float(np.ptp(A[:, 0])), x_min=float(A[:, 0].min()),
         span=float(np.ptp(A[:, 1])), VT=float(A[:, 2].max()), BF1=float(band[:, 2].min()), BF1_x=float(band[np.argmin(band[:, 2]), 0]),
         N1=min(nac("InL"), nac("InR")), N2=min(nac("OutL"), nac("OutR")), N1_LR=[nac("InL"), nac("InR")], N2_LR=[nac("OutL"), nac("OutR")],
         tyre_min_z=float(min(v[:, 2].min() for k, v in V.items() if "charcoal" in k and ("bogie" in k or "N-wheel" in k))))
ch = {}
for u in ("WL", "WR", "BL", "BR"):
    gl = float(V[u + "-leg-upper-white"][:, 2].min())
    ty = max(float(v[:, 2].max()) for k, v in V.items() if k.startswith(u + "-bogie-") and k.endswith("-charcoal"))
    ch[u] = dict(gland_z=gl, tyre_top_z=ty, chrome_above_tyre=gl - ty)
gl = float(V["N-leg-white"][:, 2].min())
ty = max(float(v[:, 2].max()) for k, v in V.items() if k.startswith("N-wheel-") and k.endswith("-charcoal"))
ch["N"] = dict(gland_z=gl, tyre_top_z=ty, chrome_above_tyre=gl - ty)
r["chrome"] = ch
json.dump(r, open(OUT, "w"), indent=1)
print("PROPORTIONS %s: length %.3f span %.3f VT %.3f BF1 %.3f (x %.1f) N1 %.3f N2 %.3f tyre min z %.4f; chrome above tyre top %s"
      % (bpy.data.filepath.split("/")[-1], r["length"], r["span"], r["VT"], r["BF1"], r["BF1_x"], r["N1"], r["N2"], r["tyre_min_z"],
         " ".join("%s %.3f" % (k, v["chrome_above_tyre"]) for k, v in ch.items())), flush=True)
