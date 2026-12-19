"""Isolated W1/B1 whole-truck coupons. Millimetres; local P2S slicing only.

  python coupon_main_repair.py slice NEW_DIR W1 --baseline RUN10/W1
  python coupon_main_repair.py audit DIR

The run10 machine, filament, global process and fixture arrangement are inputs.
No nose amendments to the section, F4 or repeat gates are imported.
"""
import argparse
from collections import defaultdict
import hashlib
import itertools
import json
import math
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import manifold3d as m
import numpy as np
import shapely as sh
import trimesh
from scipy.spatial import cKDTree

import coupon_wheels as cw
from coupon_paths import parse_gcode, rr
from coupon_positive import Gate, band, link_issued_moves, load_parts, register, section, shadow
from coupon_slice import BS, PATCH


UNITS = {"W1": "wing", "B1": "body"}
SHA = lambda b: hashlib.sha256(b).hexdigest()
P5 = {
    "none": {},
    "classic": {"wall_generator": "classic", "wall_loops": "2"},
    "classic3": {"wall_generator": "classic", "wall_loops": "3"},
    "arachne": {"wall_generator": "arachne", "wall_loops": "2", "min_bead_width": "75%",
                "wall_transition_length": "50%", "wall_transition_angle": "10",
                "wall_transition_filter_deviation": "15%"},
}
BASE_TYRE = cw.tyre


def dump(p, obj):
    p.write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n")


def obj(p):
    return json.loads(p.read_bytes())


def circ(r, n):
    return [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for i in range(n)]


def rect(x, y):
    return m.CrossSection.square((2*x, 2*y), True)


def zlo(k):
    return 0. if k == 1 else (20+12*(k-2))/100


def hub(r, w, mouth, depth, lip, side):
    if not lip and depth == .30:
        return BASE_TYRE(r, w, mouth, side)
    # Turn exactly the original R.25 shoulder. Only the subtractive recess differs.
    p = [(0, -w/2)]
    for sign in (-1, 1):
        for i in range(13):
            a = (12-i if sign < 0 else i)*math.pi/24
            p.append((r-.25+.25*math.cos(a), sign*(w/2-.25+.25*math.sin(a))))
    blank = cw.C([p+[(0, w/2)]]).revolve(120)
    bore = m.Manifold.cylinder(depth+.02, mouth/2, mouth/2, 80).translate((0, 0, w/2-depth))
    if lip:
        bore += m.Manifold.cylinder(lip+.01, mouth/2, mouth/2+lip+.01, 80).translate((0, 0, w/2-lip))
    if side < 0:
        bore = bore.mirror((0, 0, 1))
    return (blank-bore).rotate((-90, 0, 0))


def keeper(cx):
    member = cw.box(cx-3.1, -1.7, 0, 6.2, 3.4, .55)
    for y in (-1.65, .80):
        member += cw.box(cx-3.1, y, .52, 6.2, .85, 1)-cw.prism(circ(.90, 80), 1., cx, y+.425, 1.52)
    return member


def boss(w, mask, t, control, grid_fix=False, cut_wall=False, flat_roof=False):
    x, _, h = w["axis_origin"]
    y = (w["pitch"]-w["width"]-.60)/2
    rx, ry = .95, .96  # original +0.35 running; +0.36 vertical on the .12 grid
    poly = [(rx*math.cos(j*math.pi/64), ry*math.sin(j*math.pi/64)) for j in range(48, 145)]
    race = cw.C([poly+[(0, ry*math.sqrt(2))]])
    make = lambda q, width: q.extrude(width).rotate((90, 0, 0)).translate((0, width/2, h))
    through = make(race, 2*y+.10)
    old_outer = make(race.offset(.55, circular_segments=80), 2*y)
    original = mask.translate((-x, 0, 0))
    def half(s):
        b = s.bounds()
        return max(abs(b[0]), abs(b[2])) if not s.is_empty() else 0.
    floor = h-ry-.55
    rows = []
    for k in range(3, 35):
        lo, hi = zlo(k), zlo(k+1)
        slab = band(original, lo, hi)
        a = 0 if slab.is_empty() else half(slab.project())
        # A tangent inside the slab and the apex need both extrema, not just
        # a midplane cut. Steady running slabs keep the exact ruled bore.
        d = a-min(half(original.slice(lo)), half(original.slice(hi))) if a else 0.
        old = half(old_outer.slice((lo+hi)/2))
        cut=a+(.05 if d>.02 else 0)
        rows.append(dict(k=k, lo=lo, hi=hi, a=a, delta=d, tangent=d>.02, old=old, cut=cut,
                         X=max(old, (cut if cut_wall else a)+t) if a else old))
    bore_rows = [r for r in rows if r["a"]]
    first, last = bore_rows[0]["k"], bore_rows[-1]["k"]
    contact = h+(.35*math.sqrt(2))+.60/math.sqrt(2)
    roof = next(r["lo"] for r in bore_rows if r["lo"] >= contact+.12 and 2*half(original.slice(r["lo"]))>=.30)
    rows = [r for r in rows if r["k"] <= last+2]
    for i in range(len(rows)-2, -1, -1):
        rows[i]["X"] = max(rows[i]["X"], rows[i+1]["X"]-.12)  # D2 45°, not G=.15
    for i, row in enumerate(rows):
        if row["k"] > last:
            row["X"] = max(row["X"], rows[i-1]["X"]-.12)
    cap = w["radius"]-.05
    assert max(r["X"] for r in rows) <= cap+1e-8
    bounds = {r["k"]:r["lo"] for r in rows} | {rows[-1]["k"]+1:rows[-1]["hi"]}
    if grid_fix:
        # A binary STL cannot store e.g. 1.04 mm. At an expanding cut store
        # its boundary AT OR ABOVE the decimal grid; at a shrinking cut, AT
        # OR BELOW. Otherwise the next, wider slot enters the previous slab
        # for ~4e-8 mm and its entire width projects into that slab. Apply to
        # the actual host AND mask, no epsilon change in the audit.
        for before, after in zip(rows, rows[1:]):
            z=after["lo"]; at=np.float32(z)
            before_cut=before["cut"] if before["tangent"] else half(original.slice(z))
            after_cut=after["cut"] if after["tangent"] else half(original.slice(z))
            if after_cut>before_cut and float(at)<z: at=np.nextafter(at,np.float32(np.inf))
            if after_cut<before_cut and float(at)>z: at=np.nextafter(at,np.float32(-np.inf))
            bounds[after["k"]]=float(at)
    chunks, cutters = [], []
    for row in rows:
        k, a, X = (row[n] for n in ("k","a","X"))
        lo,hi=bounds[k],bounds[k+1]
        row.update(physical_lo_mm=lo,physical_hi_mm=hi)
        bottom = max(lo, floor)
        face = rect(X, y)
        if not a:
            face = face.offset(-.30, m.JoinType.Round, 2, 64).offset(.30, m.JoinType.Round, 2, 64)
        chunks.append(face.extrude(hi-bottom).translate((0, 0, bottom)))
        # Main axle's first eligible deposited layer starts at 1.28. A floor
        # through L9 (1.16) leaves just L10 empty. The nose's L7 does not.
        if (not a or control == "floor" and row["hi"] <= 1.16 or control == "roof" and k >= last-3
                or flat_roof and row["lo"] >= roof):
            continue
        if row["tangent"]:
            cutters.append(rect(row["cut"], y+.05).extrude(hi-lo).translate((0, 0, lo)))
        else:
            cutters.append(band(through, lo, hi))
    # trim_by_plane can yield 3.5600000000000005 beside an extruded cap at
    # 3.56. Snap both operands to the *same* plane, not overlapping layers:
    # overshooting a terrace even by epsilon defeats a slab-projection test.
    snap = lambda solid: solid.warp_batch(lambda v: np.round(v, 9))
    add = lambda s: m.Manifold.batch_boolean([snap(v) for v in s], m.OpType.Add).simplify(1e-8)
    outer = add([*chunks, old_outer.trim_by_plane((0, 0, 1), bounds[rows[-1]["k"]+1])])
    cutter = add(cutters)
    foot_x, foot_y = (.48, .48) if control == "post" else (.84, .80)
    post = cw.box(-foot_x/2, -foot_y/2, 0, foot_x, foot_y, .32)
    post += cw.box(-.10, -.24, .319, .20, .48, floor+.025-.319)
    true_bore = cutter ^ cw.box(-2, -y, 0, 4, 2*y, 5)
    pin = cw.prism(circ(.60, 8), 2*y+.1, 0, 0, h)
    # This circumscribed disk covers the grown octagon and both independent
    # +/-0.24 vertical translations of the octagon. Check the actual CSG.
    keep = cw.prism(circ(.85/math.cos(math.pi/160), 160), 2*y-.0001, 0, 0, h)
    kvol = (keep-true_bore).volume()
    assert control=="floor" or kvol<1.e-8, kvol
    cheek_R=max(math.hypot(row["X"],z-h) for row in rows if row["a"]
                for z in (row["physical_lo_mm"],row["physical_hi_mm"]))
    assert cheek_R<=cap+1e-8, (cheek_R,cap)
    lo, hi = 0., 1.
    for _ in range(32):
        dz = (lo+hi)/2
        if ((pin.translate((0, 0, dz)) ^ (outer-cutter)).volume() > 1e-10):
            hi = dz
        else:
            lo = dz
    return ((outer+post).translate((x, 0, 0)), cutter.translate((x, 0, 0)),
            (true_bore-pin).translate((x, 0, 0)),
            dict(rows=rows, first=first, last=last, half_length=y, silhouette_max_mm=max(v["X"] for v in rows),cheek_XZ_radius_mm=cheek_R,
                 silhouette_limit_mm=cap, keepout_outside_mm3=kvol, seated_rise_CAD_mm=lo,
                 design_contact_z_mm=contact, D2_flat_grid_z_mm=roof, actual_roof_z_mm=true_bore.bounding_box()[5],
                 post=[foot_x, foot_y], neck=[.20,.48], boss_bottom_mm=floor))


def geometry(args):
    unit, control = UNITS[args.unit], args.control
    t = .55 if control == "cheek" else args.wall
    mouth = 1.65 if control == "hub" else args.diameter
    depth = .20 if args.dish == "shallow" else .30
    lip = .10 if args.dish in ("countersink", "shallow") else 0.
    with patch.object(cw, "tyre", lambda r, w, d, side: hub(r, w, mouth, depth, lip, side)):
        parts, meta = cw.build(unit, .35, retry=True, full=True)
    wheels = meta["wheels"]
    x, _, h = wheels[len(wheels)//2]["axis_origin"]
    pin = cw.prism(circ(.60, 80), 3., x, 0, h+2.6)
    host = cw.box(x-.45, -.40, h+1.54, .9, .8, 1.10)+pin
    parts["fork"], parts["keeper"] = keeper(11), keeper(18)
    new_void, nominal, cuts, details = {}, meta["journal_voids"], [], {}
    for i, wh in enumerate(wheels):
        label = wh["body"]+"_annulus"
        shell, cut, new_void[label], details[wh["body"]] = boss(wh, nominal[label], t, control, args.packed_grid,
                                                                args.cut_wall, args.flat_roof)
        host += shell
        cuts.append(cut)
        if i:
            x0, _, z = wheels[i-1]["axis_origin"]
            host += cw.box(x0, -.5, z-.23, wh["axis_origin"][0]-x0, 1, .46)
    for cut in cuts:
        host -= cut
    parts["host"] = host
    assert host.genus() == len(wheels) and all(len(s.decompose()) == 1 and s.volume() > 0 for s in parts.values()), {
        k:(s.genus(), [(v.volume(), v.bounding_box()) for v in s.decompose()]) for k,s in parts.items()}
    return parts, new_void, nominal, dict(meta, journal_voids={}, main=dict(
        kind=args.unit, control=control, wall_mm=t, wall_datum="actual cut" if args.cut_wall else "design mask",
        packed_directional_grid=args.packed_grid, D2_flat_roof=args.flat_roof, dish_cylinder=mouth, dish_mouth=mouth+2*lip,
        dish_lip=lip, dish_depth=depth, deposited_dish_target=1.65, p5=args.p5, stations=details),
        retention="run10 split fork and keeper; reassemble for fit audit only")


def save_stl(s, path):
    mesh = s.translate((35, 35, 0)).to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=False)
    tri = tm.triangles.astype("float32")
    collapsed = np.any(np.all(tri == np.roll(tri, 1, axis=1), axis=2), axis=1)
    if np.any(collapsed):
        tm.update_faces(~collapsed)
    tm.export(path)
    return int(np.sum(collapsed))


def slice_job(args):
    out, base = args.out.resolve(), args.baseline.resolve()
    name = UNITS[args.unit]+"_whole_truck_keeper_upright"
    assert list(obj(base/"manifest.json")) == [name]
    cfg = obj(base/"objects.json")
    assert len(cfg) == 1 and cfg["1"]["name"] == name
    cfg["1"]["settings"].update(P5[args.p5])
    out.mkdir(parents=True, exist_ok=False)
    for n in ("machine", "filament", "process"):
        shutil.copyfile(base/(n+".json"), out/(n+".json"))
    parts, masks, design, meta = geometry(args)
    (out/"stl").mkdir()
    items, shas, removed = [], {}, {}
    meta["center"], meta["support_enforcers"] = [35, 35], {}
    meta["baseline"] = str(base)
    for w in meta["wheels"]:
        w["axis_origin"] = (np.array(w["axis_origin"])+[35, 35, 0]).tolist()
    for key, group in (("parts", parts), ("journal_voids", masks), ("design_journal_voids", design)):
        meta[key] = {}
        for label, s in group.items():
            path = Path("stl")/(name+"_"+("design_" if key.startswith("design") else "")+label+".stl")
            removed[str(path)] = save_stl(s, out/path)
            meta[key][label] = str(path)
            shas[str(path)] = SHA((out/path).read_bytes())
            if key == "parts":
                items.append(dict(path=str(out/path), count=1, filaments=[1], assemble_index=[1]))
    dump(out/"manifest.json", {name: meta})
    dump(out/"objects.json", cfg)
    dump(out/"plates.json", {"plates":[dict(plate_name="A380 C0-K", need_arrange=False, objects=items)]})
    def cmd(n, *argv):
        with (out/(n+".log")).open("w") as log:
            subprocess.run([str(s) for s in argv], cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True)
    cmd("assemble", BS, "--load-settings", "machine.json;process.json", "--load-filaments", "filament.json",
        "--load-assemble-list", "plates.json", "--arrange", "0", "--orient", "0", "--export-3mf", out/"assembled.3mf")
    cmd("name", sys.executable, PATCH, "assembled.3mf", "candidate.3mf", "objects.json")
    normalized, raw, readback = [], [], []
    for i in (1, 2):
        cmd("slice"+str(i), BS, "--slice", "0", "--export-3mf", out/f"slice{i}.3mf", "candidate.3mf")
        with zipfile.ZipFile(out/f"slice{i}.3mf") as f:
            code = f.read("Metadata/plate_1.gcode")
            raw.append(SHA(code))
            normalized.append(SHA(re.sub(rb"(?im)^;[^\n]*(?:generated on|generated at|generated by.* on |date\s*:)[^\n]*\n",b"",code)))
            root = ET.fromstring(f.read("Metadata/model_settings.config"))
            objects = root.findall("./object")
            assert len(objects) == 1
            d = {v.get("key"):v.get("value") for v in objects[0].findall("metadata")}
            assert d["name"] == name and all(d.get(k) == v for k,v in cfg["1"]["settings"].items()), d
            readback.append(d)
            if i == 1:
                for n in ("plate_1.gcode", "model_settings.config", "slice_info.config"):
                    f.extract("Metadata/"+n, out)
                header = code[:3000].decode(errors="replace").splitlines()[:24]
                tools = re.findall(rb"(?m)^T([0-3])\s*$",code)
    rec = dict(repeat_match=normalized[0]==normalized[1], normalized_payloads=normalized, raw_payloads=raw,
               gcode_sha256=raw[0], candidate_sha256=SHA((out/"candidate.3mf").read_bytes()),
               slice_sha256=[SHA((out/f"slice{i}.3mf").read_bytes()) for i in (1,2)], header=header,
               logical_changes=sum(a!=b for a,b in zip(tools,tools[1:])), stl_sha256=shas,
               collapsed_faces=removed, reopened_object_settings=readback, p5=P5[args.p5],
               baseline_profile_sha256={k:SHA((out/(k+".json")).read_bytes()) for k in ("machine","process","filament")})
    dump(out/"slice_record.json",rec)
    print(out, "REPEAT", rec["repeat_match"], "RAW", raw, flush=True)


def packed(out, archive, spec):
    """Compare every triangle (not just stock names or boxes) in the bed frame."""
    def tr(p, attr):
        if not attr:
            return p
        mat = np.array(list(map(float, attr.split())))
        return p @ mat[:9].reshape(3,3)+mat[-3:]
    results = {}
    with zipfile.ZipFile(out/archive) as f:
        root = ET.fromstring(f.read("3D/3dmodel.model"))
        item, = root.findall("{*}build/{*}item")
        model = root.find("{*}resources/{*}object[@id='%s']" % item.get("objectid"))
        for (n, rel), comp in zip(spec["parts"].items(), model.findall("{*}components/{*}component"), strict=True):
            part = next(v.lstrip("/") for k,v in comp.attrib.items() if k.endswith("}path"))
            geom = ET.fromstring(f.read(part)).find("{*}resources/{*}object[@id='%s']/{*}mesh"%comp.get("objectid"))
            vs = np.array([[float(e.get(k)) for k in "xyz"] for e in geom.findall("{*}vertices/{*}vertex")])
            ts = np.array([[int(e.get(k)) for k in ("v1","v2","v3")] for e in geom.findall("{*}triangles/{*}triangle")])
            got = tr(tr(vs, comp.get("transform")), item.get("transform"))[ts]
            ref = np.asarray(trimesh.load_mesh(out/rel,process=False).triangles)
            assert len(got) == len(ref), (n, len(got), len(ref))
            # Nearest centroid yields a speed-up, not permission to change a
            # face. Check a bijection and all three vertices up to permutation.
            _, idx = cKDTree(ref.mean(axis=1)).query(got.mean(axis=1))
            errors = np.min([np.linalg.norm(got-ref[idx][:,j,:],axis=2).max(axis=1)
                             for j in itertools.permutations(range(3))],axis=0)
            results[n] = dict(triangles=len(got), unique_matches=len(set(idx)), max_error_mm=float(max(errors)))
            assert len(set(idx)) == len(idx) and max(errors)<.001, (n,results[n])
    return results


def frozen(out, s, solids):
    base = Path(s["baseline"])
    bs = next(iter(obj(base/"manifest.json").values()))
    orig, orig_sha = load_parts(base, bs["parts"])
    proofs = {}
    for w in s["wheels"]:
        n = w["body"]
        x,y,h = w["axis_origin"]
        pitch, width = w["pitch"], w["width"]
        dels = (solids[n]-orig[n], orig[n]-solids[n])
        axial = (pitch+width)/2
        allowed = m.Manifold()
        for sign in (-1,1):
            centre = y+sign*(axial-.15)
            allowed += cw.prism(circ(max(.825,s["main"]["dish_mouth"]/2)+.0001,160), .3002, x,centre,h)
        core = cw.box(x-1,y-(pitch-width)/2,.1,2,pitch-width,4)
        proofs[n] = dict(added_removed_mm3=[v.volume() for v in dels],
                         outside_recess_mm3=sum((v-allowed).volume() for v in dels),
                         changed_lane_axle_mm3=sum((v^core).volume() for v in dels))
        assert proofs[n]["outside_recess_mm3"]<1e-5 and proofs[n]["changed_lane_axle_mm3"]<1e-6, proofs[n]
    fixtures = {n: dict(old=orig_sha[n], new=SHA((out/s["parts"][n]).read_bytes())) for n in ("fork","keeper")}
    assert all(v["old"] == v["new"] for v in fixtures.values()), fixtures
    design = {k:[SHA((base/bs["journal_voids"][k]).read_bytes()), SHA((out/p).read_bytes())]
              for k,p in s["design_journal_voids"].items()}
    return dict(rotors=proofs, fixtures=fixtures, design_masks_baseline_new=design)


def chains(beads):
    result = []
    for b in beads:
        if ("wall" not in b.feature.lower() or not result or getattr(b,"predecessor",None) != result[-1][-1].line
                or math.dist(b.path.coords[0],result[-1][-1].path.coords[-1])>.001):
            result.append([])
        result[-1].append(b)
    return result


def loop_legs(groups, roi, length):
    out = []
    for g in groups:
        if any("wall" not in b.feature.lower() for b in g):
            continue
        a = np.asarray(g[0].path.coords[0]); z = np.asarray(g[-1].path.coords[-1])
        seam = float(np.linalg.norm(a-z))
        if seam > g[0].radius+g[-1].radius or not all(roi.buffer(.001).covers(b.path) for b in g):
            continue
        # A local loop must have two DISTINCT, opposed axial legs. Merge
        # collinear variable-width G1 fragments, including a leg split by
        # the seam. The unextruded seam itself is NOT added to leg length.
        legs = []
        for b in g:
            for p,q in zip(list(b.path.coords), list(b.path.coords)[1:]):
                dx,dy = np.subtract(q,p)
                if abs(dy) < 1e-7 or abs(dx)>.10*abs(dy): continue
                x = (p[0]+q[0])/2
                sign = 1 if dy>0 else -1
                match = next((v for v in legs if abs(v["x"]-x)<.025 and v["sign"]==sign),None)
                if match is None:
                    match = dict(x=float(x),sign=sign,span=0.,min_w=2*b.radius); legs.append(match)
                match["span"] += abs(float(dy))
                match["min_w"] = min(match["min_w"],2*b.radius)
        hits = [v for v in legs if v["span"] >= length-2*v["min_w"]-1e-6]
        pairs = [(p,q) for p,q in itertools.combinations(hits,2) if p["sign"]!=q["sign"]
                 and abs(p["x"]-q["x"])>.5*min(p["min_w"],q["min_w"])]
        if pairs:
            out.append(dict(lines=[g[0].line,g[-1].line], seam_mm=rr(seam),
                            legs=[{k:rr(v) for k,v in leg.items()} for leg in pairs[0]]))
    return out


def cheek_post(s, host):
    stations, posts = {}, {}
    for w in s["wheels"]:
        n = w["body"]; x,y,h = w["axis_origin"]
        data = s["main"]["stations"][n]; Y = data["half_length"]; rows=[]
        for r in data["rows"]:
            if not r["a"] or (s["main"].get("D2_flat_roof") and r["lo"]>=data["D2_flat_grid_z_mm"]): continue
            k=r["k"]-1
            # ROI from CAD mask for this station; beam between stations does
            # not count towards cheek fill. On steady slabs use live CAD chord.
            B = [v[0] for v in host.beads[k]]
            g = chains(B)
            for side in (-1,1):
                l,hx = sorted((x+side*r["X"],x))
                roi = sh.box(l,y-Y,hx,y+Y).intersection(host.cad[k])
                if roi.area<1e-7: continue
                length = 2*Y
                elig = [b for b in B if b.path.intersects(roi)]
                lengths = [b.path.intersection(roi).length for b in elig]
                frac = sum(d*b.radius*2 for b,d in zip(elig,lengths))/roi.area
                E = sum(b.volume*d/b.path.length for b,d in zip(elig,lengths))
                loops = loop_legs(g,roi,length)
                rows.append(dict(layer=k+1,side=side,CAD_area_mm2=rr(roi.area),fill_length_times_w=rr(frac),
                                 E_to_CAD=rr(E/(roi.area*host.layers[k].h)),
                                 covered_CAD_fraction=rr(host.inside[k].intersection(roi).area/roi.area),
                                 closed_two_leg=bool(loops), loops=loops))
        stations[n] = dict(count=len(rows),passing=sum(v["closed_two_leg"] and v["fill_length_times_w"]>=.85 for v in rows),
                           min_fill=min(v["fill_length_times_w"] for v in rows),
                           min_E_ratio=min(v["E_to_CAD"] for v in rows),rows=rows)
        # All first-two-layer islands belong to isolated posts; no rotor or
        # neck extrusion credited. Wall centrelines must lie in this foot.
        px,py=data["post"]; roi=sh.box(x-px/2-.001,y-py/2-.001,x+px/2+.001,y+py/2+.001)
        es=[sum(b.volume for b,_,_ in group if roi.covers(b.path)) for group in host.beads[:2]]
        posts[n] = dict(E_mm3=es,CAD_mm3=px*py*.32,ratio=sum(es)/(px*py*.32))
    return stations, posts


def masks_by_owner(spec, solids, layers, bodies):
    records={}
    owners={b.line:k for k,v in bodies.items() for row in v.beads for b,_,_ in row}
    tallest=max(b.height for L in layers for b in L.beads)
    for label,solid in solids.items():
        scope={}
        for k,L in enumerate(layers):
            mask=shadow(band(solid,L.z-L.h+1e-8,L.z-1e-8))
            if mask.is_empty: continue
            mid=section(solid,L.z-L.h/2)
            for j in range(k,len(layers)):
                if layers[j].z-tallest>=L.z-1e-8: break
                for b in layers[j].beads:
                    if layers[j].z-b.height>=L.z-1e-8: continue
                    if b.path.distance(mask)>b.radius+.35: continue
                    owner=owners.get(b.line,"aux_or_unowned")
                    v=scope.setdefault(owner,dict(hits=0,worst=None,mid=None))
                    gap=b.path.distance(mask)-b.radius-b.error
                    v["hits"]+=int(gap < -1e-8)
                    if v["worst"] is None or gap<v["worst"]["signed_mm"]:
                        v["worst"]=dict(signed_mm=gap,layer=k+1,issued_layer=j+1,line=b.line,width=2*b.radius)
                    if not mid.is_empty and j==k:
                        d=b.path.distance(mid)-b.radius-b.error
                        if v["mid"] is None or d<v["mid"]["signed_mm"]:
                            v["mid"]=dict(signed_mm=d,layer=k+1,line=b.line)
        records[label]=scope
    return records


def compatibility(w, rotor, mask):
    """Prove a bound on *any* prismatic bead, without fitting a synthetic path.

    At y=axis, every allowable contiguous axle chord lies inside the central
    component of line minus the projected forbidden annulus. Cropping 1e-6
    from each physical slab endpoint only INCREASES this admissible interval.
    """
    x,y,_=w["axis_origin"]
    point=sh.Point(x,y); line=sh.LineString([(x-.70,y),(x+.70,y)])
    rows=[]
    for k in range(1,30):
        a,b=zlo(k),zlo(k+1); mid=(a+b)/2
        cad=section(rotor,mid).intersection(line).length
        if cad<.40: continue
        block=shadow(band(mask,a+.000001,b-.000001))
        if block.is_empty or not all(block.covers(sh.Point(x+d,y)) for d in (-.70,.70)): continue
        safe=line.difference(block)
        allowed=max((g.length for g in sh.get_parts(safe) if g.distance(point)<1e-7),default=0.)
        rows.append(dict(layer=k,z_mm=[a,b],CAD_mid_mm=cad,F3_required_mm=cad-.15,
                         F4_contiguous_upper_mm=allowed,incompatible_by_mm=cad-.15-allowed))
    return max(rows,key=lambda r:r["incompatible_by_mm"])


def clearances(s, bodies):
    """Radial lower bound for all spin angles, all issued slab heights, central bearing lane only."""
    host=bodies["host"]; result={}
    amin=lambda a,b: 0 if a<=0<=b else min(abs(a),abs(b))
    for w in s["wheels"]:
        n=w["body"]; x,y,h=w["axis_origin"]; Y=(w["pitch"]-w["width"]-.60)/2
        roi=sh.box(x-2.25,y-Y,x+2.25,y+Y); axis=sh.Point(x,y)
        min_host, max_rot=(math.inf,None),(-math.inf,None)
        radial_gap=math.inf; spans=defaultdict(list)
        for i,L in enumerate(host.layers):
            rings=[]
            for name in ("host",n):
                shapes=[]
                for b,_,outer in bodies[name].beads[i]:
                    if not outer.intersects(roi):continue
                    shape=outer.intersection(roi);shapes.append(shape)
                    lo,hi=L.z-b.height-h,L.z-h
                    if shape.covers(axis):spans[name].append((lo+h,hi+h))
                    for piece in sh.get_parts(shape):
                        if piece.is_empty:continue
                        x0,_,x1,_=piece.bounds; x0-=x; x1-=x
                        if name=="host":
                            r=math.hypot(amin(x0,x1),amin(lo,hi))
                            if r<min_host[0]:min_host=(r,b.line)
                        else:
                            r=math.hypot(max(abs(x0),abs(x1)),max(abs(lo),abs(hi)))
                            if r>max_rot[0]:max_rot=(r,b.line)
                rings.append(sh.union_all(shapes))
            if not any(shape.is_empty for shape in rings):radial_gap=min(radial_gap,rings[0].distance(rings[1]))
        low=min(t[0] for t in spans[n]); high=max(t[1] for t in spans[n])
        below=max((t[1] for t in spans["host"] if t[1]<low+1e-7),default=None)
        above=min((t[0] for t in spans["host"] if t[0]>high-1e-7),default=None)
        result[n]=dict(all_angle_radial_lower_mm=min_host[0]-max_rot[0],limiting_host_and_rotor_lines=[min_host[1],max_rot[1]],
                       same_layer_radial_lower_mm=radial_gap,window_half_Y_mm=Y,
                       axis_floor_gap_mm=low-below if below is not None else None,
                       axis_roof_gap_mm=above-high if above is not None else None)
    return result


def fit(spec, solids, host, wheels):
    x,y,h=wheels[len(wheels)//2]["axis_origin"]; z=h+2.6
    dx,dy=spec["center"]
    fork=solids["fork"].translate((x-dx-11,y-dy,z-1.52))
    cap=solids["keeper"].translate((-dx-18,-dy,-1.52)).rotate((180,0,0)).translate((x,y,z))
    parts={"host":host,**{w["body"]:solids[w["body"]] for w in wheels}}
    def row(ang):
        d={k:v.translate((-x,-y,-z)).rotate((0,ang,0)).translate((x,y,z)) for k,v in parts.items()}
        return {k:[max(0,(v^fork).volume()),max(0,(v^cap).volume())] for k,v in d.items()}
    neutral=row(0)
    # Full-pitch fit is already disproved at neutral. This nominal coarse
    # sweep documents other collisions, NOT an interpolated MG2 certificate.
    angles=[(i,row(i)) for i in range(0,101)]
    worst=max(angles,key=lambda it:sum(sum(u) for u in it[1].values()))
    blank=sum((v^fork.translate((0,0,25))).volume() for v in parts.values())
    assert blank==0
    return dict(pivot_xyz_mm=[x,y,z],neutral_mm3=neutral,
                neutral_lower_mm3=sum(q[0] for q in neutral.values()),neutral_upper_mm3=sum(q[1] for q in neutral.values()),
                coarse_worst_angle_deg=worst[0],coarse_worst_intersections_mm3=worst[1],
                separated_fork_control_mm3=blank,acceptance="not a dry fit, tolerance sweep or retention proof")


def audit(out):
    out=out.resolve(); spec,=obj(out/"manifest.json").values()
    solids,hs=load_parts(out,spec["parts"]); wheels=spec["wheels"]
    masks,_=load_parts(out,spec["journal_voids"]); design,_=load_parts(out,spec["design_journal_voids"])
    rec=dict(STL_SHA256=hs,frozen=frozen(out,spec,solids),fit=fit(spec,solids,solids["host"],wheels),
             F3_F4_compatibility={w["body"]:compatibility(w,solids[w["body"]],masks[w["body"]+"_annulus"]) for w in wheels},
             slices=[])
    for i in (1,2):
        archive=f"slice{i}.3mf"
        with zipfile.ZipFile(out/archive) as f: code=f.read("Metadata/plate_1.gcode")
        sha=SHA(code)
        if i==2 and sha==rec["slices"][0]["gcode_sha256"]:
            rec["slices"].append(dict(rec["slices"][0],packed_triangles=packed(out,archive,spec)));continue
        L,_=parse_gcode(code.decode().splitlines()); link_issued_moves(code,L)
        gate=Gate(); bodies,_,count=register(solids,L,gate)
        assert count
        host=bodies["host"]; cheeks,posts=cheek_post(spec,host)
        gain=sum(e.volume for row in host.beads for e,_,_ in row)
        rec["slices"].append(dict(gcode_sha256=sha,packed_triangles=packed(out,archive,spec),owner_check=gate.result(),
            host_E=gain,host_CAD=host.solid.volume(),host_E_CAD=gain/host.solid.volume(),cheeks=cheeks,posts=posts,
            clearances=clearances(spec,bodies),repaired_mask=masks_by_owner(spec,masks,L,bodies),
            design_mask=masks_by_owner(spec,design,L,bodies)))
    dump(out/"main_audit.json",rec)
    for i,r in enumerate(rec["slices"],1):
        print(f'{out.name} S{i} E/CAD {r["host_E_CAD"]:.5f}; cheeks',
              [(v["passing"],v["count"],v["min_fill"]) for v in r["cheeks"].values()],
              "post",round(min(v["ratio"] for v in r["posts"].values()),5),
              "mask hits",[{o:t["hits"] for o,t in v.items()} for v in r["repaired_mask"].values()])


def deposits_summary(pos):
    tyres=[t for w in pos["wheels"] for t in w["tyres"]]
    return dict(mouth_by_depth=[dict(depth=depth, observed=sum("maximum_diameter_bounds_mm" in v for v in rows),
        expected=len(rows),
        narrowest_lower_upper=[min((v["minimum_diameter_bounds_mm"][i] for v in present),default=None) for i in (0,1)],
        widest_lower_upper=[max((v["maximum_diameter_bounds_mm"][i] for v in present),default=None) for i in (0,1)],
        fraction_OD_upper=max((v["maximum_directional_fraction_OD_bounds"][1] for v in present),default=None))
        for k,depth in enumerate((.05,.15,.225)) for rows in [[t["dish"]["outer_sections"][k] for t in tyres]]
        for present in [[v for v in rows if "maximum_diameter_bounds_mm" in v]]],
        minimum_floor_lower_mm=min(t["dish"].get("full_floor_bounds_mm",[0])[0] for t in tyres),
        observed_depth_mm=[t["dish"]["deposited_central_depth_mm"] for t in tyres],
        min_contact_lower_mm=min(t["first_layer_contact_chord_bounds_mm"][0] for t in tyres),
        full_OD_bounds_mm=[min(t["deposited_OD_bounds_mm"][0] for t in tyres),max(t["deposited_OD_bounds_mm"][1] for t in tyres)],
        core_height_lower_mm=[w["axle_core"]["continuous_core_height_bounds_mm"][0] for w in pos["wheels"]],
        min_feet_mm=min(v for w in pos["wheels"] for r in w["first_axle_anchors"].get("runs",[]) for v in r["previous_own_feet_mm"]),
        post_tyre_first_layer_lower_mm=[min(p["first_layer_tyre_gap_bounds_mm"][0] for p in w["anchor_posts"]["posts"]) for w in pos["wheels"]],
        worst_runout_upper_mm=max((t["spread_bounds_mm"][1] for t in tyres if "spread_bounds_mm" in t),default=None),
        fit_max_residual_mm=max(max(w["deposited_bore"][e]["max_residual_mm"] for e in ("inner_envelope_fit","outer_envelope_fit"))
                                for w in pos["wheels"]))


def verify(out):
    """Run the unchanged official measurement implementations on BOTH packed payloads."""
    import coupon_paths as paths
    import coupon_positive as positive
    out=out.resolve(); spec,=obj(out/"manifest.json").values(); a=obj(out/"main_audit.json")
    bodies,_=load_parts(out,spec["parts"]); masks,_=load_parts(out,spec["journal_voids"])
    results=[]
    for i in (1,2):
        with zipfile.ZipFile(out/f"slice{i}.3mf") as f:raw=f.read("Metadata/plate_1.gcode")
        sha=SHA(raw); assert sha==a["slices"][i-1]["gcode_sha256"]
        if i==2 and sha==results[0]["gcode_sha256"]:
            results.append(dict(results[0],source="identical bytes; same deterministic gate result"));continue
        L,_=parse_gcode(raw.decode().splitlines());link_issued_moves(raw,L)
        p=positive.evaluate(spec,bodies,L); q=paths.evaluate(spec,bodies,masks,L)
        counts=[v for v in q["pairs"] if all(n.startswith("rotor") for n in v["bodies"]) and v["smallest_xy"]]
        worst=min((v["smallest_xy"]["gap_mm"] for v in counts),default=None)
        widths={}
        registered,_,_=register(bodies,L,Gate())
        for w in spec["wheels"]:
            x,y,h=w["axis_origin"];name=w["body"];bounds=[]
            for outer in (False,True):
                shell=registered[name].deposited(outer)-cw.prism(circ(.65*w["radius"],120),10,x,y,h)
                neg=shell.trim_by_plane((0,-1,0),-y).bounding_box()
                pos=shell.trim_by_plane((0,1,0),y).bounding_box()
                bounds.append([neg[4]-neg[1],pos[4]-pos[1],pos[1]-neg[4]])
            widths[name]={"tyre_minus_plus_width_and_lane_inner_outer_mm":bounds,"CAD_lane_mm":w["pitch"]-w["width"]}
        results.append(dict(gcode_sha256=sha,source="official unmodified evaluations",MG0=p["MG0"],F2=p["F2"],MG8=p["MG8"],
            MG1=p["MG1"],F4_raw_violations=q["violations"],path_holds=q["incomplete_evidence"],classes=q["feature_counts"],
            components=[q["components_with_model"],q["expected_bodies"]],worst_xy=q["worst_xy"],tread_gap_min_mm=worst,
            wheel_evidence=deposits_summary(p),widths=widths,body_volumes={k:[v["attributed_E_mm3"],v["cad_mm3"],v["E_to_CAD_ratio"]]
                for k,v in p["bodies"].items()}))
    for i,d in enumerate(results,1):
        print(f'{out.name} S{i}: MG0 {d["MG0"]["status"]}; F2 {d["F2"]["status"]}; MG8 {d["MG8"]["status"]}; '
              f'F4 {"FAIL" if "journal_void_occupied" in d["F4_raw_violations"] else "not certified"}; MG1 {d["MG1"]["status"]}')
    dump(out/"main_verdict.json",dict(repeat=obj(out/"slice_record.json")["repeat_match"],slices=results,
         scope="No physical breakaway, rolling, retention, extraction or MG2 sign-off; neutral interference precludes promotion."))
    return 1 if any(d["MG0"]["status"]=="FAIL" or d["F2"]["status"]=="FAIL" or
                    "journal_void_occupied" in d["F4_raw_violations"] for d in results) else 2


def report(root, wrel, brel, dest):
    root=root.resolve(); index={"scope":"W1 and B1 only; isolated whole cartridges at final model size (1:363.65), unprinted, no release.",
        "trial_root":str(root),"classes":{},"trials":[],"negative_controls":{}}
    def control(name,passed,details):
        if not passed:raise AssertionError((name,details))
        print("NEGATIVE CONTROL OK",name,details)
        index["negative_controls"][name]=details
    for recfile in sorted(root.glob("main-r*/**/slice_record.json")):
        p=recfile.parent; rel=str(p.relative_to(root))
        if p.name.startswith("ref-"):continue
        s,=obj(p/"manifest.json").values(); r=obj(recfile)
        info=s["main"]
        entry=dict(path=rel,unit=info["kind"],control=info["control"],wall=info.get("wall_mm",info.get("wall_from_design_bore")),
            wall_datum=info.get("wall_datum","design mask"),packed_grid=info.get("packed_directional_grid",False),
            flat_roof=info.get("D2_flat_roof",False),p5=info["p5"],CAD_dish=[info["dish_cylinder"],info["dish_mouth"],info["dish_depth"]],
            Gcode_SHA256=r["raw_payloads"],project_SHA256=r["candidate_sha256"],repeat=r["repeat_match"],
            cost=[v for v in r["header"] if "total estimated time" in v or "weight [g]" in v],transitions=r["logical_changes"],stand_g=0)
        if (p/"coupon_positive.json").exists():
            pos,=obj(p/"coupon_positive.json")["specimens"].values()
            entry["deposition"]=deposits_summary(pos)
            entry["gates"]={k:pos[k]["status"] for k in ("MG0","F2","MG8","MG1")}
        index["trials"].append(entry)
    for u,rel in (("W1",wrel),("B1",brel)):
        p=root/rel; a=obj(p/"main_audit.json"); v=obj(p/"main_verdict.json")
        s,=obj(p/"manifest.json").values(); assert s["main"]["kind"]==u
        r=obj(p/"slice_record.json"); d=a["slices"][0]
        old,=obj(root/"main-r13"/("ref-"+u)/"coupon_positive.json")["specimens"].values(); old=old["bodies"]["host"]
        delta_CAD=d["host_CAD"]-old["cad_mm3"];delta_E=d["host_E"]-old["attributed_E_mm3"]
        controls=root/"main-r14"/("controls-"+u)
        for key in ("floor","roof","post","cheek","hub"):
            b=obj(controls/key/"main_audit.json")["slices"]
            if key in ("floor","roof"):
                hit=[min(j["host"]["worst"]["signed_mm"] for j in q["design_mask"].values()) for q in b]
                check=max(hit)<-.20
                details={"both_payloads_worst_host_mm":hit}
                if key=="floor":
                    f,=obj(controls/key/"coupon_paths.json")["specimens"].values()
                    z=f["violations"]["z_gap"]["first"]; check &= z["empty_layers"]<2;details["z_witness"]=z
                    cm,=obj(controls/key/"manifest.json").values()
                    outside=min(t["keepout_outside_mm3"] for t in cm["main"]["stations"].values())
                    check &= outside>.01; details["minimum_K_outside_mm3"]=outside
                else:
                    c,=obj(controls/key/"manifest.json").values()
                    cut,_=load_parts(controls/key,c["journal_voids"])
                    roof=max(m.bounding_box()[5] for m in cut.values())
                    contact=s["wheels"][0]["axis_origin"][2]+.35*math.sqrt(2)+.60/math.sqrt(2)
                    check &= roof < contact+.12; details.update(roof_mm=roof,minimum_above_contact_mm=contact+.12)
            elif key=="cheek":
                vals=[min(t["min_fill"] for t in q["cheeks"].values()) for q in b]
                check=max(vals)<.85;details={"both_payloads_min_fill":vals,"min_required":.85}
            elif key=="post":
                vals=[min(t["ratio"] for t in q["posts"].values()) for q in b]
                check=max(vals)<.85;details={"both_payloads_min_post_E_CAD":vals,"min_required":.85}
            else:
                pos,=obj(controls/key/"coupon_positive.json")["specimens"].values()
                bounds=deposits_summary(pos)["mouth_by_depth"][0]["widest_lower_upper"]
                check=bounds[0]>1.75 and b[0]["gcode_sha256"]==b[1]["gcode_sha256"]
                details={"max_mouth_lower_upper_mm":bounds,"required_max_mm":1.75}
            control(u+" "+key,check,details)
        bad_dir=root/"main-r20"/(u+"-undirected")
        good_dir=root/({"W1":"main-r19/W1-1.535", "B1":"main-r20/B1-1.532"}[u])
        bad=obj(bad_dir/"main_audit.json")["slices"]
        good=obj(good_dir/"main_audit.json")["slices"]
        bad_m,=obj(bad_dir/"manifest.json").values(); good_m,=obj(good_dir/"manifest.json").values()
        assert all(bad_m["main"][k]==good_m["main"][k] for k in ("wall_mm","wall_datum","p5","dish_mouth","dish_depth"))
        assert all((bad_dir/f).read_bytes()==(good_dir/good_m["parts"][n]).read_bytes()
                   for n,f in bad_m["parts"].items() if n!="host")
        vals=[min(z["host"]["worst"]["signed_mm"] for z in t["repaired_mask"].values()) for t in bad]
        fixed=[min(z["host"]["worst"]["signed_mm"] for z in t["repaired_mask"].values()) for t in good]
        control(u+" misregistered float32 grid",max(vals)<-.10 and min(fixed)>0,
                {"both_payloads_worst_host_mm":vals,"matched_fix_mm":fixed,"matched_fix_path":str(good_dir.relative_to(root))})
        control(u+" interfering seated fork",a["fit"]["neutral_lower_mm3"]>1 and not a["fit"]["separated_fork_control_mm3"],
                {"neutral_intersection_mm3":a["fit"]["neutral_lower_mm3"],"separated_mm3":a["fit"]["separated_fork_control_mm3"]})
        st=next(iter(s["main"]["stations"].values())); h=s["wheels"][0]["axis_origin"][2]
        radial=lambda d:max(math.hypot(v["X"]+d,z-h) for v in st["rows"] if v["a"]
                            for z in (v.get("physical_lo_mm",v["lo"]),v.get("physical_hi_mm",v["hi"])))
        control(u+" widened silhouette",radial(0)<=st["silhouette_limit_mm"]<radial(.10),
                {"actual_XZ_mm":radial(0),"analytical_plus_0.10_X_mm":radial(.10),"ceiling_mm":st["silhouette_limit_mm"]})
        # Comparison only, not a substitute for the prescribed slab gate:
        # the 67.5° octagon flank has dx/dz=1+sqrt(2). Its full width changes
        # by 2*(1+sqrt(2)) per mm Z, charging (1+sqrt(2))*height at a half-slab.
        conflict=(1+math.sqrt(2))*.12-.15
        assert all(abs(q["incompatible_by_mm"]-conflict)<.00001 for q in a["F3_F4_compatibility"].values())
        rep=p if r["repeat_match"] else root/"main-r18/B1-1.53"
        rep_a=obj(rep/"main_audit.json"); rep_r=obj(rep/"slice_record.json")
        assert rep_r["repeat_match"] and all(q["incompatible_by_mm"]>.13969 for q in rep_a["F3_F4_compatibility"].values())
        index["classes"][u]=dict(path=rel,observation="BOUNDED DISPUTE",repeat=r["repeat_match"],
            strict_repeat_failure_reference=dict(path=str(rep.relative_to(root)),raw_SHA256=rep_r["raw_payloads"],
                 F3_F4=rep_a["F3_F4_compatibility"]),
            exact_linear_flank_deficit_mm=conflict,maximum_layer_for_this_local_constraint_mm=.15/(1+math.sqrt(2)),
            project_SHA256=r["candidate_sha256"],sliced_archives_SHA256=r["slice_sha256"],Gcode_SHA256=r["raw_payloads"],
            STL_SHA256=r["stl_sha256"],profile_sha256=r["baseline_profile_sha256"],reopened_object_settings=r["reopened_object_settings"],
            native_geometry_and_fit=a["frozen"],fit=a["fit"],datum_conflict=a["F3_F4_compatibility"],official=v,
            D2=dict(old_host=[old["attributed_E_mm3"],old["cad_mm3"]],CAD_gain_mm3=delta_CAD,E_gain_mm3=delta_E,
                    class_required_gain=.85*d["host_CAD"]-old["attributed_E_mm3"],
                    literal_D2_required_gain=.309868+.85*delta_CAD),
            station_CAD={n:{k:x for k,x in row.items() if k!="rows"} for n,row in s["main"]["stations"].items()},
            measured=[dict(E_CAD=t["host_E_CAD"],packed=t["packed_triangles"],clearances=t["clearances"],posts=t["posts"],
                repaired_mask=t["repaired_mask"],design_mask=t["design_mask"],
                cheeks={k:dict(passing=c["passing"],total=c["count"],min_fill=c["min_fill"],min_E_CAD=c["min_E_ratio"],
                    missing=[[r["layer"],r["side"]] for r in c["rows"] if not r["closed_two_leg"]])
                    for k,c in t["cheeks"].items()}) for t in a["slices"]])
    dump(dest,index)
    print("REPORT",dest,SHA(dest.read_bytes()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action",required=True)
    s = subs.add_parser("slice")
    s.add_argument("out",type=Path); s.add_argument("unit",choices=UNITS)
    s.add_argument("--baseline",type=Path,required=True)
    s.add_argument("--wall",type=float,choices=(.80,.82,.84), default=.80)
    s.add_argument("--diameter",type=float,default=1.40)
    s.add_argument("--packed-grid",action="store_true",help="directed float32 grid, identical for geometry and mask")
    s.add_argument("--cut-wall",action="store_true",help="measure the two-bead wall from the actual terraced slot")
    s.add_argument("--flat-roof",action="store_true",help="literal D2 flat above the main's computed contact + .12")
    s.add_argument("--dish",choices=("square","countersink","shallow"),default="square")
    s.add_argument("--control",choices=("none","floor","roof","cheek","post","hub"),default="none")
    s.add_argument("--p5",choices=P5,default="none")
    a = subs.add_parser("audit"); a.add_argument("out",type=Path)
    a = subs.add_parser("verify"); a.add_argument("out",type=Path)
    a = subs.add_parser("report"); a.add_argument("root",type=Path); a.add_argument("wrel"); a.add_argument("brel"); a.add_argument("destination",type=Path)
    args = p.parse_args()
    if args.action == "slice":
        if not 1.40 <= args.diameter <= 1.65: p.error("main CAD recess must be 1.40–1.65 mm")
        slice_job(args)
    elif args.action=="audit":
        audit(args.out)
    elif args.action=="verify":
        sys.exit(verify(args.out))
    else:
        report(args.root,args.wrel,args.brel,args.destination)


if __name__ == "__main__":
    main()
