#!/usr/bin/env python3
"""Negative control for compare.py: it must fail the legacy bonnet-edge curve and pass a straight, level edge.

Usage: python3 compare_selftest.py [--out DIR] [--blend Antares/Antares.blend]
  Reference: bonnet_front_edge = straight, level segment x = -73.2, z = 21.76, y = -22..+22 (straight: true), and its
  projection through a synthetic high front-3/4 PERSP camera as the traced line (grey background image).
  A  legacy blend: extract + curves + views must FAIL on bonnet_front_edge (z ~2.2 mm, x ~6.5 mm, straightness).
  B  reference curves against themselves: curves must PASS with deviations ~0.
  C  a synthetic blend whose bonnet box has a straight, level front edge at the reference position:
     extract + curves (+ straightness) + views must PASS (the extractor does not invent curvature).
  D  half of the edge traced: views symmetric (default) must FAIL it on C, --mode one-sided must PASS it on C and FAIL it
     on A; renamed with "coverage": "partial" and mapped by --line-map it passes, and an excluded line shows its reason.
  E  model excess: the side outline of the C box traced through a side ORTHO camera (top, rear and bottom edges up to the
     nose corners, "coverage": "partial", "bounds": the nose direction). On a copy of C grown 1 mm at the nose the
     one-sided outline score must PASS (the trace still lies on the model) while the EXCESS check FAILS at ~1 mm at the
     nose; on C itself both pass.
Prints SELFTEST: PASS (exit 0) only if A fails and B, C, D and E behave as stated, else SELFTEST: FAIL with details (exit 1).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import compare  # noqa: E402

EDGE_X, EDGE_Z, EDGE_Y = -73.2, 21.76, 22.0


def build_synthetic_blend(path, x_front=EDGE_X):
    """Runs inside Blender: a subdivided box named like a bonnet, front edge at x = x_front (-73.2), top z = 21.76."""
    import bmesh
    import bpy
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    me = bpy.data.meshes.new("selftest bonnet")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:  # x -73.2..-45, y -30..30, z 12..21.76
        v.co.x = x_front if v.co.x < 0 else -45.0
        v.co.y = -30.0 if v.co.y < 0 else 30.0
        v.co.z = 12.0 if v.co.z < 0 else 21.76
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Bonnet selftest skin", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.wm.save_as_mainfile(filepath=path)


def run(args, log):
    p = subprocess.run([sys.executable, str(HERE.parent / "compare.py")] + [str(a) for a in args],
                       capture_output=True, text=True)
    log.append(f"$ compare.py {' '.join(str(a) for a in args)}\n{p.stdout.strip()}\n{p.stderr.strip()[-1500:]}")
    if p.returncode == 2 or "Traceback" in p.stderr:
        raise SystemExit(f"tool error in compare.py {args[0]}:\n{p.stderr[-3000:]}")
    return p.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(Path.home() / ".cache" / "antares-compare-selftest"))
    ap.add_argument("--blend", default=str(HERE.parents[2] / "Antares.blend"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    log, problems = [], []

    ys = [round(-EDGE_Y + i, 3) for i in range(int(2 * EDGE_Y) + 1)]
    edge = [[EDGE_X, y, EDGE_Z] for y in ys]
    src = {"x": "selftest", "y": "selftest", "z": "selftest", "check": "selftest"}
    curves = {"bonnet_front_edge": {"pts": edge, "closed": False, "straight": True, "source": src}}
    (out / "curves.json").write_text(json.dumps(curves, indent=1))

    from PIL import Image
    W, H = 2400, 1600
    grey = out / "grey_front34.png"
    Image.new("RGB", (W, H), (128, 128, 128)).save(grey)
    cam = compare.look_at_camera("selftest_front34", (-40.0, 0.0, 18.0), 215.0, 25.0, 380.0, lens=70.0, W=W, H=H,
                                 image=str(grey), status="LOCKED")
    cam["fit"].update({"points_used": ["selftest"], "holdout": [{"name": "selftest", "err_px": 1.0, "err_mm": 0.0}],
                       "reason": "synthetic camera"})
    camp = out / "cam_selftest_front34.json"
    camp.write_text(json.dumps(cam, indent=1))
    uv, depth = compare.project(cam, edge)
    if not ((uv[:, 0] > 0) & (uv[:, 0] < W) & (uv[:, 1] > 0) & (uv[:, 1] < H) & (depth > 0)).all():
        problems.append("synthetic camera does not see the whole reference edge")
    traced = {"view": "selftest_front34", "image": str(grey), "camera": str(camp),
              "lines": {"bonnet_front_edge": {"pts": uv.round(3).tolist(), "closed": False, "straight": True,
                                              "confidence": "high", "note": "projection of the selftest edge"}}}
    tracedp = out / "lines_selftest_front34.json"
    tracedp.write_text(json.dumps(traced, indent=1))

    def rep(d):
        return json.loads((out / d / "report.json").read_text())

    # Case A: the legacy model must fail
    A = out / "A"
    run(["extract", "--blend", a.blend, "--out", A / "model_lines.json", "--names", "bonnet_front_edge"], log)
    rc_ac = run(["curves", "--model", A / "model_lines.json", "--ref", out / "curves.json", "--out", A / "curves"], log)
    rc_av = run(["views", "--blend", a.blend, "--cameras", camp, "front", "--lines", tracedp, "--model-lines",
                 A / "model_lines.json", "--ref", out / "curves.json", "--out", A / "views"], log)
    ac = rep("A/curves")["lines"].get("bonnet_front_edge", {})
    comps = (ac.get("profile") or {}).get("components", {})
    dz, dx = comps.get("z", {}).get("max_abs", 0), comps.get("x", {}).get("max_abs", 0)
    sdev = (ac.get("straightness") or {}).get("model_max_dev", 0)
    av = rep("A/views")["cameras"].get("selftest_front34", {})
    avl = av.get("lines", {}).get("bonnet_front_edge", {})
    avs = av.get("straightness", {}).get("bonnet_front_edge", {})
    a_res = (f"A legacy: curves rc={rc_ac} pass={ac.get('pass')} z dev {dz:.2f} mm, x dev {dx:.2f} mm, model straightness "
             f"{sdev:.2f} mm; views rc={rc_av} line max {avl.get('max', 0):.1f} px ({avl.get('max_mm', 0):.2f} mm), "
             f"straightness model {avs.get('model_dev_px') or 0:.1f} px vs photo {avs.get('photo_dev_px') or 0:.2f} px "
             f"pass={avs.get('pass')}")
    if rc_ac != 1 or ac.get("pass") is not False:
        problems.append("A: curves did not fail the legacy edge")
    if not (1.5 < dz < 3.0):
        problems.append(f"A: z deviation {dz:.2f} mm, expected ~2.2")
    if not (5.0 < dx < 8.0):
        problems.append(f"A: x deviation {dx:.2f} mm, expected ~6.5")
    if not sdev > 0.1:
        problems.append("A: straightness of the legacy edge did not fail")
    if rc_av != 1 or avl.get("pass") is not False or avs.get("pass") is not False:
        problems.append("A: views did not fail the legacy edge (line and straightness)")

    # Case B: reference against itself must pass
    rc_b = run(["curves", "--model", out / "curves.json", "--ref", out / "curves.json", "--out", out / "B" / "curves"], log)
    bl = rep("B/curves")["lines"].get("bonnet_front_edge", {})
    b_res = f"B self: curves rc={rc_b} max {bl.get('max', -1):.2e} mm, straightness {bl.get('straightness', {}).get('model_max_dev', -1):.2e} mm"
    if rc_b != 0 or bl.get("max", 1) > 1e-6:
        problems.append("B: reference against itself did not pass with ~0 deviation")

    # Case C: synthetic straight, level edge must pass extract + curves + views
    C = out / "C"; C.mkdir(exist_ok=True)
    blend = C / "synthetic.blend"
    p = subprocess.run([compare.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(HERE), "--",
                        "_build", str(blend)], capture_output=True, text=True)
    if p.returncode != 0 or not blend.exists():
        raise SystemExit("could not build the synthetic blend:\n" + p.stderr[-2000:])
    run(["extract", "--blend", blend, "--out", C / "model_lines.json", "--names", "bonnet_front_edge"], log)
    rc_cc = run(["curves", "--model", C / "model_lines.json", "--ref", out / "curves.json", "--out", C / "curves"], log)
    rc_cv = run(["views", "--blend", blend, "--cameras", camp, "--lines", tracedp, "--model-lines", C / "model_lines.json",
                 "--ref", out / "curves.json", "--out", C / "views"], log)
    cl = rep("C/curves")["lines"].get("bonnet_front_edge", {})
    cv = rep("C/views")["cameras"].get("selftest_front34", {})
    c_res = (f"C synthetic straight edge: curves rc={rc_cc} max {cl.get('max', -1):.4f} mm, straightness "
             f"{cl.get('straightness', {}).get('model_max_dev', -1):.4f} mm; views rc={rc_cv} line max "
             f"{cv.get('lines', {}).get('bonnet_front_edge', {}).get('max', -1):.2f} px, straightness model "
             f"{cv.get('straightness', {}).get('bonnet_front_edge', {}).get('model_dev_px') or -1:.2f} px")
    if rc_cc != 0 or not cl.get("pass"):
        problems.append("C: curves did not pass the synthetic straight edge")
    if rc_cv != 0 or not cv.get("pass"):
        problems.append("C: views did not pass the synthetic straight edge")

    # Case D: partial traces and the line map. Half of the edge (y -22..0) traced: symmetric must FAIL it on the synthetic
    # edge (the untraced half counts as error), one-sided must PASS it there and still FAIL the legacy edge; a renamed
    # partial trace mapped onto the model edge passes and an excluded line is reported with its reason.
    D = out / "D"; D.mkdir(exist_ok=True)
    half = [p for p, y in zip(uv.round(3).tolist(), ys) if y <= 0]
    half_tr = dict(traced, lines={"bonnet_front_edge": {"pts": half, "closed": False, "straight": True,
                                                         "confidence": "high", "note": "left half only"}})
    halfp = D / "lines_half.json"; halfp.write_text(json.dumps(half_tr, indent=1))
    why_ex = "selftest: reflection on the bonnet, not a body line"
    map_tr = dict(traced, lines={"bonnet_half": {"pts": half, "closed": False, "coverage": "partial", "confidence": "high"},
                                 "glare": {"pts": [[100.0, 100.0], [300.0, 120.0]], "closed": False, "confidence": "low"}})
    mapp, lmp = D / "lines_mapped.json", D / "line_map.json"
    mapp.write_text(json.dumps(map_tr, indent=1))
    lmp.write_text(json.dumps({"lines": {
        "bonnet_half": {"model": "bonnet_front_edge", "reason": "selftest: same edge under another name"},
        "glare": {"exclude": why_ex}}}, indent=1))
    common = ["--cameras", camp, "--ref", out / "curves.json"]
    rc_d1 = run(["views", "--blend", blend, *common, "--lines", halfp, "--model-lines", C / "model_lines.json",
                 "--mode", "one-sided", "--out", D / "one_sided"], log)
    rc_d2 = run(["views", "--blend", blend, *common, "--lines", halfp, "--model-lines", C / "model_lines.json",
                 "--out", D / "symmetric"], log)
    rc_d3 = run(["views", "--blend", a.blend, *common, "--lines", halfp, "--model-lines", A / "model_lines.json",
                 "--mode", "one-sided", "--out", D / "legacy_one_sided"], log)
    rc_d4 = run(["views", "--blend", blend, *common, "--lines", mapp, "--model-lines", C / "model_lines.json",
                 "--line-map", lmp, "--out", D / "mapped"], log)

    def dline(d, n):
        return rep(f"D/{d}")["cameras"].get("selftest_front34", {}).get("lines", {}).get(n, {})
    d1, d2, d3 = dline("one_sided", "bonnet_front_edge"), dline("symmetric", "bonnet_front_edge"), \
        dline("legacy_one_sided", "bonnet_front_edge")
    d4, d4x = dline("mapped", "bonnet_half"), dline("mapped", "glare")
    md4 = (D / "mapped" / "report.md").read_text()
    d_res = (f"D partial trace: one-sided rc={rc_d1} max {d1.get('max', -1):.2f} px; symmetric rc={rc_d2} max "
             f"{d2.get('max', -1):.1f} px; legacy one-sided rc={rc_d3} max {d3.get('max_mm', -1):.2f} mm; mapped+coverage "
             f"rc={rc_d4} mode {d4.get('mode')} max {d4.get('max', -1):.2f} px, excluded line reported={why_ex in md4}")
    if rc_d1 != 0 or d1.get("mode") != "one-sided" or not d1.get("pass"):
        problems.append("D: one-sided did not pass the half trace of the synthetic straight edge")
    if rc_d2 != 1 or d2.get("pass") is not False:
        problems.append("D: symmetric (default) did not fail the half trace")
    if rc_d3 != 1 or d3.get("pass") is not False:
        problems.append("D: one-sided did not fail the legacy edge")
    if rc_d4 != 0 or d4.get("mode") != "one-sided" or not d4.get("pass") or d4.get("model") != "bonnet_front_edge":
        problems.append("D: the mapped partial trace (coverage key + line map) did not pass")
    if not d4x.get("excluded") or why_ex not in md4 or "EXCLUDED" not in md4:
        problems.append("D: the excluded line and its reason are not in report.md")

    # Case E: model excess beyond a traced outline (the part a one-sided score cannot see)
    E = out / "E"; E.mkdir(exist_ok=True)
    grown = E / "grown_1mm.blend"
    p = subprocess.run([compare.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(HERE), "--",
                        "_build", str(grown), str(EDGE_X - 1.0)], capture_output=True, text=True)
    if p.returncode != 0 or not grown.exists():
        raise SystemExit("could not build the grown synthetic blend:\n" + p.stderr[-2000:])
    import numpy as np
    WE, HE, mmpp = 1000, 500, 0.05
    side = compare.camera_dict("selftest_side", WE, HE, "ORTHO", (-59.0, -1000.0, 17.0),
                               compare.look_rotation((0, -1, 0), (0, 0, 1)), ortho_scale=WE * mmpp, image=None,
                               status="LOCKED")
    sidep = E / "cam_selftest_side.json"; sidep.write_text(json.dumps(side, indent=1))
    corners = [[EDGE_X, -30.0, EDGE_Z], [-45.0, -30.0, EDGE_Z], [-45.0, -30.0, 12.0], [EDGE_X, -30.0, 12.0]]
    outl = compare.densify(np.asarray(corners), 0.5)
    ouv = compare.project(side, outl)[0]
    nose = "u_min" if ouv[0, 0] < ouv[1, 0] else "u_max"
    etr = {"view": "selftest_side", "camera": str(sidep), "lines": {"outline": {
        "pts": ouv.round(3).tolist(), "closed": False, "coverage": "partial", "bounds": [nose],
        "note": "top, rear and bottom edges up to the nose corners; the nose is the traced extreme"}}}
    etp = E / "lines_outline.json"; etp.write_text(json.dumps(etr, indent=1))
    ecommon = ["--cameras", sidep, "--lines", etp, "--model-lines", C / "model_lines.json"]
    rc_e1 = run(["views", "--blend", grown, *ecommon, "--out", E / "grown"], log)
    rc_e2 = run(["views", "--blend", blend, *ecommon, "--out", E / "same"], log)

    def ecam(d):
        return rep(f"E/{d}")["cameras"].get("selftest_side", {})
    e1, e2 = ecam("grown"), ecam("same")
    e1l, e1x = e1.get("lines", {}).get("outline", {}), (e1.get("excess") or {}).get("outline", {})
    e2l, e2x = e2.get("lines", {}).get("outline", {}), (e2.get("excess") or {}).get("outline", {})
    e1md = (E / "grown" / "report.md").read_text()
    e_res = (f"E excess: grown 1 mm rc={rc_e1} one-sided outline max {e1l.get('max_mm', -1):.3f} mm pass={e1l.get('pass')}, "
             f"EXCESS max {e1x.get('max_mm', -1):.3f} mm ({nose} {e1x.get('max_mm_by_kind', {}).get(nose, -1):.3f}) "
             f"pass={e1x.get('pass')}; same box rc={rc_e2} outline pass={e2l.get('pass')}, EXCESS max "
             f"{e2x.get('max_mm', -1):.3f} mm pass={e2x.get('pass')}")
    if not e1l.get("pass"):
        problems.append("E: the one-sided outline score did not pass on the grown box (the case needs it to)")
    if rc_e1 != 1 or e1x.get("pass") is not False or not (0.8 < e1x.get("max_mm", 0) < 1.2) \
            or "outline EXCESS" not in e1md:
        problems.append("E: the 1 mm excess at the nose was not failed (~1 mm) and reported")
    if rc_e2 != 0 or not e2l.get("pass") or not e2x.get("pass"):
        problems.append("E: the unchanged box did not pass outline and excess")

    # Case F: drop boxes are symmetric: the grown nose inside a box is NOT JUDGED, the same nose with the box elsewhere fails
    nu = float(ouv[:, 0].min() if nose == "u_min" else ouv[:, 0].max())
    fu = float(ouv[:, 0].max() if nose == "u_min" else ouv[:, 0].min())

    def fmap(u0, tag):
        mp = E / f"line_map_{tag}.json"
        mp.write_text(json.dumps({"lines": {"outline": {"model": "silhouette", "coverage": "partial", "reason": "selftest",
                                                        "drop": [{"u": [u0 - 60.0, u0 + 60.0], "reason": f"selftest {tag}"}]}}}))
        return mp
    rc_f1 = run(["views", "--blend", grown, *ecommon, "--line-map", fmap(nu, "nose"), "--out", E / "drop_nose"], log)
    rc_f2 = run(["views", "--blend", grown, *ecommon, "--line-map", fmap(fu, "tail"), "--out", E / "drop_tail"], log)
    f1x = (ecam("drop_nose").get("excess") or {}).get("outline", {})
    f2x = (ecam("drop_tail").get("excess") or {}).get("outline", {})
    f1md = (E / "drop_nose" / "report.md").read_text()
    f_res = (f"F symmetric drop: grown nose inside the box rc={rc_f1} EXCESS max {f1x.get('max_mm', -1):.3f} mm "
             f"pass={f1x.get('pass')}; box at the tail rc={rc_f2} EXCESS max {f2x.get('max_mm', -1):.3f} mm pass={f2x.get('pass')}")
    if rc_f1 != 0 or not f1x.get("pass") or "NOT JUDGED" not in f1md:
        problems.append("F: model excess inside a drop box was judged (the drop is not symmetric) or not reported NOT JUDGED")
    if rc_f2 != 1 or f2x.get("pass") is not False:
        problems.append("F: the same excess outside the drop box did not fail")

    (out / "selftest.log").write_text("\n\n".join(log))
    print(a_res); print(b_res); print(c_res); print(d_res); print(e_res); print(f_res)
    print(f"outputs: {out}")
    if problems:
        print("SELFTEST: FAIL"); [print("  - " + x) for x in problems]
        return 1
    print("SELFTEST: PASS (legacy bonnet edge fails, straight level edge and self-comparison pass; partial traces and "
          "the line map judged correctly; model excess beyond a traced outline fails; drop boxes are symmetric)")
    return 0


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:][:1] == ["_build"]:
        extra = sys.argv[sys.argv.index("--") + 3:]
        build_synthetic_blend(sys.argv[sys.argv.index("--") + 2], *(float(x) for x in extra[:1]))
    else:
        sys.exit(main())
