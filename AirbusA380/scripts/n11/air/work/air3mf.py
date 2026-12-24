"""N10 airframe: generic Bambu project writer (one plate per call or several plates).
Copies the process (project_settings.config) from the published N9 editable 3MF unchanged.
objects: list of dict(name, settings={key:value}, parts=[dict(name, tri(n,3,3) BED coords, extruder, subtype)], plate)
"""
import zipfile, uuid, numpy as np
from pathlib import Path
REPO3MF = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/src/AirbusA380-P2S.3mf")
# N9 P1 'Fuselage' object settings (model_settings.config object id 8), verbatim
P1_SETTINGS = dict(brim_type="outer_only", brim_width="5", elefant_foot_compensation="0.05", enable_support="1",
                   extruder="1", support_on_build_plate_only="1", support_remove_small_overhang="0",
                   support_top_z_distance="0.24", support_type="tree(auto)", wall_loops="3")

def _mesh(tri):
    v, inv = np.unique(np.asarray(tri, np.float64).reshape(-1, 3).round(6), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return v, f

def write(out, objects, plate_names, settings_override=None):
    zi = zipfile.ZipFile(REPO3MF)
    meshes, comps, items, cfg_obj, plates = [], [], [], [], {}
    mid = 1; oid = 1000; ident = 500
    for o in objects:
        allv = np.concatenate([np.asarray(p["tri"]).reshape(-1, 3) for p in o["parts"]])
        c = (allv.min(0)+allv.max(0))/2; c[2] = allv[:, 2].min()      # object origin: bbox centre, z min
        clines, plines = [], []
        for p in o["parts"]:
            v, f = _mesh(p["tri"]); v = v-c
            vs = "".join('     <vertex x="%.6f" y="%.6f" z="%.6f"/>\n' % tuple(q) for q in v)
            fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in f)
            typ = "model" if p.get("subtype", "normal_part") == "normal_part" else "other"
            meshes.append('  <object id="%d" p:UUID="%s" type="%s">\n   <mesh>\n    <vertices>\n%s    </vertices>\n    <triangles>\n%s    </triangles>\n   </mesh>\n  </object>\n' % (mid, uuid.uuid4(), typ, vs, fs))
            clines.append('    <component p:path="/3D/Objects/object_1.model" objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n' % (mid, uuid.uuid4()))
            plines.append('    <part id="%d" subtype="%s">\n      <metadata key="name" value="%s"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="source_file" value="%s.stl"/>\n      <metadata key="source_object_id" value="0"/>\n      <metadata key="source_volume_id" value="0"/>\n%s%s      <mesh_stat face_count="%d" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n'
                          % (mid, p.get("subtype", "normal_part"), p["name"], p["name"], ("" if p.get("extruder", 1) is None else '      <metadata key="extruder" value="%s"/>\n' % p.get("extruder", 1)),
                             "".join('      <metadata key="%s" value="%s"/>\n' % kv for kv in p.get("settings", {}).items()), len(f)))
            mid += 1
        comps.append('  <object id="%d" p:UUID="%s" type="model">\n   <components>\n%s   </components>\n  </object>\n' % (oid, uuid.uuid4(), "".join(clines)))
        items.append('  <item objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f" printable="1"/>\n' % (oid, uuid.uuid4(), *c))
        st = dict(P1_SETTINGS); st.update(o.get("settings", {}))
        cfg_obj.append('  <object id="%d">\n    <metadata key="name" value="%s"/>\n%s%s  </object>\n' % (
            oid, o["name"], "".join('    <metadata key="%s" value="%s"/>\n' % kv for kv in st.items()), "".join(plines)))
        plates.setdefault(o.get("plate", 1), []).append((oid, ident)); ident += 1; oid += 1
    hdr = '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="Application">BambuStudio-02.09.01.70</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
    objm = hdr+" <resources>\n"+"".join(meshes)+" </resources>\n <build/>\n</model>\n"
    top = hdr+" <resources>\n"+"".join(comps)+" </resources>\n <build>\n"+"".join(items)+" </build>\n</model>\n"
    pl = ""
    for k in sorted(plates):
        pl += ('  <plate>\n    <metadata key="plater_id" value="%d"/>\n    <metadata key="plater_name" value="%s"/>\n    <metadata key="locked" value="false"/>\n'
               '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n    <metadata key="filament_maps" value="1 1 1 1"/>\n' % (k, plate_names.get(k, "P%d" % k)))
        for o, i in plates[k]:
            pl += '    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="%d"/>\n    </model_instance>\n' % (o, i)
        pl += "  </plate>\n"
    cfg = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'+"".join(cfg_obj)+pl+"  <assemble>\n  </assemble>\n</config>\n"
    ps = zi.read("Metadata/project_settings.config")
    if settings_override:
        import json; d = json.loads(ps); d.update(settings_override); ps = json.dumps(d, indent=4).encode()
    rels3d = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    rels = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr("[Content_Types].xml", zi.read("[Content_Types].xml"))
        zo.writestr("_rels/.rels", rels)
        zo.writestr("3D/3dmodel.model", top)
        zo.writestr("3D/_rels/3dmodel.model.rels", rels3d)
        zo.writestr("3D/Objects/object_1.model", objm)
        zo.writestr("Metadata/model_settings.config", cfg)
        zo.writestr("Metadata/project_settings.config", ps)
    return out
