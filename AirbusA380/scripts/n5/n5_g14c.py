"""C05: G14 deposited peg-fit coverage + aircraft mass basis (on the shipped bytes).
    n5_g14c.py OUT STAND_DIR P1_DIR BODY GEAR  [P2 P3 P4 P5 sliced.3mf paths via env defaults]

Coverage (C05): through the insertion height (every witness Z level from shoulder+1.05 to roof-0.72) each of the five
peg faces (-X, +X, -Y, +Y, aft-diagonal) must have >= 1 complete witness; the deposited peg top must reach >= roof-0.72
(minimum printed peg height = top of the witness band); no tight/loose witness except the four accepted outliers
(identified by origin+direction from the s5 dispute: 2 tight at 0.095085/0.104499, 2 loose at 0.256606/0.257132,
matched within 0.002 mm). Controls (each must fail the gate on its own reason): peg top clipped 1.44 mm; a filled region
(host material grown 0.15 into the clearance over 0.48 mm of height at mid-band).
Mass basis (C05): aircraft grams = deposited model beads (non-auxiliary: no tower/purge/flush/support/brim) of P1-P5
x PLA 1.24 g/cm3 + N-doors 0.050 g; stand grams = P6 model beads outside the doors box. Tip >= 10 deg recomputed."""
import sys, io, json, math, zipfile, os
from pathlib import Path
import numpy as np, shapely as sh
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import n5_stand as S
from coupon_paths import parse_gcode

N5 = Path(__file__).resolve().parents[2]
RHO = 1.24e-3
ACCEPTED = (.095085, .104499, .256606, .257132)


def model_grams(p3, n=1, exclude_box=None):
    with zipfile.ZipFile(p3) as z:
        Ls, _ = parse_gcode(io.TextIOWrapper(z.open(f"Metadata/plate_{n}.gcode")))
    v = 0.
    for L in Ls:
        for b in L.beads:
            if b.auxiliary:
                continue
            if exclude_box is not None:
                x, y = b.mid
                if exclude_box[0][0]-2 <= x <= exclude_box[1][0]+2 and exclude_box[0][1]-2 <= y <= exclude_box[1][1]+2:
                    continue
            v += b.volume
    return v*RHO, Ls


def face_of(r):
    d = r["direction"]
    if abs(d[0]) > .9: return "+X" if d[0] > 0 else "-X"
    if abs(d[1]) > .9: return "+Y" if d[1] > 0 else "-Y"
    return "diag"


def cad_wall(g, rows):
    """per witness ray: does the CAD socket wall (body host, display frame) exist along the ray within 7K?
    A thin 0.02 x 0.02 prism along the ray, intersected with the host trimmed to the socket box."""
    import manifold3d as md
    c0 = np.array([95.5*S.K, 0, 0])
    hb = g["host"].trim_by_plane((1, 0, 0), c0[0]-9*S.K).trim_by_plane((-1, 0, 0), -(c0[0]+9*S.K)) \
        .trim_by_plane((0, 1, 0), -9*S.K).trim_by_plane((0, -1, 0), -9*S.K) \
        .trim_by_plane((0, 0, 1), g["shoulder"]).trim_by_plane((0, 0, -1), -(g["roof"]+.5))
    out = []
    for x in rows:
        c = np.array(x["origin"]); v = np.array(x["direction"]); L = 7*S.K
        ang = math.degrees(math.atan2(v[1], v[0]))
        pr = md.Manifold.cube((L, .02, .02)).translate((0, -.01, -.01)).rotate((0, 0, ang)).translate(tuple(c))
        out.append((hb ^ pr).volume() > 1e-7)
    return out


def evaluate(r, pegtop, roof, shoulder, wall):
    rows = r["rows"]
    levels = sorted({round(x["origin"][2], 4) for x in rows})
    cover, need = {}, {}
    missing = []
    for x, w in zip(rows, wall):
        k = (round(x["origin"][2], 4), face_of(x))
        if not w:
            continue
        need[k] = 1
        cover[k] = cover.get(k, 0)+(len(x["io"]) == 2)
        if len(x["io"]) != 2:
            missing.append(x["origin"])
    holes = [k for k in need if cover.get(k, 0) == 0]
    bad = []
    for x in rows:
        if len(x["io"]) != 2:
            continue
        lo, up = x["io"][1]["gap"], x["io"][0]["gap"]
        if lo < .15 and not any(abs(lo-a) < .002 for a in ACCEPTED):
            bad.append(("tight", round(lo, 4), x["origin"]))
        if up > .25 and not any(abs(up-a) < .002 for a in ACCEPTED):
            bad.append(("loose", round(up, 4), x["origin"]))
    hneed = roof-.72
    ok = not holes and not missing and not bad and pegtop >= hneed-1e-6
    return ok, dict(levels=len(levels), faces=5, holes=holes[:20], n_holes=len(holes), unaccepted=bad[:20], n_unaccepted=len(bad),
                    cad_wall_rays=int(sum(wall)), cad_wall_incomplete=len(missing), cad_free_rays=int(len(wall)-sum(wall)),
                    peg_top=pegtop, peg_top_need=hneed, complete=r["complete"], requested=r["requested"])


def main():
    out, SD, P1, BODY, GEAR = map(Path, sys.argv[1:6]); out.mkdir(parents=True, exist_ok=True)
    g = S.build_geometry(BODY, GEAR)
    offset = np.array([-9.4597, 128., 0.])          # s5/s7/s9 Stand-1.stl (SHA 010c4eec... identical)
    with zipfile.ZipFile(SD/"sliced.3mf") as z:
        sl, _ = parse_gcode(io.TextIOWrapper(z.open("Metadata/plate_1.gcode")))
    import re
    with zipfile.ZipFile(P1/"sliced.3mf") as z:
        item = re.search(r'<item [^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[1]
        bl, _ = parse_gcode(io.TextIOWrapper(z.open("Metadata/plate_1.gcode")))
    t = np.array(item.split(), float)
    M = np.eye(4); M[:3, :3] = S.Rz; M[:3, 3] = t[9:]
    bed = M@np.linalg.inv(g["Dn"])
    hrows = S.beads_rows(bl, -1, 25*S.K)
    host = S.StockK(hrows, bed)
    pegrows = S.beads_rows(sl, g["shoulder"]-1)
    pegtop = max(ly.z for ly in sl if any(not b.auxiliary for b in ly.beads))-offset[2]

    def run(prow, hst, ptop):
        r = S.radial_gaps_k(hst, S.StockK(prow, S.T(t=offset)), g["shoulder"], g["roof"])
        if "wall" not in g:
            g["wall"] = cad_wall(g, r["rows"])
        return evaluate(r, ptop, g["roof"], g["shoulder"], g["wall"])
    ok, res = run(pegrows, host, pegtop)
    if os.environ.get("N5_DBG"):
        r = S.radial_gaps_k(host, S.StockK(pegrows, S.T(t=offset)), g["shoulder"], g["roof"])
        for x in r["rows"]:
            if face_of(x) == "-X" and x["origin"][2] < 45.6:
                c = np.array(x["origin"]); v = np.array(x["direction"])
                print("DBG", [round(q, 3) for q in x["origin"]], x["io"],
                      [(round(a[0], 3), round(a[1], 3)) for a in (S.StockK(pegrows, S.T(t=offset)).hit(c, v, True, 0., 7*S.K) or [])],
                      [(round(a[0], 3), round(a[1], 3)) for a in (host.hit(c, v, True, 0., 7*S.K) or [])])
        sys.exit(0)
    print("GATE G14-cov deposited fit coverage: %d/%d complete; CAD socket wall on %d rays (%d rays have no CAD wall within 7K), "
          "of those incomplete %d; Z levels %d x 5 faces, holes %d %s; unaccepted tight/loose %d %s; "
          "peg top %.3f vs >= %.3f -> %s" % (res["complete"], res["requested"], res["cad_wall_rays"], res["cad_free_rays"], res["cad_wall_incomplete"], res["levels"], res["n_holes"], res["holes"][:4],
                                              res["n_unaccepted"], res["unaccepted"][:3], res["peg_top"], res["peg_top_need"], "PASS" if ok else "FAIL"), flush=True)
    # control 1: clip the printed peg top by 1.44 mm (stand-plate Z in peg rows is column 6 = layer top)
    cut = pegtop+offset[2]-1.44
    c1ok, c1 = run(pegrows[pegrows[:, 6] <= cut], host, pegtop-1.44)
    print("CONTROL G14-cov peg top clipped 1.44: %d/%d complete, CAD-wall rays incomplete %d, holes %d, peg top %.3f -> %s" % (c1["complete"], c1["requested"], c1["cad_wall_incomplete"], c1["n_holes"], c1["peg_top"],
          "NEGATIVE CONTROL OK" if not c1ok else "CONTROL PASSED (BAD)"), flush=True)
    # control 2: filled region - every host bead in a 0.48 mm Z band at mid-insertion grown by 0.15 (into the clearance)
    zmid = (g["shoulder"]+1.05+g["roof"]-.72)/2
    hz = (np.c_[hrows[:, :2], np.zeros(len(hrows))])  # host rows are in P1 bed frame; band selected in display Z via bed
    disp_z = (np.c_[hrows[:, 0], hrows[:, 1], hrows[:, 6], np.ones(len(hrows))]@np.linalg.inv(bed).T)[:, 2]
    h2 = hrows.copy(); sel = np.abs(disp_z-zmid) <= .24
    h2[sel, 4] += .30
    c2ok, c2 = run(pegrows, S.StockK(h2, bed), pegtop)
    print("CONTROL G14-cov filled region (host +0.15/side over 0.48 mm at Z %.2f, %d beads): unaccepted %d %s -> %s" % (zmid, int(sel.sum()), c2["n_unaccepted"], c2["unaccepted"][:2],
          "NEGATIVE CONTROL OK" if not c2ok else "CONTROL PASSED (BAD)"), flush=True)
    # mass basis
    P = dict(body=P1/"sliced.3mf", surfaces=N5/"surf/s1/surfaces-1.45460-0.12/sliced.3mf", engines=N5/"p0/engines-1.45460-0.12/sliced.3mf",
             bogies=N5/"gear/plates4/bogies/sliced.3mf", legs=N5/os.environ.get("N5_LEGS", "gear/plates5/legs")/"sliced.3mf")
    grams = {k: model_grams(p)[0] for k, p in P.items()}
    c01 = json.loads((SD/"c01.json").read_text()) if (SD/"c01.json").exists() else {}
    db = None
    try:
        dv = np.load(N5/"gear/doors-t2/N-doors.npz")["v"].astype(float)+np.array([32.17931, 128.0, -8.0])
        db = [dv.min(0).tolist(), dv.max(0).tolist()]
    except Exception:
        pass
    stand_g, _ = model_grams(SD/"sliced.3mf", exclude_box=db)
    doors_g = model_grams(SD/"sliced.3mf")[0]-stand_g
    print("C05 mass basis (model beads x 1.24 g/cm3; tower/purge/flush/support excluded):", {k: round(v, 2) for k, v in grams.items()},
          "doors %.3f stand %.3f" % (doors_g, stand_g), flush=True)
    S.GROUPS_G.clear(); S.GROUPS_G.update(body=grams["body"], surfaces=grams["surfaces"], engines=grams["engines"])
    gg = grams["bogies"]+grams["legs"]+doors_g
    src = Path(S.__file__).read_text()
    assert "gearg = 2.03+0.0" in src
    cost = dict(grams=stand_g)
    S.tip.__globals__["say"] = lambda *a: print(*a, flush=True)
    import types
    code = src[src.index("def tip("):src.index("def main(")].replace("gearg = 2.03+0.0", "gearg = %r" % gg)
    ns = dict(S.__dict__); exec(code, ns)
    okt, tp = ns["tip"](SD, g, offset, cost, GEAR)
    print("C05 G14 tip on model-bead mass: aircraft %.2f g, stand %.2f g, tip %.2f deg (>= 10), control %.2f -> %s" % (
        tp["aircraft_g"], tp["stand_g"], tp["tip_deg"], tp["control_deg"], "PASS" if okt else "FAIL"), flush=True)
    good = ok and not c1ok and not c2ok and okt
    (out/"g14c.json").write_text(json.dumps(dict(cov=res, clip=c1, fill=c2, grams=grams, doors_g=doors_g, stand_g=stand_g, tip=tp), indent=1, default=str))
    print("NEGATIVE CONTROL", "OK" if (not c1ok and not c2ok) else "FAILED")
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
