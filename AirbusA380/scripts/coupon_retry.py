"""F6 bench crops; never support the upper tyre by filling its axle lane."""
from math import sqrt
from coupon_wheels import build, box, prism
from coupon_joints import specimens as joints


def tipped(parts,meta,unit):
    q=1/sqrt(2)
    tr=lambda s:s.rotate((45,0,0))
    zoff=-min(tr(s).bounding_box()[2] for s in parts.values())
    move=lambda s:tr(s).translate((0,0,zoff))
    meta["journal_voids"]={k:move(v) for k,v in meta.get("journal_voids",{}).items()}
    enforcers={}
    for i,w in enumerate(meta.get("wheels",[])):
        x,y,h=w["axis_origin"]
        w.update(axis_origin=[x,q*(y-h),q*(y+h)+zoff],axis=[0,q,q])
        # Thin enforcer crosses only the lower tyre outer face at its lower quadrant.
        pitch,width,r=w["pitch"],w["width"],w["radius"]
        enforcers["outer"+str(i)]=move(box(x-.7,-(pitch+width)/2-.18,h-r+.22,1.4,.40,r-.18))
        # Only the boss underside is enforced. No modifier enters a journal.
        enforcers["boss"+str(i)]=move(box(x-.46,-.25,h-1.55,.92,.50,.40))
    if not enforcers:
        # Only first-contact exterior patches; no interior support requested.
        for k,s in parts.items():
            mesh=move(s)
            vs=mesh.to_mesh().vert_properties
            x,y,z=vs[vs[:,2].argmin(),:3]
            enforcers["outer_"+k]=box(float(x)-.5,float(y)-.5,max(0,float(z)-.20),1,1,.50)
    meta.update(support_enforcers=enforcers,orientation="45 deg about bed X",support_status="extraction unverified")
    return {k:move(v) for k,v in parts.items()},meta


def specimens(plate):
    for unit in ("body","nose","wing"):
        g=.30 if unit=="wing" else .35
        parts,meta=build(unit,g,retry=True,full=plate=="K")
        if plate=="R":
            yield (unit+"_upright_wall055",plate,parts.copy(),{**meta,"wheels":[dict(w) for w in meta["wheels"]]})
        if plate=="K":
            # A common truck-mounted journal; an external split strut cap captures
            # the entire truck, not individual wheelsets. Both cap ledges glue
            # outside a 2.0-mm keepout from the new pivot and all wheel journals.
            h=meta["wheels"][0]["axis_origin"][2]
            from math import cos,sin,pi
            circ=lambda rad:[(rad*cos(i*pi/40),rad*sin(i*pi/40)) for i in range(80)]
            z=h+2.6
            # attach to the exterior crown, not through an existing journal
            x=meta["wheels"][len(meta["wheels"])//2]["axis_origin"][0]
            parts["host"]+=box(x-.45,-.40,h+1.54,.9,.80,1.10)+prism(circ(.60),3.0,x,0,z)
            # Strut U cheeks + closing cap; laid separately for assembly, never bonded to truck.
            for label,sign in (("fork",1),("keeper",-1)):
                cx=11 if sign>0 else 18
                member=box(cx-3.1,-1.7,0,6.2,3.4,.55)
                for y in (-1.65,.80):
                    member+=box(cx-3.1,y,.52,6.2,.85,1.00)-prism(circ(.90),1.0,cx,y+.425,1.52)
                parts[label]=member
            meta["retention"]="detached split strut and keeper; bond only on end lands |x-pivot| >= 2.65; dry fit and retention unverified"
            # Use upright: no validated winning pose. This is diagnostic only.
            yield (unit+"_whole_truck_keeper_upright",plate,parts,meta)
        else:
            p,m=tipped(parts,meta,unit)
            yield (unit+"_tip45",plate,p,m)
    if plate=="R":
        for name,p,b,m in joints():
            if name in ("B_HA_BLG_Y_g035","B_PA_BLG_g030","B_HA_WLG_X_g030"):
                b,m=tipped(b,m,None)
                yield (name+"_tip45",plate,b,m)
