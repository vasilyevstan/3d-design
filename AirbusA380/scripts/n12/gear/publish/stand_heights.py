"""N11 PUBLISH stand heights measured in a display blend's Stand scene (Blender -b --factory-startup BLEND -P stand_heights.py -- OUT_JSON).
Never saves the blend. World frame: stand base underside z 0. Measures the stand base top (highest upward flat face below z 8), M (the
socket point on the belly, M_body from pose.json, through the aircraft matrix of 'fore-white [Stand]'; = the S-HEIGHT 'belly at M'), the lowest main tyre at rest (rear-low bogies), the lowest nose tyre, and projects every point into the
owner side626 camera (the stand-side view) so the boards can draw the height lines at the right pixel rows."""
import bpy, json, sys
from pathlib import Path
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

OUTJ = Path(sys.argv[sys.argv.index("--") + 1])
HERE = Path(__file__).resolve().parent
POSE = json.loads((HERE / "pose.json").read_text())
S = bpy.data.scenes["Stand"]


def wverts(o):
    M = o.matrix_basis
    return [M @ v.co for v in o.data.vertices]


obs = [o for o in S.objects if o.type == "MESH"]
stand = [o for o in obs if o.get("kit_group") == "stand" or o.name.startswith("stand-")]
assert len(stand) == 1, [o.name for o in stand]
st = stand[0]; Ms = st.matrix_basis; Mn = Ms.to_3x3()
base_zmin = min(v.z for v in wverts(st))
tops = [(Ms @ p.center).z for p in st.data.polygons if (Mn @ p.normal).normalized().z > 0.999 and (Ms @ p.center).z < base_zmin + 8]
base_top = max(tops)
T_air = Matrix(S.objects["fore-white [Stand]"].matrix_basis)
M = T_air @ Vector(POSE["M_body"])
main = [o for o in obs if o.name[:3] in ("WL-", "WR-", "BL-", "BR-") and "-bogie-" in o.name and "charcoal" in o.name]
nose = [o for o in obs if o.name.startswith("N-wheel") and "charcoal" in o.name]
lt = min(((v, o.name) for o in main for v in wverts(o)), key=lambda t: t[0].z)
ln = min(((v, o.name) for o in nose for v in wverts(o)), key=lambda t: t[0].z)
air = [o for o in obs if o not in stand]
la = min(((v, o.name) for o in air for v in wverts(o)), key=lambda t: t[0].z)
cam = next(c for c in bpy.data.objects if c.type == "CAMERA" and c.get("view") == "side626")
S.render.resolution_x, S.render.resolution_y = cam["res"]; S.render.resolution_percentage = 100
S.render.pixel_aspect_x = S.render.pixel_aspect_y = 1


def px(p):
    c = world_to_camera_view(S, cam, Vector(p))
    return [round(c.x * cam["res"][0], 2), round((1 - c.y) * cam["res"][1], 2)]


rep = dict(blend=bpy.data.filepath, stand=st.name, camera=cam.name, camera_res=list(cam["res"]), base_zmin=round(base_zmin, 4), base_top=round(base_top, 4),
           M_world=[round(x, 4) for x in M], M_above_base_top=round(M.z - base_top, 3),
           lowest_main_tyre=dict(object=lt[1], world=[round(x, 4) for x in lt[0]], above_base_top=round(lt[0].z - base_top, 3)),
           lowest_nose_tyre=dict(object=ln[1], world=[round(x, 4) for x in ln[0]], above_base_top=round(ln[0].z - base_top, 3)),
           lowest_aircraft=dict(object=la[1], world=[round(x, 4) for x in la[0]], above_base_top=round(la[0].z - base_top, 3)),
           px=dict(base_top=px((M.x, 0, base_top)), M=px(M), main_tyre=px(lt[0]), nose_tyre=px(ln[0])))
OUTJ.write_text(json.dumps(rep, indent=1))
print("HEIGHTS %s: base top %.3f, M (belly at M) %.3f, lowest main tyre %.3f (%s), nose tyre %.3f above the base top; px %s" % (
    Path(bpy.data.filepath).parent.parent.name + "/" + Path(bpy.data.filepath).name, base_top, rep["M_above_base_top"],
    rep["lowest_main_tyre"]["above_base_top"], lt[1], rep["lowest_nose_tyre"]["above_base_top"], rep["px"]))
