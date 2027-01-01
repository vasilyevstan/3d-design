#!/usr/bin/env python3
"""N15 F8 P1F forward spar mouths (N15-lead-final.md F8): mouths() adds the mouth-backing objects to a P1F slicer input.
Masks (body frame, both sides): m1 X 119.2-127.8 |Y| 16.3-18.7 Z 19.8-20.8 (permanent-edit crop); m2 same X/Y, Z 17.00-20.80
(sacrificial pad object mask); m3 X 119.60-126.84 |Y| 19.40-21.75 Z 20.10-20.25 (support-only blocker mask).
Options in order (the first that passes every gate wins):
  enforcer : a support_enforcer part filling m1 per side, per-object support_top_z_distance 0.24 and support_on_build_plate_only 1 kept.
  pad      : (option 2) a modelled removable pad per mouth inside m2 (side gaps, roof air, two 0.45 rails) - built by --pad.
Called from p1f_patch.py (--mouths OPTION) or stand-alone: p1f_mouths.py IN.3mf OUT.3mf OPTION
Plate Z = body Z - 8.2752075."""
import sys, re, json, zipfile, uuid, hashlib, numpy as np
from pathlib import Path

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
spec = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]
RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"])
C = np.array(json.load(open(RR / "n13/air/p1f/run1/pocket-info.json"))["C"])
MASKS = {"m1": dict(x=(119.2, 127.8), y=(16.3, 18.7), z=(19.8, 20.8)),
         "m2": dict(x=(119.2, 127.8), y=(16.3, 18.7), z=(17.00, 20.80)),
         "m3": dict(x=(119.60, 126.84), y=(19.40, 21.75), z=(20.10, 20.25))}
def body_to_local(p): return np.asarray(p) @ RB + OFF - C
def boxes(m):
    """both sides of mask m as (side, xr, yr, zr) in body frame"""
    b = MASKS[m]; return [("R", b["x"], b["y"], b["z"]), ("L", b["x"], (-b["y"][1], -b["y"][0]), b["z"])]
def box_mesh(xr, yr, zr):
    V = np.array([[x, y, z] for x in xr for y in yr for z in zr], float)
    F = [(0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5)]
    return V, np.array(F)
def mesh_xml(V, F):
    L = body_to_local(V)
    vs = "".join('     <vertex x="%.6f" y="%.6f" z="%.6f"/>\n' % tuple(q) for q in L)
    fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in F)
    return "    <vertices>\n%s    </vertices>\n    <triangles>\n%s    </triangles>\n" % (vs, fs)


def add_parts(src, dst, parts):
    """parts: list of (name, subtype, V_body, F, extra_metadata dict). Appends objects to object_1.model, components to the
    assembly object 1000, and part entries in model_settings.config. Every other byte stays as in src."""
    zin = zipfile.ZipFile(src); OBJ = zin.read("3D/Objects/object_1.model").decode(); TOP = zin.read("3D/3dmodel.model").decode()
    CFG = zin.read("Metadata/model_settings.config").decode()
    nid = max(int(x) for x in re.findall(r'<object id="(\d+)"', OBJ)) + 1
    objs, comps, cfgp = [], [], []
    for name, sub, V, F, meta in parts:
        typ = "other" if sub != "normal_part" else "model"
        objs.append('  <object id="%d" p:UUID="%s" type="%s">\n   <mesh>\n%s   </mesh>\n  </object>\n' % (nid, uuid.uuid4(), typ, mesh_xml(V, F)))
        comps.append('    <component p:path="/3D/Objects/object_1.model" objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n' % (nid, uuid.uuid4()))
        md = "".join('      <metadata key="%s" value="%s"/>\n' % kv for kv in meta.items())
        cfgp.append('    <part id="%d" subtype="%s">\n      <metadata key="name" value="%s"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                    '      <metadata key="source_file" value="%s.stl"/>\n      <metadata key="source_object_id" value="0"/>\n      <metadata key="source_volume_id" value="0"/>\n%s'
                    '      <mesh_stat face_count="%d" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n'
                    % (nid, sub, name, name, md, len(F)))
        nid += 1
    # the object file uses "   <mesh>" indentation inside objects; match the existing style
    m = re.search(r'\n( *)<mesh>', OBJ); ind = m.group(1) if m else "   "
    objs = [o.replace("   <mesh>", ind + "<mesh>").replace("   </mesh>", ind + "</mesh>") for o in objs]
    i = OBJ.rindex("</resources>"); OBJ2 = OBJ[:i] + "".join(objs) + OBJ[i:]
    i = TOP.index("   </components>"); TOP2 = TOP[:i] + "".join(comps) + TOP[i:]
    i = CFG.index("  </object>"); CFG2 = CFG[:i] + "".join(cfgp) + CFG[i:]
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            d = {"3D/Objects/object_1.model": OBJ2, "3D/3dmodel.model": TOP2, "Metadata/model_settings.config": CFG2}.get(it.filename)
            zo.writestr(it.filename, d.encode() if d is not None else zin.read(it.filename))
    return nid - len(parts)


def add_object(src, dst, name, V, F, meta, oid=1001, ident=501):
    """append one separate printable object (own build item at the host's placement, own model_instance on plate 1)"""
    zin = zipfile.ZipFile(src); OBJ = zin.read("3D/Objects/object_1.model").decode(); TOP = zin.read("3D/3dmodel.model").decode()
    CFG = zin.read("Metadata/model_settings.config").decode()
    nid = max(int(x) for x in re.findall(r'<object id="(\d+)"', OBJ)) + 1
    m = re.search(r'\n( *)<mesh>', OBJ); ind = m.group(1) if m else "   "
    xml = mesh_xml(V, F)
    i = OBJ.rindex("</resources>")
    OBJ2 = OBJ[:i] + '  <object id="%d" p:UUID="%s" type="model">\n%s<mesh>\n%s%s</mesh>\n  </object>\n' % (nid, uuid.uuid4(), ind, xml, ind) + OBJ[i:]
    tr = re.search(r'<item objectid="1000"[^>]*transform="([^"]+)"', TOP).group(1)
    obj = (' <object id="%d" p:UUID="%s" type="model">\n   <components>\n    <component p:path="/3D/Objects/object_1.model" objectid="%d" '
           'p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n ' % (oid, uuid.uuid4(), nid, uuid.uuid4()))
    i = TOP.index("</resources>"); TOP2 = TOP[:i] + obj + TOP[i:]
    i = TOP2.index("</build>"); TOP2 = TOP2[:i] + ' <item objectid="%d" p:UUID="%s" transform="%s" printable="1"/>\n ' % (oid, uuid.uuid4(), tr) + TOP2[i:]
    md = "".join('    <metadata key="%s" value="%s"/>\n' % kv for kv in meta.items())
    ob = ('  <object id="%d">\n    <metadata key="name" value="%s"/>\n%s    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="%s"/>\n'
          '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="source_file" value="%s.stl"/>\n'
          '      <metadata key="source_object_id" value="0"/>\n      <metadata key="source_volume_id" value="0"/>\n      <metadata key="extruder" value="1"/>\n'
          '      <mesh_stat face_count="%d" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n  </object>\n'
          % (oid, name, md, nid, name, name, len(F)))
    i = CFG.index("  <plate>"); CFG2 = CFG[:i] + ob + CFG[i:]
    inst = ('    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="%d"/>\n    </model_instance>\n' % (oid, ident))
    i = CFG2.index("  </plate>"); CFG2 = CFG2[:i] + inst + CFG2[i:]
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            d = {"3D/Objects/object_1.model": OBJ2, "3D/3dmodel.model": TOP2, "Metadata/model_settings.config": CFG2}.get(it.filename)
            zo.writestr(it.filename, d.encode() if d is not None else zin.read(it.filename))


PAD = dict(gap=0.13, top=20.3553, rail_w=0.45, rail_top=17.4752, floor=17.128, y=(16.30, 18.60), rail_x_in=0.55, layer=0.12)
def channel_air(src, side):
    """XZ air section of the host white in m2 (the spar channel is prismatic along Y between |Y| 16.3 and the skin): per-Y slices
    every 0.10 intersected. Returns a shapely polygon in (x, z)."""
    import manifold3d as M, shapely
    from shapely.geometry import Polygon, box
    from shapely import affinity
    X = zipfile.ZipFile(src).read("3D/Objects/object_1.model").decode()
    b = re.search(r'<object id="1"[^>]*>(.*?)</object>', X, re.S).group(1)
    V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b), float)
    Fm = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
    with np.errstate(all="ignore"): Vb = (V + C - OFF) @ RB.T
    W = M.Manifold(M.Mesh64(vert_properties=Vb, tri_verts=Fm.astype(np.uint64)))
    out = {}
    for side_, s in (("R", 1), ("L", -1)):
        if side not in (side_, "both"): continue
        clip = M.Manifold.cube([16, 14, 10]).translate([115.5, (10 if s > 0 else -24), 14.5]); m = (W ^ clip).rotate([90, 0, 0])
        def cs(c):
            g = Polygon()
            for r in c.to_polygons(): g = g.symmetric_difference(Polygon(r).buffer(0))
            return g
        reg = box(118.5, 16.9, 128.6, 21.0); inter = None
        for y in np.arange(PAD["y"][0], PAD["y"][1] + 1e-9, 0.10):
            P = affinity.scale(cs(m.slice(float(s * y))), 1, -1, origin=(0, 0)); air = reg.difference(P)
            a = max(getattr(air, "geoms", [air]), key=lambda g: g.area); inter = a if inter is None else inter.intersection(a)
        out[side_] = inter
    return out


def pad_mesh(air, side):
    """stair-step pad on the deposited layer grid (plate z = 0.20 + 0.12 k; body = plate + 8.2752075): per layer the air X-interval
    over the slab, inset PAD gap per side; two 0.45 rails on the floor; Y 16.30..18.60 (flush with the mouth face); returns V, F, info"""
    import manifold3d as M
    from shapely.geometry import box
    s = 1 if side == "R" else -1; DZ = 8.2752075
    tops = [0.20 + 0.12 * k + DZ for k in range(200)]
    tops = [t for t in tops if t - PAD["layer"] >= PAD["rail_top"] - 1e-4 and t <= PAD["top"] + 1e-4]
    y0, y1 = PAD["y"]; ys = (y0, y1) if s > 0 else (-y1, -y0)
    parts, rows = [], []
    for t in tops:
        b = t - PAD["layer"]; sl = None
        for zz in np.linspace(b, t, 7):
            l = air.intersection(box(110, zz - 1e-5, 135, zz + 1e-5))
            iv = (l.bounds[0], l.bounds[2]); sl = iv if sl is None else (max(sl[0], iv[0]), min(sl[1], iv[1]))
        x0, x1 = max(sl[0] + PAD["gap"], MASKS["m2"]["x"][0]), min(sl[1] - PAD["gap"], MASKS["m2"]["x"][1])   # m2 is never widened (aft gap > 0.16 where the wall is beyond 127.93: disclosed)
        rows.append((round(b, 4), round(t, 4), round(x0, 4), round(x1, 4), round(x0 - sl[0], 4), round(sl[1] - x1, 4)))
        parts.append(M.Manifold.cube([x1 - x0, ys[1] - ys[0], t - b]).translate([x0, ys[0], b]))
    # rails: X from the lowest pad row edges inward
    x0r, x1r = rows[0][2] + PAD["rail_x_in"], rows[0][3] - PAD["rail_x_in"] - PAD["rail_w"]
    rails = [(x0r, x0r + PAD["rail_w"]), (x1r, x1r + PAD["rail_w"])]
    for xa, xb in rails:
        parts.append(M.Manifold.cube([xb - xa, ys[1] - ys[0], PAD["rail_top"] - PAD["floor"]]).translate([xa, ys[0], PAD["floor"]]))
    m = M.Manifold.batch_boolean(parts, M.OpType.Add)
    mm = m.to_mesh64(); V = np.asarray(mm.vert_properties)[:, :3]; F = np.asarray(mm.tri_verts)
    return V, F, dict(rows=rows, rails=rails, y=ys, volume=m.volume(), bounds=np.round(m.bounding_box(), 4).tolist(), genus=m.genus(), bodies=len(m.decompose()))


def mouths(src, dst, option):
    info = dict(option=option, masks=MASKS, src=str(src), src_sha256=hashlib.sha256(Path(src).read_bytes()).hexdigest())
    if option == "enforcer":
        parts = []
        for side, xr, yr, zr in boxes("m1"):
            V, F = box_mesh(xr, yr, zr); parts.append(("Enforcer-mouth-" + side, "support_enforcer", V, F, {"extruder": "1"}))
        cfg = zipfile.ZipFile(src).read("Metadata/model_settings.config").decode()
        tz = re.search(r'key="support_top_z_distance" value="([^"]+)"', cfg).group(1); bp = re.search(r'key="support_on_build_plate_only" value="([^"]+)"', cfg).group(1)
        assert tz == "0.24" and bp == "1", (tz, bp)
        info["object_settings"] = dict(support_top_z_distance=tz, support_on_build_plate_only=bp)
        info["first_new_object"] = add_parts(src, dst, parts)
        info["parts"] = [p[0] for p in parts]
    elif option in ("pad", "pad-part"):
        AIR = channel_air(src, "both"); info["pad_spec"] = PAD; info["pads"] = {}
        cur = src; tmp = []
        for k, side in enumerate(("R", "L")):
            V, F, pi = pad_mesh(AIR[side], side)
            b = np.array(pi["bounds"]).reshape(2, 3); mk = MASKS["m2"]
            assert b[0, 0] >= mk["x"][0] and b[1, 0] <= mk["x"][1] and abs(b[:, 1]).min() >= mk["y"][0] - 1e-6 and abs(b[:, 1]).max() <= mk["y"][1] + 1e-6 \
                and b[0, 2] >= mk["z"][0] and b[1, 2] <= mk["z"][1], "STOP: pad outside m2 %s" % b.tolist()
            assert pi["bodies"] == 1
            if option == "pad":
                nxt = Path(dst).with_suffix(".tmp%d.3mf" % k) if k == 0 else Path(dst)
                add_object(cur, nxt, "Mouth-pad-" + side, V, F, {"extruder": "1", "enable_support": "0"}, oid=1001 + k, ident=501 + k)
                if k == 0: tmp.append(nxt)
                cur = nxt
            else:
                info.setdefault("_parts", []).append(("Mouth-pad-" + side, "normal_part", V, F, {"extruder": "1"}))
            pi["air_section_bounds"] = np.round(AIR[side].bounds, 4).tolist(); info["pads"][side] = pi
            import trimesh; trimesh.Trimesh(V, F).export(Path(dst).parent / ("pad-%s.stl" % side))
        for t in tmp: t.unlink()
        if option == "pad-part":
            # a separate 3MF object is dropped onto the bed by Bambu (CLI: "gcode path conflicts found between Mouth-pad-R and
            # MERIDIAN380-fore"); the pad goes in as its own white normal_part volume of the P1F object: host mesh bytes unchanged
            pp = info.pop("_parts"); info["first_new_object"] = add_parts(src, dst, pp); info["parts"] = [q[0] for q in pp]
    else:
        raise SystemExit("option %s: not built here" % option)
    info["dst_sha256"] = hashlib.sha256(Path(dst).read_bytes()).hexdigest()
    return info


if __name__ == "__main__":
    src, dst, opt = sys.argv[1:4]
    I = mouths(src, dst, opt)
    json.dump(I, open(Path(dst).with_suffix(".mouths.json"), "w"), indent=1)
    print(json.dumps(I))
