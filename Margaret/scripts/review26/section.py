import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
B="/Users/stanvasilyev/.copilot/session-state/8c5066cc-857a-4e5b-8c5e-ea6ba2a01c4f/files/"
def stl(p):
    d=np.fromfile(p,dtype=np.uint8); n=int(np.frombuffer(d[80:84],np.uint32)[0])
    r=np.frombuffer(d[84:84+50*n].tobytes(),dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))
    return r['v'].astype(float)
def cut(T,X):
    s=T[:,:,0]-X; segs=[]
    for t,sv in zip(T,s):
        pts=[]
        for i,j in ((0,1),(1,2),(2,0)):
            if (sv[i]>0)!=(sv[j]>0):
                u=sv[i]/(sv[i]-sv[j]); p=t[i]+u*(t[j]-t[i]); pts.append(p[1:])
        if len(pts)==2: segs.append(pts)
    return segs
cols={"Upper_white":"#c8c8c8","Upper_teak":"#b07a3c","Upper_ink":"#1d2a4a"}
stations=[(50,"foredeck  x = +50 mm",10.0,(2,28),(15.0,19.4)),(-80,"cockpit sole  x = −80 mm",13.9,(2,24),(7.6,11.0))]
fig,ax=plt.subplots(2,2,figsize=(13,7.5))
for c,tag in enumerate(["v7t","v7u"]):
    M={k:stl(B+"yacht-build/%s/%s.stl"%(tag,k)) for k in cols}
    for r,(X,lab,Y,XL,ZL) in enumerate(stations):
        a=ax[r][c]
        for k,T in M.items():
            m=(T[:,:,0].min(1)<=X)&(T[:,:,0].max(1)>=X)
            a.add_collection(LineCollection(cut(T[m],X),colors=cols[k],linewidths=1.2,label=k.replace("Upper_","")))
        allz=[]
        for k,T in M.items():
            m=(T[:,:,0].min(1)<=X)&(T[:,:,0].max(1)>=X)
            for p,q in cut(T[m],X):
                if (p[0]-Y)*(q[0]-Y)<=0 and p[0]!=q[0]:
                    allz.append(p[1]+(Y-p[0])/(q[0]-p[0])*(q[1]-p[1]))
        allz=sorted(allz); top=allz[-1]; bot=[z for z in allz if z<top-0.3][-1]
        bot=max([z for z in allz if top-2.5<z<top-0.3]) if False else min([z for z in allz if top-2.5<z])
        a.annotate("",xy=(Y,top),xytext=(Y,bot),arrowprops=dict(arrowstyle="<->",color="red",lw=1.2))
        a.text(Y+0.4,(top+bot)/2,"%.2f mm"%(top-bot),color="red",fontsize=11,va="center")
        a.set_aspect("equal"); a.autoscale(); a.set_xlim(*XL)
        a.set_title("%s — %s"%(tag,lab),fontsize=11); a.grid(alpha=.25)
        a.set_ylim(*ZL)
        a.set_xlabel("y (mm)"); a.set_ylabel("z (mm)")
ax[0][0].legend(loc="lower left",fontsize=9)
fig.suptitle("Margaret — deck cross-sections, v7t (0.8 mm deck) vs v7u (1.12 mm deck)",fontsize=13)
fig.tight_layout(); fig.savefig(B+"review26/deck_section.png",dpi=110)
print("ok")
