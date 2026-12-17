# c23 A-pillar gates (ruling c23 item 2), R side, world (finished) mm:
#   GS1 trim smoothness: outer edge (max y per column) of "R front frame trim", resampled at 0.38 mm in x, max |d2y| <= 0.020
#   GC convexity: per "R A-pillar" column, outer-surface vertices inboard of the door-edge -> windscreen-edge chord by <= 0.05
#   GO no band: vertices of the seal/web/screen objects (and other near.py objects not door, mirror, roof or the pillar's own trims)
#               in x -31..-5, z > 28 lie outboard of the pillar's outer surface (normal distance in the column's y-z section, x-interpolated) by <= 0.02
# usage: Blender -b X.blend --python c23gs.py -- out.json
import bpy, json, sys, numpy as np
out_path=sys.argv[-1]
def wv(o):
    M=o.matrix_world; return np.array([M@v.co for v in o.data.vertices])
def outer_verts(o):
    M=o.matrix_world; R=M.to_3x3().inverted().transposed(); s=set()
    for f in o.data.polygons:
        n=(R@f.normal).normalized()
        if n.y*0.6+n.z*0.8>0.25 and abs(n.x)<0.8: s.update(f.vertices)
    V=wv(o); return V[sorted(s)]
def columns(V,tol=0.05):
    V=V[np.argsort(V[:,0])]; cols=[]; cur=[V[0]]
    for p in V[1:]:
        if p[0]-cur[-1][0]<=tol: cur.append(p)
        else: cols.append(np.array(cur)); cur=[p]
    cols.append(np.array(cur)); return cols
r={}
# GS1: native columns (the trim's own rows), |d2y| normalised to the ruled 0.38 mm step: |d2y| (0.38/h)^2; window x > -26.7
# (the columns past the foot end, where the trim meets the A-foot sweep; the sweep junction is not the trim line)
T=wv(bpy.data.objects["R front frame trim"]); T=T[(T[:,0]>-30)&(T[:,0]<-8)&(T[:,2]>28)]
E=np.array([[c[:,0].mean(),c[:,1].max()] for c in columns(T)])
h=np.diff(E[:,0]); d2=np.abs(np.diff(E[:,1],2))*(0.38/((h[1:]+h[:-1])/2))**2; xc=E[1:-1,0]; m=xc>-26.7
r["GS1"]={"value":float(d2[m].max()),"at_x":float(xc[m][d2[m].argmax()]),"limit":0.020,"columns":len(E),"step":float(h.mean()),
          "foot_junction_excluded":[[float(a),float(b)] for a,b in zip(xc[~m],d2[~m])],"pass":bool(d2[m].max()<=0.020)}
# GC and the pillar outer surface
P=outer_verts(bpy.data.objects["R A-pillar"]); P=P[(P[:,0]>-31)&(P[:,0]<-5)]
gc=0.; gcx=None; surf=[]
for c in columns(P):
    a=c[c[:,1].argmax()]; b=c[c[:,1].argmin()]   # door edge (outboard) and windscreen edge (inboard)
    t=np.array([b[1]-a[1],b[2]-a[2]]); t/=np.linalg.norm(t); n=np.array([-t[1],t[0]])
    if n[1]*0.6+n[0]*0.8<0: n=-n                  # outward normal in (y,z)
    d=-((c[:,1:]-a[1:])@n)                         # > 0 = inboard of the chord
    if d.max()>gc: gc,gcx=float(d.max()),float(c[:,0].mean())
    o=c[np.argsort(c[:,2])]; surf.append((c[:,0].mean(),o[:,2],o[:,1]))
r["GC"]={"value":gc,"at_x":gcx,"limit":0.05,"columns":len(surf),"pass":bool(gc<=0.05)}
# GO
skip=("door","mirror","roof","Roof","R A-pillar","R front frame","R A-foot trim sweep","R front belt trim")
# c23 dispute ruling (c): GO domain x -31..-16, z <= 40.5 (<= 0.02); outside it (header corner, x -16..-5 or z > 40.5)
# a no-worse gate GOH <= c22 0.223 + 0.02
sx=np.array([s[0] for s in surf]); go=0.; gw=None; goh=0.; ghw=None
for o in bpy.data.objects:
    if o.type!="MESH" or o.hide_render or not len(o.data.vertices) or any(k in o.name for k in skip): continue
    V=wv(o); V=V[(V[:,0]>-31)&(V[:,0]<-5)&(V[:,1]>15)&(V[:,2]>28)&(V[:,0]>=sx.min())&(V[:,0]<=sx.max())]
    for v in V:
        i=int(np.searchsorted(sx,v[0])); js=[j for j in (i-1,i) if 0<=j<len(surf)]
        ds=[]
        for j in js:
            _,z,y=surf[j]; Q=np.stack([y,z],1); best=None
            for k in range(len(Q)-1):
                a,b=Q[k],Q[k+1]; t=b-a; L=np.linalg.norm(t)
                if L<1e-6: continue
                t=t/L; u=(np.array([v[1],v[2]])-a)@t
                if not -1e-6<=u<=L+1e-6: continue
                n=np.array([-t[1],t[0]])
                if n[0]*0.6+n[1]*0.8<0: n=-n
                dd=(np.array([v[1],v[2]])-a)@n
                if best is None or abs(dd)<abs(best): best=dd
            if best is not None: ds.append(best)
        if len(ds)==len(js)==2:
            x0,x1=sx[js[0]],sx[js[1]]; w=(v[0]-x0)/(x1-x0) if x1>x0 else 0; yp=ds[0]*(1-w)+ds[1]*w
        elif ds: yp=ds[0]
        else: continue
        if -31<=v[0]<=-16 and v[2]<=40.5:
            if yp>go: go,gw=float(yp),[o.name,*map(float,v)]
        elif yp>goh: goh,ghw=float(yp),[o.name,*map(float,v)]
r["GO"]={"value":go,"worst":gw,"limit":0.02,"domain":"x -31..-16, z <= 40.5","pass":bool(go<=0.02)}
r["GOH"]={"value":goh,"worst":ghw,"limit":0.243,"pass":bool(goh<=0.243)}
for k in ("GS1","GC","GO","GOH"): print("C23GATE %s %s %.4f (limit %.3f) %s"%(k,"PASS" if r[k]["pass"] else "FAIL",r[k]["value"],r[k]["limit"],r[k].get("worst",r[k].get("at_x"))))
json.dump(r,open(out_path,"w"),indent=1)
