"""B12 output sheets (FINAL-K K7): views/acap-3view.png (one consolidated grey sheet: side with the ACAP p28 overlay as
registered by figures.py, plan, front) and views/c28-vs-c29.png (C28 = git HEAD Boeing747/views, C29 = this build).
usage: b12_sheet.py OUT"""
import subprocess, sys, io
from pathlib import Path
from PIL import Image, ImageDraw
out = Path(sys.argv[1]); v = out / "views"; HERE = Path(__file__).resolve().parent


def lab(im, t):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, im.width, 34), fill="#20242a"); d.text((12, 10), t, fill="#f3f1e9"); return im


def fit(im, w):
    return im.resize((w, int(im.height * w / im.width)))


side = v / "overlay-p028-side.png" if (v / "overlay-p028-side.png").exists() else v / "profile.png"
tiles = [lab(fit(Image.open(side).convert("RGB"), 1600), f"SIDE: {side.name} (ACAP p28 overlay, figures.py registration)"),
         lab(fit(Image.open(v / "plan.png").convert("RGB"), 1600), "PLAN: plan.png (grey Workbench, ortho)"),
         lab(fit(Image.open(v / "front.png").convert("RGB"), 1600), "FRONT: front.png (grey Workbench, ortho)")]
S = Image.new("RGB", (1600, sum(t.height for t in tiles)), "#c8c8c8"); y = 0
for t in tiles:
    S.paste(t, (0, y)); y += t.height
S.save(v / "acap-3view.png")
rows = []
for n in ("cover.png", "profile.png", "front.png"):
    try:
        b = subprocess.run(["git", "-C", str(HERE.parent), "show", f"HEAD:Boeing747/views/{n}"], capture_output=True, check=True).stdout
    except subprocess.CalledProcessError:
        continue
    a = fit(Image.open(io.BytesIO(b)).convert("RGB"), 900); c = fit(Image.open(v / n).convert("RGB"), 900)
    r = Image.new("RGB", (1800, max(a.height, c.height)), "white"); r.paste(lab(a, f"C28 (git HEAD) {n}"), (0, 0)); r.paste(lab(c, f"C29 run {out.name} {n}"), (900, 0))
    rows.append(r)
P = Image.new("RGB", (1800, sum(r.height for r in rows)), "white"); y = 0
for r in rows:
    P.paste(r, (0, y)); y += r.height
P.save(v / "c28-vs-c29.png")
print(f"B12 sheets: {v / 'acap-3view.png'} ({side.name}), {v / 'c28-vs-c29.png'} ({len(rows)} pairs)")
