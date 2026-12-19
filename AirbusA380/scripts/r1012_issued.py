"""Verify the frozen donor volumes, ACTUAL sliced cap facets and issued paths.
No smoothing/re-simplification of a print part for any measurement.
"""
import hashlib,io,itertools,json,math,re,sys,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import trimesh,manifold3d as md,shapely as sh
from scipy.spatial import cKDTree
from coupon_paths import arc_points
from wc_deposit import cost

def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def jd(p):return json.loads(p.read_bytes())
def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False,default=lambda v:v.tolist())+'\n')
def stl(p):
    b=p.read_bytes();typ=np.dtype([('n','<f4',(3,)),('p','<f4',(3,3)),('att','<u2')])
    return np.array(np.frombuffer(b,dtype=typ,offset=84)['p'],dtype=float)
def nearest_tri(A,B):
    # Full triangles, not closest vertex/bounding-box equality. Search
    # centroids, resolve ties by cyclic or reversed vertex triples.
    P=np.array(list(itertools.permutations(range(3))))
    tr=cKDTree(B.mean(axis=1));dist,ids=tr.query(A.mean(axis=1),k=4)
    w=np.zeros(len(A))
    for k in range(0,len(A),2000):
        src=A[k:k+2000];bb=B[ids[k:k+2000]]
        w[k:k+len(src)]=np.min(np.stack([np.linalg.norm(src[:,None]-bb[:,:,p],axis=3).max(axis=2) for p in P]),axis=(0,2))
    k=int(w.argmax());return dict(worst_mm=w[k],face=k,vertices=A[k],tested=len(A))
def names(el,key):return next((m.get('value') for m in el.findall('metadata') if m.get('key')==key),None)
def packed(archive,D):
    cc='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}';pr='{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}'
    out={}
    with zipfile.ZipFile(archive) as z:
        cfg=ET.fromstring(z.read('Metadata/model_settings.config'));main=ET.fromstring(z.read('3D/3dmodel.model'))
        for side in ['L','R']:
            label='Fuselage-'+side;n=label+'-1.stl';o=next(k for k in cfg.findall('object') if names(k,'name')==label)
            part=next(k for k in o.findall('part') if names(k,'source_file')==n);oid=o.get('id');vid=part.get('id')
            comp=main.find(f".//{cc}object[@id='{oid}']/{cc}components/{cc}component[@objectid='{vid}']")
            item=main.find(f".//{cc}build/{cc}item[@objectid='{oid}']")
            def T(s):
                a=np.fromstring(s,sep=' ').reshape(4,3);return np.c_[a.T].reshape(3,4)
            M=T(comp.get('transform'));W=T(item.get('transform'))
            mesh=ET.fromstring(z.read(comp.get(pr+'path').lstrip('/'))).find(f".//{cc}object[@id='{vid}']/{cc}mesh")
            v=np.array([[float(e.get(i)) for i in 'xyz'] for e in mesh.find(cc+'vertices')])
            f=np.array([[int(e.get(i)) for i in ['v1','v2','v3']] for e in mesh.find(cc+'triangles')])
            vv=(v@M[:,:3].T+M[:,3])@W[:,:3].T+W[:,3]
            packed=vv[f];source=stl(D/'airframe'/n)
            def valid(t):return np.any(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])!=0,axis=1)
            a,b=source[valid(source)],packed[valid(packed)]
            err=dict(STL_to_project=nearest_tri(a,b),project_to_STL=nearest_tri(b,a))
            # Keep the full-volume identity gate even on failure. Bambu may
            # drop cracks/degenerate slivers in the donor outside the nose;
            # never disguise a whole-owner failure as a radome identity.
            origin=jd(D/'airframe/layout.json')['groups'][label]['offset'][0]
            cap_a=a[a[:,:,0].max(axis=1)<=origin+2.00005]
            cap_b=b[b[:,:,0].max(axis=1)<=origin+2.00005]
            nose=dict(STL_to_project=nearest_tri(cap_a,cap_b),project_to_STL=nearest_tri(cap_b,cap_a))
            for record in [err,nose]:
                record['within_00006']=all(v['worst_mm']<.00006 for v in record.values())
            out[n]=dict(triangles=[len(source),len(packed)],exact_zero_area=[len(source)-len(a),len(packed)-len(b)],
                        slot=names(part,'extruder'),native_registration=err,radome_registration=nose,mesh_stat=part.find('mesh_stat').attrib)
    return out

def emitted(z,owners,lay,suppress=False):
    # Only examine native, object-tagged, slot-1 model deposition. Maintain
    # global mode, XYZ, absolute-E and retract recovery across *all* moves.
    # XYZ is bed mm; these circles/line buffers are G-code bead estimates.
    lines=z.decode().splitlines();layers=[];out={};owner=None;tool=0;debt=E=0.
    xyz=np.zeros(3);absXYZ=True;absE=True;flow=1.;h=.2;feature='';origin=np.zeros(3);relcen=True
    for line,txt in enumerate(lines,1):
        cmd,_,note=txt.partition(';');note=note.strip()
        if note.startswith('start printing object, unique label id:'):owner=owners[note.split(':')[-1].strip()]
        if note.startswith('stop printing object, unique label id:'):owner=None
        if note.startswith('Z_HEIGHT:'):
            if not layers:debt=0
            layers.append(float(note.split(':')[1]))
        if note.startswith('LAYER_HEIGHT:'):h=float(note.split(':')[1])
        if note.startswith('FEATURE:'):feature=note.split(':')[1].strip()
        s=cmd.split()
        if not s:continue
        g=s[0]
        if g=='G90':absXYZ=absE=True
        if g=='G91':absXYZ=absE=False
        if g=='M82':absE=True
        if g=='M83':absE=False
        if g=='G90.1':relcen=False
        if g=='G91.1':relcen=True
        if re.fullmatch(r'T\d+',g):tool=int(g[1:])
        if g not in ('G0','G1','G2','G3','G92','M221'):continue
        arg={v[0]:float(v[1:]) for v in s[1:] if re.fullmatch(r'[XYZEFIJRSD][-+]?(?:\d+(?:\.\d*)?|\.\d+)',v)}
        if g=='M221':
            if 'S' in arg:flow=arg['S']/100
            continue
        if g=='G92':
            for i,k in enumerate('XYZ'):
                if k in arg:origin[i]=xyz[i]-arg[k]
            if 'E'in arg:E=arg['E']
            continue
        last=xyz.copy()
        for i,k in enumerate('XYZ'):
            if k in arg:xyz[i]=origin[i]+arg[k] if absXYZ else xyz[i]+arg[k]
        if 'E' not in arg:continue
        e=arg['E']-E if absE else arg['E'];E+=e;paid=min(max(e,0),debt);debt=max(0.,debt-e)
        if not owner or tool!=0 or e-paid<1e-8 or not layers or feature not in (
                'Outer wall','Inner wall','Overhang wall','Bottom surface','Top surface','Internal solid infill','Sparse infill','Gap infill','Bridge','Floating vertical shell'):continue
        sgn=-1 if owner.endswith('L') else 1;off=np.array(lay[owner]['offset'])
        if len(layers)>29 or (g not in ('G2','G3') and min(last[0],xyz[0])-off[0]>2.5):continue
        if abs(xyz[2]-last[2])>.002 or abs(xyz[2]-layers[-1])>.002:continue
        if g in ('G2','G3'):
            path,l,error=arc_points(last[:2],xyz[:2],arg,g=='G2',not relcen,origin,1.,paid/e)
        else:
            path=np.stack((last[:2]+(xyz[:2]-last[:2])*paid/e,xyz[:2]));l=np.linalg.norm(last[:2]-xyz[:2]);error=0.
        if l<1e-6:continue
        area=e*math.pi*.875**2*flow/l
        w=area/h+h*(1-math.pi/4) if area>=math.pi*h*h/4 else (4*area/math.pi)**.5
        p=(path-off[:2])*[1,-sgn]
        if p[:,0].min()>2+w/2+error or p[:,0].max()<-(w/2+error):continue
        if suppress:continue
        g2=sh.LineString(p).buffer(w/2,quad_segs=24)
        out.setdefault((owner,len(layers)),[]).append((line,g2,p,w,feature,e-paid))
    records={}
    for n in ('Fuselage-L','Fuselage-R'):
        gr={k[1]:v for k,v in out.items() if k[0]==n}
        sections=[]
        for k in [1,3,7,10]:
            if k not in gr:continue
            g=sh.union_all([a[1] for a in gr[k]])
            for x in [.5,1.24,1.45,1.85]:
                line=sh.LineString([(x,4),(x,24)]);cut=g.intersection(line)
                if cut.is_empty:continue
                p=sh.Point(x,cut.bounds[1]);w=min(gr[k],key=lambda row:row[1].distance(p))
                sections.append(dict(layer=k,bed_z=layers[k-1],x=x,bottom=cut.bounds[1],top=cut.bounds[3],bottom_line=w[0],
                                     bead_width=w[3],feature=w[4],owner_net_E=w[5]))
        records[n]=dict(positive_segments=sum(map(len,gr.values())),layers=len(gr),sections=sections)
    return records

def main(F,D,supp):
    base=F/'aircraft-run8/partial-kit3';L=jd(D/'airframe/layout.json')['groups']
    if not supp:
        from shutil import copy2
        non_print=D/'views'
    archives={'donor':base/'airframe/Exterior-trial.3mf','master':D/'airframe/Exterior-trial.3mf','reload':D/'airframe/reload.3mf'}
    rows={};costs={};profiles={}
    for n,ar in archives.items():
        if supp and n!='master':continue
        with zipfile.ZipFile(ar) as z:
            assert z.testzip() is None
            si=ET.fromstring(z.read('Metadata/slice_info.config'))
            owners={v.get('identify_id'):v.get('name') for v in si.find('plate').findall('object')}
            raw=z.read('Metadata/plate_1.gcode')
            rows[n]=emitted(raw,owners,L,supp)
            costs[n]=dict(archive=ar.as_posix(),sha256=digest(ar),Gcode=[cost(z.read(f'Metadata/plate_{i}.gcode')) for i in [1,2,3]])
            for i,row in enumerate(costs[n]['Gcode'],1):
                rawi=z.read(f'Metadata/plate_{i}.gcode')
                row['grams']=round(sum(map(float,re.search(rb'total filament weight \[g\] *: *([\d.,]+)',rawi)[1].split(b','))),2)
            if n=='master' and not supp:
                # Actual slicer preview PNGs, not aircraft beauty renders.
                for i in [1,2,3]:(D/'views'/f'plate-{i}.png').write_bytes(z.read(f'Metadata/plate_{i}.png'))
    ok=all(z['positive_segments']>0 and z['sections'] for z in rows['master'].values())
    if supp:
        assert not ok;print("NEGATIVE CONTROL OK suppressed cap deposit; zero actual object segments left, evidence gate FAIL");return 1
    assert ok
    for n in rows['master']:
        def keyed(k):return {(r['layer'],r['x']):r for r in rows[k][n]['sections']}
        a,b,c=map(keyed,['donor','master','reload']);common=a.keys()&b.keys()&c.keys()
        d=[dict(layer=k[0],x=k[1],donor=a[k]['bottom'],master=b[k]['bottom'],reload=c[k]['bottom'],
                delta=b[k]['bottom']-a[k]['bottom'],line=b[k]['bottom_line']) for k in sorted(common)]
        assert d and max(abs(r['delta']) for r in d)>.02,(n,d)
        profiles[n]=max(d,key=lambda r:abs(r['delta']))
    mesh=packed(archives['master'],D)
    assert costs['donor']['Gcode'][0]['gcode_sha256']!=costs['master']['Gcode'][0]['gcode_sha256']
    for i in (1,2):assert costs['donor']['Gcode'][i]['gcode_sha256']==costs['master']['Gcode'][i]['gcode_sha256']
    for fn in ('Stand-1.3mf','Stand-2.3mf'):
        assert digest(D/'stand'/fn)==digest(base/'stand'/fn)
    with zipfile.ZipFile(D/'W1/W1-depth-single.3mf') as z:w1=cost(z.read('Metadata/plate_1.gcode'))
    dump(D/'issued.json',dict(archives=costs,packed=mesh,actual_print_segments=rows,largest_sampled_change=profiles,selected_W1=w1,
         control="owner-labelled slot-1 positive-E, after recovery; deleted all cap deposits must FAIL",limitation="finite strand envelopes in bed slabs, not a physical print or FT leaf-roof evidence"))
    print('ACTUAL packed geometry and path changes',profiles,'W1 independent',w1,flush=True)
    return 0
if __name__=='__main__':sys.exit(main(Path(sys.argv[1]),Path(sys.argv[2]),'--suppress-features' in sys.argv))
