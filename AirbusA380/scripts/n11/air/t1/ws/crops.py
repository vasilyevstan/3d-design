"""C05-WSKIN-3 critic crops: per event, at its owner camera(s): N10 deposit | candidate deposit | candidate CAD | v3 diff
(yellow = changed outside P, blue = P mask, magenta = changed inside P).  800 % = native evvis render, same box all panels;
100 % = the same box downsampled x8 (equivalent pixel scale at the owner camera, box-filtered).  1 mm bar.
usage: crops.py RENDERDIR LABEL OUTDIR ids|all"""
import sys, json, os, numpy as np
from PIL import Image, ImageDraw
SRC, LAB, DST, IDS = sys.argv[1:5]; os.makedirs(DST, exist_ok=True)
J = {r["event"]["id"]: r for r in json.load(open(f"{SRC}/{LAB}.json"))}
ids = sorted(J) if IDS == "all" else [int(x) for x in IDS.split(",")]
names = {"w4T3oT1-P1A": {0: "M5-stbd", 1: "T3-end", 2: "T3-fwd", 3: "T1-low", 4: "T1", 5: "T1-top"}, "s2-P1A": {0: "M5-stbd", 1: "T3-end", 2: "T3-fwd", 3: "T2", 99: "noise"}, "w4T3o-P1A": {0: "M5-stbd", 1: "T3-end", 2: "T3-fwd"}, "w4C1T1-P1A": {0: "M5-stbd", 1: "T3-end", 2: "T3-fwd", 3: "T1-low-T2", 4: "T1", 5: "T1-top"}, "w4B-P2": {0: "T5L-root", 1: "T6R-12.2", 2: "stabR-root-skin", 3: "P2-other", 4: "T5R-T6R-tip", 5: "T5L-T6L-tip", 6: "P2-other", 7: "P2-other"}}
for e in ids:
    r = J[e]; nm = names.get(LAB, {}).get(e, "ev")
    for cam, v in r["cams"].items():
        if v["area_mm2"] < 0.10 and v["inP_mm2"] < 0.10 and cam != max(r["cams"], key=lambda t: r["cams"][t]["inP_mm2"] + r["cams"][t]["area_mm2"]): continue
        if not os.path.exists(f"{SRC}/{LAB}-e{e}-{cam}-cand.png"): print("skip (no render, off frame)", e, cam); continue
        L = lambda k: np.asarray(Image.open(f"{SRC}/{LAB}-e{e}-{cam}-{k}.png").convert("RGB"))
        a, b, cc, m = L("cand"), L("n10"), L("cadc"), L("mask").astype(int)
        mask = (m[..., 0] > 127) & (m[..., 1] < 51); ch = np.abs(a.astype(int) - b).max(2) > 6
        ys, xs = np.nonzero(ch | mask)
        if not len(xs): continue
        p = 60; cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2; h = max(xs.max() - xs.min(), ys.max() - ys.min()) // 2 + p; h = min(h, 480)
        x0, x1, y0, y1 = max(cx - h, 0), min(cx + h, a.shape[1]), max(cy - h, 0), min(cy + h, a.shape[0])
        ov = (a * 0.45).astype(np.uint8); ov[mask] = (70, 70, 190); ov[ch & mask] = (200, 60, 200); ov[ch & ~mask] = (255, 255, 0)
        fpx = v["px_mm"]
        for scl, tag in ((1, "800"), (8, "100")):
            def C(img):
                im = Image.fromarray(img[y0:y1, x0:x1])
                if scl > 1: im = im.resize((max(1, (x1 - x0) // scl), max(1, (y1 - y0) // scl)), Image.BOX)
                k = max(1, int(440 / max(im.size))); return im.resize((im.size[0] * k, im.size[1] * k), Image.NEAREST), k
            pans = [("N10 deposit", *C(b)), ("candidate deposit", *C(a)), ("candidate CAD", *C(cc)), ("diff: yellow out-P, magenta in-P, blue P", *C(ov))]
            W, H = pans[0][1].size; k = pans[0][2]; out = Image.new("RGB", (4 * W + 30, H + 52), (30, 30, 30)); dr = ImageDraw.Draw(out)
            for i, (t, im, _) in enumerate(pans): out.paste(im, (i * (W + 10), 26)); dr.text((i * (W + 10) + 4, 6), t, fill=(255, 255, 255))
            bar = int(round(k / (fpx * scl))); dr.line([(10, H + 40), (10 + bar, H + 40)], fill=(255, 80, 80), width=3); dr.text((14 + bar, H + 32), "1 mm", fill=(255, 80, 80))
            dr.text((bar + 70, H + 32), f"{LAB} e{e} {nm} @ {cam} {tag}%: outside-P {v['area_mm2']:.3f} mm2 (bound < 0.50), in-P {v['inP_mm2']:.3f} (INFO), largest out-P blob {v['blob_mm2']:.3f}", fill=(255, 255, 0))
            f = f"{DST}/{LAB}-e{e}-{nm}-{cam}-{tag}.png"; out.save(f); print(f)
