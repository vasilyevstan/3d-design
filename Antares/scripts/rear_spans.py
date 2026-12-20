"""R41 frozen homologous rear spans (challenger, R41 ruling item 4). python3 rear_spans.py TAG [TAG ...] [--json OUT]
Ray maps from $R41_RAYDIR/ray_<TAG>/ (raymap.py). Rows are frozen; do not edit the points."""
import json, sys
import numpy as np
from scipy.ndimage import binary_fill_holes, binary_closing
from scipy.spatial import cKDTree
from landmarks import setup
from rear_metrics import m, m2, extract

def line(points):
    return {'pts':np.asarray(points).tolist(),'closed':False}

def branch(mask, typ):
    if typ=='top':
        return m.edge_rows(mask)
    if typ=='bottom':
        return m.edge_rows(mask,False)
    return m.edge_rows(mask.T,typ=='left')[:,::-1]

def compare(r,c,points,q,span=None):
    if span is not None:
        ax,lo,hi=span
        q=q[(q[:,ax]>=lo)&(q[:,ax]<=hi)]
    return m2(r,c,line(np.asarray(points)*c['width']/1000),q)

def tier_probe(r,c,S,Asm,Bar,a,b,ys):
    for u in range(a,b):
        vv=np.flatnonzero(Asm[:,u])
        vb=np.flatnonzero(Bar[:,u])
        if not len(vv) or not len(vb): continue
        print('tier',u,ys, [vv[0],round(np.median(vb),1),vv[-1]], round(S[vv[len(vv)//2],u],4))

# Read on the master/right raw photo at 1000px full-frame, then freeze. Only contours like-for-like; 
# do not substitute the side extension, central garnish, or a rendered overlap mask in these rows.
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
JOUT = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
if JOUT: ARGS = [a for a in ARGS if a != JOUT]
RES = {}
for tag in (ARGS or ['37', 'cur']):
    for v in ('photo-rear-left','photo-rear-right'):
        r,c,L,ob,S=setup(v,tag)
        xyz=r['xyz']
        y=xyz[...,1]; side=-1 if v.endswith('left') else 1
        (am,pl,po,pa,bar,bum)=extract(r,v,c,L)[2]
        near=binary_fill_holes(binary_closing(am&(np.sign(y)==side),iterations=3))
        far=binary_fill_holes(binary_closing(am&(np.sign(y)==-side),iterations=3))
        strip=ob('strip_rear_chrome')
        if side==-1:
            out={
                'near-top':compare(r,c,[(673,340),(689,343),(714,347),(736,345),(760,340),(785,329)],
                                   branch(near,'top'),(0,673,785)),
                'near-inboard':compare(r,c,[(786,338),(785,357),(784,374),(780,396),(777,414)],
                                       branch(near,'right'),(1,338,414)),
                'plate':m2(r,c,L['plate_rear'],m.boundary(pl)),
                'chrome-upper':compare(r,c,[(665,477),(680,485),(700,494),(725,494),(746,487),
                    (770,476),(795,459),(820,440)],branch(strip,'top'),(0,665,820)),
            }
        else:
            out={
                'near-box':m2(r,c,L['tail_lamp_R'],m.boundary(near)),
                'far-inboard':compare(r,c,[(78,318),(79,338),(81,354),(82,368)],
                                      branch(far,'right'),(1,318,368)),
                'plate':m2(r,c,L['plate_rear'],m.boundary(pl)),
                'chrome-upper':compare(r,c,[(86,420),(125,432),(175,442),(225,450),(275,454),
                    (325,460),(375,465),(425,468),(475,469),(525,465),(560,457)],branch(strip,'top'),(0,86,560)),
            }
        RES.setdefault(tag, {})[v] = dict(mean=float(np.round(np.mean([q[0] for q in out.values() if q]),3)), rows={k: q for k, q in out.items()})
        print(tag,v,'homologous M2',np.round(np.mean([q[0] for q in out.values() if q]),3),out)
        for u in ([700,720,745,760,820,840,850] if side<0 else [80,175,250,300,400,480,510]):
            for name,mask in [('plate',pl),('chrome',strip),('near',near),('far',far)]:
                vv=np.flatnonzero(mask[:,u])
                if len(vv):
                    print('  column',name,u,[vv[0],vv[-1]],'depth scale',round(S[vv[len(vv)//2],u],4))

if JOUT: json.dump(RES, open(JOUT, 'w'), indent=1)
if '--widths' not in sys.argv: sys.exit(0)
# OUTER vertical proportion checks from independent widths, projected only.
for v,values in {
    'photo-rear-left': [(356,665,785),(425,646,774)],
    'photo-rear-right': [(344,444,567),(401,446,574)],
    'silver-rear-left':[(343,754,824),(388,746,820)],
    'white-1':[(408,782,886),(434,777,885)],
    'white-2':[(400,550,659),(433,548,661)],
    'white-3':[(400,546,652),(433,539,653)],
    'white-5':[(333,191,454),(463,192,460)],
}.items():
    r,c,L,ob,S=setup(v)
    y=r['xyz'][...,1]
    a=extract(r,v,c,L)[2][0]&(np.sign(y)==np.sign(c['location'][1]))
    A=binary_fill_holes(binary_closing(a,iterations=3))
    for vv,l,u in values:
        xx=np.flatnonzero(A[vv])
        if not len(xx): continue
        s=S[vv,xx[len(xx)//2]]
        print('widthT',v,vv, 'photo xy',[l,u],'model',[xx[0],xx[-1]],'mm width photo/model',
              np.round(np.array([u-l,xx[-1]-xx[0]])*s,2).tolist(),'model edge excess',[round((l-xx[0])*s,2),round((xx[-1]-u)*s,2)])
