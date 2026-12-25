"""N10 G2 B9: read rib coupons (cal plate or a CTL coupon) -> deposited rib protrusion and clearance against the deposited STAND socket rows.
usage: g2_ribread_b9.py SLICED.3mf PLATE_INDEX COUPONS.json [ROWS.json]"""
import sys, json, zipfile
from pathlib import Path
import numpy as np
from shapely.geometry import box
from shapely import affinity

sys.path.insert(0, str(Path(__file__).resolve().parent))
from g2_common import *  # noqa
sys.path.insert(0, str(R / "gear/g1/src")); sys.path.insert(0, str(R / "gear/src"))
import n10_g1_slice as G1S  # noqa


def rib_tips(g, ribs, yf, win=0.30):
    """per rib: deposited tip (max |y| outward) inside the rib window x +-win, and the face level on flat stretches"""
    out = []
    for side, xc in ribs:
        w = g.intersection(box(xc - win, -10, xc + win, 10))
        if w.is_empty: out.append(np.nan); continue
        b = w.bounds
        out.append(b[3] if side > 0 else -b[1])
    fp = g.intersection(box(-3.0, 0, 3.0, 10)).bounds[3]
    fn = -g.intersection(box(-3.0, -10, 3.0, 0)).bounds[1]
    return np.array(out), fp, fn


def socket_half(rows_path):
    d = json.loads(Path(rows_path).read_text())["rows"]
    yp = np.array([r["yp"] for r in d if r["yp"] is not None and r["rear"] - r["front"] > 9 and r["yp"] - r["yn"] > 5])
    yn = np.array([r["yn"] for r in d if r["yp"] is not None and r["rear"] - r["front"] > 9 and r["yp"] - r["yn"] > 5])
    return yp, yn


if __name__ == "__main__":
    s3, pi, cj = sys.argv[1], int(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text())
    rows_path = sys.argv[4] if len(sys.argv) > 4 else str(G2 / "run1/c88-socket-rows.json")
    yp, yn = socket_half(rows_path)
    with zipfile.ZipFile(s3) as z:
        raw = z.read("Metadata/plate_%d.gcode" % pi)
    boxes = {c["name"]: (np.array(c["centre_print"]) - [13, 8], np.array(c["centre_print"]) + [13, 8]) for c in cj["coupons"]}
    L, _ = G1S.read_plate(raw, boxes)
    ribs = [tuple(r) for r in cj["ribs"]]
    print("socket rows yp median %.4f (min %.4f) yn median %.4f (max %.4f)" % (np.median(yp), yp.min(), np.median(yn), yn.max()))
    res = []
    for c in cj["coupons"]:
        lay = sorted(L[c["name"]].items())
        tips, fps, fns = [], [], []
        for (z, h), p in lay:
            if not (2.4 <= z <= 1.9 + cj.get("height", 4.0) - 0.9): continue
            g = affinity.translate(p, -c["centre_print"][0], -c["centre_print"][1])
            t, fp, fn = rib_tips(g, ribs, None)
            tips.append(t); fps.append(fp); fns.append(fn)
        tips = np.array(tips)
        prot = np.c_[tips[:, 0] - np.array(fps), tips[:, 1] - np.array(fps), tips[:, 2] - np.array(fns), tips[:, 3] - np.array(fns)]
        clr = np.c_[np.median(yp) - tips[:, 0], np.median(yp) - tips[:, 1], -np.median(yn) - tips[:, 2], -np.median(yn) - tips[:, 3]]
        r = dict(name=c["name"], h=c["h"], layers=len(tips), face_p=float(np.median(fps)), face_n=float(np.median(fns)),
                 tip_med=np.median(tips, 0).tolist(), tip_min=tips.min(0).tolist(), tip_max=tips.max(0).tolist(),
                 prot_med=np.median(prot, 0).tolist(), clr_med=np.median(clr, 0).tolist(), clr_min=clr.min(0).tolist(), clr_max=clr.max(0).tolist())
        res.append(r)
        print("%s h %.3f layers %d face +%.4f -%.4f | tip med %s | prot med %s | clr (vs row medians) med %s min %s max %s" % (
            c["name"], c["h"], len(tips), r["face_p"], r["face_n"], np.round(r["tip_med"], 4).tolist(), np.round(r["prot_med"], 4).tolist(),
            np.round(r["clr_med"], 4).tolist(), np.round(r["clr_min"], 4).tolist(), np.round(r["clr_max"], 4).tolist()))
    Path(s3).with_name("ribread-plate%d.json" % pi).write_text(json.dumps(res, indent=1))
