"""Second §18.13i physical trial. Outboard shoe; terminal faces open to approach.
Rebuild: python -B wb6_index_outboard.py NEW_DIR neutral|low|wide
The entry and along-stroke jaw clearances are measured, not commanded angles.
"""
import sys
from wb6_index import *
from shapely.geometry import MultiPoint

CEN=polar(2.42,59.)
S2=polar(1.,67.); V2=np.cross(-Y,S2)
U=polar(1.,109.5); K=np.cross(-Y,U)
DEP=.49; DIRECT=.28
YO,YI=5.04,3.98

def points():
    return np.array([CEN+U*s+sg*K*(.39-DIRECT*s)
                     for s,sg in ((-DEP,-1),(DEP,-1),(DEP,1),(-DEP,1))])

def shoe(rev=2):
    q=castpoly(points(),YI,YO if rev==2 else 6.24)
    # Travel outboard behind the journal, then rise on the OUTSIDE of the
    # original cap. Contact walls occupy the outside lane, not the spoke.
    spine=web([(J+[1.64,1.87,-.81],[.80,.64,.65]),
               (J+[1.90 if rev==2 else (2.26 if rev==3 else 2.45),3.78 if rev<4 else 4.07,-.40],[.70,.57,.67]),
               *([] if rev==2 else [(J+[2.09,4.0,.38],[.63,.65,.64])]),
               (J+CEN+3.89*Y,[.55,.65,.62])])
    return q+spine

def planar(d,lo,hi):
    pts=points()
    Q=np.array([xyz(pts,rot([0,0,0],-Y,v))+d for v in np.linspace(lo,hi,max(2,math.ceil((hi-lo)/2)+1))])
    return MultiPoint(np.stack((Q@S2,Q@V2),axis=-1).reshape(-1,2)).convex_hull

def end(h,sg,q,off=0.,wide=False):
    # Two opposed tapered facets seat at DIFFERENT angular take-up endpoints.
    # The taper opens toward the actual final approach direction, rather than
    # letting an end cap pass through the running shoe in the last eighth.
    r=points()
    flank=r[[3,2]] if sg>0 else r[[0,1]]
    n=sg*K+DIRECT*U; n/=np.linalg.norm(n)
    p=np.r_[flank,flank[::-1]+.76*n]
    T=tr(dmove(h,1.))@rot(J,-Y,q)
    return tf(castpoly(p,4.29 if wide else 4.145+off,5.15+off),T),xyz(J+flank.mean(0)+.50*n+(5.10+off)*Y,T)

def build(h,kind,rev=2):
    st=stop(h);f=shoe(rev);t=orig(h,"truck")+f; stock=relief(h,"shared-support")
    off=0. if rev==2 else 1.12
    cs=np.unique(np.r_[np.linspace(0,1,257),.01,.087])
    ds=np.array([dmove(h,c) for c in cs])
    l,hg=PROFILES[kind]
    p=[]
    for c,d in zip(cs,ds):
        x=np.interp(c,[0.,.010,.087,1.],[0.,0.,1.,1.])
        # A smaller tool-path allowance off the end seats removes rocker play
        # at the terminal blend. These are S/NC synthesis numbers ONLY.
        l0,h0=(l,hg) if rev==2 else (l+.26,hg-.26)
        p.append(planar(d,-3.66*(1-x)+l0*x,18.7*(1-x)+h0*x))
    enc=unary_union([a.union(b).convex_hull for a,b in zip(p,p[1:])])
    pos=ds@S2+CEN@S2
    assert min(np.diff(pos))>0.
    start=p[0].bounds[2]+.152
    ss=np.r_[np.arange(start,enc.bounds[2]-.002,.048),enc.bounds[2]-.002]
    stat,rec={},dict(hand=h,kind=kind,positive_side_shoe=True,s_axis=S2,
                      input_deg=INPUT,profile_tool_stations=cs,terminal_flank_taper=DIRECT)
    ribs=[];pts=points()
    for n,sg,ang in (("low",-1,l),("high",1,hg)):
        land,root=end(h,sg,ang,off,rev>=4)
        rings=[]
        for s in ss:
            cut=enc.intersection(LineString([(s,-20),(s,20)]))
            e=cut.bounds[3 if sg>0 else 1]+sg*.0012
            dy=np.interp(s,pos,ds[:,1])
            rings.append([J+s*S2+(e+sg*v)*V2+(y+dy+off)*Y for y,v in
                           [(4.16,0),(5.43,0),(5.43,.78),(4.16,.78)]])
        wall=loft(rings)
        # Exact terminal pocket ONLY in the new guide. Envelope includes the
        # complete shoe at the two end takes, not any wheel or original host.
        pockets=[tf(castpoly(pts,3.85,5.5+off),tr(dmove(h,1.))@rot(J,-Y,v)) for v in np.linspace(l,hg,5)]
        wall-=md.Manifold.batch_hull(pockets)
        stat["seat"+n]=land;stat["index"+n]=wall+land
        goal=vv(stock);goal=goal[np.argmin(np.linalg.norm(goal-root,axis=1))]
        # The cam has a radial rail footprint over the entire stroke; attach
        # it sideways, not by inserting a bridge through the flight pocket.
        w=web([(root,[.52,.68,.52]),(root+.85*Y,[.65,.68,.65]),
               (goal+.40*Y+.42*Z,[.75,.72,.72]),(goal,[.80,.8,.8])])
        if rev==3:
            # Anchor to the native frame near MID-STROKE instead of sending
            # either end web across the other terminal flank. Real rail, real
            # landings and full translating shoe over the entire input *free*
            # stroke are present for fast, conservative routing. This guard
            # never labels an operating state blocked.
            guard=guard_for_web(h,rev)
            targets=vv(stock);trials=[]
            for ring in rings[12:-8:9]:
                toe=(ring[1]+ring[2])*.5-.12*Y
                cand=targets[np.argsort(np.linalg.norm(targets-toe,axis=1))]
                used=set()
                for goal0 in cand:
                    cell=tuple(np.floor(goal0*1.5))
                    if cell in used:continue
                    used.add(cell)
                    for lift in (0.,.78):
                        mid=toe+.55*Y+lift*Z
                        mid2=goal0+.50*Y+lift*Z
                        rib=web([(toe,[.70,.68,.70]),(mid,[.7,.7,.7]),(mid2,[.68,.7,.68]),(goal0,[.84,.84,.84])])
                        gb=common(stock,rib);rb=common(wall,rib)
                        if rb<.035 or gb<.065:continue
                        gap=distance(rib,guard,.35);cost=np.linalg.norm(goal0-toe)+.35*lift
                        trials.append(((gap<.16,-min(gap,.18),cost),rib,toe,goal0,gap))
                    if len(used)>=3:break
            if not trials:raise ValueError((h,n,"no anchored mid-rail"))
            _,w,root,goal,gap=min(trials,key=lambda v:v[0]); rec[n+"_routing"]=[len(trials),gap]
        if rev==4:
            # The nearest shelf lies THROUGH the shoe. Return ABOVE the whole
            # lifted truck instead. Screen finite routes against actual stock;
            # never Boolean away the exterior or an obstruction to make a web.
            guard=guard_for_web(h,rev)
            targets=vv(stock);top=targets[targets[:,2]>bounds(guard)[1,2]+1.0]
            use={}
            for dest in top[np.argsort(np.linalg.norm(top-root,axis=1))]:
                use.setdefault(tuple(np.floor(dest)),dest)
            cand=[]
            for toe in [root,*[(r[1]+r[2])/2 for r in rings[-40::5]]]:
                for goal0 in list(use.values())[:12]:
                    for yout in (.8,1.8):
                        outside=toe+yout*Y
                        elbow=outside.copy();elbow[2]=max(goal0[2]+.35,bounds(guard)[1,2]+1.15)
                        rib=web([(toe,[.62,.65,.62]),(outside,[.65,.68,.65]),(elbow,[.7,.7,.7]),
                                 (goal0+.28*Z,[.75,.72,.72]),(goal0,[.84,.84,.84])])
                        gb=common(stock,rib); rb=common(stat["index"+n],rib)
                        if rb<.035 or gb<.065:continue
                        gap=distance(rib,guard,.38);cost=vol(rib-stock)
                        cand.append(((gap<.16,-min(gap,.18),cost),rib,toe,goal0,gap))
            if not cand:raise ValueError((h,n,"no elevated web purchase"))
            _,w,root,goal,gap=min(cand,key=lambda z:z[0]);rec[n+"_routing"]=[len(cand),gap]
        ribs.append(w)
        rec[n]=dict(weld_ends=[root,goal],rail_end_bond_mm3=common(wall,land),
                    web_land_bond_mm3=common(w,land),web_frame_bond_mm3=common(w,stock))
    jaws=stat["indexlow"]+stat["indexhigh"]
    return st|stat|dict(truck=t,runner=f,indexweb=union(ribs),support=union([stock,jaws,*ribs])),rec

@lru_cache(None)
def guard_for_web(h,rev):
    m=shoe(rev); held=md.Manifold.batch_hull([tf(m,rot(J,-Y,q)) for q in np.arange(-3.6,19.5,2.)])
    cells=[held.translate(dmove(h,c)) for c in np.linspace(0,1,25)]
    return union(hull(a,b) for a,b in zip(cells,cells[1:]))

def build3(h,kind):return build(h,kind,3)
def build4(h,kind):return build(h,kind,4)

if __name__=="__main__":
    issue(Path(sys.argv[1]),sys.argv[2],build4 if "--roof-web" in sys.argv else build3 if "--mid-web" in sys.argv else build)
