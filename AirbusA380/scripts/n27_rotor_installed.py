"""Rebase *only* the lower journal (not the whole aircraft or rotor) into its
real loaded location and meter the reopened face bank for the full N F7 book.
No actuator, lock or alternate-pose credit; all saved zero-source rows kept.
"""
import sys,math
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from scipy.optimize import linprog
from n27_rotor_seat import *


def build(src,support,out):
    p=support/"receipt.json";res=read(p);row=res["rows"][-1]
    wr=read(src/"wheel/RESULT.json");end=wr["states"][-1];axis=np.asarray(end["axle_MM"])
    T=np.asarray(wr["initial_full_matrix"]["host"]);take=row["takeup_mm"];assert take==.30
    srcrot=wr["owners"]["rotor0"]["source"]["active"]; wh=tf(source_mesh(srcrot["source_path"],srcrot["sha256"]),end["wheel_file_to_FS"])
    old=wr["owners"]["host"]["source"]["active"];ho=tf(source_mesh(old["source_path"],old["sha256"]),T)
    fork=wr["owners"]["fork"]["source"]["active"]; F=tf(source_mesh(fork["source_path"],fork["sha256"]),wr["initial_full_matrix"]["fork"])
    m=source_mesh(*row["assets"]["journal"])
    # Keep every fastener fitted to the upper portion on its original
    # register. Piecewise affine map (subdivide at both boundaries before
    # warping) gives exactly -take for all working lands and 0 at the mount.
    low,high=2.65,3.55
    # Crop the alternative's temporary side cheeks BEFORE the upper graft;
    # otherwise .148 mm³ of added stock reaches the preserved keeper mount.
    m=m.trim_by_plane([0,0,-1],-3.18)+ho.trim_by_plane([0,0,1],3.16)
    A=m.trim_by_plane([0,0,-1],-low).translate([0,0,-take])
    mid=m.trim_by_plane([0,0,1],low).trim_by_plane([0,0,-1],-high)
    M=np.eye(4);M[2,2]+=take/(high-low);M[2,3]=-high*take/(high-low)
    C=m.trim_by_plane([0,0,1],high);yoke=A+tf(mid,M)+C
    out.mkdir(parents=True,exist_ok=False)
    asset=archive(out/"journal-source-local.npz",tf(yoke,np.linalg.inv(T)))
    journal=tf(source_mesh(*asset),T)
    def skinshape(a,b):
        return vol(a-b)+vol(b-a)
    Upper=block([13,0,10.],[20,12,2*(10.-(high+.005))])
    unchanged=skinshape(journal^Upper,ho^Upper)
    assert unchanged<1e-6 and len(d.bits(journal))==1
    ns=np.array(res["contact_plane_normals"])
    def patch(m,n,c,sg):
        tri=vv(m)[m.to_mesh64().tri_verts]
        vec=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);D=np.linalg.norm(vec,axis=1)
        mask=(abs(tri@n-c).max(1)<2e-6)&((vec@n)*sg>D*.99999)&(D>1e-13)
        ex=np.array([n[2],0,-n[0]])
        return unary_union([Polygon(np.c_[z@ex,z[:,1]]) for z in tri[mask]])
    centre=wh^block(axis,[4.,.88,4.]);cells=[];areas=[];planes=[]
    for n in ns:
        c=np.max(vv(centre)@n); P=patch(wh,n,c,1)&patch(journal,n,c,-1)
        areas.append(float(P.area));planes.append(float(c))
        if P.is_empty:continue
        x,y,X,Y=P.bounds;ex=np.array([n[2],0,-n[0]])
        for u in np.linspace(x,X,5)[:-1]:
            for v in np.linspace(y,Y,9)[:-1]:
                a=P&box(u,v,u+(X-x)/4,v+(Y-y)/8)
                if a.area>1e-9:cells.append((a.area,c*n+ex*a.centroid.x+[0,a.centroid.y,0],n))
    assert min(areas)>.50 and min(row["backing_probe_occupancy"])>.99
    # F/M in the archive are FS forces and moments about original J, just
    # as loads22.py uses. Translate once to the axle centre. Normal field
    # on the housing points UP; it balances the force from the wheel.
    manifest=read(src/"book-minus2/RESULT.json")["F7_source"];assert sha(manifest["path"])==manifest["sha256"]
    with np.load(manifest["path"]) as z:
        bank=z["world_F_M"];ix=z["case_mode_vertex"][:,2]
    J=np.asarray(read(src/"GEOMETRY.json")["actual_J_index_to_FS"])[:3,3]
    wrench=np.c_[bank[:,:3],bank[:,3:]-np.cross(axis-J,bank[:,:3])]
    npatch=len(cells);area=np.array([v[0] for v in cells]);Q=np.array([np.r_[n,np.cross(pt-axis,n)] for a,pt,n in cells]).T
    cap=np.c_[np.eye(npatch),-area]; eq=np.c_[Q,np.zeros(6)]
    # Necessary physical inequalities before LP: no side reaction; roll
    # moment cannot exceed width*Fz with exclusively upward bearing normals.
    span=max(abs(pt[1]-axis[1]) for a,pt,n in cells)
    side=abs(wrench[:,1])>1e-8
    roll=abs(wrench[:,3])>span*wrench[:,2]+1e-8
    zero=np.max(abs(wrench),axis=1)<1e-12
    good=zero.copy();press=np.full(len(bank),np.nan);press[zero]=0.
    fields=np.zeros((len(bank),npatch))
    for j in np.flatnonzero(~(side|roll|zero)):
        sol=linprog(np.r_[np.zeros(npatch),1.],A_eq=eq,b_eq=wrench[j],A_ub=cap,b_ub=np.zeros(npatch),bounds=(0,None),method="highs")
        if sol.status==2:continue
        if not sol.success:raise RuntimeError(sol.message)
        err=max(abs(Q@sol.x[:-1]-wrench[j]))
        if err>3e-7:raise ValueError((j,err))
        fields[j]=sol.x[:-1];press[j]=sol.x[-1];good[j]=sol.x[-1]<=10.+1e-9
    negative=linprog(np.ones(npatch),A_eq=Q,b_eq=[0,.10,.80,0,0,0],bounds=(0,None),method="highs")
    assert negative.status==2
    fn=out/"all-rows.npz";np.savez_compressed(fn,force=fields,pressure=press,pass_10MPa=good,case_vertex=ix,
                wrench_about_axle_FS=wrench,cells=Q,area_mm2=area,side_excluded=side,roll_excluded=roll)
    # Along a straight *relative* take-up only: now the housing stays at
    # original mount. The independently rotating wheel hangs below it when
    # unloaded. That pose cannot be imposed on a table-height airframe.
    loaded=common(wh,journal);oldgap=wh.min_gap(ho,.6)
    fail=int(np.sum(~good[ix]));widx=int(np.argmax(abs(wrench[:,3])-span*wrench[:,2]))
    print("REBASE upper stock difference",unchanged,"mm3; wheel and J1 unchanged; old gap",oldgap,"new backed",areas,flush=True)
    print("WHEEL BANK",int(np.sum(good[ix])),"/",len(ix),"asymmetric roll rejected",sum(roll[ix]),
          "side rejected",sum(side[ix]),"worst roll Mx",wrench[widx,3],"allowed",span*wrench[widx,2],flush=True)
    put(out/"receipt.json",dict(source=[str(p),sha(p)],F7_source=manifest,source_local=asset,fields=[str(fn),sha(fn)],
        mount_material_difference_mm3=unchanged,rotor_axle_FS=axis,live_wheel_common_mm3=loaded,
        old_host_gap_mm=oldgap,restored_older_fork_to_tyre_mm=wh.min_gap(F,.6),actual_backed_areas_mm2=areas,
        table_height_mm=bounds(journal)[0,2],opposing_normal_y=Q[1].tolist(),
        passed=int(np.sum(good[ix])),total=len(ix),passed_unique=int(sum(good)),total_unique=len(good),
        zero_count=int(sum(zero[ix])),required_side_count=int(sum(side[ix])),insufficient_roll_count=int(sum(roll[ix])),
        worst_roll=dict(FM=wrench[widx],available=span*wrench[widx,2],case_vertex_index=widx),
        measured_at_nominal_backed_seat_only=True,release=False,
        scope="No lateral or opposite-side contact across play is credited. Other possible axial/tilted settlements not ruled out; no full F7, free-rotor LC, or kit clearance pass inferred."))

if __name__=="__main__":build(*(Path(f).resolve() for f in sys.argv[1:]))
