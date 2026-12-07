"""G-regress (round 18 final ruling, D03; lead rulings L2.2-c): nothing outside the candidate's scope moved.

  python3 regress.py --before <blend> --after <blend> --out <dir> --scope nose|bonnet [--controls]

Renders exact (no anti-aliasing) model masks of both blends at the four locked photo cameras (compare.py views worker;
shadow floor and "not for print" left out) and counts XOR pixels outside the scope's image box. PASS when, in every view,
XOR outside the box <= 0.05 % of the before model's pixels (the masks are exact: identity gives 0 px).
The scope is set per item, no wider than its declared geometry:
  nose    (L2.2) the model bounding box clipped to x <= -62.717342 (the stitch);
  bonnet  (L2.3, L2.4) the nose box plus the `Bonnet skin` bounding box (union of before and after).
--controls re-renders the after blend with the boot lid assembly (the `boot • pivot` empty and its children) shifted
1 mm aft (+x) and 1 mm up (+z); each must FAIL. A 0.5 mm aft shift is recorded as the gate's sensitivity: if it fails,
the gate detects a lid-sized 0.5 mm silhouette shift, otherwise 1 mm.
Certifies that the silhouette outside the scope did not move, down to that sensitivity, in these four views. NOT surfaces
inside the silhouette, NOT the protected cues themselves (the defender checks those on the pairs), NOT improvement.
The second row of the gate (every changed mesh attributed to the item's generators) is the hash diff, kept beside it.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare as C  # noqa: E402

REF = HERE.parent / "ref"
VIEWS = ("photo-front", "photo-side", "photo-rear-left", "photo-rear-right")
STITCH_X = -62.717342
LIMIT = 0.0005


def worker(job):
    import bpy
    from mathutils import Vector
    res = {}
    if job.get("shift"):
        p = bpy.data.objects["boot • pivot"]
        p.location += Vector(job["shift"])
        bpy.context.view_layer.update()
        res["shifted"] = [p.name] + [c.name for c in p.children_recursive]
        bpy.ops.wm.save_as_mainfile(filepath=job["save"], copy=True)
    o = bpy.data.objects.get("Bonnet skin")
    if o is None:
        raise SystemExit("regress.py: no `Bonnet skin` object (fail closed)")
    w = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box])
    res["bonnet"] = [w.min(0).tolist(), w.max(0).tolist()]
    Path(job["result"]).write_text(json.dumps(res))


def blender(blend, job, wdir):
    wdir.mkdir(parents=True, exist_ok=True)
    job = dict(job, result=str(wdir / "result.json"))
    (wdir / "job.json").write_text(json.dumps(job))
    p = subprocess.run([C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--",
                        "_worker", str(wdir / "job.json")], capture_output=True, text=True)
    (wdir / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (wdir / "result.json").exists():
        sys.exit(f"regress.py: Blender worker failed (exit {p.returncode}); log {wdir / 'blender.log'}")
    return json.loads((wdir / "result.json").read_text())


def cams():
    out = []
    for v in VIEWS:
        cj = json.loads((REF / "cameras" / f"{v}.json").read_text())
        cj.pop("image", None)
        out.append({"json": cj, "name": v})
    return out


def masks(blend, wdir):
    res = C.run_worker(blend, {"cameras": cams(), "render": "views", "out": str(wdir), "mm_per_px": 0.05,
                               "exclude": C.EXCLUDE_DEFAULT, "extract": []}, wdir)
    return res, {v: C._load_mask(wdir / f"mask_{v}.png") for v in VIEWS}


def rect(cam, lo, hi):
    P = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    uv, _ = C.project(cam, P)
    return uv.min(0), uv.max(0)


def judge(before, after, boxes3d):
    rows = []
    for spec in cams():
        v, cam = spec["name"], spec["json"]
        mb, ma = before[v], after[v]
        H, W = mb.shape
        box = np.zeros_like(mb)
        for lo, hi in boxes3d:
            (u0, v0), (u1, v1) = rect(cam, lo, hi)
            box[max(0, int(np.floor(v0))):min(H, int(np.ceil(v1)) + 1), max(0, int(np.floor(u0))):min(W, int(np.ceil(u1)) + 1)] = True
        x = mb ^ ma
        n = int(mb.sum())
        rows.append({"view": v, "model_px": n, "box_share_of_model": float((mb & box).sum() / n),
                     "xor_in_box": int((x & box).sum()), "xor_out": int((x & ~box).sum()),
                     "frac_out": float((x & ~box).sum() / n)})
    return rows


def main():
    a = sys.argv[1:]
    before, after, out = (Path(a[a.index(k) + 1]) for k in ("--before", "--after", "--out"))
    scope = a[a.index("--scope") + 1] if "--scope" in a else sys.exit("regress.py: --scope nose|bonnet is required")
    if scope not in ("nose", "bonnet"):
        sys.exit(f"regress.py: unknown scope {scope!r} (nose|bonnet)")
    out.mkdir(parents=True, exist_ok=True)
    rb, mb = masks(before, out / "before")
    ra, ma = masks(after, out / "after")
    ib, ia = blender(before, {}, out / "info_before"), blender(after, {}, out / "info_after")
    lo = np.minimum(np.array(rb["bbox"][0]), np.array(ra["bbox"][0])) - 1.0
    hi = np.maximum(np.array(rb["bbox"][1]), np.array(ra["bbox"][1])) + 1.0
    nose = (lo.tolist(), [STITCH_X, hi[1], hi[2]])
    bon = (np.minimum(ib["bonnet"][0], ia["bonnet"][0]).tolist(), np.maximum(ib["bonnet"][1], ia["bonnet"][1]).tolist())
    boxes = [nose] + ([bon] if scope == "bonnet" else [])
    rows = judge(mb, ma, boxes)
    ok = all(r["frac_out"] <= LIMIT for r in rows)
    md = [f"# G-regress: {before} -> {after}", "",
          f"Scope `{scope}` (world mm): nose x <= {STITCH_X}"
          + (f"; bonnet skin {np.round(bon[0], 2).tolist()} .. {np.round(bon[1], 2).tolist()}" if scope == "bonnet" else ""), "",
          "| view | model px | scope box share | XOR in box | XOR outside | outside / model | limit | result |",
          "|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['view']} | {r['model_px']} | {r['box_share_of_model']:.1%} | {r['xor_in_box']} | {r['xor_out']} | "
           f"{r['frac_out']:.4%} | <= {LIMIT:.2%} | {'PASS' if r['frac_out'] <= LIMIT else 'FAIL'} |" for r in rows]
    rep = {"before": str(before), "after": str(after), "scope": scope, "limit": LIMIT, "boxes": boxes, "rows": rows}
    cok = True
    if "--controls" in a:
        md += ["", "## Controls (1 mm: must FAIL; 0.5 mm: sensitivity record)", ""]
        rep["controls"] = {}
        for tag, sh, need in (("lid_aft_1mm", [1.0, 0, 0], True), ("lid_up_1mm", [0, 0, 1.0], True),
                              ("lid_aft_0.5mm", [0.5, 0, 0], False)):
            cb = out / f"control_{tag}.blend"
            info = blender(after, {"shift": sh, "save": str(cb)}, out / f"info_{tag}")
            _, mc = masks(cb, out / f"control_{tag}")
            cr = judge(mb, mc, boxes)
            worst = max(cr, key=lambda r: r["frac_out"])
            failed = any(r["frac_out"] > LIMIT for r in cr)
            if need:
                cok &= failed
                verdict = "FAIL as required" if failed else "PASSED (control broken)"
            else:
                verdict = "FAIL" if failed else "PASS"
            md.append(f"- boot lid assembly ({len(info['shifted'])} objects) shifted {sh}: "
                      + ", ".join(f"{r['view']} {r['frac_out']:.4%}" for r in cr)
                      + f"; worst {worst['frac_out']:.4%} ({worst['view']}) -> {verdict}")
            rep["controls"][tag] = {"rows": cr, "failed": failed, "required": need}
            cb.unlink(missing_ok=True)
        sens = "0.5 mm" if rep["controls"]["lid_aft_0.5mm"]["failed"] else "1 mm"
        rep["sensitivity"] = sens
        md += ["", f"Sensitivity: G-regress detects a lid-sized {sens} silhouette shift."]
    md += ["", f"RESULT: {'PASS' if ok else 'FAIL'}" + ("" if cok else " (CONTROLS BROKEN)")]
    (out / "report.md").write_text("\n".join(md) + "\n")
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    print("\n".join(md))
    sys.exit(0 if ok and cok else 1)


if __name__ == "__main__":
    if "_worker" in sys.argv:
        worker(json.loads(Path(sys.argv[sys.argv.index("_worker") + 1]).read_text()))
    else:
        main()
