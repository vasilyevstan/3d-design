"""C0-B upright joint coupons and their C0-N controls. All dimensions are local mm.

``specimens()`` yields (name, plate, bodies, metadata). A body is one printed
piece, not one feature: e.g. the pawl belongs to the cassette. Journal masks
are clearance volumes, never printable parts. All other metadata is JSON-safe.
The neutral print pose is distinct from seated contact; coincident stop or
latch faces in the print pose would weld. No slice or load result is implied.
"""

from math import ceil, cos, radians, sin, sqrt, tan

from manifold3d import CrossSection, FillRule, Manifold


SIDE = .30
LIP = 4.565  # BF1 in the MRW forward-CG column; coupon skin datum, not a traced bay
LAYER = .12
FIRST = .20


def _box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1-x0, y1-y0, z1-z0)).translate((x0, y0, z0))


def _poly(points):
    return CrossSection([points], FillRule.EvenOdd)


def _xz(section, y0, y1):
    if not isinstance(section, CrossSection):
        section = _poly(section)
    return section.extrude(y1-y0).rotate((90, 0, 0)).translate((0, y1, 0))


def _pose(part, h, degrees):
    return part.translate((0, 0, -h)).rotate((0, degrees, 0)).translate((0, 0, h))


def _on_grid(z):
    return round(FIRST + LAYER * ceil((z-FIRST)/LAYER - 1e-8), 8)


def _circle(r, h):
    return CrossSection.circle(r, 96).translate((0, h))


def _round_pin(h):
    # Ø1 across XY, flats 0.02 deep at both Z poles; both faces share the layer grid.
    return _circle(.50, h) ^ _poly([(-.51, h-.48), (.51, h-.48),
                                     (.51, h+.48), (-.51, h+.48)])


def _bore(r, h, floor, roof):
    """Round lower race, 1:1 upper flanks. A low roof closes on two sidewalls."""
    points = []
    for i in range(73):
        a = radians(135 + 270*i/72)
        points.append((r*cos(a), h+(floor if sin(a) < 0 else r)*sin(a)))
    ex = r/sqrt(2)
    if roof < r*sqrt(2):
        x = r*sqrt(2)-roof
        points.extend([(x, h+roof), (-x, h+roof)])
    else:
        # Preserve the 45° flanks even when snapping the crown upwards.
        points.extend([(ex, h+roof-ex), (0, h+roof), (-ex, h+roof-ex)])
    return _poly(points)


def _post(x, y, top, width=.54, neck=.20):
    """Same-piece sacrificial post; the neck is 0.20 tall and 0.20 across."""
    return (_box(x-width/2, x+width/2, y-width/2, y+width/2, 0, top-neck)
            + _box(x-neck/2, x+neck/2, y-width/2, y+width/2, top-neck, top+.04))


def _base(kind, source):
    return {"kind": kind, "provenance": "a380-ruling.md "+source,
            "pose": "T0 upright; local Z up; bed Z=0; dimensions in mm",
            "draped_lines": [], "controls": [],
            "physical_status": "release, break-free, lock force, detent hold and support removal unperformed"}


def _control(meta, source, ids, defect, gates):
    meta["control_of"] = source
    meta["controls"] = ids
    meta["injection"] = defect
    meta["expected_failure"] = gates


def _f7():
    return {
        "status": "inputs only; no T1 load sign-off",
        "weight_bound_N": .981, "weight_bound_g": 100,
        "replace_bound_with": "sliced airframe-plus-gear mass times 1.10",
        "contact_cases": ["22 nominal tread patches", "each unit raised and lowered 0.12 mm",
                          "each truck at both J2 limits"],
        "share": "worst determinate support subsets per unit; 200-draw Monte Carlo supplemental only",
        "vertical": "2 * share_max * W", "horizontal": "0.2 W separately in +X,-X,+Y,-Y",
        "catch_friction": 0, "required": {
            "stop_bearing_max_MPa": 10, "stop_area_min_mm2": .5, "stop_offset_min_mm": .40,
            "loaded_catch_overlap_after_deflection_and_0.10_tolerance_min_mm": .30,
            "anti_cam_min_deg": 5, "hook_root_min_mm": .90,
            "pawl_root_and_catch": "two connected sliced beads >=0.80 mm or single-bead bound <=10 MPa",
            "spring_strain_max": .02, "across_layer_allowable_max_MPa": 20,
            "report": "J1 moment, reaction member, shear, bending, bearing and layer peel for each case"},
        "independent_controls": {
            "stop_only_removed": "2g drives >1 degree beyond the seated stop or overloads the pawl root",
            "pawl_only_removed": "0.2 W in the fold direction defeats down retention"},
        "not_evaluated": "whole-aircraft patch shares, sliced sections, elastic deflection, stresses and margins",
    }


def _j1(axis, gap, defect=None, slider=False, feature_masks=False, nose=False):
    wing = axis == "X"
    h = 9.56 if wing else (10.88 if slider else 11.00)
    name = "B_LB_slider" if slider else f"B_HA_{'WLG_X' if wing else 'BLG_Y'}_g{round(gap*100):03d}"
    # The starboard WLG is a rigid -90° Z transform: local +X (aft fold on
    # the BLG) becomes aircraft -Y (inboard); local +Y becomes aircraft +X.
    def frame(p):
        return [p[1], -p[0], p[2]] if wing else list(p)

    def world(s):
        return s.rotate((0, 0, -90)) if wing else s

    pr=.50 if nose else .60
    pinprof = _poly([(-pr, h), (0, h-pr), (pr, h), (0, h+pr)])
    pin = _xz(pinprof, -1.60, 1.60)
    crown = _on_grid(h+sqrt(2)*(pr+gap))-h
    race = _bore(pr+gap, h, .96 if not nose else .86, crown)
    # Both fixed bearing cheeks grow off a sloping buttress from the rear
    # uprights; the moving fork anchors the diamond pin at BOTH of its ends.
    ybands = [(-.85, -.25), (.25, .85)]
    host = (_box(-5.15, -4.25, -3.72, 1.98, 0, h+1.30)
            + _box(-4.65, 3.92, -3.72, -3.12, 0, h+1.30)
            + _box(-4.65, 3.92, -3.95, -3.12, LIP, LIP+.60))
    voids = {}
    for i, (a, b) in enumerate(ybands):
        dx = .20 if defect == "shift" and i == 1 else 0
        hole = race.translate((dx, 0))
        wall = race.offset(.56)
        bracket = _poly([(-4.56, h-5.10), (-.12, h-1.02), (.22, h-.62),
                         (.22, h+.72), (-4.56, h+.72)])
        host += _xz((wall+bracket)-hole, a, b)
        voids[f"J1_cheek_{i+1}"] = _xz(hole-pinprof, a, b)

    e = .60
    stem = _xz([(-e-.49, 2.48), (-e+.49, 2.48), (.14, h-3.00),
                (-.84, h-3.00)], -.50, .50)
    strut = stem + _post(-e, 0, 2.48, .74)
    for side in (-1, 1):
        a, b = sorted((side*1.15, side*1.90))
        earbase = _box(-.84, .14, a, b, h-2.63, h-2.21)
        trunk = _box(-.91, .07, -.50, .50, h-3.95, h-3.71)
        ear = (_xz(_circle(1.05, h), a, b)
               + _box(-.84, .14, a, b, h-2.53, h+.16))
        strut += ear + Manifold.batch_hull([earbase, trunk])
    strut += pin
    # Separate axial tracks on the fork for the hard stop and the latch.
    # The shoulder goes up at -X under table load; the catch goes up at +X
    # when the leg folds. Both locking faces approach, not fuse, at neutral.
    s0, s1, stop_angle = 2.80, 3.80, 7.2
    stop_a, stop_b = -1.99, -1.15
    shoulder = _xz([(-s1, h), (-s1, h-.53), (-.38, h-2.57),
                    (.18, h-.44), (.18, h)], stop_a, stop_b)
    strut += shoulder
    stop = _pose(_box(-4.98, -s0, stop_a, stop_b, h, h+.69), h, stop_angle)
    # Connect only the far end of the fixed pad; that attachment by itself
    # lies outside the swept radius of the moving shoulder.
    if defect != "stop":
        host += stop
    rcatch = 2.65
    catch_a, catch_b = 1.15, 2.05
    # Horizontal radial face at 0°, with a gusset and 0.90-wide catch root.
    catchprof = _poly([(-.16, h), (rcatch, h), (rcatch, h-.90),
                       (.18, h-2.55), (-.16, h-.90)])
    # A square lower corner sweeps beyond the nominal hook radius even
    # after release. Bound the dog by its actual rotary envelope.
    catch = _xz(catchprof ^ _circle(rcatch, h), catch_a, catch_b)
    strut += catch

    bodies = {"cassette": host, "strut": strut}
    meta = _base("L-B" if slider else "H-A", "§F1,F3–F5,F7; R1.9,R2,R3 H/L,R5")
    meta.update(axis=axis, unit="WLG starboard" if wing else "BLG",
                pivot_mm=frame((0, 0, h)), axis_vector=frame((0, 1, 0)),
                fold_axis_vector=frame((0, -1, 0)),
                parameters={"pin_diagonal_mm": 2*pr, "cheek_mm": .60, "radial_gap_mm": gap,
                            "axial_side_gap_mm": SIDE, "nominal_float_mm": 2*SIDE,
                            "pin_floor_gap_mm": .36, "pin_roof_gap_mm": round(crown-pr, 6),
                            "bay_lip_z_mm": LIP, "skin_mm": .60,
                            "crop_note": "local trial fixture, not a registered full bay or tread patch"},
                stop={"present": defect != "stop", "neutral_to_contact_deg_about_axis": stop_angle,
                      "shoulder_radii_mm": [s0, s1], "width_mm": stop_b-stop_a,
                      "coincident_area_when_seated_mm2": (s1-s0)*(stop_b-stop_a),
                      "contact_normal": frame((sin(radians(stop_angle)), 0, cos(radians(stop_angle)))),
                      "print_pose_shoulder_point_mm": frame((-3.3, (stop_a+stop_b)/2, h)),
                      "print_pose_strut_load_line_mm": frame((-e, 0, 2.48)),
                      "neutral_rake_offset_mm": e, "fold_direction": "opposite positive seating rotation"},
                f7=_f7(), anchors=[{"body": "strut", "at_mm": frame((-e, 0, 2.48)),
                                     "purpose": "removable crop pedestal beneath lower strut"}])

    if not slider:
        L, t, delta, z0 = 5.20, .50, .60, h+.36
        xr, yr = rcatch+.51, -4.15
        yf = yr+.04+L+.99
        # L is the unobstructed single-bead span from the END of the clamp
        # to the START of the wide hook. Relieve the lip under this span.
        host -= _box(xr-.88, xr+1.35, -4.10, -3.02, h-.02, h+1.80)
        host += (_box(xr-.52, xr+.52, yr-.46, -3.30, h-.92, h-.40)
                 + _box(xr-.52, xr+.52, yr-.46, yr+.04, h-.63, z0+1.02))
        face_angle = 30 if defect == "cam" else -4
        inner = rcatch-.50
        slope = tan(radians(face_angle))
        # z(x) has positive slope for a closing (-X) reaction on the pawl.
        z_inner = z0-slope*(inner-rcatch)
        z_back = z0-slope*(xr+.47-rcatch)
        hook = _xz([(inner, z_inner), (xr+.47, z_back), (xr+.47, z0+1.02),
                    (inner+.14, z0+1.02), (inner, z0+.79)], yf-.99, yf+.03)
        spring = _box(xr-t/2, xr+t/2, yr-.10, yf+.02, z0, z0+.80)
        # Stem descends to an accessible, externally backed release pad; the
        # sacrificial post is under the stem, not in the hinge or flexure.
        tabz = LIP+1.20
        tab = (_box(xr-.02, xr+.99, yf-.10, yf+1.14, tabz, tabz+.84)
               + _box(xr+.24, xr+.75, yf-.10, yf+.45, tabz+.44, z0+.64)
               + _box(xr-.02, xr+.75, yf-.20, yf+.45, z0+.18, z0+.74))
        if defect != "pawl":
            host += spring + hook + tab + _post(xr+.49, yf+.15, tabz)
        bodies["cassette"] = host
        meta["pawl"] = {
            "present": defect != "pawl", "catch_present": True, "spring_length_mm": L,
            "spring_thickness_mm": t, "spring_height_mm": .80, "release_deflection_mm": delta,
            "nominal_strain_1_5_t_delta_over_L2": 1.5*t*delta/L**2,
            "hook_face_signed_deg_from_radial_in_print_pose": face_angle, "engagement_mm": .50,
            "hook_root_width_mm": 1.02, "catch_width_mm": catch_b-catch_a,
            "spring_root_mm": frame((xr, yr+.04, z0+.40)), "contact_point_mm": frame((rcatch-.25, yf-.50, z0+slope*.25)),
            "contact_normal_toward_hook": frame((sin(radians(face_angle)), 0, cos(radians(face_angle)))),
            "release_direction": frame((1, 0, 0)), "tab_xy_mm": [1.01, 1.24],
            "tab_inside_lip_mm": tabz-LIP, "reach_face_mm": frame((xr+.49, yf+.40, tabz)),
        }
        if defect != "pawl":
            meta["anchors"].append({"body": "cassette", "at_mm": frame((xr+.49, yf+.15, tabz)),
                                    "purpose": "remove tab post before actuation"})
    else:
        # Opposed integral heads cannot pass through the stationary sleeve.
        # The +Y head is also the bolt: it lies above the folding strut dog
        # when engaged and clears that dog's axial band when slid toward -Y.
        x, z = 2.75, h+.90
        a, b = -3.62, -2.42  # sleeve lies OUTSIDE the swept moving fork
        hole = _poly([(x-.75, z-.66), (x+.75, z-.66),
                      (x+.75, z+.66), (x-.75, z+.66)])
        bar = _poly([(x-.45, z-.30), (x+.45, z-.30),
                     (x+.45, z+.30), (x-.45, z+.30)])
        sleeve = _xz(hole.offset(.48)-hole, a, b)
        # A dogleg buttress holds the sleeve from the +X side; it never
        # substitutes for either bolt head.
        buttress = (_box(x+1.76, x+2.28, -3.72, b, z-.75, z+.92)
                    + _box(x+1.05, x+2.18, a, b, z-.75, z+.92))
        host -= _box(x-1.26, x+1.69, -4.32, -2.98, z-.75, z+.86)
        host += (sleeve + buttress
                 + _box(x+1.78, x+2.28, -3.72, -3.12, 0, z+.01)
                 + _box(x+.32, x+2.28, -3.72, -3.12, 0, .66))
        bolt = _xz(bar, a-.98, 2.04)
        for ya, yb, px, py in [(a-1.09, a-.30, x, a-.96), (b+1.60, 2.04, x+1.11, 1.55)]:
            bolt += _box(x-.93, x+1.37, ya, yb, z-.30, z+.46)
            bolt += _post(px, py, z-.30, .48)
        bodies = {"cassette": host, "strut": strut, "slider": bolt}
        voids["slider_guide"] = _xz(hole-bar, a, b)
        meta["slider"] = {"direction_to_release": frame((0, -1, 0)), "tested_stroke_mm": 1.44,
                          "travel_to_each_retainer_mm": [1.60, .30], "shaft_mm": [.90, .60],
                          "sleeve_opening_mm": [1.50, 1.32], "head_width_mm": 2.30,
                          "engaged_dog_y_band_mm": [catch_a, catch_b],
                          "head_post_removal_plane_z_mm": z-.30,
                          "note": "remove both head posts before translating"}
    meta["journal_voids"] = {k: world(v) for k, v in voids.items()}
    if feature_masks:
        masks={"stop":("cassette",stop),"catch":("strut",catch),"pin":("strut",pin),"strut":("strut",stem)}
        if not slider:masks.update(hook=("cassette",hook),flexure=("cassette",spring))
        else:masks["slider"]=("slider",bolt)
        return {k:(owner,world(s)) for k,(owner,s) in masks.items()}
    if defect:
        controls = {"stop": (["N6", "F3-stop", "F7-stop-only"], "fixed stop pad removed; moving shoulder and latch unchanged", ["MG0/MG4", "F7 2g"]),
                    "pawl": (["N7", "F7-pawl-only"], "pawl, its tab and tab post removed; catch and stop unchanged", ["MG4", "F7 fold-direction 0.2W"]),
                    "cam": (["N8"], "hook underside tilted to +30 degrees from radial", ["MG4"]),
                    "shift": (["N11"], "second cheek bore shifted +0.20 in local X; pin unchanged", ["MG2"])}
        ids, injection, gates = controls[defect]
        _control(meta, name, ids, injection, gates)
        name = f"N_{ids[0]}_{axis}_{defect}"
    return name, "N" if defect else "B", {k: world(v) for k, v in bodies.items()}, meta


def _clevis():
    h, g, lug_width, cheek = 2.48, .30, .75, .50
    pin = _round_pin(h)
    race = _bore(.50+g, h, .84, _on_grid(h+sqrt(2)*(.50+g))-h)
    a = lug_width/2 + SIDE
    b = a + cheek
    beam = _box(-3.73, -3.00, -b, b, 0, h+.12)
    for side in (-1, 1):
        y0, y1 = sorted((side*a, side*b))
        beam += _xz([(-3.37, 0), (1.43, 0), (1.43, h-.08),
                     (.80, h+.62), (-3.37, h+.62)], y0, y1)
    beam += _xz(pin, -a-.24, a+.24)
    wall = race.offset(.50)
    lug = _xz((wall+_poly([(-.50, h+.48), (.50, h+.48), (.50, h+4.40),
                           (-.50, h+4.40)]))-race, -lug_width/2, lug_width/2)
    floor = wall.bounds()[1]
    lug += _post(0, 0, floor+.03, .48)
    width = 2*b
    meta = _base("P-A", "§F1,F4–F5,F9.1; R3 P-A,R4,R5")
    meta.update(axis="Y", pivot_mm=[0, 0, h], axis_vector=[0, 1, 0], unit="BLG",
                parameters={"pin_diameter_mm": 1., "pin_across_z_flats_mm": .96,
                            "cheek_mm": cheek, "lug_mm": lug_width, "radial_gap_mm": g,
                            "axial_side_gap_mm": SIDE, "strut_vs_truck_sweep_deg": [0, 100]},
                packaging={"lane_mm": 2.750, "available_beam_mm": 2.750-2*SIDE,
                           "actual_axial_stack_mm": width, "over_budget_mm": round(width-(2.750-2*SIDE), 6),
                           "status": "R3 cheek/lug and F4 gaps cannot all fit the stated R3 beam width; not a packaging pass"},
                anchors=[{"body": "strut_lug", "at_mm": [0, 0, floor+.03],
                          "purpose": "remove lug pilot post before pitching"}],
                journal_voids={"J2_lug": _xz(race-pin, -lug_width/2, lug_width/2)})
    return "B_PA_BLG_g030", "B", {"truck_clevis": beam, "strut_lug": lug}, meta


def _socket(alpha=95):
    h, r, gap, wall, width = 2.68, .80, .30, .50, 2.255-2*SIDE
    # Knob on truck, C jaws on strut, opening DOWN. The knob starts on its
    # own neck; neither its first layer nor either jaw starts on the race.
    R = r+gap
    def wedge(angle):
        return _xz([(0, h), (4*tan(radians(angle/2)), h-4),
                    (-4*tan(radians(angle/2)), h-4)], -2, 2)

    ball = Manifold.sphere(r, 96).translate((0, 0, h))
    cavity = Manifold.sphere(R, 96).translate((0, 0, h))
    # Snap the floor under the ball to a three-layer Z allowance.
    lower = Manifold.sphere(1, 96).scale((R, R, r+.36)).translate((0, 0, h))
    cavity += lower ^ _box(-2, 2, -2, 2, 0, h)
    blank = _xz(_circle(R+wall, h), -width/2, width/2)
    opening = wedge(alpha)
    shell = (blank-cavity)-opening
    strut = shell + _box(-.43, .43, -.40, .40, h+1.42, h+4.1)
    theta = radians(alpha/2)
    # One common post footprint straddles the tips of BOTH test openings:
    # the N9 subtraction changes only the mouth, not the bed or support.
    jawx = (R+wall)*(sin(radians(47.5))+sin(radians(55)))/2
    post_top = h-(R+wall)*cos(radians(55))+.07
    for side in (-1, 1):
        strut += _post(side*jawx, .83, post_top, .48)
    neck = (_xz([(0, h), (1.76*tan(radians(27.5)), h-1.76),
                 (-1.76*tan(radians(27.5)), h-1.76)], -.28, .28)
            + _box(-.38, .38, -.48, .28, 0, h-.94))
    beam = _box(-2.35, 2.35, -width/2, -.26, 0, .68)
    truck = ball + neck + beam
    chord = 2*R*sin(theta)
    meta = _base("P-B", "§F1,F4–F5,F9.1; R3 P-B,R5 MG3")
    meta.update(axis="Y", pivot_mm=[0, 0, h], axis_vector=[0, 1, 0], unit="WLG",
                parameters={"alpha_deg": alpha, "knob_diameter_mm": 2*r, "radial_gap_mm": gap,
                            "socket_wall_mm": wall, "socket_axial_width_mm": width,
                            "neck_included_deg": 55, "trial_travel_deg": [-20, 20],
                            "stop_target_source": "coupon travel only, not a photo-C-derived stop"},
                retention={"equatorial_inner_mouth_chord_mm": chord,
                           "R5_MG3_max_chord_mm": 2*r-.30,
                           "excess_mm": chord-(2*r-.30),
                           "status": "prescribed alpha and radial gap exceed MG3; not a retention pass"},
                anchors=[{"body": "strut_socket", "at_mm": [s*jawx, .83, post_top],
                          "purpose": "remove jaw post before pitch"} for s in (-1, 1)],
                journal_voids={"J2_socket": (((cavity ^ blank)-opening)-truck)})
    name = "B_PB_WLG_a095"
    if alpha != 95:
        _control(meta, name, ["N9"], "opening increased to 110 degrees", ["MG3"])
        return "N_N9_WLG_a110", "N", {"truck_knob": truck, "strut_socket": strut}, meta
    return name, "B", {"truck_knob": truck, "strut_socket": strut}, meta


def _door(zgap, defect=None, feature_masks=False):
    h = 6.08
    a, b = -1.10, 1.10
    pin, r = _round_pin(h), .80
    race = _bore(r, h, .48+zgap, .48+zgap)
    skin_offset = h-LIP
    blade_top = h-1.72
    sheet = _box(-skin_offset, -skin_offset+.60, -3, 3, 0, blade_top)
    door = sheet + _xz(pin, -1.89, 1.89)
    for lo, hi in [(-2.02, a-SIDE), (b+SIDE, 2.02)]:
        strap = _poly([(-skin_offset, h-2.18), (-skin_offset+.60, h-2.18),
                       (.39, h-.54), (.24, h+.23), (-.66, h+.19)])
        door += _xz(strap+_circle(.78, h), lo, hi)
    # The detent lug is on the INSIDE of the door. Construct it in the
    # closed pose and rotate to the hanging pose with the blade.
    z = LIP+.89
    lug = _xz([(h-.84, LIP+.54), (h-.20, LIP+.54), (h-.20, z+.43),
               (h, z+.43), (h, z+.90), (h-.28, z+1.18), (h-.84, z+1.18)], .72, 1.51)
    door += _pose(lug, h, 90)
    host = (_box(-3.63, -2.80, -3.76, 3.15, 0, h+.96)
            + _box(-3.30, h+1.25, -3.95, -3.46, 0, h+.96)
            + _box(-3.30, h+1.25, -4.28, -3.46, LIP, LIP+.60))
    outer = race.offset(.51)
    rib = _poly([(-3.10, h-1.35), (-.25, h-.25), (.20, h+.28), (-3.10, h+.72)])
    host += _xz((outer+rib)-race, a, b)
    # The relaxed detent overhangs the inboard lug by 0.15. The leaf is
    # under the detent in print; nothing is pre-intersected to simulate hold.
    dx = h+.38
    tip_y = .96
    root_y = tip_y-.20-3.0-.02
    host += (_box(dx-.47, dx+.47, -3.67, root_y+.02, z-.04, z+.76)
             + _box(dx-.225, dx+.225, root_y-.04, tip_y+.34, z, z+.60))
    finger = _xz([(h-.15, z+.04), (h+.16, z-.32), (dx+.18, z-.32),
                  (dx+.18, z+.37), (h-.15, z+.37)], tip_y-.20, tip_y+.34)
    host += finger + _post(dx+.09, tip_y+.06, z-.32)
    meta = _base("D-B", "§F1,F3–F5; R1.5–6,R1.8,R3 D-B,R5")
    meta.update(axis="Y", pivot_mm=[0, 0, h], axis_vector=[0, 1, 0],
                parameters={"pin_diameter_mm": 1., "pin_across_z_flats_mm": .96, "radial_xy_gap_mm": .30,
                            "knuckle_z_floor_and_roof_gap_mm": zgap, "side_gap_mm": SIDE,
                            "door_sheet_mm": [6., blade_top, .60], "bay_lip_z_mm": LIP,
                            "open_to_closed_about_axis_deg": -90, "closed_outer_surface_z_mm": LIP,
                            "detent_flexure_mm": [.45, 3.], "detent_interference_mm": .15,
                            "detent_nominal_strain": 1.5*.45*.15/3**2,
                            "detent_hold_requirement_unit_weights": 5, "detent_hold": "unmeasured"},
                anchors=[{"body": "bay", "at_mm": [dx+.09, tip_y+.06, z-.32],
                          "purpose": "remove detent post before closing"}],
                journal_voids={"door_knuckle": _xz(race-pin, a, b)})
    name = f"B_DB_door_z{round(100*zgap):03d}"
    if defect == "drape":
        # A flat pendant starts over the open sheet before it ever joins its
        # upper cantilever. Intentionally NOT declared as a vertex line.
        x, y = -skin_offset+.30, 2.69
        bottom = _on_grid(blade_top+.36)
        host += (_box(x-.32, x+.32, y-.26, y+.26, bottom, bottom+.65)
                 + _box(-2.96, x+.32, y-.26, y+.26, bottom+.46, bottom+.96))
        _control(meta, name, ["N10"], "undeclared flat draped pendant above open leaf", ["MG1", "MG0(d)"])
        meta["injection_face_mm"] = [x, y, bottom]
        name = "N_N10_draped_face"
    if defect == "proud":
        host += _xz(_poly([(-.45, LIP-.60), (.45, LIP-.60), (.45, h-.46),
                           (-.45, h-.46)])-race, a, b)
        _control(meta, name, ["MG7-proud"], "fixed barrel extends 0.60 below closed skin", ["MG7"])
        name = "N_MG7_barrel_proud"
    if feature_masks:
        return {"door_sheet":("door",sheet),"pin":("door",_xz(pin,-1.89,1.89)),
                "knuckle":("bay",_xz(outer-race,a,b)), "detent_finger":("bay",finger)}
    return name, "N" if defect else "B", {"bay": host, "door": door}, meta


def specimens():
    """Generate only F5 upright joints; F6 alternate architectures are not T0."""
    yield _j1("Y", .30)
    yield _j1("Y", .35)
    yield _j1("X", .30)
    yield _clevis()
    yield _socket()
    yield _door(.24)
    yield _door(.36)
    yield _j1("Y", .30, slider=True)
    for defect in ("stop", "pawl", "cam", "shift"):
        yield _j1("Y", .30, defect)
    # Independent X-axis controls exercise the WLG's lateral F7 load cases.
    for defect in ("stop", "pawl"):
        yield _j1("X", .30, defect)
    yield _socket(110)
    yield _door(.24, "drape")
    yield _door(.24, "proud")
