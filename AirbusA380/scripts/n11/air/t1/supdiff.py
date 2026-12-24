import zipfile,re,sys,collections,math
def sup(p):
    z=zipfile.ZipFile(p); g=z.read([x for x in z.namelist() if x.endswith('.gcode')][0]).decode()
    feat=None;x=y=zz=0;e_rel=True;cells=collections.Counter()
    for L in g.splitlines():
        if L.startswith('; FEATURE:'): feat=L[10:].strip();continue
        if L.startswith(';Z:'): zz=float(L[3:]);continue
        if L.startswith('G1') or L.startswith('G0'):
            m=dict((k,float(v)) for k,v in re.findall(r'([XYE])(-?[\d.]+)',L))
            nx,ny=m.get('X',x),m.get('Y',y)
            if feat and 'upport' in feat and m.get('E',0)>0:
                cells[(int(nx//2),int(ny//2),round(zz,2))]+=math.hypot(nx-x,ny-y)
            x,y=nx,ny
    return cells
a,b=sup(sys.argv[1]),sup(sys.argv[2])
d=collections.Counter()
for k in set(a)|set(b):
    v=b[k]-a[k]
    if abs(v)>0.5: d[(k[0],k[1])]+=v
print("total support mm N10 %.0f new %.0f"%(sum(a.values()),sum(b.values())))
for k,v in sorted(d.items(),key=lambda t:-abs(t[1]))[:15]: print("cell bedXY",k[0]*2,k[1]*2,"%+.1f mm"%v)
