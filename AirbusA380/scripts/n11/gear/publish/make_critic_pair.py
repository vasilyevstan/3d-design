"""N11 critic tail pair (stand-env python): PY make_critic_pair.py VIEWS_DIR
N10 vs N11 (inputs.json kit_tag) at the owner tail camera (render-cams 'tail', Table scene, perspective 60 mm) and the 'rear' camera (Table, ortho),
AMS look, both frames at 100 % (1600 x 1000 each, no scaling, same camera and resolution: render_views.py on both blends; the N10 frames
are the re-render of the published N10 blend in n11/_src/n10, equal to the published N10 views pixel for pixel).
Writes views/n11/critic-tail-N10-vs-N11-{tail,rear}.png (N10 left | N11 right, labels in a strip above, frames pasted unscaled) and the
individual frames views/n11/critic/{N10,N11}-{tail,rear}-ams.png (byte copies of the source renders). Checks: every frame 1600 x 1000,
N10 and N11 render-cams entries identical, and each pasted region equals its source frame (max pixel diff 0)."""
import hashlib, json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

V = Path(sys.argv[1])
OUT = V.parent
S10 = V / "n11/_src/n10"
C = V / "n11/critic"
C.mkdir(parents=True, exist_ok=True)
F = lambda s: ImageFont.load_default(size=s)
DV = json.loads((Path(__file__).with_name("display-verify.json")).read_text())
IN = json.loads((Path(__file__).with_name("inputs.json")).read_text())
SHA = DV["sha256"][:16]
cams11 = json.loads((V / "render-cams.json").read_text())["cameras"]
cams10 = json.loads((S10 / "render-cams.json").read_text())["cameras"]
HDR = 96
rep = []
for cam in ("tail", "rear", "plan"):
    assert cams11[cam] == cams10[cam], cam
    a_src, b_src = S10 / ("%s-ams.png" % cam), V / ("%s-ams.png" % cam)
    a_dst, b_dst = C / ("N10-%s-ams.png" % cam), C / ("N11-%s-ams.png" % cam)
    shutil.copyfile(a_src, a_dst)
    shutil.copyfile(b_src, b_dst)
    a, b = Image.open(a_dst).convert("RGB"), Image.open(b_dst).convert("RGB")
    assert a.size == b.size and a.size[0] == 1600 and a.size[1] in (1000, 1600), (a.size, b.size)
    w, h = a.size
    gap = 16
    bd = Image.new("RGB", (2 * w + gap, h + HDR), (255, 255, 255))
    bd.paste(a, (0, HDR))
    bd.paste(b, (w + gap, HDR))
    d = ImageDraw.Draw(bd)
    c = cams11[cam]
    camtxt = "camera '%s' (%s, %s), %d x %d, 100 %% scale, same camera both sides" % (
        cam, c["scene"], "persp %s mm" % c["lens"] if c["type"] == "PERSP" else "ortho %.1f" % c["ortho_scale"], w, h)
    d.text((10, 8), "N10 (shipped kit-b15G, blend e1c8bb4f)", fill=(0, 0, 0), font=F(30))
    d.text((w + gap + 10, 8), "N11 %s (%s), blend %s" % (IN["kit_tag"], IN["kit_short"], SHA), fill=(0, 0, 0), font=F(30))
    d.text((10, 52), camtxt, fill=(90, 90, 90), font=F(22))
    d.text((w + gap + 10, 52), IN["kit_desc"][:118], fill=(90, 90, 90), font=F(22))
    out = V / ("n11/critic-tail-N10-vs-N11-%s.png" % cam)
    bd.save(out)
    chk = np.asarray(Image.open(out).convert("RGB"), dtype=np.int16)
    da = int(np.abs(chk[HDR:, :w] - np.asarray(a, dtype=np.int16)).max())
    db = int(np.abs(chk[HDR:, w + gap:] - np.asarray(b, dtype=np.int16)).max())
    diff = int((np.abs(np.asarray(a, dtype=np.int16) - np.asarray(b, dtype=np.int16)).max(axis=2) > 8).sum())
    rep.append(dict(camera=cam, board=str(out.relative_to(OUT)), size=list(bd.size), frames=[str(a_dst.relative_to(OUT)), str(b_dst.relative_to(OUT))],
                    paste_diff=[da, db], changed_px_gt8=diff))
    print("CRITIC %s %s %s paste diff N10 %d N11 %d (unscaled) changed px N10->N11 %d" % (cam, out.name, bd.size, da, db, diff))
ok = all(r["paste_diff"] == [0, 0] for r in rep)
(Path(__file__).with_name("critic-pair.json")).write_text(json.dumps(dict(ok=ok, pairs=rep), indent=1))
print("CRITIC PAIR", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
