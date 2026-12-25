"""N12 kit rows (stand-env python): PY kit_rows.py [--jobs N]   (run in the publish script dir after mk_display_inputs.py --refs)
CONDUCTOR DECISION: the display blend shows exactly what prints, so EVERY kit object of AirbusA380.blend is built from the kit's own print
STL (inputs.json kit_stl_dir, sha = its SHA256SUMS), registered rigidly into the body frame. For each body-frame reference of
display-refs.json (kit handoff rows, N10 f139c fore, N10 airframe, gear e1 prod fixed/hang/table, the inputs.json stand) and its print part
(kit_match.print_part):
  registration  kit_match.py's own register() body -> print (proper rotation det +1: 24 axis rotations + principal axes (+ axial sweep),
                then ICP on the vertices); the kit print triangles are mapped into the body frame by the inverse transform (float32, same
                facet order) and written to inputs.json kitrows_dir/<reference stem>.stl.
  checks        (1) RIGID COPY: registered vs print STL, same facets, Kabsch det +1, max residual <= 1e-4 mm;
                (2) REGISTRATION: the reference's vertices lie on the registered surface: median <= 1e-4 mm and >= 75 % within 1e-3 mm;
                (3) DEVIATION vs the body-frame reference (kit_match.geo: two-sided vertex -> surface, |dV|/V, |dA|/A, inertia): SAME
                    (max <= 1e-3 mm both ways) or DIFFERS (printed geometry differs from the display reference: logged in mm with the
                    body-frame bbox of the off vertices; not an error, the blend takes the print part).
Negative controls (each must FAIL): registration shifted 0.05 mm (diagonal); mirrored partner (Stabilizer-L-3 reference vs the kit
Stabilizer-R-3 print); registered copy with one vertex +0.05 mm (rigid-copy check); mirrored registered copy (rigid-copy check).
Writes kit-rows.json and kit-rows.txt (last line KIT-ROWS PASS/FAIL). Exit 1 on any failure."""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")
import hashlib, json, multiprocessing as mp, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
IN = json.loads((HERE / "inputs.json").read_text())
R = Path(IN["R"])
SB = R / IN["kit_stl_dir"]
KD = R / IN["kitrows_dir"]
TOL_RIGID, TOL_P50, MIN_ON = 1e-4, 1e-4, 0.75
KNOWN = {"GP7270-InL-1", "GP7270-InR-1", "GP7270-OutL-1", "GP7270-OutR-1", "GP7270-OutL-3", "GP7270-OutR-3", "Wing-L", "Wing-R"}


def km():
    """kit_match.py's functions (everything before its handoff section), as swap_rows.py does."""
    f = HERE / "kit_match.py"
    argv, sys.argv = sys.argv, ["kit_match.py", "-", str(R), "-"]
    ns = {"__name__": "km", "__file__": str(f)}
    exec(compile(f.read_text().split("# --- handoff rows")[0], str(f), "exec"), ns)
    sys.argv = argv
    return ns


K = km()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def rel(p):
    return str(Path(p).resolve().relative_to(R))


def write_stl(p, T):
    T = np.ascontiguousarray(T, dtype=np.float32)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)).astype(np.float32)
    rec = np.zeros(len(T), dtype=K["DT"])
    rec["n"], rec["v"] = n, T
    Path(p).write_bytes(("N12 kit row: %s print part in the body frame" % IN["kit_tag"]).encode()[:80].ljust(80, b" ")
                        + len(T).to_bytes(4, "little") + rec.tobytes())


def rigid(A, B):
    """Kabsch fit of corresponding points A -> B: (ok, det, max residual mm)."""
    if A.shape != B.shape:
        return False, 0.0, float("inf")
    a, b = A.reshape(-1, 3).astype(np.float64), B.reshape(-1, 3).astype(np.float64)
    ca, cb = a.mean(0), b.mean(0)
    U, S, Vt = np.linalg.svd((a - ca).T @ (b - cb))
    det = float(np.linalg.det(Vt.T @ U.T))
    Rm = Vt.T @ np.diag([1, 1, np.sign(det)]) @ U.T
    res = float(np.linalg.norm((a - ca) @ Rm.T + cb - b, axis=1).max())
    return det > 0 and res <= TOL_RIGID, det, res


def reg_ok(g):
    return g["p50_body_to_print"] <= TOL_P50 and g["frac_body_on_print"] >= MIN_ON


def job(j):
    t0 = time.time()
    TB, TP = K["load"](R / j["body_ref"]), K["load"](SB / j["print_file"])
    g = K["geo"](TB, TP)
    Rm, t = np.array(g["R"]), np.array(g["t"])
    U, inv = np.unique(TP.reshape(-1, 3), axis=0, return_inverse=True)  # map each print vertex once: equal print corners stay equal
    TK = ((U.astype(np.float64) - t) @ Rm)[inv.ravel()].reshape(-1, 3, 3)
    out = KD / (Path(j["body_ref"]).stem + ".stl")
    write_stl(out, TK)
    rok, det, res = rigid(K["load"](out), TP)
    keep = ("facets", "vol", "area", "dvol_rel", "darea_rel", "dlam_rel", "rot_deg", "rot_det", "verts", "dmax_body_to_print", "dmax_print_to_body",
            "vert_off_surface", "off_body_bbox", "off_print_bbox_body_frame", "p50_body_to_print", "frac_body_on_print", "p50_print_to_body",
            "frac_print_on_body")
    dev = {k: g[k] for k in keep if k in g}
    dev["class"] = "SAME" if g["ok"] else "DIFFERS"
    row = dict(j, registered=rel(out), registered_sha256=sha(out), R_body_to_print=g["R"], t_body_to_print=g["t"],
               rigid_copy=dict(det=round(det, 9), max_residual_mm=res, ok=bool(rok)),
               registration=dict(p50_mm=g["p50_body_to_print"], frac_within_1e3=g["frac_body_on_print"], ok=bool(reg_ok(g))),
               deviation=dev, seconds=round(time.time() - t0, 1))
    row["ok"] = bool(rok and reg_ok(g))
    return row


if __name__ == "__main__":
    T0 = time.time()
    NJ = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 6
    refs = json.loads((HERE / "display-refs.json").read_text())["objects"]
    SUMS = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in (SB / "SHA256SUMS").read_text().splitlines() if ln.strip()))
    HOJ = json.loads((HERE / "handoff.json").read_text())
    HOL = {str(Path(h["path"]).resolve()): h["label"] for h in HOJ["rows"]}
    jobs = {}
    for o in refs:
        pf = K["print_part"](o["part"])
        j = jobs.setdefault(o["body_ref"], dict(body_ref=o["body_ref"], body_ref_sha256=o["body_ref_sha256"], parts=[], objects=[], scenes=[],
                                                 print_file=pf, print=rel(SB / pf), print_sha256=SUMS.get(pf),
                                                 handoff_label=HOL.get(str((R / o["body_ref"]).resolve()))))
        assert j["print_file"] == pf, (o, j["print_file"], pf)
        j["parts"] = sorted(set(j["parts"]) | {o["part"]})
        j["objects"].append(o["object"])
        j["scenes"].append(o["scene"])
    bad_in = []
    for j in jobs.values():
        p = SB / j["print_file"]
        if not p.exists() or j["print_sha256"] is None or sha(p) != j["print_sha256"]:
            bad_in.append("print %s missing or sha != %s/SHA256SUMS" % (j["print_file"], IN["kit_stl_dir"]))
        if sha(R / j["body_ref"]) != j["body_ref_sha256"]:
            bad_in.append("body ref %s changed" % j["body_ref"])
    assert not bad_in, bad_in
    KD.mkdir(parents=True, exist_ok=True)
    for f in KD.glob("*.stl"):
        f.unlink()
    order = sorted(jobs.values(), key=lambda j: -(R / j["body_ref"]).stat().st_size)
    with mp.get_context("fork").Pool(NJ) as pool:
        rows = pool.map(job, order, chunksize=1)
    rows.sort(key=lambda r: r["body_ref"])
    L = []
    for r in rows:
        d = r["deviation"]
        L.append("%s %s [%s] %s %s -> %s %s | rigid copy det %+.0f max residual %.1e mm %s | registration on the reference: median %.1e mm, "
                 "%.1f %% within 1e-3 %s | vs body-frame %s %s: %s max dev %.2e / %.2e mm (ref->kit / kit->ref), facets %d/%d, dV/V %.1e%s%s" % (
                     "OK " if r["ok"] else "BAD", ", ".join(r["parts"]), ",".join(r["scenes"]), r["print"], r["print_sha256"][:12], r["registered"],
                     r["registered_sha256"][:12], r["rigid_copy"]["det"], r["rigid_copy"]["max_residual_mm"], "ok" if r["rigid_copy"]["ok"] else "BAD",
                     r["registration"]["p50_mm"], 100 * r["registration"]["frac_within_1e3"], "ok" if r["registration"]["ok"] else "BAD",
                     "handoff row (%s)" % r["handoff_label"] if r["handoff_label"] else "reference", r["body_ref"], d["class"], d["dmax_body_to_print"],
                     d["dmax_print_to_body"], d["facets"][0], d["facets"][1], d["dvol_rel"],
                     ", rot %.3f deg" % d["rot_deg"],
                     "; off-reference kit vertices %d, body-frame bbox %s" % (d["vert_off_surface"][1], d.get("off_print_bbox_body_frame", "-"))
                     if d["class"] == "DIFFERS" else ""))
    # --- negative controls (each must FAIL)
    ctl = []
    small = min((r for r in rows if r["deviation"]["class"] == "SAME"), key=lambda r: (R / r["body_ref"]).stat().st_size)
    TB, TP = K["load"](R / small["body_ref"]), K["load"](SB / small["print_file"])
    Rm, t = np.array(small["R_body_to_print"]), np.array(small["t_body_to_print"])
    g = K["geo"](TB, TP, rt=(Rm, t + Rm @ (np.ones(3) * 0.05 / np.sqrt(3))))
    ctl.append(("registration shifted 0.05 mm (diagonal), %s" % small["body_ref"], reg_ok(g) and g["ok"],
                "median %.3f mm, %.1f %% within 1e-3" % (g["p50_body_to_print"], 100 * g["frac_body_on_print"])))
    sl = next(r for r in rows if "Stabilizer-L-3" in r["parts"])
    g = K["geo"](K["load"](R / sl["body_ref"]), K["load"](SB / "Stabilizer-R-3.stl"))
    ctl.append(("mirrored partner: %s reference vs kit Stabilizer-R-3 print" % sl["body_ref"], reg_ok(g),
                "median %.3f mm, %.1f %% within 1e-3" % (g["p50_body_to_print"], 100 * g["frac_body_on_print"])))
    KR_ = K["load"](R / small["registered"]).copy()
    KR_[len(KR_) // 2, 0] += np.float32(0.05)
    c = rigid(KR_, TP)
    ctl.append(("registered copy %s with one vertex +0.05 mm" % small["registered"], c[0], "residual %.3f mm" % c[2]))
    c = rigid(K["load"](R / small["registered"]) * np.array([1, -1, 1], dtype=np.float32), TP)
    ctl.append(("mirrored registered copy %s" % small["registered"], c[0], "det %+.0f residual %.3f mm" % (c[1], c[2])))
    ctl_ok = all(not passed for _, passed, _ in ctl)
    for name, passed, txt in ctl:
        L.append("CONTROL %s: %s -> %s" % (name, txt, "FAIL as required (NEGATIVE CONTROL OK)" if not passed else "PASSED (control broken)"))
    n_obj = sum(len(r["objects"]) for r in rows)
    same = [r for r in rows if r["deviation"]["class"] == "SAME"]
    diff = [r for r in rows if r["deviation"]["class"] == "DIFFERS"]
    dparts = sorted({p for r in diff for p in r["parts"]})
    ho = [r for r in rows if r["handoff_label"]]
    L.append("HANDOFF COUNTERPARTS (%s): %s" % (IN["kit_handoff"], "; ".join(
        "%s %s max dev %.2e / %.2e mm" % (r["handoff_label"].split()[0], r["deviation"]["class"], r["deviation"]["dmax_body_to_print"],
                                          r["deviation"]["dmax_print_to_body"]) for r in ho)))
    L.append("SAME GEOMETRY %d rows: max deviation %.2e mm (reference->kit) / %.2e mm (kit->reference)" % (
        len(same), max(r["deviation"]["dmax_body_to_print"] for r in same), max(r["deviation"]["dmax_print_to_body"] for r in same)))
    L.append("DIFFERS (printed geometry != display reference; the blend takes the print) %d rows: %s" % (len(diff), "; ".join(
        "%s %.2f / %.2f mm, dV %+.1f mm3" % (", ".join(r["parts"]), r["deviation"]["dmax_body_to_print"], r["deviation"]["dmax_print_to_body"],
                                             r["deviation"]["vol"][1] - r["deviation"]["vol"][0]) for r in diff)))
    if set(dparts) != KNOWN:
        L.append("NOTE DIFFERS set != kitmatch-classify set: extra %s, now SAME %s" % (sorted(set(dparts) - KNOWN), sorted(KNOWN - set(dparts))))
    ok = all(r["ok"] for r in rows) and ctl_ok and n_obj == len(refs)
    L.append("KIT-ROWS %s %s %s: %d rows (%d objects) from %d print parts of %s, every object registered from the kit print STL (rigid copy "
             "det +1 <= %.0e mm %d/%d, registration %d/%d); SAME %d, DIFFERS %d (%s); controls %d/%d FAIL as required (%.0f s, %d jobs)" % (
                 "PASS" if ok else "FAIL", IN["kit_tag"], HOJ["kit_sha256"][:8], len(rows), n_obj, len({r["print"] for r in rows}), IN["kit_stl_dir"],
                 TOL_RIGID, sum(r["rigid_copy"]["ok"] for r in rows), len(rows), sum(r["registration"]["ok"] for r in rows), len(rows), len(same),
                 len(diff), ", ".join(dparts) or "none", sum(not p for _, p, _ in ctl), len(ctl), time.time() - T0, NJ))
    (HERE / "kit-rows.txt").write_text("\n".join(L) + "\n")
    (HERE / "kit-rows.json").write_text(json.dumps(dict(
        what="every kit object of the display blend = its kit print STL registered into the body frame (kit_rows.py)", kit=IN["kit"],
        kit_sha256=HOJ["kit_sha256"], kit_stl_dir=IN["kit_stl_dir"], handoff=IN["kit_handoff"], kitrows_dir=IN["kitrows_dir"],
        tolerances=dict(rigid_copy_max_residual_mm=TOL_RIGID, registration_median_mm=TOL_P50, registration_min_within_1e3=MIN_ON),
        verdict="PASS" if ok else "FAIL", rows=rows, controls=[dict(control=c, passed=p, readout=x) for c, p, x in ctl], gate=L[-1]), indent=1))
    print("\n".join(l for l in L if not l.startswith("OK ")))
    sys.exit(0 if ok else 1)
