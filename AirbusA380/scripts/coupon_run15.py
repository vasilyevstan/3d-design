"""§13 retained, keyed nose pin. Millimetres; local pivot axis Y."""
import manifold3d as m
from coupon_run13 import specimens as base
from coupon_wheels import box,prism

def section(e=0):
    a,b,c=.20+e,.50+e,.40+e
    return [(-a,-c),(a,-c),(b,-.10-e),(b,.10+e),(a,c),(-a,c),(-b,.10+e),(-b,-.10-e)]

def pin(e):
    # C0.05 on the two end rims; retain section on the full gauge length.
    cs=m.CrossSection([section(e)])
    end=cs.offset(-.05,m.JoinType.Miter)
    return m.Manifold.hull_points([[x,y,z] for shape,z in
        [(end,-1.45),(cs,-1.40),(cs,1.40),(end,1.45)]
        for loop in shape.to_polygons() for x,y in loop])

def specimens(args):
    args.host_width=.295;args.dish_table="S1"
    for name,_,parts,meta in base(args):
        test=args.pin_test; raised=args.slow_flare
        z=4.286+(.24 if raised else 0)
        end=3.20+(.758*1.2 if raised else .758)
        poly=[(-.622,3.2),(.622,3.2)]
        if test=="shelf":poly.extend([(.622,3.32),(1.38,3.32)])
        else:poly.append((1.38,end))
        poly+= [(1.38,5.6+z-4.286),(-1.38,5.6+z-4.286)]
        poly.extend([(-1.38,3.32),(-.622,3.32)] if test=="shelf" else [(-1.38,end)])
        crown=prism(poly,1,0,0,0)-prism(section(.08),1.2,0,0,z)
        host=parts["host"].trim_by_plane((0,0,-1),-3.20)+crown
        if test=="neck":host-=box(-3,-1,.20,6,2,.12)
        parts["host"]=host
        for key,x in (("fork",11),("keeper",18)):
            member=box(x-3.1,-1.7,0,6.2,3.4,.55)
            for y in (-1.65,.80):
                member+=box(x-3.1,y,.52,6.2,.85,1)-prism(section(.05),3,x,0,1.52)
            parts[key]=member
        e=.10 if test=="oversize" else 0.
        p=pin(e)
        if test=="round":p=m.Manifold.cylinder(2.9,.50,.50,96).translate((0,0,-1.45))
        if args.upright_pin:
            p=p.translate((0,0,1.45))+m.Manifold.cylinder(.20,1.20,1.20,96)
        else:p=p.rotate((90,0,90)).translate((0,0,.50 if test=="round" else .4+e))
        parts["crosspin"]=p.translate((25,0,0))
        meta["pin15"]=dict(control=test,axis_z=z,raised=raised,upright=args.upright_pin,print_x=25,oversize=e)
        yield name,"P",parts,meta
