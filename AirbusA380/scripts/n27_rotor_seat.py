"""N22 wheel/fork subassembly only. Shape two upper journal facets from
the *reached, independently floor-supported* rotor, then challenge spin
and backing. An axial/tread fixture is not a full-aircraft equilibrium.
"""
import sys,math
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
from scipy.optimize import linprog
from option_a_pair import source_mesh,tf,read,sha,put,tr,vv,vol,common,bounds,rot
from wb7_carriage import block,archive
from wb7_closure import d

def build(src,out,capture=False,narrow=False):
    p=src/"wheel/RESULT.json";r=read(p); end=r["states"][-1]
    def geom(k):
        a=r["owners"][k]["source"]["active"];m=source_mesh(a["source_path"],a["sha256"])
        change=r["owners"][k]["source"]["file_to_source_local_mm"]
        T=end["wheel_file_to_FS"] if k=="rotor0" else r["initial_full_matrix"][k]
        return tf(m,np.array(T)@change)
    wh=geom("rotor0");ho=geom("host");fork=geom("fork");keeper=geom("keeper")
    axle=np.array(end["axle_MM"]);assert abs(axle[0]-13.667)<.001
    cross=wh.rotate((90,0,0)).slice(0.).to_polygons();assert len(cross)==1
    q=Polygon(cross[0]).convex_hull.simplify(1.e-5);vx=np.array(q.exterior.coords)[:,:2]*[1,-1]
    pairs=sorted(zip(vx[:-1],vx[1:]),key=lambda row:-min(e[1] for e in row))
    top=sorted(pairs[:2],key=lambda row:np.mean(row,axis=0)[0])
    assert min(min(a[1],b[1]) for a,b in top)>axle[2]+.3
    # Exact upper contact planes in FS, before the free starting gap.
    ns=[]; edges=[]
    for l,h in top:
        u=(h-l)/np.linalg.norm(h-l);nn=np.array([-u[1],0.,u[0]])
        if nn[2]<0:nn=-nn
        ns.append(nn);edges.append(np.r_[l[0],0.,l[1]])
    floor_z=0.;axband=wh^block(axle,[4.,.88,4.])
    old=[common(wh,m.translate([0.,0.,-.334])) for m in (ho,fork)]
    assert old[0]<1e-8 and old[1]>.048
    out.mkdir(parents=True,exist_ok=False)
    # Full rotor, including tyre sidewalls, *not* just the central axle.
    # Within each axial slab the convex radial distance is maximised at
    # a real vertex of the clipped triangles. Pad in Y as well as radius
    # for a conservative 3D 0.15-mm offset, not just a section distance.
    lo,hi=bounds(wh)[:,1];slices=[]
    v=vv(wh)-axle
    cheek=min(abs(v[np.linalg.norm(v[:,(0,2)],axis=1)>.55,1]))-.002
    breaks=np.unique(np.r_[np.linspace(lo-1e-6,hi+1e-6,101),axle[1]-cheek,axle[1]+cheek])
    for yl,yh in zip(breaks[:-1],breaks[1:]):
        v=wh.trim_by_plane([0,1,0],yl).trim_by_plane([0,-1,0],-yh)
        if vol(v)>1e-12:slices.append((yl,yh,np.linalg.norm((vv(v)-axle)[:,(0,2)],axis=1).max()))
    def cover(pad):
        pieces=[]
        for yl,yh,radius in slices:
            R=(radius+pad+.00002)/math.cos(math.pi/96)
            pieces.append(d.md.Manifold.cylinder(yh-yl+2*pad,R,R,96).rotate([90,0,0]).translate([axle[0],yh+pad,axle[2]]))
        return d.union(pieces)
    padded=cover(.15);unpadded=cover(0)
    assert vol(wh-unpadded)<1e-8
    trials=[]
    for take in (.18,.22,.26,.30):
        # Negative halfspaces below either top facet make the functional
        # V-shaped void. Stock is above their *intersection*: two nonopposed
        # downward forces on the rotating axle, not a closed octagonal die.
        width=(1.318 if narrow else 1.36) if capture else .94
        upper=block(axle+[0,0,1.30],[1.68,width,1.63])
        a,b=[upper.trim_by_plane(nn,float(nn@(pt+[0,0,take]))) for nn,pt in zip(ns,edges)]
        yoke=ho+a+b
        # Remove the old nonbearing fairing toe. Rebuild only the bottom
        # return, independently check resulting bore wall and free spin.
        zcut=.41+take
        bottom=block([axle[0],0,zcut+.23],[1.72,.94,.46])
        yoke=(yoke+bottom).trim_by_plane([0,0,1],zcut)
        if capture:
            # Reopen the bottom-centre drain as a controlled throat. A
            # 0.86 mm mouth passes prints/tools, not the in-plane Ø1
            # octagonal axle (min caliper ~.924). Keep substantial material
            # on BOTH sides, not an under-thickness roof across the throat.
            raw=block([axle[0],0,(axle[2]+zcut)/2],[2.25,width,axle[2]-zcut])
            disk=d.md.Manifold.cylinder(2.4,.70,.70,96).rotate([90,0,0]).translate(axle+[0,1.2,0])
            throat=block([axle[0],0,(zcut+axle[2])/2],[.86,2.1,axle[2]-zcut+.08])
            lower_tool=disk.trim_by_plane([0,0,-1],-axle[2]-.10)
            yoke=((ho+raw).trim_by_plane([0,0,1],zcut)-lower_tool-throat)+a+b
        # Counterbore lower faces of fork only in the two tread lanes.
        cuts=[block([axle[0],sy,3.54],[3.70 if capture else 2.5,1.90 if capture else 1.39,
                    2*(3.433+take+(.19 if capture else .16)-3.54)]) for sy in (-1.50,1.50)]
        F=fork-d.union(cuts)
        loaded=yoke.translate([0,0,-take]);fl=F.translate([0,0,-take])
        # Areas: work on each *actual* rotor face backed by .08 mm radial
        # stock on BOTH members. Tangent lines get no contact area.
        def surface(mesh,nn,pt,sign):
            tri=vv(mesh)[mesh.to_mesh64().tri_verts]
            vec=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);D=np.linalg.norm(vec,axis=1)
            yes=(abs((tri-pt)@nn).max(1)<2e-6)&((vec@nn)*sign>D*.99999)&(D>1e-12)
            ex=np.array([nn[2],0,-nn[0]]);ans=[]
            for f in tri[yes]:
                pol=Polygon(np.c_[(f-pt)@ex,f[:,1]])
                if pol.area>1e-12:ans.append(pol)
            return unary_union(ans)
        patches=[];min_back=[]
        for nn,pt in zip(ns,edges):
            P=surface(wh,nn,pt,1)&surface(loaded,nn,pt,-1)
            patches.append(float(P.area))
            c=P.representative_point() if not P.is_empty else None
            if c is None:min_back.append(0.);continue
            ex=np.array([nn[2],0,-nn[0]]);c3=pt+c.x*ex+[0,c.y,0]
            min_back.append(min(common(block(c3+u*.08*nn,[.04]*3),v) for u,v in ((1,loaded),(-1,wh)))/(.04**3))
        # Finite F7 force at rotor, two non-torque idealised facet normals.
        static=linprog([0.,0.,1.],A_eq=np.c_[np.array(ns).T,[0,0,0]],b_eq=[0,0,.086*2*9.81],
                       A_ub=np.c_[np.eye(2),-np.array(patches)],b_ub=[0,0],bounds=(0,None),method="highs")
        # First free spin: real rotor, raw *minimum* gap sampled. For all
        # spin angles, every point lies inside axial-slab circumscribed disks;
        # min sample minus rotor arc displacement is also a lower bound.
        phases=np.arange(360.)*np.pi/180.
        spin=[];required=[]
        # Restrict to actual journal lane --- the rotating tyre remains in
        # the *separate* fork-body and whole-rotor tests at reached phase.
        radius=np.linalg.norm((vv(axband)-axle)[:,(0,2)],axis=1).max()
        for ang in phases:
            m=tf(axband,rot(axle,[0,1,0],math.degrees(ang)))
            spin.append(m.min_gap(yoke,.6))
            required.append(min((nn@pt-np.max(vv(m)@nn))/nn[2]+take for nn,pt in zip(ns,edges)))
        # Real positive controls: suppress both facet lands and restore the
        # old untrimmed fork to the measured extra .334-mm approach.
        oldgap=ho.translate([0,0,-take]).min_gap(axband,.6)
        repeat=common(wh,yoke.translate([0,0,-take-.025]))
        row=dict(takeup_mm=take,actual_upper_areas_mm2=patches,backing_probe_occupancy=min_back,
                 symmetric_vertical_only_MPa=float(static.fun) if static.success else None,
                 whole_rotor_nominal_loaded_X=[common(wh,v) for v in (yoke,loaded)],
                 top_land_overtravel_0025_mm3=repeat,old_host_axle_gap_at_new_seat_mm=oldgap,
                 bearing_free_spin_lower_mm=min(spin)-radius*math.pi/360.-1e-6,minimum_sample_mm=min(spin),
                 takeup_across_phase_mm=[min(required),max(required)],fork_removed_mm3=vol(fork-F),
                 fork_reached_tyre_gap_mm=fl.min_gap(wh,.6),carrier_table_at_loaded_mm=bounds(loaded)[0,2],
                 CC=[len(d.bits(v)) for v in (yoke,F)],unchanged_keeper_fork_common_after=common(F,keeper),
                 free_reached_fork_table_mm=bounds(fl)[0,2],old_fork_restored_0334_X_mm3=old[1])
        row["capture_trial"]=capture
        row["full_spin_running_gauge"]={"clearance_mm":.15,"whole_rotor_slab_count":len(slices),
            "live_gauge_common_mm3":common(padded,yoke),"inspection_gauge_components":len(d.bits(padded)),
            "actual_rotor_outside_unpadded_cover_mm3":vol(wh-unpadded),
            "wrong_raise_020_gauge_common_mm3":common(padded.translate([0.,0.,.20]),yoke),
            "fork_nominal_padded_rotor_mm3":common(padded,F)}
        row["assets"]={nm:archive(out/(f"{round(100*take)}-"+nm+".npz"),v) for nm,v in (("journal",yoke),("fork",F))}
        trials.append(row)
        print("ROTOR",take,"areas",patches,"pressure",row["symmetric_vertical_only_MPa"],"spin bound",
              row["bearing_free_spin_lower_mm"],"fork",row["fork_reached_tyre_gap_mm"],"NC",repeat,oldgap,flush=True)
    put(out/"receipt.json",dict(source=[str(p),sha(p)],axle_FS= axle,archive_frame="FS at reached independent wheel; candidate carrier prior to takeup",
        contact_plane_normals=ns,old_host_floor=bounds(ho)[0,2],first_tyre_fork=r["first_material_bracket_mm"],rows=trials,
        scope="Local vertical force screen only. No moment/side/tread-bank, actual assembly heave, contact compliance, printed wear, lock or installed acceptance."))

if __name__=="__main__":build(*(Path(f).resolve() for f in sys.argv[1:3]),"--throat" in sys.argv[3:],"--narrow" in sys.argv[3:])
