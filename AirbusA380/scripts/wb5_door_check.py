"""Reopen the frozen six parts and the separate run4 integrated mechanism index.

Coupon Python, -B wb5_door_check.py end {R,L}. Separate wb5_door_local.py and
wb5_door_travel.py take the hand; wb5_door_report.py report/verify seals them.
No generator geometry replaces a reloaded operating body. Construction masks
are used only *inside* the issued articles (or in named physical controls).
"""
import sys, itertools
sys.dont_write_bytecode=True
from wb5_door_gauge import *
from option_a_pair import FP, frame, interval, source_mesh, witness
from option_a_installed import axes
from bench import classify
from surface import mic
from motion import upd
import shapely
from shapely.geometry import Polygon

RUN4=D4.parent; IDX=RUN4/"inspection/native-index.json"
HASH5="951c1218978a2e35873dbf7198de38187e6cc305c72da20087a4b38d41aa7632"


@lru_cache(None)
def data():
    assert sha(OUT/"scene.json")==HASH5 and sha(RUN4/"issued.json")==GEAR4
    j=read(OUT/"scene.json"); a=read(IDX)
    assert a["issued_sha"]==GEAR4 and sha(a["fork_axes"][0])==a["fork_axes"][1]
    for path,digest in j["immutable_dependencies"].items():assert sha(path)==digest,path
    k=Kit(SRC,ROOT/"compound4",ROOT/"run3")
    k.doors={"door"+q["hand"]+":"+q["name"]:q for q in j["assets"]}
    return j,a,k


@lru_cache(maxsize=420)
def door(h,n,f=0.):
    """Local positive-|WS| actual angle; call with f=1 for the fore DOWN display."""
    lab="door"+h+":"+n;k=data()[2]
    return tf(k.door(lab,f,1.),MIR[h])


@lru_cache(maxsize=1000)
def gear(u,h,n,t,ph=0.,sp=0.,release=0.):
    """Independent of stock.mover: world handed joints in run4's Blender target
    index, original STL+T, its independently saved drives and root solid states.
    Convert to the door hand's canonical metrology only at the very end.
    """
    a=data()[1];grp=u+h;g=a["groups"][grp];row=a["main_rows"][grp+":"+n]
    if n=="mount":
        name=a["mount_stations"][grp][round(4*release)]
        return tf(source_mesh(*a["assets"][name]),MIR[h])
    M=frame(g,t,n)
    if n in g["axles"] or n in ("truck","retainer","keypin"):
        M=M@rot(g["J2"],g["J2axis"],ph)
        if n in g["axles"]:M=M@rot(g["axles"][n],g["spin_axis"],sp)
    return tf(source_mesh(*a["assets"][row["n"]]),MIR[h]@M@np.array(row["T"]))


def diff(a,b):
    return dict(added_mm3=vol(a-b),removed_mm3=vol(b-a))


def bounds_fs(m,h):return bounds(tf(m,MIR[h])) if vol(m)>E else None


def registered(h,m):
    """Only real first visible native triangles. Parked shadows aren't faces."""
    good=[]
    for tri in faces(m,False):
        centroid=tri.mean(0)
        q=np.vstack((centroid,.99999*tri+.00001*centroid))
        if max(abs(z-underside(h,float(x),float(y))) for x,y,z in q)<.000022:
            good.append(Polygon(tri[:,:2]))
    return shapely.set_precision(shapely.union_all(good),1e-6) if good else Polygon()


def interface(h):
    j,a,k=data();rows={}
    for q in [s for s in j["assets"] if s["hand"]==h]:
        n=q["name"];lab="door"+h+":"+n;m=loadrow(q)
        assert Path(q["path"]).is_relative_to(OUT) and len(m.decompose())==len(bits(m))==1
        F=m.to_mesh64().tri_verts
        _,ct=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0,return_counts=True)
        assert (ct==2).all();wrong=0.; states=[]
        for b,f in itertools.product((0.,.333,1.),(0.,.153,.5,.873,1.)):
            actual=(q["down_fraction"]+(1-q["down_fraction"])*f if b==0. else f)
            mot=q["motion"];loc=rot(mot["axis"],mot["direction"],actual*mot["opening_deg"])
            M=np.asarray(q["transforms"]["flight"])@loc;K=k.door_matrix(lab,f,b)
            err=np.max(abs(K-M));world=k.door(lab,f,b)
            assert err<1.e-12 and max(diff(world,tf(m,M)).values())<1.e-7
            states.append([b,f,actual,err])
        if n!="shared-support":
            wrong=vol(k.door(lab,0.,1.)-k.door(lab,.67,1.))
            assert wrong>6.
        delta=diff(m,old(h,n))
        if n=="aft-leaf":
            src=next(s for s in source()["assets"] if s["name"]==n and s["hand"]==h)
            assert q["sha256"]==src["sha256"] and max(delta.values())<E
        else:assert min(delta.values())>1.
        rows[n]=dict(path=q["path"],sha256=q["sha256"],volume_mm3=vol(m),positive_components=list(map(vol,bits(m))),
                     non_two_face_edges=int(sum(ct!=2)),deltas_against_actual_run4=delta,actual_Kit_poses=states,
                     counterfactual_wrong_angle_loses_mm3=wrong,hinge=q["motion"])
    return rows


def end(h):
    interface_rows=interface(h);S,z,tie,p=assemble(h)
    L,A,F=[door(h,n) for n in NAMES]
    sk=loadrow(read(OUT/h/"geometry.json")["leaves"]["fore"]["sheet"])
    for n,m in S.items():assert max(diff(m,door(h,n)).values())<1.e-6
    assert vol(sk-L)<E
    local=F^union(z["fore"]["fixed"].values());hardware=L-sk
    cover,proof=spinning(h)
    sensors=[]
    for ph,sp in ((-3.44,11.),(3.21,29.),(21.3,247.),(45.,0.),(55.,0.),(77.8,177.),(95.,138.)):
        wheel=gear("B",h,"rotor0",1.,ph,sp)
        dv=diff(wheel,mover("B",h,"rotor0",1.,ph,sp))
        lost=vol(wheel-cover);bad=vol(wheel-cover.translate([0.,.66,0.]))
        assert max(dv.values())<1e-6 and lost<E and bad>1.
        sensors.append(dict(pitch=ph,spin=sp,issued_vs_adapter_mm3=dv,escaped_mm3=lost,wrong_y_066_escape_mm3=bad))
    allph={}
    for name,m in [("whole_closed_fore",L),("closed_fore_outside_issued_faceplate",hardware),
                   ("all_positive_fore_fittings_including_embedded_roots",union(v for k,v in z["fore"]["moving"].items() if k!="sheet")^L),
                   ("entire_fore_fixed_zone",local),("interzone_tie",tie^F),("entire_shared_frame",F),("unchanged_aft_leaf",A)]:
        gap=max(0.,distance(cover,m,4.)-FP)
        allph[name]=dict(raw_lower_mm=gap,after_005_lower_mm=gap-.05,certifies_running=gap>=.15)
    assert all(allph[n]["certifies_running"] for n in ("closed_fore_outside_issued_faceplate","entire_fore_fixed_zone","interzone_tie"))
    assert not allph["whole_closed_fore"]["certifies_running"]
    # Attained dips independent of the enclosure construction and its samples.
    states=[]
    for ph in sorted(set(np.r_[PITCH,np.arange(0.,96.,2.5),53.9833333333,54.7])):
        for sp in (0.,11.,37.,87.,177.,271.):
            wh=gear("B",h,"rotor0",1.,ph,sp)
            m=common(wh,L);states.append([ph,sp,m,0. if m>E else distance(wh,L,2.),common(wh,local),common(wh,F),common(wh,A)])
    peak=max(states,key=lambda x:x[2]);intervals=[]
    edges=[PITCH[0],*np.arange(0.,96.,5.)]
    for lo,hi in zip(edges,edges[1:]):
        guard,_=spinning(h,"rotor0",1.,lo,hi);lb=max(0.,distance(guard,L,3.)-FP)
        hits=[r for r in states if lo<=r[0]<=hi]
        intervals.append(dict(pitch=[lo,hi],raw_full_spin_lower_mm=lb,certified=lb>=.15,
                              maximum_attained_mm3=max(r[2] for r in hits),minimum_attained_raw_mm=min(r[3] for r in hits)))
    w=gear("B",h,"rotor0",1.,45.,0.);oldL=old(h,"fore-leaf");oldF=old(h,"shared-support");w55=gear("B",h,"rotor0",1.,55.,0.)
    prev_w=build(h,BASE)[1]["fore"]["fixed"]["seat-web2"]^oldF
    restore=common(w,F+prev_w);base=common(w,oldL);new=common(w,L)
    assert abs(base-(.729520 if h=="R" else .729497))<.000002 and abs(base-common(w,native(h)))<E
    assert .41<new<.43 and common(w,L-sk)<E and common(w,local)<E
    assert .055<restore<.058 and common(F,w)<E
    dn=door(h,"fore-leaf",1.)
    reg=registered(h,L);regpark=registered(h,dn)
    proof55={}
    for name,wheel in (("45deg_spin0",w),("55deg_spin0",w55)):
        tr=faces(sk,False)
        r=nearest(tr,triangles(wheel));P=r["local_point_a"];Q=r["local_point_b"]
        N=(Q-P)/r["raw_mm"];tri=tr[r["triangle_a"]]
        nn=np.cross(tri[1]-tri[0],tri[2]-tri[0]);nn/=-np.linalg.norm(nn)
        assert N@nn>.99999
        ray=lambda m:[float((np.asarray(v.position)-P)@N) for v in m.ray_cast(P-.001*N,P+3.*N)]
        wr,sr=ray(wheel),ray(L)
        ball=md.Manifold.sphere(.050,40).translate(P+.400*N);bv=vol(ball)
        assert abs(wr[0]-r["raw_mm"])<.000005 and sr[1]>.60 and max(vol(ball-m) for m in (wheel,L,sk))<E
        assert vol(ball-dn)>.999*bv
        proof55[name]=dict(triangle_witness=r,native_FS=xyz(P,MIR[h]),wheel_FS=xyz(Q,MIR[h]),inward_normal_FS=MIR[h][:3,:3]@N,
              actual_wheel_ray_mm=wr,issued_fore_ray_mm=sr,normal_stock_budget_with_running_mm=wr[0]-.15,
              shortfall_versus_060_stock_plus_running_mm=.60+.15-wr[0],
              solid_coupon=dict(center_FS=xyz(P+.400*N,MIR[h]),radius_mm=.05,volume_mm3=bv,
                                outside_wheel=vol(ball-wheel),outside_leaf=vol(ball-L),lost_by_wrong_park=vol(ball-dn)),
              proof_scope="At this covered, interior native point the unchanged wheel occupies the inward normal before .60 mm; no backed .60-through-skin here can seat. No proof for other axles, different exterior, or a relocated seam omitting this point.")
    assert reg.area>64.88 and regpark.area<1.e-6
    return dict(scene_sha256=HASH5,hand=h,interchange=interface_rows,matched_integrated_index=[str(IDX),sha(IDX)],
          wheel_source=data()[1]["assets"][data()[1]["main_rows"]["B"+h+":rotor0"]["n"]],joints=axes()[1:],
          commands="B=1 FLIGHT, both leaves commanded zero; no synchronisation or parking. Separate rear/front spin angles do not move the tested front/fore pair.",
          continuous_all_allowed_pitch_arbitrary_spin=allph,cover=dict(**proof,controls=sensors),
          attained_grid_fields=["J2_deg","independent_spin_deg","closed_fore_common_mm3","closed_fore_raw_cap2_mm","fore_fixed_common_mm3","whole_frame_common_mm3","aft_common_mm3"],
          attained_grid=states,largest_sample_not_global=peak,conditional_intervals_not_substituted_for_full_range=intervals,
          original_pose=dict(old_whole=witness(w,oldL),old_native_common_mm3=common(w,native(h)),old_support=witness(w,oldF),
                             selected_whole=witness(w,L),selected_native_common_mm3=common(w,sk),selected_fore_hardware_common_mm3=common(w,hardware),
                             selected_support=witness(w,F),prior_web_restored_on_selected_frame_mm3=restore,intersection_FS_bounds=bounds_fs(w^L,h),
                             wrong_parked_tyre_common_mm3=common(w,dn),parked_actual_native_cover_mm2=regpark.area,required_fore_cover_mm2=reg.area),
          local_normal_no_go=proof55,primary_gate="FAIL: attained positive common in covered native material. Only fore hardware and its local support clear the continuous envelope.")


def write_section(name,h,fun):
    dest=OUT/(name+"-"+h+".json")
    if dest.exists():raise FileExistsError(dest)
    r=fun(h);put(dest,r)
    print(name,h,sha(dest),"NEGATIVE CONTROL OK",flush=True)


if __name__=="__main__":
    if sys.argv[1]=="end":write_section("end",sys.argv[2],end)
