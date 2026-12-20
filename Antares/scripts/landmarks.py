import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_fill_holes, binary_closing, distance_transform_edt
from rear_metrics import m, data, m2, extract, HERE

def image(r,c,which):
    h,w=r['obj'].shape
    if which=='photo':
        p=m.REF/'photos'/c['image']
    else:
        p=HERE.parent/'base/renders'/f'cur_{c["view"]}_{which}.png'
    return Image.open(p).convert('RGB').resize((w,h))

def grid(view,box,name):
    r,c,l=data(view,'cur')
    u0,v0,u1,v1=box
    a,b=(u1-u0)*2,(v1-v0)*2
    I=Image.new('RGB',(2*a,b+24),'white')
    d=ImageDraw.Draw(I)
    for off,which in [(0,'photo'),(a,'green')]:
        I.paste(image(r,c,which).crop(box).resize((a,b)),(off,24))
        for u in range(0,1000,20):
            if u0<=u<u1:
                d.text((off+(u-u0)*2,4),str(u),fill='black')
                for v in range(0,750,10):
                    if v0<=v<v1:
                        x=off+(u-u0)*2; y=(v-v0)*2+24
                        d.line((x-2,y,x+2,y),fill='cyan',width=1)
                        if u==20*int(np.ceil(u0/20)): d.text((x,y),str(v),fill='cyan')
    I.save(HERE/f'{view}-{name}-grid.jpg',quality=88)

def setup(view,tag='cur'):
    r,c,l=data(view,tag)
    obj=r['obj']; h,w=obj.shape
    names=r['names']; hit=obj>=0
    O=np.where(hit,obj,len(names)); X=r['xyz']
    dd=np.linalg.norm(X-r['eye'],axis=2)
    ij=distance_transform_edt(~hit,return_distances=False,return_indices=True)
    scale=dd[tuple(ij)]/float(r['F'])
    def objmask(*names_):
        return np.array([n in names_ for n in names]+[False])[O]
    return r,c,l,objmask,scale

def roof():
    for view in ['photo-side','photo-front']:
        r,c,l,ob,S=setup(view)
        X,Y,Z=r['xyz'].transpose(2,0,1)
        q=m.edge_rows(ob('body')&(Z>38))
        T=l['roof']
        A=np.asarray(T['pts'])*q.shape[0]/q.shape[0]*1000/c['width']
        print('ROOF-OUTLINE',view,m2(r,c,T,q))
        for u in np.linspace(A[0,0]+2,A[-1,0]-2,9).astype(int):
            v=np.interp(u,A[:,0],A[:,1])
            rmod=q[np.argmin(abs(q[:,0]-u)),1]
            jj,ii=int(rmod),u
            print('roof-stn',u,round(v,2),rmod,round((v-rmod)*S[jj,ii],3),np.round(r['xyz'][jj,ii],2))
        side=-1 if r['eye'][1]<0 else 1
        trim=ob('dlo_chrome')&(Y*side>0)
        print('DLO-corrected',view, m2(r,c,l['dlo_L' if side<0 else 'dlo_R'],m.boundary(trim)))
        if view=='photo-side':
            T=l['dlo_L']; P=np.array(T['pts'])*1000/c['width']
            top=m.edge_rows(trim); bot=m.edge_rows(trim,False)
            print('BELT-OUTER-TRIM',m2(r,c,l['belt_L'],bot))
            for branch,ids,B in [('upper',np.arange(5,22),top),('waist',np.arange(0,6),bot)]:
                Q=P[ids]; ix=np.argsort(Q[:,0]); Q=Q[ix]
                for u in np.linspace(Q[0,0]+8,Q[-1,0]-8,13).astype(int):
                    v=np.interp(u,Q[:,0],Q[:,1])
                    u0=int(B[np.argmin(abs(B[:,0]-u)),0])
                    v0=int(B[np.argmin(abs(B[:,0]-u)),1])
                    print('DLO-stn',branch,u,round(v,1),(u0,v0),round((v-v0)*S[v0,u0],3),
                          np.round(r['xyz'][v0,u0],2))
            P*=1
            filling=Image.new('L',r['obj'].shape[::-1])
            ImageDraw.Draw(filling).polygon([tuple(a) for a in P],fill=255)
            inside=np.asarray(filling)>0
            mask=inside & (np.arange(inside.shape[0])[:,None]>217)&(np.arange(inside.shape[0])[:,None]<265)
            who,counts=np.unique(r['obj'][mask],return_counts=True)
            lab=r['names']
            print('DLO-occlusion',int(mask.sum()),[(str(lab[k]) if k>=0 else 'background',int(n)) for k,n in zip(who,counts)])

def sample_rear():
    # Vertical rows in 1000px full-frame coordinates (top, tier1, tier2, bottom) read on raw images
    # at a column clear of a lens side edge; these are projected, not rectified tier depths.
    stations={
        'photo-rear-left':[(720,[348,374,410,450]),(760,[342,369,407,440])],
        'photo-rear-right':[(510,[324,352,389,420])],
        'silver-rear-left':[(775,[335,354,381,399])],
        'white-1':[(800,[372,395,425,447])],
        'white-2':[(590,[358,382,420,444])],
        'white-3':[(580,[354,381,420,444])],
        'white-5':[(310,[279,348,439,499])],
    }
    for view,rows in stations.items():
        r,c,l,ob,S=setup(view)
        asm,plate,pocket,panel,bar,bumper=extract(r,view,c,l)[2]
        X,Y,Z=r['xyz'].transpose(2,0,1)
        a=np.asarray(image(r,c,'photo')).astype(float)/255
        b=np.asarray(image(r,c,'green')).astype(float)/255
        print('REAR',view)
        for u,vs in rows:
            v0,v1,v2,v3=vs
            def smp(B,uu,vv):
                vals=np.median(B[vv-3:vv+4,uu-3:uu+4],axis=(0,1))
                return np.round(vals,3).tolist()
            vM=np.flatnonzero(asm[:,u]); vb=np.flatnonzero(bar[:,u])
            if len(vM)==0:
                print(u,'NO MODEL LENS HERE'); continue
            scl=S[vM[len(vM)//2],u]
            print(u,vs,'photo-mm',np.round(np.diff(vs)*scl,2),'RGB photo', [smp(a,u,x) for x in
                  [(v0+v1)//2,(v1+v2)//2,(v2+v3)//2]],'model-span u', [int(vM[0]),int(vM[-1])],
                  'model bar v',[(int(v), np.round([X[v,u],Y[v,u],Z[v,u]],2).tolist()) for v in vb],
                  'RGB model', [smp(b,u,x) for x in [(v0+v1)//2,(v1+v2)//2,(v2+v3)//2]],'mm/px',round(scl,4))

if __name__=='__main__':
    if sys.argv[-1]=='grids':
        grid('photo-side',(310,170,795,307),'roof')
        grid('photo-rear-left',(110,10,755,290),'roof')
        grid('photo-front',(90,86,715,305),'roof')
        grid('photo-rear-left',(635,235,946,482),'master')
        grid('photo-rear-right',(28,275,750,497),'right')
    else:
        roof()
        sample_rear()
