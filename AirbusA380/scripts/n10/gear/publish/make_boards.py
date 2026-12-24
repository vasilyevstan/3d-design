"""PUBLISH boards (stand-env python): views/n10/626d075-vs-N10-side.png, stand-vs-table.png, rear-low-bogie-closeup.png.
Inputs: the published views (stand-side-ams, table-side-ams, n10/_src/gearside-ams + gear626-ams rendered by render_views.py from the
shipped AirbusA380.blend), the 626d075 stand-side reference (owner-cmp/626d075-stand-side-ams.png, same side626 camera scaled to length),
display-verify.json (theta_w measured in the blend) and pose.json (r9e gate-line theta_w). Usage: make_boards.py VIEWS_DIR"""
import json, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
V = Path(sys.argv[1]); B = V / "n10"; B.mkdir(parents=True, exist_ok=True)
IN = json.loads((HERE / "inputs.json").read_text())
R = Path(IN["R"])
DV = json.loads((HERE / "display-verify.json").read_text())
POSE = json.loads((HERE / "pose.json").read_text())
TH = DV["stand_theta_w"]
F = lambda s: ImageFont.load_default(size=s)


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
    out.save(path, optimize=True); print("BOARD", path, out.size, "footer lines", len(lines))


def silhouette_overlay(a, b, tol=8):
    """red = only in a, cyan = only in b, grey = both (object = any pixel differing from the flat world colour by > tol)"""
    import numpy as np
    A = np.asarray(a).astype(int); Bm = np.asarray(b).astype(int)
    bg = A[0, 0]
    ma = np.abs(A - bg).max(2) > tol; mb = np.abs(Bm - np.asarray(b)[0, 0].astype(int)).max(2) > tol
    o = np.full(A.shape, 236, np.uint8)
    o[ma & mb] = (140, 140, 140); o[ma & ~mb] = (215, 40, 40); o[~ma & mb] = (0, 160, 200)
    return Image.fromarray(o), int((ma & ~mb).sum()), int((~ma & mb).sum()), int((ma & mb).sum())


thl = "theta_w WR %.3f  WL %.3f  BR %.3f  BL %.3f deg" % tuple(TH[g]["theta_w_blend"] for g in ("WR", "WL", "BR", "BL"))
# 1. 626d075 vs N10, same side626 camera (the 626d075 stand-side scaled to length), plus an overlay
ref = Image.open(R / "owner-cmp/626d075-stand-side-ams.png").convert("RGB")
n10 = Image.open(V / "stand-side-ams.png").convert("RGB")
assert ref.size == n10.size, (ref.size, n10.size)
ov, n_ref, n_n10, n_both = silhouette_overlay(ref, n10)
print("OVERLAY px ref-only", n_ref, "N10-only", n_n10, "both", n_both)
board([panel(ref, 1060, "626d075 stand-side", "owner-cmp/626d075-stand-side-ams.png (626d075 kit render)"),
       panel(n10, 1060, "N10 kit-b15G on the b10 s2c stand", "views/stand-side-ams.png, side626 camera, S-AXIS pitch %.2f" % POSE["pitch_world"]),
       panel(ov, 1060, "silhouette overlay: red = 626d075 only, cyan = N10 only, grey = both", "same camera and crop (side626 = 626d075 stand-side camera)")],
      "626d075 vs N10: stand side view at the matched camera", ["N10: f139c airframe, r9e gear (bogies rear-low on the seat-solved stops, %s), b10 s2c stand; AirbusA380.blend sha256 %s" % (thl, DV["sha256"][:16])],
      3, B / "626d075-vs-N10-side.png")
# 2. stand vs table
board([panel(Image.open(V / "stand-side-ams.png"), 1200, "Stand scene: S-AXIS pitch %.2f deg, b10 s2c stand" % POSE["pitch_world"], "bogies rear-low on the seat-solved stops: " + thl),
       panel(Image.open(V / "table-side-ams.png"), 1200, "Table scene: pitch 0, bogies flat",
             "%d tyres down, max tyre gap %.3f mm (blend world z)" % (DV["table_tyres"]["tyres"], DV["table_tyres"]["max_gap_mm"]))],
      "N10 stand vs table (AirbusA380.blend scenes 'Stand' and 'Table', owner cameras side626 and table)",
      ["kit-b15G %s; blend sha256 %s" % (IN["ship_set"].split()[1][:16], DV["sha256"][:16])], 2, B / "stand-vs-table.png")
# 3. rear-low bogie close-up (port side: WL and BL in front)
board([panel(Image.open(V / "n10/_src/gearside-ams.png"), 1600, "Main gear, port side (owner gearside camera, ortho): WL and BL bogies rear-low",
             "blend: WL %.3f  BL %.3f deg | r9e gate lines: WL %.3f  BL %.3f deg (G-STOP v2 seat-solved, S-AXIS %.2f)" % (
                 TH["WL"]["theta_w_blend"], TH["BL"]["theta_w_blend"], TH["WL"]["theta_w_pose"], TH["BL"]["theta_w_pose"], POSE["pitch_world"])),
       panel(Image.open(V / "n10/_src/gear626-ams.png"), 1600, "Main gear, 626d075 liftoff zoom camera (gear626)",
             "WR %.3f  BR %.3f deg (blend) | seats (body, deg): %s" % (TH["WR"]["theta_w_blend"], TH["BR"]["theta_w_blend"],
                                                                      "  ".join("%s %.4f" % (g, POSE["theta"][g]["seat_body"]) for g in ("WR", "WL", "BR", "BL"))))],
      "N10 rear-low bogie close-up (Stand scene, r9e hang bogies on the seat-solved stops)",
      ["theta_w measured from the saved blend's world meshes (axle-centre line) = gate-line value within 0.0004 deg; drop = front-axle minus rear-axle tyre bottom: " +
       "  ".join("%s %.3f mm" % (g, TH[g]["drop"]) for g in ("WR", "WL", "BR", "BL"))], 1, B / "rear-low-bogie-closeup.png")
