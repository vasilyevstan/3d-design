"""Second folded-guide trial: lift the actual strike and provide axial run-outs.
Do not install the rejected W5 opposed shoe. This file is also the W2 adapter.
"""
import sys, shutil
from functools import lru_cache
from pathlib import Path
import wb5_w_adapter as base
from wb5_w_adapter import o, box, np, md

OUT = base.ROOT/"run5/W2b"
TAG = "raised-flat-two-axial-lands"

class Raised(base.Flank):
    def __init__(self,src):
        super().__init__(src)
        self.tag=TAG
        self.lug_top+=.66
        self.gz=self.lug_top+1.62
        self.gt=self.gz+4.22

    def variant(self):return TAG

    def route(self,h):
        return dict(self.src.route(h),variant=TAG,component_source="run4 rigid route, raised exposed strike")

    @lru_cache(None)
    def local_stock(self):
        f=super().local_stock().copy()
        x,y,z,d=self.x0,self.y,self.lug_top,self.side
        # A hull to the buried foot formerly protruded through its struck face.
        # Only the NEW strike is faced. Do not cut its source fork, eye or strap.
        f["strike"]=f["strike"].trim_by_plane([-1.,0.,0.],-x)
        g=self.gz;G=self.gt;w=self.width;cl=.20
        # Limit the cheek and shoe to two short metered contact stations.
        # The lower toe bears on the fork but does not touch the guide at full
        # withdrawal. The upper arm never needs a rubbing bearing face.
        A=g+.09;B=A+.88;C=G-.99;D=C+.88
        rng=[(g-.04,A),(B,C),(D,G+.07)]
        for n,s in (("cross-rear",-1),("cross-front",1)):
            edge=x if s<0 else x+d
            lo,hi=(edge-cl,edge+.04) if s<0 else (edge-.04,edge+cl)
            for l,h in rng:
                tool=box([lo,y-w/2-.18,l],[hi,y+w/2+.18,h])
                f[n]-=tool;f["cross-guide"]-=tool
        # Remove side lands from the TOE outside the two matching bands,
        # but preserve the front strike below z. Negative and positive flanks
        # both have a true running relief after withdrawal.
        for l,h in ((z+.001,A),(B,C),(D,G+1.5)):
            for lo,hi in ((x-.01,x+cl),(x+d-cl,x+d+.01)):
                f["cross-toe"]-=box([lo,y-w/2-.06,l],[hi,y+w/2+.06,h])
        return f

    @lru_cache(None)
    def slave(self):
        # The run5 relief used only the pad. Enclose the ENTIRE translating
        # fork over the last angular segment; preserve actual shaft stations.
        src=self.src.parts("R")["slave"];Y=self.src.parts("R")["yoke"]
        r=self.r;ang=r["angle"];u=r["axis"];P=r["B2"]
        # Only material near the old witness can reach this web. Clip AFTER
        # constructing each interval sweep, in slave local coords.
        old=self.src.parts("R")["slave"]
        tool1=super().slave()[1]
        end=o.tf(Y,o.rot(P,u,-ang));hit=old^end
        L,H=o.bounds(hit);region=box(L-1.10,H+1.10)
        pts=np.linspace(.94,1.,9);vmax=np.linalg.norm(np.cross(o.vv(Y)-P,u),axis=1).max()
        sag=vmax*(1-np.cos(np.deg2rad(ang*(pts[1]-pts[0]))/2));margin=.15+sag+o.FP
        # Local circumcube padding of mesh position envelopes, never a
        # convex hull joining non-convex wrist to both unrelated branches.
        stages=[]
        for t in (pts[:-1]+pts[1:])*.5:
            m=o.tf(Y,o.rot(P,u,-ang*t))
            pad=margin+vmax*np.deg2rad(ang)*(pts[1]-pts[0])*.5
            local=m^box(L-1.10-pad,H+1.10+pad)
            from itertools import product
            corners=np.array(list(product((-pad,pad),repeat=3)))
            for pc in local.decompose():
                if o.vol(pc)>1e-8:
                    pts0=o.vv(pc)
                    stages.append(md.Manifold.hull_points((pts0[:,None]+corners).reshape(-1,3))^region)
        tool=o.union([tool1,*stages])
        return old-tool,tool

def load(four_run4):return Raised(four_run4)

def main(h,mode):
    import wb5_w_load as wl
    wl.OUT=OUT;wl.load=load;wl.TAG=TAG
    if mode=="check":
        from wb5_w_audit import cut_leaf
        a=load(base.source());m=a.mount(h,1.)
        f=a.features(h);M=o.MIR[h];k=M@a.D@a.fold.G
        rel=cut_leaf(m,a.features(h,1.),k,a.fold,.10)
        old=base.load(base.source())
        oldcut=cut_leaf(old.mount(h,1.),old.features(h,1.),M@old.D@old.fold.G,old.fold,.10)
        hit=o.common(a.parts(h)["yoke"],f["cross-toe"])
        q=a.parts(h);Y=o.tf(q["yoke"],o.frame(a.route(h),1.,"yoke"))
        S=o.tf(q["slave"],o.frame(a.route(h),1.,"slave"))
        print(h,"toe intrusion",hit,"released separation",rel["button_separates_from_key"],"UP",o.witness(Y,S,.5),flush=True)
        assert hit<1.e-7 and rel["button_separates_from_key"] and not oldcut["button_separates_from_key"]
        b=wl.Bench(h);exposed={}
        for tag,l,r in [("fork-toe",b.Y,b.blade),("fork-anvil",b.G,b.Y),("cross-rear",b.blade,b.G),("cross-front",b.blade,b.G)]:
            T=b.tiles[tag][0][2];a0=o.tf(l,np.linalg.inv(T));b0=o.tf(r,np.linalg.inv(T))
            cells=wl.sh.union_all([t[1] for t in b.tiles[tag]])
            areas=[]
            for e in (.000025,.0001,.001):
                real=cells&wl.lk.polys(a0.slice(-e))&wl.lk.polys(b0.slice(e))
                real-=wl.lk.polys(a0.slice(e))|wl.lk.polys(b0.slice(-e))
                areas.append(real.area)
            exposed[tag]=dict(areas=areas,credited=cells.area)
            assert min(areas)>.5 and max(abs(cells.area-v) for v in areas)<.00002,(tag,exposed[tag])
        o.put(OUT/h/"independent.json",dict(exposed=exposed,full_release_cut=rel,rejected_full_release_cut=oldcut,
            toe_common_mm3=hit,up=o.witness(Y,S,.5),rejected_toe_mm3=o.common(old.parts(h)["yoke"],old.features(h)["cross-toe"])))
        print("NEGATIVE CONTROL OK",h,"old guide/short-strike-control and full-release saw",exposed,flush=True)
    if mode=="measure":
        b=wl.Bench(h);o.put(OUT/h/"sections.json",b.build())
    if mode=="qualify":wl.qualify(h)
    if mode=="solve":
        probe=OUT/"first-shoe"/h/"loads.json";probe.parent.mkdir(parents=True,exist_ok=True)
        if not probe.exists():shutil.copyfile(base.OUT/"first-shoe"/h/"loads.json",probe)
        wl.solve(h)

if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    src=Path(__file__).resolve();dest=OUT/"adapter.py"
    if not dest.exists():shutil.copyfile(src,dest)
    if o.sha(src)!=o.sha(dest):raise ValueError("adapter changed after recording W2")
    main(*sys.argv[1:])
