"""Blender-side interface for the C3 pressure loft; no SciPy in Blender."""
import json
import numpy as np
def exterior_body(ext,path):
    from c2r_scene import fastmesh
    import bpy
    p=json.loads(path.with_name("body-interface.json").read_bytes())
    ext.yz=p["yz"];ext.plane=p["plane"];ext.stations=p["stations"]
    a=np.load(path.with_name("featureless.npz"));name="Pressure body | AC34 side and AC35 plan"
    me=fastmesh(name,a["v"],a["f"]);ob=bpy.data.objects.new(name,me);ext.coll.objects.link(ob)
    me.materials.append(ext.mat[0]);ext.reg.update(source=str(path),frame="RD1-relative",meridians=192)
    return ob
