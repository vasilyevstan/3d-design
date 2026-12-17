"""c22 G1L, headlamp lens read (ruling-c22 item 1), on the c21 G1 boxes (c21g1.read).
PASS: lamp box mean 175..215 AND lens p90 (box pixels with L > 100) <= 230 AND wheel FL / RL and door within +-1.0 of c21.
  python3 c22g1l.py <glance dir> <c21 g1 json> [label] [out.json]"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import c21g1


def read(gdir, ref):
    r = c21g1.read(gdir)
    box = np.asarray(Image.open(Path(gdir) / "palette_photo-front.png").convert("L"), float)[1330:1441, 1900:2151]
    lens = box[box > 100]
    r["lens_frac"] = float(lens.size / box.size); r["lens_p90"] = float(np.percentile(lens, 90)) if lens.size else 0.0
    r["d_wheel_FL"], r["d_wheel_RL"], r["d_door"] = (r[k] - ref[k] for k in ("wheel_FL", "wheel_RL", "door"))
    ok = (175 <= r["lamp"] <= 215 and r["lens_p90"] <= 230
          and max(abs(r["d_wheel_FL"]), abs(r["d_wheel_RL"]), abs(r["d_door"])) <= 1.0)
    r["result_g1l"] = "PASS" if ok else "FAIL"
    return r


if __name__ == "__main__":
    ref = json.loads(Path(sys.argv[2]).read_text()); r = read(sys.argv[1], ref)
    lab = sys.argv[3] if len(sys.argv) > 3 else sys.argv[1]
    print(f"G1L {lab}: lamp {r['lamp']:.1f} (175..215) lens p90 {r['lens_p90']:.1f} (<=230, {100*r['lens_frac']:.1f} % of box) "
          f"wheel FL {r['wheel_FL']:.1f} ({r['d_wheel_FL']:+.2f}) RL {r['wheel_RL']:.1f} ({r['d_wheel_RL']:+.2f}) "
          f"door {r['door']:.1f} ({r['d_door']:+.2f}) -> {r['result_g1l']}")
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_text(json.dumps(r, indent=1))
