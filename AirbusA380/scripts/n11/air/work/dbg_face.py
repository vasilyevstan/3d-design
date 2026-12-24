import sys,numpy as np
sys.argv=["x","a0/cand","a0/cand","dbg"]
src=open("work/a0_gates.py").read(); src=src[:src.index("# ---------------- skin step")]
exec(src)
gf=Ff[:,2].max()-Ff[:,2]; o=np.argsort(-gf)[:25]
print(np.c_[Ff[o],gf[o]].round(3)); print("n>0.1",(gf>.1).sum(),"of",len(gf))
ga=Fa[:,2]-Fa[:,2].min(); o=np.argsort(-ga)[:10]; print(np.c_[Fa[o],ga[o]].round(3)); print("aft n>0.1",(ga>.1).sum(),"of",len(ga))
