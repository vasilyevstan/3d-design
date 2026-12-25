"""N12 G-VIS (ruling N11 section 4 method, run on the N12 display blend; deferred to here by report-N12-gear.md D6): changed projected area of
each d9 item at the owner cameras, before vs after, both rendered by swap_render_n12.py from the N12 blend (same pose, cameras and settings;
only the named gear meshes differ). A pixel is changed when max |RGB difference| > THR (10/255) in the '<cam>-ams.png' renders. Area =
changed px x (pixel footprint)^2 in model mm: ORTHO footprint = ortho_scale / max(res); PERSP (sensor 36 mm, sensor_fit AUTO) =
depth x 36 / (lens x max(res)), depth = distance along the view axis from the camera to the mean world bbox centre of the swapped objects of
that camera's scene. Gate: >= 2.0 mm2 at the item's best camera (and at the named cameras for G2-side and G1v2 side+table, as in N11).
Item pairs (the d9 item geometry is unchanged in N12 e1, see e1/stl-diff-vs-d9.txt, so the N11 item pairs are reused):
  G2 W leg doors   before r9e (N10) WL/WR-leg-upper   after e1 (= d9 = d5 bytes)
  M2 brakes, per gear X   before d9x/g1v2only X bogies (no brakes)   after d9 X bogies (brakes)
  G1v2 wheels      before r9e all 60 gear meshes      after d9x/g1v2only all 60 gear meshes
Controls (must FAIL): post vs post (the G1v2 after set rendered twice in separate processes) = 0 mm2 at every camera; G2-side with the
d3 4.2 taper (n11/gear/d3) at gearside (N11: 1.573 < 2.0). CHECK: every set has the same cameras (render-cams.json) as its partner.
usage: PY gvis_n12.py GVIS_DIR OUT_TXT BOARD_PNG"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

THR = 10 / 255.0
CAMS0 = ["gear-nose", "gear-wing", "gear-body", "gearside", "gear626", "table-side"]
N11 = {"G2": "gear-wing 22.227, side 2.488", "M2-WR": "gear626 5.161", "M2-WL": "gear626 5.304", "M2-BR": "gear626 6.340",
       "M2-BL": "gear626 6.283", "G1v2": "gearside 20.352 / table-side 47.158"}
D = Path(sys.argv[1])
LINES = []


def say(s):
    print(s, flush=True)
    LINES.append(s)


def cams(d):
    return json.loads((D / d / "render-cams.json").read_text())["cameras"]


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
    ctr = np.mean([o["centre"] for o in objs], axis=0)
    d = float(np.dot(ctr - np.array(c["location"]), view_dir(c)))
    return d * 36.0 / (c["lens"] * res), d


def img(d, c):
    p = D / d / (c["out"] + "-ams.png")
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0, p


def same_cams(a, b, names):
    ca, cb = cams(a), cams(b)
    keys = ("scene", "location", "rotation_euler_deg", "type", "lens", "ortho_scale", "res", "shift", "out")
    bad = [n for n in names if any(ca[n].get(k) != cb[n].get(k) for k in keys)]
    return not bad, bad


def measure(before, after, names):
    C = cams(after)
    swap = json.loads((D / after / "swap.json").read_text())
    rows = []
    for n in names:
        c = C[n]
        a, pa = img(before, c)
        b, pb = img(after, c)
        m = np.abs(a - b).max(axis=2) > THR
        ps, d = footprint(c, swap)
        npx = int(m.sum())
        rows.append(dict(cam=n, px=npx, ps=ps, depth=d, area=npx * ps * ps if ps else 0.0, mask=m, a=pa, b=pb))
    return rows


def run(tag, before, after, names=CAMS0, control=False, need=None):
    ok_c, bad = same_cams(before, after, names)
    say("CHECK G-VIS %s cameras identical in %s and %s: %s" % (tag, before, after, "PASS" if ok_c else "FAIL %s" % bad))
    rows = measure(before, after, names)
    for r in rows:
        say("G-VIS %s %s: %d changed px, footprint %.5f mm/px%s, area %.3f mm2" % (
            tag, r["cam"], r["px"], r["ps"] or 0.0, "" if r["depth"] is None else " at depth %.1f mm" % r["depth"], r["area"]))
    best = max(rows, key=lambda r: r["area"])
    ok = best["area"] >= 2.0 and ok_c
    if control:
        word = "CONTROL DID NOT FAIL" if best["area"] >= 2.0 else "NEGATIVE CONTROL OK (fails as required)"
        say("CONTROL G-VIS %s %s: best camera %s-ams %.3f mm2 changed projected area (>= 2.0 mm2; %d px > %d/255)" % (
            tag, word, best["cam"], best["area"], best["px"], round(THR * 255)))
        return dict(tag=tag, ok=best["area"] < 2.0, best=best, rows=rows, control=True)
    say("GATE G-VIS %s %s: best camera %s-ams %.3f mm2 changed projected area (>= 2.0 mm2; %d px > %d/255)%s" % (
        tag, "PASS" if ok else "FAIL", best["cam"], best["area"], best["px"], round(THR * 255),
        "; N11 (N10 blend, 14.88 deg): %s" % N11[tag] if tag in N11 else ""))
    return dict(tag=tag, ok=ok, best=best, rows=rows, control=False)


res = []
res.append(run("G2", "g2-pre", "g2-post"))
res.append(run("G2-side", "g2-pre", "g2-post", ["gearside"]))
res.append(run("G2-d3-4.2taper-side", "g2-pre", "g2-ctl", ["gearside"], control=True))
for h in ("WR", "WL", "BR", "BL"):
    res.append(run("M2-" + h, "m2-%s-pre" % h, "m2-%s-post" % h))
g1 = run("G1v2", "g1v2-pre", "g1v2-post")
res.append(g1)
side = next(r for r in g1["rows"] if r["cam"] == "gearside")
tab = next(r for r in g1["rows"] if r["cam"] == "table-side")
st_ok = side["area"] >= 2.0 and tab["area"] >= 2.0
say("GATE G-VIS G1v2 side+table %s: %.3f / %.3f mm2 (gearside / table-side, each >= 2.0); N11: 20.352 / 47.158" % (
    "PASS" if st_ok else "FAIL", side["area"], tab["area"]))
res.append(dict(tag="G1v2 side+table", ok=st_ok, control=False, best=None, rows=[]))
res.append(run("N12-post-vs-post", "g1v2-post", "g1v2-post2", control=True))
gates = [r for r in res if not r["control"]]
ctls = [r for r in res if r["control"]]
ok = all(r["ok"] for r in gates) and all(r["ok"] for r in ctls)
say("G-VIS N12 d9 items: gates %d/%d PASS (%s); controls %d/%d fail as required -> %s" % (
    sum(r["ok"] for r in gates), len(gates), ", ".join("%s %s" % (r["tag"], "%.3f" % r["best"]["area"] if r["best"] else ("%.3f/%.3f" % (side["area"], tab["area"])))
                                                       for r in gates), sum(r["ok"] for r in ctls), len(ctls), "PASS" if ok else "FAIL"))
Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
Path(sys.argv[2]).write_text("\n".join(LINES) + "\n")

# board: one row per gate at its best camera (G2-side and G1v2 side/table at their named cameras), before | after | changed px
F = lambda s: ImageFont.load_default(size=s)
rows = []
for r in res:
    if r["tag"] in ("G1v2 side+table",):
        continue
    pick = [r["best"]] if r["tag"] != "G1v2" else [side, tab]
    for b in pick:
        rows.append((r["tag"], b, r["control"]))
W, TW = 1500, 500
panels = []
for tag, r, ctl in rows:
    A = Image.open(r["a"]).convert("RGB"); B = Image.open(r["b"]).convert("RGB")
    m = r["mask"]
    if m.any():
        ys, xs = np.nonzero(m)
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        half = max(xs.max() - xs.min(), (ys.max() - ys.min()) * 4 / 3) / 2 + 60
    else:
        cx, cy, half = A.width / 2, A.height / 2, min(A.width, A.height) / 2
    half = min(half, A.width / 2, A.height * 2 / 3)
    box = (int(cx - half), int(cy - half * 0.75), int(cx + half), int(cy + half * 0.75))
    hl = np.asarray(B).copy()
    hl[m] = (0.45 * hl[m] + 0.55 * np.array([230, 0, 160])).astype(np.uint8)
    tiles = [im.crop(box).resize((TW, int(TW * 0.75)), Image.LANCZOS) for im in (A, B, Image.fromarray(hl))]
    row = Image.new("RGB", (W, tiles[0].height + 30), (255, 255, 255))
    for i, t in enumerate(tiles):
        row.paste(t, (i * TW, 30))
    ImageDraw.Draw(row).text((6, 6), "%s%s at %s-ams: before (left) | after (centre) | changed px (right): %d px, %.3f mm2%s" % (
        "CONTROL " if ctl else "", tag, r["cam"], r["px"], r["area"], "" if r["depth"] is None else " (depth %.0f mm)" % r["depth"]),
        fill=(0, 0, 0), font=F(16))
    panels.append(row)
head = 64
full = Image.new("RGB", (W, sum(p.height for p in panels) + head + 40), (255, 255, 255))
dr = ImageDraw.Draw(full)
PITCH = json.loads((Path(__file__).resolve().parent / "pose.json").read_text())["pitch_world"]
dr.text((6, 8), "N12 G-VIS (d9 items) on the N12 display blend: Stand scene at the settled pitch %.3f, deposited hangs; owner cameras" % PITCH,
        fill=(0, 0, 0), font=F(22))
dr.text((6, 38), "before/after = the same N12 blend with only the item's gear meshes swapped (N11 pairs; item geometry unchanged in e1). Gate >= 2.0 mm2.",
        fill=(60, 60, 60), font=F(15))
y = head
for p in panels:
    full.paste(p, (0, y)); y += p.height
dr.text((6, y + 10), LINES[-1][:220], fill=(0, 0, 0), font=F(15))
full.save(sys.argv[3])
print("BOARD", sys.argv[3], full.size, flush=True)
