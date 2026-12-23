"""N7 u11b views: u11b copy of n7_views_u11_compose.py (= n7_views_u10_compose.py with the u11 defaults, A12 s3 as-seated renders) with the u11b defaults (A13 views = A12 s3); same boards and checks.
u10 compose = n7_views_u9_compose.py with the u10 defaults (A10 s6.5 as-seated renders).
From u9: n7_views_u8_compose.py plus (A9 s7.4) z04-main-world marked as the canonical z04 and a seat note on every
stand board (VIEWS_DIR/seats-used.json, written when the as-seated unit copy is made). Compose before | after boards
(same camera, same crop) with labels, horizon / body-axis lines and the world
bogie angles; checks the camera pairing and registers the re-rendered N6 'before' against the shape critic's published
renders (review-N7/model-<cam>.png).
usage: PY n7_views_u11b_compose.py VIEWS_DIR REVIEW_N7_DIR [UNITS_LABEL] [P1_LABEL]   (reads VIEWS_DIR/raw/*, VIEWS_DIR/angles.json,
       VIEWS_DIR/p1-register.json and VIEWS_DIR/seats-used.json if present; defaults "u11b as-seated", "N6 P1")
Writes VIEWS_DIR/<shot>-{ams,grey}.png and VIEWS_DIR/compose.json; exit 1 if a camera pair or a registration check fails."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

V, RV = Path(sys.argv[1]), Path(sys.argv[2])
UL = sys.argv[3] if len(sys.argv) > 3 else "u11b as-seated"
PL = sys.argv[4] if len(sys.argv) > 4 else "N6 P1"
P1R = json.load(open(V/"p1-register.json")) if (V/"p1-register.json").exists() else None
SU = json.load(open(V/"seats-used.json")) if (V/"seats-used.json").exists() else None
RAW = V/"raw"
CAMS = json.load(open(RV/"cams.json"))["cameras"]
MB, MA = json.load(open(RAW/"meta-before.json")), json.load(open(RAW/"meta-after.json"))
WA = json.load(open(V/"angles.json"))
B = WA["bogies"]
FT = "/System/Library/Fonts/Helvetica.ttc"
f22, f18 = ImageFont.truetype(FT, 22), ImageFont.truetype(FT, 18)
M = lambda m: np.array(m, float)
rb, ra = M(MB["rig"]), M(MA["rig"])
ok, checks = True, {}

# ---- camera pairing: world-fixed cameras identical; body-frame cameras identical in the rig frame
WORLD = ("owner-cam-world", "z04-main-world", "stand-side", "stand-gear-side-ortho", "table-side", "table-gear-side-ortho")
for k in MB["shots"]:
    cb, ca = M(MB["shots"][k]["cam_world"]), M(MA["shots"][k]["cam_world"])
    if k in WORLD:
        d = float(np.abs(cb-ca).max()); kind = "world"
    elif k.endswith("-side"):
        d = float(np.abs(cb[:3, :3]-ca[:3, :3]).max() + np.abs(np.linalg.inv(rb)@np.r_[cb[:3, 3], 1]-np.linalg.inv(ra)@np.r_[ca[:3, 3], 1]).max())
        kind = "world-level, same body point"
    else:
        d = float(np.abs(np.linalg.inv(rb)@cb-np.linalg.inv(ra)@ca).max()); kind = "body frame (rig)"
    p = d < 1e-3
    ok &= p
    checks[k] = dict(kind=kind, max_dev=round(d, 6), result="PASS" if p else "FAIL")
    print("CAMERA %-22s %-28s dev %.2e %s" % (k, kind, d, "PASS" if p else "FAIL"))


# ---- registration of the re-rendered N6 'before' against the critic's published renders (grey, same camera)
def grad(im, s=0.5):
    g = np.asarray(im.convert("L").resize((int(im.width*s), int(im.height*s)), Image.LANCZOS).filter(ImageFilter.FIND_EDGES), float)
    g[:2], g[-2:], g[:, :2], g[:, -2:] = 0, 0, 0, 0
    return (g-g.mean())/(g.std()+1e-9)


def ncc_shift(a, b, r=8):
    best = (-9, 0, 0)
    h, w = a.shape
    for dy in range(-r, r+1):
        for dx in range(-r, r+1):
            A = a[max(0, dy):h+min(0, dy), max(0, dx):w+min(0, dx)]
            Bb = b[max(0, -dy):h+min(0, -dy), max(0, -dx):w+min(0, -dx)]
            c = float((A*Bb).mean())
            if c > best[0]:
                best = (c, dx, dy)
    return best


reg = {}
for k in ("owner-cam", "z04-main", "r04-full"):
    pub = RV/("model-%s.png" % k)
    if not pub.exists():
        continue
    a_, b_ = Image.open(pub).convert("RGB"), Image.open(RAW/("%s-before-grey.png" % k)).convert("RGB")
    if a_.size != b_.size:
        reg[k] = dict(result="FAIL", why="size %s vs %s" % (a_.size, b_.size)); ok = False; continue
    ga, gb = grad(a_), grad(b_)
    c, dx, dy = ncc_shift(ga, gb)
    ctrl = ncc_shift(ga, np.roll(gb, 40, axis=1), r=2)[0]   # negative control: the same render shifted 80 px (full res)
    # the cams.json cameras are recoveries of the critic's cameras (recovery_fit_rms_px): allow 2 x RMS + the 2 px search step
    rms = CAMS[k]["recovery_fit_rms_px"]
    lim = 2*rms + 2
    p = float(np.hypot(2*dx, 2*dy)) <= lim and c >= ctrl+0.1
    ok &= p
    reg[k] = dict(ncc=round(c, 3), shift_px_full=[2*dx, 2*dy], limit_px=round(lim, 2), recovery_fit_rms_px=rms,
                  control_shift80_ncc=round(ctrl, 3), result="PASS" if p else "FAIL")
    print("REGISTER %-10s vs %s: ncc %.3f at shift (%d, %d) px (limit %.1f = 2 x recovery RMS %.1f + 2); control (80 px shift) ncc %.3f -> %s" % (
        k, pub.name, c, 2*dx, 2*dy, lim, rms, ctrl, "PASS" if p else "FAIL"))

ANG = ("World front-low, measured on the posed N7 blend (tyre-mesh axle centres): WR %+.2f  WL %+.2f  (expected +14.00)   "
       "BR %+.2f  BL %+.2f  (expected +5.00)   pitch %.3f deg" % (B["WR"]["world_front_low_deg"], B["WL"]["world_front_low_deg"],
                                                                 B["BR"]["world_front_low_deg"], B["BL"]["world_front_low_deg"], WA["pitch_deg"]))
N6ANG = "Before (N6 D15): published design trims WLG 18.0 / BLG 13.5 body = world +3.0 / -1.5 (READ FIRST; not re-measured here)."
BODY = "camera = review-N7/cams.json '%s' matrix_body_frame through each scene's rig (D15 before / D5 after): same view of the airframe; the world horizon turns 10 deg between the halves."
NOTE = {
    "owner-cam": BODY % "owner-cam" + " The P6 neck occludes part of the near BLG, as in the owner screenshot.",
    "owner-cam-world": "camera = cams.json 'owner-cam' matrix_world (world-fixed, A2 s5): stand base fixed; the airframe re-pitches 15.0 -> 5.0 deg about the P6 pivot.",
    "z04-main": BODY % "z04-main" + " After: this body-frame camera drops to world z -11.3 (was -3.8), below the stand-base rim, so the base underside fills the frame - not the canonical z04: see z04-main-world.",
    "z04-main-world": "CANONICAL z04 (A9 s7.4, A10 s6.5, A12 s3, A13). camera = cams.json 'z04-main' matrix_world (world-fixed): stand base fixed; the airframe re-pitches 15.0 -> 5.0 deg about the P6 pivot. Before half = z04-main before to sub-pixel.",
    "r04-full": BODY % "r04-full",
    "stand-side": "camera 'stand-side' (ortho, level port elevation) at its published WORLD matrix (pinned in the N7 blend). Blue = horizon / world z 0 (stand base). Orange = airframe body x-axis.",
    "stand-gear-side-ortho": "camera = cams.json 'stand-gear-side-ortho' matrix_world (ortho 48, world-level port elevation). Red = WL / BL axle lines (after), grey = horizontal through the front axle.",
    "stand-nlg": "camera 'gear-nose' (published, rig-parented: rides with the airframe). Stand set, NLG.",
    "stand-wlg": "camera 'gear-wing' (published, rig-parented: rides with the airframe). Stand set, port WLG.",
    "stand-blg": "camera 'gear-body' (published, rig-parented: rides with the airframe). Stand set, port BLG.",
    "stand-nlg-side": "port NLG, world-level ortho (scale 40) centred on the same body point through each rig; horizon horizontal.",
    "stand-wlg-side": "port WLG, world-level ortho (scale 40) centred on the same body point through each rig; red = after axle line, grey = horizontal through the front axle.",
    "stand-blg-side": "port BLG, world-level ortho (scale 40) centred on the same body point through each rig; red = after axle line, grey = horizontal through the front axle.",
    "table-side": "camera 'side (table)' (published, ortho, level). Blue = table plane z 0. Table set unchanged: N6 fb4 P5 (the N7 table set did not ship, A6 s4); halves identical by construction.",
    "table-gear-side-ortho": "camera = cams.json 'table-gear-side-ortho' matrix_world (ortho 48). Table set unchanged: N6 fb4 P5. Blue = table plane z 0.",
}
LB = "BEFORE  N6 published (D15 15.0 deg, k16 stand set)"
LA = "AFTER  N7 %s stand set, P6 run5 at D5 5.0 deg  |  P1 body: %s" % (UL, PL)
LT = ("BEFORE  N6 published (fb4 table set)", "AFTER  N7 table = N6 fb4 (unchanged)  |  P1 body: %s" % PL)
if P1R:
    pp = list(P1R["parts"].values())
    P1NOTE = ("P1 body: %s = %s/Fuselage-1..4 (%s; %s); n7_blend_pose.py --p1 DIR --p1-label swaps it." % (
        PL, Path(pp[0]["source"]).parent.name, pp[0]["frame"],
        "identical to the published N6 body, bbox dev <= %.5f mm, sha256 = published stl/" % max(p["bbox_dev_vs_published_mm"] for p in pp)
        if all(p["identical_to_published_mesh"] and p["byte_identical_to_published_stl"] for p in pp) else "differs from the published N6 body, see p1-register.json"))
else:
    P1NOTE = "P1 body: %s (published N6 body, Fuselage-1..4); n7_blend_pose.py --p1 DIR --p1-label swaps it." % PL
SEATNOTE = None
if SU:
    ap, dv = SU["applied_dz"], SU.get("deviation_from_design")
    SEATNOTE = ("Seats: stand units as-seated = %s CAD + G-JOINT absolute seat offset along body z, applied once: N %+.3f, W %+.3f, B %+.3f mm (%s%s)" % (
        SU["units_label"], ap["N"], ap["WR"], ap["BR"], SU["source_kind"],
        "; deviation_from_design N %+.3f W %+.3f B %+.3f, comparison only" % (dv["N-stand"], dv["WR-stand"], dv["BR-stand"]) if dv else ""))
done = []
for key in MB["shots"]:
    for mode in ("ams", "grey"):
        ims = [Image.open(RAW/("%s-%s-%s.png" % (key, t, mode))).convert("RGB") for t in ("before", "after")]
        S = 0.75 if ims[0].width >= 1600 else 1.0
        w, h = int(ims[0].width*S), int(ims[0].height*S)
        ims = [im.resize((w, h), Image.LANCZOS) for im in ims]
        notes = [NOTE[key]]
        if key in ("stand-side", "stand-gear-side-ortho", "stand-wlg-side", "stand-blg-side", "owner-cam", "owner-cam-world", "r04-full", "z04-main", "z04-main-world"):
            notes += [ANG, N6ANG]
        if SEATNOTE and not key.startswith("table"):
            notes.append(SEATNOTE)
        notes.append(P1NOTE)
        gap = 12
        probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        wrapped = []
        for n in notes:
            cur = ""
            for wd in n.split(" "):
                if cur and probe.textlength(cur+" "+wd, font=f18) > 2*w+gap-16:
                    wrapped.append(cur)
                    cur = "    "+wd
                else:
                    cur = (cur+" "+wd) if cur else wd
            wrapped.append(cur)
        notes = wrapped
        hdr, ftr = 40, 34 + 26*len(notes)
        cv = Image.new("RGB", (2*w+gap, h+hdr+ftr), (250, 250, 248))
        d = ImageDraw.Draw(cv)
        labs = LT if key.startswith("table") else (LB, LA)
        for i, (im, m, lab) in enumerate(zip(ims, (MB, MA), labs)):
            x0 = i*(w+gap)
            cv.paste(im, (x0, hdr))
            dd = ImageDraw.Draw(cv)
            dd.text((x0+8, 9), lab, fill=(20, 20, 20), font=f22)
            sm = m["shots"][key]
            clipy = lambda y: 0 <= y <= h
            if "ground_z0" in sm:
                (ax_, ay), (bx_, by) = sm["ground_z0"]
                if clipy(ay*S) and clipy(by*S):
                    dd.line([(x0, hdr+ay*S), (x0+w, hdr+by*S)], fill=(40, 110, 230), width=2)
                    if key == "stand-side":
                        dd.text((x0+8, hdr+ay*S+6), "horizon (world z 0, stand base) 0.0 deg", fill=(40, 110, 230), font=f18)
            if "body_axis" in sm:
                (px_, py_), (qx_, qy_) = sm["body_axis"]
                dd.line([(x0+px_*S, hdr+py_*S), (x0+qx_*S, hdr+qy_*S)], fill=(235, 140, 20), width=2)
                pitch = 15.0 if i == 0 else WA["pitch_deg"]
                ly0 = hdr+h-34
                dd.line([(x0+10, ly0+13), (x0+50, ly0+13)], fill=(235, 140, 20), width=3)
                dd.text((x0+58, ly0), "airframe body x-axis %.1f deg nose-up" % pitch, fill=(200, 110, 10), font=f22)
            if i == 1 and "axles" in sm:
                if sm.get("hline"):
                    fx, fy = list(sm["axles"].values())[0][0]
                    dd.line([(x0, hdr+fy*S), (x0+w, hdr+fy*S)], fill=(150, 150, 150), width=1)
                for ti, (u, pts) in enumerate(sm["axles"].items()):
                    (fx, fy), (bx, by) = pts[0], pts[-1]
                    ex, ey = 0.6*(bx-fx), 0.6*(by-fy)
                    dd.line([(x0+(fx-ex)*S, hdr+(fy-ey)*S), (x0+(bx+ex)*S, hdr+(by+ey)*S)], fill=(230, 60, 30), width=2)
                    for (qx, qy) in pts:
                        dd.ellipse([x0+qx*S-3, hdr+qy*S-3, x0+qx*S+3, hdr+qy*S+3], outline=(230, 60, 30), width=2)
                    if sm.get("hline"):
                        t = "%s %+.2f deg" % (u, B[u]["world_front_low_deg"])
                        tw = dd.textlength(t, font=f22)
                        tx, ty = max(x0+6, x0+(fx-ex)*S-tw-8), hdr+(fy-ey)*S+6+26*ti
                        dd.rectangle([tx-4, ty-1, tx+tw+4, ty+27], fill=(255, 255, 255), outline=(200, 40, 20))
                        dd.text((tx, ty), t, fill=(200, 40, 20), font=f22)
                if not sm.get("hline"):
                    ly1 = hdr+h-64
                    dd.line([(x0+10, ly1+13), (x0+50, ly1+13)], fill=(230, 60, 30), width=3)
                    dd.text((x0+58, ly1), "port axle lines, world front-low: " + "   ".join(
                        "%s %+.2f deg (%s %+.1f)" % (u, B[u]["world_front_low_deg"], "WLG" if u[0] == "W" else "BLG", B[u]["expected_deg"])
                        for u in sm["axles"]), fill=(200, 40, 20), font=f22)
        y = h+hdr+8
        d.text((8, y), "%s | %s | Workbench, studio light paint.sl + cavity, shadows OFF%s | same camera, same crop" % (
            key, "AMS print colours" if mode == "ams" else "grey", "" if mode == "ams" else " (single colour 0.62)"), fill=(20, 20, 20), font=f18)
        for k2, n in enumerate(notes):
            d.text((8, y+26*(k2+1)), n, fill=(60, 60, 60), font=f18)
        fp = V/("%s-%s.png" % (key, mode))
        cv.save(fp)
        done.append(fp.name)
json.dump(dict(cameras=checks, registration=reg, boards=done, units_label=UL, p1_label=PL, seats=SU, seat_note=SEATNOTE,
               result="PASS" if ok else "FAIL"), open(V/"compose.json", "w"), indent=1)
print("COMPOSED", len(done), "RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
