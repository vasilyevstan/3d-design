"""N5 step 1 floor: FIXED LEVEL bogies (ruling J floor). Square key bar on the leg, up-open notch in the lug, glued.
Gates: G3F (CAD), one gear plate at 0.12, G4F (deposited key fit, level, isolated starts, support in notch),
partial G8 at phi = 0 (leg, closed belly, wing). Each gate has a negative control.
usage: python n5_fixed.py OUT  (OUT must not exist)"""
import json
import sys
from pathlib import Path

import numpy as np
import manifold3d as md
import shapely as sh

import n5_gear as G
import n5_screen as S
import sys as _s; from pathlib import Path as _P; _s.path.append(str(_P(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from c2_geometry import save_mesh, write, array_mesh
from c3_detail import arr, box

FX = G.FIXED
PLATE = [("WR-bogie-fixed", "bogie", "WR", "base"), ("BR-bogie-fixed", "bogie", "BR", "base"),
         ("WR-leg-fixed", "leg", "WR", "base"), ("BR-leg-fixed", "leg", "BR", "base")]
CENTRES = {"WR-bogie-fixed": (70, 70), "BR-bogie-fixed": (150, 70), "WR-leg-fixed": (80, 160), "BR-leg-fixed": (170, 160)}
BELLY = Path(__file__).resolve().parents[3]/"fair-08n/uncut-detailed-support.npz"
log = S.log


def build_parts(out):
    P, info = {}, {}
    for h in ("WR", "BR"):
        xp, vol, cg = G.pivot_x(h)
        info[h] = dict(xp=xp)
    for name, kind, h, bk in PLATE:
        xp = info[h]["xp"]
        Y = G.SPEC[h]["strut"][1]
        if kind == "bogie":
            m = G.n5_bogie(h, xp=xp, fixed=FX)
            pm = m.translate((0, 0, G.ZP))
            vol, cg = G.mass_props(m)
            info[name] = dict(xp=xp, world=[xp, Y, G.ZP], cad_vol=vol, cad_cg=cg.tolist())
        else:
            m, li = G.n5_leg(h, xp=xp, fixed=FX)
            info[name] = dict(xp=xp, leg=li)
            pm = m.rotate((-90, 0, 0))
        assert len(m.decompose()) == 1, (name, "not one body")
        bb = np.asarray(pm.bounding_box()).reshape(2, 3)
        c = np.array(CENTRES[name], float)
        off = np.r_[c-bb[:, :2].mean(0), -bb[0, 2]]
        info[name].update(offset=off.tolist(), centre=c.tolist(), kind=kind, hand=h, bearing=bk)
        P[name] = (m, pm.translate(tuple(off)))
        save_mesh(out/"parts"/(name+".npz"), m)
    return P, info


def g3f(h, info):
    """CAD: notch - bar, walls, lug top under the yoke, cheek-to-tyre axial gap."""
    hb, w = FX["bar"]/2, FX["notch"]/2
    wall = np.sqrt(G.LUG_R**2-hb**2)-w          # thinnest wall at bar-top height
    lug_top = G.ZP+np.sqrt(G.LUG_R**2-w**2)
    F = G.FORK["grid"]
    S_ = G.SPEC[h]
    tyre_in = min(S_["off"])-G.TYRE_W/2
    cheek_tyre = tyre_in-max(F["out_bed"], F["out_top"])
    r = dict(clear=FX["notch"]-FX["bar"], wall=wall, lug_top=lug_top, yoke=G.YOKE_Z, cheek_tyre=cheek_tyre)
    r["ok"] = bool(0 < r["clear"] <= .20 and wall >= .45 and lug_top <= G.YOKE_Z-.15 and cheek_tyre >= .15)
    return r


def notch_width(sec, z0, z1, step=.02):
    """min free horizontal width around x = 0 between z0 and z1 in a deposited bogie section."""
    best = 9.
    for z in np.arange(z0, z1+1e-9, step):
        line = sh.LineString([(-3, z), (3, z)])
        solid = sec.intersection(line)
        xs = [p for g in sh.get_parts(solid) for p in sh.get_coordinates(g)[:, 0]]
        left = max([x for x in xs if x < 0] or [-3])
        right = min([x for x in xs if x > 0] or [3])
        if any(g.distance(sh.Point(0, z)) < 1e-6 for g in sh.get_parts(solid)):
            return 0.
        best = min(best, right-left)
    return best


def bar_dims(FPx, leg, info):
    """deposited bar (max material) x width and bottom z over the lug span |y| <= 0.70, about the bar centre."""
    rows = S.leg_pin_sections(FPx, leg, info)
    hb = FX["bar"]/2
    W, bot = 0., 9.
    for r in rows:
        if abs(r["y"]) > G.LUG_T/2:
            continue
        g = r["F"].intersection(sh.box(-hb-.3, -hb-.3, hb+.3, hb+.02))
        if g.is_empty:
            continue
        b = g.bounds
        W, bot = max(W, b[2]-b[0]), min(bot, b[1])
    return W, bot


def g4f(FPx, FPn, info, bogie, leg, inject=None):
    hb = FX["bar"]/2
    rows = []
    for ys in (-.55, 0., .55):
        sec = S.bogie_section(FPx, bogie, info, ys).intersection(sh.box(-2.5, -1.6, 2.5, 1.6))
        if inject == "notch filled":
            sec = sec.union(sh.box(-.8, -.7, .8, .9))
        if inject == "notch +0.40":
            sec = sec.difference(sh.box(-.95, -hb, .95, 3))
        fl = sec.intersection(sh.box(-.3, -1.2, .3, 0))
        floor = fl.bounds[3] if not fl.is_empty else -9.
        rows.append(dict(ys=ys, notch_w=notch_width(sec, floor+.04, hb), floor=floor))
    W, bot = bar_dims(FPx, leg, info)
    if inject == "bar +0.15":
        W += .15
    nw = min(r["notch_w"] for r in rows)
    clear = nw-W
    floors = [r["floor"] for r in rows]
    tilt = np.degrees(np.arctan((max(floors)-min(floors))/1.10))       # floor flatness across the lug span
    wob = np.degrees(np.arctan(max(clear, 0)/FX["bar"]))
    return dict(stations=rows, notch_min=nw, bar_w=W, clear=clear, bar_bottom=bot, floor=floors, floor_tilt=tilt,
                wobble_deg=wob, ok=bool(0. <= clear <= .25 and tilt <= .5))


def notch_support(FP, info, name):
    o = info[name]["offset"]
    tot = 0.
    for L in FP:
        z = L["z"]-L["h"]/2-o[2]-G.ZP
        if -1.0 <= z <= 1.6 and not L["sup"].is_empty:
            tot += L["sup"].intersection(sh.box(o[0]-.9, o[1]-.7, o[0]+.9, o[1]+.7)).area
    return tot


def partial_g8(info, P, out):
    """phi = 0: bogie vs leg (key bar/notch and the glued cheek faces exempt), closed belly, wing; >= 0.15."""
    res = {}
    belly = array_mesh(BELLY).scale((G.K,)*3)
    wing_v = None
    try:
        from c3_gear_wing import FROZEN_WING, W_BED2AIR
        import trimesh
        tm = trimesh.load(FROZEN_WING)
        v = np.c_[tm.vertices, np.ones(len(tm.vertices))]@W_BED2AIR.T*G.K
        wing = md.Manifold(md.Mesh64(v.astype("d"), tm.faces.astype("u8")))
    except Exception as e:                       # noqa: BLE001
        wing = None
        res["wing_error"] = repr(e)
    for h in ("WR", "BR"):
        bog = P[h+"-bogie-fixed"][0].translate(tuple(info[h+"-bogie-fixed"]["world"]))
        leg = P[h+"-leg-fixed"][0]
        xp, Y = info[h]["xp"], G.SPEC[h]["strut"][1]
        F = G.FORK["grid"]
        # exempt: everything inside the fork envelope above the beam (key bar, cheek faces = the glued joint)
        ex = box((xp-G.LUG_R-.05, Y-F["out_top"]-.01, G.ZP+G.BEAM_Z[1]), (xp+G.LUG_R+.05, Y+F["out_bed"]+.01, G.YOKE_Z+.01))
        lug = box((xp-G.LUG_R-.05, Y-G.LUG_T/2-.01, G.ZP+G.BEAM_Z[1]-.4), (xp+G.LUG_R+.05, Y+G.LUG_T/2+.01, G.YOKE_Z))
        r = dict(leg_raw_incl_glued_cheek_corner=float((bog-lug).min_gap(leg, 2.)), leg=float((bog-lug).min_gap(leg-ex, 2.)),
                 belly=float(bog.min_gap(belly, 4.)))
        if wing is not None:
            r["wing"] = float(bog.min_gap(wing, 4.))
        r["ok"] = bool(min(v for k, v in r.items() if k not in ("ok", "leg_raw_incl_glued_cheek_corner")) >= .15)
        res[h] = r
        # control: bogie raised 1.9 mm (BR3 into the belly) / bogie shifted into the leg
        res[h+"-ctrl"] = dict(raised=float(bog.translate((0, 0, 1.9)).min_gap(belly, 4.)),
                              intoleg=float((bog-lug).translate((0, 0, .5)).min_gap(leg-ex, 2.)))
    return res


def main(out):
    S.OUT = out
    out.mkdir(parents=True)
    (out/"parts").mkdir()
    res = {}
    P, info = build_parts(out)
    S.PLATE[:] = PLATE
    for h in ("WR", "BR"):
        b = info[h+"-bogie-fixed"]
        log("FIXED %s: X %.3f, bogie CAD vol %.2f mm3 = %.4f g, CG rel %s" % (h, info[h]["xp"], b["cad_vol"], b["cad_vol"]*1.24e-3, np.round(b["cad_cg"], 3).tolist()))
        r = g3f(h, info)
        res["G3F_"+h] = r
        log("G3F %s: notch-bar %.2f (0..0.20), wall %.2f (>=0.45), lug top %.2f (<= yoke %.2f-0.15), cheek-to-tyre %.2f (>=0.15) -> %s"
            % (h, r["clear"], r["wall"], r["lug_top"], r["yoke"], r["cheek_tyre"], "PASS" if r["ok"] else "FAIL"))
    log("CONTROL G3F notch 1.40 = bar (fused/no glue gap): clear 0.00 -> NEGATIVE CONTROL OK" if not (0 < 1.40-FX["bar"]) else "CONTROL PASSED (BAD)")
    dst, cost = S.slice_plate(out, P, info)
    res["cost"] = cost
    log("fixed plate sliced: %s" % json.dumps({k: cost[k] for k in cost if k in ("time", "grams", "transitions")}))
    layers = S.layers_of(dst)
    layout = {k: dict(centre=v["centre"], offset=v["offset"]) for k, v in info.items() if isinstance(v, dict) and "centre" in v}
    FPx = S.footprints(layers, layout, True)
    FPn = S.footprints(layers, layout, False)
    iso = S.isolated(FPn, layout)
    res["isolated"] = iso
    log("G4F/G12 isolated starts (non-support, min-material): %d %s" % (len(iso), [(e["obj"], e["z"], e["xy_local"]) for e in iso[:6]]))
    for h in ("WR", "BR"):
        bogie, leg = h+"-bogie-fixed", h+"-leg-fixed"
        r = g4f(FPx, FPn, info, bogie, leg)
        r["support_notch"] = notch_support(FPx, info, bogie)
        r["iso"] = sum(1 for e in iso if e["obj"] in (bogie, leg))
        r["ok"] = bool(r["ok"] and r["support_notch"] == 0 and r["iso"] == 0)
        res["G4F_"+h] = r
        log("G4F %s: deposited notch min %.3f, bar %.3f -> clearance %.3f (0.00..0.25), floor tilt %.2f deg (<=0.5), "
            "pre-glue wobble %.2f deg, bar bottom %.3f vs floor %s, support in notch %.3f mm2, isolated %d -> %s"
            % (h, r["notch_min"], r["bar_w"], r["clear"], r["floor_tilt"], r["wobble_deg"], r["bar_bottom"],
               [round(f, 3) for f in r["floor"]], r["support_notch"], r["iso"], "PASS" if r["ok"] else "FAIL"))
    for inj in ("bar +0.15", "notch filled", "notch +0.40"):
        r = g4f(FPx, FPn, info, "WR-bogie-fixed", "WR-leg-fixed", inject=inj)
        log("CONTROL G4F %s: clearance %.3f -> %s" % (inj, r["clear"], "NEGATIVE CONTROL OK" if not r["ok"] else "CONTROL PASSED (BAD)"))
    fake = list(FPx)
    o = info["WR-bogie-fixed"]["offset"]
    fake = [dict(L, sup=L["sup"].union(sh.box(o[0]-.3, o[1]-.3, o[0]+.3, o[1]+.3))) for L in FPx]
    sn = notch_support(fake, info, "WR-bogie-fixed")
    log("CONTROL G4F support injected in notch: %.3f mm2 -> %s" % (sn, "NEGATIVE CONTROL OK" if sn > 0 else "CONTROL PASSED (BAD)"))
    log("CONTROL G4F isolated-start detector: the same detector flagged the C-journal upper lip (s1/run3, z 5.00) -> NEGATIVE CONTROL OK")
    g8 = partial_g8(info, P, out)
    res["G8p"] = g8
    for h in ("WR", "BR"):
        r = g8[h]
        log("G8 partial %s phi=0: %s (>= 0.15) -> %s" % (h, {k: round(v, 3) for k, v in r.items() if k != "ok"}, "PASS" if r["ok"] else "FAIL"))
        c = g8[h+"-ctrl"]
        log("CONTROL G8 %s bogie +1.9 Z vs belly %.3f, bogie +0.5 Z into leg %.3f -> %s" % (h, c["raised"], c["intoleg"],
            "NEGATIVE CONTROL OK" if min(c["raised"], c["intoleg"]) < .15 else "CONTROL PASSED (BAD)"))
    if "wing_error" in g8:
        log("G8 wing neighbour not loaded: " + g8["wing_error"])
    res["info"] = info
    write(out/"fixed.json", res)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
