"""Layer-conformed nose hub recesses from lead §12.10, in bed millimetres."""
import math
import manifold3d as m

def dish_table(rotor,w,kind,delta=0.):
    straight=[.128,.356,.497,.588,.631,.646,.646,.646,.628,.588,.497,.356,.128]
    c=straight.copy();leg=[0.]*13
    if kind=="Bd":
        c[3:10]=[.4901,.5557,.5905,.5998,.5849,.5437,.4693]
        leg[3:10]=[.2228,.2022,.1904,.1811,.1960,.2112,.2436]
    if kind=="S1-W":c[3:10]=[.594,.655,.676,.676,.676,.655,.594]
    for i in range(3,10):
        if kind=="Bd":leg[i]+=delta
        else:c[i]+=delta
    face=(w["pitch"]+w["width"])/2;h=w["axis_origin"][2];rows=[]
    for side in (-1,1):
        tool=m.Manifold()
        for i,(r,l) in enumerate(zip(c,leg)):
            k=i+8;z=.20+.12*(k-2)
            p=[(-r,face-.30),(r,face-.30),(r,face-l),(r+l,face), (r+l,face+.02),(-r-l,face+.02),(-r-l,face),(-r,face-l)]
            cutter=m.CrossSection([p]).extrude(.121).translate((0,0,z-.0005))
            tool+=cutter
            if side==1:rows.append(dict(layer=k,c=r,L=l))
        # Ruled floor disc must be contained at depth >=0.26.
        tool+=m.Manifold.cylinder(.04001,.60,.60,120).rotate((-90,0,0)).translate((0,face-.30,h))
        rotor-=tool if side==1 else tool.mirror((0,1,0))
    return rotor,rows
