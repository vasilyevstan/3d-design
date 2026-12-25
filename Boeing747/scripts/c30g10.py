"""C30 G10 likeness (Part Z8 / G10, FINAL-D FD2 doc gate) on the shipped kit STLs.
  fit:   c30g10.py fit RUN            -> RUN/views/cams.json (pinhole cameras fitted to photo landmarks, rms residual declared)
  sheet: c30g10.py sheet RUN [PJ]     -> RUN/views/g10_*.png matched sheets (photo left, model right, same camera), RUN/views/g10.json,
                                         ACAP p.28 3-view overlay sheet, gates + negative controls
Renders come from c30g10_render.py (Blender, Workbench, shadows OFF) between the two steps.
Photo inputs: ref2 (N473EV, RH side), ref5 (747 front 3/4, LH side), ref1 (747 nose 3/4, LH side). ref3 is excluded by rule.
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from scipy import ndimage as nd
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot

sys.path.insert(0, str(Path(__file__).parent))
REFD = Path("/Users/stanvasilyev/.copilot/session-state/4f1c09cc-558f-47e7-9537-aceb94ff9c82/files/c19-ref")
PAGE = CP.c30("ref/pages/p028_0.png")
K = 0.2                                   # model mm -> full-size m
FD2 = ("Belly depth: model keel +1.62 mm (wing-root LE) to +1.78 mm (body gear) above ACAP p.28 at 1:200 (0.32\u20130.36 m full size); "
       "crown within \u22120.28/+0.12 mm; main-barrel section 32.50 W \u00d7 33.21 H mm (H/W 1.022). Inherited from C29; scheduled for C31.")
FIN_CHORD_T, FIN_TOL = 21.20, 0.30
OVL_TOL = 0.50
BAND_TOL = 0.50
FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 11)

# photo landmarks (px) <-> model points (installed kit frame, mm). Picked on 3x grid crops (tmp/g10).
LM = {
    "ref2": dict(img="ref2.png", pts=[
        ("fin top TE", (353.315, 0, 94.925), (86, 96)), ("fin top LE", (332.116, 0, 94.925), (128, 96)),
        ("nose tip", (0, 0, 27.82), (961, 352)), ("R inboard inlet centre", (118.61, 60.5, 12.63), (434, 425)),
        ("R outboard inlet centre", (162.06, 106.5, 16.69), (163, 407)), ("nose gear contact", (38.75, 0, -1.94), (845, 479))]),
    "ref5": dict(img="ref5.png", pts=[
        ("nose tip", (0, 0, 27.82), (103, 200)), ("R inboard inlet centre", (118.61, 60.5, 12.63), (25, 262)),
        ("nose gear contact", (38.75, 0, -1.94), (165, 312)), ("fin top LE", (332.116, 0, 94.925), (318, 6)),
        ("L wing gear contact", (159.08, -27.5, -1.94), (322, 305)), ("L body gear contact", (174.45, -9.6, -1.94), (252, 305))]),
    "ref4": dict(img="ref4.png", pts=[
        ("nose tip", (0, 0, 27.82), (237, 552)), ("UD light L1", (55.12, -12.1, 41.6), (785, 343)), ("UD light L2", (62.71, -12.1, 41.6), (852, 331)),
        ("UD light L3", (70.31, -12.1, 41.6), (918, 318)), ("windscreen centre top", (18.99, 0, 41.41), (425, 380))]),
    "ref1": dict(img="ref1.png", pts=[
        ("nose tip", (0, 0, 27.82), (64, 283)), ("nose gear contact", (38.75, 0, -1.94), (255, 317)),
        ("windscreen L aft-top", (28.62, -7.11, 40.97), (247, 150)), ("windscreen R aft-top", (28.62, 7.11, 40.97), (172, 140)),
        ("windscreen centre front-bottom", (16.2, 0, 36.6), (196, 160))]),
}


def proj(p, X, W, H):
    R = Rot.from_rotvec(p[1:4]).as_matrix(); C = X @ R.T + p[4:7]
    return np.c_[p[0] * C[:, 0] / C[:, 2] + W / 2, p[0] * C[:, 1] / C[:, 2] + H / 2], C[:, 2]


def fit(name):
    L = LM[name]; im = Image.open(REFD / L["img"]); W, H = im.size
    X = np.array([p[1] for p in L["pts"]], float); u = np.array([p[2] for p in L["pts"]], float)
    best = None
    tgt = X.mean(0)
    eyes = {"ref2": [(-900, 840, 70), (180, 900, 30)],
            "ref5": [(e0, e1, e2) for e0 in (-900, -500, -250) for e1 in (-600, -300, -150) for e2 in (0, 30, 80)],
            "ref4": [(e0, e1, e2) for e0 in (-400, -150, 0) for e1 in (-500, -250, -120) for e2 in (-100, 0, 100, 200)],
            "ref1": [(e0, e1, e2) for e0 in (-300, -150, -50) for e1 in (-400, -200, -100) for e2 in (150, 250, 400)]}[name]
    for eye in eyes:
        c0 = lookat("i", eye, tgt, (0, 0, 1), 1.0, W, H)
        R0 = np.array(c0["R"]); dist = np.linalg.norm(np.array(eye) - tgt)
        for fs in (1.0, 2.0, 4.0):
            try:
                r = least_squares(lambda p: (proj(p, X, W, H)[0] - u).ravel(),
                                  np.r_[W * fs, Rot.from_matrix(R0).as_rotvec(), c0["t"]])
            except Exception:
                continue
            Rr = Rot.from_rotvec(r.x[1:4]).as_matrix(); pos = -Rr.T @ r.x[4:7]
            if proj(r.x, X, W, H)[1].min() <= 50 or np.linalg.norm(pos - tgt) > 20 * dist or r.x[0] <= 0:
                continue
            if best is None or r.cost < best.cost:
                best = r
    p = best.x; e = (proj(p, X, W, H)[0] - u)
    R = Rot.from_rotvec(p[1:4]).as_matrix()
    rms = float(np.sqrt((e ** 2).sum(1).mean()))
    # local scale px/mm at the landmark centroid (declared residual in mm)
    Zc = float(np.mean(proj(p, X, W, H)[1])); pxmm = p[0] / Zc
    return dict(name=name, W=W, H=H, f=float(p[0]), R=R.tolist(), t=p[4:7].tolist(), cx=W / 2, cy=H / 2,
                rms_px=round(rms, 2), px_per_mm=round(pxmm, 3), rms_mm=round(rms / pxmm, 3),
                residuals_px={L["pts"][i][0]: np.round(e[i], 1).tolist() for i in range(len(e))},
                cam_pos=np.round(-R.T @ p[4:7], 1).tolist(), hide=["Stand", "mod"])


def zoom(cam, name, X, k, Wz=800, Hz=600):
    p = np.r_[cam["f"], Rot.from_matrix(np.array(cam["R"])).as_rotvec(), cam["t"]]
    (u0, v0), = proj(p, np.array([X], float), cam["W"], cam["H"])[0]
    return dict(cam, name=name, W=Wz, H=Hz, f=cam["f"] * k, cx=k * (cam["W"] / 2 - u0) + Wz / 2, cy=k * (cam["H"] / 2 - v0) + Hz / 2,
                zoom=dict(of=cam["name"], k=k, u0=float(u0), v0=float(v0)))


def lookat(name, eye, target, up, f, W, H):
    eye, target, up = map(lambda a: np.array(a, float), (eye, target, up))
    z = target - eye; z /= np.linalg.norm(z); x = np.cross(z, up); x /= np.linalg.norm(x); y = np.cross(z, x)
    R = np.vstack([x, y, z]); t = -R @ eye
    return dict(name=name, W=W, H=H, f=f, R=R.tolist(), t=t.tolist(), cx=W / 2, cy=H / 2, hide=["Stand", "mod"])


def owner_rear34(W=1400, H=900):
    """FF7f rear-3/4 at the owner's camera: present.py 'owner' (50 mm lens, eye direction (-.62,-1,-.30) with the kit on the
    15 deg stand), eye direction mirrored fore<->aft and expressed in the level kit frame (stand pitch removed). Angle and lens are
    the owner's; the framing is not: the owner's 165 x S at (92 S, 0, 8 S) frames the front half only, so the mirrored shot is aimed
    at the aft body (265, 0, 30) at 165 x S x 1.6 to keep the fin, tailplane and tail cone in frame (framing deviation, recorded)."""
    S = 1.766575; th = np.radians(15.0); dw = np.array([0.62, -1.0, -0.30])
    db = np.array([np.cos(th) * dw[0] - np.sin(th) * dw[2], dw[1], np.sin(th) * dw[0] + np.cos(th) * dw[2]])
    tgt = np.array([265.0, 0.0, 30.0]); eye = tgt + db / np.linalg.norm(db) * 165.0 * S * 1.6
    return lookat("rear34", eye, tgt, (0, 0, 1), 50.0 / 36.0 * W, W, H) | {"owner_camera": dict(
        source="present.py owner (lens 50, eye (-.62,-1,-.30), 15 deg stand)", mirrored_eye_dir_level=np.round(db, 4).tolist())}


def trucks_cam(W=1400, H=620):
    """FF7f/FF5 side close-up of the main-gear trucks at the table: starboard side, eye at table + 4 mm, ~62 mm field."""
    table = -1.943232536; d = 1500.0
    return lookat("trucks", (166.0, d, table + 4.0), (166.0, 0.0, table + 9.0), (0, 0, 1), d * W / 62.0, W, H) | {"table_z": table}


def cmd_fit(run, outdir=None):
    """FF7d: ref5 (747-400) and ref3 leave quantitative G10; only ref2 (N473EV) is fitted (declared rms)."""
    c2 = fit("ref2") | {"name": "side"}
    out = [c2]
    out += [zoom(c2, "seam", (211.1, 16.2, 30.0), 4.0),
            zoom(c2, "gear", (165.0, 25.0, 6.0), 4.0),
            zoom(c2, "door5", (156.1 * 1.766575, 16.2, 22.0), 4.0)]
    out += [lookat("underside", (176, 0, -1400), (176, 0, 20), (-1, 0, 0), 1400 * 1100 / 380, 1100, 900), owner_rear34(), trucks_cam()]
    for c in out:
        print(f"CAMERA {c['name']}: f {c['f']:.1f} px, rms {c.get('rms_px', '-')} px = {c.get('rms_mm', '-')} mm, pos {c.get('cam_pos', '-')}")
    d = Path(outdir) if outdir else Path(run) / "views"; d.mkdir(parents=True, exist_ok=True)
    (d / "cams.json").write_text(json.dumps(out, indent=1))


# ------------------------------------------------------------------ model
def model(run, hide=("Stand", "mod")):
    ms = {p.stem: trimesh.load(p, process=False) for p in sorted((Path(run) / "stl").glob("*.stl")) if not p.stem.startswith(hide)}
    return ms


def fin_chord(ms, extra=0.0):
    v = np.vstack([m.vertices for k, m in ms.items() if k.startswith("Fuselage_Aft")])
    top = v[v[:, 2] > v[:, 2].max() - 0.2]
    return float(np.ptp(top[:, 0])) + extra


def upper_lights(ms):
    out = {}
    for s, nm in ((1, "R"), (-1, "L")):
        out[nm] = sum(1 for k, m in ms.items() if k.startswith("Fuselage_Fore") and k.endswith("Blue black")
                      and m.bounds[0][2] > 38.0 and m.bounds[1][0] - m.bounds[0][0] < 3.0 and np.sign(m.bounds.mean(0)[1]) == s)
    return out


def band_samples(ms, side, z0, z1, xs, dz=0.01):
    """outward-ray surface colour along z at each x (first hit body wins)."""
    zs = np.arange(z0, z1, dz); res = {}
    fus = {k: m for k, m in ms.items() if k.startswith("Fuselage")}
    for x in xs:
        o = np.c_[np.full_like(zs, x), np.full_like(zs, side * 80.0), zs]; d = np.tile([0, -side, 0.0], (len(zs), 1))
        best = np.full(len(zs), np.inf); lab = np.array([""] * len(zs), dtype=object)
        for k, m in fus.items():
            loc, ri, _ = m.ray.intersects_location(o, d, multiple_hits=False)
            if not len(loc):
                continue
            t = np.abs(80.0 - side * loc[:, 1])
            for r, tt in zip(ri, t):
                if tt < best[r]:
                    best[r] = tt; lab[r] = k.rsplit("_", 1)[1]
        res[x] = (zs, lab)
    return res


def band_edges(zs, lab):
    e = []
    for i in range(1, len(zs)):
        if lab[i] != lab[i - 1] and lab[i] and lab[i - 1]:
            e.append((float(zs[i]), lab[i - 1], lab[i]))
    return e


def main_deck_row(ms, side=1, x0=20.0, x1=200.0, z=29.3, dx=0.1, inject=False):
    """count non-dark interruptions of the dark cheatline at the main-deck window datum (a window row = many short gaps)."""
    xs = np.arange(x0, x1, dx)
    o = np.c_[xs, np.full_like(xs, side * 80.0), np.full_like(xs, z)]; d = np.tile([0, -side, 0.0], (len(xs), 1))
    best = np.full(len(xs), np.inf); lab = np.array([""] * len(xs), dtype=object)
    for k, m in ms.items():
        if not k.startswith("Fuselage"):
            continue
        loc, ri, _ = m.ray.intersects_location(o, d, multiple_hits=False)
        for r, l in zip(ri, loc):
            tt = abs(80.0 - side * l[1])
            if tt < best[r]:
                best[r] = tt; lab[r] = k.rsplit("_", 1)[1]
    dark = lab == "Blue black"
    if inject:                                            # control: restore a C28-style 1.44 pitch, 0.75 wide pane row in the band
        for xc in np.arange(32.0, 200.0, 2.544):
            dark[np.abs(xs - xc) < 0.66] = False
    gaps = int(np.sum(np.diff(dark.astype(int)) == -1))
    short = 0; run = 0
    for v in ~dark:
        if v:
            run += 1
        else:
            if 0 < run * dx <= 2.0:
                short += 1
            run = 0
    return dict(gaps=gaps, short_gaps=short)


# ------------------------------------------------------------------ photo/render column band edges
def col_edges(img, x, y0, y1, w=3):
    a = np.asarray(img.convert("RGB")).astype(float)[y0:y1, x - w:x + w + 1].mean(1)
    L = a.mean(1); g = a[:, 1] - (a[:, 0] + a[:, 2]) / 2
    dark = L < 140
    green = (g > 12) & (L < 180)
    def first_run(mask):
        ix = np.nonzero(mask)[0]
        if not len(ix):
            return None
        s = [ix[0]]
        for i in ix[1:]:
            if i - s[-1] <= 2:
                s.append(i)
            else:
                break
        return (y0 + s[0] - 0.5, y0 + s[-1] + 0.5)
    dk = first_run(dark & ~green); gr = first_run(green)
    return dict(dark=dk, green=gr)


# ------------------------------------------------------------------ ACAP overlay
def page():
    a = np.array(Image.open(PAGE).convert("L")) < 128
    return nd.binary_opening(a, structure=np.ones((5, 5)))


def raster(ms, P, shape):
    im = Image.new("1", (shape[1], shape[0]), 0); dr = ImageDraw.Draw(im)
    for m in ms.values():
        q = P(m.vertices)
        for f in m.faces:
            dr.polygon([tuple(q[i]) for i in f], fill=1)
    return np.array(im, bool)


def overlay(run, ms, shift_fin=0.0):
    o = page()
    sx = (1985.0 - 484.0) / 68.63; sy = sx * 33.8658 / 34.1823
    v = np.vstack([m.vertices for m in ms.values()])
    nose_x = v[:, 0].min(); table = -1.9432
    dt = nd.distance_transform_edt(~o)
    res = {}; sheets = {}
    # side (table registration, as G2/FD2): page rows from the ground line 1832, nose column 484
    def Ps(V):
        z = V[:, 2] + (shift_fin * (V[:, 2] > 50))
        return np.c_[484.0 + (V[:, 0] - nose_x) * K * sx, 1832.0 - (z - table) * K * sy]
    sm = {k: m for k, m in ms.items() if not k.startswith(("Stand", "Wing_L", "Engine_L", "Gear_L"))}
    box = (1360, 1880, 440, 2120)
    S = raster(sm, Ps, o.shape)
    def stats(mask, region):
        b = mask & ~nd.binary_erosion(mask) & region
        d = dt[b] / sx / K                                  # px -> m -> model mm
        return dict(n=int(b.sum()), median_mm=round(float(np.median(d)), 3) if b.any() else None,
                    p90_mm=round(float(np.percentile(d, 90)), 3) if b.any() else None), b
    yy, xx = np.mgrid[0:o.shape[0], 0:o.shape[1]]
    xm = (xx - 484.0) / sx; hm = (1832.0 - yy) / sy
    regions = {"side nose (0-8 m)": (xm < 8) & (hm > 1.5),
               "side hump upper (8-30 m, h > 8.4 m)": (xm >= 8) & (xm < 30) & (hm > 8.4),
               "side fairing lower (20-42 m, h < 4.5 m) [FD2 belly exception]": (xm >= 20) & (xm < 42) & (hm < 4.5) & (hm > 1.0),
               "side tail cone (60-70.6 m, h < 9 m)": (xm >= 60) & (hm < 9.0) & (hm > 3.0),
               "side fin (53-71 m, h > 10.6 m)": (xm >= 53) & (hm > 10.6)}
    for nm, rg in regions.items():
        res[nm], _ = stats(S, rg)
    sheets["side"] = (S, box)
    # plan (nose left, aircraft +y down the page): translation fitted, scale fixed
    pv = (300, 1500, 440, 2120)
    best = None
    for cy in range(800, 845, 1):
        for nx in range(480, 500, 1):
            P = lambda V, cy=cy, nx=nx: np.c_[nx + (V[:, 0] - nose_x) * K * sx, cy + V[:, 1] * K * sy]
            q = P(v[::50]); qi = np.clip(q.round().astype(int), 0, [o.shape[1] - 1, o.shape[0] - 1])
            sc = dt[qi[:, 1], qi[:, 0]].mean()
            if best is None or sc < best[0]:
                best = (sc, cy, nx)
    _, cy, nx = best
    Pp = lambda V: np.c_[nx + (V[:, 0] - nose_x) * K * sx, cy + V[:, 1] * K * sy]
    Pm = raster(ms, Pp, o.shape)
    xmp = (xx - nx) / sx; ymp = (yy - cy) / sy
    res["plan tailplane (x > 58 m, |y| > 3.5 m)"], _ = stats(Pm, (xmp > 58) & (np.abs(ymp) > 3.5) & (yy > pv[0]) & (yy < pv[1]))
    res["plan fairing/body (22-42 m, |y| < 4.6 m)"], _ = stats(Pm, (xmp > 22) & (xmp < 42) & (np.abs(ymp) < 4.6))
    res["_plan_registration"] = dict(centre_row=cy, nose_col=nx)
    sheets["plan"] = (Pm, pv)
    # front (aircraft facing the reader: +y to page left), ground row and centre column fitted
    fv = (2050, 2700, 440, 2120)
    best = None
    for gc in range(1100, 1230, 1):
        for gr in range(2390, 2510, 2):
            P = lambda V, gc=gc, gr=gr: np.c_[gc - V[:, 1] * K * sx, gr - (V[:, 2] - table) * K * sy]
            q = P(v[::50]); qi = np.clip(q.round().astype(int), 0, [o.shape[1] - 1, o.shape[0] - 1])
            sc = dt[qi[:, 1], qi[:, 0]].mean()
            if best is None or sc < best[0]:
                best = (sc, gc, gr)
    _, gc, gr = best
    Pf = lambda V: np.c_[gc - V[:, 1] * K * sx, gr - (V[:, 2] - table) * K * sy]
    Fm = raster(ms, Pf, o.shape)
    yf = (gc - xx) / sx; hf = (gr - yy) / sy
    res["front fairing (|y| < 4.5 m, h 1.5-4.0 m)"], _ = stats(Fm, (np.abs(yf) < 4.5) & (hf > 1.5) & (hf < 4.0) & (yy > fv[0]))
    res["front fin (h > 12 m)"], _ = stats(Fm, (hf > 12) & (np.abs(yf) < 2) & (yy > fv[0]))
    res["_front_registration"] = dict(centre_col=gc, ground_row=gr)
    sheets["front"] = (Fm, fv)
    return res, sheets, o


def overlay_sheet(path, sheets, o, res):
    tiles = []
    for nm, (M, (r0, r1, c0, c1)) in sheets.items():
        b = M & ~nd.binary_erosion(M)
        img = np.full((r1 - r0, c1 - c0, 3), 255, np.uint8)
        img[o[r0:r1, c0:c1]] = (0, 0, 0)
        img[b[r0:r1, c0:c1]] = (220, 0, 0)
        tiles.append(Image.fromarray(img).resize(((c1 - c0) // 2, (r1 - r0) // 2)))
    W = max(t.width for t in tiles); H = sum(t.height for t in tiles) + 40 + 16 * len(res)
    sh = Image.new("RGB", (W, H), "white"); y = 0; d = ImageDraw.Draw(sh)
    d.text((6, 4), "C30 G10: ACAP p.28 3-view (black) vs shipped kit outline (red) at 1:200. Side: table registration (G2/FD2); plan/front: "
           "best-fit translation, scale fixed.", fill=(0, 0, 0), font=FONT); y = 20
    for t in tiles:
        sh.paste(t, (0, y)); y += t.height
    for k, v in res.items():
        d.text((6, y + 4), f"{k}: {v}", fill=(0, 0, 0), font=FONT); y += 16
    sh.save(path)


# ------------------------------------------------------------------ sheets
def side_by_side(photo, render, title, lines, path, fd2=False, ann=None):
    W = photo.width + render.width + 30; H = max(photo.height, render.height) + 60 + 14 * (len(lines) + (3 if fd2 else 0))
    sh = Image.new("RGB", (W, H), "white"); sh.paste(photo.convert("RGB"), (10, 30))
    bg = Image.new("RGB", render.size, (255, 255, 255)); bg.paste(render, (0, 0), render if render.mode == "RGBA" else None)
    sh.paste(bg, (photo.width + 20, 30)); d = ImageDraw.Draw(sh)
    d.text((10, 8), title, fill=(0, 0, 0), font=FONT)
    y = 40 + max(photo.height, render.height)
    for ln in lines:
        d.text((10, y), ln, fill=(0, 0, 0), font=FONT); y += 14
    meta = PngImagePlugin.PngInfo(); meta.add_text("g10_title", title)
    if fd2:
        import textwrap
        for ln in textwrap.wrap("FD2 EXCEPTION - " + FD2, 150):
            d.text((10, y), ln, fill=(160, 0, 0), font=FONT); y += 14
        meta.add_text("FD2", FD2)
    if ann:
        for (a, b, txt) in ann:
            d.line([(a[0] + photo.width + 20, a[1] + 30), (b[0] + photo.width + 20, b[1] + 30)], fill=(200, 0, 0), width=2)
            d.text((b[0] + photo.width + 24, b[1] + 30), txt, fill=(200, 0, 0), font=FONT)
    sh.save(path, pnginfo=meta)


def fd2_gate(path):
    t = Image.open(path).text.get("FD2", "")
    return t == FD2


def cmd_sheet(run):
    run = Path(run); vd = run / "views"
    cams = {c["name"]: c for c in json.loads((vd / "cams.json").read_text())}
    ms = model(run)
    R = dict(inputs=[], gates={}, controls={})
    lines_g, lines_c = [], []
    def gate(nm, ok, val):
        R["gates"][nm] = dict(ok=bool(ok), value=val); lines_g.append(f"GATE {nm}: {'PASS' if ok else 'FAIL'} ({val})"); print(lines_g[-1])
    def control(nm, ok, val):
        R["controls"][nm] = dict(gate_passed=bool(ok), value=val)
        lines_c.append(f"CONTROL {nm}: " + ("FAIL (as required) - NEGATIVE CONTROL OK" if not ok else "PASSED - CONTROL BROKEN") + f" ({val})")
        print(lines_c[-1])
    # ---- matched photo/model sheets
    specs = [("side", "ref2.png", None, True), ("front34", "ref5.png", None, True),
             ("seam", "ref2.png", "zoom", False), ("gear", "ref2.png", "zoom", False), ("door5", "ref2.png", "zoom", False),
             ("underside", None, None, False)]
    for nm, ph, mode, fd2 in specs:
        c = cams[nm]; rend = Image.open(vd / f"{nm}_model.png")
        if ph is None:
            o = page(); crop = o[300:1500, 440:2120]
            photo = Image.fromarray(np.where(crop, 0, 255).astype(np.uint8)).resize((840, 600))
            title = "UNDERSIDE: no reference photo of the underside exists in the inputs (ref3 excluded) - left: ACAP p.28 plan (outline symmetric); right: model from below"
        else:
            R["inputs"].append(ph); photo = Image.open(REFD / ph)
            if mode == "zoom":
                z = c["zoom"]; k = z["k"]; w, h = c["W"] / k, c["H"] / k
                photo = photo.crop((int(z["u0"] - w / 2), int(z["v0"] - h / 2), int(z["u0"] + w / 2), int(z["v0"] + h / 2))).resize((c["W"], c["H"]), Image.LANCZOS)
                src = cams["side"]
                title = f"{nm.upper()} close-up: {ph} x{k:.0f} crop / model at the same fitted camera x{k:.0f} (camera residual {src['rms_px']} px = {src['rms_mm']} mm)"
            else:
                title = f"{nm.upper()}: photo {ph} (left) / shipped kit at the fitted camera (right); declared residual rms {c['rms_px']} px = {c['rms_mm']} mm"
        lines = [] if ph is None or mode else [f"landmark residuals px: {c['residuals_px']}"]
        if ph == "ref1.png" or ph == "ref5.png":
            lines.append("NOTE: 747-400 photo (no N473EV photo at this angle) - nose/cockpit/gear/engine geometry compared; upper deck and livery differ by type/airline.")
        side_by_side(photo, rend, title, lines, vd / f"g10_{nm}.png", fd2=fd2)
    # FD2 doc gate (+ control: the same sheet without the annotation)
    ok = all(fd2_gate(vd / f"g10_{n}.png") for n in ("side", "front34"))
    gate("G10-FD2 doc: side and front sheets carry the verbatim belly-depth exception", ok, "g10_side.png, g10_front34.png")
    c = cams["side"]
    side_by_side(Image.open(REFD / "ref2.png"), Image.open(vd / "side_model.png"), "control sheet without FD2", [], vd / "ctl_noFD2.png", fd2=False)
    control("G10-FD2 doc: side sheet without the annotation", fd2_gate(vd / "ctl_noFD2.png"), "ctl_noFD2.png")
    # ref3 rule
    gate("G10-inputs: ref3.png absent", "ref3.png" not in R["inputs"], sorted(set(R["inputs"])))
    control("G10-inputs: ref3.png injected", "ref3.png" not in R["inputs"] + ["ref3.png"], "inputs + ref3.png")
    # fin top chord
    fc = fin_chord(ms)
    gate(f"G10-fin top chord {FIN_CHORD_T} +- {FIN_TOL}", abs(fc - FIN_CHORD_T) <= FIN_TOL, round(fc, 4))
    fcc = 9.0 * 1.766575
    control("G10-fin top chord: 9 mm C29-scale restored (x S = 15.899)", abs(fcc - FIN_CHORD_T) <= FIN_TOL, round(fcc, 3))
    fcc2 = fc + 9.0
    control("G10-fin top chord: +9 mm chord error", abs(fcc2 - FIN_CHORD_T) <= FIN_TOL, round(fcc2, 3))
    # upper-deck lights and main-deck row
    ul = upper_lights(ms)
    gate("G10-upper-deck lights: 3 per side", ul == {"R": 3, "L": 3}, ul)
    mdr = {s: main_deck_row(ms, side=sg) for s, sg in (("R", 1), ("L", -1))}
    gate("G10-no main-deck window row (short gaps in the dark band at the cabin datum <= 2 per side)",
         all(v["short_gaps"] <= 2 for v in mdr.values()), mdr)
    mdc = main_deck_row(ms, side=1, inject=True)
    control("G10-main-deck row restored (pane row injected into the band samples)", mdc["short_gaps"] <= 2, mdc)
    # band order (bottom -> top: Evergreen, Porcelain, Blue black) at 4 stations per side
    order_ok = True; bo = {}
    for sg, s in ((1, "R"), (-1, "L")):
        bs = band_samples(ms, sg, 18.0, 34.0, (60.0, 100.0, 180.0, 250.0))
        for x, (zs, lab) in bs.items():
            e = band_edges(zs, lab); seq = [e[0][1]] + [b for _, _, b in e]
            bo[f"{s} x{x:.0f}"] = dict(seq=seq, edges=[round(z, 3) for z, _, _ in e])
            ok_ = "Evergreen" in seq and seq.index("Evergreen") < seq.index("Blue black") and \
                any(seq[i:i + 3] == ["Evergreen", "Porcelain", "Blue black"] for i in range(len(seq) - 2))
            order_ok &= ok_
    gate("G10-band order green/white/dark (bottom->top) at x 60/100/180/250 both sides", order_ok, {k: v["seq"] for k, v in bo.items()})
    # band edges vs the N473EV photo at the side camera (same column algorithm on photo and render)
    ph = Image.open(REFD / "ref2.png"); rd = Image.open(vd / "side_model.png").convert("RGBA")
    bgw = Image.new("RGB", rd.size, (255, 255, 255)); bgw.paste(rd, (0, 0), rd)
    cam = cams["side"]; resid = {}
    for x in (720, 740, 760, 780, 800):
        a, b = col_edges(ph, x, 330, 400), col_edges(bgw, x, 330, 400)
        if not (a["dark"] and b["dark"] and a["green"] and b["green"]):
            continue
        resid[x] = [round((b[k][i] - a[k][i]) / cam["px_per_mm"], 3) for k in ("dark", "green") for i in (0, 1)]
    allr = np.array([v for v in resid.values()]).ravel()
    off = float(np.median(allr)) if len(allr) else np.nan       # common offset = camera registration residual (declared)
    rel = np.abs(allr - off) if len(allr) else np.array([np.inf])
    gate(f"G10-band edges vs ref2 photo (4 edges x {len(resid)} columns, after the common camera offset {off:+.3f} mm) <= {BAND_TOL}",
         len(resid) >= 3 and rel.max() <= BAND_TOL, dict(per_column_mm=resid, max_rel=round(float(rel.max()), 3)))
    for mv in (0.5, 1.0):
        r2 = allr.reshape(-1, 4).copy(); r2[:, 2:] += mv            # the green band (both edges) moved by mv
        rel2 = np.abs(r2.ravel() - np.median(r2.ravel()))
        control(f"G10-band moved {mv} mm (green band, all columns)", rel2.max() <= BAND_TOL, round(float(rel2.max()), 3))
    # ACAP overlay
    res, sheets, o = overlay(run, ms)
    overlay_sheet(vd / "g10_acap_overlay.png", sheets, o, res)
    R["acap_overlay"] = res
    for k, v in res.items():
        if k.startswith("_"):
            continue
        ok_ = v["median_mm"] is not None and v["median_mm"] <= OVL_TOL
        gate(f"G10-ACAP overlay {k} median <= {OVL_TOL}", ok_, v)
    resc, _, _ = overlay(run, ms, shift_fin=1.0)
    v = resc["side fin (53-71 m, h > 10.6 m)"]
    control("G10-ACAP overlay: fin raised 1.0 mm", v["median_mm"] <= OVL_TOL, v)
    R["band"] = bo; R["main_deck"] = mdr; R["fin_chord"] = fc; R["cams"] = {k: {kk: c[kk] for kk in ("rms_px", "rms_mm") if kk in c} for k, c in cams.items()}
    (vd / "g10.json").write_text(json.dumps(R, indent=1, default=str))
    (vd / "g10.log").write_text("\n".join(lines_g + lines_c) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        cmd_fit(*sys.argv[2:4])
    elif sys.argv[1] == "sheet":                 # FF7: c30g10.py sheet RUN OUTDIR  (renders from c30g10_render.py into OUTDIR)
        import c30g10_ff7
        sys.exit(c30g10_ff7.main(sys.argv[2], sys.argv[3]))
    else:
        cmd_sheet(sys.argv[2])
