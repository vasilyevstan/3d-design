import numpy as np, json
B="yacht-build/v7u/"
def stl(p):
    d=np.fromfile(B+p,dtype=np.uint8); n=int(np.frombuffer(d[80:84],np.uint32)[0])
    return np.frombuffer(d[84:84+50*n].tobytes(),dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))['v'].astype(float)
T=np.concatenate([stl(p+".stl") for p in ("Lower_blue_strut","Lower_white","Lower_ink","Upper_white")])
def segs(z):
    s=T[:,:,2]-z; out=[]
    for i,j in ((0,1),(1,2),(2,0)):
        m=(s[:,i]>0)!=(s[:,j]>0); u=s[m,i]/(s[m,i]-s[m,j])
        out.append((m,T[m,i]+u[:,None]*(T[m,j]-T[m,i])))
    pts={}
    for m,p in out:
        for k,idx in enumerate(np.nonzero(m)[0]): pts.setdefault(idx,[]).append(p[k,:2])
    return np.array([v for v in pts.values() if len(v)==2])
res={}
for dz in (-3,-2,-1,0,1,2,3):
    z=2.5+dz+1e-3; S=segs(z); row={}
    for x in range(-95,100,5):
        a,b=S[:,0,0]-x,S[:,1,0]-x; m=(a*b)<0
        y=S[m,0,1]+(S[m,1,1]-S[m,0,1])*(-a[m])/(b[m]-a[m]); y=np.sort(y[y>0])[::-1]
        row[x]=[round(v,2) for v in y[:3]]
    res[dz]=row
xs=list(range(-95,100,5))
print("x    "+" ".join("%6d"%x for x in xs))
for dz in res: print("o%+d  "%dz+" ".join("%6s"%(res[dz][x][0] if res[dz][x] else "-") for x in xs))
for dz in res: print("i%+d  "%dz+" ".join("%6s"%(res[dz][x][1] if len(res[dz][x])>1 else "-") for x in xs))
json.dump(res,open("review27/seam_band.json","w"))
