"""N11 G-VIS (ruling N11 §4): changed projected area at the owner cameras, before (published N10 blend) vs after (same blend,
item meshes swapped by swap_render.py), from the '<cam>-ams.png' renders at the N10 settings.
A pixel is changed when max |RGB difference| > THR (10/255). Area = changed pixels x (pixel footprint)^2 in model mm (the blend's
world unit is the model mm, object scale 1): ORTHO footprint = ortho_scale / max(res); PERSP (sensor 36 mm, sensor_fit AUTO) =
depth x 36 / (lens x max(res)), depth = distance along the view axis from the camera to the mean world bbox centre of the swapped
objects of that camera's scene. Gate: >= 2.0 mm2 at the item's best camera. Control (must FAIL): N10 vs N10 through the same swap
pipeline (every gear mesh re-imported from the r9e STLs) = 0 mm2.
usage: python gvis.py BEFORE_DIR AFTER_DIR TAG [--cams a,b] [--board OUT.png] [--control]  (prints one line per camera + verdict)"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
THR = 10 / 255.0
CAMS0 = ["gear-nose", "gear-wing", "gear-body", "gearside", "gear626", "table-side"]


def cams():
    info = json.loads((HERE / "render-cams.json").read_text())
    c = info.get("cameras", info)
    return {k: v for k, v in c.items()} if isinstance(c, dict) else {v["name"]: v for v in c}


def img(d, c):
    p = Path(d) / (c["out"] + "-ams.png")
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0, p


def view_dir(c):
    rx, ry, rz = [math.radians(a) for a in c["rotation_euler_deg"]]
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return (Rz @ Ry @ Rx) @ np.array([0, 0, -1.0])


def footprint(c, swap):
    res = max(c["res"])
    if c["type"] == "ORTHO":
        return c["ortho_scale"] / res, None
    objs = [o for o in swap["objects"] if c["scene"] in o["scene"]]
    if not objs:
        return None, None
    ctr = np.array([float(v) for v in __import__("os").environ["GVIS_CTR"].split(",")]) if "GVIS_CTR" in __import__("os").environ else np.mean([o["centre"] for o in objs], axis=0)
    d = float(np.dot(ctr - np.array(c["location"]), view_dir(c)))
    return d * 36.0 / (c["lens"] * res), d


def measure(before, after, names):
    C = cams()
    swap = json.loads((Path(after) / "swap.json").read_text())
    rows = []
    for n in names:
        c = C[n]
        a, pa = img(before, c)
        b, pb = img(after, c)
        m = np.abs(a - b).max(axis=2) > THR
        ps, d = footprint(c, swap)
        npx = int(m.sum())
        area = npx * ps * ps if ps else 0.0
        rows.append(dict(cam=n, out=c["out"], px=npx, ps=ps, depth=d, area=area, mask=m, a=pa, b=pb, type=c["type"]))
    return rows


def board(rows, title, out):
    W = 900
    panels = []
    for r in rows:
        A = Image.open(r["a"]).convert("RGB"); B = Image.open(r["b"]).convert("RGB")
        m = r["mask"]
        if m.any():
            ys, xs = np.nonzero(m)
            cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
            half = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2 + 60
        else:
            cx, cy, half = A.width / 2, A.height / 2, min(A.width, A.height) / 2
        half = min(half, min(A.width, A.height) / 2)
        box = (int(cx - half), int(cy - half * 0.75), int(cx + half), int(cy + half * 0.75))
        hl = np.asarray(B).copy()
        hl[m] = (0.45 * hl[m] + 0.55 * np.array([230, 0, 160])).astype(np.uint8)
        H = Image.fromarray(hl)
        tiles = [im.crop(box).resize((W // 3 * 1, int(W // 3 * 0.75)), Image.LANCZOS) for im in (A, B, H)]
        row = Image.new("RGB", (W, tiles[0].height + 26), (255, 255, 255))
        for i, t in enumerate(tiles):
            row.paste(t, (i * (W // 3), 26))
        dr = ImageDraw.Draw(row)
        dr.text((6, 6), "%s-ams  N10 r9e (left) | N11 (centre) | changed px (right): %d px, %.2f mm2%s" % (
            r["cam"], r["px"], r["area"], "" if r["depth"] is None else " (depth %.0f mm)" % r["depth"]), fill=(0, 0, 0))
        panels.append(row)
    full = Image.new("RGB", (W, sum(p.height for p in panels) + 30), (255, 255, 255))
    ImageDraw.Draw(full).text((6, 8), title, fill=(0, 0, 0))
    y = 30
    for p in panels:
        full.paste(p, (0, y)); y += p.height
    full.save(out)


if __name__ == "__main__":
    a = sys.argv
    before, after, tag = a[1], a[2], a[3]
    names = a[a.index("--cams") + 1].split(",") if "--cams" in a else CAMS0
    ctl = "--control" in a
    rows = measure(before, after, names)
    for r in rows:
        print("G-VIS %s %s: %d changed px, footprint %.5f mm/px%s, area %.3f mm2" % (
            tag, r["cam"], r["px"], r["ps"] or 0.0, "" if r["depth"] is None else " at depth %.1f mm" % r["depth"], r["area"]))
    best = max(rows, key=lambda r: r["area"])
    ok = best["area"] >= 2.0
    kind = "CONTROL" if ctl else "GATE"
    word = ("PASS" if ok else "FAIL") if not ctl else ("CONTROL DID NOT FAIL" if ok else "NEGATIVE CONTROL OK (fails as required)")
    print("%s G-VIS %s %s: best camera %s-ams %.3f mm2 changed projected area (>= 2.0 mm2; %d px > %d/255)" % (
        kind, tag, word, best["cam"], best["area"], best["px"], round(THR * 255)))
    if "--board" in a:
        board(rows, "N11 G-VIS %s: before (published N10 blend, r9e gear) vs after (%s), same cameras and settings" % (tag, after),
              a[a.index("--board") + 1])
