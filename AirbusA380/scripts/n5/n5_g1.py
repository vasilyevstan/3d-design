"""N5 gate G1 bed (ruling I): all extrusion classes >= 3 mm from the bed edge; >= 2 mm between the prime tower and
the object (model, support, interface, brim); the sliced 3MF carries this body (not a stale kit-11 P1).
usage: n5_g1.py SLICED_DIR BODY_DIR [STALE_SLICED_DIR]"""
import sys, re, json, zipfile
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
BED = 256.; EDGE = 3.; GAP = 2.


def points(raw):
    cls_pts = {}; x = y = None; feat = ""
    for line in raw.decode(errors="replace").splitlines():
        if line.startswith("; FEATURE:"):
            feat = line.split(":", 1)[1].strip(); continue
        code = line.split(";", 1)[0].strip()
        if not code or code[:3] not in ("G0 ", "G1 ", "G2 ", "G3 "):
            continue
        d = dict((t[0], float(t[1:])) for t in code.split()[1:] if t[0] in "XYZEIJ" and re.fullmatch(r"-?[\d.]+", t[1:]))
        nx, ny = d.get("X", x), d.get("Y", y)
        if d.get("E", 0.) > 0 and x is not None and feat != "Custom" and (nx, ny) != (x, y):
            c = "tower" if "Prime tower" in feat else "support" if "upport" in feat else "brim" if feat in ("Brim", "Skirt") else "model"
            n = max(2, int(np.hypot(nx-x, ny-y)/.2)+1)
            cls_pts.setdefault(c, []).append(np.c_[np.linspace(x, nx, n), np.linspace(y, ny, n)])
        x, y = nx, ny
    return {k: np.vstack(v) for k, v in cls_pts.items()}


def gate(P):
    edge = {k: float(min(v.min(), (BED-v).min())) for k, v in P.items()}
    obj = np.vstack([v for k, v in P.items() if k != "tower"])
    gap = float(cKDTree(obj).query(P["tower"])[0].min()) if "tower" in P else float("inf")
    fails = [f"{k} edge {e:.2f} < {EDGE}" for k, e in edge.items() if e < EDGE]+([f"tower gap {gap:.2f} < {GAP}"] if gap < GAP else [])
    return dict(edge=edge, tower_gap=gap, fails=fails)


def tris_in(d):
    with zipfile.ZipFile(d/"sliced.3mf") as z:
        return sorted(len(re.findall(rb"<triangle ", z.read(n))) for n in z.namelist() if n.endswith(".model") and n != "3D/3dmodel.model")


def main():
    D, BODY = Path(sys.argv[1]), Path(sys.argv[2])
    raw = zipfile.ZipFile(D/"sliced.3mf").read("Metadata/plate_1.gcode"); P = points(raw)
    r = gate(P); ok = not r["fails"]
    want = sorted(len(np.load(p)["f"]) for p in sorted((BODY/"parts").glob("Fuselage-?.npz")))
    have = tris_in(D); r["fresh"] = dict(body_tris=want, sliced_tris=have)
    if sum(want) != sum(have): r["fails"].append("stale: sliced 3MF meshes are not this body"); ok = False
    print("G1", "PASS" if ok else "FAIL", "edges", {k: round(v, 2) for k, v in r["edge"].items()}, "tower gap %.2f" % r["tower_gap"], r["fails"])
    # negative controls
    ctl = []
    Q = dict(P); Q["tower"] = P["tower"]-[P["tower"][:, 0].min()+1., 0]; ctl.append(("tower 1 mm past the edge", gate(Q)["fails"]))
    Q = dict(P); Q["support"] = P["support"]-[P["support"][:, 0].min()+1., 0] if "support" in P else P["model"]; ctl.append(("support 1 mm past the edge", gate(Q)["fails"]))
    t = P["tower"]; obj = np.vstack([v for k, v in P.items() if k != "tower"]); dd, ii = cKDTree(obj).query(t); k = int(np.argmin(dd))
    v = obj[ii[k]]-t[k]; v = v/np.linalg.norm(v); Q = dict(P); Q["tower"] = t+v*(dd[k]+1.); ctl.append(("tower brim 1 mm into the object", gate(Q)["fails"]))
    if len(sys.argv) > 3:
        st = tris_in(Path(sys.argv[3])); ctl.append(("stale kit-11 P1", [] if sum(want) == sum(st) else ["stale"]))
    good = all(f for _, f in ctl)
    for n, f in ctl: print("  control", n, "->", "FAIL (detected)" if f else "PASS (MISSED)", f[:1])
    print("NEGATIVE CONTROL", "OK" if good else "FAILED")
    (D/"g1.json").write_text(json.dumps(dict(r, controls=ctl), indent=1, default=float))
    sys.exit(0 if ok and good else 1)


if __name__ == "__main__":
    main()
