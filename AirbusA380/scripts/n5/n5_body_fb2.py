"""FALLBACK 2 (conductor 23:5x). rc1 slots + gear-bay fill by BOX region (no cut-tool copy, so no near-coincident walls):
T = (union of per-tool bboxes +0.2 old, nose box clipped at X < 14.0 new) ^ (OML recessed LIP); white += T - rc1 slots,
alloy += (boxes ^ wing root) - recessed OML - rc1 slots; then sockets.  All booleans on the full slots are CGAL-exact
(igl mesh_boolean): Manifold's global re-simplification put 30-650 crossings into untouched tail/nose triangles.
No conditioning pass (rc1 slots are already conditioned); pack with n2_pack_repair + micro-weld as fb.
usage: n5_body_fb2.py RC1 STAGEPRE_FB1 OUT"""
import sys,json,time,resource
from pathlib import Path
import numpy as np,manifold3d as md
import igl.copyleft.cgal as cg
sys.path.insert(0,str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from c2_geometry import ref,read,write,array_mesh,save_mesh,solid
import c3_detail as D
K=1.45460;LIP=float(__import__("os").environ.get("N5_LIP",".005"));NOSE_AFT_X0=14.0
R=Path(__file__).resolve().parents[3]
def log(*a):print(time.strftime("%H:%M:%S"),f"[maxrss {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**30:.2f} GB]",*a,flush=True)
def box(lo,hi):return md.Manifold.cube(tuple(np.subtract(hi,lo))).translate(tuple(lo))
def arr(m):a=m.to_mesh64();return np.asarray(a.vert_properties)[:,:3].astype(float),np.asarray(a.tri_verts).astype("i8")
def npz(p):z=np.load(p);return z["v"].astype(float),z["f"].astype("i8")
def B(a,b,op):
    v,f,_=cg.mesh_boolean(a[0],a[1],b[0],b[1],op);return np.asarray(v,float),np.asarray(f,"i8")
def vol(m):
    v,f=m;t=v[f];return float(np.einsum("ij,ij->i",t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
def cross(m):
    v,f=m;r=cg.remesh_self_intersections(v,f,detect_only=True,cutoff=100000)[2];return len(r)
def main(rc1,pre,out):
    rc1=Path(rc1);pre=Path(pre);out=Path(out);out.mkdir(parents=True,exist_ok=False);(out/"parts").mkdir()
    g=read(rc1/"one-piece.json");rep=dict(src=ref(rc1/"one-piece.json"),K=K,method="box fill, CGAL exact")
    S={k:npz(r["native64"][0]) for k,r in g["slots"].items()}
    s=array_mesh(R/"fair-08n/uncut-detailed-support.npz")
    tools=[]
    for p,_,fl in g["gear_cuts"]["cuts"]:
        m=array_mesh(p);tools.append((p,m))
        if fl=="mirror":tools.append((p+"#M",m.mirror((0,1,0))))
    tools.append(("die",array_mesh(R/"fair-08n/gear-cut.npz")))
    bx=[];rep["boxes_old"]={}
    for p,m in tools:
        b=np.array(m.bounding_box());lo=b[:3]-.2;hi=b[3:]+.2
        bb=box(lo,hi)
        if "n2-bay" in p:bb=bb-box((NOSE_AFT_X0/K,-10,-5),(40,10,15.90/K))   # aft nose bay (below the new roof) stays open
        bx.append(bb);rep["boxes_old"][Path(p).name]=[lo.tolist(),hi.tolist()]
    Bx=md.Manifold.batch_boolean(bx,md.OpType.Add)
    b=np.array(Bx.bounding_box());sl=s^box(b[:3]-.5,b[3:]+.5);sC=sl
    for d in np.r_[np.eye(3),-np.eye(3)]*LIP:sC=sC^sl.translate(tuple(d))
    L=read(R/"inputs.json");f=read(ref(*L["frozen"])[0])
    wings=md.Manifold.batch_boolean([solid(Path(ref(*f["world"][k])[0])) for k in ("122-Wing_R.stl","121-Wing_L.stl")],md.OpType.Add)
    root=wings^box((-1,-12,-5),(250,12,40))
    # cavities that must stay open inside the boxes: stand socket, spar sockets (kit-11 tools)
    scut,_=D.standcut(f)
    sp=md.Manifold.batch_boolean([D.socket(*r) for r in [(68,10.38,2.25,.78,15.8,.52),(78,10.38,1.9,.68,15.8,.38),(172.75,21.66,1.35,.39,7.8,.23)]],md.OpType.Add)
    rep["stand_in_C_old"]=(scut^array_mesh(pre/"C.npz")).volume();Bx=Bx-scut   # the stand socket stays open (exact kit-11 tool)
    T=Bx^sC;TA=(Bx^root)-sC
    rep["T_old"]=dict(white_tool=T.volume(),alloy_tool=TA.volume(),stand_in_box=(Bx^scut).volume(),spar_in_box=(Bx^sp).volume())
    log("tools",rep["T_old"])
    if rep["T_old"]["stand_in_box"]>1e-6 or rep["T_old"]["spar_in_box"]>1e-6:raise ValueError("box reaches stand/spar socket")
    M={k:md.Manifold(md.Mesh64(v,f.astype("u8"))) for k,(v,f) in S.items()}
    Uo=md.Manifold.batch_boolean([M["2"],M["3"],M["4"]],md.OpType.Add)
    W=(M["1"]+T)-Uo;A=(M["3"]+TA)-md.Manifold.batch_boolean([W,M["2"],M["4"]],md.OpType.Add)
    rep["fill"]=dict(white_mm3_new=(W.volume()-M["1"].volume())*K**3,alloy_mm3_new=(A.volume()-M["3"].volume())*K**3);log("fill",rep["fill"])
    SK=array_mesh(pre/"SK.npz");keep=array_mesh(pre/"keep.npz");C=array_mesh(pre/"C.npz")
    W=W-SK;A=A-SK;G=M["2"];Rd=M["4"]
    if __import__("os").environ.get("N5_LEDGE"):
        # N5 G12 fix (conductor 00:5x, one geometry fix): rc1 kit-11 nose-well rib remnants hang inside the open aft
        # nose bay (|Y| 1.30-2.64, X 14.0-17.9, Z 11.5-13.4 new) and print as isolated 0.15 mm2 loops; clear them.
        # Box face X = NOSE_AFT_X0/K is the same plane as the bay forward wall cut (no new sliver at the wall).
        LB=box((NOSE_AFT_X0/K,1.20/K,11.20/K),(18.30/K,2.80/K,13.80/K));LB=LB+LB.mirror((0,1,0))
        rep["ledge_clear_mm3_new"]={k:(m^LB).volume()*K**3 for k,m in (("W",W),("G",G),("A",A),("R",Rd))}
        W=W-LB;G=G-LB;A=A-LB;Rd=Rd-LB;log("ledge clear",rep["ledge_clear_mm3_new"])
    Unew=md.Manifold.batch_boolean([W,G,A,Rd],md.OpType.Add)
    void=((C^sC)-keep)-Unew-SK
    rep["G10_cad"]=dict(void_mm3_new=void.volume()*K**3,recess_depth_new=LIP*K,stand_socket_open_mm3_new=(scut^Unew).volume()*K**3)
    log("G10 cad",rep["G10_cad"])
    import n5_body_fb as F
    F.finish(out,g,rep,W,G,A,Rd,C,keep,SK,md.Manifold(),md.Manifold(),s)
if __name__=="__main__":main(*sys.argv[1:4])
