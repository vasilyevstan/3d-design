"""Verify the lip hold and locate the construction-edge witness on issued triangles."""
import json,sys,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from r1012_issued import dump,packed

def project_volume(project,side):
    """Resolve the actual slot-1 mesh by part name; compose its 3MF placements."""
    core='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
    prod='{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}'
    def meta(el,key):return next((k.get('value') for k in el.findall('metadata') if k.get('key')==key),None)
    def place(el,points):
        M=np.fromstring(el.get('transform', '1 0 0 0 1 0 0 0 1 0 0 0'),sep=' ').reshape(4,3)
        return points@M[:3]+M[3]
    with zipfile.ZipFile(project) as z:
        main=ET.fromstring(z.read('3D/3dmodel.model'))
        cfg=ET.fromstring(z.read('Metadata/model_settings.config'));name='Fuselage-'+side
        owner,=[el for el in cfg.findall('object') if meta(el,'name')==name]
        part,=[el for el in owner.findall('part') if meta(el,'source_file')==name+'-1.stl']
        assert meta(part,'extruder')=='1'
        oid,vid=owner.get('id'),part.get('id')
        comp=main.find(f".//{core}object[@id='{oid}']/{core}components/{core}component[@objectid='{vid}']")
        item=main.find(f".//{core}build/{core}item[@objectid='{oid}']")
        obj=ET.fromstring(z.read(comp.get(prod+'path').lstrip('/')))
        mesh=obj.find(f".//{core}object[@id='{vid}']/{core}mesh")
        vs=np.array([[float(el.get(c)) for c in 'xyz'] for el in mesh.find(core+'vertices')])
        fs=np.array([[int(el.get(c)) for c in ('v1','v2','v3')] for el in mesh.find(core+'triangles')])
        return place(item,place(comp,vs))[fs]

def shared_edge(t,points,limit):
    # Native face IDs, not normal interpolation. Each endpoint must be the same
    # coordinate on both incident faces; the 0.00003 mm location gate below
    # locates an edge but never welds two nearby edges for the angle test.
    ds=np.stack([np.linalg.norm(t-p,axis=2) for p in points],axis=1)
    ids=np.flatnonzero(ds.min(axis=2).max(axis=1)<.00003)
    if len(ids)!=2:return None
    j=ds[ids].argmin(axis=2)
    edge=t[ids[:,None],j]
    if np.any(j[:,0]==j[:,1]) or not np.array_equal(edge[0],edge[1]):return None
    tr=t[ids]
    n=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
    angle=np.rad2deg(np.arctan2(np.linalg.norm(np.cross(*n)),n[0]@n[1]))
    return dict(native_faces=ids,actual_endpoints=edge[0],max_endpoint_error_mm=ds[ids].min(axis=2).max(),
                dihedral_deg=angle,within_ruled_limit=bool(angle<=limit))

def audit(F,D):
    sys.path.insert(0,str(D/'ft-audit'))
    from surface import kit
    M,_=kit('donor',F/'aircraft-run8/partial-kit3');N,_=kit('revised',D)
    old=np.load(D/'source-correspondence.npz');new=np.load(D/'installation/uncut-pressure-body.npz')
    V=old['v'];h=np.load(D/'protected-face-ids.npz')['held'].any(axis=1);ff=old['f'][:int(old['front_faces'])][h]
    P=V[ff];p=np.concatenate([P[:,i] for i in range(3)]+[P.mean(axis=1)]+[(P[:,i]+P[:,(i+1)%3])/2 for i in range(3)])
    result={};controls={}
    for own in ['pressure','L','R']:
        q=p if own=='pressure' else p[(p[:,1]<-1e-5) if own=='L' else (p[:,1]>1e-5)]
        a,I,Q=M[own].points(q);b,J,R=N[own].points(q);kept=a<.00003
        # A non-retained surface is not approved by an empty ray: record it.
        ids=np.where(kept)[0];assert len(ids)>0
        k=ids[b[kept].argmax()]
        def missing(ds,retained):return int(np.count_nonzero((ds>=.00004)&retained))
        result[own]=dict(probes=len(q),donor_retained=int(kept.sum()),cut_or_buried=int((~kept).sum()),
                         max_revised_distance_for_retained_mm=b[k],point=q[k],native_faces=[I[k],J[k]],
                         newly_missing=missing(b,kept))
        assert result[own]['newly_missing']==0
        # Delete every actual facet crossing a .04-wide cube at one held
        # donor point on an in-memory copy, and run exactly the same meter.
        mesh=N[own];c=q[k];inside=((mesh.lo<=c+.02)&(mesh.hi>=c-.02)).all(axis=1)
        defective=mesh.part(~inside);de=defective.points([c])[0]
        controls[own]=dict(deleted_faces=int(inside.sum()),missing=missing(de,kept[[k]]),mm=de[0])
        assert controls[own]['missing']==1 and de[0]>=.02
    tip=new['v'][:,0]==2
    assert np.array_equal(new['v'][tip],V[tip])
    bad=new['v'][tip].copy();bad[0,2]+=.02
    assert not np.array_equal(bad,V[tip])
    ref=json.loads((D/'shape.json').read_bytes())['dihedrals']
    edge=np.asarray(ref['forward_to_held']['xyz']);limit=ref['fixed_R1012_limit']
    actual={'pressure':shared_edge(N['pressure'].t,edge,limit)}
    for own,s in [('L',-1),('R',1)]:
        e=edge.copy();e[:,1]=s*abs(e[:,1]);actual[own]=shared_edge(N[own].t,e,limit)
        lay=json.loads((D/'airframe/layout.json').read_bytes())['groups']['Fuselage-'+own]
        M=np.array([[1,0,0],[0,0,-s],[0,s,0]])
        for fn in ('Exterior-trial.3mf','reload.3mf'):
            world=(project_volume(D/'airframe'/fn,own)-lay['offset'])@M
            actual[own+':'+fn]=shared_edge(world,e,limit)
    assert all(v is not None for v in actual.values()),actual
    # An unconnected near-coincident face pair must not pass for a shared edge.
    copied=N['L'].t[actual['L']['native_faces']].copy();copied[1,:,2]+=.00001
    assert shared_edge(copied,edge,limit) is None
    d=packed(F/'aircraft-run8/partial-kit3/airframe/Exterior-trial.3mf',F/'aircraft-run8/partial-kit3')
    dump(D/'downstream.json',dict(protected_postboolean=result,x2_exact_unchanged=int(tip.sum()),
         downstream_missing_controls=controls,x2_002mm_fault_rejected=True,nonshared_edge_control_rejected=True,
         construction_witness_on_issued_triangles=actual,donor_packed_for_comparison=d))
    print('post-Boolean protected world/bed surfaces',result,'x2 same coords',tip.sum())
    print('SHARED EDGE, actual native and packed', {k:float(v['dihedral_deg']) for k,v in actual.items()},'limit',limit)
    print('NEGATIVE CONTROL OK removed native faces',controls,'x2 .020 mm shift; nonshared edge rejected')
if __name__=='__main__':audit(*(Path(p) for p in sys.argv[1:]))
