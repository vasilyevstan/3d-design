"""Re-register the *issued*, colour-specific cap faces, native masks and socket.

python c2_interfaces.py BUILD NEW_DIR. The nominal recast rays alone do not
prove that a coincident coloured cap exists in a printed half. This check is
separate from deposited colour, flight mechanism and stand-fit claims.
"""
import sys
from pathlib import Path
import numpy as np
import shapely as sh
from scipy.spatial.transform import Rotation
from trimesh.triangles import closest_point
from c2_exposure import Mesh
from c2_geometry import ISSUE, read, ref, solid, write
from r1012_issued import stl
from r10_audit import section


class Caps:
    def __init__(self,t):
        norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);lens=np.linalg.norm(norm,axis=1)
        i=np.flatnonzero(lens>1e-14)
        self.t=t[i];self.n=norm[i]/lens[i,None];self.i=i;self.mesh=Mesh(self.t,"cap")
        lo=self.t.min(1);hi=self.t.max(1);self.tree=sh.STRtree(sh.box(lo[:,0],lo[:,2],hi[:,0],hi[:,2]))

    def probe(self,p,n):
        r=.0050001
        ids=self.tree.query(sh.box(p[0]-r,p[2]-r,p[0]+r,p[2]+r))
        if len(ids):
            use=self.t[ids];a=use[:,:,1].min(1);b=use[:,:,1].max(1);ids=ids[(a<=p[1]+r)&(b>=p[1]-r)]
        if len(ids):
            foot=closest_point(self.t[ids],np.repeat(p[None,:],len(ids),axis=0))
            d=np.linalg.norm(p-foot,axis=1);ok=d<=.005
            if ok.any():
                # Ties at a cap/wall corner are expected; BOTH tests must
                # hold on a single triangle in the specific physical slot.
                dots=self.n[ids[ok]]@n;j=np.flatnonzero(ok)[int(dots.argmax())];i=ids[j]
                angle=np.degrees(np.arctan2(np.linalg.norm(np.cross(self.n[i],n)),self.n[i]@n))
                return float(d[j]),float(angle),int(i)
        d,i,_=self.mesh.points([p]);j=i[0];nn=self.n[j]
        return float(d[0]),float(np.degrees(np.arctan2(np.linalg.norm(np.cross(nn,n)),nn@n))),int(j)


def main(D,out):
    out.mkdir(exist_ok=False);C=D/"C1";f=read(D/"trials1/frozen.json");reg=read(C/"registration.json");l=read(C/"airframe/layout.json")["groups"]
    before={n:ref(*v) for n,v in f["bed"].items()};after={n:ref(C/"airframe"/n,v[1]) for n,v in before.items()}
    dat=np.load(C/"recast-loops.npz");v=dat["xyz_normal"];offs=dat["offsets"];groups={};worst={};controls={};inboard={}
    surfaces={}
    for tag,sg in [("L",-1),("R",1)]:
        fn="Fuselage-"+tag;off=l[fn]["offset"];M=np.array([[1,0,0],[0,0,-sg],[0,sg,0]])
        for sl in (1,2):surfaces[sg,sl]=Caps((stl(Path(after[fn+f"-{sl}.stl"][0]))-off)@M)
        n=read(f["windows_doors"][0])["pylons"]["In"+tag]["y"]
        pick=lambda term:solid(Path(next(p[0] for k,p in f["world"].items() if term in k)))
        w=section(pick("Wing_"+tag+".stl"),1,n);p=section(pick("fan_cowl_In"+tag+".stl"),1,n)
        gap=w[:,2].min()-p[:,2].max();inboard[tag]=dict(FS_Y=n,model_projected_gap=gap,p34=.74,residual=gap-.74)
    for j,(sign,label,count,ideal) in enumerate(reg["boundary_loops"]):
        sl=2 if label in ("U","M") or label.startswith("MERIDIAN") else 1
        family="windows" if label in ("U","M") else "titles" if "/" in label else "door outlines"
        m=surfaces[sign,sl];vv=v[offs[j]:offs[j+1]];rr=[]
        for i,row in enumerate(vv):
            p,n=row[:3],row[3:];d,angle,ind=m.probe(p,n);ok=d<=.005 and angle<=2.
            gr=groups.setdefault(family,dict(n=0,both_pass=0,outside_distance=0,outside_normal=0))
            gr["n"]+=1;gr["both_pass"]+=int(ok);gr["outside_distance"]+=int(d>.005);gr["outside_normal"]+=int(angle>2)
            for crit,value in [("position_mm",d),("normal_deg",angle)]:
                k=f"{family}/{crit}"
                if k not in worst or value>worst[k]["value"]:
                    worst[k]=dict(value=value,position_mm=d,normal_deg=angle,sign=sign,label=label,point=i,FS=p,source_face=int(m.i[ind]))
            if ok and not controls and np.linalg.norm(n)>.99 and d<1e-5 and angle<.025:
                # Rotate an ACTUAL supporting patch about its witness,
                # and translate its stock along its own cap normal.
                tri=m.t[ind:ind+1];axis=np.cross(n,np.eye(3)[np.argmin(abs(n))]);axis/=np.linalg.norm(axis)
                A=Rotation.from_rotvec(np.deg2rad(6.)*axis).as_matrix()
                moved=Caps(tri+n*.020).probe(p,n);tilted=Caps((tri-p)@A.T+p).probe(p,n)
                if moved[0]<=.005 or tilted[1]<=2:raise ValueError("inert D8 cap controls")
                controls.update(real_face=int(m.i[ind]),location=p,translated_020=moved,tilted_6deg=tilted)
    if not controls:raise ValueError("no independent D8 control")
    # The print substrate in this candidate IS byte-identical to the
    # signed predecessor. Its actual nominal cuts are unmodified; no cut
    # engineering host is substituted for somebody's decorative skin.
    frozen={k:ref(*p) for k,p in f["registered_parts"].items()}
    full=read(f["installation"][0]);assert set(frozen)==set(full)
    for name,q in full.items():
        if q["STL_sha256"]!=frozen[name][1]:raise ValueError(("stale registered fixture",name))
    outdata=dict(finished_candidate=reg["A"],native_inputs=before,native_outputs=after,
        registered_parts=frozen,stand_seat=ref(*f["stand_seat"]),frozen_masks=f["masks"],
        independent_actual_loop_results=groups,worst=worst,D8_controls=controls,inboard_pylon_residual_F3=inboard,
        unclipped_fixed_RMS=reg["rms_px"],literal_W7=bool(reg["rms_px"]<=1.869278),
        literal_over_px=reg["rms_px"]-1.869278,photo_refit=False,
        qualification="Invariance of the protected cut stock, not a passed working bay, release, seated-stand or landing-gear clearance.")
    write(out/"interfaces.json",outdata)
    print("C NATIVE loops, joint .005 mm / 2 degrees",groups,flush=True)
    print("NEGATIVE CONTROL OK actual translated/tilted source cap",controls,"registered fixture/cutter hashes",len(frozen),flush=True)


if __name__=="__main__":main(*(Path(p).resolve() for p in sys.argv[1:]))
