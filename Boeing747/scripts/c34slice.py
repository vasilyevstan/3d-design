"""C34: edit support recipes only, in a cache-free B0 project or the C33 model frame.
L3 selected: prepare(BASE_P1, INPUT_P1, {1:4}); prepare(BASE_P3, INPUT_P3, {3:3}).
"""
import hashlib
import json
import os
from pathlib import Path
import re
import zipfile
from xml.etree import ElementTree as ET

import numpy as np
import trimesh
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("C31_K", "1.25")
os.environ.setdefault("C31_BASE_GEO", str(ROOT/"data/geometry.json"))
import c30geo as G
import c31m3f as X
import c34blocks as B

CFG = "Metadata/model_settings.config"
MAIN = "3D/3dmodel.model"
FORE = "Fuselage_Fore"
WINGS = ("Wing_L", "Wing_R")
LOG = json.loads((ROOT/"data/slice_c31.json").read_text())
GEO = json.loads(Path(os.environ["C31_BASE_GEO"]).read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def frame(name):
    a = LOG["layout"][name]
    return np.array(a["rot"]), np.array(a["offset"])+[0., 2.5 if name in WINGS else 0., 0.]


def bed(solid, name):
    v, f = G.mesh_arrays(solid)
    rot, off = frame(name)
    return v@rot.T+off, f


def mesh(v, f):
    verts = "".join(f'<vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>\n' for x,y,z in v)
    tris = "".join(f'<triangle v1="{i}" v2="{j}" v3="{k}"/>\n' for i,j,k in f)
    return f"<mesh>\n<vertices>\n{verts}</vertices>\n<triangles>\n{tris}</triangles>\n</mesh>"


def replace(files, path, expression, transform):
    text = files[path].decode()
    block, = re.findall(expression, text, re.S)
    files[path] = text.replace(block, transform(block), 1).encode()


def local_blocker(fv, socket, part, opened, inpart=None):
    solid, boxes = B.fore(fv, G.S*8, 0., socket, opened, inpart)
    assert boxes == LOG["p1_blockers"]["gear_socket_bbox"]
    v, f = bed(solid, FORE)
    # slice_c31.add_object floors modifier vertices before writing the binary
    # STL. Studio centres float32 vertices on STL import and on 3MF reload.
    v[:, 2] = v[:, 2].clip(0.)
    v = v.astype(np.float32)
    center = np.zeros(3)
    for _ in range(2):
        delta = (v.max(0).astype(float)+v.min(0))/2
        center += delta
        v -= delta.astype(np.float32)
    assert np.max(abs(center-part["T"][3])) < 1.e-5
    return np.array([[float(f"{x:.9g}") for x in row] for row in v]), f


def registered(a, b):
    vol = lambda m: trimesh.Trimesh(*m, process=False).volume
    dx = max(cKDTree(t).query(u)[0].max() for t,u in ((a[0],b[0]),(b[0],a[0])))
    dv = abs(vol(a)-vol(b))
    return bool(dv <= .01 and dx <= .005), float(dv), float(dx)


def cut(files, src, obj, tight=False):
    part, = [p for p in obj["comps"] if p["part"] == FORE+"-blocker_1"]
    assert part["subtype"] == "support_blocker"
    with zipfile.ZipFile(src) as z:
        baseline = X.read_part(z, part["path"], part["cid"])
    fv = np.vstack([trimesh.load(ROOT/"stl"/p["stl"], process=False).vertices
                    for p in GEO["parts"][FORE]])
    socket = B.stand(GEO)[0]
    original = local_blocker(fv, socket, part, False)
    ok, dv, dx = registered(baseline, original)
    shifted = (original[0]+[.02, 0., 0.], original[1])
    assert ok and not registered(baseline, shifted)[0], (dv, dx)
    print(f"GATE REG PASS delta V {dv:.9f} mm3 max vertex {dx:.9f} mm / NEGATIVE CONTROL OK +.02 X")
    inpart = {} if tight else None
    v, f = local_blocker(fv, socket, part, True, inpart)
    if tight:
        LOG["p1_blockers"]["wing_socket_inpart"] = inpart
    assert not registered(baseline, (v,f))[0]
    cid = part["cid"]
    replace(files, part["path"], fr'<object id="{cid}"[^>]*>.*?</object>',
            lambda b: re.sub("<mesh>.*?</mesh>", mesh(v,f), b, flags=re.S))
    replace(files, CFG, fr'<part id="{cid}"[^>]*>.*?</part>',
            lambda b: re.sub(r'face_count="\d+"', f'face_count="{len(f)}"', b))
    print("P1 changed blocker", len(v), len(f), "V", trimesh.Trimesh(v,f,process=False).volume)


def add_enforcer(files, obj, xyz, faces, cid, name):
    # Share the first panel component's transform; no renumbering of
    # existing resources, so the remaining mesh blocks can be byte-tested.
    part = obj["comps"][0]
    local = X.from_bed(xyz, part["T"], obj["T"], obj["org"])
    assert np.max(abs(X.to_bed(local, part["T"], obj["T"], obj["org"])-xyz)) < 1e-7
    assert f'objectid="{cid}"' not in files[MAIN].decode()
    token = f'{cid:08x}'
    resource = (f'<object id="{cid}" p:UUID="{token}-81cb-4c03-9d28-80fed5dfa1dc" '
                f'type="other">{mesh(local,faces)}</object>')
    replace(files, part["path"], "</resources>", lambda b: resource+"\n"+b)
    first = part["cid"]
    def append_component(block):
        template, = re.findall(fr'<component [^>]*objectid="{first}"[^>]*/>', block)
        line = template.replace(f'objectid="{first}"', f'objectid="{cid}"')
        line = re.sub('p:UUID="[^"]+"', f'p:UUID="{token}-b206-40ff-9872-83e8017abed1"', line)
        return block.replace("</components>", line+"\n   </components>")
    def append_part(block):
        template, = re.findall(fr'<part id="{first}"[^>]*>.*?</part>', block, re.S)
        matrix, = re.findall('<metadata key="matrix" [^>]*/>', template)
        xml = (f'<part id="{cid}" subtype="support_enforcer">\n'
               f'<metadata key="name" value="{name}"/>\n{matrix}\n'
               f'<mesh_stat face_count="{len(faces)}" edges_fixed="0" degenerate_facets="0" '
               'facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n</part>\n')
        return block.replace("</object>", xml+"</object>")
    replace(files, MAIN, fr'<object id="{obj["oid"]}"[^>]*>.*?</object>', append_component)
    replace(files, CFG, fr'<object id="{obj["oid"]}">.*?</object>', append_part)
    print(name, "bed bounds", xyz.min(0), xyz.max(0))


def pad(name, trial):
    i = WINGS.index(name)
    v,f = bed(B.pair(180.,193.,72.80,78.40,27.60,29.60)[i], name)
    if trial in (2,3):
        # Clip the original tilted prism to M1's Z1.88 deep field (+1 mm).
        y0, y1 = ((22.61017276,26.25017276),(148.75017276,152.53017276))[i]
        crop = G.box(59.83017276,65.61017276,y0-1.,y1+1.,-5.,5.)
        v,f = G.mesh_arrays(G.from_arrays(v,f) ^ crop)
    return v,f


def prepare(src, dst, trials):
    with zipfile.ZipFile(src) as z:
        files = {k:z.read(k) for k in z.namelist()}
    for k, trial in sorted(trials.items()):
        assert k in (1,3) and (trial in (1,2,3) or (k==1 and trial==4))
        objects = {o["name"]:o for o in X.plate_objects(src,k)}
        if k == 1:
            cut(files, src, objects[FORE], trial>=3)
            if trial == 4:
                inpart = LOG["p1_blockers"]["wing_socket_inpart"]
                for i,ring in enumerate(B.padring(inpart)):
                    add_enforcer(files,objects[FORE],*bed(ring,FORE),1200+i,
                                 FORE+"_padring_"+B.MAINS[i])
            if trial == 2:
                for i, w in enumerate(B.windows(8*G.S)):
                    add_enforcer(files, objects[FORE], *bed(w,FORE), 1100+i, FORE+"_window_"+WINGS[i])
        else:
            for i,name in enumerate(WINGS):
                obj = objects[name]
                def enable(block):
                    key = 'key="enable_support" value="0"'
                    assert block.count(key) == 1
                    if trial==3:
                        # B0 replay.patch semantics. The project has -1; neither
                        # wing originally has an explicit expansion override.
                        head,sep,rest = block.partition("<part ")
                        assert sep and 'key="raft_first_layer_expansion"' not in head
                        block = head+'<metadata key="raft_first_layer_expansion" value="0"/>\n    '+sep+rest
                    return block.replace(key, 'key="enable_support" value="1"')
                replace(files, CFG, fr'<object id="{obj["oid"]}">.*?</object>', enable)
                add_enforcer(files, obj, *pad(name,trial), 1300+i, name+"_seat")
    with zipfile.ZipFile(dst, "x", zipfile.ZIP_DEFLATED) as z:
        for path, blob in files.items():
            z.writestr(path,blob)
    for k in trials:
        before, after = X.plate_objects(src,k), X.plate_objects(dst,k)
        assert [o["name"] for o in before] == [o["name"] for o in after]
        with zipfile.ZipFile(src) as z:
            for a,b in zip(before,after):
                assert np.array_equal(a["T"],b["T"])
                for p,q in zip(a["comps"],b["comps"]):
                    assert p["part"] == q["part"] and np.array_equal(p["T"],q["T"])
                    if p["part"] != FORE+"-blocker_1":
                        block, = re.findall(fr'<object id="{p["cid"]}"[^>]*>.*?</object>'.encode(),
                                            z.read(p["path"]), re.S)
                        assert files[p["path"]].count(block)==1
    return sha(dst.read_bytes())
