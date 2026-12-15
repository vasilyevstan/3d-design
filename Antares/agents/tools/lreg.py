"""lreg.py: the left-lamp registration read (c4 brief item 4). Read only; it changes no shape.

Both lamp units are re-read in photo-front in the dv frame (ruling-i4 §1), on the face report's own grids: the model
unit (first hit of face.GROUPS lamp_opening_<s>) against the dv-corrected photo polygon lamp_opening_<s>. Per side it
reports the unit's inner end and outer end (photo u, px, and mm at the end's own px/mm) and the G-wiper gap (from the
same blend's wiper.json). The mean of R and L at each end (the symmetric part) is recorded only: it contains the
far-side registration excess and is not a target.

Offsets are signed so that + means the model unit reaches beyond the photo's at that end. The L side may differ from the
mirror of R only if, at an end, its offset differs from R's by more than the camera error (+-0.40 mm; c3 lead validation
§4). Otherwise the mirror stands and the read is recorded.

Controls (--controls), each of which must hold:
  shift06   the photo L polygon moved 0.6 mm outboard and re-read through the same masks: the inner and outer L offsets
            change by -0.6 and +0.6 (within 0.05);
  verdict   a symmetric L (the L photo ends set to the mirror of R's offsets) reads "mirror stands", and the same L
            shifted 0.6 mm changes the verdict.

usage: python3 lreg.py --blend B --wiper P/wiper/wiper.json --out D [--controls]
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import compare as C  # noqa: E402
import face as FA  # noqa: E402

CAM_ERR, SHIFT, SHIFT_TOL = 0.40, 0.60, 0.05
PHOTO_GAP = {"R": 2.51, "L": 3.26}


def sides_read(grids, names, obj, pt, cam, shift_mm=None):
    out, start = {}, 0
    for n, g in grids.items():
        m = len(g["uv"]); o, p = obj[start:start + m], pt[start:start + m]; start += m
        if not n.startswith("lamp_opening_"):
            continue
        s = n[-1]; rx = re.compile(FA.GROUPS[n])
        ids = [i for i, nm in enumerate(names) if rx.search(nm)]
        mod = np.isin(o, ids).reshape(g["shape"]); P = p.reshape(g["shape"] + (3,))
        U = g["uv"][:, 0].reshape(g["shape"])
        poly = g["poly"].copy()
        inner_sign = 1 if s == "R" else -1          # R inboard is +u in the photo, L inboard is -u
        cols = np.flatnonzero(mod.any(0))
        ui, uo = (cols.max(), cols.min()) if s == "R" else (cols.min(), cols.max())
        ends = {}
        for end, j in (("inner", ui), ("outer", uo)):
            k = np.flatnonzero(mod[:, j])[len(np.flatnonzero(mod[:, j])) // 2]
            q = P[k, j]; a = C.project(cam, np.array([q - [0, .5, 0], q + [0, .5, 0]]))[0]
            ends[end] = {"model_u": float(U[0, j]), "pt": [round(float(x), 3) for x in q], "px_per_mm": float(abs(a[1, 0] - a[0, 0]))}
        if shift_mm is not None and s == "L":         # outboard for L is +u
            poly[:, 0] += shift_mm * ends["outer"]["px_per_mm"]
        ph = FA.inside_poly(g["uv"], poly).reshape(g["shape"])
        pc = np.flatnonzero(ph.any(0))
        pi, po = (pc.max(), pc.min()) if s == "R" else (pc.min(), pc.max())
        ends["inner"]["photo_u"], ends["outer"]["photo_u"] = float(U[0, pi]), float(U[0, po])
        for end, e in ends.items():
            sg = inner_sign if end == "inner" else -inner_sign
            e["offset_mm"] = round(sg * (e["model_u"] - e["photo_u"]) / e["px_per_mm"], 4)
            e["px_per_mm"] = round(e["px_per_mm"], 3)
        out[s] = {"iou": float(FA.iou(mod, ph)), **ends}
    return out


def verdict(rd):
    asym = {e: round(rd["L"][e]["offset_mm"] - rd["R"][e]["offset_mm"], 4) for e in ("inner", "outer")}
    beats = {e: abs(v) > CAM_ERR for e, v in asym.items()}
    return asym, beats, ("L differs from the mirror beyond the camera error" if any(beats.values()) else "mirror stands")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True); p.add_argument("--wiper", required=True); p.add_argument("--out", required=True)
    p.add_argument("--controls", action="store_true")
    a = p.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    blend = Path(a.blend).resolve(); sha = hashlib.sha256(blend.read_bytes()).hexdigest()
    W = json.loads(Path(a.wiper).read_text())
    if W.get("provenance", {}).get("blend_sha256") != sha:
        C.die(f"lreg.py: {a.wiper} was not made from this blend ({sha[:12]})")
    cp = FA.REF / "cameras" / "photo-front.json"
    cam = C._cam_image(json.loads(cp.read_text()), str(cp))
    L = json.loads((FA.REF / "lines" / "photo-front.json").read_text())["lines"]
    t = json.loads((FA.REF / "face_targets.json").read_text())
    grids = {n: g for n, g in FA.build_rays(cam, L, t)[5].items() if n.startswith("lamp_opening_")}
    uv = np.vstack([g["uv"] for g in grids.values()])
    names, _, obj, pt = FA.run_worker(str(blend), out, FA.rays_for(cam, uv), tag="lreg")
    rd = sides_read(grids, names, obj, pt, cam)
    for s in ("R", "L"):
        g = W[s]["gap"]["worst"]
        rd[s]["gap"] = {"model_mm": g["gap_mm"], "photo_mm": PHOTO_GAP[s], "model_minus_photo": round(g["gap_mm"] - PHOTO_GAP[s], 4)}
    asym, beats, v = verdict(rd)
    gap_asym = round(rd["L"]["gap"]["model_minus_photo"] - rd["R"]["gap"]["model_minus_photo"], 4)
    mean = {e: round((rd["L"][e]["offset_mm"] + rd["R"][e]["offset_mm"]) / 2, 4) for e in ("inner", "outer")}
    res = {"blend": blend.name, "blend_sha256": sha, "wiper": "wiper.json of the same blend (sha checked)", "camera_error_mm": CAM_ERR,
           "read": rd, "asymmetry_L_minus_R_mm": asym, "gap_asymmetry_L_minus_R_mm": gap_asym,
           "symmetric_part_mean_R_L_mm": mean, "beats": beats, "verdict": v,
           "shape_change": "none (read only, c4 ruling-i1-dev6)"}
    ok = True
    if a.controls:
        c = {}
        r2 = sides_read(grids, names, obj, pt, cam, shift_mm=SHIFT)
        d = {e: round(rd["L"][e]["offset_mm"] - r2["L"][e]["offset_mm"], 4) for e in ("inner", "outer")}
        c["shift06"] = {"change_mm": d, "ok": abs(d["inner"] + SHIFT) <= SHIFT_TOL and abs(d["outer"] - SHIFT) <= SHIFT_TOL}
        sym = json.loads(json.dumps(rd))
        for e in ("inner", "outer"):
            sym["L"][e]["offset_mm"] = rd["R"][e]["offset_mm"]
        v0 = verdict(sym)[2]
        for e, sg in (("inner", -1), ("outer", 1)):
            sym["L"][e]["offset_mm"] += sg * SHIFT
        v1 = verdict(sym)[2]
        c["verdict"] = {"symmetric": v0, "shifted_0.6": v1, "ok": v0 == "mirror stands" and v1 != v0}
        res["controls"] = c; ok = all(x["ok"] for x in c.values())
    (out / "lreg.json").write_text(json.dumps(res, indent=1))
    for s in ("R", "L"):
        r = rd[s]
        print(f"{s}: unit IoU {r['iou']:.4f}; inner end model u {r['inner']['model_u']:.1f} photo u {r['inner']['photo_u']:.1f}"
              f" -> {r['inner']['offset_mm']:+.3f} mm ({r['inner']['px_per_mm']} px/mm); outer end model u {r['outer']['model_u']:.1f}"
              f" photo u {r['outer']['photo_u']:.1f} -> {r['outer']['offset_mm']:+.3f} mm ({r['outer']['px_per_mm']} px/mm);"
              f" gap {r['gap']['model_mm']:.3f} vs photo {r['gap']['photo_mm']} ({r['gap']['model_minus_photo']:+.3f})")
    print(f"L - R: inner {asym['inner']:+.3f} mm, outer {asym['outer']:+.3f} mm, gap {gap_asym:+.3f} mm; camera error +-{CAM_ERR}")
    print(f"symmetric part (mean of R and L, recorded): inner {mean['inner']:+.3f} mm, outer {mean['outer']:+.3f} mm")
    print("VERDICT:", v, "(read only; no shape change)")
    for k, x in res.get("controls", {}).items():
        print(f"CONTROL {k}: {'holds' if x['ok'] else 'BROKEN'} {({i: j for i, j in x.items() if i != 'ok'})}")
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
