"""Upright 747 mains, c31geo coordinates in mm. Use c32gear.py for the kit; the CLI here is the legacy control."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path

os.environ.setdefault("C31_K", "1.25")
os.environ.setdefault("C30_AID_OVERLAP", "0.16")
os.environ.setdefault("C31_BASE_GEO", str(Path(__file__).resolve().parents[1]/"data/geometry.json"))
import numpy as np
import c31geo as C
import c30geo as G
import c30slice_lib as SL
from c30geo import box, union, cyl_y, cyl_z, prism_y, ccw, M

GEAR = dict(sparse_infill_density="100%", wall_loops="3", detect_overhang_wall="0", outer_wall_line_width="0.46",
            min_bead_width="50%", min_feature_size="10%", brim_type="no_brim", elefant_foot_compensation="0",
            layer_height="0.16", detect_narrow_internal_solid_infill="0", inner_wall_line_width="0.42")
GEAR.update(G.AID_SET, support_top_z_distance="0.16",support_bottom_z_distance="0.16",support_interface_spacing="0")
FAMS = ("body", "wing")


def pair(fam, mode, variant=None, hand="L"):
    """Return truck, moving leg, dark insert, original metadata and pivot parameters in truck coords."""
    ss = C.final_stopset(fam)
    T,Y,info = C.truck31(fam,keep_parts=True,stopset=ss)
    L,li = C.leg31("Gear_L_"+fam.title(), truck=T,stopset=ss)
    hp = C.h_p(fam)
    p = dict(hp=hp, pz=0., leg_shift=0., eye=li["eye_centre_w"], shoulder=li["z_sh"], H=li["H"])
    if mode == "stock":
        return T,L,Y,info,p
    if mode == "wire":
        T = T + cyl_y(.50,0,0,-2.12,2.12)
        return T,L,Y,info,p
    T,L,Y,info,p=captive(fam,T,L,Y,info,p,variant,hand)
    if fam=="wing" and os.environ.get("C33_FROZEN"):
        # The ruled B7 shortening is not a re-generated leg of the same
        # height. Undo installation on the frozen triangles, including
        # the raised print datum. build() reflects R for the plate.
        import trimesh
        host=Path(os.environ["C31_BASE_GEO"])
        key="Gear_"+hand+"_Wing"
        name=json.loads(host.read_text())["parts"][key][0]["stl"]
        file=host.parent/"stl"/name
        fixed=json.loads(Path(os.environ["C33_FROZEN"]).read_text())["installed"]
        assert hashlib.sha256(file.read_bytes()).hexdigest()==fixed[name]
        u=C.unit_info(key)
        m=trimesh.load(file)
        v=(m.vertices-[u["X"],u["Y"],u["Z0"]])*[-1.,-1.,1.]
        v[:,2]+=p["leg_shift"]
        L=M(G.md.Mesh64(np.asarray(v),np.asarray(m.faces,dtype=np.uint64)))
        if hand=="R": L=L.mirror((0,1,0))
        assert abs(L.volume()-m.volume)<1.e-6 and len(L.decompose())==1
    return T,L,Y,info,p


def captive(fam,T,L,Y,info,p,variant=None,hand="L"):
    body = fam == "body"
    hp = p["hp"]
    lift = (.15,.23,.10,.32,.24)[variant["a3"]] if variant and body else 0.
    strap = (.64,.72,.64,.72,.64)[variant["a3"]] if variant and body else (.72 if body else .62)
    pz = (2.60 if body else 2.50)-hp+lift
    # Shorten ONLY between the bore and unchanged piston. In the raised
    # pivot frame the old shoulder, key, collars and seat stay registered.
    cw = (-.34 if body else -.09)+lift
    shift = pz-cw
    p.update(pz=pz,leg_shift=shift,eye=cw)
    if variant:
        p.update(lift=lift,strap=strap,variant=variant)
    # Narrow central slot, open right through to the underside. Thicker bearing cheeks.
    T,info0 = C.truck31(fam)
    cheek=.95 if variant and variant["a2"] in (1,3) else .98
    side = box(-2.20,1.8,cheek,1.975,.8-hp,1.69)
    # The rail begins tangent to the original boss at u=1. Fill that line
    # in both handed uppers, so a welded STL has no four-valent edge.
    web = box(.80,1.22,1.90,2.12,-.21,.21)
    T = union([T,side,side.mirror((0,1,0)),cyl_y(.72,0,0,-2.12,2.12), web,web.mirror((0,1,0))])
    T = T-box(-2.48,2.72,-cheek,cheek,-4,4)
    # Closed eye. The pin prints as a bridge from cheek to cheek; it has no separate ends.
    # Avoid a plane exactly on the z2.36 slicer midpoint: AM10 otherwise
    # loses the body's first bridge on mono but keeps it on the colour job.
    tie=.0002 if variant and body and variant.get("am16") and variant["a3"]==3 else 0.
    pin = cyl_y(.74,0,pz,-1.55,1.55) ^ box(-2,2,-2,2,(2.04 if body else 1.95)-hp+lift-tie,4)
    T = T + pin
    # End stops bridge from the fork walls, outside the ring.
    back = C.pbw_solid(fam,hv=1.05,u_b=-1.48)
    if variant and body:
        from c32gear import stops
        back,stop=stops(p,variant,hand)
    elif body:
        a=math.radians(10.)
        z0,z1=1.89,2.54
        face=lambda z:1./math.cos(a)+math.tan(a)*(z-pz)
        stop=prism_y(ccw([(face(z0),z0),(2.30,z0),(2.30,z1),(face(z1),z1)]),-1.62,1.62)
    else:
        stop=C.xbar_solid(dw=.44)+C.xbar_solid(side=-1,dw=.44)
    T = union([T,back,stop])
    L = L - box(-6,6,-6,6,-6,2.36)
    bottom=cw-1.08-strap if variant else .80-hp-shift
    ramp = .80 if body else .51
    face=.61 if variant and variant["a2"]==3 else .64
    ring = prism_y(ccw([(-1.18,bottom),(1.18,bottom),(2.00,cw-ramp),(2.00,cw+.40),
                         (1.,cw+1.58),(1.,2.65),(-1.,2.65),(-1.,cw+1.58),(-2.00,cw+.40),(-2.00,cw-ramp)]),-face,face)
    if variant:
        from c32gear import stock
        ring=stock(ring,p,body,variant)
    L = (L + ring) - cyl_y(1.08,0,cw,-1.,1.)
    L = standup(L,body,p["shoulder"],variant).translate((0,0,shift))
    return T,L,Y ^ T,info,p


def standup(L,body,zsh,variant=None):
    """Back upper features to the post, never to the joint or a support tower."""
    def disc(r,w):
        return cyl_z(r,0,0,w,w+.01)
    z1,z2=(5.84,9.13) if body else (6.05,10.95)
    slim=body and variant and variant["a1"]
    knees=[]
    for z in (z1,z2):
        knees.append(M.batch_hull([disc(1.15 if z==z1 else 1.425,z-1.30),
                                   disc(1.724 if slim and z==z2 else 1.94,z-.46)]))
    k=(z1+z2)/2.
    knees.append(M.batch_hull([cyl_y(.48,-2.92,k,-.64,1.02),
                               cyl_y(.38,-2.44,k-.65,-.64,.46)]))
    x,y=G.SHOULDER
    # Keep the seat face, key, stays and collars; grow *into* the seat
    # instead of carrying a full pyramid down over the scissors.
    ztop=zsh+G.SHOULDER_H-.36
    if variant and body and variant["a1"]==0:
        knees.append(M.batch_hull([disc(1.425,zsh-3.45),box(-x,x,-.64,y,zsh,zsh+.01)]))
    else:
        L=L-box(-x-.01,x+.01,-.65,y+.01,zsh-.0001,ztop)
        if slim:
            # Start the fan at the actual C31c shoulder plane. The
            # old run4 fan already exceeded the +.30 silhouette below it.
            knees.append(M.batch_hull([disc(1.425,zsh-.30),disc(1.724,zsh)]))
            knees.append(M.batch_hull([disc(1.724,zsh),box(-x,x,-.64,y,ztop,ztop+.01)]))
            # AM29. Centre on the actual run4 inside wall at (66.6185,
            # 108.292), not on the pivot. Truck print Z = w + 2.940.
            tip=9.64-2.940
            if variant["a1"]==1:
                knees.append(box(-1.45,-.15,.142,.442,tip-.46,tip+.06))
            elif variant["a1"]==2:
                knees.append(prism_y(ccw([(-1.22,tip-1.22),(-1.22,tip+.18),
                                           (-2.62,tip+.18)]),-.64,.46))
        else:
            knees.append(M.batch_hull([disc(1.425,zsh-1.04),box(-x,x,-.64,y,ztop,ztop+.01)]))
    if not body:
        # Grow the door sill out of the piston rather than starting a
        # cantilever at the old flat bottom edge.
        L=L-prism_y(ccw([(1.,3.56),(3.25,3.56),(3.25,6.00)]),-.65,-.08)
    return L + (union(knees) ^ box(-6,6,-.64,6,0,30))


def write(path,mesh,off=(0,0,0)):
    v,f=G.mesh_arrays(mesh)
    SL.write_stl(path,np.asarray(v)+off,f)


def build(out,mode="trial",colour=False,number=2,variant=None,nose=None):
    out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    SL.TMP=out/"tmp"
    SL.PROCESS_NAME="0.16mm High Quality @BBL P2S"
    specs,objs,data={},[],{}
    for idx,fam in enumerate(FAMS*(number//2),1):
        name=f"{fam}_{idx}"
        T,L,Y,info,p=pair(fam,mode,variant,"L" if idx<=2 else "R")
        off=(67.+(idx-1)*30.,108.,p["hp"])
        # Opposite hands require actual mirrored blade, mount and stop stock.
        p["hand"]="L" if idx<=2 else "R"
        def part(n,m,slot=1,sub=None):
            path=out/f"{name}_{n}.stl"
            write(path,m if idx<=2 else m.mirror((0,1,0)),off)
            obj=dict(path=str(path),count=1,filaments=[slot],assemble_index=[idx])
            if sub: obj["subtype"]=sub
            objs.append(obj)
        part("truck",T-Y if colour else T)
        part("upright",L)
        if colour: part("dark",Y,4)
        aid=C.gear_aid("truck",info,T+L)
        if variant and fam=="body":
            if not any(variant.values()):
                aid=C.gear_aid("truck",dict(info,keel_floor_w=info["keel_floor_w"]+p["lift"]),T+L)
            else:
                from c32gear import raised_support
                aid=raised_support(aid,p)
        if variant and variant.get("am16"):
            from c32gear import pedestal
            part("stock",pedestal(p))
        else:
            for n,m,sub in aid:
                part(n,m,1,sub)
        settings=GEAR if not variant else dict(GEAR,support_object_xy_distance="0.37")
        if variant and variant["a3"]>=3 and fam=="body":
            settings.update(support_style="snug",support_object_xy_distance="0.26")
        if variant and variant.get("am16"):
            settings.update(enable_support="0",inner_wall_line_width="0.44")
        specs[str(idx)]=dict(name=name,extruder=1,settings=settings)
        if variant and variant["a3"]==4 and fam=="body":
            # Print the 1.28 wide bearing as three full-width roads.
            specs[str(idx)]["parts"]={name+"_upright.stl":dict(outer_wall_line_width="0.42",inner_wall_line_width="0.42")}
        if variant and variant.get("solid") and fam=="body":
            # The third Arachne perimeter leaves four internal pockets in
            # the breakaway cap and in the cheek land of the pin. Run
            # solid cross-fill to the outer wall in those two volumes.
            dense=dict(wall_loops="1",infill_wall_overlap="30%")
            specs[str(idx)]["parts"]={name+"_"+k+".stl":dense for k in ("stock","truck")}
        data[name]=dict(fam=fam,offset=off,**p,gap=T.min_gap(L,1.),overlap=(T^L).volume(),
                        bodies=[len(T.decompose()),len(L.decompose())],vol=[T.volume(),L.volume()])
        print(name,data[name],flush=True)
    if nose:
        nose(out,specs,objs)
    project=out/"upright.gcode.3mf"
    meta=dict(mode=mode,colour=colour,objects=data)
    (out/"geometry.json").write_text(json.dumps(meta,indent=2))
    proc=dict(layer_height="0.16",initial_layer_print_height="0.2",enable_prime_tower="1" if colour else "0",
              prime_tower_width="32",wipe_tower_x=["205"],wipe_tower_y=["20"])
    title="747 upright - engineering trial" if not variant else ("P5 captive main units and nose" if colour else "PJ-T32 captive mains")
    SL.build_project(out,[dict(plate_name=title,need_arrange=False,objects=objs)],
                     specs,proc,project)
    meta.update(cost=SL.plate_costs(project)[1],sha256=hashlib.sha256(project.read_bytes()).hexdigest())
    print(meta["cost"],flush=True)
    (out/"trial.json").write_text(json.dumps(meta,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("--mode",choices=["stock","wire","trial"],default="trial")
    parser.add_argument("--colour",action="store_true")
    parser.add_argument("--number",type=int,choices=[2,4],default=2)
    build(**vars(parser.parse_args()))
