import zipfile,re,sys,collections,math,numpy as np
c=math.sqrt(.5); OFF=np.array([-86.51286869302052,-86.51284171903748,-16.090604782104492])
def sup(p):
    z=zipfile.ZipFile(p); g=z.read([x for x in z.namelist() if x.endswith('.gcode')][0]).decode()
    feat=None;x=y=zz=0;cells=collections.Counter()
    for L in g.splitlines():
        if L.startswith('; FEATURE:'): feat=L[10:].strip();continue
        if L.startswith('; Z_HEIGHT:'): zz=float(L[11:]);continue
        if L[:3] in('G1 ','G0 ','G2 ','G3 '):
            m=dict((k,float(v)) for k,v in re.findall(r'([XYE])(-?[\d.]+)',L))
            nx,ny=m.get('X',x),m.get('Y',y)
            if feat and 'upport' in feat and m.get('E',0)>0:
                mx,my=(nx+x)/2-OFF[0],(ny+y)/2-OFF[1]
                bx,by=c*(mx+my),c*(my-mx); bz=zz-OFF[2]
                cells[(int(bx//1),int(by//1),int(bz//1),feat)]+=math.hypot(nx-x,ny-y)
            x,y=nx,ny
    return cells
a,b=sup(sys.argv[1]),sup(sys.argv[2])
d={k:b[k]-a[k] for k in set(a)|set(b) if abs(b[k]-a[k])>0.3}
pos={k:v for k,v in d.items() if v>0}
print("support N10 %.0f new %.0f mm; net +%.0f; positive-cells sum %.0f"%(sum(a.values()),sum(b.values()),sum(b.values())-sum(a.values()),sum(pos.values())))
# group by X bin of 2
g=collections.defaultdict(lambda:[0,1e9,-1e9,1e9,-1e9])
for (X,Y,Z,f),v in pos.items():
    k=(X//2*2,Z//3*3,'Y+' if Y>=0 else 'Y-'); r=g[k]; r[0]+=v; r[1]=min(r[1],Y);r[2]=max(r[2],Y);r[3]=min(r[3],Z);r[4]=max(r[4],Z)
for k,r in sorted(g.items()):
    if r[0]>40: print("X%d Z%d %s +%.0f mm Y[%d,%d] Z[%d,%d]"%(k[0],k[1],k[2],r[0],r[1],r[2]+1,r[3],r[4]+1))
neg=sum(v for v in d.values() if v<0); print("negative %.0f"%neg)
