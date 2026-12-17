"""§25 P4 "Main gear legs": assemble, name, paint (blocker), add the eye/pedestal
modifier and slice with the installed P2S presets.

usage: c25_p4slice25.py GEOMDIR OUTDIR [--legs Leg_L_Wing,Leg_L_Body] [--no-blocker]
       [--lever key=value ...]   (one lever per pilot, recorded in lever.json)
Frames: the leg STL is in the run262 local frame (pivot origin, axis u = y).
The bed rotation maps u -> bed z (L) / -u -> bed z (R); the pedestal foot
(u = -2.155 L / +2.155 R) lands on the bed, the eye axis is vertical and the
bore opens upward. In the rotated pivot frame (bed minus offset) the pedestal
axis is x = y = 0 and the eye spans z -.275..+.275.
"""
import itertools, json, math, re, shutil, subprocess, sys, uuid, zipfile, hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve()
TOOLS = HERE.parents[2] / "Margaret/scripts"
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROFILES = Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
geodir = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
args = sys.argv[3:]
legs = ["Leg_L_Wing", "Leg_R_Wing", "Leg_L_Body", "Leg_R_Body"]
if "--legs" in args:
    legs = args[args.index("--legs") + 1].split(",")
BLOCK = "--no-blocker" not in args
levers = dict(a.split("=", 1) for a in args[args.index("--lever") + 1:] if "=" in a) if "--lever" in args else {}
LABEL = "Classic 747 - main gear legs"
out.mkdir(parents=True, exist_ok=False)
work = out / "slice"; work.mkdir()
shutil.copytree(geodir / "stl", out / "stl", ignore=shutil.ignore_patterns("Carrier*", "*_Pin*"))
geo = json.loads((geodir / "geometry.json").read_text())
geo["parts"] = {k: geo["parts"][k] for k in legs}
geo["rotations"] = {k: geo["rotations"][k] for k in legs}
dtype = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])


def preset(kind, name):
    p = json.loads((PROFILES / kind / (name + ".json")).read_text())
    d = preset(kind, p["inherits"]) if "inherits" in p else {}
    for t in p.get("include", []):
        d.update({k: v for k, v in preset(kind, t).items() if k not in
                  ("type", "instantiation", "name", "from", "setting_id", "description")})
    d.update(p); d.pop("include", None); d.pop("inherits", None)
    return d


def save(name, d):
    (work / name).write_text(json.dumps(d, indent=1) + "\n")


def run(name, cmd):
    log = work / (name + ".log")
    with log.open("w") as f:
        r = subprocess.run(cmd, cwd=work, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        raise RuntimeError(f"{name} exited {r.returncode}:\n" + log.read_text(errors="replace")[-3500:])


machine = preset("machine", "Bambu Lab P2S 0.4 nozzle"); machine["printer_settings_id"] = machine["name"]
process = preset("process", "0.12mm High Quality @BBL P2S")
# C21 project process (Boeing747/scripts/slice.py), single colour: no prime tower.
process.update(print_settings_id=process["name"], curr_bed_type="Textured PEI Plate",
               wall_generator="arachne", wall_loops="3", sparse_infill_density="15%",
               enable_support="0", brim_type="no_brim", enable_prime_tower="0")
proj_levers = {k[8:]: v for k, v in levers.items() if k.startswith("project.")}
process.update(proj_levers)
save("machine.json", machine); save("process.json", process)
for i, col in enumerate(geo["colors"], 1):
    f = preset("filament", "Bambu PLA Basic @BBL P2S")
    f.update(filament_colour=["#" + col], default_filament_colour=["#" + col], filament_settings_id=[f["name"]])
    save(f"f{i}.json", f)
# Bed places: one row, door face down, strut toward -y.
order = ["Leg_L_Wing", "Leg_L_Body", "Leg_R_Body", "Leg_R_Wing"]
places = {k: (1, 107 + 14 * order.index(k), 128) for k in legs}
plates = [dict(plate_name=LABEL, need_arrange=False, objects=[])]
# C21 gear object settings + per-object xy_hole_compensation -.010 (25.1b).
C21GEAR = dict(wall_loops="3", enable_support="1", support_type="normal(auto)", support_on_build_plate_only="1",
               support_threshold_angle="28", sparse_infill_density="100%", detect_overhang_wall="0",
               outer_wall_line_width="0.46", xy_hole_compensation="-0.010")
C21PLAIN = dict(C21GEAR)   # §25.13a: L object = exact C21 Arachne settings (no obj.* levers)
C21GEAR.update({k[4:]: v for k, v in levers.items() if k.startswith("obj.")})
# §25.13 weld lever: weld=Rc,ov[,zt] -> per leg two objects with one offset: "<leg>~E" = leg ∩ cyl(Rc) bed..zt (pilot-7 settings and
# modifiers), "<leg>" = leg - cyl(Rc-ov) bed..zt (C21PLAIN, no modifiers); split/check by c25_weld25.split.
WELD = [float(x) for x in levers["weld"].split(",")] if "weld" in levers else None
LUGS = levers.get("lugs")
# Run333 eye settings (Gear_Wing_A_Eye, 24.0) less its support keys; the modifier zone.
EYE = {"xy_contour_compensation": "0.025", "xy_hole_compensation": "-0.010", "wall_loops": "3",
       "wall_generator": "classic", "filter_out_gap_fill": "0", "min_bead_width": "85%",
       "sparse_infill_density": "100%", "infill_direction": "0", "internal_solid_infill_line_width": "0.40",
       "bottom_shell_layers": "40", "detect_narrow_internal_solid_infill": "0"}
EYE.update({k[4:]: v for k, v in levers.items() if k.startswith("mod.")})
ZONE = [float(x) for x in levers.get("zone", "-.95,.95,-.95,.95,-2.16,.30").split(",")]
# §25.9b: core modifier (whole-leg box minus the eye cylinder) + eye cylinder R .95 from the bore floor to the inboard face.
CORE = {k[5:]: v for k, v in levers.items() if k.startswith("core.")}
EYECYL = [float(x) for x in levers["eyecyl"].split(",")] if "eyecyl" in levers else None   # R,zlo,zhi (pivot frame)


# 25.10e per-zone wall widths (Run323 L2): wall_loops 2, outer = inner = w, n*w = local half-width; 100%, solid .38, gap fill kept.
# Zones in the run262 local frame (z along the leg, y = u); placed by the leg rotation (R STL is already y-mirrored).
# Deviation from the ruling's example boxes (logged): boxes over the oleo/key ranges cut braces/door/shoulder (mixed sections ->
# internal region walls), so oleo/gland are coaxial cylinders R+.005 and the key box starts above the shoulder; Body oleo skips the
# steering collar (R.8).
ZW = dict(oleo=.325, gland=.35, key=.40)
ZW.update({a: float(b) for a, b in (t.split(":") for t in levers.get("zw", "").split(",") if t)})
ZT = {"Wing": [("gland", "cyl", .705, 2.045, 2.395), ("oleo", "cyl", .655, 2.395, 8.523), ("key", "box", (1.05, .98), 9.123, 10.575)],
      "Body": [("gland", "cyl", .705, 1.895, 2.245), ("oleo", "cyl", .655, 2.245, 3.445), ("oleo", "cyl", .655, 3.845, 4.458),
               ("key", "box", (1.05, .98), 5.058, 7.728)]}
ZONES = "zones" in levers
# §25.12 d1: braces/rods zones (2 x w, butted) from the run262 part solids of the same hand (dilated .01, minus the strut zones and
# the eye cylinder); junction box (own settings) at the measured pilot-7 Body D.391 site: pivot frame x +-.70, y -4.47..-2.20, all z
# of the oleo (bed 1.45-2.86); strut zones and braces are cut by it (butted, disjoint modifiers).
BRACES = float(levers["braces"]) if "braces" in levers else None
BRACE_PARTS = ["Dragbrace4", "Sidebrace5", "Sidebracerod6", "Link"]
JUNCTION = levers.get("junction")          # "Body" (families) or None
JBOX = (-.70, .70, -4.47, -2.20, -.705, .705)
JSET = {"wall_loops": "3", "outer_wall_line_width": "0.400", "inner_wall_line_width": "0.400", "sparse_infill_density": "100%",
        "internal_solid_infill_line_width": "0.38", "filter_out_gap_fill": "0"}
RUN262 = Path(__file__).resolve().parents[3] / "c25-run262"
# §25.11b: local classic wall width on the over-travel course z1.76-1.88 (pivot frame u -.395..-.275) inside the R.95 eye cylinder only;
# Run333 eye settings otherwise; detect_thin_wall stays off. Lever ot=<width> (fallback 1: .38 -> .36).
OTW = float(levers["ot"]) if "ot" in levers else None
OTZ = (-.395, -.275)
# §25.12a split lever: the leg object keeps the C21 (Arachne) settings; the eye cylinder (R.95, bore floor -> inboard face) is a
# separate normal PART volume of the same object (leg ∩ cyl) carrying the Run333 Classic eye settings; the object's main part is
# leg - cyl. Union = the geom3 leg (asserted by volume); the over-travel local .40 stays a modifier.
SPLIT = levers.get("split") == "1"
EYEPART = {}


def split_leg(tri):
    import manifold3d as m3, trimesh as tm_
    m = tm_.Trimesh(tri.reshape(-1, 3).astype(float), np.arange(len(tri) * 3).reshape(-1, 3), process=True)
    leg = m3.Manifold(m3.Mesh(m.vertices.astype(np.float32), m.faces.astype(np.uint32)))
    assert leg.status() == m3.Error.NoError, leg.status()
    R, z0, z1 = EYECYL
    cyl = m3.Manifold.cylinder(z1 - z0, R, R, 128).translate((0, 0, z0))
    main, eye = leg - cyl, leg ^ cyl
    assert abs(main.volume() + eye.volume() - leg.volume()) < 1e-6 and eye.volume() > .5, (main.volume(), eye.volume(), leg.volume())
    def mesh(x):
        mm = x.to_mesh(); return np.asarray(mm.vert_properties)[:, :3].astype(float), np.asarray(mm.tri_verts)
    return mesh(main), mesh(eye), dict(leg=leg.volume(), main=main.volume(), eye=eye.volume(), eye_genus=eye.genus(), main_genus=main.genus())


def mesh_of(mf):
    mm = mf.to_mesh(); return np.asarray(mm.vert_properties)[:, :3].astype(float), np.asarray(mm.tri_verts)


WELD_SB = {}
ELEM_LOG = {}


def zone_settings(w):
    return {"wall_loops": "2", "outer_wall_line_width": f"{w:.3f}", "inner_wall_line_width": f"{w:.3f}", "sparse_infill_density": "100%",
            "internal_solid_infill_line_width": "0.38", "filter_out_gap_fill": "0"}


def mods_for(lo, hi, key=None):
    """[(name, settings, verts, faces)] in the rotated pivot frame (bed minus offset)."""
    if EYECYL is None:
        l, r_, b, t, z0, z1 = ZONE
        pts = np.array(list(itertools.product((l, r_), (b, t), (z0, z1))))
        return [("Eye25-pedestal", EYE, pts, np.array(FACES), "modifier_part")]
    import manifold3d as m3
    R, z0, z1 = EYECYL
    cyl = m3.Manifold.cylinder(z1 - z0, R, R, 128).translate((0, 0, z0))
    box = m3.Manifold.cube((hi - lo + 1.0).tolist()).translate((lo - .5).tolist())
    out_ = []
    zl = []
    if ZONES:
        rot = np.array(layout[key]["rot"]); fam = "Wing" if "Wing" in key else "Body"
        for i, (zn, kind, r_, z0_, z1_) in enumerate(ZT[fam]):
            if kind == "cyl": zm = m3.Manifold.cylinder(z1_ - z0_, r_, r_, 256).translate((0, 0, z0_))
            else: zm = m3.Manifold.cube((2 * r_[0], 2 * r_[1], z1_ - z0_)).translate((-r_[0], -r_[1], z0_))
            mm = zm.to_mesh(); v = np.asarray(mm.vert_properties)[:, :3].astype(float) @ rot.T
            zl.append((f"Zone25-{zn}{i}", zone_settings(ZW[zn]), m3.Manifold(m3.Mesh(v.astype(np.float32), np.asarray(mm.tri_verts)))))
        if JUNCTION and fam in JUNCTION.split("+"):
            l_, r2, b_, t_, z0_, z1_ = JBOX
            jb = m3.Manifold.cube((r2 - l_, t_ - b_, z1_ - z0_)).translate((l_, b_, z0_))
            assert (jb ^ cyl).volume() < 1e-9
            zl = [(n_, st_, zm - jb) for n_, st_, zm in zl]
        else: jb = None
        if BRACES:
            import trimesh as tm_
            hand = key.split("_")[1]; strut = None
            for *_, zm in zl: strut = zm if strut is None else strut + zm
            for bn in BRACE_PARTS:
                bm = tm_.load(RUN262 / f"{hand}_{fam}" / f"leg-{bn}.stl"); v = bm.vertices @ rot.T
                b0 = m3.Manifold(m3.Mesh(v.astype(np.float32), bm.faces.astype(np.uint32)))
                b1 = b0
                for d_ in ((.01, 0, 0), (-.01, 0, 0), (0, .01, 0), (0, -.01, 0), (0, 0, .01), (0, 0, -.01)): b1 = b1 + b0.translate(d_)
                b1 = b1 - strut - cyl
                if jb is not None: b1 = b1 - jb
                for *_, zm in zl[len(ZT[fam]):]: b1 = b1 - zm
                if b1.volume() > 1e-6: zl.append((f"Zone25-brace-{bn}", zone_settings(BRACES), b1))
        if jb is not None: zl.append(("Zone25-junction", dict(JSET), jb))
        un = None
        for *_, zm in zl: un = zm if un is None else un + zm
        assert (un ^ cyl).volume() < 1e-9, "zone overlaps the eye cylinder"
        tot = sum(zm.volume() for *_, zm in zl)
        assert abs(un.volume() - tot) < 1e-4 * max(1, tot) or not (BRACES or JUNCTION), ("zones overlap", un.volume(), tot)
    ot = []
    if OTW:
        ost = dict(EYE); ost.update(outer_wall_line_width=f"{OTW:.3f}", inner_wall_line_width=f"{OTW:.3f}", detect_thin_wall="0")
        ot = [("OT25-local", ost, m3.Manifold.cylinder(OTZ[1] - OTZ[0], R, R, 128).translate((0, 0, OTZ[0])))]
    elm = []
    if levers.get("lmod"):   # §25.14d per-element modifier inside L: run262 part dilated .03 minus cyl(Rc+.10+.10) (>= .10 clear of E)
        import trimesh as tm_
        rot = np.array(layout[key.split("~")[0]]["rot"]); fam = "Wing" if "Wing" in key else "Body"; hand = key.split("_")[1]
        PRE = {"s1": {"sparse_infill_density": "100%", "internal_solid_infill_pattern": "concentric"},
               "s2": {"sparse_infill_density": "100%", "internal_solid_infill_pattern": "concentric", "wall_loops": str(int(C21PLAIN["wall_loops"]) + 1)}}
        nms, pre = levers["lmod"].split(":")
        wd_ = layout[key.split("~")[0]]["weld"]
        keep = m3.Manifold.cylinder(40, wd_["Rc"] + .20, wd_["Rc"] + .20, 256).translate((0, 0, -20))
        for bn in nms.split("+"):
            bm = tm_.load(RUN262 / f"{hand}_{fam}" / f"leg-{bn}.stl"); v = bm.vertices @ rot.T
            b0 = m3.Manifold(m3.Mesh(v.astype(np.float32), bm.faces.astype(np.uint32))); b1 = b0
            for d_ in ((.03, 0, 0), (-.03, 0, 0), (0, .03, 0), (0, -.03, 0), (0, 0, .03), (0, 0, -.03)): b1 = b1 + b0.translate(d_)
            b1 = b1 - keep
            if b1.volume() > 1e-6: elm.append((f"Elem25-{bn}", dict(PRE[pre]), b1, "modifier_part"))
        ELEM_LOG[key] = [(n_, st_, round(mf_.volume(), 4)) for n_, st_, mf_, _ in elm]
    if WELD and key.endswith("~E") and levers.get("lmodE") == "1":   # §25.14d control: the same element body applied to E
        extra = [(n_, st_, *mesh_of(mf_), sub_) for n_, st_, mf_, sub_ in elm]
    else: extra = []
    if WELD and not key.endswith("~E"):
        sb = list(elm)
        if levers.get("weldsb"):   # §25.13 weld: L support blocker = E's CAD dilated by d (xy, per course band) so L supports keep
            d_ = float(levers["weldsb"]); wd_ = layout[key]["weld"]   # the pilot-7 clearance from the eye/pedestal
            sb.append(("WeldSB-L", {}, WELD_SB[key], "support_blocker"))
        if levers.get("weldLmods") == "1":   # diagnostic lever: L keeps C21 Arachne but carries pilot-7's per-region core/zone modifiers
            sb += [("Leg25-core", CORE, box - cyl, "modifier_part")] + [(n_, st_, zm, "modifier_part") for n_, st_, zm in zl]
        return [(n_, st_, *mesh_of(mf_), sub_) for n_, st_, mf_, sub_ in sb]
    if levers.get("eyemod") == "0":   # §25.12 d2: Arachne whole leg, no eye/core modifiers; only the over-travel local course
        lst = ot
    elif SPLIT:
        ev, ef = EYEPART[key]
        out_.append(("Eye25-part", dict(EYE), ev, ef, "normal_part"))
        lst = ot
    else:
        lst = [("Leg25-core", CORE, box - cyl)] + [(n_, st_, zm) for n_, st_, zm in zl] + [("Eye25-cylinder", EYE, cyl)] + ot
    if WELD and levers.get("weldclip") == "1":   # §25.13: E's modifiers clipped to cyl(Rc+.10) bed..zt+.10 (settings inside E unchanged)
        wd_ = layout[key]["weld"]
        clip = m3.Manifold.cylinder(wd_["zt"] + .10 + 2.17, wd_["Rc"] + .10, wd_["Rc"] + .10, 256).translate((0, 0, -2.17))
        lst = [(n_, st_, mf_ ^ clip) for n_, st_, mf_ in lst]
        lst = [(n_, st_, mf_) for n_, st_, mf_ in lst if mf_.volume() > 1e-6]
    for name, st, mf in lst:
        mm = mf.to_mesh()
        out_.append((name, st, np.asarray(mm.vert_properties)[:, :3].astype(float), np.asarray(mm.tri_verts), "modifier_part"))
    return out_ + extra

spec, layout = {}, {}
split_log = {}
for idx, group in enumerate(legs, 1):
    plate, cx, cy = places[group]
    r = np.array(geo["rotations"][group])[:3, :3]
    p, = geo["parts"][group]
    with (out / "stl" / p["stl"]).open("rb") as f:
        f.seek(84); arr = np.fromfile(f, dtype)
    arr["v"] = np.einsum("...i,ji->...j", arr["v"], r)
    arr["n"] = np.einsum("...i,ji->...j", arr["n"], r)
    pts = arr["v"].reshape(-1, 3); lo, hi = pts.min(0), pts.max(0)
    if SPLIT:
        (mv_, mf_), (ev_, ef_), vols = split_leg(arr["v"])
        EYEPART[group] = (ev_, ef_); split_log[group] = vols
        t3 = mv_[mf_]; nn = np.cross(t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None]
        arr = np.zeros(len(mf_), dtype); arr["v"] = t3; arr["n"] = nn
        assert abs(arr["v"].reshape(-1, 3).min(0)[2] - lo[2]) < 1e-5
    assert abs(lo[2] + 2.155) < 1e-5, (group, lo)
    offset = np.array([cx - (lo[0] + hi[0]) / 2, cy - (lo[1] + hi[1]) / 2, -lo[2]])
    lo, hi = lo + offset, hi + offset
    bounds = [float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])]
    for o in [o_ for k_, o_ in layout.items() if not k_.endswith("~E")]:
        a, b, c, d = o["bounds"]
        assert not (lo[0] < c + 4 and hi[0] > a - 4 and lo[1] < d + 4 and hi[1] > b - 4), group
    layout[group] = dict(plate=plate, bounds=bounds, rot=r.tolist(), offset=offset.tolist(),
                         pivot_lo=(lo - offset).tolist(), pivot_hi=(hi - offset).tolist())
    if not WELD:
        arr["v"] += offset
        path = work / f"{group}-1.stl"
        with path.open("wb") as f:
            f.write(bytes(80) + len(arr).to_bytes(4, "little")); arr.tofile(f)
        plates[0]["objects"].append(dict(path=str(path), count=1, filaments=[1], assemble_index=[len(spec) + 1]))
        spec[str(len(spec) + 1)] = dict(name=group, extruder=1, settings=dict(C21GEAR))
        continue
    import c25_weld25 as W25
    Rc, ov = WELD[:2]; zt = WELD[2] if len(WELD) > 2 else W25.boundary()[0]
    lugs = [float(x) for x in LUGS.split(",")] if LUGS else None
    legm, Em, Lm, info = W25.split(arr["v"].astype(float), Rc, ov, zt, lugs)
    CTL = levers.get("weldctl") == "1"   # must-fail control variant (uncharged): geometry asserts recorded, not enforced
    assert CTL or info["union_parts"] == 1 and abs(info["union_dV"]) <= 1e-3 and abs(info["E_zmin"] + 2.155) < 1e-5 and abs(info["L_zmin"] + 2.155) < 1e-5, info
    info["slivers"] = W25.slivers(legm, Em, Lm, Rc, ov, zt); split_log[group] = info
    if levers.get("weldsb"):
        import manifold3d as m3
        d_ = float(levers["weldsb"]); band = None; zb = -2.155
        for top in [.2] + [round(.32 + .12 * i, 2) for i in range(40)]:
            z0_, z1_ = zb, top - 2.155
            if z0_ >= zt + .12 and not levers.get("weldsbfull"): break
            if z0_ >= 12: break
            sec = W25.section(Em, min((z0_ + z1_) / 2, zt - .01)).buffer(d_, quad_segs=32)   # weldsbfull: E's top section prism upward
            for g_ in (sec.geoms if hasattr(sec, "geoms") else [sec]):
                if g_.is_empty: continue
                from shapely.geometry.polygon import orient as _or
                g_ = _or(g_, 1.0)   # CCW outer, CW holes for manifold's Positive fill rule
                cs = m3.CrossSection([np.asarray(g_.exterior.coords)[:-1]] + [np.asarray(i.coords)[:-1] for i in g_.interiors])
                ex = m3.Manifold.extrude(cs, z1_ - z0_ + .002).translate((0, 0, z0_ - .001))
                band = ex if band is None else band + ex
            zb = z1_
        if levers.get("weldsbbig"):   # diagnostic: blocker covering all of L (does the CLI honour blockers at all?)
            band = m3.Manifold.cube((30, 30, 30), True)
        WELD_SB[group] = band; info["support_blocker"] = dict(d=d_, volume=band.volume())
    assert CTL or not info["slivers"], ("sliver rule", info["slivers"])
    layout[group + "~E"] = dict(layout[group]); layout[group]["weld"] = layout[group + "~E"]["weld"] = dict(Rc=Rc, ov=ov, zt=zt)
    if levers.get("weldonly") == "L": del layout[group + "~E"]   # §25.14b diagnostic: L object alone on the plate
    EOV = {k_[2:]: v_ for k_, v_ in levers.items() if k_.startswith("e.")}   # E-object-only overrides (logged)
    for nm, mf, st in [x_ for x_ in ((group + "~E", Em, dict(C21GEAR, **EOV)), (group, Lm, dict(C21PLAIN, **{k_[2:]: v_ for k_, v_ in levers.items() if k_.startswith("l.")}))) if not (levers.get("weldonly") == "L" and x_[0].endswith("~E"))]:   # l.* = L-object overrides
        mv_, mt_ = W25.mesh(mf); t3 = mv_[mt_]
        nn = np.cross(t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None]
        a2 = np.zeros(len(mt_), dtype); a2["v"] = t3 + offset; a2["n"] = nn
        path = work / f"{nm.replace('~', '_')}-1.stl"
        with path.open("wb") as f:
            f.write(bytes(80) + len(a2).to_bytes(4, "little")); a2.tofile(f)
        plates[0]["objects"].append(dict(path=str(path), count=1, filaments=[1], assemble_index=[len(spec) + 1]))
        spec[str(len(spec) + 1)] = dict(name=nm, extruder=1, settings=st)
save("plates.json", dict(plates=plates)); save("objects.json", spec); save("layout.json", layout)
(out / "geometry.json").write_text(json.dumps(geo, indent=1))
(out / "lever.json").write_text(json.dumps(dict(levers=levers, blocker=BLOCK, obj=C21GEAR, eye_mod=EYE, zone=ZONE, core_mod=CORE, eyecyl=EYECYL, ot_local=OTW and dict(width=OTW, z_pivot=OTZ, R=EYECYL[0]), zones=ZONES and {f: [(z[0], z[1], z[2], z[3], z[4], ZW[z[0]]) for z in ZT[f]] for f in ZT}, zone_settings={k_: zone_settings(v_) for k_, v_ in ZW.items()}, braces=BRACES and dict(width=BRACES, parts=BRACE_PARTS), junction=JUNCTION and dict(box_pivot=JBOX, settings=JSET), split=SPLIT and split_log, elem=ELEM_LOG, weld=WELD and dict(Rc=WELD[0], ov=WELD[1], lugs=LUGS, l_settings=C21PLAIN, e_settings=C21GEAR, legs=split_log)), indent=1))
run("assemble", [BS, "--load-settings", "machine.json;process.json", "--load-filaments", "f1.json;f2.json;f3.json;f4.json",
                 "--load-assemble-list", "plates.json", "--arrange", "0", "--orient", "0",
                 "--export-3mf", str(work / "assembled.3mf")])
run("name", [sys.executable, str(TOOLS / "patch3mf.py"), "assembled.3mf", "named.3mf", "objects.json"])


# ---- blocker paint + eye/pedestal modifier (paint11 method, own frame) ----
def transform(node):
    a = np.array([float(x) for x in node.get("transform").split()]).reshape(4, 3)
    assert np.allclose(a[:3], np.eye(3)); return a[3]


named = work / "named.3mf"
FACES = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
paint_log = {}
with zipfile.ZipFile(named) as zin, zipfile.ZipFile(work / "paint.3mf", "w", zipfile.ZIP_DEFLATED) as z:
    model = ET.fromstring(zin.read("3D/3dmodel.model"))
    obj = {o.get("id"): o for o in model.findall(".//{*}object")}
    meta = {}
    for i, item in enumerate(model.findall(".//{*}item"), 1):
        c = obj[item.get("objectid")].find(".//{*}component")
        path = next(v for k, v in c.attrib.items() if k.endswith("}path")).lstrip("/")
        key = spec[str(i)]["name"]
        meta[path] = (key, transform(item) + transform(c) - np.array(layout[key]["offset"]))
    for f in zin.infolist():
        raw = zin.read(f)
        if f.filename in meta:
            key, delta = meta[f.filename]
            xml = ET.fromstring(raw)
            v = np.array([[float(p.get(t)) for t in "xyz"] for p in xml.findall(".//{*}vertex")]) + delta
            T = np.array([[int(p.get(t)) for t in ("v1", "v2", "v3")] for p in xml.findall(".//{*}triangle")])
            tri = v[T]; cen = tri.mean(1)
            rr = np.linalg.norm(cen[:, :2], axis=1)
            # bore, eye inboard (top) face, eye/pedestal surface: centroid r <= .90 within the eye/pedestal height.
            mask = (rr <= .90) & (cen[:, 2] <= .2751) & (cen[:, 2] >= -2.156)
            if WELD and levers.get("weldblock") == "1":   # §25.13 weld: E fully blocked (pilot 7 had no support within R1.0 of the eye);
                wd_ = layout[key]["weld"]                    # L blocked on its cut faces (internal to the union)
                mask = np.ones(len(cen), bool) if key.endswith("~E") else \
                    mask | ((rr <= wd_["Rc"] - wd_["ov"] + .005) & (cen[:, 2] <= wd_["zt"] + .005) & (cen[:, 2] >= -2.156))
            paint_log[key] = dict(blocked=int(mask.sum()) if BLOCK else 0, verified_vertices=len(v))
            if BLOCK:
                assert mask.sum() > 500 or (WELD and not key.endswith("~E")), (key, mask.sum())
                ids = iter(mask)
                # §25.9e seam pinned on the piston side: enforce the seam on eye/bore triangles within +-12 deg of the piston direction
                pdir = -math.pi / 2 if "_L_" in key else math.pi / 2
                ang = np.arctan2(cen[:, 1], cen[:, 0])
                seam = mask & (np.abs((ang - pdir + math.pi) % (2 * math.pi) - math.pi) <= math.radians(12)) if levers.get("seam") == "piston" else np.zeros(len(mask), bool)
                paint_log[key]["seam_enforced"] = int(seam.sum())
                sids = iter(seam)
                raw = re.sub(rb'<triangle\s[^>]+?/>', lambda m: m[0][:-2] + (b' paint_supports="8"' if next(ids) else b'') + (b' paint_seam="4"' if next(sids) else b'') + b'/>', raw)
            L_ = layout[key]
            for mi, (mname, st, mv, mf, sub) in enumerate(mods_for(np.array(L_["pivot_lo"]), np.array(L_["pivot_hi"]), key)):
                ident = str(300 + 10 * list(meta).index(f.filename) + mi)
                uid = str(uuid.uuid5(uuid.NAMESPACE_URL, key + "/" + mname))
                pts = mv - delta
                text = f'<object id="{ident}" p:UUID="{uid}" type="model"><mesh><vertices>'
                text += ''.join('<vertex x="%.8f" y="%.8f" z="%.8f"/>' % tuple(p) for p in pts)
                if sub == "normal_part":   # support blocker on the eye part: same mask as the main mesh (centroid r <= .90)
                    cen_ = mv[mf].mean(1); pm = (np.linalg.norm(cen_[:, :2], axis=1) <= .90) & (cen_[:, 2] <= .2751) if BLOCK else np.zeros(len(mf), bool)
                    paint_log[key]["eye_part_blocked"] = int(pm.sum()); paint_log[key]["eye_part_triangles"] = len(mf)
                    text += '</vertices><triangles>' + ''.join('<triangle v1="%d" v2="%d" v3="%d"%s/>' % (*p, ' paint_supports="8"' if b else '') for p, b in zip(mf, pm))
                else:
                    text += '</vertices><triangles>' + ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(p) for p in mf)
                raw = raw.replace(b"</resources>", (text + "</triangles></mesh></object></resources>").encode())
        if f.filename == "3D/3dmodel.model":
            for name, (key, delta) in meta.items():
                L_ = layout[key]
                for mi, (mname, st, mv, mf, sub) in reversed(list(enumerate(mods_for(np.array(L_["pivot_lo"]), np.array(L_["pivot_hi"]), key)))):
                    ident = str(300 + 10 * list(meta).index(name) + mi); uid = str(uuid.uuid5(uuid.NAMESPACE_URL, key + "/" + mname))
                    m = next(m for m in re.finditer(rb'<component\s[^>]+/>', raw) if name.encode() in m[0])
                    added = re.sub(rb'objectid="[^"]+"', f'objectid="{ident}"'.encode(), m[0])
                    added = re.sub(rb'p:UUID="[^"]+"', f'p:UUID="{uid}"'.encode(), added)
                    raw = raw[:m.end()] + added + raw[m.end():]
        if f.filename == "Metadata/model_settings.config":
            for name, (key, delta) in meta.items():
                L_ = layout[key]
                for mi, (mname, st, mv, mf, sub) in enumerate(mods_for(np.array(L_["pivot_lo"]), np.array(L_["pivot_hi"]), key)):
                    ident = str(300 + 10 * list(meta).index(name) + mi); uid = str(uuid.uuid5(uuid.NAMESPACE_URL, key + "/" + mname))
                    pos = raw.index(b'</object>', raw.index(b'value="' + key.encode() + b'"'))
                    attrs = ''.join(f'<metadata key="{k}" value="{v}"/>' for k, v in st.items())
                    if sub == "normal_part": attrs += '<metadata key="extruder" value="1"/>'
                    text = (f'<part id="{ident}" subtype="{sub}" uuid="{uid}"><metadata key="name" value="{mname}"/>{attrs}'
                            f'<mesh_stat face_count="{len(mf)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/></part>')
                    raw = raw[:pos] + text.encode() + raw[pos:]
        z.writestr(f, raw)
(work / "paint.3mf").replace(named)
(out / "paint25.json").write_text(json.dumps(paint_log, indent=1))
project = out / ("P4-legs.3mf")
run("slice", [BS] + (["--no-check"] if WELD else []) + ["--slice", "0", "--export-3mf", str(project), str(named)])   # §25.13 deviation: E/L intersect by design (weld ring); conflict check replaced by the weld/excess gates
with zipfile.ZipFile(project) as z:
    assert not z.testzip()
    for p in ("Metadata/plate_1.gcode", "Metadata/slice_info.config", "Metadata/model_settings.config"):
        z.extract(p, work)
for script, fn in (("plate_times.py", "times.json"), ("gcode_mass.py", "mass.json")):
    with (out / fn).open("w") as f:
        subprocess.run([sys.executable, str(TOOLS / script), str(work)], check=True, stdout=f)
g = (work / "Metadata/plate_1.gcode").read_text()
T = re.findall(r"(?m)^\s*T([0-3])\s*$", g)
trans = sum(a != b for a, b in zip(T, T[1:]))
t = json.loads((out / "times.json").read_text())
sec = lambda s: sum(int(v) * {"h": 3600, "m": 60, "s": 1}[u] for v, u in re.findall(r"(\d+)([hms])", s))
total = sum(sec(p["total"]) for p in t.values()); grams = sum(sum(p["grams"]) for p in t.values())
sha = hashlib.sha256(project.read_bytes()).hexdigest()
print(f"P4 SLICED {project} sha256 {sha} time {total}s grams {grams:.3f} transitions {trans} tools {sorted(set(T))}")
(out / "cost.json").write_text(json.dumps(dict(sha256=sha, seconds=total, grams=grams, transitions=trans, legs=legs), indent=1))
for n in ("assembled", "named"):
    (work / (n + ".3mf")).unlink()
