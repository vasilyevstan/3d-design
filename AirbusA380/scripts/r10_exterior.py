"""Frozen R10 exterior geometry (world mm, +X aft). No gear, joins or plates."""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

HERE=Path(__file__).parent
TRACE=json.loads((HERE/"r10_sections.json").read_text())
LETTERS=json.loads((HERE/"r10_letter_cells.json").read_text())
TAU=math.tau


def remove(ob):
    bpy.data.objects.remove(ob,do_unlink=True)


def copy(ob):
    a=ob.copy();a.data=ob.data.copy();ob.users_collection[0].objects.link(a)
    return a


def tree(ob):
    me=ob.data;me.calc_loop_triangles()
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices],
                                [tuple(f.vertices) for f in me.loop_triangles],all_triangles=True)


def snapshot(out,name,ob):
    me=ob.data;me.calc_loop_triangles()
    np.savez_compressed(out/(name+".npz"),v=np.array([v.co[:] for v in me.vertices]),
                        f=np.array([tuple(f.vertices) for f in me.loop_triangles],dtype=np.int32))


def normal_reference(ob):
    me=ob.data;me.calc_loop_triangles()
    return (tree(ob),[v.co.copy() for v in me.vertices],[v.normal.copy() for v in me.vertices],
            [tuple(f.vertices) for f in me.loop_triangles])


def shade_skin(ob,ref):
    """Re-register outer corner shading without smoothing across groove walls."""
    bvh,V,N,tri=ref;me=ob.data;me.update()
    near={}
    for v in me.vertices:
        p,n,i,dist=bvh.find_nearest(v.co,.0006)
        if p is None:continue
        a,b,c=tri[i]
        if (V[a]-V[b]).cross(V[c]-V[b]).length_squared<1e-14:continue
        nn=barycentric_transform(p,V[a],V[b],V[c],N[a],N[b],N[c]).normalized()
        near[v.index]=(n,nn)
    normals=[]
    for poly in me.polygons:
        poly.use_smooth=True
        for i in poly.loop_indices:
            hit=near.get(me.loops[i].vertex_index);n=poly.normal
            normals.append(hit[1] if hit and hit[0].dot(n)>.78 and abs(n.x)<.998 else n)
    me.normals_split_custom_set(normals);me.update()


def cast(t, origin, direction):
    p,n,_,_=t.ray_cast(Vector(origin),Vector(direction))
    if p is None:raise ValueError(f"No skin at {origin} dir {direction}")
    return p,n


def mesh(name,verts,faces,collection,material):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);collection.objects.link(ob);me.materials.append(material)
    return ob


def triangulate(ob):
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(ob.data);bm.free();ob.data.update()


def close_export_faces(ob,merge=False):
    # Exact Boolean n-gons can still contain zero-length triangle edges at a
    # coincident meridian on STL export. Resolve them on the SOURCE mesh.
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    if merge:
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
        bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.0000003)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    # A Boolean can also leave three DISTINCT collinear STL vertices. Flip
    # their long diagonal into the neighbour; never drop the face and leave
    # a hole. Neither the outline nor any vertex position changes.
    for _ in range(8):
        fixed=0
        for f in list(bm.faces):
            if not f.is_valid or f.calc_area()>1.e-10 or len(f.verts)!=3:continue
            a,b,c=(np.array(v.co) for v in f.verts)
            if np.any(np.cross(b-a,c-a)):continue
            e=max(f.edges,key=lambda ed:ed.calc_length())
            if e.is_manifold and bmesh.utils.edge_rotate(e) is not None:fixed+=1
        if not fixed:break
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(ob.data);bm.free();ob.data.update()


def boolean(a,b,mode):
    bpy.context.view_layer.objects.active=a
    m=a.modifiers.new("R10 "+mode,"BOOLEAN");m.operation=mode;m.object=b;m.solver="EXACT"
    bpy.ops.object.modifier_apply(modifier=m.name)


def foil(le,te,y,z,th,sign=1,vertical=False):
    out=[]
    for j in range(72):
        a=TAU*j/72;s=(1-math.cos(a))/2
        v=th*.5*math.sin(a)*(1-.55*s)
        if not vertical:v+=th*.06*math.sin(math.pi*s)
        out.append((le+(te-le)*s,v if vertical else sign*y,z if vertical else z+v))
    return out


def interp(rows,x):
    a=np.asarray(rows)
    return [float(np.interp(x,a[:,0],a[:,j])) for j in range(1,len(a[0]))]


def rounded_rect(x,z,w,h,r):
    ans=[]
    for sx,sz,theta in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(9):
            a=math.radians(theta+90*i/8)
            ans.append((x+sx*(w/2-r)+r*math.cos(a),z+sz*(h/2-r)+r*math.sin(a)))
    return ans


def boundary_distance(y,z,poly):
    """Zero inside; Euclidean distance outside (panel shoulder blend)."""
    inside=False;dist=1e6
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if (b>z)!=(d>z) and y<(c-a)*(z-b)/(d-b)+a:inside=not inside
        u=max(0,min(1,((y-a)*(c-a)+(z-b)*(d-b))/((c-a)**2+(d-b)**2)))
        dist=min(dist,math.hypot(y-a-u*(c-a),z-b-u*(d-b)))
    return 0 if inside else dist


class Exterior:
    def __init__(self,out,coll,mat,loft,ref):
        self.out,self.coll,self.mat,self.loft,self.ref=out,coll,mat,loft,ref
        self.k=200/72.73;self.rad=ref["ground_clearances"]["landmarks"]["RD1"]*self.k
        self.reg={};self.glyphs={};self.wings={};self.pylons={};self.preview={}
        self.ang=[TAU*i/96 for i in range(96)]

    def body(self):
        # Only an explicitly selected new external C3 build uses the
        # continuous physical source. Archived R10 remains reproducible.
        source=self.out/"c3-source.json"
        if source.is_file():
            from c3_skin_io import exterior_body
            return exterior_body(self,Path(json.loads(source.read_text())["spline"]))
        return self.body_legacy()

    def body_legacy(self):
        rad=self.rad
        nose=TRACE["nose_rings"]
        # G-d governs S-8. Both FS-gated fixed lips start at x=1.890;
        # their padded closed world ROI begins at 1.390. At x=1.5,y=0
        # the traced chin requires -.4034 displacement INSIDE BOTH boxes.
        # Stop the item, never install an unauthorized half-cap or shave the
        # lip. Keep the traced PCHIP candidate and numeric witness on record.
        rp=self.out/"registration-rois.json"
        lipboxes=json.loads(rp.read_text())["lip"] if rp.exists() else [
            {"padded_bounds":[[1.38999,-3.45001,7.57274],[11.05001,3.45001,13.19025]]}]
        trial=next(r for r in nose if r[0]==1.5);old=-.025+1.5/2*(-3.09+.025)
        hit=any(a[0]<=1.5<=b[0] and a[1]<=0<=b[1] and a[2]<=rad+trial[2]<=b[2]
                for a,b in (v["padded_bounds"] for v in lipboxes))
        if hit and abs(trial[2]-old)>.005:
            self.reg["S8_stop"]={"point":[1.5,0,rad+trial[2]],"required_delta":trial[2]-old,
                    "limit":.005,"action":"S-8 held; no edits to the run7 pole or active lip ROI"}
            from radome_corridor import yz as nose_yz
            startfile=self.out/"radome-start.json"
            start=json.loads(startfile.read_bytes()) if startfile.exists() else .40
            assert start in (.20,.40)
            nose=[[x,*interp(TRACE["nose_rings"],x)] for x in sorted(set(
                [q[0] for q in nose]+[1.20,1.30,1.36,1.38,1.39,1.40,1.80,1.89]+
                [round(float(s),6) for s in np.arange(.20,1.39,.02)]))]
            self.reg["S8_stop"].update(action="R10.10 C1 residual; protected mask held; see measured gates",start=start)
        a=[*nose,*self.ref["forward_stations_model_mm"]["rows"][1:],
           *[[x,t-rad,b-rad,w] for x,t,b,w in [(78,29.67,5.90,9.83),(118,29.66,5.64,9.90),
           (137,29.66,7.65,9.83),(145,29.6,9.12,9.35),(150,29.40,10.03,8.80),
           (155,28.92,11.02,7.98),(164,27.97,12.97,6.),(170,27.32,14.26,5.16),(178,26.42,16.24,4.45),
           *TRACE["tail"]]]]
        self.stations=a
        # Refacet only the front-facing flight deck. All later, underside and
        # |x|<2 protected coordinates use their original world registration.
        # X at the two sill endpoints is anchored by side stroke 232; the
        # inboard upper corner remains on the original pressure loft.
        # Keep the traced lower sill .04 inside the .25 side-view envelope.
        yz=[(y,z-(.04 if i<3 else 0)) for i,(y,z) in enumerate(TRACE["pane1_yz"])]
        self.yz=yz
        side=TRACE["pane1_side_line"]
        yu,zu=yz[-1]
        def crown(x):
            t,b,w=interp(a,x)
            return rad+(t+b)/2+(t-b)/2*math.sqrt(max(0,1-(yu/w)**2))
        low=4;high=8
        for _ in range(32):
            mid=(low+high)/2
            if crown(mid)>zu:high=mid
            else:low=mid
        A=np.array([[*yz[0],1],[*yz[2],1],[*yz[-1],1]])
        self.plane=np.linalg.solve(A,[side[0][0],side[1][0]-.19,(low+high)/2]).tolist()
        def ring(row):
            x,t,b,w=row;pts=[]
            for angle in self.ang:
                y=w*math.sin(angle);z=rad+(t+b)/2+(t-b)*math.cos(angle)/2;xx=x
                if 0<x<2 and hit:
                    y,z=nose_yz(TRACE["nose_rings"],x,angle,rad,start)
                if abs(y)<1e-12:y=0.
                pts.append((xx,y,z))
            return pts
        f=self.loft("Pressure body | AC34 side and AC35 plan",[ring(row) for row in a],0)
        triangulate(f)
        # Subdivide *only* the original upper-skin triangles. No new station
        # strips or diagonals are introduced through either FT-S lip box.
        bm=bmesh.new();bm.from_mesh(f.data)
        edges=[e for e in bm.edges if all(2<=v.co.x<=12 and v.co.z>15.9 and abs(v.co.y)<5 for v in e.verts)]
        bmesh.ops.subdivide_edges(bm,edges=edges,cuts=15,use_grid_fill=True)
        for v in bm.verts:
            x,y,z=v.co
            if 3.45<x<9 and z>=17.5 and abs(y)<3.7:
                d=boundary_distance(abs(y),z,yz)
                u=max(0,min(1,(1.04-d)/.62));u=u*u*(3-2*u)*min(1,(z-17.5)/.5)
                v.co.x+=u*(self.px(abs(y),z)-x)
        bm.to_mesh(f.data);bm.free();triangulate(f)
        return f

    def px(self,y,z):return self.plane[0]*y+self.plane[1]*z+self.plane[2]

    def tool(self,name,blocks):
        V=[];F=[]
        for rings in blocks:
            base=len(V);n=len(rings[0]);V.extend(p for row in rings for p in row)
            for i in range(len(rings)-1):
                q=base+n*i
                F.extend((q+j,q+(j+1)%n,q+n+(j+1)%n,q+n+j) for j in range(n))
            F.extend([tuple(base+j for j in reversed(range(n))),
                      tuple(base+(len(rings)-1)*n+j for j in range(n))])
        return mesh(name,V,F,self.coll,self.mat[1])

    def glazing_doors(self,fus):
        t=tree(fus); yz=self.yz
        self.body_normals=normal_reference(fus)
        snapshot(self.out,"uncut-pressure-body",fus)
        def height(x,z):
            return cast(t,(x,30,z),(0,-1,0))[0].y
        self.uncut_body=t
        # Each pane is a real solid cell. First replace the registered front
        # patch by a plane recessed .04 normal; leave the centre pillar intact.
        facets=[];facet_tools=[]
        dp=.04*math.sqrt(1+self.plane[0]**2+self.plane[1]**2)
        for side in (-1,1):
            prefix=[(3.5,side*y,z) for y,z in yz]
            cap=[(self.px(y,z)+dp,side*y,z) for y,z in yz]
            # Exact registered X projection 3.5..7.5. Both the pocket and
            # its colour owner have the same planar back at the aft limit.
            far=[(7.5,side*y,z) for y,z in yz]
            facets.append([cap,far]);facet_tools.append([prefix,far])
        cells=[];doors=[];self.door_records=[];self.window_records=[]
        k=self.k;clear=self.ref["ground_clearances"]["landmarks"]
        for sign in (-1,1):
            def window(poly,conformal=False):
                ys=[height(x,z) for x,z in poly]
                if conformal:
                    cells.append([[(x,sign*(y+d),z) for (x,z),y in zip(poly,ys)] for d in (-.45,.45)])
                else:cells.append([[(x,sign*y,z) for x,z in poly] for y in [min(ys)-.45,max(ys)+.45]])
            for deck,lo,hi,pitch,z,key in (("M",21.81,145.2,1.747,16.98,"main_deck_M1_to_M5"),
                                           ("U",35.77,147.,1.747,24.57,"upper_deck_U1_to_U3")):
                centre=[v*k for v in self.ref["door_stations"][key]]
                for j in range(1+int((hi-lo)/pitch)):
                    x=lo+j*pitch
                    i=min(range(len(centre)),key=lambda i:abs(x-centre[i]))
                    if abs(x-centre[i])<1.9:continue
                    dr=TRACE["doors"][deck+str(i+1)]
                    dist=dr["width"]/2+.225+.4+.48+.004
                    if abs(x-centre[i])<dist:x=centre[i]+math.copysign(dist,x-centre[i])
                    zz=z+.002*x
                    poly=[(x+.48*math.copysign(abs(math.cos(a))**.64,math.cos(a)),
                           zz+.61*math.copysign(abs(math.sin(a))**.64,math.sin(a))) for a in self.ang[::8]]
                    window(poly);self.window_records.append([sign,deck,poly])
                for j,x in enumerate(centre):
                    lab=deck+str(j+1);d=TRACE["doors"][lab];sill=clear[lab]*k
                    zc=sill+d["height"]/2
                    # Ruled .45 wide (in drawing plane) round groove. The
                    # .20 depth is normal to the skin, not along global Y.
                    def loop(offset):
                        return rounded_rect(x,zc,d["width"]+2*offset,d["height"]+2*offset,d["corner"]+offset)
                    outer,inner=loop(.225),loop(-.225)
                    # Both closed contours grow identical stock; four rings
                    # form a closed annular tool with no lid across the door.
                    rings=[]
                    for poly,depth in [(outer,.45),(outer,-.20),(inner,-.20),(inner,.45)]:
                        rr=[]
                        for xx,zz in poly:
                            p,n=cast(t,(xx,sign*30,zz),(0,-sign,0))
                            rr.append(tuple(p+Vector((0,sign*depth/abs(n.y),0))))
                        rings.append(rr)
                    # The long edges must follow the curved hull, not the
                    # straight chord joining the two endpoints of a door.
                    rings=self._refine_door(rings,t,sign)
                    doors.append(rings)
                    self.door_records.append(dict(side=sign,id=lab,x=x,sill=sill,outer=outer,inner=inner))
            # Move only the inner and outer uprights within the .25 outline
            # tolerance, to keep a real .40 mullion rather than merging cells.
            poly2=[(x+(.17 if i in (0,1,7) else -.05 if i in (3,4,5) else .07),z)
                   for i,(x,z) in enumerate(TRACE["pane2_xz"])]
            poly3=[(x+(.04 if i in (0,1,7,8) else 0),z) for i,(x,z) in enumerate(TRACE["pane3_xz"])]
            window(poly2,True);window(poly3,True)
        V=[];F=[]
        for rings in doors:
            b=len(V);n=len(rings[0]);V.extend(p for row in rings for p in row)
            for i in range(4):
                F.extend((b+i*n+j,b+i*n+(j+1)%n,b+(i+1)%4*n+(j+1)%n,b+(i+1)%4*n+j) for j in range(n))
        gd=mesh("16 passenger door annular tools",V,F,self.coll,self.mat[0])
        triangulate(gd);boolean(fus,gd,"DIFFERENCE");remove(gd)
        name="Cockpit and cabin glazing | real inlays"
        pane=self.tool(name,cells);triangulate(pane)
        blank=copy(fus);boolean(fus,pane,"DIFFERENCE");boolean(pane,blank,"INTERSECT")
        pocket=self.tool("No.1 X pockets",facet_tools);triangulate(pocket);boolean(fus,pocket,"DIFFERENCE");remove(pocket)
        # The true clipped flat front cells have their own fitted cap. Their
        # boundaries are disjoint from all the Y-clipped glazing; combine mesh
        # data, not coincident Boolean walls on the two sill planes.
        front=self.tool("No.1 facet cells",facets);triangulate(front)
        boolean(front,blank,"INTERSECT");remove(blank)
        bm=bmesh.new();bm.from_mesh(pane.data);bm.from_mesh(front.data);bm.to_mesh(pane.data);bm.free();remove(front)
        pane.data.materials.clear();pane.data.materials.append(self.mat[1])
        self.reg.update(pane1_yz=yz,pane1_plane=self.plane,pane1_recess=.04,
                        windows=self.window_records,doors=self.door_records)
        return pane

    @staticmethod
    def _refine_door(rings,t,sign):
        out=[[] for _ in rings]
        for i in range(len(rings[0])):
            a,b=Vector(rings[0][i]),Vector(rings[0][(i+1)%len(rings[0])])
            count=max(1,math.ceil((a-b).length/.22))
            for k,row in enumerate(rings):
                a,b=Vector(row[i]),Vector(row[(i+1)%len(row)])
                for j in range(count):
                    p=a.lerp(b,j/count)
                    hit,n=cast(t,(p.x,sign*30,p.z),(0,-sign,0))
                    out[k].append((p.x,hit.y+sign*(.45 if k in (0,3) else -.2)/abs(n.y),p.z))
        return out

    def apu(self,fus):
        x,t,b,w=TRACE["tail"][-1]
        H,W=t-b,2*w;D=min(1.35,W-.90,H-.90)
        self.reg["apu"]=dict(x=x,width=W,height=H,ratio=H/W,diameter=D,
                              variant="recess" if D>=.60 else "provisional flush disc" if D>0 else "plain")
        if D<=0:return None
        z=(b+t)/2
        def tube(name,x1,x2):
            return self.loft(name,[[(xx,D/2*math.cos(a),z+D/2*math.sin(a)) for a in self.ang] for xx in (x1,x2)],1)
        recess=.65 if D>=.6 else 0
        tool=tube("APU pocket cutter",x+.5,x-recess-.30)
        boolean(fus,tool,"DIFFERENCE");remove(tool)
        return tube("APU graphite floor",x-recess,x-recess-.30)

    def flying(self,span,fus):
        ou=self.ref["outer_wing_stations_model_mm"]["rows"]
        wr=[[5,48.69,99.97,13.,7.1],[10,52.84,101.31,13.3,6.6],[18,59.48,103.44,13.4,5.9],
            [28,67.69,106.13,13.5,5.6],[40,77.48,110.44,13.95,4.9],
            *[[y,l,r,14.4+(y-55)*.075,3.85-(y-55)*.054] for y,l,r in ou],
            [span-.29,130.3,139.9,17.72,.80]]
        targets={y:z for y,z,_ in TRACE["wing_lower"]}
        for row in wr:
            if row[0] in targets:
                row[3]=targets[row[0]]-min(p[2] for p in foil(row[1],row[2],row[0],0,row[4]))
        # Keep the original submerged |y|=5 attachment; extrapolating the
        # exposed wing curve through the body would break the protected keel.
        self.reg["wr"]=wr
        self.reg["canoes"]=[];self.reg["stab"]=[];self.reg["pylons"]={}
        for s in (-1,1):
            tag="L" if s<0 else "R"
            w=self.loft("Wing "+tag,[foil(l,r,y,z,t,s) for y,l,r,z,t in wr],2)
            self.wings[tag]=w;triangulate(w);skin=tree(w)
            self.loft("Fence "+tag,[[(x,s*y,z) for x,z in [(130.3,17.65),(135.5,20.76),(139.85,20.50),
                      (138.15,17.9),(139.7,14.49),(136.4,15.25)]] for y in [span-.58,span]],2)
            for i,rec in enumerate(TRACE["canoes"]):
                y=rec["y"];l,r,z,th=interp(wr,y);ch=r-l
                start=r-.33*ch;end=rec["tip_x"]
                def bottom(x):
                    xx=min(r-.035,max(l+.035,x))
                    p=skin.ray_cast((xx,s*y,-30),(0,0,1))[0]
                    return p.z if p is not None else z
                rings=[]
                for u,frac in [(0,.04),(.08,.51),(.22,.91),(.40,1),(.57,.98),(.70,.80),(.84,.52),(.95,.23),(1,.035)]:
                    x=start+u*(end-start);base=bottom(x)
                    zc=base-.31*frac
                    rings.append([(x,s*y+.50*frac*math.cos(a),zc+.59*frac*math.sin(a)) for a in self.ang[::3]])
                c=self.loft("Flap track canoe tool",rings,2);triangulate(c);boolean(w,c,"UNION");remove(c)
                self.reg["canoes"].append(dict(wing=tag,y=y,peak_x=start+.4*(end-start),start=start,te=r,
                                              tip=end,plan_tip=rec["tip_x"],variant="R10.8 AC35 registered plan tip"))
            tailrows=[]
            for y,l,r in TRACE["stab"]:
                z,th=interp([[1,20.80,3.05],[3.1,21.04,3],[18,22.72,2.1],[40,25.12,.8],
                             [41.76,25.30,.64]],y)
                tailrows.append(foil(l,r,y,z,min(th,(r-l)*.32),s))
            tail=self.loft("Horizontal stabilizer "+tag,tailrows,2);triangulate(tail)
            boolean(tail,fus,"DIFFERENCE")
            for lab,yy,xx in [("In",14.8*self.k,22.23*self.k),("Out",25.7*self.k,29.94*self.k)]:
                ze=(1.05 if lab=="In" else 1.90)*self.k+5.23
                self.engine(s,tag,lab,xx,yy,ze,wr,skin)
        rings=[]
        for z,l,r,_ in TRACE["fin"]:
            th=interp([[25.4,3.85],[33,3.16],[62.6,1.35],[66.47,.85]],z)[0]
            rings.append(foil(l,r,0,z,th,vertical=True))
        fin=self.loft("Vertical stabilizer",rings,3);triangulate(fin)
        self.fin_normals=normal_reference(fin)
        snapshot(self.out,"uncut-fin",fin)
        return fin

    def engine(self,s,tag,lab,x,y,z,wr,wingtree):
        eng=self.ref["gp7270_nacelle"];L=eng["lip_to_plug_length"]*self.k;t=lab+tag
        breaks=[sum(eng["successive_axial_lengths"][:i])*self.k for i in range(1,5)]
        sy=s*y;ang=self.ang
        def ring(dx,r):
            return [(x+dx,sy+r*eng["front_view_width"]*self.k/10.66*math.sin(a),
                     z+r*eng["front_view_height"]*self.k/10.66*math.cos(a)) for a in ang]
        body=[(0,4.38),(.42,4.96),(breaks[0],5.30),(7,5.33),(breaks[1],5.0),(breaks[2],4.45),
              (16.,3.69),(11,3.56),(2.10,3.91),(.36,4.08)]
        self.loft("GP7270 fan cowl "+t,[ring(dx,r) for dx,r in body],0,True)
        self.loft("Alloy intake lip "+t,[ring(dx,r) for dx,r in [(-.03,4.40),(.37,4.98),(.64,5.0),(.46,4.88),
                  (.03,4.37),(.31,4.13),(.65,4.06),(.50,4.02),(.12,4.11)]],2,True)
        if lab=="In":
            self.loft("Inboard reverser sleeve "+tag,[ring(dx,r) for dx,r in
                      [(8.75,5.20),(9.18,5.14),(9.18,5.04),(8.75,5.10)]],2,True)
        self.loft("Core exhaust "+t,[ring(dx,r) for dx,r in [(8,2.65),(14.6,3.02),(19,2.40),(L,1.25),(L-.34,.81),(17.2,1.16)]],2,True)
        # Axial coordinate positive aft; shared, concentric face and ribs.
        # Hidden foot is intentional CAD engagement, NOT deposited-path proof.
        def base(r):return 2.86+(r-1.20)*(.21/2.77)
        def face(r):return base(r)+.15
        def circular(dx,r):return [(x+dx,sy+r*math.cos(a),z+r*math.sin(a)) for a in ang]
        self.loft("Fan plane and spinner "+t,[circular(dx,r) for dx,r in
                 [(1,.07),(2.35,.86),(2.86,1.20),(face(1.25),1.25),(face(3.95),3.95),
                  (3.08,4.00),(3.86,4.0)]],1)
        for j in range(16):
            rr=[]
            for r in [1.14,1.25,1.5,2.,2.4,2.8,3.2,3.5,3.8,3.96]:
                a=TAU*j/16+.28*(r-1.14)/(3.96-1.14);da=math.asin(.23/r)
                rr.append([(x+face(r)+d,sy+r*math.cos(a+off),z+r*math.sin(a+off)) for d,off in
                           [(-.27,-da),(-.27,da),(.12,da),(.12,-da)]])
            self.loft("Fan rib "+t+str(j),rr,2)
        l,r,_,_=interp(wr,y);mi=(max(l,x+7)+min(r,x+23.4))/2
        lower=cast(wingtree,(mi,sy,-30),(0,0,1))[0].z
        upper=cast(wingtree,(mi,sy,45),(0,0,-1))[0].z
        top=lower+min(.50,(upper-lower)/2)
        bottom=z+4.4
        # The top-ring mid station ahead of LE has no lower-skin hit. Use
        # the midpoint of the actual contact chord, not an extrapolated wing.
        rings=[]
        for le,te,th,is_top in [(x+5.2,x+18.9,1.15,False),(x+7,x+23.4,1.05,True)]:
            ring0=[]
            for px,dy,_ in foil(le,te,0,0,th,vertical=True):
                u=max(0,min(1,(px-le)/(l-le))) if l>le else 1
                zz=(bottom+.28+(top-bottom-.28)*u) if is_top else bottom
                ring0.append((px,sy+dy,zz))
            rings.append(ring0)
        p=self.loft("Pylon "+t,rings,2);triangulate(p)
        # Actual upper triangles form the lower face of the removal prism;
        # interpolate *vertices* of the same rings (not regenerated foils).
        # Rows at y_eng±3 interpolate the loft triangulation within <.01.
        above=[]
        for yy in sorted(set([y-3,y+3]+[row[0] for row in wr if y-3<row[0]<y+3])):
            le,te,zz,th=interp(wr,yy)
            pts=foil(le,te,yy,zz,th,s)[:37]
            above.append(pts+[(X,Y,Z+30) for X,Y,Z in reversed(pts)])
        tool=self.loft("Above upper wing prism",above,2);triangulate(tool);boolean(p,tool,"DIFFERENCE");remove(tool)
        # Production source, not a disconnected core repaired by the plate
        # packer: carry the existing 3.00 x .85 internal 12-o'clock web only
        # to .15 inside the pylon base. It does not change the outer nacelle.
        web=self.loft("Internal core-to-pylon web",[[(x+dx,sy+dy,z+dz) for dx,dy in
                     [(10,-.425),(13,-.425),(13,.425),(10,.425)]] for dz in [2.10,4.55]],2)
        boolean(p,web,"UNION");remove(web)
        self.pylons[t]=p;self.reg["pylons"][t]=dict(x=x,y=sy,z=z,LE=l,TE=r,mid=mi,lower=lower,upper=upper,top_ring=top)

    def lettering(self,fus,fin):
        trees={"MERIDIAN":tree(fus),"380":tree(fin)}
        for word,z0,size,depth,host,slot in [("MERIDIAN",20.,4.2,.45,fus,1),("380",45.,6.7,.30,fin,0)]:
            gg=LETTERS["words"][word]
            V=np.array([p for g in gg for loop in g["loops"] for p in loop])
            xmin,zmin=V.min(axis=0);xmax,zmax=V.max(axis=0);W=xmax-xmin
            centre=64.62 if word=="MERIDIAN" else 178.13890
            variant="registered centre"
            if word=="MERIDIAN":
                sill=self.ref["ground_clearances"]["landmarks"]["U1"]*self.k
                main_top=max(z for _,deck,poly in self.window_records if deck=="M" for x,z in poly if abs(x-centre)<W/2+1)
                lower=sill-.225-.404-zmax
                if lower+zmin>=main_top+.404:z0=lower;variant="lower both below U1"
                else:
                    u1=self.ref["door_stations"]["upper_deck_U1_to_U3"][0]*self.k
                    centre=u1+TRACE["doors"]["U1"]["width"]/2+.225+.60+W/2
                    variant="both start at U1 aft outer edge + .60"
            for sign in (-1,1):
                name=word+str(sign);vs=[];fs=[];loops=[]
                for g in gg:
                    poly=[[(float(centre-sign*(u-(xmin+xmax)/2)),z0+v) for u,v in ring] for ring in g["loops"]]
                    loops.append(poly)
                    flat=[p for ring in poly for p in ring];n=len(flat);b=len(vs)
                    # Narrow cells are individually ray registered to the
                    # exact uncut triangles. Cap them outside by .45, then
                    # intersect with the actual host, not a tangent plane.
                    for dep in (-depth,.45):
                        for xx,zz in flat:
                            p,no=cast(trees[word],(xx,sign*30,zz),(0,-sign,0))
                            vs.append((xx,p.y+sign*dep/abs(no.y),zz))
                    for i,j,k in g["tri"]:
                        fs.extend([(b+i,b+j,b+k),(b+n+k,b+n+j,b+n+i)])
                    a=0
                    for row in poly:
                        for j in range(len(row)):
                            i=a+j;k=a+(j+1)%len(row);fs.append((b+i,b+k,b+n+k,b+n+i))
                        a+=len(row)
                ob=mesh(name,vs,fs,self.coll,self.mat[slot]);blank=copy(host)
                triangulate(ob);boolean(host,ob,"DIFFERENCE");boolean(ob,blank,"INTERSECT");remove(blank)
                ob.data.materials.clear();ob.data.materials.append(self.mat[slot])
                self.glyphs[name]=dict(word=word,side=sign,centre=centre,z=z0,size=size,depth=depth,
                                      font=LETTERS["font"],variant=variant,loops=loops)
        (self.out/"glyph-register.json").write_text(json.dumps(self.glyphs,separators=(",",":"))+"\n")

    def finish(self):
        self.reg.update(trace=TRACE,glyph_font=LETTERS["font"])
        (self.out/"exterior-register.json").write_text(json.dumps(self.reg,indent=2)+"\n")

    def preview_measure(self,joined,wing,tag):
        """Check the actual display-wing UNION before its rigid stand pose."""
        j,w=tree(joined),tree(wing)
        for lab in ("In","Out"):
            n=lab+tag;p=self.pylons[n];v=np.array([v.co[:] for v in p.data.vertices])
            X,Y=v[:,:2].min(axis=0);xx,yy=v[:,:2].max(axis=0);values=[[],[]]
            row=self.reg["pylons"][n]
            pt=tree(p)
            for x in np.arange(X,xx+.001,.25):
                for y in np.arange(Y,yy+.001,.25):
                    ray=(x,y,45);d=(0,0,-1)
                    if pt.ray_cast(ray,d)[0] is None:continue
                    h=w.ray_cast(ray,d)[0];r=j.ray_cast(ray,d)[0]
                    if h is None or r is None:continue
                    values[int(x>row["LE"]+.15*(row["TE"]-row["LE"]))].append(r.z-h.z)
            self.preview[n]=dict(object=joined.name,LE_delta=max(values[0]),aft_delta=max(values[1]),
                                 samples=list(map(len,values)),units="mm; actual union minus upper wing")

    def shade(self,fus,glass,fin):
        for ob in (fus,glass,bpy.data.objects["MERIDIAN-1"],bpy.data.objects["MERIDIAN1"]):
            shade_skin(ob,self.body_normals)
        for ob in (fin,bpy.data.objects["380-1"],bpy.data.objects["3801"]):
            shade_skin(ob,self.fin_normals)
