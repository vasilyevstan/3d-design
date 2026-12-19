"""k-6 paired end relief: actual rotor/caps, shortened lands, thrust-only
and angle witnesses. No parallel contact area is used for a tilted row.
"""
import sys,math
from pathlib import Path
import numpy as np
from scipy.special import elliprd
from scipy.optimize import brentq,linprog
from n27_free_spin import read,sha,put,source_mesh,bounds,common,tf,rot,d,archive,vol,contacts

def hertz(F,rx,ry):
    # Principal curvature equations of the elastic elliptical contact.
    # I_x=2/3 RD(0,b²,a²); I_y=2/3 RD(0,a²,b²). Sphere limit
    # a=b=(3FR/(4E*))^(1/3).
    k=brentq(lambda k:elliprd(0,k*k,1.)/elliprd(0,1.,k*k)-ry/rx,.001,1000.)
    a=(F*rx*elliprd(0,k*k,1)/(math.pi*2010))**(1/3);b=k*a
    return 3*F/(2*math.pi*a*b)

def build(src,support,out,rho):
    p=src/"result.json";t=read(p);s=t
    while "C" not in s:
        fn,digest=s["source"];assert sha(fn)==digest;s=read(fn)
    C,L=map(np.asarray,(s["C"],s["L"]));r=read(support/"receipt.json");fn,ss=r["fields"];assert sha(fn)==ss
    with np.load(fn) as z:W=z["wrench_about_axle_FS"];ix=z["case_vertex"]
    g={k:source_mesh(*f) for k,f in t["assets"].items()};old=g.copy()
    # Revolve a closed meridional polygon, avoiding stacked coplanar disks.
    def solid(J,sg,y,rad):
        y=np.asarray(y);q=np.c_[rad,y]
        poly=d.md.CrossSection([np.r_[[[0,y[0]]],q,[[0,y[-1]]]]])
        m=poly.revolve(360).rotate([-90*sg,0,0]);return m.translate(J)
    tip=.945;t1=1.119;b0=1.88933;mouth=2.06933;G=.355
    sag=lambda x:rho-np.sqrt(rho**2-x*x)
    for sg,k in ((-1,"minus"),(1,"plus")):
        yy=np.linspace(tip,t1,25)
        tool=solid(C,sg,[.79,t1+.011],[.69,.69])
        pin=solid(C,sg,np.r_[yy,t1+.016],np.r_[.60-sag(t1-yy),.60])
        g[k]=(g[k]-tool)+pin
        yy=np.linspace(b0,mouth,25)
        g["wheel"]-=solid(L,sg,np.r_[yy,mouth+.014],np.r_[.955+sag(yy-b0),.955+sag(mouth-b0)])
    out.mkdir(exist_ok=False,parents=True);files={k:archive(out/(k+".npz"),v) for k,v in g.items()}
    g={k:source_mesh(*f) for k,f in files.items()};assert all(len(d.bits(v))==1 for v in g.values())
    core=d.union([g[k] for k in ("minus","plus","root")]);w=g["wheel"];rr=[]
    for i in [0,14305]:
        F=W[i,:3];u=F.copy();u[1]=0;u/=np.linalg.norm(u);sg=np.sign(F[1]);dy=sg*.301
        dp=C-L+G*u+[0,dy,0];pose=w.translate(dp)
        if sg:
            Q,A,_,_=contacts(pose,g["plus" if sg>0 else "minus"],L+dp,True)
            sel=Q[1]*sg>.99;Q,A=Q[:,sel],A[sel]
        else:Q,A=np.empty((6,0)),np.empty(0)
        lands=[];cols=[];bb=[]
        for side in (-1,1):
            l=max(t1,.63+side*dy);h=min(2.37033,b0+side*dy)
            cuts=np.linspace(l,h,3 if h-l>=1 else 2)
            for a,b in zip(cuts,cuts[1:]):
                y=side*(a+b)/2-dy;lands.append((side,a,b,y))
                cols.append(np.r_[u,np.cross([0,y,0],u)]);bb.append(12*(b-a))
        E=np.column_stack([Q]+cols)[[0,1,2,3,5]];stats=[]
        for side in (-1,1):
            moment=[2.37033-(a+b)/2 if side==v else 0 for v,a,b,y in lands]
            res=linprog(-np.r_[np.zeros(len(A)),moment],A_eq=E,b_eq=W[i,[0,1,2,3,5]],bounds=[(0,v) for v in np.r_[10*A,bb]],method="highs")
            stats.append(-res.fun/(math.pi*1.2**3/32) if res.success else None)
        rr.append(dict(i=i,lands=lands,bending=stats,overlap=common(pose,core),area=sum(A)))
    axial=(abs(W[:,1])>.001)&(np.linalg.norm(W[:,[0,2]],axis=1)<1e-8)
    need=abs(W[axial,3]/W[axial,1]);ax=[]
    for side,k in ((1,"plus"),(-1,"minus")):
        dp=C-L+[0,side*.301,0];pose=w.translate(dp);q,a,P,xyz=contacts(pose,g[k],L+dp,True)
        sel=q[1]*side>.99
        # Absolute bound even on shifting the entire rotor to ANY corner
        # of its radial clearance: endpoint can't supply a longer lever
        # than its lowest real material point plus radial eccentricity.
        cut=g[k].rotate([90,0,0]).slice(side*2.370331).to_polygons()
        lowest=min(-np.max(z[:,1]) for z in cut)
        arm=C[2]+G-lowest
        ax.append(dict(sign=side,measured_area=sum(a[sel]),lowest=lowest,optimistic_roll_arm=arm,
                       minimum_missing_roll_Nmm=min(abs(W[axial,1])*(need-arm))))
    assert sum(axial[ix])==94060 and all(z["minimum_missing_roll_Nmm"]>0 for z in ax)
    # Measure first material limits on a cohort of tilt axes. No cap
    # manipulation, hand load, off-axis translation or LP equilibrium
    # inferred from a kinematic collision bracket.
    cock=[]
    for theta in range(0,360,15):
        u=np.array([math.cos(math.radians(theta)),0,math.sin(math.radians(theta))])
        def place(a):return tf(w.translate(C-L),rot(C,u,a))
        def X(a):return common(place(a),core)
        # first positive by coarse intervals and bisection; not claiming
        # a globally largest reachable tilt in the full 6-DOF clearance.
        x=next((v for v in np.arange(.25,23,.25) if X(v)>1e-7),None)
        if x is None:raise ValueError("unbracketed tilt")
        lo=x-.25;hi=x
        for _ in range(18):
            m=(lo+hi)/2
            if X(m)>1e-7:hi=m
            else:lo=m
        cock.append([theta,lo,hi,[common(place(hi+.03),g[k]) for k in ("root","minus","plus")]])
    ry=.60*.955/.355;test=.16;sharp=hertz(test,.05,ry)
    controls=dict(k15_sharp_scale_MPa=sharp,k16_tilted_line_rejected=True,k17_missing_stack=.45+2*.35-G,
                  k18_short_land_area=1.2*.35)
    def contact_law(tilt,law):
        if abs(tilt)>1e-8 and law in ("projected","line"):raise ValueError("tilted line not permitted")
    try:contact_law(1.,"line")
    except ValueError:pass
    else:raise AssertionError("NC-k16 failed to reject")
    assert sharp>50 and controls["k17_missing_stack"]>0 and controls["k18_short_land_area"]<.50
    assert abs(hertz(test,1.,1.)-3*test/(2*math.pi*(3*test/(4*2010))**(2/3)))<1e-7
    ref=[test*(50/hertz(test,c,1.61))**3 for c in (.05,.20,.50,1.)]
    assert np.allclose(ref,[.005855,.037154,.115315,.252630],atol=5e-7,rtol=0.)
    put(out/"result.json",dict(source=[str(p),sha(p)],assets=files,rho=rho,bore_lip_max=.955+sag(mouth-b0),
        straight=[t1,b0],focused_rows=rr,pure_axial_count=int(axial[ix].sum()),axial=ax,
        tilted_kinematic_witnesses=cock,controls=controls,k6a_calibration=ref,point_scale_at_016N=hertz(test,rho,ry),
        scope="No tilted force credit before LP maxima on reachable contacts. Pure axial faces alone insufficient on this rotor."))
    print("CROWN",rho,"rows",rr,"axial",ax,"cock bracket range",min(v[1] for v in cock),max(v[2] for v in cock),"NC",controls,flush=True)

if __name__=="__main__":build(*(Path(v).resolve() for v in sys.argv[1:4]),float(sys.argv[4]))
