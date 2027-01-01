"""A13.2 G-FINISH evaluation on the reader outputs of finish_run.py (the reader computes every metric; this file only
selects rows and compares with the ruled thresholds).

  finish_gate.py calib CAL_DIR                 # c994 calibration vs the audit rows (n15/finish), +-0.01
  finish_gate.py gate  OUT_DIR --base CAL_DIR [--label NAME]   # G-FINISH (1)-(5) on an A13 read

Amendment 15 (reader/scope corrections, stop rule 13: the last change to the G-FINISH scope and (4)):
  A15.2 the chin Z>=0.56 (2)/(3) rows exclude W_N = body X 16.5-31.5, |Y| <= 5.6 (A45 cell by cell; N45 run by the mean
        of its two body endpoints, the lead's cost_a15.py split). Inside W_N (2)/(3) are INFO on their own row; (1) still
        binds on the whole chin region. Outside W_N the chin caps come from the c994 outside-W_N values by the A13 formula
        (max(0.10 A45, 15.0) = 15.00; max(floor(0.10 N45), 5) = 11). Calibration: c994 21.26 / 34 inside and
        39.82 / 116 outside (A45 +-0.01, N45 exact).
  A15.3 (4) per region x course cell: |F - F_c994| <= max(0.005 F_c994, 0.0128 mm2) (2 pixels of the 0.080 raster).
"""
import argparse, hashlib, json, math, sys
import numpy as np
from pathlib import Path

B = Path(__file__).resolve().parents[2]
N15 = B.parent
AUD = N15 / "finish"
STALE = {"a691d6bc343086ccfc71827e5716bc0b45cb9e395ad95da74dc6920d2ba9acd3": "c994 P1F",
         "669ed9a8046c907f032569f1cf7946605436d857c260b2cf3677a8bc3ffed968": "N12 P1F"}
REG = {"chin": "Chin / nose belly", "fore": "Fore barrel belly", "keel": "Centre keel belly",
       "rear": "Rear fore-body belly", "cheeks": "Fairing cheeks", "sides": "Sides / livery"}
BIND2 = ("chin", "fore", "keel", "rear")
HI, LO = " | Z>=0.56", " | Z<0.56"
OBJ = "MERIDIAN380-fore"


WN = dict(x=(16.5, 31.5), y=5.6)
PIX2 = 0.0128          # A15.3: 2 pixels of the 0.080 raster (0.0064 mm2 each)


def in_wn(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    return (X >= WN["x"][0]) & (X <= WN["x"][1]) & (np.abs(Y) <= WN["y"])


def wn_split(d):
    """A15.2: chin Z>=0.56 A45 (.095) and N45 (.080) inside / outside W_N from the reader's location records."""
    d95 = rj(d / "diag-0.095.json"); d80 = rj(d / "diag-0.080.json")
    a_in = a_out = 0.0; n_in = n_out = 0
    for q, zz, X, Y in d95["a45"]:
        if q == REG["chin"] + HI:
            m = in_wn(X, Y); a_in += m.sum() * d95["cell"]; a_out += (~m).sum() * d95["cell"]
    for nm, zz, span, se in d80["ov"]:
        if nm == REG["chin"] + HI:
            mm = np.mean(np.asarray(se), 0)
            if in_wn([mm[0]], [mm[1]])[0]: n_in += 1
            else: n_out += 1
    return dict(a45_in=round(float(a_in), 4), a45_out=round(float(a_out), 4), n45_in=n_in, n45_out=n_out)


def rj(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


A18_PAIR = ['-    <metadata key="brim_type" value="outer_only"/>', '+    <metadata key="brim_type" value="outer_and_inner"/>']


def a18_lineage(src, cdir, cj):
    """A17.1 FB1 / A18.1 (P1F = 1Rb): the 1Rb project is the cradle project with object 1000 brim_type outer_only ->
    outer_and_inner and nothing else. Accepted as the same source project only if, read live: the cradle's own project
    (cdir/fore.3mf) has the recorded dst sha; both archives hold the same member names; every member is byte-identical
    except Metadata/model_settings.config; and that member's diff is exactly the one A17.1 line pair inside object 1000."""
    import zipfile, difflib
    base = cdir / "fore.3mf"
    if not base.exists() or sha(base) != cj["dst_sha256"]: return False, f"cradle project {base} missing or sha != cradle.json dst"
    za, zb = zipfile.ZipFile(base), zipfile.ZipFile(src)
    na, nb = sorted(za.namelist()), sorted(zb.namelist())
    if na != nb: return False, f"member names differ {sorted(set(na) ^ set(nb))}"
    diff = [n for n in na if za.read(n) != zb.read(n)]
    if diff != ["Metadata/model_settings.config"]: return False, f"members differing {diff} (only Metadata/model_settings.config may)"
    a = za.read(diff[0]).decode().split("\n"); b = zb.read(diff[0]).decode().split("\n")
    d = [l for l in difflib.unified_diff(a, b, lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    if d != A18_PAIR: return False, f"model_settings.config diff {d[:6]} != the A17.1 brim_type pair"
    obj = None; hit = []
    for i, ln in enumerate(a):
        t = ln.strip()
        if t.startswith("<object id="): obj = t.split('"')[1]
        if t.startswith("</object>"): obj = None
        if ln != b[i]: hit.append(obj)
    if len(a) != len(b) or hit != ["1000"]: return False, f"changed line not in object 1000 only ({hit})"
    return True, f"{src.name} {sha(src)[:12]} = cradle project {base.name} {sha(base)[:12]} with object 1000 brim_type outer_only -> outer_and_inner only (every other member byte-identical; read live)"


def whole(exact, name):
    """G-FINISH (1) value as verify.py prints it: max whole_bead_air over witnesses with n_open_down >= 6."""
    mt = exact.get(OBJ, {}).get(name, {})
    c = [(w["whole_bead_air"], lab, w) for lab, w in mt.items() if w["n_open_down"] >= 6]
    return max(c, key=lambda t: t[0]) if c else (0.0, None, None)


def _body(xy):
    sys.path.insert(0, str(B / "scripts/n15/mouth")); import mouth_lib as M
    return M.to_body(np.asarray(xy, float)[None, :2])[0]


def regions(scan): return scan[OBJ]["regions"]


def calib(cal):
    e, s80, s95 = (rj(cal / f"P1F-{k}.json") for k in ("exact", "0.080", "0.095"))
    ae, a80, a95 = (rj(AUD / f"P1F-{k}.json") for k in ("exact", "0.080", "0.095"))
    ok = True; rows = []
    tgt = dict(keel=141.83, fore=46.40, rear=21.17, chin=9.86)
    for k, t in tgt.items():
        v = max(whole(e, REG[k] + HI)[0], whole(e, REG[k] + LO)[0]); va = whole(ae, REG[k])[0]
        g = abs(v - t) <= .01 and abs(v - va) <= .01; ok &= g
        rows.append(f"CALIB whole-bead {k:5s} read {v:8.2f} audit-json {va:8.2f} ruled {t:8.2f} {'OK' if g else 'MISMATCH'}")
    tgt = dict(keel=599.19, fore=152.54, rear=132.46)
    R, RA = regions(s95), regions(a95)
    for k in ("keel", "fore", "rear", "chin", "cheeks"):
        v = sum(R.get(REG[k] + h, {}).get("cad_open_down_a45", 0.) for h in (HI, LO)); va = RA[REG[k]]["cad_open_down_a45"]
        g = abs(v - va) <= .01 and (k not in tgt or abs(v - tgt[k]) <= .01); ok &= g
        rows.append(f"CALIB A45 .095 {k:6s} read {v:8.2f} audit-json {va:8.2f}{'' if k not in tgt else f' ruled {tgt[k]:.2f}'} {'OK' if g else 'MISMATCH'}")
    bz = {}
    for h in (HI, LO): bz.update(R.get(REG["keel"] + h, {}).get("cad_open_down_byz", {}))
    for z, t in (("0.32", 196.04), ("0.44", 100.47), ("0.56", 86.34)):
        v = bz.get(z, 0.); g = abs(v - t) <= .01; ok &= g
        rows.append(f"CALIB A45 keel byz Z {z} read {v:8.2f} ruled {t:8.2f} {'OK' if g else 'MISMATCH'}")
    R8, RA8 = regions(s80), regions(a80)
    for k in REG:
        v = sum(R8.get(REG[k] + h, {}).get("n_apron_overhang", 0) for h in (HI, LO)); va = RA8[REG[k]]["n_apron_overhang"]
        f = sum(R8.get(REG[k] + h, {}).get("first_projected", 0.) for h in (HI, LO)); fa = RA8[REG[k]]["first_projected"]
        g = v == va and abs(f - fa) <= .01; ok &= g
        rows.append(f"CALIB .080 {k:6s} N45 {v} (audit {va})  first {f:.2f} (audit {fa:.2f}) {'OK' if g else 'MISMATCH'}")
    base = {}
    for k in BIND2:
        base[k] = dict(a45_hi=R.get(REG[k] + HI, {}).get("cad_open_down_a45", 0.), n45_hi=R8.get(REG[k] + HI, {}).get("n_apron_overhang", 0),
                       whole_hi=whole(e, REG[k] + HI)[0])
        base[k]["cap_a45"] = max(.10 * base[k]["a45_hi"], 15.0); base[k]["cap_n45"] = max(math.floor(.10 * base[k]["n45_hi"]), 5)
        rows.append(f"BASELINE c994 Z>=0.56 {k:5s} A45 {base[k]['a45_hi']:.2f} -> cap {base[k]['cap_a45']:.2f}; N45 {base[k]['n45_hi']} -> cap {base[k]['cap_n45']}; whole {base[k]['whole_hi']:.2f}")
    # A15.2 W_N split calibration (c994): 21.26 / 34 inside, 39.82 / 116 outside; records must sum to the region rows.
    w = wn_split(cal)
    tot_a = R.get(REG["chin"] + HI, {}).get("cad_open_down_a45", 0.); tot_n = R8.get(REG["chin"] + HI, {}).get("n_apron_overhang", 0)
    g = (abs(w["a45_in"] - 21.26) <= .01 and w["n45_in"] == 34 and abs(w["a45_out"] - 39.82) <= .01 and w["n45_out"] == 116
         and abs(w["a45_in"] + w["a45_out"] - tot_a) <= .01 and w["n45_in"] + w["n45_out"] == tot_n); ok &= g
    rows.append(f"CALIB A15 W_N split chin Z>=0.56: inside A45 {w['a45_in']:.2f} N45 {w['n45_in']} (ruled 21.26 / 34); outside A45 "
                f"{w['a45_out']:.2f} N45 {w['n45_out']} (ruled 39.82 / 116); sum {w['a45_in'] + w['a45_out']:.2f} / {w['n45_in'] + w['n45_out']} "
                f"vs region row {tot_a:.2f} / {tot_n} {'OK' if g else 'MISMATCH'}")
    base["chin_wn"] = dict(a45_in=w["a45_in"], n45_in=w["n45_in"], a45_out=w["a45_out"], n45_out=w["n45_out"],
                           cap_a45_out=max(.10 * w["a45_out"], 15.0), cap_n45_out=max(math.floor(.10 * w["n45_out"]), 5))
    rows.append(f"BASELINE c994 Z>=0.56 chin outside W_N A45 {w['a45_out']:.2f} -> cap {base['chin_wn']['cap_a45_out']:.2f}; N45 {w['n45_out']} -> cap {base['chin_wn']['cap_n45_out']}")
    json.dump(base, open(cal / "baselines-z056.json", "w"), indent=1)
    rows.append(f"CALIBRATION {'PASS' if ok else 'FAIL'} (reader reproduces the audit rows within 0.01)")
    return ok, rows


def footprint(s80, b80):
    R, RB = regions(s80), regions(b80); worst = (0., None); n = 0; bad = []
    names = sorted(set(k for k in RB if not k.startswith(("Hidden", "Cockpit", "Crown"))) | set(k for k in R if not k.startswith(("Hidden", "Cockpit", "Crown"))))
    for nm in names:
        a = R.get(nm, {}).get("first_byz", {}); b = RB.get(nm, {}).get("first_byz", {})
        for z in sorted(set(a) | set(b), key=float):
            fa, fb = a.get(z, 0.), b.get(z, 0.); n += 1
            tol = max(.005 * fb, PIX2)                        # A15.3 pixel floor
            d = abs(fa - fb) / tol                             # worst = largest fraction of the allowed band
            if d > worst[0]: worst = (d, (nm, z, round(fa, 4), round(fb, 4), round(fa - fb, 4), round(tol, 4)))
            if abs(fa - fb) > tol + 1e-12: bad.append((nm, z, round(fa, 4), round(fb, 4), round(fa - fb, 4), round(tol, 4)))
    return worst, n, bad


def gate(out, basedir, label):
    run = rj(out / "run.json"); st = rj(out / "P1F-stream.json")
    e, s80, s95 = (rj(out / f"P1F-{k}.json") for k in ("exact", "0.080", "0.095"))
    base = rj(basedir / "baselines-z056.json"); b80 = rj(basedir / "P1F-0.080.json")
    rows = []; res = {}
    # (5) identity
    tot = rj(Path(run["kit"]).parent / "kit-n15-totals.json")["plates"][0]
    src = Path(run["sources"]["P1F"]); cdir = Path(run.get("cradle") or "p1f/a15-cradle"); cdir = cdir if cdir.is_absolute() else B / cdir
    cj = rj(cdir / "cradle.json")
    why = []
    if st["sha"] in STALE: why.append(f"stream is {STALE[st['sha']]} {st['sha'][:12]}")
    if st["sha"] != tot["gcode_sha256"]: why.append("stream sha != packed member sha")
    if sha(src) != cj["dst_sha256"]:
        ok18, note18 = a18_lineage(src, cdir, cj)
        if ok18: rows.append(f"INFO G-FINISH (5) A18 source lineage [{label}]: {note18}")
        else: why.append(f"source project {src.name} sha {sha(src)[:12]} != cradle project {cj['dst_sha256'][:12]} ({cdir.name}); A18 lineage: {note18}")
    if run.get("cradle") is None: why.append("no cradle classification input")
    res[5] = not why
    rows.append(f"G-FINISH (5) identity [{label}]: P1F member {st['sha'][:12]} (packed row {tot['gcode_sha256'][:12]}), source {src.name} {sha(src)[:12]}, cradle {cdir.name} -> {'PASS' if res[5] else 'FAIL: ' + '; '.join(why)}")
    # (1) length
    ok = True; parts = []
    for k in REG:
        v, lab, w = whole(e, REG[k] + HI)
        g = v <= 10.0; ok &= g
        loc = "" if w is None else f" @Z{w['z']:.2f} {lab} body {tuple(round(float(c), 1) for c in _body(w['location_mid']))}"
        parts.append(f"{k} {v:.2f}{'' if g else ' FAIL'}{loc if not g else ''}")
    res[1] = ok
    rows.append(f"G-FINISH (1) longest whole-bead air, exposed, Z>=0.56 (<= 10.0) [{label}]: " + "; ".join(parts) + f" -> {'PASS' if ok else 'FAIL'}")
    info = [f"{k} {whole(e, REG[k] + LO)[0]:.2f}" for k in REG]
    rows.append(f"INFO G-FINISH (1) at Z 0.32/0.44 (F9 governs) [{label}]: " + "; ".join(info))
    # (2) A45
    R95 = regions(s95); ok = True; parts = []
    w = wn_split(out); bw = base["chin_wn"]
    for k in BIND2:
        if k == "chin":                                   # A15.2: chin outside W_N binds; W_N is INFO
            v = w["a45_out"]; c = bw["cap_a45_out"]; g = v <= c + 1e-9; ok &= g
            parts.append(f"chin outside W_N {v:.2f}/{c:.2f}{'' if g else ' FAIL'}"); continue
        v = R95.get(REG[k] + HI, {}).get("cad_open_down_a45", 0.); c = base[k]["cap_a45"]; g = v <= c + 1e-9; ok &= g
        parts.append(f"{k} {v:.2f}/{c:.2f}{'' if g else ' FAIL'}")
    res[2] = ok
    rows.append(f"G-FINISH (2) A45 CAD-open .095 Z>=0.56 [{label}]: " + "; ".join(parts) + f" -> {'PASS' if ok else 'FAIL'}")
    rows.append(f"INFO G-FINISH (2)/(3) chin inside W_N (X 16.5-31.5, |Y|<=5.6; nose-gear well, occluded) [{label}]: A45 {w['a45_in']:.2f} "
                f"(c994 {bw['a45_in']:.2f}), N45 {w['n45_in']} (c994 {bw['n45_in']}); chin region total A45 "
                f"{R95.get(REG['chin'] + HI, {}).get('cad_open_down_a45', 0.):.2f}")
    rows.append(f"INFO A45 .095 Z>=0.56 cheeks {R95.get(REG['cheeks'] + HI, {}).get('cad_open_down_a45', 0.):.2f}, sides {R95.get(REG['sides'] + HI, {}).get('cad_open_down_a45', 0.):.2f}; Z<0.56 keel {R95.get(REG['keel'] + LO, {}).get('cad_open_down_a45', 0.):.2f}")
    # (3) N45
    R80 = regions(s80); ok = True; parts = []
    for k in BIND2:
        if k == "chin":
            v = w["n45_out"]; c = bw["cap_n45_out"]; g = v <= c; ok &= g
            parts.append(f"chin outside W_N {v}/{c}{'' if g else ' FAIL'}"); continue
        v = R80.get(REG[k] + HI, {}).get("n_apron_overhang", 0); c = base[k]["cap_n45"]; g = v <= c; ok &= g
        parts.append(f"{k} {v}/{c}{'' if g else ' FAIL'}")
    res[3] = ok
    rows.append(f"G-FINISH (3) N45 .080 Z>=0.56 [{label}]: " + "; ".join(parts) + f" -> {'PASS' if ok else 'FAIL'}")
    # (4) footprint
    worst, n, bad = footprint(s80, b80); res[4] = not bad
    rows.append(f"G-FINISH (4) first-deposition footprint per region x course vs c994 (|dF| <= max(0.5 % F, 0.0128 mm2)) [{label}]: {n} cells, "
                f"worst {worst[0]:.3f} of the band (region, Z, F, F_c994, dF, band) {worst[1]}; {len(bad)} cells off -> "
                f"{'PASS' if not bad else 'FAIL ' + str(bad[:6])}")
    rows.append(f"INFO cradle roads classified {st.get('cradle_roads', 'n/a')}")
    allp = all(res.values())
    rows.append(f"G-FINISH [{label}] {'PASS' if allp else 'FAIL'} ({', '.join(f'({k}) ' + ('PASS' if v else 'FAIL') for k, v in sorted(res.items()))})")
    json.dump(dict(label=label, res={str(k): v for k, v in res.items()}, rows=rows, wn=w, fp_bad=bad), open(out / "g-finish.json", "w"), indent=1)
    return allp, res, rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("mode"); p.add_argument("dir"); p.add_argument("--base"); p.add_argument("--label", default="A13")
    a = p.parse_args(); d = Path(a.dir).resolve()
    if a.mode == "calib":
        ok, rows = calib(d); print("\n".join(rows)); sys.exit(0 if ok else 1)
    ok, res, rows = gate(d, Path(a.base).resolve(), a.label); print("\n".join(rows)); sys.exit(0 if ok else 1)
