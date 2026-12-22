"""C31 R14 / Z10 P2 layer binding gate on the sliced P2 G-code (primary Z records: '; Z_HEIGHT' + '; LAYER_HEIGHT' per layer).

Ruled (c31-ruling R14 / Z10 / F8-LIFT (4)):
  - 0.24 from the bed up to the crown-band top (z_crown + 1.0); 0.28 above; switch within one 0.24 interval of the target;
  - >= 150 MODEL layers at 0.28 +/- 0.005; no layer > 0.285;
  - KEY_Z = seam-section mid +/- 0.05 (Z11; quoted from slice_c31.json p2_profile.key_z and the kit geometry).
  Object z of a G-code layer top = Z - z_obj0, z_obj0 = bottom of the first layer that carries model features (Outer/Inner wall,
  Bottom surface) = Z - h of that layer (the raft + its 0.24 contact layer lie below; same lift as c30g4b).
  Controls (must FAIL): the 1:160 surrogate archive (0171a29a, 0 x 0.28); a wrong object/profile ID; a 0.32 band; a valid 0.28 band
  shifted onto the body (10.08 below); plus the synthetic one-layer 0.32 edit of the design G-code (the CLI drops a 0.32 profile, so
  the "no layer > 0.285" clause is exercised synthetically).
usage: c31r14.py OUT_JSON DESIGN_DIR [--ctl NAME=GCODE3MF[:PLATE] ...]
"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ARGS = sys.argv[1:]
OUTJ, DES = Path(ARGS[0]), Path(ARGS[1])
CTL = [a.split("=", 1) for a in (ARGS[i + 1] for i, x in enumerate(ARGS) if x == "--ctl")]
INTERVAL, N_MIN, H_MAX, TOL, KEY_TOL = 0.24, 150, 0.285, 0.005, 0.05


def layers(p3mf, plate=2):
    with zipfile.ZipFile(p3mf) as z:
        g = z.read(f"Metadata/plate_{plate}.gcode").decode()
        try:
            cfg = json.loads(z.read(f"Metadata/plate_{plate}.json"))
        except KeyError:
            cfg = {}
        ps = json.loads(z.read("Metadata/project_settings.config"))
    L, z0 = [], None
    for blk in g.split("; CHANGE_LAYER\n")[1:]:
        m = re.search(r"; Z_HEIGHT: ([\d.]+)\n; LAYER_HEIGHT: ([\d.]+)", blk)
        L.append((float(m[1]), float(m[2])))
        if z0 is None and re.search(r"; FEATURE: (Outer wall|Inner wall|Bottom surface)", blk):
            z0 = round(L[-1][0] - L[-1][1], 4)
    return (L, z0), ps, hashlib.sha256(g.encode()).hexdigest(), g


def evaluate(LZ, ps, target_obj):
    L, z_obj0 = LZ
    k = next(i for i, (z, h) in enumerate(L) if z - h >= z_obj0 - 1e-4)
    model = L[k:]
    n28 = sum(abs(h - 0.28) <= TOL for _, h in model)
    hmax = max(h for _, h in model)
    sw = next((i for i in range(1, len(model)) if abs(model[i][1] - INTERVAL) > TOL and abs(model[i - 1][1] - INTERVAL) <= TOL), None)
    sw_obj = model[sw - 1][0] - z_obj0 if sw is not None else None
    below_ok = all(abs(h - INTERVAL) <= TOL for z, h in model if sw_obj is not None and z - z_obj0 <= sw_obj + 1e-6)
    d = None if sw_obj is None else sw_obj - target_obj
    ok = n28 >= N_MIN and hmax <= H_MAX and d is not None and 0 <= d <= INTERVAL + 1e-6 and below_ok
    return ok, dict(raft_layers=k, z_obj0=round(z_obj0, 4), model_layers=len(model), n028=n28, hmax=round(hmax, 4),
                    switch_obj_z=None if sw_obj is None else round(sw_obj, 4), switch_minus_target=None if d is None else round(d, 4),
                    below_all_024=below_ok)


def main():
    sj = json.loads((DES / "slice_c31.json").read_text())
    pp = sj["p2_profile"]
    keel = sj["keel_aft"]
    target_obj = pp["crown_aircraft_z"] + 1.0 - keel
    import os
    sys.path.insert(0, str(Path(__file__).parent))
    os.environ.setdefault("C31_K", "1.25")
    import c30geo as G
    import numpy as np
    import trimesh
    kit = Path(sj["kit"])
    geo = json.loads((kit / "geometry.json").read_text())
    fore = [trimesh.load(kit / "stl" / p["stl"]) for p in geo["parts"]["Fuselage_Fore"]]
    v = np.vstack([m.vertices for m in fore])
    sec = v[np.abs(v[:, 0] - (G.X_CUT - 0.05)) <= 0.30]
    mid = (float(sec[:, 2].min()) + float(sec[:, 2].max())) / 2
    key_ok = abs(G.KEY_Z - mid) <= KEY_TOL
    out, lines = dict(target_obj=round(target_obj, 4), crown=pp["crown_aircraft_z"], keel_aft=keel, key_z=G.KEY_Z,
                      seam_mid=round(mid, 4), key_ok=key_ok), []
    L, ps, sha, g = layers(DES / "p2.gcode.3mf")
    ok, det = evaluate(L, ps, target_obj)
    ok &= key_ok
    out["design"] = dict(ok=ok, sha=sha, **det)
    lines.append(f"GATE R14 P2 layer binding: {'PASS' if ok else 'FAIL'} (0.28 layers {det['n028']} >= {N_MIN}, max {det['hmax']} <= "
                 f"{H_MAX}; switch obj z {det['switch_obj_z']} = target {target_obj:.4f} + {det['switch_minus_target']} (<= one "
                 f"0.24 interval, band top covered); raft lift {det['z_obj0']}; KEY_Z {G.KEY_Z} vs seam mid {mid:.4f} "
                 f"{'ok' if key_ok else 'OFF'}; sha {sha[:8]})")
    allc = True
    # synthetic: one 0.28 layer of the design rewritten to 0.32 (all later Z +0.04)
    L2 = list(L[0])
    i = next(i for i, (_, h) in enumerate(L2) if abs(h - 0.28) <= TOL)
    L2 = L2[:i] + [(L2[i][0] + 0.04, 0.32)] + [(z + 0.04, h) for z, h in L2[i + 1:]]
    cok, cdet = evaluate((L2, L[1]), ps, target_obj)
    out["ctl_synth032"] = dict(ok=cok, **cdet)
    lines.append(f"CONTROL R14 synthetic one 0.32 layer: {'FAIL (as required) - NEGATIVE CONTROL OK' if not cok else 'PASSED - CONTROL BROKEN'}"
                 f" (max {cdet['hmax']})")
    allc &= not cok
    for name, spec in CTL:
        p, _, pl = spec.partition(":")
        Lc, psc, shac, _ = layers(p, int(pl or 2))
        cok, cdet = evaluate(Lc, psc, target_obj)
        out[f"ctl_{name}"] = dict(ok=cok, sha=shac, **cdet)
        lines.append(f"CONTROL R14 {name}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not cok else 'PASSED - CONTROL BROKEN'} "
                     f"(0.28 layers {cdet['n028']}, max {cdet['hmax']}, switch {cdet['switch_obj_z']} = target + "
                     f"{cdet['switch_minus_target']}; sha {shac[:8]})")
        allc &= not cok
    for s in lines:
        print(s)
    out["controls_all_fail"] = allc
    OUTJ.parent.mkdir(parents=True, exist_ok=True)
    OUTJ.write_text(json.dumps(out, indent=1))
    sys.exit(0 if out["design"]["ok"] and allc else 1)


if __name__ == "__main__":
    main()
