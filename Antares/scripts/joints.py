"""Captive hardware in millimetres. All vertices are in world coordinates.

The callback owns each finished mesh: add(object, "fixed" or tag, colour).
The functions don't clear the scene, change units, or rely on object selection.
Reserve the following spaces in the host solids (coordinates relative to pivot):

Door: u=+X, t=side*dY, h=dZ. Fixed anchor [-4.40,-3.08] x
[-1.10,1.10] x [-4.80,4.80]. End cheeks reach u=0.12, plus the
R1.10 pin. Rotor R2.45, |h|<=3.20-gap. The moving tongue is
u=1.79..4.40, t=-0.62..0.98 across the rotor height. Keep the body out
of the rotor's swept sector; remove material inside R(1.10+gap) from
any door skin overlapping the bore. The specified u>=1.60 skin needs no
such relief at the default gap (at 0.50 allow for the faceted hole).

Lid: u=direction*dX, v=dZ, w=Y-yc. Stations yc=-12,+12. Fixed
anchor u=-4.90..-2.95, v=-1.60..1.40, |w|<=4.00. Cheeks are at
2.60<=|w|<=4.00. Notch the lid for u<2.80 within |w|<=4.55:
this keeps its skin out of the shaft, capture cheeks and bore. Moving
tongue u=1.73..4.80, v=0.22..1.65, |w|<=2.60-gap. Barrel R2.36,
clipped to -2.24<=v<=2.18. Keep fixed shell clear of its motion.

Wheel: a=side*dY, r measured in XZ. Fixed collar a=-5.60..-3.08
(R3.05), axle R1.55, retaining head a=1.25..2.70 (R2.95).
Collar and head have a print flat at dZ=-2.45. Moving ring R4.35,
a=-3.08+gap..2.78, central through hole, enlarged recess from
a=1.25-gap outwards. A host wheel with R3.75 empty bore overlaps this
ring by 0.60 radially; keep fixed body/arch out of the whole wheel.

Integration/sweep: for the door use its (u,t) plane and for the lid use
its (u,v) plane. To clear a 0..theta opening, exclude the union of the
barrel disk and the tab rectangle above rotated over [0,theta], extruded
across the stated rotor width, then expanded by gap in all directions.
Also exclude the swept *host panel* itself; the hinge envelope alone is
not the panel envelope. Conservative radial bounds for the tabs alone are
4.561 (door) and 5.076 (lid). Within the specified travel, the disk
stays >=0.63/0.59 from its door/lid back rail;
the rotating tabs stay at u>=-1.20/-1.65 respectively. Flat cheek ends
give the axial gap, and the hole inradius exceeds the pin radius by gap.
For a wheel, reserve r<=4.35 over its rotating axial band plus clearance,
except for the designed shaft/counterbore and its union to the tyre.
The R2.95 head cannot fit the R(1.55+gap) working bore: even its flat-
to-crown width 5.40 exceeds the largest bore diameter (<4.11).

Fixed 32-degree keys protrude from both fork cheeks into open pockets
at the ends of the moving barrel. The radial flanks meet over a finite
area at +/-34 degrees (door), +/-53 (direction=-1 bonnet), or +/-52
(direction=+1 boot). Every key and opposing crown has 'stop' in its
object name. They overlap their own structural supports; union each
rigid group separately. No additional external keepout. Stops are
centred CAD angles, not measured strength or backlash under load.
At 0.40 clearance the two door contact patches total >2.34 mm² and
the four lid patches >3.58 mm²; this is face area, not a load rating.
There is no detent at 0; a sill/ledge must set closure. Wheel permits
continuous rotation. Door barrel reaches |y|=27.10 at a 24.65 pivot.

Horizontal wheel heads start below the shaft and cannot start in air.
Use wheel_print_stem() once per wheel unless equivalent *external*
support is provided. It is not hardware and is never added implicitly.
Door/lid shoes and panel support in the host depend on its actual shell.
"""

from math import ceil, cos, floor as floor_int, isfinite, pi, radians, sin

import bmesh
import bpy


_N = 64


def _check(gap, orientation):
    if orientation not in (-1, 1):
        raise ValueError("side/direction must be +1 or -1")
    if not isfinite(gap) or not 0.35 <= gap <= 0.50:
        raise ValueError("qualified gap range is 0.35..0.50 mm")


def _mesh(name, verts, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def _box(name, frame, u0, u1, v0, v1, a0, a1):
    """Local (u,v) is the bearing plane and a is the spindle coordinate."""
    verts = [frame(u, v, a) for a in (a0, a1) for u, v in
             ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7)]
    faces += [(i, (i+1) % 4, (i+1) % 4+4, i+4) for i in range(4)]
    return _mesh(name, verts, faces)


def _turn(name, frame, profile, floor=None, roof=None):
    """Closed revolution of a simple (axial, radial) polygon; no duplicate poles.

    Optional v flats cut the *outside* along a ray; the shorter bore rays
    are untouched. A constant bore inradius is specified via _bore().
    """
    verts, rows, faces = [], [], []
    for a, radius in profile:
        row = []
        for i in range(_N if radius else 1):
            c, s = cos(2*pi*i/_N), sin(2*pi*i/_N)
            r = radius
            if floor is not None and r*s < floor:
                r = floor/s
            if roof is not None and r*s > roof:
                r = roof/s
            row.append(len(verts))
            verts.append(frame(c*r, s*r, a))
        rows.append(row)
    for lo, hi in zip(rows, rows[1:] + rows[:1]):
        if len(lo) == len(hi) == 1:
            continue
        for i in range(_N):
            j = (i+1) % _N
            if len(lo) == 1:
                faces.append((lo[0], hi[i], hi[j]))
            elif len(hi) == 1:
                faces.append((lo[i], lo[j], hi[0]))
            else:
                faces.append((lo[i], lo[j], hi[j], hi[i]))
    return _mesh(name, verts, faces)


def _bore(radius, gap):
    return (radius + gap) / cos(pi/_N)


def _tidy(obj):
    # Boolean unions partition coincident planes. Sub-micron slivers can collapse
    # at STL float precision after the car or coupon is positioned on a bed.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00005)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.0002, verts=list(bm.verts),
                             edges=list(bm.edges), delimit=set())
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def _fuse(base, *tools):
    """Real solid union, not joined overlapping mesh islands."""
    for cutter in tools:
        mod = base.modifiers.new("Material union", 'BOOLEAN')
        mod.operation, mod.solver, mod.object = 'UNION', 'MANIFOLD', cutter
        deps = bpy.context.evaluated_depsgraph_get()
        ev = base.evaluated_get(deps)
        fused = bpy.data.meshes.new_from_object(ev, depsgraph=deps)
        base.modifiers.remove(mod)
        old, consumed = base.data, cutter.data
        base.data = fused
        bpy.data.objects.remove(cutter, do_unlink=True)
        for data in (old, consumed):
            if data.users == 0:
                bpy.data.meshes.remove(data)
    return _tidy(base)


def _fork(name, frame, r, inner, outer, anchor, beam, back):
    pin = _turn(name, frame, [(-outer, 0), (-outer, r), (outer, r), (outer, 0)])
    cheeks = [_box(name+" cheek", frame, back[0], 0.12, *beam, a, b)
              for a, b in ((-outer, -inner), (inner, outer))]
    rail = _box(name+" back", frame, *back, *anchor, -outer, outer)
    return _fuse(pin, *cheeks, rail)


def _sector(name, frame, inner_r, outer_r, a0, a1, lo, hi, flats=None):
    """Annular sector with genuinely planar radial flanks (angles in degrees)."""
    step = 360/_N
    angles = [lo, *(i*step for i in range(floor_int(lo/step)+1, ceil(hi/step))), hi]
    verts, faces = [], []
    for angle in angles:
        c, s = cos(radians(angle % 360)), sin(radians(angle % 360))
        # Insert off-grid flank rays into the same faceted circle, not outside it.
        scale = cos(pi/_N)/cos(radians(angle % step - step/2))
        outer = outer_r*scale
        if flats:
            if outer*s < flats[0]:
                outer = flats[0]/s
            elif outer*s > flats[1]:
                outer = flats[1]/s
        for r, a in ((inner_r*scale, a0), (outer, a0),
                     (outer, a1), (inner_r*scale, a1)):
            verts.append(frame(c*r, s*r, a))
    for i in range(len(angles)-1):
        base = 4*i
        for k in range(4):
            n = (k+1) % 4
            faces.append((base+k, base+n, base+4+n, base+4+k))
    faces += [(3, 2, 1, 0), tuple(range(len(verts)-4, len(verts)))]
    return _mesh(name, verts, faces)


def _stopped_rotor(add, tag, name, frame, reach, outer, depth, travel, gap, tab, flats=None):
    h, bore = reach-gap, _bore(1.10, gap)
    core = h-depth
    rotor = _turn(name+" barrel", frame,
                  [(-core, bore), (-core, outer), (core, outer), (core, bore)],
                  *(flats or (None, None)))
    leaf = _box(name+" leaf", frame, *tab, -h, h)
    add(_fuse(rotor, leaf), tag, 'black')
    for hand, end in ((-1, " A"), (1, " B")):
        def span(p, q):
            return (p, q) if hand > 0 else (-q, -p)
        # The central barrel remains a completely closed ring. The end crowns
        # overlap its ends by 0.35 and the full-height moving leaf along +u.
        crown = _sector(name+" moving stop"+end, frame, bore+0.035, outer-0.035,
                        *span(core-0.35, h-0.06), 180+16+travel, 540-16-travel,
                        (flats[0]+0.02, flats[1]-0.02) if flats else None)
        key = _sector(name+" fixed stop"+end, frame, 0.92, outer-0.012,
                      *span(core+gap, reach+0.55), 180-16, 180+16)
        add(crown, tag, 'black')
        add(key, 'fixed', 'black')


def door_joint(add, tag, x, y, z, side, gap=0.4):
    _check(gap, side)
    def frame(u, v, a):
        return (x+u, y+side*v, z+a)
    fixed = _fork(tag+" door fork", frame, 1.10, 3.20, 4.80,
                  (-1.10, 1.10), (-1.10, 1.10), (-4.40, -3.08))
    add(fixed, 'fixed', 'black')
    _stopped_rotor(add, tag, tag+" door", frame, 3.20, 2.45, 1.80, 34, gap,
                   (1.79, 4.40, -0.62, 0.98))


def lid_joint(add, tag, x, z, direction, gap=0.4):
    _check(gap, direction)
    for yc in (-12.0, 12.0):
        def frame(u, v, a):
            return (x+direction*u, yc+a, z+v)
        name = f"{tag} {yc:+g}"
        fixed = _fork(name+" lid fork", frame, 1.10, 2.60, 4.00,
                      (-1.60, 1.40), (-1.10, 0.60), (-4.90, -2.95))
        add(fixed, 'fixed', 'black')
        _stopped_rotor(add, tag, name+" lid", frame, 2.60, 2.36, 1.60,
                       53 if direction < 0 else 52, gap, (1.73, 4.80, 0.22, 1.65),
                       (-2.24, 2.18))


def wheel_joint(add, tag, x, y, z, side, gap=0.4):
    _check(gap, side)
    def frame(u, v, a):
        return (x+u, y+side*a, z+v)
    spindle = _turn(tag+" wheel spindle", frame,
                    [(-5.60, 0), (-5.60, 3.05), (-3.08, 3.05), (-3.08, 1.55),
                     (1.25, 1.55), (1.25, 2.95), (2.70, 2.95), (2.70, 0)],
                    floor=-2.45)
    add(spindle, 'fixed', 'silver')
    a, b, step = -3.08+gap, 2.78, 1.25-gap
    small, large = _bore(1.55, gap), _bore(2.95, gap)
    bearing = _turn(tag+" wheel race", frame,
                    [(a, small), (a, 4.35), (b, 4.35),
                     (b, large), (step, large), (step, small)])
    add(bearing, tag, 'silver')


def wheel_print_stem(add, tag, x, y, z, side, bed_z=0.0):
    """Optional removable outboard head support, identical to the coupon's.

    The upright clears the tyre face by 0.68; only its accessible 1.28-mm
    wide nib contacts the head. Foot ends at outward a=6.10 (3.20 beyond
    the tyre face). Snip the nib after bed removal. No support inside race.
    """
    _check(0.40, side)
    if not isfinite(bed_z) or bed_z >= z-3.82:
        raise ValueError("the stem needs a bed below the nib")
    def frame(u, v, a):
        return (x+u, y+side*a, z+v)
    foot_v = bed_z-z
    post = _box(tag+" head post", frame, -1.0, 1.0, foot_v, -2.25, 3.58, 4.86)
    foot = _box(tag+" post foot", frame, -2, 2, foot_v, foot_v+1.14, 3.60, 6.10)
    av = [(2.56, -2.49), (3.89, -3.82), (3.89, -3.21), (2.56, -1.88)]
    verts = [frame(u, v, a) for u in (-0.64, 0.64) for a, v in av]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7)]
    faces += [(i, (i+1) % 4, (i+1) % 4+4, i+4) for i in range(4)]
    nib = _mesh(tag+" snip-off wheel print stem", verts, faces)
    add(_fuse(nib, post, foot), 'fixed', 'silver')
