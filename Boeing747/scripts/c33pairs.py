"""Assemble the diagnostic pairs and the registered front-view comparison."""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
import numpy as np

out,page=map(Path,sys.argv[1:])
font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf",32)
grey=(20,37,52)
panels={}
for name,record in json.loads((out/"matched-cameras.json").read_text()).items():
    panels[name]=[Image.open(out/f"{name}-{tag}.png").convert("RGB") for tag in ("before","after")]
    assert all(list(a.size)==record["size"] for a in panels[name])

# Same grid registration as c32overlay.py, keeping before and after
# side-by-side and the same physical crop on both.
if "03-front" in panels:
    scan=Image.open(page).convert("L")
    assert scan.size==(2832,3685)
    ink=np.asarray(scan)<100
    x=np.arange(800,1530)
    z=np.arange(2493,2519)
    sel=abs(x-1160)>155
    y=np.average(np.broadcast_to(z[:,None],(len(z),len(x))),weights=ink[np.ix_(z,x)],axis=0)
    m,b=np.polyfit(x[sel],y[sel],1)
    cx=np.arange(1154,1167)
    cy=np.arange(2378,2432)
    xc=np.average(np.broadcast_to(cx,(len(cy),len(cx))),weights=ink[np.ix_(cy,cx)],axis=1)
    x0=np.median(xc+(cy-2508)*m)
    y0=x0*m+b
    w,h=2000,920
    sx,sy=np.array([34.170,33.826])/9.525*140/w
    cx,cy=w/2,h/2+28*w/140
    tr=(sx,-m*sy,x0-cx*sx+cy*m*sy,m*sx,sy,y0-cy*sy-cx*m*sx)
    plate=scan.transform((w,h),Image.Transform.AFFINE,tr,Image.Resampling.BILINEAR)
    panels["03-p28"]=[Image.composite(Image.new("RGB",(w,h),"#ed5c1f"),model,
                       plate.point(lambda v:int(.74*(255-v)))) for model in panels["03-front"]]
    for tag,img in zip(("before","after"),panels["03-p28"]):
        img.save(out/f"03-p28-{tag}.png")
    (out/"p28-registration.json").write_text(json.dumps(dict(affine=tr,ground_rms_mm=np.std(y-x*m)/sy*140/w,
                                                            drawing_uncertainty_mm=.60),indent=1))


def sheet(names,width,file):
    h=[round(width*panels[n][0].height/2000) for n in names]
    bar=max(30,width//19)
    s=Image.new("RGB",(width*2+4,sum(h)+bar*len(names)),grey)
    draw=ImageDraw.Draw(s)
    f=font.font_variant(size=int(bar*.52))
    y=0
    for n,height in zip(names,h):
        for i,(im,label) in enumerate(zip(panels[n],("C32  /  5a2a2c6","C33  /  F1d"))):
            x=i*(width+4)
            desc=n[3:].replace("p28","D6-58326 p.28  ·  ±0.6 mm")
            draw.text((x+bar//3,y+bar//6),f"{label}     |     {desc}",font=f,fill="white")
            s.paste(im.resize((width,height),Image.Resampling.LANCZOS),(x,y+bar))
        y+=bar+height
    s.save(out/file,quality=94,subsampling=0)


for hand in ("","-R"):
    sheet([v+hand for v in ["04-under","04-low","04-stand"]],1320,"04-underside"+hand+".jpg")
    sheet([v+hand for v in ["06-root","06-aft","06-lamp"]],1540,"06-root"+hand+".jpg")
    sheet([v+hand for v in ["09-wide","09-close"]],1540,"09-rear"+hand+".jpg")
sheet(["10-cheek","10-cheek-R"],1540,"10-cheek.jpg")
sheet(["04-under","04-low","06-aft","09-wide","09-close","10-cheek"],490,"preview.jpg")
if "03-front" in panels:
    sheet(["01-owner","02-side","03-p28","05-rear"],1320,"matched.jpg")
    sheet(["07-table-front","07-table-low","08-plan","08-high"],1320,"07-08-table.jpg")
    sheet(["01-owner","10-cheek","11-fairing","09-close"],550,"inspection.jpg")
    for width,filename in ((1200,"11-fairing.jpg"),(490,"11-preview.jpg")):
        h=round(width*1080/2000)
        bar=width//18
        s=Image.new("RGB",(3*width+8,2*(h+bar)),grey)
        draw=ImageDraw.Draw(s)
        for j,n in enumerate(("11-fairing","11-fairing-R")):
            y=j*(h+bar)
            for i,(tag,label) in enumerate(zip(("before","F1c","after"),("C32   /   5a2a2c6","C33   /   F1c","C33   /   F1d"))):
                x=i*(width+4)
                im=Image.open(out/f"{n}-{tag}.png")
                assert im.size==(2000,1080)
                draw.text((x+bar//3,y+bar//6),f"{label}    |    Fairing nose   {'LR'[j]}",font=font.font_variant(size=bar//2),fill="white")
                s.paste(im.resize((width,h),Image.Resampling.LANCZOS),(x,y+bar))
        s.save(out/filename,quality=95,subsampling=0)
