import zipfile,re,math,collections,numpy as np,sys
c=math.sqrt(.5); OFF=np.array([-86.51286869302052,-86.51284171903748,-16.090604782104492])
def iface(p):
    g=zipfile.ZipFile(p).read('Metadata/plate_1.gcode').decode()
    feat=None;x=y=zz=0;S=collections.Counter()
    for L in g.splitlines():
        if L.startswith('; FEATURE:'): feat=L[10:].strip();continue
        if L.startswith('; Z_HEIGHT:'): zz=float(L[11:]);continue
        if L[:3]=='G1 ':
            m=dict((k,float(v)) for k,v in re.findall(r'([XYE])(-?[\d.]+)',L))
            nx,ny=m.get('X',x),m.get('Y',y)
            if feat=='Support interface' and m.get('E',0)>0:
                mx,my=(nx+x)/2-OFF[0],(ny+y)/2-OFF[1]; bx,by=c*(mx+my),c*(my-mx)
                S[(round(bx),round(by),round(zz-OFF[2],1))]+=math.hypot(nx-x,ny-y)
            x,y=nx,ny
    return S
a,b=iface(sys.argv[1]),iface(sys.argv[2])
print("iface total N10 %.0f new %.0f"%(sum(a.values()),sum(b.values())))
grp=collections.defaultdict(float)
for k,v in b.items():
    if a.get(k,0)<0.3*v: grp[(k[0]//3*3,k[2]//2*2)]+=v
for k,v in sorted(grp.items()): 
    if v>2: print("new iface X%d Z%d %.1f mm"%(k[0],k[1],v))
