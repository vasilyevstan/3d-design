"""C31 FINAL-J J-9(e) gate Z9-VIEWS: the cover, profile, plan, front and rear-3/4 are rendered at 1:160 from the sealed meshes.

usage: c31z9gate.py VIEWS_DIR KIT_RUN [--installed DIR] [--json OUT.json] [--case RUN]
  VIEWS_DIR holds c31-z9-views.json + the PNGs written by c31z9views.py; KIT_RUN is the sealed kit run (KIT_RUN/stl/*.stl).
PASS needs:
  V1 every view PNG (and silhouette PNG) re-hashes to the SHA recorded at render time; with --installed, the installed copies
     (views/c31-z9-*.png) equal them byte for byte;
  V2 the recorded input STL set and every SHA equal the sealed kit's STLs (same names, same bytes): "from the sealed meshes";
  V3 1:160: each orthographic silhouette extent equals the kit's mesh extent on that axis within 1.5 px of that view's mm/px
     (profile x / z, plan x / y, front y / z), and the kit span equals the G2 1:160 span 372.750 +- 0.15 (c30 G2 tolerance).
Controls (must FAIL): (a) the C30 1:200 kit rendered by the same script (VIEWS_DIR/ctl_c30) judged against KIT_RUN;
(b) the views JSON with one input STL SHA altered; (c) the stale C30 views/profile.png put in place of c31-z9-profile.png.
"""
import copy
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh

TOL_PX = 1.5
SPAN_160, SPAN_TOL = 372.750, 0.15
AX = {"profile": ("x", "z"), "plan": ("x", "y"), "front": ("y", "z")}
# C31b: views/profile.png left the repo with C31 (13f1da3); the same C29/C30 bytes (git 13f1da3^:Boeing747/views/profile.png,
# sha256 65bea568) are read from the C30 run9 git export under C30_SCRATCH (c31paths) and pinned by SHA.
STALE_C30_SHA = "65bea568bb98ec078ec482f7c57ea6876a116eccaad8659401ab5501daaa5e60"
STALE_C30 = Path(__file__).resolve().parents[1] / "views" / "profile.png"
if not STALE_C30.exists():
    from c31paths import c30 as _c30
    STALE_C30 = _c30("build", "run9_git", "Boeing747", "views", "profile.png")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def kit_info(run):
    stl = Path(run) / "stl"
    shas, lo, hi = {}, np.full(3, 1e9), np.full(3, -1e9)
    for p in sorted(stl.glob("*.stl")):
        shas[p.name] = sha(p)
        if p.name.startswith("Stand"):
            continue
        b = trimesh.load(p).bounds
        lo, hi = np.minimum(lo, b[0]), np.maximum(hi, b[1])
    ext = dict(zip("xyz", (hi - lo).tolist()))
    return shas, ext


def judge(vdir, rec, kshas, kext, installed=None, tag="c31-z9"):
    lines, fails = [], []
    for name, v in rec["views"].items():
        for fn, s in [(v["file"], v["sha256"])] + ([(f"{tag}-{name}-sil.png", v["silhouette"]["sha256"])] if "silhouette" in v else []):
            p = Path(vdir) / fn
            got = sha(p) if p.exists() else None
            if got != s:
                fails.append(f"V1 {fn} re-hash {str(got)[:12]} != recorded {s[:12]}")
        if installed and name in rec["views"]:
            ip = Path(installed) / v["file"]
            if not ip.exists() or sha(ip) != v["sha256"]:
                fails.append(f"V1 installed {ip.name} differs from the rendered bytes")
    lines.append(f"V1 {len(rec['views'])} views re-hashed" + (f"; installed copies in {installed} compared" if installed else ""))
    ins = rec["inputs_stl_sha256"]
    miss = sorted(set(kshas) - set(ins))
    extra = sorted(set(ins) - set(kshas))
    diff = sorted(n for n in set(ins) & set(kshas) if ins[n] != kshas[n])
    lines.append(f"V2 input STLs {len(ins)} vs sealed kit {len(kshas)}: missing {len(miss)}, extra {len(extra)}, SHA differs {len(diff)}")
    if miss or extra or diff:
        fails.append(f"V2 views not from the sealed meshes (missing {miss[:2]}, extra {extra[:2]}, differs {diff[:2]})")
    for name, (a1, a2) in AX.items():
        if name not in rec["views"]:
            fails.append(f"V3 {name} view missing")
            continue
        v = rec["views"][name]
        mmpx = v["camera"]["mm_per_px"]
        for meas, ax in ((v["silhouette"]["w_mm"], a1), (v["silhouette"]["h_mm"], a2)):
            d = meas - kext[ax]
            ok = abs(d) <= TOL_PX * mmpx
            lines.append(f"V3 {name} {ax}: silhouette {meas:.3f} vs kit {kext[ax]:.3f} -> {d:+.3f} mm ({d / mmpx:+.2f} px, "
                         f"tol {TOL_PX} px = {TOL_PX * mmpx:.3f}) {'ok' if ok else 'OUT'}")
            if not ok:
                fails.append(f"V3 {name} {ax} {d:+.3f} mm")
    ds = kext["y"] - SPAN_160
    lines.append(f"V3 kit span {kext['y']:.3f} vs 1:160 {SPAN_160} +- {SPAN_TOL} -> {ds:+.3f} {'ok' if abs(ds) <= SPAN_TOL else 'OUT'}")
    if abs(ds) > SPAN_TOL:
        fails.append(f"V3 span {ds:+.3f}")
    return not fails, lines, fails


# ---------------------------------------------------------------------------------------------------- FINAL-N N-10 G-COVER
MAINS = ("Gear_L_Wing", "Gear_R_Wing", "Gear_L_Body", "Gear_R_Body")
COVER_PITCH = {"wing": 68.0, "body": 25.0}   # climb + 15 (C31b: body stop 10.0 -> 25.0; C31 7.0 -> 22.0)
PITCH_TOL, RIGID_PITCH, RIGID_TOL = 0.5, 15.0, 0.01
MARGIN_MIN, DROP_MIN = 12.0, 2.5


def units_code():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import c31geo
    out = {}
    for u in MAINS:
        i = c31geo.unit_info(u)
        out[u] = dict(X=float(i["X"]), Y=float(i["Y"]), Z0=float(i["Z0"]), fam=i["fam"], climb=float(i["climb"]))
    return out


def kit_verts(krun):
    return {p.stem: np.asarray(trimesh.load(p, process=False).vertices, float) for p in sorted((Path(krun) / "stl").glob("*.stl"))}


def truck_objs(V):
    out = {}
    for u in MAINS:
        mem = [n for n in V if n.startswith(u + "_")]
        white = [n for n in mem if n.endswith("_Porcelain")]
        leg = max(white, key=lambda n: V[n][:, 2].max())
        out.update({n: u for n in mem if n != leg})
    return out


def _ry(deg):
    t = np.radians(deg)
    M = np.eye(4)
    M[0, 0], M[0, 2], M[2, 0], M[2, 2] = np.cos(t), np.sin(t), -np.sin(t), np.cos(t)
    return M


def _tr(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def compose(T, U, trucks, names, theta):
    """theta {fam: deg}: TAKEOFF @ T(p) @ R_y(theta) @ T(-p) for truck objects, TAKEOFF for every other object"""
    out = {}
    for n in names:
        if n in trucks:
            d = U[trucks[n]]
            p = np.array([d["X"], d["Y"], d["Z0"]])
            out[n] = T @ _tr(p) @ _ry(theta[d["fam"]]) @ _tr(-p)
        else:
            out[n] = T.copy()
    return out


def pitch(M):
    return float(np.degrees(np.arctan2(-M[2, 0], M[0, 0])))


def cam_old(rec_old):
    c = rec_old["views"]["cover"]["camera"]
    back = np.asarray(c["back"], float)
    back /= np.linalg.norm(back)
    right = np.cross([0, 0, 1.0], back)
    right /= np.linalg.norm(right)
    up = np.cross(back, right)
    return dict(location=(np.asarray(c["target"]) + back * c["distance"]).tolist(), right=right.tolist(), up=up.tolist(),
                back=back.tolist(), lens=c["lens"], sensor_width=36.0)


def margins(V, Ms, cam, res):
    loc, R_, U_, B_ = (np.asarray(cam[k], float) for k in ("location", "right", "up", "back"))
    f = cam["lens"] / cam["sensor_width"] * res[0]
    lo, hi = np.full(2, 1e18), np.full(2, -1e18)
    for n, P in V.items():
        M = Ms[n]
        W = P @ M[:3, :3].T + M[:3, 3]
        d = W - loc
        zc = -(d @ B_)
        q = np.column_stack([res[0] / 2 + f * (d @ R_) / zc, res[1] / 2 - f * (d @ U_) / zc])
        lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
    return dict(left=float(lo[0]), right=float(res[0] - hi[0]), top=float(lo[1]), bottom=float(res[1] - hi[1]))


def border_px(png):
    from PIL import Image
    A = np.asarray(Image.open(png).convert("RGB")).astype(int)
    vals, cnt = np.unique(A.reshape(-1, 3), axis=0, return_counts=True)
    bg = vals[cnt.argmax()]
    nb = np.abs(A - bg).max(axis=2) > 2
    return dict(bg=bg.tolist(), row0=int(nb[0].sum()), row_last=int(nb[-1].sum()), col0=int(nb[:, 0].sum()),
                col_last=int(nb[:, -1].sum()), size=[A.shape[1], A.shape[0]])


def cover_judge(V, trucks, U, T, Ms, cam, res, png, rec_sha=None, png_sha_expect=None):
    lines, fails = [], []
    # (a) pitches
    bad = []
    pw = {}
    for n, M in Ms.items():
        p_ = pitch(M)
        if n in trucks:
            want, tol = COVER_PITCH[U[trucks[n]]["fam"]], PITCH_TOL
        else:
            want, tol = RIGID_PITCH, RIGID_TOL
        pw[n] = round(p_, 3)
        if abs(p_ - want) > tol:
            bad.append((n, round(p_, 3), want))
    tp = {n: pw[n] for n in sorted(trucks)}
    others = [pw[n] for n in pw if n not in trucks]
    lines.append(f"G-COVER (a) truck world pitch {tp} (wing {COVER_PITCH['wing']} / body {COVER_PITCH['body']} +- 0.5); {len(others)} other objects "
                 f"{min(others):.3f}..{max(others):.3f} (15.00 +- 0.01): {'ok' if not bad else 'OUT ' + str(bad[:3])}")
    if bad:
        fails.append(f"(a) pitch {bad[:3]}")
    # (b) margins + border pixels
    mg = margins(V, Ms, cam, res)
    bp = border_px(png) if png else None
    okb = min(mg.values()) >= MARGIN_MIN and (bp is None or (bp["row0"] == bp["row_last"] == bp["col0"] == bp["col_last"] == 0))
    lines.append(f"G-COVER (b) projected-vertex margins px {({k: round(v, 2) for k, v in mg.items()})} (>= {MARGIN_MIN}); border "
                 f"non-background px {bp and {k: bp[k] for k in ('row0', 'row_last', 'col0', 'col_last')}} (== 0): "
                 f"{'ok' if okb else 'OUT'}")
    if not okb:
        fails.append(f"(b) margin {round(min(mg.values()), 2)} / border {bp and [bp[k] for k in ('row0', 'row_last', 'col0', 'col_last')]}")
    # (c) lowest wing tyre vs the rigid pose
    tyres = [n for n in trucks if U[trucks[n]]["fam"] == "wing" and n.endswith("_Blue black")]
    def zmin(MM):
        return min(float((V[n] @ MM[n][:3, :3].T + MM[n][:3, 3])[:, 2].min()) for n in tyres)
    rigid = {n: T for n in tyres}
    z_r, z_t = zmin(rigid), zmin(Ms)
    drop = z_r - z_t
    lines.append(f"G-COVER (c) lowest wing tyre {sorted(tyres)}: rigid {z_r:.3f} -> posed {z_t:.3f}, drop {drop:.3f} (>= {DROP_MIN}): "
                 f"{'ok' if drop >= DROP_MIN else 'OUT'}")
    if drop < DROP_MIN:
        fails.append(f"(c) drop {drop:.3f}")
    # (d) cover SHA recorded
    if rec_sha is not None:
        got = sha(png) if png and Path(png).exists() else None
        okd = got == rec_sha and (png_sha_expect is None or png_sha_expect == rec_sha)
        lines.append(f"G-COVER (d) cover PNG {str(got)[:12]} == Z9 JSON {rec_sha[:12]}"
                     + (f" == installed {png_sha_expect[:12]}" if png_sha_expect else "") + f": {'ok' if okd else 'OUT'}")
        if not okd:
            fails.append("(d) cover SHA")
    return not fails, lines, fails, dict(pitch=tp, margins=mg, border=bp, wing_tyre_z=[z_r, z_t], drop=drop)


def g_cover(vdir, rec, krun, installed, old_views):
    """returns (ok, lines, fails, controls {name: (ok, fails)}, detail)"""
    c = rec["views"]["cover"]
    cam = c["camera"]
    res = c["resolution"]
    V = kit_verts(krun)
    lines, fails = [], []
    if "matrix_world" not in cam:
        return False, ["G-COVER cover record has no N-10 pose (rigid cover)"], ["no N-10 pose"], {}, {}
    U = units_code()
    trucks = truck_objs(V)
    T = np.asarray(cam["takeoff"], float)
    for u in MAINS:
        for k in ("X", "Y", "Z0", "climb"):
            if abs(cam["units"][u][k] - U[u][k]) > 1e-6:
                fails.append(f"recorded pivot {u} {k} {cam['units'][u][k]} != c31geo.unit_info {U[u][k]}")
    if cam["trucks"] != trucks:
        fails.append(f"recorded truck objects {sorted(cam['trucks'])} != {sorted(trucks)}")
    if abs(pitch(T) - RIGID_PITCH) > RIGID_TOL:
        fails.append(f"TAKEOFF pitch {pitch(T):.4f}")
    Ms = {n: np.asarray(m, float) for n, m in cam["matrix_world"].items()}
    ruled = compose(T, U, trucks, V, {"wing": U["Gear_L_Wing"]["climb"], "body": U["Gear_L_Body"]["climb"]})
    dm = max(float(np.abs(Ms[n] - ruled[n]).max()) for n in V)
    lines.append(f"G-COVER recorded pose vs the ruled composition TAKEOFF @ T(p) @ R_y(theta) @ T(-p) (c31geo.unit_info pivots, "
                 f"theta {U['Gear_L_Wing']['climb']:g} / {U['Gear_L_Body']['climb']:g}): max |dM| {dm:.2e}; trucks {len(trucks)}")
    if dm > 1e-4 or set(Ms) != set(V):
        fails.append(f"recorded pose != ruled composition ({dm:.2e})")
    png = Path(vdir) / c["file"]
    inst = Path(installed) / c["file"] if installed else None
    ok_, l_, f_, det = cover_judge(V, trucks, U, T, Ms, cam, res, png, c["sha256"], sha(inst) if inst and inst.exists() else None)
    lines += l_
    fails += f_
    ctl = {}
    th = lambda w, b: {"wing": w, "body": b}
    for name, Mc, camc, pngc in (
            ("CV-c1 the rigid pose (all trucks 15.0)", compose(T, U, trucks, V, th(0.0, 0.0)), cam, png),
            ("CV-c2 wing / body angles swapped (25 / 68)", compose(T, U, trucks, V, th(10.0, 53.0)), cam, png),
            ("CV-c3s the cover camera zoomed x1.6 (base cropped; D-C31b-CTL-F for the deleted run78z9 camera)", Ms,
             dict(cam, lens=cam["lens"] * 1.6), png),
            ("CV-c4 theta sign reversed (front wheels down, wing -38)", compose(T, U, trucks, V, th(-53.0, -10.0)), cam, png)):
        okc, lc, fc, _ = cover_judge(V, trucks, U, T, Mc, camc, res, pngc)
        ctl[name] = (okc, fc, lc)
    # CV-c3 (D-C31b-CTL-H c): the predecessor cover = the --old-cover record. A pre-N-10 record (run78z9) is judged with its
    # camera on the current pose; an N-10 record (main 8caf095, body climb 7.0) is judged with its own recorded pose, camera
    # and PNG, and must FAIL against the current c31geo pivots / climb.
    if old_views is not None:
        oc = old_views["views"]["cover"]
        od = Path(old_views["_dir"])
        opng = od / oc["file"] if (od / oc["file"]).exists() else od.parent / "views" / oc["file"]
        if "matrix_world" in oc["camera"]:
            Mo = {n: np.asarray(m, float) for n, m in oc["camera"]["matrix_world"].items()}
            fo = []
            if set(Mo) != set(V):
                fo.append(f"object set differs ({len(set(Mo) ^ set(V))})")
                Mo = {n: Mo.get(n, T) for n in V}
            dmo = max(float(np.abs(Mo[n] - ruled[n]).max()) for n in V)
            if dmo > 1e-4:
                fo.append(f"recorded pose != ruled composition ({dmo:.2e})")
            for u in MAINS:
                if abs(oc["camera"]["units"][u]["climb"] - U[u]["climb"]) > 1e-6:
                    fo.append(f"recorded {u} climb {oc['camera']['units'][u]['climb']} != {U[u]['climb']}")
            okc, lc, fc, _ = cover_judge(V, trucks, U, T, Mo, oc["camera"], oc["resolution"] if "resolution" in oc else res, opng)
            fc = fo + fc
            ctl[f"CV-c3 the predecessor cover (main {oc.get('sha256', '')[:12]}, its pose/camera/PNG)"] = (okc and not fo, fc, lc)
        else:
            okc, lc, fc, _ = cover_judge(V, trucks, U, T, Ms, cam_old(old_views), res, opng)
            ctl["CV-c3 the shipped run78z9 camera (base cropped)"] = (okc, fc, lc)
    return not fails, lines, fails, ctl, det


def main():
    a = sys.argv[1:]
    if a and a[0] == "--units-json":
        Path(a[1]).write_text(json.dumps(units_code(), indent=1))
        print("units ->", a[1])
        return
    vdir, krun = Path(a[0]), Path(a[1])
    inst = Path(a[a.index("--installed") + 1]) if "--installed" in a else None
    out = Path(a[a.index("--json") + 1]) if "--json" in a else vdir / "z9gate.json"
    case = Path(a[a.index("--case") + 1]) if "--case" in a else None
    rec = json.loads((vdir / "c31-z9-views.json").read_text())
    kshas, kext = kit_info(krun)
    ok, lines, fails = judge(vdir, rec, kshas, kext, inst)
    for l_ in lines:
        print("  " + l_)
    print(f"Z9-VIEWS {'PASS' if ok else 'FAIL'} {fails}")
    res = dict(gate="Z9-VIEWS", ok=ok, lines=lines, fails=fails, kit=str(krun), kit_extent_mm=kext, controls={},
               inputs_rehash={str(vdir / v['file']): sha(vdir / v['file']) for v in rec['views'].values()})
    allc = True
    # (a) C30 1:200 kit through the same script
    cdir = vdir / "ctl_c30"
    crec = json.loads((cdir / "ctl-c30-views.json").read_text())
    okc, lc, fc = judge(cdir, crec, kshas, kext, tag="ctl-c30")
    for l_ in lc:
        print("    " + l_)
    print(f"CONTROL Z9-VIEWS (a) C30 1:200 kit rendered by c31z9views: {'PASS' if okc else 'FAIL'} {fc[:3]}")
    print("NEGATIVE CONTROL OK" if not okc else "  CONTROL DID NOT FAIL")
    res["controls"]["a_c30_kit"] = dict(ok=okc, fails=fc)
    allc &= not okc
    # (b) one input SHA altered
    brec = copy.deepcopy(rec)
    k0 = sorted(brec["inputs_stl_sha256"])[0]
    brec["inputs_stl_sha256"][k0] = "f" * 64
    okc, lc, fc = judge(vdir, brec, kshas, kext)
    print(f"CONTROL Z9-VIEWS (b) input SHA of {k0} altered: {'PASS' if okc else 'FAIL'} {fc[:2]}")
    print("NEGATIVE CONTROL OK" if not okc else "  CONTROL DID NOT FAIL")
    res["controls"]["b_input_sha_altered"] = dict(ok=okc, fails=fc)
    allc &= not okc
    # (c) stale C30 profile.png in place of the C31 profile
    assert sha(STALE_C30) == STALE_C30_SHA, f"stale C30 profile.png {STALE_C30} is not the C29/C30 git blob 65bea568"
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as td:
        for p in vdir.glob("c31-z9-*.png"):
            shutil.copy(p, td)
        shutil.copy(STALE_C30, Path(td) / "c31-z9-profile.png")
        okc, lc, fc = judge(Path(td), rec, kshas, kext)
    print(f"CONTROL Z9-VIEWS (c) stale C30 views/profile.png ({sha(STALE_C30)[:12]}) as c31-z9-profile.png: "
          f"{'PASS' if okc else 'FAIL'} {fc[:2]}")
    print("NEGATIVE CONTROL OK" if not okc else "  CONTROL DID NOT FAIL")
    res["controls"]["c_stale_c30_png"] = dict(ok=okc, fails=fc)
    allc &= not okc
    # FINAL-N N-10 G-COVER
    oldp = Path(a[a.index("--old-cover") + 1]) if "--old-cover" in a else None
    old_views = json.loads(oldp.read_text()) if oldp else None
    if old_views is not None:
        old_views["_dir"] = str(oldp.parent)
    okg, lg, fg, ctl, det = g_cover(vdir, rec, krun, inst, old_views)
    for l_ in lg:
        print("  " + l_)
    print(f"GATE G-COVER (FINAL-N N-10): {'PASS' if okg else 'FAIL'} {fg}")
    res["g_cover"] = dict(ok=okg, lines=lg, fails=fg, cover_sha256=rec["views"]["cover"]["sha256"],
                          detail=json.loads(json.dumps(det, default=float)))
    if not okg:
        ok = False
        res["ok"] = False
        res["fails"] = fails + [f"G-COVER {fg}"]
    for name, (okc, fc, lc) in ctl.items():
        print(f"CONTROL G-COVER {name}: {'PASS' if okc else 'FAIL'} {fc}")
        print("NEGATIVE CONTROL OK" if not okc else "  CONTROL DID NOT FAIL")
        res["controls"]["g_cover " + name] = dict(ok=okc, fails=fc, lines=lc)
        allc &= not okc
    if old_views is None:
        print("  G-COVER controls need --old-cover (CV-c3)")
        allc = False
    res["all_controls_failed"] = allc
    if case:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import c31case
        c31case.embed(case, res)
    elif os.environ.get("C31_CASE_SHA"):
        res["manifest_sha256"] = os.environ["C31_CASE_SHA"]
    out.write_text(json.dumps(res, indent=1))
    print(f"Z9-VIEWS + G-COVER {'PASS' if ok else 'FAIL'}; controls {'all FAIL OK' if allc else 'BROKEN'} -> {out}")
    sys.exit(0 if ok and allc else 1)


if __name__ == "__main__":
    main()
