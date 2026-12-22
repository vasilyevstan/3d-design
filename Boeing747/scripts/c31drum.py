"""C31 FINAL-J J-11 G-DRUM: rear brake drum colour gate (flat-colour ID render by orthographic ray casting).

Ruled (c31-ruling FINAL-J J-11, FINAL-J1 A2): rear-3/4 az 150 el 20 on all 4 main trucks, white pixels (L > 0.75) / first-hit drum
mask <= 0.15, valid only with mask >= 5000 px per truck (else INVALID); side az 90 el 0 INFO only. Controls (must FAIL): (i) the
Porcelain drum (P5-A) 1.0; (ii) D-ms3x, the literal ms3-excluded list, 0.2264.

Implementation (builder):
- Scene per truck = the shipped P5 truck (c31geo.truck31 keep_parts, final stop set) in its print colours: Charcoal = the tyre
  colour solid (tyres + J-11 drum), Porcelain = body - colour. Flat colours: Porcelain L 0.93 (> 0.75), Charcoal L 0.17.
- Frame: aircraft-oriented truck frame x = u (forward), y = o * v (hand sign o, L = -1, R = +1), z = w; az 0 = camera ahead of
  the nose, az 90 = camera on the +y side (c31ghidb convention); orthographic, 0.04 mm pixels, 16 x 16 mm crop on the drum.
- z-buffer raster (numpy) of the scene. Drum mask = pixels where the brake_full drum solid bf is the FIRST scene hit (its front
  depth within VIS_TOL 0.02 of the scene z-buffer): the projected drum with every occluder removed, so the tyres in front of it
  (the "tyre masks") and any white fork / cheek / keel in front of it are not drum pixels. Builder reading of "projected drum
  mask, minus the tyre masks" (deviation D-C31-J11-2): a white part in front of the drum is not the drum's colour.
  Tyre masks: a tyre in front of the drum removes the pixel through the depth test. The projected wheel discs (each tyre's
  silhouette, own hub hole filled) are NOT subtracted as a whole: the far tyre's disc lies BEHIND the visible drum in the
  rear-3/4 view and would cut 0.92 of it (tyre_disc_px_in_drum reported).
  white fraction = mask pixels whose first hit is Porcelain / mask pixels.
- All four main trucks (both hands of both families; the ruling's "both rear trucks" is a subset), both views.
  A view where (mask - tyre mask) < 50 px has no visible drum (side view: the drum Ø6.20 sits inside the tyre Ø7.31 outline):
  reported as N/A (0 px), not a pass by itself; the gate needs >= 1 measured view per truck.
Usage: PY c31drum.py OUT [--colour drum|shell|ms3x|off] [--ctl]   (--ctl adds the two control runs)
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("C31_K", "1.25")
import trimesh  # noqa: E402
from scipy.ndimage import binary_fill_holes  # noqa: E402

import c31geo as C  # noqa: E402

PX, CROP = 0.04, 16.0
VIEWS = [("rear34", 150, 20), ("side", 90, 0)]
LIM = 0.15
CTL_MIN = 0.15            # the control must FAIL the 15 % gate (the shape expects > 35 %; reported)
HANDS = [("Gear_L_Body", "body", -1), ("Gear_R_Body", "body", 1), ("Gear_L_Wing", "wing", -1), ("Gear_R_Wing", "wing", 1)]
L_WHITE, L_CHAR = 0.93, 0.17


VIS_TOL = 0.02          # mm: a drum pixel is visible when the drum's front depth is the scene's first hit within this


def tm(m, o):
    t = m.to_mesh()
    V = np.asarray(t.vert_properties[:, :3], float).copy()
    F = np.asarray(t.tri_verts, int)
    V[:, 1] *= o
    if o < 0:
        F = F[:, ::-1]
    return trimesh.Trimesh(V, F, process=False)


def drum_solid(fam):
    """bf in the unit frame, exactly as c31geo.truck31 builds it."""
    big = 20.0
    hp = C.AH - C.V_FAM[fam]
    bf = C._cyl_y(C.BRAKE_R, -C.A, C.AH, -C.BRAKE_V, C.BRAKE_V, C.Q) ^ C.box(-big, C.U_P - C.BRAKE_AFT, -big, big, C.KEEL, big)
    return bf.translate((-C.U_P, 0, -hp)), (-C.A - C.U_P, 0.0, C.AH - hp)


def raster(V, F, n, lab=None):
    """orthographic z-buffer: V (k, 3) in camera coords (x right, y up, z depth toward the camera = larger is nearer);
    returns (depth, label, coverage) per pixel; pixel centres (i + 0.5) * PX - CROP / 2."""
    zb = np.full((n, n), -np.inf)
    lb = np.full((n, n), -1)
    cov = np.zeros((n, n), bool)
    P = (V[:, :2] + CROP / 2) / PX - 0.5                   # pixel-centre coordinates
    for k, (a, b, c) in enumerate(F):
        pa, pb, pc = P[a], P[b], P[c]
        x0 = max(int(math.floor(min(pa[0], pb[0], pc[0]))), 0)
        x1 = min(int(math.ceil(max(pa[0], pb[0], pc[0]))), n - 1)
        y0 = max(int(math.floor(min(pa[1], pb[1], pc[1]))), 0)
        y1 = min(int(math.ceil(max(pa[1], pb[1], pc[1]))), n - 1)
        if x1 < x0 or y1 < y0:
            continue
        den = (pb[1] - pc[1]) * (pa[0] - pc[0]) + (pc[0] - pb[0]) * (pa[1] - pc[1])
        if abs(den) < 1e-12:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        l1 = ((pb[1] - pc[1]) * (xs - pc[0]) + (pc[0] - pb[0]) * (ys - pc[1])) / den
        l2 = ((pc[1] - pa[1]) * (xs - pc[0]) + (pa[0] - pc[0]) * (ys - pc[1])) / den
        l3 = 1.0 - l1 - l2
        ins = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        if not ins.any():
            continue
        z = l1 * V[a, 2] + l2 * V[b, 2] + l3 * V[c, 2]
        yy, xx = ys[ins], xs[ins]
        cov[yy, xx] = True
        if lab is not None:
            zz = z[ins]
            nr = zz > zb[yy, xx]
            zb[yy[nr], xx[nr]] = zz[nr]
            lb[yy[nr], xx[nr]] = lab[k]
    return zb, lb, cov


def render(scene, labels, drum, centre, az, el, tyres=None):
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    up = np.array([0.0, 0.0, 1.0]) - d * d[2]
    up /= np.linalg.norm(up)
    rt = np.cross(up, d)
    n = int(round(CROP / PX))

    def cam(m):
        X = np.asarray(m.vertices, float) - np.asarray(centre)[None, :]
        return np.c_[X @ rt, X @ up, X @ d]
    Vs = cam(scene)
    zb, lb, _ = raster(Vs, np.asarray(scene.faces), n, labels)
    zd, _, hit_d = raster(cam(drum), np.asarray(drum.faces), n, np.zeros(len(drum.faces), int))
    vis_d = hit_d & np.isfinite(zb) & (zd >= zb - VIS_TOL)    # the drum surface IS the first scene hit (not occluded)
    tyre_sil = np.zeros((n, n), bool)                       # per tyre: its silhouette with its own hub hole filled
    for tc in tyres.split(only_watertight=False):
        if len(tc.faces) < 8:
            continue
        tyre_sil |= binary_fill_holes(raster(cam(tc), np.asarray(tc.faces), n)[2])
    # |v| of the first hit: invert the camera map at the pixel centre and its depth
    g = (np.arange(n) + 0.5) * PX - CROP / 2
    gx, gy = np.meshgrid(g, g)
    Pw = np.asarray(centre)[None, None, :] + gx[..., None] * rt + gy[..., None] * up + np.where(np.isfinite(zb), zb, 0)[..., None] * d
    vabs = np.abs(Pw[..., 1])
    first = lb
    tyre = tyre_sil                                         # projected wheel discs (gaps BETWEEN tyres stay in the mask)
    mask = vis_d                                            # a tyre (or anything) in front of the drum already removes the pixel;
    #                                                         subtracting whole wheel discs would also cut drum that is IN FRONT of
    #                                                         the far tyre (measured: 1808 of the visible drum px left)
    white = mask & (first == 0)
    img = np.full((n, n), 1.0)
    img[first == 0] = L_WHITE
    img[first == 1] = L_CHAR
    fl = lambda x: x[::-1]                                  # noqa: E731  image rows top-down
    return dict(mask=int(mask.sum()), white=int(white.sum()), drum_px=int(hit_d.sum()), drum_vis_px=int(vis_d.sum()), tyre_in_drum=int((vis_d & tyre).sum()),
                img=fl(img), maskimg=fl(mask), whiteimg=fl(white))


def run(colour, out, tag):
    res = {}
    for g, fam, o in HANDS:
        body, tyre, ti = C.truck31(fam, keep_parts=True, stopset=C.final_stopset(fam), drum_colour=colour)
        white = body - tyre
        mw, mc = tm(white, o), tm(tyre, o)
        scene = trimesh.util.concatenate([mw, mc])
        labels = np.concatenate([np.zeros(len(mw.faces), int), np.ones(len(mc.faces), int)])
        tyre_only = C.truck31(fam, keep_parts=True, stopset=C.final_stopset(fam), drum_colour="off")[1]
        tyres = tm(tyre_only, o)
        dm, c0 = drum_solid(fam)
        drum = tm(dm, o)
        centre = (c0[0], 0.0, c0[2])
        res[g] = {"drum_colour_vol": ti.get("drum_colour_vol"), "colour_vol": round(float(tyre.volume()), 4),
                  "white_vol": round(float(white.volume()), 4)}
        for vn, az, el in VIEWS:
            r = render(scene, labels, drum, centre, az, el, tyres=tyres)
            frac = r["white"] / r["mask"] if r["mask"] >= 50 else None
            res[g][vn] = dict(az=az, el=el, mask_px=r["mask"], white_px=r["white"], drum_px=r["drum_px"], drum_vis_px=r["drum_vis_px"],
                              tyre_disc_px_in_drum=r["tyre_in_drum"], white_frac=None if frac is None else round(frac, 4))
            try:
                from PIL import Image
                rgb = np.stack([r["img"]] * 3, -1)
                rgb[r["whiteimg"]] = (1.0, 0.0, 1.0)
                Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(out / f"drum_{tag}_{g}_{vn}.png")
            except Exception as ex:  # noqa: BLE001
                res[g][vn]["png_err"] = str(ex)
    return res


MIN_MASK = 5000          # FINAL-J1 A2 validity: rear-3/4 mask px per truck (a camera below this is INVALID, not PASS)
GATE_VIEW = "rear34"     # FINAL-J1 A2: the gate view; side az 90 el 0 is INFO only


def verdict(res):
    """(worst rear-3/4 white fraction, valid (every truck mask >= MIN_MASK), pass)."""
    rows = [res[g][GATE_VIEW] for g in res]
    valid = bool(rows) and all(r["mask_px"] >= MIN_MASK for r in rows)
    worst = max(r["white_px"] / r["mask_px"] for r in rows) if valid else None
    return (None if worst is None else round(worst, 4)), valid, bool(valid and worst <= LIM)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    colour = sys.argv[sys.argv.index("--colour") + 1] if "--colour" in sys.argv else C.DRUM_COLOUR
    R = {"gate": "G-DRUM", "ruling": "FINAL-J J-11 / FINAL-J1 A2", "limit": LIM, "min_mask_px": MIN_MASK, "colour": colour,
         "manifest_sha256": os.environ.get("C31_CASE_SHA")}
    R["design"] = run(colour, out, "design")
    w, valid, ok = verdict(R["design"])
    rows = "; ".join(f"{g} {R['design'][g][GATE_VIEW]['white_px']}/{R['design'][g][GATE_VIEW]['mask_px']}"
                     f" = {R['design'][g][GATE_VIEW]['white_frac']}" for g in R["design"])
    vols = sorted({R["design"][g]["drum_colour_vol"] for g in R["design"]}, key=lambda x: (x is None, x))
    print(f"GATE G-DRUM (J-11/J1) drum colour '{colour}' (Charcoal drum vol {vols} mm3/truck): rear-3/4 az150 el20 white px / "
          f"first-hit drum mask px: {rows}; mask >= {MIN_MASK} on every truck: {'valid' if valid else 'INVALID'}; worst {w} "
          f"(<= {LIM}) -> {'PASS' if ok else 'FAIL'}")
    info = "; ".join(f"{g} {R['design'][g]['side']['drum_vis_px']} vis px" for g in R["design"])
    print(f"INFO G-DRUM side az90 el0 (FINAL-J1: INFO only): visible drum {info} "
          f"({'N/A, drum fully behind the wheel discs' if all(R['design'][g]['side']['drum_vis_px'] == 0 for g in R['design']) else 'see json'})")
    R.update(pass_=ok, valid=valid, worst=w)
    ctl_ok = True
    if "--ctl" in sys.argv:
        for cname, ccol, exp in (("(i) Porcelain drum (P5-A, drum_colour off)", "off", 1.0),
                                 ("(ii) D-ms3x literal ms3-excluded list", "ms3x", 0.2264)):
            rc = run(ccol, out, f"ctl_{ccol}")
            wc, vc, okc = verdict(rc)
            R[f"ctl_{ccol}"] = dict(worst=wc, valid=vc, passes=okc, res=rc)
            fails = vc and not okc
            ctl_ok &= fails
            print(f"CONTROL G-DRUM {cname}: worst white fraction {wc} (lead {exp}; > {LIM}), mask "
                  f"{'valid' if vc else 'INVALID'} -> {'FAIL -> NEGATIVE CONTROL OK' if fails else 'PASS -> NEGATIVE CONTROL BAD'}")
    (out / "c31drum.json").write_text(json.dumps(R, indent=1))
    sys.exit(0 if ok and ctl_ok else 1)


if __name__ == "__main__":
    main()
