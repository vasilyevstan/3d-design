import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
B="yacht-build/v7u/"
def stl(p):
    d=np.fromfile(B+p,dtype=np.uint8); n=int(np.frombuffer(d[80:84],np.uint32)[0])
    return np.frombuffer(d[84:84+50*n].tobytes(),dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))['v'].astype(float)
def segs(T,z):
    s=T[:,:,2]-z; P=[]
    for i,j in ((0,1),(1,2),(2,0)):
        m=(s[:,i]>0)!=(s[:,j]>0); u=s[m,i]/(s[m,i]-s[m,j]); P.append((np.nonzero(m)[0],T[m,i]+u[:,None]*(T[m,j]-T[m,i])))
    d={}
    for idx,p in P:
        for k,t in enumerate(idx): d.setdefault(t,[]).append(p[k,:2])
    return np.array([v for v in d.values() if len(v)==2])
lo=np.concatenate([stl(p+".stl") for p in ("Lower_blue_strut","Lower_white","Lower_ink")]); up=stl("Upper_white.stl")
fig,ax=plt.subplots(3,1,figsize=(22,15))
for a,(T,z,t) in zip(ax,((lo,2.45,"lower half seam face z 2.45"),(up,2.55,"upper half seam face z 2.55"),(up,5.0,"upper half z 5.0"))):
    a.add_collection(LineCollection(segs(T,z),lw=0.6,color="k")); a.set_aspect("equal"); a.autoscale(); a.set_title(t); a.grid(alpha=.3)
    a.set_xticks(range(-100,105,5))
plt.tight_layout(); plt.savefig("review27/seam_map.png",dpi=80)
