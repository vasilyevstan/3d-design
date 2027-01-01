"""N10 G2 (stand) shared frames and loaders.
Body frame: X aft from the nose tip, Y starboard, Z up (table pose, table plane Z 0).
World (stand) frame: base on the table z 0, peg axis vertical through x = y = 0, aircraft at +PITCH nose-up.
p_w = R (p_b - M) + (0, 0, HM); R maps the body socket axis (-sin, 0, cos) to world +z."""
import json, hashlib
from pathlib import Path
import numpy as np

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10")
G2 = R / "gear/g2"
AIR = R / "air"
PITCH = 10.0                                 # N12 R1: CAD stand pitch 10.00 = the built 10.002 socket axis (peg world vertical, lean 0)
PITCH_SOCK = 10.0
M = np.array([173.615, 0.0, 8.30])          # stand-socket mouth centre (A2 s10 re-cut)
AXIAL_DEPTH = 11.895                         # mouth centre to the roof along the axis (A2 stand10.py)
BED = 256.0
BED_C = np.array([128.0, 128.0, 0.0])
W_PIN, B_PIN, PIV_Z = 169.975, 186.355, 3.50
import os as _os
# N15 (copied unchanged from N12 except this block): the N15 pin sits at body Z 3.50 - DROP 1.80 = 1.70, and the hung truck
# rides the pin play: per-gear (dx, dz) offset of the truck relative to the leg from the table to the hang bearing.
PIV_Z = float(_os.environ.get("N15_PIV_Z", PIV_Z))
N15_SHIFT = json.loads(_os.environ.get("N15_SHIFT", '{"W": [0, 0], "B": [0, 0]}'))
HANG = {"W": 18.5, "B": 12.0}               # N12 R2: front-low body hang (world +8.5 / +2.0 at 10 deg) until the gear builder deposited hang JSON


def rot(th=PITCH):
    c, s = np.cos(np.radians(th)), np.sin(np.radians(th))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def b2w(p, hm, th=PITCH):
    return (np.asarray(p, float) - M) @ rot(th).T + np.array([0, 0, hm])


def w2b(p, hm, th=PITCH):
    return (np.asarray(p, float) - np.array([0, 0, hm])) @ rot(th) + M


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cg_final():
    d = json.loads((AIR / "a2/cg-final.json").read_text())
    return d


def gear_dir():
    """B14 b10: GEAR_DIR env (default r8/f, the production gear; r9 when the +4.0 pads land)"""
    import os
    return Path(os.environ.get("GEAR_DIR", str(R / "gear/g1/r8/f")))
    r4 = R / "gear/g1/r4"
    if (r4 / "assembly-ready.ok").exists():
        return r4
    txt = (R / "gear/g1/assembly-ready.ok").read_text()
    import re
    return Path(re.search(r"round folder (\S+)\)", txt).group(1))


def bogie_rot(v, xpin, alpha):
    """rotate body-frame points about the pivot axis +Y through (xpin, *, 3.50), X->Z positive (alpha>0: aft end up)"""
    a = np.radians(alpha); c, s = np.cos(a), np.sin(a)
    sx, sz = N15_SHIFT["W" if abs(xpin - W_PIN) < 1.0 else "B"]
    pz = PIV_Z + sz; xpin = xpin + sx
    dx, dz = v[:, 0] + sx - xpin, v[:, 2] + sz - pz
    out = v.copy()
    out[:, 0] = xpin + dx * c - dz * s
    out[:, 2] = pz + dx * s + dz * c
    return out


def gear_parts(gdir):
    """{name: (kind, gear, [stl paths])}: fixed parts, bogie halves (table STL; swept about the pivot)"""
    body = gdir / "stl/body"
    parts = {}
    for p in sorted(body.glob("*.stl")):
        nm, pose, col = p.stem.split("__")
        g = nm[0] if nm[0] in "WBN" else "?"
        if pose == "fixed":
            parts.setdefault(nm, ["fixed", g, []])[2].append(p)
        elif pose == "table":
            parts.setdefault(nm, ["bogie", g, []])[2].append(p)
    return parts


def load_pts(paths, n_even=6000):
    import trimesh
    out = []
    for p in paths:
        m = trimesh.load(p, force="mesh")
        pts, _ = trimesh.sample.sample_surface_even(m, n_even, seed=1)
        out.append(np.vstack([m.vertices, pts]))
    return np.vstack(out)


def gear_clouds(gdir, sweep=None, step=0.5):
    """body-frame point clouds: {(part, alpha): pts}; fixed parts alpha None; bogies at the hang angle and over the sweep"""
    out = {}
    for nm, (kind, g, paths) in gear_parts(gdir).items():
        pts = load_pts(paths)
        if kind == "fixed":
            out[(nm, None)] = pts
            continue
        xpin = W_PIN if g == "W" else B_PIN
        stop = HANG[g]
        alphas = [stop] if sweep is None else list(np.arange(sweep[0], stop + 1.0 + 1e-9, step))
        for a in alphas:
            out[(nm, round(float(a), 2))] = bogie_rot(pts, xpin, a)
    return out
