import json, sys, numpy as np, trimesh, manifold3d as md
from pathlib import Path
O=Path(sys.argv[1]); P=json.loads((O/'parts.json').read_text())['parts']
def load(fn):
    t=trimesh.load(fn, process=True); m=md.Manifold(md.Mesh(np.asarray(t.vertices,np.float32), np.asarray(t.faces,np.uint32))); assert str(m.status()).endswith("NoError") and m.volume()>0, (fn, m.status(), m.volume()); return m, t.bounds
body={}
for r in P:
    if r['plate']=='C1': continue
    for col,v in r['vols'].items():
        for pose,fn in v.get('body',{}).items():
            m,b=load(fn); body[(r['name'],pose,col)]=(m,b)
for k,(m,b) in sorted(body.items()):
    if k[2] in ('alloy','white') and k[1] in ('table','fixed'):
        print('%-16s %-5s %-6s X %.2f-%.2f Y %.2f-%.2f Z %.2f-%.2f'%(k[0],k[1],k[2],b[0][0],b[1][0],b[0][1],b[1][1],b[0][2],b[1][2]))
def get(n,pose,col): return body[(n,pose,col)][0]
for g in ('WR','WL','BR','BL'):
    lo=get(g+'-leg-lower','fixed','alloy'); up=get(g+'-leg-upper','fixed','white')
    print(g,'lower∩upper vol %.4f'%(lo^up).volume())
    for pose in ('table','hang'):
        for w in 'AB':
            h=get('%s-bogie-%s'%(g,w),pose,'alloy')+get('%s-bogie-%s'%(g,w),pose,'charcoal')
            print('  %s %s-%s lower∩half %.4f  upper∩half %.4f'%(pose,g,w,(lo^h).volume(),(up^h).volume()))
    a=get(g+'-bogie-A','table','alloy'); b=get(g+'-bogie-B','table','alloy')
    print('  A∩B (alloy, table) %.4f'%(a^b).volume())
n=get('N-leg','fixed','white')+get('N-leg','fixed','alloy')
for s in ('N-wheel-R','N-wheel-L'):
    w=get(s,'fixed','charcoal')+get(s,'fixed','alloy'); print(s,'∩leg %.4f'%(w^n).volume(), 'bounds',body[(s,'fixed','charcoal')][1].round(2).tolist())
# r4: non-vacuous loader (process=True, NoError, volume > 0 asserted) + verdict + negative control
TOL=0.001
bad=[]
for g in ('WR','WL','BR','BL'):
    lo=get(g+'-leg-lower','fixed','alloy'); up=get(g+'-leg-upper','fixed','white')
    if (lo^up).volume()>TOL: bad.append((g,'lower^upper',(lo^up).volume()))
    for pose in ('table','hang'):
        for w in 'AB':
            h=get('%s-bogie-%s'%(g,w),pose,'alloy')+get('%s-bogie-%s'%(g,w),pose,'charcoal')
            for nm,x in (('lower',lo),('upper',up)):
                v=(x^h).volume()
                if v>TOL: bad.append((g,pose,w,nm,round(v,4)))
    a=get(g+'-bogie-A','table','alloy'); b=get(g+'-bogie-B','table','alloy')
    if (a^b).volume()>TOL: bad.append((g,'A^B',(a^b).volume()))
for s in ('N-wheel-R','N-wheel-L'):
    w=get(s,'fixed','charcoal')+get(s,'fixed','alloy')
    if (w^n).volume()>TOL: bad.append((s,'^leg',(w^n).volume()))
print('GATE ASM-INTERFERENCE r4 (process=True loader, %d manifolds all NoError, vol>0) %s: %s'%(len(body),'PASS' if not bad else 'FAIL', bad if bad else 'all pair intersections <= %.3f mm3'%TOL))
w=get('N-wheel-R','fixed','charcoal')+get('N-wheel-R','fixed','alloy')
yc=0.5*(body[('N-wheel-R','fixed','charcoal')][1][0][1]+body[('N-wheel-R','fixed','charcoal')][1][1][1])
v=(w.translate([0,-yc,0])^n).volume()
print('CONTROL ASM-INTERFERENCE N-wheel-R moved onto the strut centreline (dy %.2f): %s (vol %.3f mm3)'%(-yc,'NEGATIVE CONTROL OK (gate fails)' if v>TOL else 'CONTROL BROKEN (gate passes)',v))
t0=trimesh.load(P[0]['vols'][list(P[0]['vols'])[0]]['body'][list(P[0]['vols'][list(P[0]['vols'])[0]]['body'])[0]], process=False)
m0=md.Manifold(md.Mesh(np.asarray(t0.vertices,np.float32), np.asarray(t0.faces,np.uint32)))
print('CONTROL r3 loader (process=False) on %s: status %s vol %.3f -> r3 asmcheck zeros were vacuous'%(P[0]['name'],m0.status(),m0.volume()))
sys.exit(0 if not bad else 1)
