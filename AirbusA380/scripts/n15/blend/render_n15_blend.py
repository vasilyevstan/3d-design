"""N15 display blend renders from the SAVED file (never saves it).

Usage: Blender -b blend/runN/AirbusA380.blend --python-exit-code 1 -P render_n15_blend.py -- OUTDIR RENDER.json
  A6-stand-n15.png   Stand scene, camera "View 5 A6 owner camera (owner_n14_cam)", res from its "res" prop (1423 x 457)
  table-side-n15.png Table scene, the repo table-side camera (prop view contains "table side"), res from its "res" prop
The look is the file's own (gated by G-LOOK on the reopened file); nothing is changed except scene.camera/resolution/filepath
in memory.
"""
import bpy, sys, os, json, hashlib

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, RJ = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
F = bpy.data.filepath


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


R = {"blend": F, "blend_sha256": sha(F), "blender": bpy.app.version_string, "renders": []}
print("INFO rendering from the saved file %s sha256 %s" % (F, R["blend_sha256"]), flush=True)


def render(scn, cam_pred, fname):
    s = bpy.data.scenes[scn]
    cams = [o for o in s.objects if o.type == "CAMERA" and cam_pred(o)]
    if len(cams) != 1:
        raise SystemExit("ERROR %s: %d cameras match for %s" % (scn, len(cams), fname))
    co = cams[0]; res = [int(v) for v in co["res"]]
    e = s.display.shading
    look = dict(engine=s.render.engine, light=e.light, color=e.color_type, shadow=e.show_shadows, cavity=e.show_cavity,
                view_transform=s.view_settings.view_transform)
    if look["engine"] != "BLENDER_WORKBENCH" or look["shadow"]:
        raise SystemExit("ERROR %s look not Workbench/shadows OFF: %s" % (scn, look))
    s.camera = co; s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100
    p = os.path.join(OUT, fname); s.render.filepath = p
    bpy.ops.render.render(write_still=True, scene=s.name)
    d = dict(scene=scn, camera=co.name, res=res, file=p, sha256=sha(p), look=look)
    R["renders"].append(d)
    print("RENDER %s scene %s camera '%s' %dx%d sha %s" % (p, scn, co.name, res[0], res[1], d["sha256"][:12]), flush=True)


render("Stand", lambda o: str(o.get("view", "")) == "A6", "A6-stand-n15.png")
render("Table", lambda o: "table side" in o.name.lower(), "table-side-n15.png")
if sha(F) != R["blend_sha256"]:
    raise SystemExit("ERROR the saved file changed during rendering")
R["blend_unchanged"] = True
json.dump(R, open(RJ, "w"), indent=1)
print("SUMMARY render: %d renders from blend %s (file unchanged)" % (len(R["renders"]), R["blend_sha256"][:12]), flush=True)
