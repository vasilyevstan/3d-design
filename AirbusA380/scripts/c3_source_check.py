"""C1 before detail: immutable visible traces, pitch, curvature, inflections.
Produce a separate uncut comparator even for independently held fit spans."""
import hashlib,sys
from pathlib import Path
import numpy as np
from c3_oml import Surface,load,dump,indexed,width
from scipy.signal import find_peaks

def href(p):
    p=Path(p).resolve()
    with p.open("rb") as h:return [str(p),hashlib.file_digest(h,"sha256").hexdigest()]
def peak(x,a):i=np.argmax(abs(a));return [float(x[i]),float(a[i])]
def pitches(x,v,h):
    return np.rad2deg(np.arctan2(np.interp(x+h,x,v)-np.interp(x-h,x,v),2*h))
def metrics(x,y,ac):
    p,pa=[pitches(x,v,.25) for v in (y,ac)];m=(x>=x[0]+.5)&(x<=x[-1]-.5)
    curvature=lambda z:np.gradient(np.deg2rad(z),x)*np.cos(np.deg2rad(z))
    k,ka=curvature(p),curvature(pa)
    n=lambda v:int(sum(len(find_peaks(s*v[m],prominence=.5)[0]) for s in (-1,1)))
    return dict(pos=peak(x,y-ac),slope=peak(x[m],(p-pa)[m]),inflections=[n(p),n(pa)],
        contrary_curvatures=int(np.sum(m&(abs(ka)>.01)&(k*ka<0))),positions=len(x))

def main(o,sn):
    O=o/sn;L=load(o/"inputs.json");f=load(L["frozen"][0]);surface=Surface
    if "correction" in load(O/"spline.json"):
        from c3_refine import Surface as surface
    if "span" in load(O/"spline.json"):
        from c3_span import Surface as surface
    if "fixed_grid" in load(O/"spline.json"):
        from c3_skin_grid import Surface as surface
    if "h2_source" in load(O/"spline.json"):
        from c3_h2_source import Surface as surface
    s=surface(O/"spline.json");d=np.load(o/"c3/traces.npz")
    fp=Path(L["files"])/"A380-c3";src={str(p.name):href(p) for p in (O/"spline.json",Path(__file__).with_name("c3_fairing.py"),
        Path(__file__).with_name("c3_oml.py"),fp/"dihedral.md",o/"c3/masks.json",o/"c3/traces.npz")}
    if "correction" in s.p:src["c3_refine.py"]=href(Path(__file__).with_name("c3_refine.py"))
    if "span" in s.p:src["c3_span.py"]=href(Path(__file__).with_name("c3_span.py"))
    if "fixed_grid" in s.p:src["c3_skin_grid.py"]=href(Path(__file__).with_name("c3_skin_grid.py"))
    if "h2_source" in s.p:
        src["c3_h2_source.py"]=href(Path(__file__).with_name("c3_h2_source.py"))
        src["correction.md"]=href(fp/"correction.md")
    dump(O/"qualified-inputs.json",src)
    zones={"crown":[(1,9),(9,44),(44,137),(137,146.6)],"keel":[(1,44),(44,62),(105,137),(137,185)],
           "plan":[(1,44),(44,51),(137,160)]}
    out={};rd=4.74*200/72.73
    for k,ranges in zones.items():
        out[k]=[]
        for a,b in ranges:
            x=np.arange(a,b+.001,.025);t,l,w=s.params(x)
            i=("crown","keel","plan").index(k);v=(t,s.sample(x,np.pi)[:,2],w)[i]
            r=np.interp(x,d["x"],[d["t"],d["b"],d["plan"].mean(1)][i])
            out[k].append(dict(X=[a,b],**metrics(x,v,r)))
    x=np.arange(12,44.001,.025);z=np.interp(x,d["x"],d["t"]);cos=.04*np.cos(2*np.pi*x/3)
    arc={}
    for R in (5,10,15,20):
        x0=np.arange(-R*.5,R*.5,.025);za=np.sqrt(R**2-x0*x0);arc[str(R)]=metrics(x0,za,za)
    h=.00001
    def cur(fn,x):return ((fn(x+h)-2*fn(x)+fn(x-h))/h**2)/(1+((fn(x+h)-fn(x-h))/(2*h))**2)**1.5
    fn=lambda u:np.where(u>=.15,(1-abs(u)**2.09)**(1/2.09),np.sqrt(1-u*u))
    # C1-only tangent/height matched curvature jump, not the artificial
    # discontinuity of naked ordinates across different formulae.
    jump=lambda g:abs(cur(g,.15-2*h)/cur(g,.15+2*h)-1)
    c=dict(cosine=metrics(x,z+cos,z),opposed=metrics(x,z+cos,z-cos),
           B3_control=s.p["B3"],blend_curvature_jump=jump(width),unblended_jump=jump(fn),
           positive_arcs=arc,trace_to_self=metrics(x,z,z),X164_pinch_mm=-.33)
    assert c["cosine"]["slope"][1]**2>.25**2 and c["opposed"]["slope"][1]**2>.25**2 and max(abs(v["pos"][1]) for v in arc.values())==0
    x,a,R=s.rings();v,faces=indexed(R);tr=v[faces];area2=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1)
    alt=area2/np.maximum(np.max(np.linalg.norm(tr-np.roll(tr,1,axis=1),axis=2),axis=1),1e-12)
    mid=s.sample((x[:-1]+np.diff(x)/2)[:,None],a[None,:]);az=s.sample(x[:,None],(a+np.diff(np.r_[a,2*np.pi])/2)[None,:])
    # Surface sagitta is orthogonal to the chord; tangential irregularity
    # of the polar parameter isn't a physical error.
    def sag(P,A,B):
        e=B-A;ll=np.maximum((e*e).sum(-1),1e-30);f=np.clip(((P-A)*e).sum(-1)/ll,0,1)
        return np.linalg.norm(P-A-f[...,None]*e,axis=-1)
    axial=sag(mid,R[:-1],R[1:]);circ=sag(az,R,np.roll(R,-1,axis=1))
    pre=dict(source=src,zones=out,controls=c,barrel_max_width_error=float(abs(s.params(np.linspace(44,137,932))[-1]-9.817).max()),
        BF1=float(s.sample(93,np.pi)[2]),fairing_max_width_X106=float(np.ptp(s.sample(106,np.linspace(0,np.pi*2,4097))[:,1])),
        max_sagitta_mm=[float(axial.max()),float(circ.max())],minimum_altitude=float(alt.min()),thin_count=int(sum(alt<.02)),
        ring_count=len(x),triangles=len(faces),source_pitch_frame=0.,visibility=load(o/"c3/masks.json")["taper_width_unobserved"],
        section_decided_before_detail=s.p["B3"],held_ground_datum_vs_RD1_X30_22=-.237216)
    dump(O/"C1.json",pre)
    with (O/"featureless.npz").open("xb") as h0:np.savez_compressed(h0,v=v,f=faces,x=x,a=a)
    w=load(f["windows_doors"][0]);dump(O/"body-interface.json",dict(yz=w["pane1_yz"],plane=w["pane1_plane"],stations=np.c_[x,*[p-rd if i<2 else p for i,p in enumerate(s.params(x))]]))
    print("C1",sn,{k:[(round(q['pos'][1],4),round(q['slope'][1],3)) for q in rows] for k,rows in out.items()},flush=True)
    print("C2 FEATURELESS",len(faces),pre["max_sagitta_mm"],"altitude",alt.min(),"BF1/W106",pre["BF1"],pre["fairing_max_width_X106"],flush=True)
    print("NEGATIVE CONTROL OK cosine/opposed",c["cosine"]["slope"],c["opposed"]["slope"],"vs .25; B3 ellipse/n2.6",s.p["B3"]["controls_n2"],s.p["B3"]["controls_n26"],flush=True)
if __name__=="__main__":main(Path(sys.argv[1]).resolve(),sys.argv[2])
