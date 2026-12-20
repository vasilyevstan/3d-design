import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

import os
# R41: ray maps live in $R41_RAYDIR/ray_<tag>/ray-<view>.npz (raymap.py); legacy m2views.py from $ANTARES_TOOLS
HERE = Path(os.environ.get('R41_RAYDIR', '/Volumes/BigMac_Ext/copilot_tmp/antares_r20/R41/challenger'))
TOOLS = Path(os.environ.get('ANTARES_TOOLS', '/Volumes/BigMac_Ext/copilot_tmp/antares_r20/optA/tools'))
spec = importlib.util.spec_from_file_location('legacy', TOOLS / 'm2views.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
REARS = ['photo-rear-left', 'photo-rear-right', 'silver-rear-left', 'white-1', 'white-2', 'white-3', 'white-5']
ALL = REARS + ['white-4', 'green-side', 'photo-side', 'photo-front', 'silver-front-left']

def data(view, tag):
    r = np.load(HERE / f'ray_{tag}/ray-{view}.npz')
    c = json.loads((m.REF / f'cameras/{view}.json').read_text())
    l = m.REF / f'lines/{view}.json'
    return r, c, json.loads(l.read_text())['lines'] if l.exists() else {}

def extract(r, cam, c, l):
    obj = r['obj']
    names = list(r['names'])
    hit = obj >= 0
    o = np.where(hit, obj, len(names))
    x, y, z = np.nan_to_num(r['xyz']).transpose(2, 0, 1)
    def sel(f):
        return np.array([f(n) for n in names] + [False])[o]
    lamp = sel(lambda n: ((n.startswith('tail_lamp_p1') and ('div' not in n)) or
            (n.startswith('tail_lamp_') and n.rsplit('_', 1)[1] in ('top','mid','low','bottom','rev','reverse','red','clear','smoke'))))
    # Join lens cells with their own divider cells to get the assembled lamp footprint.
    asm = lamp | sel(lambda n: n.startswith('tail_lamp_p1_div'))
    diagnostics = {'lamp_names': sorted(set(names[i] for i in np.unique(obj[asm])))}
    plate = sel(lambda n: n == 'plate_rear')
    pocket = sel(lambda n: n == 'plate_pocket')
    panel = sel(lambda n: n.startswith('tail_panel_'))
    bar = sel(lambda n: n.startswith('tail_bar'))
    bumper = sel(lambda n: n == 'bumper_rear_skin')
    q = {}
    side = -1 if c['location'][1] < 0 else 1
    for k, s in [('near',side), ('far',-side), ('L',-1), ('R',1)]:
        q['tail_lamp_'+k] = m.boundary(asm & (np.sign(y) == s))
    q['plate_rear'] = m.boundary(plate)
    q['plate_with_pocket_DIAG'] = m.boundary(plate | pocket)
    q['bumper_rear_top'] = m.edge_rows(bumper)
    q['band_bar_DIAG'] = m.edge_rows(bar, True)
    return q, diagnostics, (asm, plate, pocket, panel, bar, bumper)

def coords(r, a):
    h,w = r['obj'].shape
    return np.clip(a[:,1].astype(int),0,h-1), np.clip(a[:,0].astype(int),0,w-1)

def m2(r,c,T,q):
    if len(q)==0:
        return None
    closed = bool(T.get('closed', False))
    h,w = r['obj'].shape
    a = m.resample(np.asarray(T['pts'])*w/c['width'], 0.5, closed)
    d = np.linalg.norm(r['xyz']-r['eye'], axis=2)
    ij = distance_transform_edt(r['obj'] < 0, return_distances=False, return_indices=True)
    mmpx = d[tuple(ij)] / float(r['F'])
    d1 = cKDTree(q).query(a)[0]*mmpx[coords(r,a)]
    d2, ids = cKDTree(a).query(q)
    d2 = d2 * mmpx[coords(r,q)]
    # No distance censor. For an open *declared span*, only adjacent candidate samples between the end planes are eligible.
    if not closed:
        ta = (a[min(3,len(a)-1)]-a[0]); tb = (a[-1]-a[max(0,len(a)-4)])
        keep = (((q-a[0])@ta)>=0) & (((q-a[-1])@tb)<=0)
        d2 = d2[keep]
    p, s = np.quantile(d1, .9), np.quantile(d2, .9) if len(d2) else np.nan
    return [round(float(z),3) for z in [max(p,s),p,s]]+[len(a), len(d2)]

def report():
    for tag in ('37','cur'):
        a = m.run(HERE / f'ray_{tag}', tag, dbg=False)
        print(tag, 'legacy')
        for v,z in a.items():
            print(v, json.dumps(z))
        print(tag, 'corrected')
        for view in REARS:
            r,c,l = data(view,tag)
            q, diag, masks = extract(r,view,c,l)
            out = {k:m2(r,c,l[k],p) for k,p in q.items() if k in l}
            if 'plate_rear' in l:
                out['plate_with_pocket_DIAG'] = m2(r,c,l['plate_rear'],q['plate_with_pocket_DIAG'])
            if 'tail_band_top' in l:
                out['band_bar_DIAG'] = m2(r,c,l['tail_band_top'],q['band_bar_DIAG'])
            core=[z[0] for k,z in out.items() if not k.endswith('DIAG') and z]
            print(view, round(float(np.mean(core)),3), len(core), json.dumps(out), diag)

def crops():
    # Fully registered common crop: same rectangle in native photo/render after scaling; annotation is in analysis pixels.
    for view in ALL:
        r,c,l = data(view,'cur')
        h,w = r['obj'].shape
        base = HERE.parent / 'base'
        model = Image.open(base / f'renders/cur_{view}_green.png').convert('RGB').resize((w,h))
        grey = Image.open(base / f'renders/cur_{view}_grey.png').convert('RGB').resize((w,h))
        photo = Image.open(m.REF / 'photos' / c['image']).convert('RGB').resize((w,h))
        allpts = np.argwhere(r['obj']>=0)
        x0=max(0, allpts[:,1].min()-10); x1=min(w,allpts[:,1].max()+12)
        y0=max(0, allpts[:,0].min()-10); y1=min(h,allpts[:,0].max()+12)
        q,_,masks=extract(r,view,c,l)
        zones = {'whole': (x0,y0,x1,y1)}
        if view in REARS:
            union = np.argwhere(np.logical_or.reduce(masks))
            zones['rear'] = (max(0,union[:,1].min()-12),max(0,union[:,0].min()-16),
                             min(w,union[:,1].max()+12),min(h,union[:,0].max()+16))
        for zone, box in zones.items():
            a,b,d,e = box
            n=2 if zone=='rear' else 1
            W,H=(d-a)*n,(e-b)*n
            out=Image.new('RGB',(W*2, H+24),'white')
            out.paste(photo.crop(box).resize((W,H)),(0,24))
            out.paste(model.crop(box).resize((W,H)),(W,24))
            D=ImageDraw.Draw(out)
            D.text((5,6),f'{view} photo | {box} at 1000px full frame',fill='black')
            D.text((W+5,6),'P-1 | same camera / crop',fill='black')
            out.save(HERE/f'{view}-{zone}.jpg',quality=88)
            if zone=='rear' or view in ('photo-side','photo-front'):
                # Separate grid aid; picture above remains clean.
                gh=Image.new('RGB',(W*2, H+24),'white')
                gh.paste(photo.crop(box).resize((W,H)),(0,24))
                gh.paste(grey.crop(box).resize((W,H)),(W,24))
                dg=ImageDraw.Draw(gh)
                for i in range(0,w,20):
                    if not a<=i<d: continue
                    for side in (0,W):
                        xi=side+(i-a)*n
                        dg.text((xi,4),str(i),fill='black')
                        for j in range(0,h,10):
                            if b<=j<e:
                                yy=24+(j-b)*n
                                dg.line((xi-2,yy,xi+2,yy),fill='cyan',width=1)
                                if i in (20*int(np.ceil(a/20)),20*int(np.floor((d-1)/20))):
                                    dg.text((xi,yy),str(j),fill='cyan')
                gh.save(HERE/f'{view}-{zone}-grid.jpg',quality=88)

if __name__=='__main__':
    (crops if sys.argv[-1]=='crops' else report)()
