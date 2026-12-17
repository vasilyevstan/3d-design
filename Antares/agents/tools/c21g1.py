"""c21 G1, silver read (ruling-c21 item 1): mean 8-bit luminance in the flattened glance palette renders.
  photo-side: wheel face annulus 0.35-0.55 R round the projected FL / RL axles; door box at (-5, -27.5, 20) +-20 px.
  photo-front: near headlamp box px u1900-2150 x v1330-1440.
PASS: wheel/door >= 4.3 at both near wheels AND door 40 +- 4 AND lamp >= 175.
  python3 c21g1.py <glance dir> [label] [out.json]"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare as C
REF = HERE.parent / "ref"


def lum(p):
    return np.asarray(Image.open(p).convert("L"), float)


def read(gdir):
    g = Path(gdir)
    cs = json.loads((REF / "cameras/photo-side.json").read_text())
    side = lum(g / "palette_photo-side.png"); front = lum(g / "palette_photo-front.png")
    ph = lum(REF / "photos/photo-side.png"); pf = lum(REF / "photos/photo-front.png")
    yy, xx = np.mgrid[0:side.shape[0], 0:side.shape[1]]
    out = {}
    for nm, x in (("FL", -49.0), ("RL", 38.4)):
        c = C.project(cs, [(x, -26.5, 9.45)])[0][0]; e = C.project(cs, [(x + 7.1, -26.5, 9.45)])[0][0]
        R = abs(e[0] - c[0]); r = np.hypot(xx - c[0], yy - c[1]); m = (r > .35 * R) & (r < .55 * R)
        out[f"wheel_{nm}"] = float(side[m].mean()); out[f"photo_wheel_{nm}"] = float(ph[m].mean())
    d = C.project(cs, [(-5, -27.5, 20)])[0][0]; u, v = int(round(d[0])), int(round(d[1]))
    out["door"] = float(side[v - 20:v + 21, u - 20:u + 21].mean()); out["photo_door"] = float(ph[v - 20:v + 21, u - 20:u + 21].mean())
    out["lamp"] = float(front[1330:1441, 1900:2151].mean()); out["photo_lamp"] = float(pf[1330:1441, 1900:2151].mean())
    out["ratio_FL"] = out["wheel_FL"] / out["door"]; out["ratio_RL"] = out["wheel_RL"] / out["door"]
    ok = min(out["ratio_FL"], out["ratio_RL"]) >= 4.3 and abs(out["door"] - 40) <= 4 and out["lamp"] >= 175
    out["result"] = "PASS" if ok else "FAIL"
    return out


if __name__ == "__main__":
    r = read(sys.argv[1]); lab = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
    print(f"G1 {lab}: wheel FL {r['wheel_FL']:.0f} RL {r['wheel_RL']:.0f} door {r['door']:.1f} ratio {r['ratio_FL']:.2f}/"
          f"{r['ratio_RL']:.2f} lamp {r['lamp']:.0f} (photo {r['photo_wheel_FL']:.0f}/{r['photo_wheel_RL']:.0f}/"
          f"{r['photo_door']:.0f}/{r['photo_lamp']:.0f}) -> {r['result']}")
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(r, indent=1))
