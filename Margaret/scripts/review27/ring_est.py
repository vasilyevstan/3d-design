import json, numpy as np
R=json.load(open("review27/seam_band.json")); S=2.5
def o(x,z):
    zs=[S+k for k in range(-3,4)]; v=[R[str(k)][str(x)][0] if R[str(k)][str(x)] else np.nan for k in range(-3,4)]; return np.interp(z,zs,v)
def i(x,z):
    zs=[S+k for k in range(-3,4)]; v=[R[str(k)][str(x)][1] if len(R[str(k)][str(x)])>1 else np.nan for k in range(-3,4)]; return np.interp(z,zs,v)
for Dl,Du in ((1.5,1.5),(1.5,2.0),(2.0,2.0)):
    add=rem=0.0; L=0.0; lands=[]
    for x in range(-70,80,5):
        yg=o(x,S-Dl)-0.95; lands.append((x,round(o(x,S)-yg,2)))
        for z in np.linspace(S-Dl,S+Du,15):
            ii=i(x,z)
            if np.isnan(ii): continue
            d=ii-yg; (add:=add) 
            if d>0: add+=d*(Dl+Du)/15*5*2
            else: rem+=-d*(Dl+Du)/15*5*2
        L+=5*2
    ring=0.84*(Dl+Du-0.2)*(L+2*20+2*7)
    print(Dl,Du,"fill +%.2f cm3  cut -%.2f cm3  ring %.2f cm3  net %.2f g"%(add/1e3,rem/1e3,ring/1e3,1.24*(add-rem+ring)/1e3), "land@seam", lands[::3])
