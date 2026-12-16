"""G-W2b (round 18 c5, ruling-c5-final W2, dispute D1): the photographed wheel faces against the built ones.

  python3 wheel_photo.py --blend <blend> --out <new dir> [--image <owner render png>] [--rgb-shift N]
  python3 wheel_photo.py --freeze-kappa

The tool renders the blend's owner look itself (compare.py glance worker: Workbench solid, studio light, material colour,
the packet's own code path) at the locked photo-side camera, and casts one ray per polar sample through the same camera
for the first-hit material (material ID). Each hub centre is the built blend's `L <front|rear> rim lip` bounding-box
centre (x, z), taken on the plane y -27.0. The photograph's lip circles are frozen in ref/wheel_photo.json together with
the photograph's sha256 (the photograph itself is never committed). Polar grid: r 0.5-10.0 step 0.05 (finished mm), angle
0-360 step 0.5 deg, nearest pixel (the lead's polar.py / mpolar.py).

Rows (each wheel):
  1  agreement: Otsu silver masks of the photograph and of the owner render over r 1.5-7.5 agree at the best rotation
     (0-71.5 deg in 0.5 steps; the lead's agree.py) on >= front_min (front) / 0.86 (rear) of the samples. D2 R3:
     front_min = max(0.870, min(0.880, kappa_f - 0.005)), kappa_f being the reader's photographic ceiling: the same
     reader's agreement between the photograph's own front and rear wheels (r 1.5-6.9). `--freeze-kappa` fits the
     registration and kappa_f and writes both into ref/wheel_photo.json; every run recomputes kappa_f and must match.
  R  registration (D4): each photographed wheel is unwrapped about the circle through its own five dark lug-ring
     centroids (the factory hub; offsets from the frozen lip circle frozen in ref/wheel_photo.json); the ring centroids'
     radii about that centre spread <= 0.05. `--registration lip` (the superseded lip circles) must FAIL it.
  2  bands: the candidate's non-silver first-hit fraction (material ID, compare.palette_category) per band:
     front r 6.40-7.00 <= 0.10; rear r 6.40-6.75 <= 0.15; r 5.6-6.2 in 0.25-0.55; r 4.2-5.0 in 0.30-0.60.
  H  binding: the photograph's sha256 equals the frozen one; with --image, the supplied image must be pixel-identical to
     the fresh render of --blend (a stale or base render under the candidate's name FAILS).
Diagnostics only: the photograph's own L < 150 band fractions, the photometric whole-disc dark fraction (r <= 7.05,
area-weighted) of photograph and render, and the absolute centre residual (model hub against photo lip centre, px).
--rgb-shift N adds N to every channel of the owner render before reading it (control: row 2 must not change).
Certifies the face's light/dark pattern and its silver/non-silver bands as seen from the photo-side camera. NOT the
window shape in 3D (G-W2a, wheel_probe.py), NOT printability (G-W2s). Exit 0 PASS, 1 FAIL, 2 usage.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

RS = np.arange(0.5, 10.0, 0.05)
TH = np.radians(np.arange(0, 360, 0.5))
AGREE_MIN = {"rear": 0.86}   # front: from ref/wheel_photo.json (kappa_f, D2 R3)
KAPPA_R = (1.5, 6.9)
BANDS = {"front": [((6.40, 7.00), None, 0.10), ((5.6, 6.2), 0.25, 0.55), ((4.2, 5.0), 0.30, 0.60)],
         "rear": [((6.40, 6.75), None, 0.15), ((5.6, 6.2), 0.25, 0.55), ((4.2, 5.0), 0.30, 0.60)]}
MID_R = (1.5, 7.5)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def otsu(a):
    h, _ = np.histogram(a, 256, (0, 256)); p = h / h.sum(); best = (0, 0)
    for t in range(1, 255):
        w0 = p[:t].sum(); w1 = 1 - w0
        if w0 == 0 or w1 == 0:
            continue
        m0 = (np.arange(t) * p[:t]).sum() / w0; m1 = (np.arange(t, 256) * p[t:]).sum() / w1
        v = w0 * w1 * (m0 - m1) ** 2
        if v > best[0]:
            best = (v, t)
    return best[1]


def grid(cen, y0):
    R, T = np.meshgrid(RS, TH, indexing="ij")
    return np.c_[(cen[0] + R * np.cos(T)).ravel(), np.full(R.size, y0), (cen[2] + R * np.sin(T)).ravel()], R.shape


def sample(C, cam, im, cen, y0):
    pts, shape = grid(cen, y0)
    uv, _ = C.project(cam, pts)
    u = np.clip(np.round(uv[:, 0]).astype(int), 0, im.shape[1] - 1)
    v = np.clip(np.round(uv[:, 1]).astype(int), 0, im.shape[0] - 1)
    return im[v, u].reshape(shape)


def onplane(C, cam, uv, y0):
    o, d = C.cam_ray(cam, uv); t = (y0 - o[1]) / d[1]; return o + t * d


def stud_rings(ph):
    """The photograph's five dark lug rings in an unwrap: centroids (x, z on the plane, about the unwrap centre)."""
    m = (RS >= MID_R[0]) & (RS <= MID_R[1]); D = ph < otsu(ph[m])
    R, T = np.meshgrid(RS, TH, indexing="ij"); k = (R >= 0.9) & (R <= 2.8) & D
    ang = np.degrees(T[k]) % 360; xs, zs = (R * np.cos(T))[k], (R * np.sin(T))[k]
    hist = np.histogram(ang, 72, (0, 360))[0]; on = hist > hist.max() * 0.15; runs, s = [], None
    for j in range(144):
        if on[j % 72] and s is None:
            s = j
        if not on[j % 72] and s is not None:
            if s < 72:
                runs.append((s * 5, j * 5))
            s = None
    return np.array([(xs[sel].mean(), zs[sel].mean()) for sel in (((ang - a0) % 360) <= (a1 - a0) for a0, a1 in runs)])


def circle_fit(P):
    A = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]; cx, cz, c = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    return cx, cz, float(np.sqrt(c + cx * cx + cz * cz))


def photo_centres(C, cam, ref, mode):
    """D4: each photographed wheel is unwrapped about the circle through its own five lug rings (the factory hub);
    mode 'lip' is the superseded lip-circle registration (a control)."""
    y0 = ref["plane_y"]; out = {}
    for n in ("front", "rear"):
        c = onplane(C, cam, ref["lip_px"][n][:2], y0)
        if mode == "studs":
            dx, dz = ref["registration"]["offset_mm"][n]; c = c + np.array([dx, 0.0, dz])
        out[n] = c
    return out


def photo_polars(C, cam, photo_l, ref, mode="studs"):
    y0 = ref["plane_y"]
    return {n: sample(C, cam, photo_l, c, y0) for n, c in photo_centres(C, cam, ref, mode).items()}


def kappa(ph):
    m = (RS >= KAPPA_R[0]) & (RS <= KAPPA_R[1])
    a, b = ph["front"][m], ph["rear"][m]
    A, B = a > otsu(a), b > otsu(b)
    return max(((A == np.roll(B, j, axis=1)).mean(), j * 0.5) for j in range(144))


def front_min(k):
    return round(max(0.870, min(0.880, k - 0.005)), 4)


# ------------------------------------------------------------------------------------------- Blender side (material ID)
def worker(job_path):
    import re
    import bpy
    from mathutils import Vector
    import compare as C
    job = json.loads(Path(job_path).read_text())
    body, hidden = C._w_body(bpy, C.EXCLUDE_DEFAULT)
    keep = {o.name for o in body}
    hubs = {}
    for n in ("front", "rear"):
        o = bpy.data.objects[f"L {n} rim lip"]
        w = [o.matrix_world @ Vector(c) for c in o.bound_box]
        hubs[n] = [(min(p.x for p in w) + max(p.x for p in w)) / 2, (min(p.y for p in w) + max(p.y for p in w)) / 2,
                   (min(p.z for p in w) + max(p.z for p in w)) / 2]
    out = {"hubs": hubs}
    if job.get("rays"):
        sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); cache = {}
        o0 = Vector(job["origin"]); cats = []; faceside = []
        frx = re.compile(r"(perforated wheel face|rim lip|wheel nuts|centre cap|hub plate)$")
        for d in np.load(job["rays"]):
            org, dv, cat, fs = o0.copy(), Vector(d.tolist()), "none", False
            for _ in range(12):
                hit, loc, _n, idx, ob, _m = sc.ray_cast(dg, org, dv)
                if not hit:
                    break
                if ob.name not in keep:
                    org = loc + dv * 1e-3; continue
                ev = cache.get(ob.name)
                if ev is None:
                    ev = cache[ob.name] = ob.evaluated_get(dg).data
                mi = ev.polygons[idx].material_index if idx < len(ev.polygons) else 0
                ms = ob.material_slots
                m = ms[mi].material if mi < len(ms) and ms[mi].material else (ms[0].material if len(ms) else None)
                cat = C.palette_category(m.name if m else "") or "other"
                fs = bool(frx.search(ob.name))
                break
            cats.append(cat); faceside.append(fs)
        out["cats"] = cats; out["faceside"] = faceside
    Path(job["result"]).write_text(json.dumps(out))


def blender(blend, job, out):
    import compare as C
    jp = out / "mid_job.json"; job = dict(job, result=str(out / "mid_result.json")); jp.write_text(json.dumps(job))
    p = subprocess.run([C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", str(Path(__file__).resolve()),
                        "--", "_mid", str(jp)], capture_output=True, text=True)
    (out / "mid_blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0:
        raise SystemExit(f"wheel_photo: Blender failed ({p.returncode}); see {out / 'mid_blender.log'}")
    return json.loads((out / "mid_result.json").read_text())


def main():
    global Image
    from PIL import Image
    import compare as C
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--blend"); ap.add_argument("--out")
    ap.add_argument("--freeze-kappa", action="store_true", help="fit the stud-ring registration and kappa_f on the photograph and "
                    "freeze both in ref/wheel_photo.json")
    ap.add_argument("--registration", default="studs", choices=("studs", "lip"), help="lip: the superseded registration (control)")
    ap.add_argument("--image", help="an owner render claimed to be of --blend (binding row H)")
    ap.add_argument("--rgb-shift", type=int, default=0)
    a = ap.parse_args()
    rp = HERE.parent / "ref" / "wheel_photo.json"
    if a.freeze_kappa:
        ref = json.loads(rp.read_text())
        cpath = HERE.parent / "ref" / "cameras" / "photo-side.json"
        cam = C._cam_image(json.loads(cpath.read_text()), cpath)
        if sha(cam["image"]) != ref["photo_sha256"]:
            print("wheel_photo: the photograph's sha256 differs from the frozen one"); return 1
        pl = np.asarray(Image.open(cam["image"]).convert("L")).astype(float); reg = {"offset_mm": {}, "spread_lip": {}, "spread_studs": {}}
        for n, c in photo_centres(C, cam, ref, "lip").items():
            P = stud_rings(sample(C, cam, pl, c, ref["plane_y"])); cx, cz, _r = circle_fit(P)
            reg["offset_mm"][n] = [round(float(cx), 4), round(float(cz), 4)]; rr = np.hypot(P[:, 0], P[:, 1])
            reg["spread_lip"][n] = round(float(rr.max() - rr.min()), 4)
        ref["registration"] = dict(reg, rule="D4: unwrap about the circle through the photographed wheel's own five lug-ring centroids")
        for n, c in photo_centres(C, cam, ref, "studs").items():
            rr = np.hypot(*stud_rings(sample(C, cam, pl, c, ref["plane_y"])).T); ref["registration"]["spread_studs"][n] = round(float(rr.max() - rr.min()), 4)
        k, rot = kappa(photo_polars(C, cam, pl, ref))
        ref["kappa_f"] = {"value": round(float(k), 4), "rotation_deg": rot, "band_r": list(KAPPA_R), "photo_sha256": ref["photo_sha256"],
                          "registration": "studs", "front_min": front_min(float(k)),
                          "rule": "D2 R3 / D4: front_min = max(0.870, min(0.880, kappa_f - 0.005)), registration on the lug rings"}
        rp.write_text(json.dumps(ref, indent=2) + "\n")
        print(f"registration {json.dumps(ref['registration'])}")
        print(f"kappa_f {k:.4f} at {rot:.1f} deg (r {KAPPA_R[0]}-{KAPPA_R[1]}); front_min {front_min(float(k))}"); return 0
    if not (a.blend and a.out):
        ap.print_usage(); return 2
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        print(f"wheel_photo: {out} is not empty; use a new folder"); return 2
    out.mkdir(parents=True, exist_ok=True)
    ref = json.loads(rp.read_text())
    cpath = HERE.parent / "ref" / "cameras" / "photo-side.json"
    cam = C._cam_image(json.loads(cpath.read_text()), cpath)
    y0 = ref["plane_y"]
    rows, rep = [], {"blend": str(Path(a.blend).resolve()), "blend_sha256": sha(a.blend), "photo": cam["image"],
                     "photo_sha256": sha(cam["image"])}
    rows.append(("H photo", rep["photo_sha256"] == ref["photo_sha256"], f"photo sha {rep['photo_sha256'][:12]} frozen {ref['photo_sha256'][:12]}"))
    photo_l = np.asarray(Image.open(cam["image"]).convert("L")).astype(float)
    kf = ref.get("kappa_f") or {}
    ph_all = photo_polars(C, cam, photo_l, ref, a.registration); centres = photo_centres(C, cam, ref, a.registration)
    k_now = float(kappa(photo_polars(C, cam, photo_l, ref))[0])
    for n in ("front", "rear"):
        rr = np.hypot(*stud_rings(ph_all[n]).T); sp = float(rr.max() - rr.min())
        rows.append((f"R {n} registration", sp <= 0.05, f"{a.registration}: lug-ring centroid radii {', '.join(f'{v:.3f}' for v in rr)}; spread {sp:.3f} (<= 0.05)"))
    rows.append(("H kappa", bool(kf) and abs(k_now - kf["value"]) < 5e-5 and kf.get("front_min") == front_min(kf["value"]),
                 f"kappa_f recomputed {k_now:.4f}, frozen {kf.get('value')}; front_min {kf.get('front_min')}"))
    amin = dict(AGREE_MIN, front=kf.get("front_min", 0.88))
    raw = out / "raw"
    C.run_worker(a.blend, {"cameras": [{"name": "photo-side", "json": cam}], "render": "glance", "out": str(raw),
                           "exclude": C.EXCLUDE_DEFAULT}, raw)
    own = raw / "owner_photo-side.png"; rep["render_sha256"] = sha(own)
    if a.image:
        same = np.array_equal(np.asarray(Image.open(a.image).convert("RGB")), np.asarray(Image.open(own).convert("RGB")))
        rows.append(("H image", same, f"--image {Path(a.image).name} sha {sha(a.image)[:12]} vs fresh render {rep['render_sha256'][:12]}: "
                                      + ("pixel-identical" if same else "DIFFERENT")))
    rgb = np.asarray(Image.open(a.image if a.image else own).convert("RGB")).astype(float)
    rgb = np.clip(rgb + a.rgb_shift, 0, 255)
    model_l = np.asarray(Image.fromarray(rgb.astype(np.uint8)).convert("L")).astype(float)
    # material ID: one ray per polar sample, through the photo-side camera
    first = blender(a.blend, {}, out)
    hubs = first["hubs"]; dirs = []; cens = {}
    for n in ("front", "rear"):
        hx, _hy, hz = hubs[n]; cens[n] = np.array([hx, y0, hz])
        pts, shape = grid(cens[n], y0)
        d = pts - np.asarray(cam["location"], float); dirs.append(d / np.linalg.norm(d, axis=1)[:, None])
    np.save(out / "mid_rays.npy", np.concatenate(dirs))
    mid = blender(a.blend, {"rays": str(out / "mid_rays.npy"), "origin": cam["location"]}, out)
    cats, faceside = mid["cats"], mid["faceside"]
    nper = len(RS) * len(TH); rep["wheels"] = {}
    band15 = (RS >= MID_R[0]) & (RS <= MID_R[1])
    for k, n in enumerate(("front", "rear")):
        ph = ph_all[n]; md = sample(C, cam, model_l, cens[n], y0)
        uvc, _ = C.project(cam, centres[n][None]); cx, cy = float(uvc[0, 0]), float(uvc[0, 1])
        uvh, _ = C.project(cam, cens[n][None]); resid = float(np.hypot(uvh[0, 0] - cx, uvh[0, 1] - cy))
        sil = np.array([c == "silver" for c in cats[k * nper:(k + 1) * nper]]).reshape(len(RS), len(TH))
        fsd = np.array(faceside[k * nper:(k + 1) * nper]).reshape(len(RS), len(TH))
        ta, tb = otsu(ph[band15]), otsu(md[band15]); A, B = ph[band15] > ta, md[band15] > tb
        agree, rot = max(((A == np.roll(B, j, axis=1)).mean(), j * 0.5) for j in range(144))
        rows.append((f"1 {n} agreement", agree >= amin[n], f"{agree:.4f} at {rot:.1f} deg (>= {amin[n]}; Otsu photo {ta} model {tb})"))
        w = {"agreement": round(float(agree), 4), "rotation_deg": rot, "otsu": [int(ta), int(tb)], "hub": hubs[n],
             "centre_residual_px": round(resid, 2), "bands": []}
        for (r0, r1), lo, hi in BANDS[n]:
            m = (RS >= r0) & (RS < r1)
            f = float((~sil[m]).mean()); fp = float((ph[m] < 150).mean())
            ok = f <= hi and (lo is None or f >= lo)
            rows.append((f"2 {n} r {r0:.2f}-{r1:.2f}", ok, f"non-silver {f:.3f} in [{lo if lo is not None else 0}, {hi}] (photo L<150 {fp:.3f})"))
            w["bands"].append({"r": [r0, r1], "candidate": round(f, 4), "photo_L150": round(fp, 4), "lo": lo, "hi": hi, "pass": ok,
                               "diag_not_face_layer": round(float((~fsd[m]).mean()), 4)})
        m7 = RS <= 7.05; wt = RS[m7][:, None] * np.ones((1, len(TH)))
        w["diag_dark_photo_L150"] = round(float(((ph[m7] < 150) * wt).sum() / wt.sum()), 4)
        w["diag_nonsilver_candidate"] = round(float(((~sil[m7]) * wt).sum() / wt.sum()), 4)
        rep["wheels"][n] = w
        np.savez_compressed(out / f"polar_{n}.npz", r=RS, photo=ph, owner=md, silver=sil)
        for tag, arr in (("photo", ph), ("owner", md), ("mid", np.where(sil, 200, 30))):
            Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((720 * 2, len(RS) * 4)).save(out / f"polar_{tag}_{n}.png")
    ok = all(r[1] for r in rows)
    rep["rows"] = [{"row": r[0], "pass": bool(r[1]), "detail": r[2]} for r in rows]; rep["verdict"] = "PASS" if ok else "FAIL"
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    lines = [f"# G-W2b wheel_photo: {rep['verdict']}", "", f"blend `{rep['blend_sha256'][:16]}`, render `{rep['render_sha256'][:16]}`", "",
             "| Row | Result | Detail |", "|---|---|---|"] + [f"| {r[0]} | {'PASS' if r[1] else 'FAIL'} | {r[2]} |" for r in rows]
    lines += ["", "Diagnostic, first hit behind the face layer (not face, lip, nut, cap) by band: " + "; ".join(
        f"{n} " + ", ".join(f"r {b['r'][0]}-{b['r'][1]} {b['diag_not_face_layer']}" for b in w["bands"]) for n, w in rep["wheels"].items())]
    lines += ["", "Diagnostics: " + "; ".join(f"{n} centre residual {w['centre_residual_px']} px, photometric dark (photo L<150) "
                                              f"{w['diag_dark_photo_L150']}, candidate non-silver {w['diag_nonsilver_candidate']}"
                                              for n, w in rep["wheels"].items())]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:][:1] == ["_mid"]:
        worker(sys.argv[sys.argv.index("--") + 2])
    else:
        sys.exit(main())
