"""c7 door lower-rear corner geometry per candidate (design units; dispute5 ruling): the corner circle r_c about
(38.6 - r_c, z_c), externally tangent to the cut circle RC_CUT about (AX, ARC_Z) and tangent to the vertical edge x 38.6.
The door/quarter sector split is the tangent angle about the arch centre."""
import math

AX, ARC_Z, AR = 39.08623266232655, 9.35, 11.6
X_EDGE = 38.6


def corner(rc, kerf):
    Rc = AR + 0.33 + kerf
    cx = X_EDGE - rc
    zc = ARC_Z + math.sqrt((Rc + rc) ** 2 - (AX - cx) ** 2)
    vx, vz = cx - AX, zc - ARC_Z; n = math.hypot(vx, vz)
    tp = (AX + vx / n * Rc, ARC_Z + vz / n * Rc)
    return {"rc": rc, "kerf": kerf, "rc_cut": Rc, "cx": cx, "zc": zc, "tan": tp,
            "a_arch": math.degrees(math.atan2(vz, vx)), "a_cnr": math.degrees(math.atan2(tp[1] - zc, tp[0] - cx)),
            "sliver_r": rc + kerf}


# T3: r 2.5, kerf 0.40 (Rc 12.33, sliver r 2.9); T4: kerf nominal 0.404 (A3 <= 0.405), r_c per dispute5 variant
GEOM = {"t3": corner(2.5, 0.40)}
for _r in (1.5, 1.0, 0.6):
    GEOM[f"t4r{_r}"] = GEOM[f"t4s{_r}"] = corner(_r, 0.404)   # t4s: same corner, rear quarter spliced to c6 stations
# T4 final (dispute6): r_c 1.5 literal; the sliver's 15-degree tangent runs on to x 39.13 (kerf 0.471 at z_c, 0.50 at
# z ~ 23.149 on the quarter's front face x 39.1); a tool-radius-free door-skin strip from the cut start x AX - RC_CUT
GEOM["t4"] = dict(corner(1.5, 0.404), sliver_xt=39.13, kerf_zc=0.471, z_face=23.149)
GEOM["t4"]["cut_start"] = AX - GEOM["t4"]["rc_cut"]
# dispute6 control blends (scratch builds by the builder): ctl_rc0 = T4 with r_c 0; ctl_cut10 = T4 with the door cut out +0.010
GEOM["ctl_rc0"] = corner(0.0, 0.404)
GEOM["ctl_cut10"] = dict(GEOM["t4"])
# T4b (dispute6 §9 allowance): t4s1.5's sliver (15-degree tangent to z_c at xt, flat z_c top to 39.7); the cut leaves the sill on
# the cut circle's tangent 5 degrees short of vertical: RC_T0 = (AX - RC_CUT cos 5, ARC_Z + RC_CUT sin 5), sill end RC_X0
GEOM["t4b"] = dict(corner(1.5, 0.404))
_t0 = (AX - GEOM["t4b"]["rc_cut"] * math.cos(math.radians(5)), ARC_Z + GEOM["t4b"]["rc_cut"] * math.sin(math.radians(5)))
GEOM["t4b"].update(rc_t0=_t0, cut_start=_t0[0] - (_t0[1] - 7.2) * math.tan(math.radians(5)), cut_end=_t0[0])
GEOM["ctlb_cut10"] = dict(GEOM["t4b"])
GEOM["ctlb_mn01"] = dict(GEOM["t4b"])
# per candidate: its own rebuilt control blends (dispute6 §4 cut +0.010, §5 folded station fixture)
CTL_OF = {"t4": ("ctl_cut10", "ctl_mn01"), "t4b": ("ctlb_cut10", "ctlb_mn01")}
