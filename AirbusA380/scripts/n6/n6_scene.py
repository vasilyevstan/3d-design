"""N5 inspection scene and views: the 1:250 aircraft (kit-11 x K) with the fixed-level gear glued down, on the table and on the
N5 stand. Cameras are the published scene's (c3_gear_scene.py) scaled by K about the aircraft origin, so each view frames
the same part of the aircraft as the published kit-11 view (G15 before/after pairs).

    Blender -b --factory-startup --python-exit-code 1 -P n5_scene.py -- N5_DIR OUT_DIR

Reads N5_DIR/gear/g7/{air,parts} (aircraft frame, table at Z = 0, gearkit.json slots), N5_DIR/stand/s7/stand.npz (display
frame) and the published pose-13 gear (camera anchors only, x K). Saves OUT_DIR/AirbusA380.blend on the stand."""
import sys, json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sys as _s, pathlib as _p; _h = _p.Path(__file__).resolve().parent; _s.path[:0] = [str(_h), str(_h.parent/"n5")]; _s.path.append(str(_h.parent))  # repo: scripts/n6, scripts/n5, scripts
import c3_gear_scene as G

K = 1.45460


def main(n5, out):
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    mats = {i: G.material(n, G.linear(h)) for i, (n, h) in G.AMS.items()}
    import os; g7 = n5/os.environ.get("N5_GK", "gear/g7")
    slots = {k: v["slot"] for k, v in json.loads((g7/"gearkit.json").read_text())["parts"].items()}
    rs5 = n5.parent/"roof-stand-05"
    D = np.array(json.loads((rs5/"stand.json").read_text())["display"], float)
    Dn = D.copy(); Dn[:3, 3] *= K
    inv = np.linalg.inv(Dn)
    LEV, TIL = "Bogies | table set (level)", "Bogies | stand set (take-off tilt, hand-swapped)"
    C = {k: G.collection(k) for k in ("Airframe", "Gear down (legs glued)", LEV, TIL, "Table | resting plane", "Stand | display seat", "Cameras")}
    r2 = Path(os.environ["N6_BOGIES"])
    checks = []
    for f in sorted((g7/"air").glob("*.npz")):
        name = f.stem
        slot = 3 if name.startswith("Wing-") else int(name.rsplit("-", 1)[1])
        v, fc = G.load(f)
        checks.append((G.obj(C["Airframe"], name, v, fc, mats[slot]), v, fc))
    for f in sorted((g7/"parts").glob("*.npz")):
        if f.stem.endswith("-bogie"):
            for coll, suf in ((LEV, ""), (TIL, "-T")):
                v, fc = G.load(r2/f"{f.stem}{suf}-posed.npz")
                checks.append((G.obj(C[coll], f.stem+suf, v, fc, mats[slots[f.stem]]), v, fc))
            continue
        v, fc = G.load(f)
        checks.append((G.obj(C["Gear down (legs glued)"], f.stem, v, fc, mats[slots[f.stem]]), v, fc))
    sv, sf = G.load(n5/os.environ.get("N5_STAND", "stand/s7")/"stand.npz")
    G.obj(C["Stand | display seat"], "Stand", sv, sf, mats[1], inv)
    # table plane Z = 0 (G7: every tread within 0.05 of Z = 0, pitch/roll 0)
    corners = np.array([(100*K+a*160*K, b*130*K, 0.) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    G.obj(C["Table | resting plane"], "Table", corners, np.array([[0, 1, 2], [0, 2, 3]]), G.material("Table", (.62, .62, .6, 1.)))
    bpy.context.view_layer.update()
    for o, v, fc in checks:
        mv = np.empty(len(o.data.vertices)*3, "f4"); o.data.vertices.foreach_get("co", mv)
        if len(o.data.polygons) != len(fc) or abs(mv.reshape(-1, 3)-v).max() > 1e-4:
            raise ValueError(("changed mesh", o.name))
    print("SCENE objects", len(checks)+2, "mesh checks", len(checks), flush=True)

    # published camera anchors (pose-13 gear-down centroids) x K; published resting point z (7e-5) -> 0
    pub = n5.parent/"pose-13/down"
    g = {k: K*np.load(pub/f"{k}.npz")["v"].mean(0) for k in ("N1", "BL2", "WL1")}
    t = 0.
    cam = C["Cameras"]
    k = lambda p: tuple(K*np.asarray(p, float))
    cm = lambda name, loc, tgt, scale=None, lens=85, frame=None, res=(1600, 1000): G.camera(
        cam, name, loc, tgt, None if scale is None else scale*K, lens, frame, res)
    shots = {
        "side": (cm("side", k((100, -400, 22)), k((100, 0, 22)), 215), "table"),
        "plan": (cm("plan", k((100, 0, 400)), k((100, 0, 17)), 235, res=(1600, 1600)), "table"),
        "front": (cm("front", k((-400, 0, 20)), k((100, 0, 20)), 232), "table"),
        "rear": (cm("rear", k((600, 0, 24)), k((100, 0, 24)), 232), "table"),
        "belly-down": (cm("belly", k((100, 0, -400)), k((100, 0, 17)), 235, res=(1600, 1600)), "nostand"),
        "q34-low": (cm("q34-low", k((-120, -150, t+14)), k((100, 0, t+12)), lens=45), "table"),
        "cockpit": (cm("cockpit", k((-28, -34, 24)), k((14, 0, 19)), lens=85), "table"),
        "engine": (cm("engine", k((-20, -85, 8)), k((72, -42, 11)), lens=48), "table"),
        "wingroot": (cm("wingroot", k((55, -75, 32)), k((92, -14, 14)), lens=60), "table"),
        "tail": (cm("tail", k((245, -95, 62)), k((185, 0, 40)), lens=60), "table"),
        "gear-nose": (cm("gear-nose", tuple(g["N1"]+K*np.array((-26, -30, -1))), tuple(g["N1"]+K*np.array((0, 0, 3))), lens=70), "table"),
        "gear-body": (cm("gear-body", tuple(g["BL2"]+K*np.array((-26, -36, -2))), tuple(g["BL2"]+K*np.array((0, 0, 2))), lens=70), "table"),
        "gear-wing": (cm("gear-wing", tuple(g["WL1"]+K*np.array((-24, -34, -2))), tuple(g["WL1"]+K*np.array((0, 0, 2))), lens=70), "table"),
        "stand": (cm("stand", k((-165, -285, 118)), k((95, 0, 37)), lens=85, frame=inv), "stand"),
        "stand-side": (cm("stand-side", k((100, -420, 45)), k((100, 0, 45)), 250, frame=inv), "stand"),
        "liftoff": (cm("liftoff", k((-150, -240, 20)), k((95, 0, 40)), lens=70, frame=inv), "stand"),
        "wingtip": (cm("wingtip", k((150, -190, 30)), k((120, -88, 22)), lens=60), "table"),
        "wing-le": (cm("wing-le", k((40, -95, 26)), k((110, -60, 20)), lens=50), "table"),
        "wing-te": (cm("wing-te", k((190, -95, 30)), k((115, -55, 20)), lens=50), "table"),
        "cockpit-front": (cm("cockpit-front", k((-300, 0, 18)), k((0, 0, 18)), 36), "table"),
        "cockpit-side": (cm("cockpit-side", k((12, -300, 19)), k((12, 0, 19)), 30), "table"),
    }
    for c, _ in shots.values():
        c.data.clip_end = 8000
    states = {"table": ("Airframe", "Gear down (legs glued)", LEV, "Table | resting plane"),
              "stand": ("Airframe", "Gear down (legs glued)", TIL, "Stand | display seat"),
              "nostand": ("Airframe", "Gear down (legs glued)", LEV)}
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.render_aa = "16"
    s.world = bpy.data.worlds.new("World"); s.world.color = (.93, .93, .93)
    sh = s.display.shading
    sh.light = "STUDIO"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
    views = out/"views"; views.mkdir()
    for name, (c, state) in shots.items():
        for kk, coll in C.items():
            coll.hide_render = kk != "Cameras" and kk not in states[state]
        s.camera = c
        s.render.resolution_x, s.render.resolution_y = c["res"]
        for mode in ("ams", "grey"):
            sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"
            sh.single_color = (.5, .5, .5)
            sh.studio_light = "paint.sl" if mode == "ams" else "rim.sl"
            s.view_settings.exposure = 0. if mode == "ams" else .65
            s.render.filepath = str(views/f"{name}-{mode}.png")
            bpy.ops.render.render(write_still=True)
    for kk, coll in C.items():
        coll.hide_render = False
        coll.hide_viewport = kk in ("Table | resting plane", LEV)
    s.camera = shots["stand"][0]
    note = bpy.data.texts.new("READ FIRST")
    note.write("MERIDIAN 380 (A380-861 shape), 1:250 (kit-11 x 1.45460), N6. Shown on the stand with the gear down.\n"
               "Legs are glued. Main bogies are two hand-swapped friction-fit sets (not automatic, not hinged):\n"
               "the stand set holds the take-off tilt (wing 18.0, body 13.5 deg, toe down), the table set is level.\n"
               "Shown: stand set. For the table stance show 'Table' and the table-set bogies, hide 'Stand' and the stand set.\n"
               "Inspection scene only; print from AirbusA380-P2S.3mf and AirbusA380-gear-P2S.3mf.")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"AirbusA380.blend"), compress=True)
    print("SCENE saved", out/"AirbusA380.blend", flush=True)


if __name__ == "__main__":
    main(*(Path(a).resolve() for a in sys.argv[sys.argv.index("--")+1:]))
