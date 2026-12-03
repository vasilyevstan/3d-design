"""Original station comparison using selected dimensions, not a copied Boeing drawing."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


views=Path(sys.argv[1])/"views"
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
        (views/f"{p}.png").unlink()


if (views/"gear-mechanism-body.png").exists():
    panels("gear-mechanism",(("gear-mechanism-body","Body gear: torque-link knee pin boss"),
                             ("gear-mechanism-wing","Wing gear: torque-link knee pin boss"),
                             ("gear-mechanism-nose","Nose leg: steering-collar lugs")))
if (views/"stand-front-head.png").exists():
    panels("stand-front",(("stand-front-head","Head-on: the swan-neck leg behind the nose"),
                          ("stand-front-port","Front-low, port camera"),
                          ("stand-front-stbd","Front-low, starboard camera")))
if (views/"tail-side.png").exists():
    panels("tail-cone",(("tail-side","Tail cone, side"),("tail-rear34","Rear three-quarter"),
                        ("tail-rear","APU exhaust bore"),("tail-below34","From below")))
if (views/"before-front-low.png").exists():
    panels("before-after",(("before-front-low","c18: cradle"),("after-front-low","c19: keyed peg, swan-neck leg"),
                           ("before-tail-rear34","c18: tail cone"),("after-tail-rear34","c19: tail cone")))
