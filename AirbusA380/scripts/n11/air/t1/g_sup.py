"""SUP gate (N11): support extrusion (Support + Support interface) inside the tail item boxes, body frame, vs N10. PASS: 0 mm above N10 + 1 mm per box, and 0 mm above body Z 44.5."""
import zipfile,re,math,sys,numpy as np
c=math.sqrt(.5); OFF=np.array([-86.51286869302052,-86.51284171903748,-16.090604782104492])
BOX={"FIN T1-T4 (Z>44.5)":((300,-20,44.5),(365,20,130)),"T7 APU":((346,-6,35),(362,6,47)),"M5 port":((340,-6.5,41),(345,-1.5,45.5)),"M5 stbd":((340,1.5,41),(345,6.5,45.5))}
def sup(p):
    g=zipfile.ZipFile(p).read('Metadata/plate_1.gcode').decode(); feat=None;x=y=zz=0;S={k:0.0 for k in BOX}
    for L in g.splitlines():
        if L.startswith('; FEATURE:'): feat=L[10:].strip();continue
        if L.startswith('; Z_HEIGHT:'): zz=float(L[11:]);continue
        if L[:3]=='G1 ':
            m=dict((k,float(v)) for k,v in re.findall(r'([XYE])(-?[\d.]+)',L)); nx,ny=m.get('X',x),m.get('Y',y)
            if feat and 'upport' in feat and m.get('E',0)>0:
                mx,my=(nx+x)/2-OFF[0],(ny+y)/2-OFF[1]; b=np.array([c*(mx+my),c*(my-mx),zz-OFF[2]])
                for k,(lo,hi) in BOX.items():
                    if (b>=lo).all() and (b<=hi).all(): S[k]+=math.hypot(nx-x,ny-y)
            x,y=nx,ny
    return S
a=sup(sys.argv[1]); b=sup(sys.argv[3]); ok=all(b[k]<=a[k]+1.0 for k in BOX)
for k in BOX: print("  %s: ref %.1f mm, cand %.1f mm"%(k,a[k],b[k]))
exp="--expect-fail" in sys.argv
print("%s SUP %s vs %s: %s"%("CONTROL" if exp else "GATE",sys.argv[4],sys.argv[2],"PASS" if ok else "FAIL"))
if exp: print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
