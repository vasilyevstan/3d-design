"""Reopen the F9 wing/body pair without substituting a bare truck for a unit.

Rigid geometry is measured in FS,+|WS|,WL. W archived transforms are signed
FS; B bench owners are in the handed manufacturing chart. Keep these apart.
"""
from pathlib import Path
import numpy as np

from b_local_park import Bench, ROOT, HOST, against, bounds, common, d, move, moving, openhand, outline, prism, read, rot, sha, source_mesh, tf, tr, vol
from wb7_carriage import block


def pinned(f):
    p,s=f
    if sha(p)!=s:raise ValueError(("changed reference",p))
    return read(p)


def ref(p):return [str(p),sha(p)]


class Fixture:
    def __init__(self,root,verified,h):
        self.h=h;self.sources={}
        def enroll(k,path):self.sources[k]=ref(path);return read(path)
        W=enroll("wing",verified/"carriages"/("W"+h)/"stop.json")
        HR=enroll("body_host",verified/("common-"+h)/"installed.json");B=pinned(HR["source"])
        self.sources["body"]=HR["source"];self.H=source_mesh(*HR["host"]);self.N=d.air(h)
        self.src_host=HR["host"]
        self.M=m=np.diag([1.,1 if h=="R" else -1,1.,1.]);wr=lambda f:tf(source_mesh(*f),m)
        self.w={k:wr(v) for k,v in W["parts"].items()}
        self.b={k:wr(v) for k,v in B["parts"].items()}
        self.wj=np.array(W["J_FS"])@m[:3,:3];self.bj=np.array(B["J_FS"])@m[:3,:3]
        self.wlo=-3.44;self.wtop=W["face_deg"];self.btop=B["face_deg"]
        rig=enroll("rig",root/"rig14b"/h/"result.json")
        if W["inputs"][2]!=self.sources["rig"]:raise ValueError("foreign W route")
        self.ws=rig["states"];self.wx={k:wr(rig["assets"][k]) for k in ("drive","slave","mount","wrist-link")}
        self.Wh=wr(pinned(read(root/"socket26"/h/"result.json")["host"])["host_variant"])
        bench=self.bench=Bench(ROOT/"run7/two",h)
        self.run8=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB7-B-internal.jIoGY6/run8")
        self.meter, self.route, self.bo=openhand(self.run8,h)
        base=read(Path(bench.j["closure"][0]).parent/"gauges.json")["two"][h]
        mask=prism(outline(h,"two").buffer(-.188,quad_segs=12))
        self.sheets={k:source_mesh(*base[k+"-sheet"])^mask for k in ("fore","aft")}
        self.sources.update({k:base[k+"-sheet"] for k in self.sheets})
        self.knots=np.array([v["c"] for v in self.ws])
        if len(self.knots)!=50 or self.knots[0]!=0 or self.knots[-1]!=1:raise ValueError("missing W placements")

    def wing(self,i,pitch=0.,air=False):
        """DOWN indexed spine or physically withdrawn arm; no clamped J2."""
        z=self.ws[i];M=self.M
        S=M@np.array(z["shift"])@M;Rt=S@rot(self.wj,[0,-1,0],pitch)
        out={"fork":tf(self.w["fork_air" if air else "fork_table"],S),"mount":self.wx["mount"]}
        for k in ("drive","slave","wrist-link"):
            out[k]=tf(self.wx[k],M@np.array(z["mats"][k])@M)
        for k in ("truck","rotor0","rotor1","retainer"):out[k]=tf(self.w[k],Rt)
        return out

    def body(self,c,pitch=None):
        h=self.h
        pitch=self.bench.centre(c) if pitch is None else pitch;T=tr(move(h,float(c),"two"))
        R=T@rot(self.bj,[0,-1,0],pitch)
        b=moving(h,self.route,self.bo,c);del b["fork"]
        b.update({k:self.bo[k] for k in ("return0","return1")})
        b.update({k:tf(self.b[k],R) for k in ("rotor0","rotor1","rotor2","truck","retainer","keypin")})
        b["fork"]=tf(self.b["fork_air"],T)
        return b

    def door_obstacles(self):
        # Broad crop bounds every proposed door and runner, not just its
        # down state. Split W/B states so an independent crank is not lost.
        roi=block([107,10.5,8.5],[39,31,28])
        def cropped(v):
            bits=[q^roi for q in v.values() if common(q,roi)>1e-10]
            return d.md.Manifold(d.union(bits).to_mesh64())
        self.groups=[[],[]]
        for i,c in enumerate(self.knots):
            # Nominal indexed course plus the two down-airborne positions.
            self.groups[0].append(cropped(self.wing(i)))
            self.groups[1].append(cropped(self.body(float(c))))
        self.fl=self.groups[0][-1]+self.groups[1][-1]
        self.groups[0].append(cropped(self.wing(0,self.wtop,True)))
        self.groups[1].append(cropped(self.body(0.,self.btop)))
        return self.groups
