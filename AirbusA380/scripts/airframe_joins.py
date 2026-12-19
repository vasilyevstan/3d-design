"""R10 production-part trial: two common wing spars and a tail spar index the
seam-down halves. All three are substantial assembly keys, no loose pins.
Each pylon stays with its own engine, with a fitted key into the real wing.
"""
import json
import numpy as np
import manifold3d as md

def partition(get,parts,group,out):
    used=set()
    def src(k):used.add(k);return get(k)
    B=lambda x,y,z,X,Y,Z:md.Manifold.cube((X-x,Y-y,Z-z)).translate((x,y,z))
    fus=src("Pressure body | AC34 side and AC35 plan")
    if "FTS_fixed_lip" in parts:fus+=src("FTS_fixed_lip")
    pane=src("Cockpit and cabin glazing | real inlays")
    apu=src("APU graphite floor") if "APU graphite floor" in parts else md.Manifold()
    fin=src("Vertical stabilizer")
    spars=[];cuts=[];checks=[]
    # Cross-sections in XZ, constant through span so both wings slide on.
    # Chamfer a single corner of the forward and tail keys to prevent flip.
    def prism(x,z,w,h,y,c,relief):
        pp=[(-w,-h),(w,-h),(w,h-c),(w-c,h),(-w,h)]
        sec=md.CrossSection([[(x+i,z+j) for i,j in pp]])
        if relief:sec=sec.offset(relief,md.JoinType.Round,circular_segments=48)
        return sec.extrude(2*(y+relief)).rotate((90,0,0)).translate((0,y+relief,0))
    for label,x,z,w,h,end,chamfer in [("Forward-spar",68,10.38,2.25,.78,15.8,.52),
         ("Aft-spar",78,10.38,1.9,.68,15.8,.38),("Tail-spar",172.75,21.66,1.35,.39,7.8,.23)]:
        peg=prism(x,z,w,h,end,chamfer,0);socket=prism(x,z,w,h,end,chamfer,.18)
        cuts.append(socket);spars.append(peg);checks.append(dict(name=label,length=2*end,width=2*w,height=2*h,
            side=.18,socket_and_peg_overlap=(peg-socket).volume(),orientation="insert along Y before other wing"))
        group(label,2,{3:peg},(0,0,90),70 if label=="Forward-spar" else 140 if label=="Aft-spar" else 180,167)
    cut=md.Manifold.batch_boolean(cuts,md.OpType.Add)
    for sign,tag in ((-1,"L"),(1,"R")):
        side=lambda m,y=0:m.trim_by_plane((0,sign,0),y)
        wing=src("Wing "+tag)+src("Fence "+tag)
        tail=src("Horizontal stabilizer "+tag)
        half=side(fus);dark=side(pane+apu)+src("MERIDIAN"+str(sign))
        red=side(fin)-half-dark;white=src("380"+str(sign))
        # A foil root is printed alloy on its white-half steelwork; the
        # split is at a flat root face rather than an unsupported knife edge.
        root=(side(wing)-side(wing,12))+(side(tail)-side(tail,6))
        alloy=(root-half-dark-red-white)-cut
        group("Fuselage-"+tag,1,{1:(half+white)-cut,2:dark,4:red,3:alloy},(90*sign,0,0),126,80 if sign<0 else 165)
        outer=side(wing,12);stabilizer=side(tail,6)
        for lab in ("In","Out"):
            t=lab+tag;c=src("GP7270 fan cowl "+t);fan=src("Fan plane and spinner "+t)
            pylon=src("Pylon "+t);core=src("Core exhaust "+t);lip=src("Alloy intake lip "+t)
            b=pylon.bounding_box();x=b[3]-2.9;y=(b[1]+b[4])/2
            def levels(x,y):
                hits=wing.ray_cast((x,y,0),(x,y,40))
                assert len(hits)>=2,(t,x,y);return [i.position[2] for i in hits]
            fl,ceil=levels(x,y);top=min(levels(xx,yy)[-1] for xx in [x-.89,x+.89] for yy in [y-.43,y+.43])-.69
            assert top-fl>.60,(t,fl,top)
            peg=B(x-.85,y-.40,fl-.18,x+.85,y+.40,top)
            # Only add stock inside the wing except the buried mounting foot.
            peg=(peg^wing)+(peg^pylon);pylon+=peg;interface=pylon^wing
            tool=interface.minkowski_sum(md.Manifold.sphere(.18,32))
            # A sloping pylon crown cleared when seated but clipped the wing
            # by .01265 mm³ during vertical insertion. Sweep the entire
            # mating crown, not just its already-seated intersection.
            entry=md.Manifold.cylinder(5.18,.18,.18,32).translate((0,0,-5.))
            tool+=pylon.minkowski_sum(entry);outer-=tool
            checks.append(dict(name=t,engagement=top-fl,key_width=.8,clearance=.18,
                socket_volume=tool.volume(),key_volume=interface.volume(),as_cut_overlap=(pylon^outer).volume()))
            metal=core+pylon+lip
            if lab=="In":metal+=src("Inboard reverser sleeve "+tag)
            for j in range(16):metal+=src("Fan rib "+t+str(j))
            group("GP7270-"+t,3,{1:c-metal-fan,2:fan-metal,3:metal},(0,-90,0),75 if sign<0 else 165,82 if lab=="In" else 156)
        group("Wing-"+tag,2,{3:outer-cut},(90*sign,0,0),64 if sign<0 else 176,84)
        group("Stabilizer-"+tag,2,{3:stabilizer-cut},(90*sign,0,0),64 if sign<0 else 176,123)
    held=sorted(n for n in parts if n.startswith(("N1_","W1_","B1_")) or n=="FTS_leaf")
    unknown=set(parts)-used-set(held)
    assert not unknown,unknown
    (out/"partition.json").write_text(json.dumps(dict(registered_input=sorted(parts),airframe_sources=sorted(used),
        held_motion=held,joins=checks,split_note="owners crossing y=0 divided into disjoint left/right regions; three through-spars index both halves",
        stand="separate proven stand plate; no stand or motion component hidden on these three exterior plates"),indent=1)+"\n")
