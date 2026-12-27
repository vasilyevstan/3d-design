import json, sys, numpy as np, trimesh, manifold3d as md
from pathlib import Path
O=Path(sys.argv[1]); P=json.loads((O/'parts.json').read_text())['parts']
def load(fn):
    t=trimesh.load(fn, process=False); return md.Manifold(md.Mesh(np.asarray(t.vertices,np.float32), np.asarray(t.faces,np.uint32))), t.bounds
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
