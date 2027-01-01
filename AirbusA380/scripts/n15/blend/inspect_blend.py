"""Read-only inventory of a blend: scenes, default scene, collections, cameras, object names/types/data/matrices (JSON).
usage: Blender -b FILE --python-exit-code 1 -P inspect_blend.py -- OUT.json"""
import bpy, sys, json
OUT = sys.argv[sys.argv.index("--") + 1]
r = {"file": bpy.data.filepath, "window_scenes": [w.scene.name for wm in bpy.data.window_managers for w in wm.windows],
     "context_scene": bpy.context.scene.name, "scenes": {}}
for sc in bpy.data.scenes:
    for vl in sc.view_layers: vl.update()
    r["scenes"][sc.name] = {
        "camera": sc.camera.name if sc.camera else None,
        "render": [sc.render.engine, sc.render.resolution_x, sc.render.resolution_y],
        "collections": {c.name: [o.name for o in c.objects] for c in sc.collection.children_recursive},
        "objects": {o.name: {"type": o.type, "data": o.data.name if o.data else None,
                             "nv": len(o.data.vertices) if o.type == "MESH" else None,
                             "mat": [list(map(float, row)) for row in o.matrix_world],
                             "props": {k: str(o[k]) for k in o.keys()},
                             "materials": [m.name for m in o.data.materials] if o.type == "MESH" else None,
                             "hide_render": o.hide_render, "hide_viewport": o.hide_viewport}
                    for o in sc.objects}}
json.dump(r, open(OUT, "w"), indent=1)
print("WROTE", OUT)
