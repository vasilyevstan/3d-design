"""PG: top-down deposition map and two first-layer enlargements, from plate 12."""
import hashlib
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from c38gates import R, TOWER, Z, data, parse, radii
from c38kit import BED, JOB, PG

NAVY,SLATE,TEAL,GOLD,AMBER = "#163044","#8296A8","#269886","#CB8542","#B64617"
DARK,SOFT,WHITE = "#3C5668","#F0F5F6","#FFFFFF"
S = 2


def paint(image,rows,xy,scale,ink,detail=False):
    d = ImageDraw.Draw(image)
    width = radii(rows)*scale*S
    starts = np.array(xy)
    ends = np.rint((rows[:,1:5].reshape(-1,2,2)-starts)*[scale,-scale]*S).astype(int)
    for (a,b,c,f),r in zip(ends.reshape(-1,4).tolist(),width):
        d.line((a,b,c,f),fill=ink,width=max(1,round(2*r)))
        if detail:
            for x,y in ((a,b),(c,f)):
                d.ellipse((x-r,y-r,x+r,y+r),fill=ink)
    if detail:
        for a,b,c,f in ends.reshape(-1,4).tolist():
            d.line((a,b,c,f),fill="#80C7B6" if ink==TEAL else SLATE,width=S)


def main(out):
    t,ids = data(out/JOB,12)
    assert hashlib.sha256(t.encode()).hexdigest()==PG
    paths,_,_ = parse(t,ids)
    canvas = Image.new("RGB",(1660*S,1100*S),WHITE)
    d = ImageDraw.Draw(canvas)
    def text(x,y,s,size,fill=NAVY,bold=False,anchor="lm"):
        face = "Arial Bold.ttf" if bold else "Arial.ttf"
        root = Path("/System/Library/Fonts/Supplemental")
        font = ImageFont.truetype(str(root/face) if (root/face).exists() else
                                  ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),size*S)
        d.text((x*S,y*S),s,font=font,fill=fill,anchor=anchor)
    def rect(x,y,w,h,**opts):
        d.rectangle((x*S,y*S,(x+w)*S,(y+h)*S),**opts)
    text(76,54,"PG   /   Plate 12",38,bold=True)
    text(410,56,"Both wings and both tailplanes",30,DARK)
    text(1590,56,"747-121    /    1:160",24,DARK,True,"rm")
    left,top,w = 80,126,896
    scale = w/256
    bed = Image.new("RGB",(w*S,w*S),SOFT)
    grid = ImageDraw.Draw(bed)
    for u in range(0,257,32):
        q = round(u*scale*S)
        grid.line((0,q,w*S,q),fill="#D5E1E5",width=S)
        grid.line((q,0,q,w*S),fill="#D5E1E5",width=S)
        text(left+q/S,top+w+23,str(u),18,DARK,anchor="mm")
        text(left-14,top+w-q/S,str(u),18,DARK,anchor="rm")
    for name,a in paths.items():
        if name==TOWER:
            paint(bed,a,(0,256),scale,GOLD)
        else:
            paint(bed,a[(a[:,R]>=3)&(a[:,Z]>.2)],(0,256),scale,SLATE)
            paint(bed,a[np.isin(a[:,R],[1,2])],(0,256),scale,GOLD)
            paint(bed,a[a[:,R]==0],(0,256),scale,TEAL)
            paint(bed,a[(a[:,R]>=3)&(a[:,Z]==.2)],(0,256),scale,NAVY)
    canvas.paste(bed,(left*S,top*S))
    rect(left,top,w,w,outline="#B3C7CE",width=2*S)
    for x,y,name in ((42,110,"Tail_R"),(122,112,"Tail_L"),(42,166,"PW-R"),
                     (42,22,"PW-L"),(213,235,"Prime tower")):
        text(left+x*scale,top+w-y*scale,name,22,NAVY,True,"mm")
    text(left+w/2,1077,"FRONT OF BED     /     mm",18,DARK,True,"mm")
    for x,y,label in [(89,95,"A"),(42,57,"B")]:
        px,py = left+x*scale,top+w-y*scale
        rect(px,py,8*scale,5*scale,outline=AMBER,width=3*S)
        text(px-(40 if label=="B" else 6),py+9,label,21,AMBER,True,"rm")
    text(1040,148,"Check layer 1",33,bold=True)
    text(1040,192,"Bed Z 0.20 mm, seen from above",23,DARK)
    for k,(obj,x,y,title,hint) in enumerate([
            ("Tail_L",87.,99.5,"A    Left tail  /  X89–97, Y90–95","Look for contact around the whole root."),
            ("Wing_L",37.,59.5,"B    Wing root  /  both sides","Expect a 0.22 mm gap. The root must hold.")]):
        a = paths[obj]
        q = a[a[:,Z]==.2]
        yy = 252+343*k
        text(1040,yy,title,25,NAVY,True)
        panel = Image.new("RGB",(552*S,210*S),SOFT)
        magnification = 21 if k==0 else 30
        paint(panel,q[q[:,R]==0],(x,y),magnification,TEAL,True)
        paint(panel,q[q[:,R]>=3],(x,y),magnification,NAVY,True)
        canvas.paste(panel,(1040*S,(yy+27)*S))
        text(1040,yy+273,hint,23,DARK)
    for j,(colour,title) in enumerate(((NAVY,"First-layer part"),(TEAL,"Brim"),
                                        (SLATE,"Higher layers"),(GOLD,"Supports and tower"))):
        x,y = 1040+(j%2)*270,953+47*(j//2)
        rect(x,y-10,20,20,fill=colour)
        text(x+32,y,title,21,DARK)
    text(1040,1053,"Packed paths, not a print photograph.",20,DARK)
    dst = out/BED
    dst.parent.mkdir(exist_ok=True)
    canvas.resize((1660,1100),Image.Resampling.LANCZOS).save(dst)
    print(dst,PG)


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
