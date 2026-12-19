"""N1-B: replace only the lower bearing, using the *unchanged* clearance mask."""
import manifold3d as m
from coupon_wheels import box
from coupon_retry import specimens as cartridges


def rect(x,y):
    return m.CrossSection([[(-x,-y),(x,-y),(x,y),(-x,y)]])


def extent(section):
    return max((abs(x) for path in section.to_polygons() for x,_ in path),default=0.)


def specimens(control="none"):
    for name,_,parts,meta in cartridges("K"):
        if meta["unit"]!="nose":continue
        mask=meta["journal_voids"]["rotor0_annulus"]
        old=parts["host"]; y=mask.bounding_box()[4]
        a,width={},{}
        for k in range(3,27):
            z=.20+.12*(k-2)
            slab=mask.trim_by_plane((0,0,1),z).trim_by_plane((0,0,-1),-z-.12)
            a[k]=0 if slab.is_empty() else extent(slab.project())
            width[k]=extent(old.slice(z+.06))
        assert [k for k in a if a[k]]==list(range(7,25))
        for k in reversed(a):
            width[k]=max(width[k],a[k]+.80 if a[k] else 0,width.get(k+1,0)-.15 if k>=6 else 0)
        for k in (25,26):width[k]=max(width[k],width[k-1]-.12)
        assert max(width.values())<=1.696 and abs(2*(a[24]+.02)-.1634)<.0005
        stack=None;rows=[]
        for k in a:
            z=.20+.12*(k-2);lo=z-(.01 if k==3 else .0005)
            shape=rect(width[k],y)
            blocked=(control=="raised-floor" and k==7 or control=="low-roof" and 21<=k<=24)
            if a[k] and not blocked:shape-=rect(a[k]+.02,y+.05)
            elif not a[k]:shape=shape.offset(-.3,m.JoinType.Round,2.,64).offset(.3,m.JoinType.Round,2.,64)
            prism=shape.extrude(z+.1205-lo).translate((0,0,lo))
            stack=prism if stack is None else stack+prism
            rows.append(dict(layer=k,z_bottom=z,mask_halfwidth=a[k],host_halfwidth=width[k]))
        new=(old-box(-2.5,-.6,.32,5,1.2,3.20-.32))+stack
        if control=="neck-trial":
            # O6a diagnostic only. Keep the 0.20-wide sacrificial neck; extend
            # its fore/aft access footprint from 0.48 to 0.62 along the axle.
            h=meta["wheels"][0]["axis_origin"][2]-.86-.55
            new+=box(-.10,-.31,h-.07,.20,.62,.11)
        assert len(new.decompose())==1 and new.genus()==1
        parts["host"]=new
        meta["N1_B"]=dict(control=control,rows=rows,old_volume=old.volume(),new_volume=new.volume())
        yield name,"L",parts,meta
