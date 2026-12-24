"""N11 PUBLISH boards (stand-env python): views/n11/{stand-vs-table, 626d075-vs-N10-vs-N11-side, N10-vs-N11-tail, N10-vs-N11-gear,
stand-height-N10-vs-N11, rear-low-bogie-closeup}.png (tail: changed pixels in magenta). Usage: make_boards_n11.py VIEWS_DIR
Inputs: the N11 views rendered by render_views.py from the staged AirbusA380.blend (VIEWS_DIR, gear close-ups in n11/_src); the N10 views
(RR/n10/publish/gear/views, read-only) and the N10 cameras the N10 views lack (tail-stbd, plus the board inputs) re-rendered from the N10
published blend with this same render_views.py into n11/_src/n10 (the re-render equals the published N10 views pixel for pixel, max
difference 0, so the cameras match); the 626d075 stand-side reference (inputs.json ref_626d075 = n10/owner-cmp/626d075-stand-side-ams.png, same side626 camera);
display-verify.json and pose.json (theta_w), stand-heights-n10/n11.json (stand_heights.py on each blend) and the S-HEIGHT gate lines."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
V = Path(sys.argv[1]); B = V / "n11"; B.mkdir(parents=True, exist_ok=True)
IN = json.loads((HERE / "inputs.json").read_text())
R = Path(IN["R"])
N10V = R / "n10/publish/gear/views"
S10 = V / "n11/_src/n10"
DV = json.loads((HERE / "display-verify.json").read_text())
POSE = json.loads((HERE / "pose.json").read_text())
H = {k: json.loads((HERE / ("stand-heights-%s.json" % k)).read_text()) for k in ("n10", "n11")}
TH = DV["stand_theta_w"]
SHA = DV["sha256"][:16]
F = lambda s: ImageFont.load_default(size=s)
N10TH = dict(WR=(-11.30, 1.666), WL=(-11.28, 1.663), BR=(-11.15, 3.287), BL=(-11.24, 3.314))  # n10 publish data/n10-gear-gate-lines.txt lines 162-165
GATE = dict(n10=dict(belly=48.19, tyre=34.37, note="target 48", src="n10/air/b10/gates-s2c-r9d/gate-lines-world.txt line 18 (s2c, r9e gear)"),
            n11=dict(belly=55.27, tyre=41.46, note="G-STAND-PROP binds [54.5, 56.5], tyre >= 40.5",
                     src="n11/air/b10/s3c-gates-world.log line 18 = s3c/glift3-d9.log S-HEIGHT with the d9 gear"))


def panel(im, w, label, sub=None):
    im = im.convert("RGB"); h = round(im.height * w / im.width); im = im.resize((w, h), Image.LANCZOS)
    out = Image.new("RGB", (w, h + 64), "white"); out.paste(im, (0, 64)); d = ImageDraw.Draw(out)
    d.text((10, 4), label, fill="black", font=F(28))
    if sub:
        d.text((10, 36), sub, fill=(60, 60, 60), font=F(20))
    return out


def board(panels, title, foot, cols, path):
    w = max(p.width for p in panels); rows = [panels[i:i + cols] for i in range(0, len(panels), cols)]
    rh = [max(p.height for p in r) for r in rows]
    wide = cols * w + (cols - 1) * 12; per = max(40, wide // 12)
    lines = []
    for t in foot:
        while len(t) > per:
            k = t.rfind(" ", 0, per); k = per if k <= 0 else k
            lines.append(t[:k]); t = t[k:].lstrip()
        lines.append(t)
    out = Image.new("RGB", (wide, 60 + sum(rh) + 12 * (len(rows) - 1) + 34 * len(lines) + 10), "white")
    d = ImageDraw.Draw(out); d.text((10, 12), title, fill="black", font=F(32))
    y = 60
    for r, h in zip(rows, rh):
        for i, p in enumerate(r):
            out.paste(p, (i * (w + 12), y))
        y += h + 12
    for j, t in enumerate(lines):
        d.text((10, y - 6 + 34 * j), t, fill=(40, 40, 40), font=F(22))
    out.save(path, optimize=True); print("BOARD", path.name, out.size, "footer lines", len(lines))
    return path


def mask(im, tol=8):
    A = np.asarray(im.convert("RGB")).astype(int)
    return np.abs(A - A[0, 0]).max(2) > tol


def silhouette_overlay(a, b, tol=8):
    """red = only in a, cyan = only in b, grey = both (object = any pixel differing from the flat world colour by > tol)"""
    ma, mb = mask(a, tol), mask(b, tol)
    o = np.full(ma.shape + (3,), 236, np.uint8)
    o[ma & mb] = (140, 140, 140); o[ma & ~mb] = (215, 40, 40); o[~ma & mb] = (0, 160, 200)
    return Image.fromarray(o), int((ma & ~mb).sum()), int((~ma & mb).sum()), int((ma & mb).sum())


def diff_overlay(a, b, tol=8):
    """N11 (b) faded to light grey, pixels that changed from N10 (a) by > tol in any channel in magenta"""
    A = np.asarray(a).astype(int); Bm = np.asarray(b).astype(int)
    ch = np.abs(A - Bm).max(2) > tol
    g = (0.3 * Bm.mean(2) + 0.7 * 255).astype(np.uint8)
    o = np.repeat(g[:, :, None], 3, 2); o[ch] = (215, 0, 140)
    return Image.fromarray(o), int(ch.sum())


def img(p):
    im = Image.open(p).convert("RGB"); return im


def same(a, b):
    assert a.size == b.size, (a.size, b.size)
    return a, b


thl = "theta_w WR %.3f  WL %.3f  BR %.3f  BL %.3f deg" % tuple(TH[g]["theta_w_blend"] for g in ("WR", "WL", "BR", "BL"))
th10 = "theta_w WR %.2f  WL %.2f  BR %.2f  BL %.2f deg" % tuple(N10TH[g][0] for g in ("WR", "WL", "BR", "BL"))
made = []

# 1. stand vs table (N11)
made.append(board([panel(img(V / "stand-side-ams.png"), 1200, "Stand scene: S-AXIS pitch %.2f deg, b10 s3c stand" % POSE["pitch_world"], "bogies rear-low on the seat-solved stops: " + thl),
                   panel(img(V / "table-side-ams.png"), 1200, "Table scene: pitch 0, bogies flat",
                         "%d tyres down, max tyre gap %.3f mm (blend world z)" % (DV["table_tyres"]["tyres"], DV["table_tyres"]["max_gap_mm"]))],
                  "N11 stand vs table (AirbusA380.blend scenes 'Stand' and 'Table', owner cameras side626 and table)",
                  ["N11 %s: P1F f139c fore + %s, gear d9 prod, stand b10 s3c (every part = the kit print STL); blend sha256 %s" % (IN["kit_tag"], IN["kit_short"], SHA),
                   "Stand pitch %.2f = s3c gates-sock.json pitch_world (deposited seat 9.88 + 5.0); world S-AXIS 14.750 / 14.880 / 14.797 / 14.927 (band 15 +- 0.5)" % POSE["pitch_world"]],
                  2, B / "stand-vs-table.png"))

# 2. 626d075 vs N10 vs N11, side626 camera
ref = img(R / IN["ref_626d075"]); n10 = img(N10V / "stand-side-ams.png"); n11 = img(V / "stand-side-ams.png")
same(ref, n11); same(n10, n11)
ov = {k: silhouette_overlay(a, b) for k, (a, b) in dict(r10=(ref, n10), r11=(ref, n11), t=(n10, n11)).items()}
for k, o in ov.items():
    print("OVERLAY", k, "a-only", o[1], "b-only", o[2], "both", o[3])
made.append(board([panel(ref, 1060, "626d075 stand-side", "n10/owner-cmp/626d075-stand-side-ams.png (626d075 kit render)"),
                   panel(n10, 1060, "N10 (shipped, kit-b15G) on the b10 s2c stand", "n10/publish/gear/views/stand-side-ams.png, S-AXIS 14.906"),
                   panel(n11, 1060, "N11 on the b10 s3c stand", "views/stand-side-ams.png, S-AXIS pitch %.2f" % POSE["pitch_world"]),
                   panel(ov["r10"][0], 1060, "overlay: red = 626d075 only, cyan = N10 only", "px %d / %d, both %d" % ov["r10"][1:]),
                   panel(ov["r11"][0], 1060, "overlay: red = 626d075 only, cyan = N11 only", "px %d / %d, both %d" % ov["r11"][1:]),
                   panel(ov["t"][0], 1060, "overlay: red = N10 only, cyan = N11 only", "px %d / %d, both %d (N11 sits 7.08 mm higher)" % ov["t"][1:])],
                  "626d075 vs N10 vs N11: stand side view at the matched camera (side626 = 626d075 stand-side scaled to length)",
                  ["Same camera and crop in every panel. N10: f139c airframe, r9e gear, s2c stand (%s). N11 %s: same fore, %s, d9 gear, s3c stand, kit print parts (%s); AirbusA380.blend sha256 %s" % (th10, IN["kit_tag"], IN["kit_short"], thl, SHA)],
                  3, B / "626d075-vs-N10-vs-N11-side.png"))

# 3. tail: N10 vs N11 at the tail and tail-stbd cameras
pp = []
for cam_ in ("tail", "tail-stbd"):
    for m in ("ams", "grey"):
        a = img(S10 / ("%s-%s.png" % (cam_, m))); b = img(V / ("%s-%s.png" % (cam_, m))); same(a, b)
        o, diff = diff_overlay(a, b)
        pp += [panel(a, 800, "N10 %s (%s)" % (cam_, m), "N10 blend e1c8bb4f, same render_views.py camera"),
               panel(b, 800, "N11 %s (%s)" % (cam_, m), "N11 blend %s" % SHA),
               panel(o, 800, "changed N10 -> N11 (magenta, > 8 levels)", "%d px changed, over the faded N11 render" % diff)]
made.append(board(pp, "N10 vs N11 tail at the tail and tail-stbd cameras (Table scene, AMS and grey)",
                  ["N10 = shipped kit-b15G; N11 = %s: %s." % (IN["kit_tag"], IN["kit_desc"]) + " tail-stbd = the tail camera mirrored to +Y (N11 addendum M5); N10 has no published tail-stbd, so both N10 columns are re-rendered from the N10 published blend with this render_views.py (its tail render equals the published N10 tail-ams/grey pixel for pixel)."],
                  3, B / "N10-vs-N11-tail.png"))

# 4. gear: N10 vs N11
rows = [("gearside", "n11/_src/gearside-ams.png", "rear-low close-up (gearside, Stand)"),
        ("gear626", "n11/_src/gear626-ams.png", "liftoff zoom (gear626, Stand)"),
        ("gear-nose", "gear-nose-ams.png", "nose gear (Table)"), ("gear-wing", "gear-wing-ams.png", "WL wing gear (Table)"),
        ("gear-body", "gear-body-ams.png", "BL body gear (Table)"), ("table-side", "table-side-ams.png", "table side, 22 tyres down (Table)")]
pp = []
for name, rel, what in rows:
    a = img((N10V / "n10/_src" / (name + "-ams.png")) if name in ("gearside", "gear626") else (N10V / rel)); b = img(V / rel); same(a, b)
    pp += [panel(a, 900, "N10 r9e: " + what, th10 if name in ("gearside", "gear626") else "n10/publish/gear/views"),
           panel(b, 900, "N11 d9: " + what, thl if name in ("gearside", "gear626") else "views/" + rel)]
made.append(board(pp, "N10 vs N11 gear (Stand rows rear-low on the seat-solved stops, Table rows flat)",
                  ["Same cameras, except that the two Stand-row owner cameras (gearside ortho, gear626 = 626d075 liftoff zoom) follow the aircraft: raised by the stand-height change (M world z 58.080 - 51.000 = +7.080; N10 offset 0, its renders equal the published N10 board inputs pixel for pixel).",
                   "N10: r9e prod gear, theta_w from n10 data/n10-gear-gate-lines.txt lines 162-165. N11: d9 prod gear, theta_w measured in the saved blend (axle-centre line) = d9 G-REARLOW gate lines within 0.0005 deg; drops " +
                   "  ".join("%s %.3f" % (g, TH[g]["drop"]) for g in ("WR", "WL", "BR", "BL")) + " mm (N10 " + "  ".join("%s %.3f" % (g, N10TH[g][1]) for g in ("WR", "WL", "BR", "BL")) +
                   "). Table: N11 %d tyres down, max gap %.3f mm." % (DV["table_tyres"]["tyres"], DV["table_tyres"]["max_gap_mm"])],
                  2, B / "N10-vs-N11-gear.png"))


# 5. stand height: N10 vs N11 stand side, heights annotated
def annotate(im, h, g, tag, col, labels=True):
    im = im.copy(); d = ImageDraw.Draw(im)
    vb = h["px"]["base_top"][1]
    d.line([(40, vb), (1120, vb)], fill=(90, 90, 90), width=2)
    if labels:
        d.text((44, vb + 6), "base top (blend %.3f; deposited 2.960)" % h["base_top"], fill=(60, 60, 60), font=F(22))
    for key, x, label in (("M", 70, "belly at M %.2f (gate) / %.2f (blend)" % (g["belly"], h["M_above_base_top"])),
                          ("main_tyre", 120, "lowest main tyre %.2f (gate, sweep min) / %.2f (blend, at rest)" % (g["tyre"], h["lowest_main_tyre"]["above_base_top"]))):
        u, v = h["px"][key]
        for x0 in range(x, int(u) - 8, 18):
            d.line([(x0, v), (min(x0 + 10, u - 8), v)], fill=col, width=3)
        d.ellipse([u - 7, v - 7, u + 7, v + 7], outline=col, width=3)
        d.line([(x, vb), (x, v)], fill=col, width=3)
        d.polygon([(x - 7, v + 12), (x + 7, v + 12), (x, v)], fill=col)
        if labels:
            d.text((x + 10, v - 30 if key == "M" else v + 6), "%s %s" % (tag, label), fill=col, font=F(22))
    return im


n10s, n11s = img(N10V / "stand-side-ams.png"), img(V / "stand-side-ams.png"); same(n10s, n11s)
m = mask(n10s) | mask(n11s); ys = np.where(m.any(1))[0]
top, bot = max(0, ys.min() - 60), min(n11s.height, int(max(H["n11"]["px"]["base_top"][1], ys.max())) + 50)
crop = (0, top, n11s.width, bot)
a10 = annotate(n10s, H["n10"], GATE["n10"], "N10", (200, 30, 30)); a11 = annotate(n11s, H["n11"], GATE["n11"], "N11", (0, 120, 190))
o = silhouette_overlay(n10s, n11s)[0]
o = annotate(annotate(o, H["n10"], GATE["n10"], "N10", (200, 30, 30), False), H["n11"], GATE["n11"], "N11", (0, 120, 190), False)
d10, d11 = H["n10"], H["n11"]
made.append(board([panel(a10.crop(crop), 1600, "N10: b10 s2c stand, S-AXIS 14.906", "gate S-HEIGHT: belly at M %.2f (%s), lowest main tyre over the sweep %.2f; %s" % (GATE["n10"]["belly"], GATE["n10"]["note"], GATE["n10"]["tyre"], GATE["n10"]["src"])),
                   panel(a11.crop(crop), 1600, "N11: b10 s3c stand, S-AXIS %.2f" % POSE["pitch_world"], "gate S-HEIGHT: belly at M %.2f, lowest main tyre over the sweep %.2f (%s); n11/air/b10/s3c-gates-world.log line 18" % (GATE["n11"]["belly"], GATE["n11"]["tyre"], GATE["n11"]["note"])),
                   panel(o.crop(crop), 1600, "overlay: red = N10 only, cyan = N11 only, grey = both (same side626 camera); dashed: belly at M and lowest main tyre",
                         "N11 - N10: belly at M +%.2f (gate) / +%.2f (blend); lowest main tyre +%.2f (gate) / +%.2f (blend)" % (GATE["n11"]["belly"] - GATE["n10"]["belly"], d11["M_above_base_top"] - d10["M_above_base_top"],
                                                                                                                            GATE["n11"]["tyre"] - GATE["n10"]["tyre"], d11["lowest_main_tyre"]["above_base_top"] - d10["lowest_main_tyre"]["above_base_top"]))],
                  "Stand height: N10 (s2c) vs N11 (s3c), stand side view, heights in mm above the stand base top",
                  ["Gate values = S-HEIGHT on the deposited (sliced) stand, above the deposited base top 2.960; the tyre gate is the minimum over the bogie sweep -7 deg..stop+1 (BL-bogie-A at -7.0). Blend values = stand_heights.py on each AirbusA380.blend (design STL, base top %.3f; M = the socket point on the belly through the aircraft matrix; tyre = lowest main-tyre vertex at rest, rear-low). Belly at M: gate - blend = +0.19 for both N10 and N11." % d11["base_top"]],
                  1, B / "stand-height-N10-vs-N11.png"))

# 6. rear-low bogie close-up (N11, the N10 board name)
made.append(board([panel(img(V / "n11/_src/gearside-ams.png"), 1600, "Main gear, port side (owner gearside camera, ortho): WL and BL bogies rear-low",
                         "blend: WL %.3f  BL %.3f deg | d9 gate lines: WL %.3f  BL %.3f deg (G-STOP v2 seat-solved, S-AXIS %.2f)" % (
                             TH["WL"]["theta_w_blend"], TH["BL"]["theta_w_blend"], TH["WL"]["theta_w_pose"], TH["BL"]["theta_w_pose"], POSE["pitch_world"])),
                   panel(img(V / "n11/_src/gear626-ams.png"), 1600, "Main gear, 626d075 liftoff zoom camera (gear626)",
                         "WR %.3f  BR %.3f deg (blend) | seats (body, deg): %s" % (TH["WR"]["theta_w_blend"], TH["BR"]["theta_w_blend"],
                                                                                  "  ".join("%s %.4f" % (g, POSE["theta"][g]["seat_body"]) for g in ("WR", "WL", "BR", "BL"))))],
                  "N11 rear-low bogie close-up (Stand scene, d9 hang bogies on the seat-solved stops)",
                  ["theta_w measured from the saved blend's world meshes (axle-centre line) = d9 G-REARLOW gate-line value within 0.0005 deg; drop = front-axle minus rear-axle tyre bottom: " +
                   "  ".join("%s %.3f mm" % (g, TH[g]["drop"]) for g in ("WR", "WL", "BR", "BL"))], 1, B / "rear-low-bogie-closeup.png"))
print("BOARDS", len(made))
