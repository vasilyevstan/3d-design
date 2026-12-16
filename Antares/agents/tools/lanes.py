"""c7 C0 §1.1 two lanes: the pinned legacy-c6 profile and the audited default lane (ruling-c7-final §1.1-1.3).

legacy-c6  the c6 instrument, frozen: ref/legacy-c6/cameras (verbatim c6 camera bytes), the c6 traces, line map, boxes,
           deferrals, masks, photos, the B0 blend and views reports, the c6 roster (rows with kind / rule / status),
           the c6 shade-line seams, the D-6 raw value, and the source of every legacy row / matcher function in rear.py
           and compare.py, all by full sha256 in ref/profiles/legacy-c6.json (itself pinned by LEGACY_PROFILE_SHA256).
audited    the default ref/cameras (photo-side f4de28ab..., photo-rear-left 690458d6..., verbatim from the audit);
           rear-left rows are diagnostic only, rear-right rows are legacy only (§1.3).

usage: python3 lanes.py pin-legacy --packet C6_REPORT.json --views-base B0_VIEWS.json --views-cand C6_VIEWS.json
                                   --b0 B0.blend --c6-cand C6.blend --legacy-src-rev REV     (writes ref/profiles/legacy-c6.json once)
"""
import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
REF = HERE.parent / "ref"
PROFILE_FILE = "profiles/legacy-c6.json"
# full sha256 of ref/profiles/legacy-c6.json; a profile edited after pinning (e.g. a roster row removed) fails here
LEGACY_PROFILE_SHA256 = "01ba14aae80a4d90953ffe372d1f0fcd3b002b3c2b0d816b948b5eec2647476d"
PHOTO_CAMS = ("photo-front", "photo-side", "photo-rear-left", "photo-rear-right")
FINGERPRINT_KEYS = ("type", "size", "residual_px", "mm_per_px_at_car")
# functions that only route the lane (argument parsing, camera directory, report writing) and are not pinned
PLUMBING = {"rear.py": {"main", "load_cam", "report", "set_ref"}, "compare.py": {"main"}}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def func_hashes(src, skip=()):
    """sha256 of every top-level function / class source segment (the legacy rows and matcher)."""
    tree = ast.parse(src)
    out = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name not in skip:
            out[n.name] = sha_bytes(ast.get_source_segment(src, n).encode())
    return out


def pinned_files(ref=REF):
    """The ref files the legacy lane reads (relative to ref)."""
    fs = sorted(str(p.relative_to(ref)) for p in (ref / "legacy-c6" / "cameras").glob("*.json"))
    fs += sorted(str(p.relative_to(ref)) for p in (ref / "lines").glob("*.json"))
    fs += sorted(str(p.relative_to(ref)) for p in (ref / "photos").glob("*.png"))
    fs += ["line_map.json", "c6-boxes.json", "c6-deferrals.json", "c6-masks.npz", "topology_baseline_c6.json",
           "inherited_fails.json"]
    return fs


def load_profile(ref=REF, expect=None, path=None):
    p = Path(path) if path else ref / PROFILE_FILE
    if not p.exists():
        return None, f"{PROFILE_FILE} missing"
    got = sha(p)
    exp = LEGACY_PROFILE_SHA256 if expect is None else expect
    if got != exp:
        return None, f"{PROFILE_FILE} sha256 {got} != pinned {exp}"
    return json.loads(p.read_text()), None


def verify_profile(prof, ref=REF, tools=HERE):
    """Every pinned ref file and every pinned legacy function source; returns a list of mismatches."""
    bad = []
    for f, h in prof["files"].items():
        p = ref / f
        if not p.exists():
            bad.append(f"{f}: missing")
        elif sha(p) != h:
            bad.append(f"{f}: sha256 {sha(p)[:12]} != pinned {h[:12]}")
    for tool, fh in prof["functions"].items():
        cur = func_hashes((tools / tool).read_text())
        for n, h in fh.items():
            if cur.get(n) != h:
                bad.append(f"{tool}::{n}: legacy source changed" if n in cur else f"{tool}::{n}: missing")
    if len(prof["roster"]) != prof["roster_count"]:
        bad.append(f"roster {len(prof['roster'])} rows != pinned count {prof['roster_count']}")
    return bad


def check_views(rep, prof, which):
    """§1.1 (a): the camera identity of a views report, judged before any threshold. A report written by this lane
    carries camera_sha256; an older report (the c6 receipts) is identified by its full sha256 or, failing that, by the
    pinned per-camera fingerprint (type, size, holdout residual, mm/px at the car), which the audited pose changes."""
    if rep is None:
        return False, f"{which}: no views report"
    why = []
    cs = rep.get("camera_sha256")
    if cs is not None:
        for c in PHOTO_CAMS:
            if c in rep.get("cameras", {}) and cs.get(c) != prof["camera_sha256"][c]:
                why.append(f"{c} camera sha256 {str(cs.get(c))[:12]} != legacy {prof['camera_sha256'][c][:12]}")
        if rep.get("profile") != "legacy-c6":
            why.append(f"profile {rep.get('profile')!r} != 'legacy-c6'")
    else:
        for c in PHOTO_CAMS:
            if c not in rep.get("cameras", {}):
                continue
            got = {k: rep["cameras"][c].get(k) for k in FINGERPRINT_KEYS}
            exp = prof["camera_fingerprint"][c]
            if any(got[k] != exp[k] for k in FINGERPRINT_KEYS):
                why.append(f"{c} camera fingerprint {got} != legacy {exp}")
    return (not why), "; ".join(why) if why else f"{which}: legacy cameras"


def roster_row(rows, prof, controls=None):
    """§1.1 (b) / E9: every c6 row present with its exact kind and rule text, and every c6 PASS / OPEN-bounded / SHOWN
    row keeps its status (sign and status); with controls, every c6 control name present."""
    miss, changed, worse = [], [], []
    for n, r in prof["roster"].items():
        if n not in rows:
            miss.append(n); continue
        if rows[n].get("kind") != r["kind"] or rows[n].get("rule") != r["rule"]:
            changed.append(n)
        if r["status"] in ("PASS", "OPEN, bounded", "SHOWN") and rows[n].get("status") != r["status"]:
            worse.append(f"{n}: {r['status']} -> {rows[n].get('status')}")
    extra = [n for n in rows if n not in prof["roster"] and not n.startswith("0.") and not n.startswith("legacy.")]
    cmiss = []
    if controls is not None:
        names = {c["control"] for c in controls}
        cmiss = [c for c in prof["controls"] if c not in names]
    ok = not (miss or changed or worse or cmiss)
    val = {"rows": len(prof["roster"]), "missing": miss, "rule_changed": changed, "status_worse": worse,
           "new_rows": extra, "controls_missing": cmiss}
    return ok, val


def shade_cov_row(rows, prof):
    """§1.1 (c): every c6 shade-line seam judged again, with at least half its c6 boundary-pixel count."""
    sv = (rows.get("1h.shade-line") or {}).get("value") or {}
    bad = {}
    for k, n0 in prof["shade_seams"].items():
        v = sv.get(k) if isinstance(sv, dict) else None
        if v is None:
            bad[k] = "not judged (hidden)"
        elif v["n"] < 0.5 * n0:
            bad[k] = f"n {v['n']} < 0.5 x c6 {n0}"
    return not bad, {"seams": {k: (sv.get(k) or {}).get("n") if isinstance(sv, dict) else None for k in prof["shade_seams"]},
                     "c6_n": prof["shade_seams"], "uncovered": bad}


def pin_legacy(a):
    ref = REF
    cams = ref / "legacy-c6" / "cameras"
    if not cams.exists():
        raise SystemExit("lanes.py: copy the c6 cameras to ref/legacy-c6/cameras first")
    pk = json.loads(Path(a.packet).read_text())
    vb, vc = json.loads(Path(a.views_base).read_text()), json.loads(Path(a.views_cand).read_text())
    src = {t: subprocess.run(["git", "-C", str(REPO), "show", f"{a.legacy_src_rev}:Antares/agents/tools/{t}"],
                             capture_output=True, text=True, check=True).stdout for t in ("rear.py", "compare.py", "viewscmp.py")}
    seams = {k: v["n"] for k, v in pk["rows"]["1h.shade-line"]["value"].items()}
    prof = {
        "_doc": "c7 C0 §1.1 legacy-c6 lane (lanes.py pin-legacy). Every c6 row runs on these bytes at its exact c6 cap; "
                "rear.py / compare.py --profile legacy-c6 refuse to judge when any pin differs.",
        "profile": "legacy-c6",
        "files": {f: sha(ref / f) for f in pinned_files(ref)},
        "camera_sha256": {c: sha(cams / f"{c}.json") for c in PHOTO_CAMS},
        "camera_fingerprint": {c: {k: vc["cameras"][c][k] for k in FINGERPRINT_KEYS} for c in PHOTO_CAMS},
        "b0_blend_sha256": sha(a.b0), "c6_cand_blend_sha256": sha(a.c6_cand),
        "views_base_sha256": sha(a.views_base), "views_cand_c6_sha256": sha(a.views_cand),
        "views_base_fingerprint_ok": all(vb["cameras"][c][k] == vc["cameras"][c][k] for c in PHOTO_CAMS for k in FINGERPRINT_KEYS),
        "c6_tools_sha256": {t: sha_bytes(s.encode()) for t, s in src.items()},
        "c6_tools_rev": a.legacy_src_rev,
        "functions": {t: func_hashes(src[t], PLUMBING.get(t, ())) for t in ("rear.py", "compare.py", "viewscmp.py")},
        "plumbing_unpinned": {k: sorted(v) for k, v in PLUMBING.items()},
        "roster": {n: {"kind": r["kind"], "rule": r["rule"], "status": r["status"]} for n, r in pk["rows"].items()},
        "roster_count": len(pk["rows"]),
        "controls": [c["control"] for c in pk["controls"]],
        "c6_packet_sha256": sha(a.packet),
        "c6_values": {n: r["value"] for n, r in pk["rows"].items()},
        "shade_seams": seams,
        "d6_raw_c6": pk["rows"]["D-6 bounded"]["value"],
        "windows": "legacy windows derive from the pinned camera bytes (camera_residual_px of the holdouts) and the "
                   "pinned row functions; they are not re-derived from any audited camera",
    }
    p = ref / PROFILE_FILE; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(prof, indent=1, sort_keys=True, default=float) + "\n")
    print(p, sha(p))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("pin-legacy")
    for k in ("--packet", "--views-base", "--views-cand", "--b0", "--c6-cand", "--legacy-src-rev"):
        s.add_argument(k, required=True)
    a = ap.parse_args()
    if a.cmd == "pin-legacy":
        pin_legacy(a)
