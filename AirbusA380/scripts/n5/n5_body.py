"""N5 body P1 (ruling N5 sections D, E, G): close the kit-11 gear bays (fill white inside the OML, alloy in the wing-root
fairing), keep the aft nose bay open with a flat roof, cut the BLG and NLG sockets with lands, re-tune the 238 windows and
16 door grooves in absolute mm, then scale x K = 1.45460 to 1:250. Geometry work in the kit-11 (old) frame; socket and
re-tune numbers are ruled in new mm and divided by K.
usage: n5_body.py SRC_ONE_PIECE_DIR OUT_DIR"""
import sys,math,time,json
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import numpy as np, manifold3d as md
import c3_detail as D
from c2_geometry import ref,read,write,array_mesh,save_mesh,solid
from c2r_crown import stored

K=1.45460
LIP=.005   # old mm: fill cap recessed below the OML (0.007 new), see main()
R=Path(__file__).resolve().parents[3]
U_=lambda L:md.Manifold.batch_boolean(list(L),md.OpType.Add)
def box(lo,hi):return D.box(np.array(lo,float),np.array(hi,float))
def log(*a):
    import resource
    print(time.strftime("%H:%M:%S"),"[maxrss %.2f GB]"%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**30),*a,flush=True)


def labels(m):
    """face-connected components of a manifold from its arrays (no Manifold.decompose / per-component copies):
    returns v, f, face label, signed volume per label"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    v,f=D.arr(m);f=np.asarray(f,np.int64);n=len(v)
    e=np.r_[f[:,0],f[:,1]];e2=np.r_[f[:,1],f[:,2]]
    nc,lab=connected_components(coo_matrix((np.ones(len(e),np.int8),(e,e2)),shape=(n,n)),directed=False)
    fl=lab[f[:,0]];t=v[f]
    vol=np.bincount(fl,np.einsum("ij,ij->i",t[:,0],np.cross(t[:,1],t[:,2]))/6,minlength=nc)
    return v,f,fl,vol


def subset(v,f,fl,keep):
    """Manifold of the faces whose label is in `keep` (boolean per label)"""
    ff=f[keep[fl]]
    if not len(ff):return md.Manifold()
    u,inv=np.unique(ff,return_inverse=True)
    return md.Manifold(md.Mesh64(np.ascontiguousarray(v[u],dtype="d"),inv.reshape(-1,3).astype("u8")))

# ---- ruled numbers (new mm) ----
WIN_NEW=(1.10,1.52)            # G cabin windows
GROOVE_NEW=(0.40,0.25)         # G door grooves width x depth
TENON=(1.60,2.20,3.50);SOCK_CL=0.10;CHAMF=0.40;TIP_CL=0.10
COLLAR_R=1.40                  # leg upper collar (shoulder) radius; counterbore r = 1.40 + 0.10
BLG=(147.90,10.528)
NLG_AXLE=(19.88,2.54);NLG_RAKE=1.8;NOSE_AFT_X0=14.0;NOSE_ROOF=15.90

def socket_prism(z0,depth,sg,raked=0.0,xc=0.0,yc=0.0):
    """Tenon + SOCK_CL per side, 0.40x45 chamfer at the inboard-forward edge (min X, inboard = toward Y=0).
    Local XY then rotated about Y by `raked` deg about (xc, z0)."""
    hx=TENON[0]/2+SOCK_CL;hy=TENON[1]/2+SOCK_CL;c=CHAMF+SOCK_CL*(2-math.sqrt(2))
    # inboard side = -sg*Y direction (toward centreline)
    yi=-sg*hy;yo=sg*hy
    pts=[(-hx,yi+sg*c),(-hx+c,yi),(hx,yi),(hx,yo),(-hx,yo)]
    if sg<0:pts=pts[::-1]
    cs=md.CrossSection([pts])
    if cs.area()<=0:cs=md.CrossSection([pts[::-1]])
    m=cs.extrude(depth+TIP_CL).translate((0,0,z0))
    if raked:m=m.translate((0,0,-z0)).rotate((0,raked,0)).translate((0,0,z0))
    return m.translate((xc,yc,0))

def door_n5(T,g,width,depth):
    """c3_detail.door with the inner polyline pulled toward the outer to `width` and the floor at `depth` (old mm)."""
    P,Q=[np.asarray(g[k],float) for k in ("outer","inner")];d=Q-P;L=np.linalg.norm(d,axis=1,keepdims=True)
    Q=P+d/np.maximum(L,1e-9)*width
    h=dict(g);h["outer"]=P.tolist();h["inner"]=Q.tolist()
    sg=g["side"];ps=[[],[]]
    for i in range(len(P)):
        n=max(1,int(np.ceil(max(np.linalg.norm(A[i]-A[(i+1)%len(A)]) for A in [P,Q])/.12)))
        for rows,A in zip(ps,(P,Q)):rows.extend(np.linspace(A[i],A[(i+1)%len(A)],n,endpoint=False))
    stock=[]
    for J,dd in ((0,.45),(0,-depth),(1,-depth),(1,.45)):
        p,nn=D.side(T,np.array(ps[J]),sg);p[:,1]+=sg*dd/abs(nn[:,1]);stock.append(p)
    return D.tube(stock),float(np.median(L))

def oml_zmin(s,x,y,r,n=24):
    """lowest OML Z under a disk of radius r (old frame) by vertical probes."""
    zs=[]
    for a in np.linspace(0,2*math.pi,n,endpoint=False).tolist()+[None]:
        px,py=(x,y) if a is None else (x+r*math.cos(a),y+r*math.sin(a))
        b=(s^box((px-.005,py-.005,-1),(px+.005,py+.005,40))).bounding_box();zs.append(b[2])
    return min(zs),max(zs)

def main(src,out):
    src=Path(src);out=Path(out);out.mkdir(parents=True,exist_ok=False);(out/"parts").mkdir()
    g=read(src/"one-piece.json");rep=dict(src=ref(src/"one-piece.json"),K=K)
    S={k:array_mesh(r["native64"][0]) for k,r in g["slots"].items()}
    for k,m in S.items():
        if m.status()!=md.Error.NoError:raise ValueError(("slot",k,m.status()))
    vol0={k:m.volume() for k,m in S.items()};log("slots",vol0)
    s=array_mesh(R/"fair-08n/uncut-detailed-support.npz")
    cuts=[];nose=None
    for p,_,fl in g["gear_cuts"]["cuts"]:
        m=array_mesh(p)
        if "n2-bay-cutter" in p:nose=m;continue
        cuts.append(m)
        if fl=="mirror":cuts.append(m.mirror((0,1,0)))
    die=array_mesh(R/"fair-08n/gear-cut.npz")
    # aft nose bay stays open: X >= 14.0 new, flat roof at Z 15.90 new
    keep=nose^box((NOSE_AFT_X0/K,-10,-5),(40,10,NOSE_ROOF/K))
    C=U_(cuts+[die,nose-keep])
    Uall=U_(S.values())
    # Fills are capped by the OML pulled in LIP (intersection of s shifted +-LIP on each axis, cropped to the tool):
    # rc1's skin is the conditioned s (vertices moved <= 1.6 um), so a cap exactly on s leaves near-coincident sheets
    # whose boolean needles flip on float32 packing (b5: 16434 faces). Recess 0.005 old = 0.007 new mm (invisible).
    # (b6 tried an outward lip: it lays a 7 um sheet over all intact skin inside the cut die; rejected.)
    def s_out(tool):
        b=np.array(tool.bounding_box());sl=s^box(b[:3]-.5,b[3:]+.5);r=sl
        for d in np.r_[np.eye(3),-np.eye(3)]*LIP:r=r^sl.translate(tuple(d))
        return r
    def grow(m):   # dilate a tool by LIP (union of 6 shifted copies): its refill then reaches past rc1's conditioned walls
        return U_([m]+[m.translate(tuple(d)) for d in np.r_[np.eye(3),-np.eye(3)]*LIP])
    sC=s_out(C);Cg=grow(C)
    fillW=(Cg^sC)-Uall-keep
    L=read(R/"inputs.json");f=read(ref(*L["frozen"])[0])
    wings=U_([solid(Path(ref(*f["world"][k])[0])) for k in ("122-Wing_R.stl","121-Wing_L.stl")])
    root=wings^box((-1,-12,-5),(250,12,40))
    fillA=((Cg^root)-sC)-Uall-keep
    rep["fill"]=dict(white_mm3_old=fillW.volume(),alloy_mm3_old=fillA.volume(),white_new=fillW.volume()*K**3,alloy_new=fillA.volume()*K**3)
    log("fill",rep["fill"])
    W=S["1"]+fillW;G=S["2"];A=S["3"]+fillA;Rd=S["4"]
    # ---- windows ----
    w=read(ref(*f["windows_doors"])[0])
    sx=WIN_NEW[0]/K;sz=WIN_NEW[1]/K;old=[];new=[];sizes=[]
    for sign,deck,p in w["windows"]:
        p=np.asarray(p,float);lo,hi=p.min(0),p.max(0);c=(lo+hi)/2;sizes.append(hi-lo)
        q=c+(p-c)*np.array([sx/(hi-lo)[0],sz/(hi-lo)[1]])
        old.append(D.prism([p]));new.append(D.prism([q]))
    ring=U_(old)-U_(new)
    moved=G^ring;G=G-ring;W=W+moved
    sizes=np.array(sizes)
    rep["windows"]=dict(n=len(w["windows"]),old_new_mm=(sizes.mean(0)*K).round(4).tolist(),target_new_mm=WIN_NEW,moved_mm3_old=moved.volume())
    log("windows",rep["windows"])
    # ---- door grooves ----
    T=D.tree(s,"n5 OML")
    Dold=array_mesh(R/"fair-08n/door-tools.npz")
    gfill=((grow(Dold)^s_out(Dold))-Uall)-A;W=W+gfill
    tools=[];wid=[]
    for gd in w["doors"]:
        t,wo=door_n5(T,gd,GROOVE_NEW[0]/K,GROOVE_NEW[1]/K);tools.append(t);wid.append(wo)
    Dnew=U_(tools)
    if (Dnew^G).volume()>1e-6 or (Dnew^Rd).volume()>1e-6:raise ValueError("door tool reaches glass/red")
    W=W-Dnew;A=A-Dnew
    rep["doors"]=dict(n=len(tools),old_width_new_mm=float(np.median(wid)*K),refilled_mm3_old=gfill.volume(),new_tool_in_body_mm3_old=(Dnew^s).volume())
    log("doors",rep["doors"])
    # ---- sockets ----
    sk=[];info={}
    for sg in (-1,1):
        x,y=BLG[0]/K,sg*BLG[1]/K
        zlo,zhi=oml_zmin(s,x,y,(COLLAR_R+.10)/K)
        zs=zlo+0.30/K
        bore=md.Manifold.cylinder(zhi-zlo+0.2/K+ (zs-zlo),(COLLAR_R+.10)/K,(COLLAR_R+.10)/K,96).translate((x,y,zlo-0.2/K))
        bore=bore^box((x-3,y-3,-5),(x+3,y+3,zs))
        sock=socket_prism(0,TENON[2],sg).scale((1/K,1/K,1/K)).translate((x,y,zs))
        sk+= [bore,sock];info["BLG"+("L" if sg<0 else "R")]=dict(X=BLG[0],Y=sg*BLG[1],land_Z_new=zs*K,oml_disk_new=[zlo*K,zhi*K])
    # NLG: strut axis through the axle, top aft by the 1.8 deg rake
    xt=NLG_AXLE[0]+(NOSE_ROOF-NLG_AXLE[1])*math.tan(math.radians(NLG_RAKE))
    nsock=socket_prism(0,TENON[2],1,raked=NLG_RAKE).translate((xt,0,NOSE_ROOF)).scale((1/K,1/K,1/K))
    sk.append(nsock);info["NLG"]=dict(X_top=xt,roof_Z=NOSE_ROOF,rake=NLG_RAKE)
    SK=U_(sk)
    # boss: socket grown 0.60 must lie inside the solid OML and miss stand / spar sockets
    scut,_=D.standcut(f)
    sp=U_([D.socket(*r) for r in [(68,10.38,2.25,.78,15.8,.52),(78,10.38,1.9,.68,15.8,.38),(172.75,21.66,1.35,.39,7.8,.23)]])
    bossvio={};bores={"BLGL":sk[0],"BLGR":sk[2],"NLG":keep}
    for nm,m in (("BLGL",sk[1]),("BLGR",sk[3]),("NLG",nsock)):
        b=m.bounding_box();lo=np.array(b[:3])-.6/K;hi=np.array(b[3:])+.6/K;lo[2]=b[2]
        env=box(lo,hi)-bores[nm]
        bossvio[nm]=dict(outside_oml_mm3=(env-s).volume()*K**3,stand_spar_mm3=(env^(scut+sp)).volume()*K**3,glass_mm3=(env^G).volume()*K**3)
    info["boss"]=bossvio;log("sockets",info)
    W=W-SK;A=A-SK
    if (SK^G).volume()>1e-7 or (SK^Rd).volume()>1e-7:raise ValueError("socket reaches glass/red")
    rep["sockets"]=info
    # ---- G10 CAD: closed bays, no void below OML except sockets and engraving ----
    Unew=U_([W,G,A,Rd])
    void=((C^sC)-keep)-Unew-SK-Dnew
    recess=((C^s)-sC-keep)-Unew-SK-Dnew
    rep["G10_cad"]=dict(void_mm3_new=void.volume()*K**3,recess_below_oml_mm3_new=recess.volume()*K**3,recess_depth_new=LIP*K,open_aft_nose_mm3_new=(keep^s).volume()*K**3)
    # door state: lowest body Z over each closed bay footprint equals the OML
    st={}
    for nm,(x0,x1,y0,y1) in dict(NLG_fwd=(5.0,13.96,-3.0,3.0),BLG=(142.68,163.36,4.72,13.6),WLG_fairing=(123.64,139.44,6.84,17.12)).items():
        for sg in ((1,) if nm=="NLG_fwd" else (-1,1)):
            bb=box((x0/K,min(sg*y0,sg*y1)/K,-5),(x1/K,max(sg*y0,sg*y1)/K,40))
            st[nm+str(sg)]=dict(body_zmin=(Unew^bb).bounding_box()[2]*K,oml_zmin=(s^bb).bounding_box()[2]*K)
    rep["G10_cad"]["states"]=st
    # BR3 flush
    rep["G10_cad"]["BR3_body_zmin"]=min((Unew^box((150/K,min(sg*6.4,sg*8.6)/K,-5),(158/K,max(sg*6.4,sg*8.6)/K,40))).bounding_box()[2]*K for sg in (-1,1))
    rep["G10_cad"]["BR3_oml_zmin"]=min((s^box((150/K,min(sg*6.4,sg*8.6)/K,-5),(158/K,max(sg*6.4,sg*8.6)/K,40))).bounding_box()[2]*K for sg in (-1,1))
    log("G10 cad",rep["G10_cad"])
    (out/"stage-pre").mkdir()
    for nm,m in dict(W=W,G=G,A=A,Rd=Rd,C=C,keep=keep,SK=SK,Dnew=Dnew,ring=ring,s=s).items():save_mesh(out/"stage-pre"/f"{nm}.npz",m)
    write(out/"stage-pre"/"rep.json",dict(rep=rep,src=str(src)));log("stage-pre saved")
    finish(out,g,rep,W,G,A,Rd,C,keep,SK,Dnew,ring,s)


def resume(pre,out):
    """restart after a killed run from its stage-pre checkpoint (same inputs, same code below G10)"""
    pre=Path(pre);out=Path(out);out.mkdir(parents=True,exist_ok=False);(out/"parts").mkdir()
    j=read(pre/"rep.json");rep=j["rep"];rep["resumed_from"]=str(pre);g=read(Path(j["src"])/"one-piece.json")
    M={nm:array_mesh(pre/f"{nm}.npz") for nm in ("W","G","A","Rd","C","keep","SK","Dnew","ring","s")}
    log("resumed",pre);finish(out,g,rep,*[M[k] for k in ("W","G","A","Rd","C","keep","SK","Dnew","ring","s")])


def finish(out,g,rep,W,G,A,Rd,C,keep,SK,Dnew,ring,s):
    # ---- components / islands ----
    # boolean slivers (coplanar old/new boundaries): dark specks < SLIV move into white; then any component of any
    # slot that is not part of the one union body (< SLIV each) is dropped. Counts and volumes are reported.
    SLIV=.005/K**3   # 0.005 mm3 new
    # components from array labelling (bounded memory; b2 was killed at 355 GB in Manifold.decompose + batch unions).
    # Boolean dust (closed shells < 0.005 mm3 new) is removed from each slot's arrays directly - no further booleans,
    # which would cut new coplanar dust (b3: subtracting the dust left 3208 white / 4725 union shells).
    dust={};sl=[]
    for nm,m in zip("1234",(W,G,A,Rd)):
        v,f,fl,vol=labels(m);d=np.abs(vol)<SLIV   # dust shells and dust voids (a void < SLIV cannot hold a kept part)
        dust[nm]=dict(n=int(d.sum()),mm3_new=float(vol[d].sum())*K**3,kept=int(((vol>=SLIV)).sum()),voids_kept=int((vol<=-SLIV).sum()),voids_filled=int(((vol<0)&d).sum()))
        sl.append(subset(v,f,fl,~d) if d.any() else m);del v,f,fl
    W,G,A,Rd=sl;rep["dust_removed"]=dust;log("dust",dust)
    Unew=U_([W,G,A,Rd]);v,f,fl,vol=labels(Unew);pos=vol>0;main_i=int(np.argmax(vol));other=pos.copy();other[main_i]=False
    rep["dropped"]=dict(n=int(other.sum()),mm3_new=float(vol[other].sum())*K**3,max_mm3_new=float(vol[other].max() if other.any() else 0)*K**3)
    del v,f,fl
    log("union floating shells after dust removal",rep["dropped"])
    if other.any() and rep["dropped"]["max_mm3_new"]>=.005:raise ValueError(("floating body after dust removal",rep["dropped"]))
    cnt=lambda m:int((labels(m)[3]>0).sum())
    rep["components"]=dict(white=cnt(W),dark=cnt(G),alloy=cnt(A),red=cnt(Rd),one_body=cnt(Unew))
    log("components",rep["components"])
    (out/"stage-old").mkdir()
    for nm,m in zip("1234",(W,G,A,Rd)):save_mesh(out/"stage-old"/f"slot{nm}.npz",m)
    # ---- scale and pack ----
    # pack at the kit-11 (old) scale on the 2^-16 grid exactly as recolour_cockpit; the slicer scales by K (as p0)
    from n5_condition import condition
    sol,cond=condition([W,G,A,Rd]);rep["conditioning"]={k:v for k,v in cond.items() if k!="contract"};rep["conditioning"]["travel_mm_old"]=cond["contract"]["travel"]
    log("conditioned",rep["conditioning"]);W,G,A,Rd=sol;meshes=[]
    for m in sol:
        v,ff=D.arr(m);meshes.append((v,ff.astype("u8")))
    bad=[];D.shared_float32(meshes,grid=2.**-16,bad=bad);rep["prepack_flip_points"]=len(bad)
    meshes,repair=D.n2_pack_repair(meshes,lambda V:np.ones(len(V),bool),rounds=6,cap=.02);rep["pack_repair"]=repair;log("pack repair",repair)
    packed,rounding=D.shared_float32(meshes,grid=2.**-16)
    from c3_audit import topo
    rows={}
    for i,((v6,ff),p) in enumerate(zip(meshes,packed)):
        k=str(i+1);t=topo(p,ff)
        rows[k]=dict(native64=stored(out/"parts"/f"Fuselage-{k}-fs64.npz",v6,ff),mesh=stored(out/"parts"/f"Fuselage-{k}.npz",p,ff.astype("i4")),
            topology={a:(b if not isinstance(b,np.ndarray) else b.tolist()) for a,b in t.items()},triangles=len(ff),vol_mm3=sol[i].volume()*K**3)
        log("slot",k,{a:t[a] for a in ("open","three","four","duplicates","zero","bowties","crossings")})
        if any(t[a] for a in ("open","three","four","duplicates","zero","bowties","crossings")):raise ValueError(("topology",k))
    for nm,m in (("closed-cut",C),("aft-nose-keep",keep),("sockets",SK),("door-tools-new",Dnew),("ring",ring),("oml",s)):
        save_mesh(out/f"{nm}-old.npz",m)
    o=dict(g);o["slots"]=rows;o["n5"]=rep;o["n5"]["rounding"]=rounding
    o["checks"]=dict(o["checks"]);o["checks"]["bounds_old"]=list(np.array(Unew.bounding_box()));o["n5"]["frame"]="kit-11 scale (old mm); slice at K"
    write(out/"one-piece.json",o);log("N5 BODY DONE",out)

if __name__=="__main__":
    if sys.argv[1]=="resume":resume(sys.argv[2],sys.argv[3])
    else:main(sys.argv[1],sys.argv[2])
