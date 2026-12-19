"""C0 wheel solids. Millimetres; x aft, y along axle, bed at z=0."""
import math
import json
from pathlib import Path
import manifold3d as m

M, C = m.Manifold, m.CrossSection
ref = json.loads((Path(__file__).resolve().parents[1]/"data/reference.json").read_text())
scale = ref["model_length_mm"]/ref["general_arrangement"]["length"]


def box(x,y,z,dx,dy,dz):
    return M.cube((dx,dy,dz)).translate((x,y,z))


def prism(points, w, x, y, z):
    return C([points]).extrude(w).rotate((90,0,0)).translate((x,y+w/2,z))


def tyre(r,w,dish,side):
    # Revolve a rounded shoulder, then open a shallow dish on the *outboard* face.
    p=[(0,-w/2)]
    for sign in (-1,1):
        for i in range(13):
            a=(12-i if sign<0 else i)*math.pi/24
            p.append((r-.25+.25*math.cos(a),sign*(w/2-.25+.25*math.sin(a))))
    p.append((0,w/2))
    tread=C([p]).revolve(120)
    pocket=M.cylinder(.32,dish/2,dish/2,80).translate((0,0,w/2-.30 if side>0 else -w/2-.02))
    return (tread-pocket).rotate((-90,0,0))


def build(unit,g,defect="",cradle=False,retry=False,full=False):
    f=ref["loaded_footprint"][unit]
    r,w=[v*scale for v in f["nominal_tyre_od_width"]]
    nose=unit=="nose"
    r=2.25 if defect=="od" else r/2
    dish=2.20 if defect=="big_dish" else 1.55 if nose else 1.65
    flat=.19 if defect=="deep_flat" else 0 if cradle else .06
    h=r-flat+(.44 if cradle else 0)
    axle_d=1 if nose else 1.2
    pitch=f.get("wheel_centre_spacing",0)*scale
    parts,voids,wheels={},{},[]
    host=M()
    step=0 if nose else f["axle_pitch"]*scale
    stations=[0] if nose else ([-step,0,step] if full and unit=="body" else [-step/2,step/2])
    for i,x in enumerate(stations):
        if unit=="body": pitch=f["wheel_centre_spacing_front_middle_rear"][i]*scale
        lane=pitch-w
        bw=lane-.60
        d=.60 if defect=="thin_axle" and not i else axle_d
        octa=[(d/2*math.cos(j*math.pi/4),d/2*math.sin(j*math.pi/4)) for j in range(8)]
        pin=prism(octa,lane+.20,x,0,h)
        if i==0 and defect=="clipped": pin=pin-box(x-2,-lane/2-.2,h-1,4,.30,2)
        rotor=M() if defect=="missing_axle" and i==0 else pin
        for side in (-1,1):
            wheel=tyre(r,w,dish,side).translate((x,side*pitch/2,h))
            rotor+=wheel
        rotor=rotor.trim_by_plane((0,0,1),h-r+flat)
        key=f"rotor{i}"
        parts[key]=rotor
        wheels.append(dict(body=key,axis_origin=[x,0,h],axis=[0,1,0],pitch=pitch,width=w,radius=r,axle_d=axle_d,dish_d=dish))
        # 45-degree roof; horizontal axle extremes have the ruled vertical gap.
        zg=.24 if g<=.25 else .36
        ry=axle_d/2+zg
        rx=axle_d/2+g
        bore=[(rx*math.cos(j*math.pi/64),ry*math.sin(j*math.pi/64)) for j in range(48,145)]
        # wrap lower 270 degrees, then close with two roof slopes
        bore.append((0,ry*math.sqrt(2)))
        race=C([bore])
        bx=x+(.2 if defect=="shift" and not i else 0)
        def extr(poly,length=bw):
            return poly.extrude(length).rotate((90,0,0)).translate((bx,length/2,h))
        wall=.55 if retry else .45
        shell=extr(race.offset(wall, circular_segments=80)-race)
        host+=shell
        voids[key+"_annulus"]=extr(race)-prism(octa,bw+.02,x,0,h)
        if defect!="missing_post" or i:
            floor=h-ry-wall
            host+=box(bx-.24,-.24,0,.48,.48,floor-.06)+box(bx-.10,-.24,floor-.07,.20,.48,.11)
        if i==0:
            if defect in ("web","adjacent_web","support_link"):
                z=h+(.12 if defect=="adjacent_web" else 0)
                bridge=box(x+axle_d/2-.15,-.28,z,.75,.56,.05)
                if defect=="support_link": parts["support_link_surrogate"]=bridge
            if defect=="weld":
                host+=box(x-.5,bw/2-.1,h+.50,1,.48,.45)
        if not nose:
            # Beam spine lies between bosses; trim both bores after union.
            if i<len(stations)-1: host+=box(x, -.50,h-.23,step,1,.46)
        if cradle:
            for side in (-1,1):
                parts[f"cradle{i}_{side}"]=box(x-.65,side*pitch/2-.35,0,1.3,.7,.20)
    for v in voids.values(): host-=v
    # Remove the pin core from the connecting beam, not from wheelsets.
    for j in wheels:
        x,y,h=j["axis_origin"]
        if not nose:
            host-=prism([(axle_d/2*math.cos(k*math.pi/4),axle_d/2*math.sin(k*math.pi/4)) for k in range(8)],4,x,0,h)
    if defect=="tread_fill":
        parts["rotor0"]+=box(-1, pitch/2-.3,h-.28,2,.6,.56)
    if defect in ("web","adjacent_web"): host+=bridge
    parts["host"]=host
    return parts,dict(kind="wheel",unit=unit,radial_gap=g,side_gap=.30,flat=flat,cradle=cradle,
                      wheels=wheels,journal_voids=voids,control=defect)


def specimens():
    for u in ("body","nose","wing"):
        for g in ((.30,) if u=="wing" else (.25,.30,.35)):
            yield (f"{u}_{int(g*100)}","A",*build(u,g))
    yield ("body_cradle","A",*build("body",.30,cradle=True))
    for n in ("missing_axle","thin_axle","clipped","missing_post","deep_flat","big_dish","weld","tread_fill",
              "web","adjacent_web","support_link","od","small_gap"):
        yield ("N_"+n,"N",*build("body",.20 if n=="small_gap" else .30,n))
