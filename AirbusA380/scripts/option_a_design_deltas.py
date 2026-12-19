"""Attained material that must leave the named owner's path, not proposed cuts.
The six ±0.15 mm test offsets are an INSCRIBED subset of a clearance offset.
Unioned necessary material is a lower bound, never a cleared sweep or load credit.
"""
import sys
from option_a_pair import Kit,np,md,tf,xyz,vol,common,distance,union,archive,read,sha,put,bounds


def gauge(m,z):
    edits=[m^z]+[m^z.translate(d) for d in np.r_[np.eye(3),-np.eye(3)]*.15]
    return union(edits)


def go(k):
    rec=read(k.out/"motion.json")["full_pairs"];ans={}
    for h in "RL":
        w,b="W"+h,"B"+h
        for mover,obst in [(w+":drive",b+":rotor0"),(w+":mount",b+":slave"),(w+":mount",b+":yoke"),
                           (b+":yoke",b+":slave"),("door"+h+":shared-support",b+":yoke"),(w+":drive",w+":rotor0")]:
            key=next(n for n in rec if set(n.split(" / "))=={mover,obst})
            rt=rec[key];pose=rt["hit_pose"];assert pose and rt["peak_mm3"]>1.e-6
            poses=[pose]
            if mover==w+":drive" and obst==b+":rotor0":
                # The 147 published poses miss the between-station maximum.
                poses.extend([[0.,t,1.,"released"] for t in (0.328125,1/3,.34375,.359375)])
            row=[]
            for p in poses:
                scene=k.state(*p);m,z=scene[mover],scene[obst];val=common(m,z)
                row.append([val,p])
            val,p=max(row,key=lambda item:item[0]);state=k.state(*p);m,z=state[mover],state[obst]
            hit=m^z;required=gauge(m,z)
            assert vol(required)+1.e-7>=val
            nm=mover.replace(":","-")+"-vs-"+obst.replace(":","-")
            # Keep the no-go stock in the builder's reproducible DOWN frame.
            if mover.startswith("door"):M=k.door_matrix(mover,p[2],p[1])
            else:M=k.motion_matrix(mover,p[0] if mover.startswith("W") else p[1])
            asset=archive(k.out/"witness"/(nm+"-clearance-stock.npz"),tf(required,np.linalg.inv(M)))
            partition={};rest=hit
            if mover.startswith("W"):
                features=k.ap["W"].features(h,float(p[3]=="released"))
                for n in (("crank","cam","carried-seat") if mover.endswith("drive") else ("post","rail","core","guide","selector","passive-seat")):
                    u=tf(features[n],M);partition[n]=common(rest,u);rest=rest-u
            elif mover==b+":yoke":
                features=k.ap["B"].features(h)
                for n in ("protected-lower","new-upper"):
                    u=tf(features[n],M);partition[n]=common(rest,u);rest=rest-u
            partition["remainder"]=vol(rest)
            assert abs(sum(partition.values())-val)<1.e-4
            # These are actual one-pose rigid displacements, NOT minimum or
            # whole-stroke solutions. Do not prescribe moving frozen axles.
            displace={}
            for i,axis in enumerate(np.eye(3)):
                for sg in (-1,1):
                    d=sg*axis;probe=[]
                    for q in np.arange(.25,6.01,.25):
                        gap=distance(m.translate(q*d),z,.201)
                        probe.append([q,gap])
                        if gap>=.15:break
                    displace[f"{sg:+d}{'XYZ'[i]}"]=dict(first_tested_mm=probe[-1][0] if probe[-1][1]>=.15 else None,
                                                       last_raw_mm=probe[-1][1],coarse_sequence=probe)
            ans[nm]=dict(mover=mover,obstacle=obst,scheduled_peak=rt,also_measured=row,attained_pose=p,
                box_FS=bounds(hit),intersection_mm3=val,disjoint_attribution=partition,
                necessary_local_stock_at_015_mm3=vol(required),registered_clearance_stock=asset,
                conditional_displacement_at_this_witness_only=displace)
    cube=md.Manifold.cube([1.]*3);near=cube.translate([1.09,0,0]);far=cube.translate([1.151,0,0])
    fail=vol(gauge(cube,near));fine=vol(gauge(cube,far))
    assert common(cube,near)==0 and abs(fail-.06)<1.e-8 and fine<1.e-9
    put(k.out/"design-deltas.json",dict(issued_sha=sha(k.out/"issued.json"),pairs=ans,negative_missed_009_gap_mm3=fail,
        genuine_0151_mm_gap=fine,scope="At the recorded witness only. Raw overlap + sampled ball-offset stock for local re-routing. Do not subtract these meshes from structural wrists, and do not move a tyre to satisfy the gauge."))
    print("MATERIAL TO RE-ROUTE at 0.150 raw, lower bounds",[(n,round(q["intersection_mm3"],4),round(q["necessary_local_stock_at_015_mm3"],4)) for n,q in ans.items()],
          "NEGATIVE CONTROL OK zero-overlap but inadequate .09 gap",fail,flush=True)


if __name__=="__main__":go(Kit(*sys.argv[1:]))
