"""Original station comparison using selected dimensions, not a copied Boeing drawing."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


views=Path(sys.argv[1])/"views"
if "--c37" in sys.argv:
    from c37views import sheets
    sheets(views.resolve().parent)
    raise SystemExit(0)
im=Image.open(views/"profile.png").convert("RGB")
w,h=im.size
fig=Image.new("RGB",(w,h+100),"#263342")
fig.paste(im,(0,65))
d=ImageDraw.Draw(fig)


def font(size):
    return ImageFont.truetype("Helvetica.ttc",size)


d.text((23,13),"747-121(SF)   /   side elevation",font=font(25),fill="#f3f1e9")
d.text((w-480,20),"MODEL 200 mm     /     BOEING D6-58326, FIG 2.2.1",font=font(15),fill="#c9d6db")
def xy(x,z):
    return (w/2+(x-100)*w/214,65+h/2-(z-27)*w/214)


# A sparse reference envelope, read independently from the classic side
# elevation's grid. The -300's alternate upper-deck line is excluded.
landmarks=[(0,16.2),(14,24.9),(22.5,28.2),(33.5,29.0),(46.5,28.4),(62.5,25.8),
           (76,25.4),(125,25.3),(149,25.5),(158,28.4),(188.2,54.1),(199,54.1)]
p=[xy(*q) for q in landmarks]
d.line(p,fill="#58c5b5",width=2)
for x,y in p:
    d.ellipse((x-3,y-3,x+3,y+3),outline="#d7f0e2",width=2)
for x,label in ((21.94,"Nose gear"),(150.2,"Fin root")):
    y=3.0 if x<50 else 24.9
    px,py=xy(x,y)
    d.line([(px,py),(px+11,py+25),(px+76,py+25)],fill="#efc68b",width=2)
    d.text((px+16,py+28),label,font=font(16),fill="white")
d.text((23,h+69),"Teal: approximate reference contour landmarks. White: exported model. Ground attitude and grid readings are approximate.",
       fill="#d9e3e3",font=font(16))
fig.save(views/"reference-stations.png")
im=Image.open(views/"assembly.png").convert("RGB")
d=ImageDraw.Draw(im)
for (text,x,y),(tx,ty) in zip(json.loads((views.parent/"assembly-labels.json").read_text()),
                              ((28,145),(1120,425),(1015,690),(30,815),(996,835),(660,901))):
    f=font(19)
    size=d.textbbox((0,0),text,font=f)
    width=size[2]+20
    tx=min(tx,im.width-width-12)
    d.line([(x,y),(tx+width/2,ty+15)],fill="#d0dfdf",width=2)
    d.ellipse((x-4,y-4,x+4,y+4),fill="#8dd2bd")
    d.rounded_rectangle((tx,ty,tx+width,ty+32),radius=6,fill="#283845",outline="#69898a")
    d.text((tx+10,ty+4),text,font=f,fill="white")
im.save(views/"assembly-guide.png")


def panels(name,parts):
    # Side-by-side captioned panels; the single-panel renders are not kept.
    ims=[Image.open(views/f"{p}.png").convert("RGB") for p,_ in parts]
    h=max(i.height for i in ims)
    fig=Image.new("RGB",(sum(i.width for i in ims)+6*(len(ims)-1),h+46),"#263342")
    x=0
    d=ImageDraw.Draw(fig)
    for i,(p,caption) in zip(ims,parts):
        fig.paste(i,(x,46))
        d.text((x+16,12),caption,font=font(20),fill="#f3f1e9")
        x+=i.width+6
    fig.save(views/f"{name}.png")
    for p,_ in parts:
        if p.startswith("after-"):        # C28: keep the C28 singles (owner, underside, front/nose gear) for the README
            (views/f"{p}.png").replace(views/f"{p[6:]}.png")
        else:
            (views/f"{p}.png").unlink()


pts=views.parent/"nose-plan-points.json"
if pts.exists():
    im=Image.open(views/"nose-plan.png").convert("RGB")
    d=ImageDraw.Draw(im)
    for x,y,u,v in json.loads(pts.read_text()):
        px,py=u*im.width,(1-v)*im.height
        d.ellipse((px-5,py-5,px+5,py+5),outline="#58c5b5",width=3)
    d.text((20,16),"Nose plan x 0-35: teal rings are the ACAP plan half-breadths (x 3-23)",font=font(20),fill="#f3f1e9")
    im.save(views/"nose-plan.png")
if (views/"stand-front-head.png").exists():
    panels("stand-front",(("stand-front-head","Head-on: the swan-neck leg behind the nose"),
                          ("stand-front-port","Front-low, port camera"),
                          ("stand-front-stbd","Front-low, starboard camera")))
if (views/"tail-side.png").exists():
    panels("tail-cone",(("tail-side","Tail cone, side"),("tail-rear34","Rear three-quarter"),
                        ("tail-rear","APU exhaust bore"),("tail-below34","From below")))
if (views/"gear-mechanism-body.png").exists():
    panels("gear-mechanism",(("gear-mechanism-body","Body gear: torque-link web, knee pin boss"),
                             ("gear-mechanism-wing","Wing gear: torque-link web, knee pin boss"),
                             ("gear-mechanism-nose","Nose leg: steering collar and lugs")))
if (views/"after-nose-owner.png").exists():
    for k in ("nose-owner","nose-context","gear-side"):
        Image.open(views/f"after-{k}.png").save(views/f"{k}.png")
    for k in ("nose-owner","nose-context"):
        if (views/f"before-{k}.png").exists():
            Image.open(views/f"before-{k}.png").save(views/f"{k}-c20.png")
if (views/"nose-owner-c20.png").exists():
    for k in ("nose-owner","nose-owner-c20"):
        Image.open(views/f"{k}.png").save(views/f"_{k}.png")
    panels("nose-before-after",(("_nose-owner-c20","c20 nose, owner angle"),("_nose-owner","c21 nose (V5), owner angle")))
prof=json.loads((views.parent/"geometry.json").read_text()).get("nose_profile")
if prof:
    # Seam-plane crown and chin x0-35 against ACAP p28 (ACAP-M, binding, with the
    # +-0.30 band) and the crown-aligned registration (C-A, crown only).
    ACAP_C={1:16.90,2:17.55,5:19.40,8:21.26,10:22.30,12:23.42,16:26.25,23:27.35}
    ACAP_K={1:14.36,2:13.54,5:11.83,8:10.57,10:9.75,12:9.08,16:8.20,23:7.08,32:6.26}
    CA_C={0:15.61,1:16.84,2:17.44,5:19.31,8:21.18,10:22.22,12:23.34}
    W,H=1400,820
    im=Image.new("RGB",(W,H),"#263342")
    d=ImageDraw.Draw(im)
    def P(x,z):
        return 90+x*(W-130)/35,H-70-(z-5)*(H-150)/24
    for z in range(6,30,2):
        d.line([P(0,z),P(35,z)],fill="#34475a")
        d.text((P(0,z)[0]-40,P(0,z)[1]-9),str(z),font=font(15),fill="#9fb3bd")
    for x in range(0,36,5):
        d.line([P(x,5),P(x,29)],fill="#34475a")
        d.text((P(x,5)[0]-8,H-60),str(x),font=font(15),fill="#9fb3bd")
    for key in ("crown","keel"):
        pts=sorted((float(x),z) for x,z in prof[key].items() if float(x)<=35)
        # The chin ray enters the nose-gear seat at x 20.5-23.6: gap, pre-cut x23 dot.
        for part in ([p for p in pts if p[0]<20.5],[p for p in pts if p[0]>23.6]) if key=="keel" else (pts,):
            d.line([P(x,z) for x,z in part],fill="#f3f1e9",width=3)
    if "chin_x23_precut" in prof:
        a,b=P(23,prof["chin_x23_precut"])
        d.ellipse((a-4,b-4,a+4,b+4),fill="#f3f1e9")
    for ref in (ACAP_C,ACAP_K):
        for x,z in ref.items():
            (a,b),(_,c)=P(x,z-.30),P(x,z+.30)
            d.line([(a,b),(a,c)],fill="#58c5b5",width=3)
            d.ellipse((a-5,P(x,z)[1]-5,a+5,P(x,z)[1]+5),outline="#58c5b5",width=3)
    for x,z in CA_C.items():
        a,b=P(x,z)
        d.rectangle((a-4,b-4,a+4,b+4),outline="#efc68b",width=2)
    d.text((20,14),"Nose side profile x 0-35 (seam plane, aircraft mm): white = model crown and chin",font=font(22),fill="#f3f1e9")
    d.text((20,44),"Teal rings and bars: ACAP p28 ACAP-M with the +-0.30 gate band. Amber squares: crown-aligned (C-A) crown and pole.",
           font=font(16),fill="#d9e3e3")
    d.text((20,H-30),"x: mm aft of the nose; z: mm above the datum. Chin gap x 20.5-23.6 = nose-gear seat (dot: pre-cut chin at x 23).",font=font(15),fill="#9fb3bd")
    im.save(views/"nose-profile.png")
if (views/"after-gear-side.png").exists():
    Image.open(views/"after-gear-side.png").save(views/"gear-side.png")
if (views/"before-owner.png").exists():
    # C27 D-4.5(4): C21 (default) vs C27 (opt-in) at matched cameras
    rows=[]
    # C28: C27 (white, parked pose) vs C28 (airborne pose, black tyres) at matched cameras; owner's angle first.
    for k,label in (("owner","owner's angle, on the stand"),("underside","3/4 underside, on the stand"),
                    ("front-gear","gear from ahead"),("nose-gear","nose gear close-up"),("gear-side","main gear side, x 79-105")):
        panels(f"row-{k}",((f"before-{k}",f"C27 (static, white tyres): {label}"),(f"after-{k}",f"C28 (airborne, black tyres): {label}")))
        rows.append(Image.open(views/f"row-{k}.png"))
        (views/f"row-{k}.png").unlink()
    W=max(r.width for r in rows)
    fig=Image.new("RGB",(W,sum(r.height for r in rows)+6*(len(rows)-1)),"#263342")
    y=0
    for r in rows:
        fig.paste(r,(0,y))
        y+=r.height+6
    fig.save(views/"before-after.png")


# ---- C27 gate S01 (R5 5f): model keel at X 125-190 on the p028 side registration, +-0.6 of the R5 keel targets ----
import glob
import os
import numpy as np

S01_KEEL={125:6.3,130:6.8,135:7.55,140:8.5,145:9.4,150:10.6,160:12.9,170:15.2,180:17.6,185:18.75,190:19.95}
SHAPE=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_c27/shape")


def stl_tris(paths):
    out_=[]
    for p in paths:
        with open(p,"rb") as f:
            f.seek(84)
            out_.append(np.fromfile(f,np.dtype([("n","<f4",3),("v","<f4",(3,3)),("a","<u2")]))["v"].astype(float))
    return np.concatenate(out_)


def keel_at(tris,xs,ys=(-.05,.05)):
    # Section the fuselage mesh at y = +-0.05; the lowest section z spanning each X.
    res={}
    for yc in ys:
        d=tris[:,:,1]-yc
        cross=(d.min(1)<0)&(d.max(1)>0)
        T,D=tris[cross],d[cross]
        segs=[]
        for k in range(3):
            a,b=T[:,k],T[:,(k+1)%3]
            da,db=D[:,k],D[:,(k+1)%3]
            m=(da*db)<0
            t=np.where(m,da/np.where(m,da-db,1),0)
            segs.append(np.where(m[:,None],a+(b-a)*t[:,None],np.nan))
        S=np.stack(segs,1)                                    # n x 3 x 3, two valid points per triangle
        P=[S[i][~np.isnan(S[i][:,0])][:2] for i in range(len(S))]
        P=np.array([p for p in P if len(p)==2])
        for x in xs:
            x0,x1=P[:,0,0],P[:,1,0]
            m=(np.minimum(x0,x1)<=x)&(np.maximum(x0,x1)>=x)&(np.abs(x1-x0)>1e-9)
            t=(x-x0[m])/(x1[m]-x0[m])
            z=P[m,0,2]+(P[m,1,2]-P[m,0,2])*t
            if len(z):
                res[x]=min(res.get(x,9e9),float(z.min()))
    return res


def s01(stl_dir):
    tris=stl_tris(sorted(glob.glob(str(Path(stl_dir)/"Fuselage_*.stl"))))
    k=keel_at(tris,list(S01_KEEL))
    dev={x:round(k[x]-t,3) for x,t in S01_KEEL.items() if x in k}
    return tris,k,dev


out=Path(sys.argv[1])
# C30: kit STLs are the build frame x S; S01 targets are build-frame, so S01 reads the run base build (C30_S01_STL).
tris,keel,dev=s01(Path(os.environ.get("C30_S01_STL",out/"stl")))
# C29: the C27 shape folder is gone; the control is the same pre-C27 origin/main body (git 0134ba8^ = 626d075, Fuselage STLs
# extracted unchanged), path overridable with C29_S01_CTL.
_s01c=Path(os.environ.get("C29_S01_CTL","/Volumes/BigMac_Ext/copilot_tmp/boeing747_c29/ref_s01/stl"))
_,_,dev0=s01(_s01c if _s01c.exists() else SHAPE/"origin_main/Boeing747/stl")
ok=len(dev)==len(S01_KEEL) and max(map(abs,dev.values()))<=.6
ctl=max(abs(v) for x,v in dev0.items() if 150<=x<=190)
print(f"S01 keel X 125-190 vs R5 targets: max |dev| {max(map(abs,dev.values())):.3f} (<=0.60) {dev}")
print(f"S01 control origin/main: X 150-190 max |dev| {ctl:.3f} {dev0} -> {'fails' if ctl>.6 else 'PASSES'}")
if ctl<=.6:
    raise SystemExit("S01 CONTROL PASSES (must fail)")
print("NEGATIVE CONTROL OK: S01 origin/main keel fails")
(out/"s01.json").write_text(json.dumps(dict(dev=dev,control=dev0,keel=keel),indent=1))
# Overlay image: p028 side crop, same registration as make_acap_overlays.py (sx 9.2835, sz 0.990385 sx, nose X 584.5,
# ground Y 2189.5), model airframe outline red, keel targets teal, measured keel white.
pg=SHAPE/"acap_pages/p028_deskewed.png"
if pg.exists():
    sx=(2441.2-584.5)/200.0
    sz=sx*.990385
    x0,y0,x1,y1=520,1620,2520,2260
    bg=np.array(Image.open(pg).convert("L"))[y0:y1,x0:x1].astype(float)
    rgb=np.clip(np.stack([bg]*3,-1)*.85+38,0,255).astype(np.uint8)
    im=Image.fromarray(rgb)
    mask=Image.new("L",im.size,0)
    md=ImageDraw.Draw(mask)
    air=[p for k in ("Fuselage","Wing","Engine") for p in glob.glob(str(out/"stl"/f"{k}_*.stl"))]
    A=stl_tris(air)
    U=584.5+A[:,:,0]*sx-x0
    V=2189.5-A[:,:,2]*sz-y0
    for i in range(len(A)):
        md.polygon([(U[i,j],V[i,j]) for j in range(3)],fill=255)
    from scipy.ndimage import binary_dilation,binary_erosion
    m=np.array(mask)>127
    o=binary_dilation(m,iterations=2)&~binary_erosion(m)
    arr=np.array(im)
    arr[m]=(arr[m]*.82+np.array([255,50,50])*.18).astype(np.uint8)
    arr[o]=(235,10,10)
    im=Image.fromarray(arr)
    d=ImageDraw.Draw(im)
    for x,t in S01_KEEL.items():
        u,v=584.5+x*sx-x0,2189.5-t*sz-y0
        d.line([(u,v-.6*sz),(u,v+.6*sz)],fill=(40,200,180),width=3)
        d.ellipse((u-6,v-6,u+6,v+6),outline=(40,200,180),width=3)
        if x in keel:
            v2=2189.5-keel[x]*sz-y0
            d.ellipse((u-3,v2-3,u+3,v2+3),fill=(255,255,255))
    d.rectangle([8,8,1500,38],fill=(255,255,255))
    d.text((14,15),f"S01: ACAP 2.2.1 side vs C27 airframe (red). Teal: R5 keel targets +-0.6 mm; white: model keel. "
                   f"max |dev| {max(map(abs,dev.values())):.2f} mm",fill=(0,0,0))
    im.save(views/"overlay-p028-side.png")
if not ok:
    raise SystemExit(f"S01 FAILED: {dev}")
print("S01 PASS")
