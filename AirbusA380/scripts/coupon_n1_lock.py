"""N1 registration trial, not an installed airframe datum. Keeps the reference truck archive untouched."""
from coupon_joints import _j1,_pose,_box

def specimens(args):
    defect=None if args.lock_test=="intact" else args.lock_test
    _,_,parts,m=_j1("Y",args.root_gap,defect,slider=args.slider,nose=True)
    h=m["pivot_mm"][2];seat=m["stop"]["neutral_to_contact_deg_about_axis"]
    # Local +X is nose-forward. Reflect into aircraft +X aft at assembly.
    # Register actual T18 ground-contact centre at local −e, z0, below J1.
    e=m["stop"]["neutral_rake_offset_mm"];top=7.476-args.root_rise
    assert 0<=args.root_rise<=3.60
    seated=_pose(parts["strut"],h,seat)
    # End lands on dry upper exterior of inverted keeper; not in the pin bore.
    # Glue only the two strips. Clear the keeper between strips. Geometry is
    # added to the strut, never to the accepted truck. Trial root z is 11 mm
    # (shared Y fixture); it is NOT asserted as the real aircraft J1 station.
    shoe=_box(-e-2.40,-e+2.40,-.8,.8,top+.24,top+.72)
    for sign in (-1,1):
        x0=-e+(-2.40 if sign<0 else 1.90)
        shoe+=_box(x0,x0+.50,-.8,.8,top,top+.26)
    parts["strut"]=_pose(seated.trim_by_plane((0,0,1),top+.24)+shoe,h,-seat)
    # A same-piece breakaway pedestal beneath each end, in print coordinates.
    # Support the actual rotated shoe, not a fictional flat interface.
    from coupon_joints import _post
    for x0 in (-e-2.15,-e+2.15):
        import math
        a=math.radians(-seat);xp=x0*math.cos(a)+(top-h)*math.sin(a);zp=h-x0*math.sin(a)+(top-h)*math.cos(a)
        parts["strut"]+=_post(xp,0,zp,.74)
    m.update(unit="NLG",axis_datum="local X forward; reflect X for aircraft coordinates",
             trial_root_z=h,root_rise=args.root_rise,trial_seated_tread_offset_x=-e,truck_top=top,
             interface="T18 unchanged; proposed two .50 x 1.60 upper exterior bond strips on keeper. No strength credit.")
    yield "N1_latch_"+args.lock_test,"V",parts,m
