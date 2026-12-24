"""N11 T7 bore luminance (lead ruling F5: rear-ams with shadows on, N10 against N11, measured mean luminance).
PY shadow_lum.py <W> <OUT> <N10 publish views> <N11 noshadow.png> <N10 noshadow.png> -> W/rear-ams-shadow.json
Inputs from render_shadow.py: views/rear-ams-shadow.png (N11, published), views/n11/_src/n10/rear-ams-shadow.png (N10, not published),
the shadows-off renders of the same camera and W/rear-ams-shadow-depth-n11/n10.json (first-hit X per pixel round the tail-cone axis).
Identity: each shadows-off render must equal its published rear-ams.png (max pixel diff 0), so shadows are the only change.
T7 bore mask (N11 mesh): the 4-connected set of pixels, seeded at the projected tail axis (352, 0, 41.15), whose first hit is the
aft-alloy part at least 1.0 mm below the alloy lip face; core = the mask eroded by one pixel (no lip anti-aliasing); lip ring = alloy
within 0.2 mm of the lip face and 2.5 mm of the axis; face = the white aft-body end face (X 350.5) within 4 mm of the axis.
Mean Rec.709 luma (sRGB 0-255) of these same pixels in N11 and N10, shadows on and off.
Negative control: the same mask finder on the N10 mesh must find no alloy-floored bore (N10's nozzle recess ends on the white body)."""
import json, os, sys
import numpy as np
from PIL import Image

W, OUT, N10V, NS11, NS10 = sys.argv[1:6]


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)


def luma(a):
    a = a.astype(np.float64)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def depth(p):
    d = json.load(open(p))
    H = np.array([[np.nan if x is None else x for x in r] for r in d["hit_x"]])
    return d, H, np.array(d["hit_part"])


def bore_of(d, H, P):
    n = d["window"]["n"]
    if "aft-alloy [Table]" not in d["parts"]:
        return None, None, "no aft-alloy part in the window"
    al = d["parts"].index("aft-alloy [Table]")
    lip = float(np.nanmax(np.where(P == al, H, np.nan)))
    deep = (P == al) & (H <= lip - 1.0)
    ci, cj = int(d["axis_px"][0] - d["window"]["i0"]), int(d["axis_px"][1] - d["window"]["j0"])
    if not deep[cj, ci]:
        return None, lip, "axis pixel hits %s at X %.3f (%.2f mm below its alloy lip X %.3f): no alloy-floored bore" % (
            d["parts"][P[cj, ci]] if P[cj, ci] >= 0 else "nothing", H[cj, ci], lip - H[cj, ci], lip)
    m = np.zeros_like(deep); st = [(cj, ci)]
    while st:
        j, i = st.pop()
        if 0 <= j < n and 0 <= i < n and deep[j, i] and not m[j, i]:
            m[j, i] = True; st += [(j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)]
    return m, lip, "bore"


d11, H11, P11 = depth(os.path.join(W, "rear-ams-shadow-depth-n11.json"))
d10, H10, P10 = depth(os.path.join(W, "rear-ams-shadow-depth-n10.json"))
assert d11["window"] == d10["window"] and d11["axis_px"] == d10["axis_px"] and d11["camera_def"] == d10["camera_def"]
for k in ("light_direction", "shadow_intensity", "shadow_shift", "shadow_focus"):
    assert d11[k] == d10[k], k
i0, j0, n = d11["window"]["i0"], d11["window"]["j0"], d11["window"]["n"]
s = d11["mm_per_px"]

ident = {}
for name, ns, pub in (("N11", NS11, os.path.join(OUT, "views/rear-ams.png")), ("N10", NS10, os.path.join(N10V, "rear-ams.png"))):
    a, b = rgb(ns), rgb(pub)
    ident[name] = int(np.abs(a - b).max()) if a.shape == b.shape else "size %s != %s" % (a.shape, b.shape)
assert ident == {"N11": 0, "N10": 0}, ident

bore, lip, why = bore_of(d11, H11, P11)
assert bore is not None, why
core = bore.copy()
for dj in (-1, 0, 1):
    for di in (-1, 0, 1):
        core &= np.roll(np.roll(bore, dj, 0), di, 1)
al, wh = d11["parts"].index("aft-alloy [Table]"), d11["parts"].index("aft-white [Table]")
yy, xx = np.mgrid[0:n, 0:n]
r = np.hypot(xx + 0.5 - (d11["axis_px"][0] - i0), yy + 0.5 - (d11["axis_px"][1] - j0)) * s
ring = (P11 == al) & (H11 >= lip - 0.2) & (r < 2.5)
face = (P11 == wh) & (np.abs(H11 - 350.5) < 0.05) & (r < 4.0)
floor = float(np.nanmedian(H11[bore]))
ctl_mask, ctl_lip, ctl_why = bore_of(d10, H10, P10)
ctl_ok = ctl_mask is None

imgs = {"N11 shadows on": os.path.join(OUT, "views/rear-ams-shadow.png"), "N11 shadows off": NS11,
        "N10 shadows on": os.path.join(OUT, "views/n11/_src/n10/rear-ams-shadow.png"), "N10 shadows off": NS10}
lum = {}
for k, p in imgs.items():
    Y = luma(rgb(p)[j0:j0 + n, i0:i0 + n])
    lum[k] = {m: round(float(Y[v].mean()), 1) for m, v in (("bore", bore), ("bore_core", core), ("lip_ring", ring), ("face", face))}
    lum[k]["bore_over_ring"] = round(lum[k]["bore"] / lum[k]["lip_ring"], 3)
    lum[k]["bore_over_face"] = round(lum[k]["bore"] / lum[k]["face"], 3)

u, c = np.unique(P10[bore], return_counts=True)
n10_at_bore = {(d10["parts"][a] if a >= 0 else "none"): int(b) for a, b in zip(u, c)}
rep = dict(
    what="T7 APU-exhaust bore in the rear-ams view with Workbench shadows on (views/rear-ams-shadow.png), N11 against N10",
    render=dict(file="views/rear-ams-shadow.png", n10_file="views/n11/_src/n10/rear-ams-shadow.png (not published)", camera="rear (render-cams.json)",
                look="AMS look of the view set (Workbench, MATERIAL, paint.sl, cavity BOTH, AgX, aa 16) + shadows ON",
                light_direction=d11["light_direction"], light_from_world=d11["light_from_world"], shadow_intensity=d11["shadow_intensity"],
                shadow_shift=d11["shadow_shift"], shadow_focus=d11["shadow_focus"],
                light_off_axis_deg=round(float(np.degrees(np.arccos(d11["light_from_world"][0] / np.linalg.norm(d11["light_from_world"])))), 1)),
    shadows_off_identity_max_diff=ident,
    t7_bore_n11=dict(px=int(bore.sum()), core_px=int(core.sum()), eq_diameter_mm=round(2 * float(np.sqrt(bore.sum() / np.pi)) * s, 2), lip_face_x=round(lip, 3),
                     floor_x=round(floor, 3), depth_mm=round(lip - floor, 2), centre_px=[round(float(xx[bore].mean() + 0.5 + i0), 2), round(float(yy[bore].mean() + 0.5 + j0), 2)],
                     mm_per_px=s, lip_ring_px=int(ring.sum()), face_px=int(face.sum())),
    n10_same_pixels=dict(first_hit_parts=n10_at_bore, first_hit_x_median=round(float(np.nanmedian(H10[bore])), 3)),
    negative_control=dict(what="bore finder on the N10 mesh (no T7 alloy-floored bore) must find none", result=ctl_why, ok=ctl_ok),
    mean_luma=lum,
)
json.dump(rep, open(os.path.join(W, "rear-ams-shadow.json"), "w"), indent=1)
t = rep["t7_bore_n11"]
print("T7 BORE N11: %d px, eq dia %.2f mm, depth %.2f mm (lip X %.3f, floor X %.3f), centre px %s" % (t["px"], t["eq_diameter_mm"], t["depth_mm"], t["lip_face_x"], t["floor_x"], t["centre_px"]))
print("SHADOWS-OFF IDENTITY vs published rear-ams.png: %s -> PASS" % ident)
for k, v in lum.items():
    print("LUMA %-16s bore %5.1f core %5.1f lip ring %5.1f face %5.1f  bore/ring %.3f bore/face %.3f"
          % (k, v["bore"], v["bore_core"], v["lip_ring"], v["face"], v["bore_over_ring"], v["bore_over_face"]))
print("N10 at the N11 bore pixels: %s, median first-hit X %.3f" % (n10_at_bore, rep["n10_same_pixels"]["first_hit_x_median"]))
print("CONTROL N10 mesh bore finder: %s -> %s" % (ctl_why, "no T7 bore found (NEGATIVE CONTROL OK)" if ctl_ok else "NOT CAUGHT"))
assert ctl_ok
