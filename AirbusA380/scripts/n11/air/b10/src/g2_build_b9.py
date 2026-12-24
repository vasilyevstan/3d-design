"""N10 G2 B9: add 4 half-round Y-face ribs (0.40 wide, 0.30 lead-in) to the run1 stand peg; nothing else changes.
usage: g2_build_b9.py OUT --h H [--hctl HC]          main run: stand + CTL plate (run1 coupons + the c2 rib coupon at HC)
       g2_build_b9.py OUT --cal H1,H2,...            calibration plate: rib coupons only (CAD protrusion H per coupon)
Rib centres (world, from the peg centre): +Y face x -4.90 / +4.90; -Y face x -4.90 / X_KEY (the aft-port key chamfer
occupies the -Y face from x 4.008 aft, so the 4th rib sits on the last flat at X_KEY; see the B9 report)."""
import sys, json, argparse, shutil
from pathlib import Path
import numpy as np
import manifold3d as md
import trimesh
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely import affinity

sys.path.insert(0, str(Path(__file__).resolve().parent))
from g2_common import *  # noqa

RUN1 = G2 / "run1"
ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--h", type=float, default=None, help="CAD rib protrusion from the peg face (stand)")
ap.add_argument("--hn", type=float, default=None, help="CAD rib protrusion of the -Y face ribs (default --h)")
ap.add_argument("--hctl", type=float, default=None, help="CAD rib protrusion of the c2 control coupon")
ap.add_argument("--cal", default=None)
ap.add_argument("--xkey", type=float, default=3.80)
ap.add_argument("--rf", type=float, default=0.20, help="root fillet radius (0: bare 0.40 half-round)")
a = ap.parse_args()
RF = a.rf
OUT = Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
B = json.loads((RUN1 / "build.json").read_text())
PEG_W = Polygon(B["peg_poly_world"])
YF_P, YF_N = PEG_W.bounds[3], PEG_W.bounds[1]
W_RIB, R_RIB, EMB, LEAD = 0.40, 0.20, 0.05, 0.30
RIBS = [(+1, -4.90), (+1, +4.90), (-1, -4.90), (-1, a.xkey)]


def rib_local(h):
    """rib section in (x along the face, v outward from the face); centred at x 0"""
    if h >= R_RIB:
        sec = unary_union([box(-R_RIB, -EMB, R_RIB, h - R_RIB), Point(0, h - R_RIB).buffer(R_RIB, quad_segs=48)])
        return sec.intersection(box(-1, -EMB, 1, h + 1))
    Rr = (R_RIB ** 2 + h ** 2) / (2 * h)
    seg = Point(0, h - Rr).buffer(Rr, quad_segs=256).intersection(box(-R_RIB, 0, R_RIB, h + 1))
    return unary_union([seg, box(-R_RIB, -EMB, R_RIB, 0.0)]).buffer(0)


def to_world(loc, side, xc):
    yf = YF_P if side > 0 else YF_N
    c = np.array(loc.exterior.coords)
    return Polygon(np.c_[xc + c[:, 0], yf + side * c[:, 1]])


def cs(poly):
    from shapely.geometry.polygon import orient
    return md.CrossSection([np.array(orient(poly, 1.0).exterior.coords[:-1], dtype=np.float64)])


def rib_section(h, side, xc):
    """rib + root fillets (closing of peg + rib with radius RF), cut to the rib window; embedded EMB into the peg"""
    raw = to_world(rib_local(h), side, xc)
    if RF <= 0:
        return raw
    C = unary_union([PEG_W, raw]).buffer(RF, quad_segs=48).buffer(-RF, quad_segs=48)
    yf = YF_P if side > 0 else YF_N
    win = box(xc - R_RIB - RF - 0.02, yf - EMB, xc + R_RIB + RF + 0.02, yf + 1.0) if side > 0 else box(xc - R_RIB - RF - 0.02, yf - 1.0, xc + R_RIB + RF + 0.02, yf + EMB)
    sec = C.intersection(win)
    sec = max(getattr(sec, "geoms", [sec]), key=lambda q: q.area)
    return Polygon(sec.exterior).simplify(0.002)


def rib_solid(h, side, xc, z0, z_lead_end):
    """full section z0..z_lead_end-LEAD, then a 0.30 lead-in whose protrusion falls linearly to 0 at z_lead_end"""
    full = rib_section(h, side, xc)
    sliver = to_world(box(-R_RIB, -EMB, R_RIB, 0.002), side, xc)
    z1 = z_lead_end - LEAD
    s = cs(full).extrude(z1 - z0).translate((0, 0, z0))
    s = s + md.Manifold.batch_hull([cs(full).extrude(0.005).translate((0, 0, z1 - 0.005)), cs(sliver).extrude(0.005).translate((0, 0, z_lead_end - 0.005))])
    return s, full


def ribs(h, z0, z_lead_end, hn=None):
    sol, secs = None, []
    for side, xc in RIBS:
        s, f = rib_solid(h if side > 0 or hn is None else hn, side, xc, z0, z_lead_end)
        sol = s if sol is None else sol + s
        secs.append(list(map(list, f.exterior.coords)))
    return sol, secs


def save(man, path, T=None):
    mg = man.to_mesh()
    v = np.array(mg.vert_properties)[:, :3]
    if T is not None: v = T(v)
    trimesh.Trimesh(v, np.array(mg.tri_verts), process=False).export(path)


def load_man(path):
    m = trimesh.load(path, force="mesh")
    return md.Manifold(md.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))


def coupon(h, off, height=12.0):
    """CTL-style coupon: the stand peg section (run1 PEG_W) on a 22 x 12 x 2 foot, with the 4 ribs at h (no ribs if h is None)"""
    foot = md.Manifold.cube((22, 12, 2.0)).translate((-11, -6, 0))
    peg = cs(PEG_W).extrude(height).translate((0, 0, 1.9))
    c = foot + peg
    if h is not None:
        r, _ = ribs(h, 1.9, 1.9 + height - 0.5)
        c = c + r
    return c.translate((off[0], off[1], 0))


if a.cal:
    hs = [float(v) for v in a.cal.split(",")]
    plates, meta = [], []
    for i, h in enumerate(hs):
        off = (-30.0 + 60.0 * (i % 2), -60.0 + 25.0 * (i // 2))
        c = coupon(h, off, height=4.0)
        nm = "cal-%02d.stl" % i
        save(c, OUT / nm, lambda v: v + BED_C)
        plates.append(dict(path=nm, count=1, filaments=[1], assemble_index=[i]))
        meta.append(dict(name=nm, h=h, off=list(off), centre_print=[128 + off[0], 128 + off[1]]))
    (OUT / "plates.json").write_text(json.dumps(dict(plates=[dict(plate_name="CAL", need_arrange=False, objects=plates)]), indent=1))
    (OUT / "cal.json").write_text(json.dumps(dict(coupons=meta, rf=RF, ribs=RIBS, yf=[YF_P, YF_N], peg_poly_world=B["peg_poly_world"]), indent=1))
    print("cal coupons", hs)
    sys.exit(0)

HM = B["HM"]
stand0 = load_man(RUN1 / "stand-world.stl")
z0 = B["peg_bottom_z"]; z_lead_end = B["peg_top_z"] - 0.5
rs, secs = ribs(a.h, z0, z_lead_end, a.hn)
stand = stand0 + rs
parts = stand.decompose()
print("status", stand.status(), "vol run1 %.3f -> %.3f (+%.4f mm3)  genus %d -> %d  comps %d" % (
    stand0.volume(), stand.volume(), stand.volume() - stand0.volume(), stand0.genus(), stand.genus(), len(parts)))
save(stand, OUT / "stand-world.stl")
save(stand, OUT / "stand-print.stl", lambda v: v + BED_C)
save(stand, OUT / "stand-body.stl", lambda v: w2b(v, HM))
shutil.copy(RUN1 / "ctl-peg-print.stl", OUT / "ctl-peg-print.stl")
shutil.copy(RUN1 / "ctl-post-print.stl", OUT / "ctl-post-print.stl")
objs = [dict(path="ctl-peg-print.stl", count=1, filaments=[1], assemble_index=[0]), dict(path="ctl-post-print.stl", count=1, filaments=[1], assemble_index=[1])]
if a.hctl is not None:
    save(coupon(a.hctl, (-40.0, 0.0)), OUT / "ctl-ribpeg-print.stl", lambda v: v + BED_C)
    objs.append(dict(path="ctl-ribpeg-print.stl", count=1, filaments=[1], assemble_index=[2]))
(OUT / "plates.json").write_text(json.dumps(dict(plates=[
    dict(plate_name="STAND", need_arrange=False, objects=[dict(path="stand-print.stl", count=1, filaments=[1], assemble_index=[0])]),
    dict(plate_name="CTL", need_arrange=False, objects=objs)]), indent=1))
B2 = dict(B)
B2.update(b9=dict(rib_h_cad=a.h, rib_h_cad_neg_y=(a.hn if a.hn is not None else a.h), root_fillet=RF, rib_h_ctl_cad=a.hctl, rib_width=W_RIB, rib_tip_radius=R_RIB, embed=EMB, lead_in=LEAD, ribs=RIBS,
                  rib_z=[z0, z_lead_end - LEAD, z_lead_end], rib_sections_world=secs, face_y=[YF_P, YF_N],
                  base_run=str(RUN1), base_stand_world_sha=sha(RUN1 / "stand-world.stl"), vol_run1=stand0.volume(), vol=stand.volume(),
                  ctl_ribpeg_offset=[-40.0, 0.0], ctl_ribpeg_height=12.0),
          volume_mm3=stand.volume(), genus=stand.genus(), components=len(parts))
(OUT / "build.json").write_text(json.dumps(B2, indent=1))
for f in ("belly.npz",):
    shutil.copy(RUN1 / f, OUT / f)
print("ribs h +Y %.3f -Y %s (ctl %s) x %s; z %.3f..%.3f (lead-in to %.3f)" % (a.h, a.hn, a.hctl, [r[1] for r in RIBS], z0, z_lead_end - LEAD, z_lead_end))
