"""N12 PUBLISH boards (stand-env python). usage: make_boards_n12.py VIEWS_DIR
Writes VIEWS_DIR/n12/:
  the R2.6 owner boards R2.6-1-photo-pairs, R2.6-2-runway-side, R2.6-3-owner-camera, R2.6-4-proportions;
  the usual N11-vs-N12 boards N11-vs-N12-side, stand-vs-table (N12), N11-vs-N12-gear, bogie-closeup-N11-rear-low-vs-N12-front-low,
  stand-height-N11-vs-N12;
  boards.json (every views/n12/*.png, including gvis-N12-d9-items.png from run_gvis_n12.sh; the G-VIS summary; the PnP numbers).
Inputs (HERE = the published scripts dir): inputs.json, display-verify.json, pose.json, stand-heights-n11/n12.json (stand_heights.py),
proportions-n11/n12.json (proportions_n12.py), pnp-cams.json (pnp_cams_n12.py: the critic's cameras, angles, hubs, licences), owner-cam.json,
g_tailstrike.log, photo-bogie-picks.json, owner-N12.png (the owner's N11 viewport screenshot). VIEWS_DIR/n12/_src: the PnP / runway / owner
renders (render_pnp.py, pnp-render-n11/n12.json), the N12 gearside / gear626, and the N11 re-renders in n11/ (equal to the published N11 views
pixel for pixel; n11/n12/_src holds the N11 gearside / gear626). Also the critic's photos (n12/critic/refs), the N11 publish pose.json and
display-verify.json (next to inputs.json n11_pose), the S-HEIGHT lines of both stands' world-gate logs (inputs.json stand_gates) and
VIEWS_DIR/../data/gvis-n12.txt."""
import json, math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
V = Path(sys.argv[1]); B = V / "n12"; B.mkdir(parents=True, exist_ok=True); SRC = B / "_src"; S11 = SRC / "n11"
J = lambda p: json.loads(Path(p).read_text())
IN = J(HERE / "inputs.json"); R = Path(IN["R"])
DV = J(HERE / "display-verify.json"); POSE = J(HERE / "pose.json")
N11P = Path(IN["n11_pose"]).parent
POSE11 = J(N11P / "pose.json"); DV11 = J(N11P / "display-verify.json")
H = {k: J(HERE / ("stand-heights-%s.json" % k)) for k in ("n11", "n12")}
PR = {k: J(HERE / ("proportions-%s.json" % k)) for k in ("n11", "n12")}
PC = J(HERE / "pnp-cams.json")["photos"]; OC = J(HERE / "owner-cam.json"); PK = J(HERE / "photo-bogie-picks.json")
CR = J(R / "n12/critic/pnp_results_v3.json")
PN = {k: J(SRC / ("pnp-render-%s.json" % k)) for k in ("n11", "n12")}
TH, TH11 = DV["stand_theta_w"], DV11["stand_theta_w"]
SHA = DV["sha256"][:16]
KD = re.sub(r"^N12 ", "", IN["kit_desc"])
P12, P11 = POSE["pitch_world"], POSE11["pitch_world"]
F = lambda s: ImageFont.load_default(size=s)
HANDS = ("WR", "WL", "BR", "BL")
COL = dict(WL=(225, 30, 30), WR=(255, 130, 0), BL=(0, 90, 230), BR=(0, 160, 160))
CRITIC = dict(WL="WLG_port", WR="WLG_stbd", BL="BLG_port", BR="BLG_stbd")
UVK = dict(WL="wlg_l", WR="wlg_r", BL="blg_l", BR="blg_r")
PHOTO = dict(TO4_DAIMA=("to_daima_str_full.jpg", "TO4 Lufthansa D-AIMA, take-off at Stuttgart", "Wikimedia Commons, public domain"),
             TO2_A6EOC=("to_a6eoc_lax_full.jpg", "TO2 Emirates A6-EOC, take-off at LAX (15 Apr 2015)", "Eric Salard, CC BY-SA 2.0, via Wikimedia Commons"))
GVIS = [l for l in (V.parent / "data/gvis-n12.txt").read_text().splitlines() if l.startswith("G-VIS N12 d9 items:")][-1]
TS = [l for l in (HERE / "g_tailstrike.log").read_text().splitlines() if l.startswith("G-TAILSTRIKE N12 posed")][-1]
checks = []


def check(name, ok, txt):
    checks.append((name, bool(ok))); print("CHECK %s: %s -> %s" % (name, txt, "PASS" if ok else "FAIL"), flush=True)


def sheight(rel):
    t = (R / rel).read_text()
    m = re.search(r"GATE S-HEIGHT: belly at M above the deposited base top ([\d.]+): min ([\d.]+).*?lowest main tyre over the sweep[^:]*: ([\d.]+) at", t)
    return dict(base=float(m.group(1)), belly=float(m.group(2)), tyre=float(m.group(3)), src="%s line %d" % (rel, t[:m.start()].count("\n") + 1))


SG = IN["stand_gates"]
GATE = dict(n11=sheight(SG[[k for k in SG if k.startswith("N11")][0]]), n12=sheight(SG[[k for k in SG if k.startswith("N12")][0]]))


def panel(im, w, label, sub=None):
    im = im.convert("RGB"); h = round(im.height * w / im.width); im = im.resize((w, h), Image.LANCZOS) if im.width != w else im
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
    d = ImageDraw.Draw(out); fs = 32
    while fs > 20 and d.textlength(title, font=F(fs)) > wide - 20:
        fs -= 1
    d.text((10, 12), title, fill="black", font=F(fs))
    y = 60
    for r, h in zip(rows, rh):
        for i, p in enumerate(r):
            out.paste(p, (i * (w + 12), y))
        y += h + 12
    for j, t in enumerate(lines):
        d.text((10, y - 6 + 34 * j), t, fill=(40, 40, 40), font=F(22))
    out.save(path, optimize=True); print("BOARD", path.name, out.size, "footer lines", len(lines), flush=True)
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


def img(p):
    return Image.open(p).convert("RGB")


def same(a, b):
    assert a.size == b.size, (a.size, b.size)
    return a, b


def th_line(T, key="theta_w_blend", fmt="%+.2f"):
    return "theta_w " + "  ".join(("%s " + fmt) % (g, T[g][key]) for g in HANDS) + " deg"


made = []

# ---------------------------------------------------------------- R2.6-1 photo pairs: photo | N12 | N12-RL at the critic's PnP cameras
def crop_box(pts, aspect=2.0, grow=1.5):
    P = np.array(pts, float); (x0, y0), (x1, y1) = P.min(0), P.max(0)
    w = max((x1 - x0) * grow, (y1 - y0) * grow * aspect); h = w / aspect; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return [int(round(cx - w / 2)), int(round(cy - h / 2)), int(round(cx + w / 2)), int(round(cy + h / 2))]


def lined(im, box, W, lines, centre=None):
    c = im.convert("RGB").crop(box); s = W / c.width; c = c.resize((W, round(c.height * s)), Image.LANCZOS); d = ImageDraw.Draw(c)
    q = lambda p: ((p[0] - box[0]) * s, (p[1] - box[1]) * s)
    for h, (pf, pr, txt) in lines.items():
        a, b = q(pf), q(pr)
        d.line([a, b], fill=COL[h], width=4)
        for e in ([q(centre[h])] if centre else [a, b]):
            d.ellipse([e[0] - 6, e[1] - 6, e[0] + 6, e[1] + 6], outline=COL[h], width=3)
    placed = []
    for h, (pf, pr, txt) in lines.items():
        b = q(pr); tx, ty = b[0] + 10, b[1] - 13; tw = d.textlength(txt, font=F(24))
        while any(tx - 3 < x1 and tx + tw + 3 > x0 and ty - 2 < y1 and ty + 27 > y0 for x0, y0, x1, y1 in placed):
            ty += 31
        placed.append((tx - 3, ty - 2, tx + tw + 3, ty + 27))
        d.rectangle(placed[-1], fill=(255, 255, 255)); d.text((tx, ty), txt, fill=COL[h], font=F(24))
    return c


pp, foot_rows = [], []
for pid in ("TO4_DAIMA", "TO2_A6EOC"):
    fn, what, lic = PHOTO[pid]
    ph = Image.open(R / "n12/critic/refs" / fn); cam = PC[pid]; rr = PN["n12"]["renders"][pid]
    m12, mrl = rr["n12"], rr["n12rl"]
    r12, rrl = img(m12["png"]), img(mrl["png"])
    check("PHOTO-SIZE %s" % pid, ph.size == tuple(cam["size"]) == r12.size == rrl.size, "photo %s, critic %s, N12 render %s, N12-RL render %s" % (ph.size, tuple(cam["size"]), r12.size, rrl.size))
    crit = {h: [b for b in cam["bogies"] if b["label"].startswith(CRITIC[h])][0] for h in HANDS}
    pick = {h: PK[pid][h] for h in HANDS}
    lm = [e for e in CR if e["id"] == pid][0]["cam"]["per_lm"]
    near = {h: math.dist(cam["uv_pred"][UVK[h]], pick[h]) for h in HANDS if lm[UVK[h]] <= 10}
    pl = {}
    for h in HANDS:
        L = math.dist(m12["lines"][h]["front_px"], m12["lines"][h]["rear_px"]); a = math.radians(crit[h]["raw_2d_front_low_deg"]); c = pick[h]
        f = (c[0] - L / 2 * math.cos(a), c[1] + L / 2 * math.sin(a)); r = (c[0] + L / 2 * math.cos(a), c[1] - L / 2 * math.sin(a))
        pl[h] = (f, r, "%s %+.1f" % (h, crit[h]["raw_2d_front_low_deg"]))
        back = math.degrees(math.atan2(f[1] - r[1], r[0] - f[0]))
        assert abs(back - crit[h]["raw_2d_front_low_deg"]) < 0.01, (pid, h, back)
    pts = [p for m in (m12, mrl) for h in HANDS for p in (m["lines"][h]["front_px"], m["lines"][h]["rear_px"])] + [p for h in HANDS for p in pl[h][:2]]
    box = crop_box(pts)
    ml = lambda m: {h: (m["lines"][h]["front_px"], m["lines"][h]["rear_px"], "%s %+.1f" % (h, m["lines"][h]["angle_2d_front_low_deg"])) for h in HANDS}
    a2 = lambda m, k: "  ".join("%s %+.2f" % (h, m["lines"][h][k]) for h in ("WL", "WR", "BL", "BR"))
    pp += [panel(lined(ph, box, 1000, pl, centre=pick), 1000, "%s (photo crop)" % what,
                 "critic 2-D: " + "  ".join("%s %+.2f" % (h, crit[h]["raw_2d_front_low_deg"]) for h in ("WL", "WR", "BL", "BR")) + "; world " +
                 " ".join("%+.1f" % crit[h]["theta_world_deg"] for h in ("WL", "WR", "BL", "BR"))),
           panel(lined(r12, box, 1000, ml(m12)), 1000, "N12 at the critic's %s camera (Stand, pitch %.3f)" % (pid.split("_")[0], P12),
                 "2-D: " + a2(m12, "angle_2d_front_low_deg") + " | world " + " ".join("%+.2f" % m12["lines"][h]["world_front_low_deg"] for h in ("WL", "WR", "BL", "BR"))),
           panel(lined(rrl, box, 1000, ml(mrl)), 1000, "N12-RL: N11 kit-b18 gear plates rear-low, Stand pitch %.3f" % P12,
                 "2-D: " + a2(mrl, "angle_2d_front_low_deg") + " | world " + " ".join("%+.2f" % mrl["lines"][h]["world_front_low_deg"] for h in ("WL", "WR", "BL", "BR")))]
    if near:
        check("PICKS %s" % pid, max(near.values()) <= 25, "critic uv_pred hubs with fit residual <= 10 px vs the by-eye bogie centres: " + " ".join("%s %.1f px" % kv for kv in near.items()) + " (<= 25)")
    foot_rows.append("%s: crop box x %d..%d, y %d..%d (full-size px; the same box on all three panels, renders at the photo's size); camera re-fitted on the model's rigid landmarks, rms %.1f px (the critic's own fit to the photo %.1f px), N12 render camera check %.4f px; photo: %s (%s), crop."
                     % (pid, box[0], box[2], box[1], box[3], cam["fit"]["rms_px"], cam["critic"]["rms_px"], rr["camcheck_max_px"], cam["url"], lic))
made.append(board(pp, "R2.6-1 bogie attitude at take-off: photo | N12 | N12-RL at the critic's PnP cameras (same crop; nose left; 2-D angle front-low +, deg)",
                  ["Lines: models = the axle-centre line of each bogie from the render (render_pnp.py); photos = the critic's measured 2-D angle (n12/critic/pnp_results_v3.json raw_2d_front_low_deg) "
                   "drawn through the bogie centre picked by eye (photo-bogie-picks.json; circle), length = the N12 bogie's projected length. WL/WR = wing gear port (near) / starboard (far), BL/BR = body gear.",
                   "The photos are airborne with the oleos fully extended (AC p87 +2.3..+2.9 mm at 1:200) and the cameras fit to ~13 / ~25 px, so the photo bogies hang lower and sit tens of px from the model's: compare the angles, not the positions. "
                   "N12 world angles W %+.2f / %+.2f, B %+.2f / %+.2f (G-BOGIE-DIR band W +7.0..+10.0, B +0.5..+3.0)." % (TH["WR"]["theta_w_blend"], TH["WL"]["theta_w_blend"], TH["BR"]["theta_w_blend"], TH["BL"]["theta_w_blend"])] + foot_rows,
                  3, B / "R2.6-1-photo-pairs.png"))

# ---------------------------------------------------------------- R2.6-2 runway line, side view: N11 vs N12
def runway_panels(tag):
    T = PN[tag]["runway"]; side, zoom = img(T["side_png"]), img(T["zoom_png"]); col = (0, 150, 60); red = (215, 0, 0)
    d = ImageDraw.Draw(side); y = T["runway_px_row"]; u, v = T["tail_low_px"]
    d.line([(0, y), (side.width, y)], fill=col, width=3); d.ellipse([u - 12, v - 12, u + 12, v + 12], outline=red, width=4)
    d.text((20, y + 8), "runway line (lowest tyre tread)", fill=col, font=F(34))
    d = ImageDraw.Draw(zoom); y = T["zoom_runway_row"]; u, v = T["zoom_tail_low_px"]; mmpx = T["zoom_mm_per_px"]
    d.line([(0, y), (zoom.width, y)], fill=col, width=3); d.ellipse([u - 10, v - 10, u + 10, v + 10], outline=red, width=4)
    x = u + 60; d.line([(x, y), (x, v)], fill=red, width=4)
    for yy, s in ((y, 1 if v > y else -1), (v, -1 if v > y else 1)):
        d.polygon([(x - 9, yy + 16 * s), (x + 9, yy + 16 * s), (x, yy)], fill=red)
    d.text((x + 16, (y + v) / 2 - 22), "%+.2f mm" % T["delta_mm"], fill=red, font=F(44))
    d.text((20, y + 8), "runway line", fill=col, font=F(30))
    sb = 2.0 / mmpx; d.line([(40, zoom.height - 50), (40 + sb, zoom.height - 50)], fill=(0, 0, 0), width=6)
    d.text((40, zoom.height - 44), "2 mm (%.2f mm/px)" % mmpx, fill=(0, 0, 0), font=F(26))
    assert abs(abs(v - y) * mmpx - abs(T["delta_mm"])) < 0.15, (tag, v, y, T["delta_mm"])
    return side, zoom, T


s11, z11, T11 = runway_panels("n11"); s12, z12, T12 = runway_panels("n12"); same(s11, s12); same(z11, z12)
check("RUNWAY", T11["delta_mm"] < 0 < 2.0 <= T12["delta_mm"], "N11 %+.3f mm (strike), N12 %+.3f mm (>= +2.00)" % (T11["delta_mm"], T12["delta_mm"]))
made.append(board([panel(s11, 1400, "N11 (published): Stand pitch %.2f, b10 s3c stand" % P11, "lowest airframe point aft of the rear tyres %+.2f mm from the runway line: TAIL STRIKE" % T11["delta_mm"]),
                   panel(s12, 1400, "N12: Stand pitch %.3f, %s" % (P12, IN["stand_label"]), "lowest airframe point aft of the rear tyres %+.2f mm above the runway line" % T12["delta_mm"]),
                   panel(z11, 1400, "N11 zoom at the low point (world x %.1f)" % T11["tail_low_world"][0], "%+.3f mm (0.05 mm/px ortho)" % T11["delta_mm"]),
                   panel(z12, 1400, "N12 zoom at the low point (world x %.1f)" % T12["tail_low_world"][0], "%+.3f mm (0.05 mm/px ortho)" % T12["delta_mm"])],
                  "R2.6-2 runway line, side view from port: N11 at %.2f deg (%+.2f mm) vs N12 at %.3f deg (%+.2f mm)" % (P11, T11["delta_mm"], P12, T12["delta_mm"]),
                  ["Runway line = the horizontal through the lowest tyre-tread point of the posed Stand scene (the aircraft rotating about its rear main tyres); the value = the lowest airframe point aft of the rearmost tyre minus the runway line (render_pnp.py tail(), the G-TAILSTRIKE posed reader). Same ortho side camera for both blends; red circle = the low point.",
                   TS + " (g_tailstrike.log)."],
                  2, B / "R2.6-2-runway-side.png"))

# ---------------------------------------------------------------- R2.6-3 the owner's camera: N11 vs N12
own = Image.open(HERE / "owner-N12.png").convert("RGB"); o11 = img(PN["n11"]["owner"]["png"]); o12 = img(PN["n12"]["owner"]["png"]); same(o11, o12)
check("OWNER-SIZE", o12.size == (2 * own.width, 2 * own.height), "screenshot %s x2 = render %s" % (own.size, o12.size))
ov = silhouette_overlay(o11, o12); print("OVERLAY owner-cam N11-only", ov[1], "N12-only", ov[2], "both", ov[3])
fit = OC["fit"]
made.append(board([panel(own.resize(o12.size, Image.LANCZOS), 1800, "owner-N12.png: the owner's viewport screenshot of N11 (x2)", "the owner's own camera"),
                   panel(o11, 1800, "N11 blend at the owner camera re-solved from the screenshot (approximate)",
                         "%d landmarks picked by eye, rms %.1f px, max %.1f px; camera at (%.1f, %.1f, %.1f), f %.0f px" % (len(fit["points"]), fit["rms_px"], max(fit["residual_px"].values()), *OC["cam_location"], OC["f_px"])),
                   panel(o12, 1800, "N12 blend, the same world camera (Stand pitch %.3f on %s)" % (P12, IN["stand_label"]), "bogies front-low: " + th_line(TH)),
                   panel(ov[0], 1800, "overlay: red = N11 only, cyan = N12 only, grey = both", "px %d / %d, both %d" % ov[1:])],
                  "R2.6-3 the owner's camera (owner-N12.png): N11 vs N12",
                  ["The camera is re-solved in the N11 Stand scene's world frame from landmarks picked by eye on the screenshot (owner_cam_n12.py, owner-picks.json): approximate. N12 is drawn with the same world camera, so the lower stand pitch (%.3f vs %.2f) shows as the aircraft rotating nose-down about the stand socket." % (P12, P11)],
                  1, B / "R2.6-3-owner-camera.png"))

# ---------------------------------------------------------------- R2.6-4 proportions: AC p37 MRW vs model
def table(rows, colw, head=(), fs=26, rh=46):
    im = Image.new("RGB", (sum(colw) + 20, rh * len(rows) + 20), "white"); d = ImageDraw.Draw(im); y = 10
    for i, r in enumerate(rows):
        if i in head:
            d.rectangle([10, y, im.width - 10, y + rh], fill=(222, 228, 240))
        x = 10
        for c, w in zip(r, colw):
            d.text((x + 8, y + 9), str(c), fill="black", font=F(fs)); x += w
        d.line([10, y + rh, im.width - 10, y + rh], fill=(190, 190, 190), width=1); y += rh
    return im


a, b = PR["n11"], PR["n12"]
AC = [("BF1 belly-fairing low point (x 160..180)", "BF1", 8.30), ("VT fin top", "VT", 120.85), ("N1 inboard nacelle low point", "N1", 5.25),
      ("N2 outboard nacelle low point", "N2", 9.50), ("length", "length", 363.65), ("span", "span", 398.75)]
rows = [("dimension (mm, 1:200)", "AC p37 MRW / 200", "N11 model", "N12 model", "N12 - AC")]
rows += [(t, "%.2f" % v, "%.3f" % a[k], "%.3f" % b[k], "%+.3f" % (b[k] - v)) for t, k, v in AC]
CH = [("WLG", "WL", "3.47 (2.99..3.75)", "0.9..1.1", "+2.66"), ("BLG", "BL", "3.76 (3.54..4.00)", "1.0..1.25", "+2.33"), ("NLG", "N", "4.25 (4.05..4.45)", "1.4..1.5", "+2.88")]
rows += [("leg (two different measures, see note)", "photos: TOTAL chrome", "N11: gland-tyre top", "N12: gland-tyre top", "static TOTAL est. / AC p87")]
rows += [(u, ph, "%.2f" % a["chrome"][k]["chrome_above_tyre"], "%.2f" % b["chrome"][k]["chrome_above_tyre"], "%s / %s" % (st, ex)) for u, k, ph, st, ex in CH]
check("PROPORTIONS-AC", all(abs(b[k] - v) <= 0.30 for _, k, v in AC), "N12 - AC: " + " ".join("%s %+.3f" % (k, b[k] - v) for _, k, v in AC) + " (|d| <= 0.30)")
check("PROPORTIONS-N11", all(abs(a[k] - b[k]) < 1e-6 for _, k, _ in AC), "N12 airframe heights = N11 (kit-b18 airframe; legs unchanged)")
tim = table(rows, [640, 360, 330, 330, 400], head=(0, 7))
made.append(board([panel(tim, tim.width, "AC p37 (MRW) heights and lengths / 200 vs the model's Table scene; static-leg chrome vs airborne photos",
                         "Table scene: pitch 0, 22 tyres on z 0 (max gap %.3f mm); values measured on each blend by proportions_n12.py" % DV["table_tyres"]["max_gap_mm"])],
                  "R2.6-4 proportions: AC p37 MRW vs model (N11 and N12)",
                  ["AC values: Airbus A380 AC p37 (MRW static) / 200, as in N12-critic.md section 3. Model: lowest fuselage point in x 160..180 (BF1), fin top (VT), lowest inboard / outboard nacelle point (N1 / N2), overall length and span.",
                   "Two different measures, do not compare across columns: the MODEL columns are gland - tyre top only (white gland bottom minus the unit's tyre top: WLG 0.67 / BLG 0.93 / NLG 0.07 mm); the model's exposed silver piston below the gland is about 2.2 / 2.4 / 2.41 mm (critic N12-critic-val 3.2).",
                   "PHOTOS and STATIC EST. columns are TOTAL exposed chrome piston (gland to fork / yoke): airborne photos 3.47 / 3.76 / 4.25 mm (critic section 2: TO2/TO3/TO4/APP1/APP2); static est. = the critic's full-size static estimate / 200; AC p87 = the airborne pit extension / 200.",
                   "R3 (lead): option A, static legs kept (G1W bytes = kit-b18, N leg = d9), so N12 = N11 here; the N12 change is the bogie hang on the stand only (front-low, R2). A 300 t stretch (option 2) would still show only 1.07..1.93 mm of chrome against 3.0..4.45 mm airborne."],
                  1, B / "R2.6-4-proportions.png"))

# ---------------------------------------------------------------- usual boards
# side at the stand camera: N11 vs N12
n11s, n12s = img(S11 / "stand-side-ams.png"), img(V / "stand-side-ams.png"); same(n11s, n12s)
ov = silhouette_overlay(n11s, n12s); print("OVERLAY stand-side N11-only", ov[1], "N12-only", ov[2], "both", ov[3])
made.append(board([panel(n11s, 1060, "N11 (published, kit-b18): d9 gear rear-low, b10 s3c", "S-AXIS %.2f; %s" % (P11, th_line(TH11))),
                   panel(n12s, 1060, "N12: e1 gear front-low, %s" % IN["stand_label"], "S-AXIS %.3f; %s" % (P12, th_line(TH))),
                   panel(ov[0], 1060, "overlay: red = N11 only, cyan = N12 only", "px %d / %d, both %d" % ov[1:])],
                  "N11 vs N12: stand side view at the matched camera (stand-side)",
                  ["Same camera and crop. N11 = the published N11 view, re-rendered from the N11 blend with this render_views.py (equal pixel for pixel). N12 = %s; AirbusA380.blend sha256 %s." % (KD, SHA)],
                  3, B / "N11-vs-N12-side.png"))

# stand vs table (N12)
made.append(board([panel(img(V / "stand-side-ams.png"), 1200, "Stand scene: S-AXIS pitch %.3f, %s" % (P12, IN["stand_label"]), "bogies front-low at the deposited hangs: " + th_line(TH)),
                   panel(img(V / "table-side-ams.png"), 1200, "Table scene: pitch 0, bogies flat",
                         "%d tyres down, max tyre gap %.3f mm (blend world z)" % (DV["table_tyres"]["tyres"], DV["table_tyres"]["max_gap_mm"]))],
                  "N12 stand vs table (AirbusA380.blend scenes 'Stand' and 'Table', owner cameras stand-side and table-side)",
                  ["N12 = %s; every part = the print STL; blend sha256 %s" % (KD, SHA), "Stand pitch %.3f = %s" % (P12, POSE["pitch_source"])],
                  2, B / "stand-vs-table.png"))

# gear: N11 vs N12
rows_ = [("gearside", "n12/_src/gearside-ams.png", "n12/_src/gearside-ams.png", "port main gear close-up (gearside ortho, Stand)"),
         ("gear626", "n12/_src/gear626-ams.png", "n12/_src/gear626-ams.png", "liftoff zoom (gear626, Stand)"),
         ("gear-nose", "gear-nose-ams.png", "gear-nose-ams.png", "nose gear (Table)"), ("gear-wing", "gear-wing-ams.png", "gear-wing-ams.png", "WL wing gear (Table)"),
         ("gear-body", "gear-body-ams.png", "gear-body-ams.png", "BL body gear (Table)"), ("table-side", "table-side-ams.png", "table-side-ams.png", "table side, 22 tyres down (Table)")]
pp = []
for name, r11, r12, what in rows_:
    a_, b_ = img(S11 / r11), img(V / r12); same(a_, b_)
    st = name in ("gearside", "gear626")
    pp += [panel(a_, 900, "N11 d9 rear-low: " + what, "S-AXIS %.2f; %s" % (P11, th_line(TH11)) if st else "published N11 view"),
           panel(b_, 900, "N12 e1 front-low: " + what, "S-AXIS %.3f; %s" % (P12, th_line(TH)) if st else "views/" + r12)]
made.append(board(pp, "N11 vs N12 gear (Stand rows: N11 rear-low on the d9 stops, N12 front-low at the deposited hangs; Table rows flat, pitch 0)",
                  ["Same cameras. The two Stand-row cameras (gearside ortho, gear626 = 626d075 liftoff zoom) follow the aircraft: raised by M world z - 51.000 (both N11 and N12: M %.3f above the base top %.3f)." % (H["n12"]["M_above_base_top"], H["n12"]["base_top"]),
                   "theta_w = the axle-centre line in the saved blend's world meshes, front-low +; drops (front minus rear axle tyre bottom) N12 " + "  ".join("%s %+.3f" % (g, TH[g]["drop"]) for g in HANDS) +
                   " mm, N11 " + "  ".join("%s %+.3f" % (g, TH11[g]["drop"]) for g in HANDS) + " mm. Table: N12 %d tyres down, max gap %.3f mm." % (DV["table_tyres"]["tyres"], DV["table_tyres"]["max_gap_mm"])],
                  2, B / "N11-vs-N12-gear.png"))

# bogie close-up: N11 rear-low vs N12 front-low
pp = []
for name, what in (("gearside", "port main gear, owner gearside ortho camera: WL and BL"), ("gear626", "626d075 liftoff zoom camera (gear626): WR and BR")):
    a_, b_ = img(S11 / "n12/_src" / (name + "-ams.png")), img(SRC / (name + "-ams.png")); same(a_, b_)
    g = ("WL", "BL") if name == "gearside" else ("WR", "BR")
    pp += [panel(a_, 1200, "N11 rear-low: " + what, "blend theta_w %s %+.3f  %s %+.3f deg (S-AXIS %.2f)" % (g[0], TH11[g[0]]["theta_w_blend"], g[1], TH11[g[1]]["theta_w_blend"], P11)),
           panel(b_, 1200, "N12 front-low: " + what, "blend theta_w %s %+.3f  %s %+.3f deg (S-AXIS %.3f)" % (g[0], TH[g[0]]["theta_w_blend"], g[1], TH[g[1]]["theta_w_blend"], P12))]
made.append(board(pp, "Bogie close-up: N11 rear-low (d9 stops) vs N12 front-low (deposited hangs), Stand scene",
                  ["N12 seats (body, deg): " + "  ".join("%s %.4f" % (g, POSE["theta"][g]["seat_body"]) for g in HANDS) + "; theta_w from the saved blend = the pose within %.4f deg. G-BOGIE-DIR (world W +7.0..+10.0, B +0.5..+3.0): N12 W %+.2f / %+.2f, B %+.2f / %+.2f."
                   % (max(abs(TH[g]["delta"]) for g in HANDS), TH["WR"]["theta_w_blend"], TH["WL"]["theta_w_blend"], TH["BR"]["theta_w_blend"], TH["BL"]["theta_w_blend"])],
                  2, B / "bogie-closeup-N11-rear-low-vs-N12-front-low.png"))


# stand height: N11 vs N12
def annotate(im, h, g, tag, col, labels=True):
    im = im.copy(); d = ImageDraw.Draw(im)
    vb = h["px"]["base_top"][1]
    d.line([(40, vb), (1120, vb)], fill=(90, 90, 90), width=2)
    if labels:
        d.text((44, vb + 6), "base top (blend %.3f; deposited %.3f)" % (h["base_top"], g["base"]), fill=(60, 60, 60), font=F(22))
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


m = mask(n11s) | mask(n12s); ys = np.where(m.any(1))[0]
top, bot = max(0, ys.min() - 60), min(n12s.height, int(max(H["n12"]["px"]["base_top"][1], ys.max())) + 50)
crop = (0, top, n12s.width, bot)
a11 = annotate(n11s, H["n11"], GATE["n11"], "N11", (200, 30, 30)); a12 = annotate(n12s, H["n12"], GATE["n12"], "N12", (0, 120, 190))
o = silhouette_overlay(n11s, n12s)[0]
o = annotate(annotate(o, H["n11"], GATE["n11"], "N11", (200, 30, 30), False), H["n12"], GATE["n12"], "N12", (0, 120, 190), False)
d11, d12 = H["n11"], H["n12"]
made.append(board([panel(a11.crop(crop), 1600, "N11: b10 s3c stand, S-AXIS %.2f" % P11, "gate S-HEIGHT: belly at M %.2f, lowest main tyre over the sweep %.2f (%s)" % (GATE["n11"]["belly"], GATE["n11"]["tyre"], GATE["n11"]["src"])),
                   panel(a12.crop(crop), 1600, "N12: %s, S-AXIS %.3f" % (IN["stand_label"], P12), "gate S-HEIGHT: belly at M %.2f, lowest main tyre over the sweep %.2f (%s)" % (GATE["n12"]["belly"], GATE["n12"]["tyre"], GATE["n12"]["src"])),
                   panel(o.crop(crop), 1600, "overlay: red = N11 only, cyan = N12 only, grey = both (same stand-side camera); dashed: belly at M and lowest main tyre",
                         "N12 - N11: belly at M %+.2f (gate) / %+.2f (blend); lowest main tyre %+.2f (gate) / %+.2f (blend)" % (GATE["n12"]["belly"] - GATE["n11"]["belly"], d12["M_above_base_top"] - d11["M_above_base_top"],
                                                                                                                      GATE["n12"]["tyre"] - GATE["n11"]["tyre"], d12["lowest_main_tyre"]["above_base_top"] - d11["lowest_main_tyre"]["above_base_top"]))],
                  "Stand height: N11 (s3c) vs N12 (%s), stand side view, heights in mm above the stand base top" % IN["stand_label"],
                  ["Gate values = S-HEIGHT on the deposited (sliced) stand, above the deposited base top; the tyre gate is the minimum over the bogie sweep -7 deg..stop+1. Blend values = stand_heights.py on each AirbusA380.blend (design STL, base top %.3f; M = the socket point on the belly through the aircraft matrix; tyre = the lowest main-tyre vertex at rest). Nose tyre above the base top: N11 %.2f, N12 %.2f."
                   % (d12["base_top"], d11["lowest_nose_tyre"]["above_base_top"], d12["lowest_nose_tyre"]["above_base_top"])],
                  1, B / "stand-height-N11-vs-N12.png"))

# ---------------------------------------------------------------- boards.json
names = sorted(p.name for p in B.glob("*.png"))
assert "gvis-N12-d9-items.png" in names, names
assert all(p.name in names for p in made)
pnp = dict(camcheck_max_px={pid: PN["n12"]["renders"][pid]["camcheck_max_px"] for pid in PC},
           camera_rms_px={pid: dict(model_refit=PC[pid]["fit"]["rms_px"], critic=PC[pid]["critic"]["rms_px"]) for pid in PC},
           lines={pid: {m_: {h: dict(angle_2d=PN["n12"]["renders"][pid][m_]["lines"][h]["angle_2d_front_low_deg"], world=PN["n12"]["renders"][pid][m_]["lines"][h]["world_front_low_deg"])
                             for h in HANDS} for m_ in ("n12", "n12rl")} for pid in PC},
           critic={pid: {h: dict(angle_2d=[b for b in PC[pid]["bogies"] if b["label"].startswith(CRITIC[h])][0]["raw_2d_front_low_deg"],
                                 world=[b for b in PC[pid]["bogies"] if b["label"].startswith(CRITIC[h])][0]["theta_world_deg"]) for h in HANDS} for pid in PC},
           runway=dict(n11=T11["delta_mm"], n12=T12["delta_mm"]), owner=dict(rms_px=fit["rms_px"], approximate=True), photo_bogie_picks=PK)
json.dump(dict(boards=names, g_vis=GVIS, g_tailstrike=TS, pnp=pnp, checks=dict(checks),
               notes=["R2.6-1..4 are the owner boards of the lead's ruling R2.6; the rest are the usual N11-vs-N12 boards.",
                      "Photo bogie lines: the critic's angles through by-eye bogie centres (photo-bogie-picks.json); the model lines are measured.",
                      "Owner camera: approximate (landmarks picked by eye on owner-N12.png, rms %.1f px)." % fit["rms_px"]]),
          open(B / "boards.json", "w"), indent=1)
print("BOARDS %d made, %d png in views/n12 (incl. gvis-N12-d9-items.png); checks %d/%d PASS" % (len(made), len(names), sum(c[1] for c in checks), len(checks)))
sys.exit(0 if all(c[1] for c in checks) else 1)
