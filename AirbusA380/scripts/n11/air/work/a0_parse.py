"""N10 A0 deposited joint gates: J-SEAM, J-STOCK, W-EDGE, receiver support.  Reads packed plate_1.gcode, maps bed -> body frame
with the placement written by a0_build.py (a0-spec.json), verifies the registration against the 3MF item transform.
usage: a0_gates.py FORE_DIR AFT_DIR [--wedge-datum X] [--label L]
"""
import sys, re, json, math, zipfile, hashlib, numpy as np
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/scripts/n9")
from l2_probe import arc, NUM, PREFIX
AUX = ("support", "brim", "skirt", "tower", "purge", "custom", "flush", "raft")

def parse(d, part, xwin):
    spec = json.load(open(Path(d)/"a0-spec.json")); pl = spec["place"][part]
    RB = np.array(pl["bed_rot_body_to_bed"]); off = np.array(pl["bed_offset"])
    g = Path(d)/("%s.gcode.3mf" % part)
    with zipfile.ZipFile(g) as z:
        raw = z.read("Metadata/plate_1.gcode")
        top = z.read("3D/3dmodel.model").decode()
    rows = []; h = .12; w = .42; xy = np.zeros(2); E = 0.; t = 0; zt = 0.; role = ""; rel_e = True; abs_xy = True; L = -1
    for line in raw.decode().splitlines():
        line = line.strip()
        if line.startswith(";"):
            if line.startswith("; Z_HEIGHT:"): zt = float(line.split(":")[1]); L += 1
            elif line.startswith("; LAYER_HEIGHT:"): h = float(line.split(":")[1])
            elif line.startswith("; LINE_WIDTH:"): w = float(line.split(":")[1])
            elif line.startswith("; FEATURE:"): role = line.split(":", 1)[1].strip()
            continue
        if re.fullmatch("T[0-3]", line): t = int(line[1]); continue
        m = PREFIX.match(line)
        if not m: continue
        cmd = m[1]
        if cmd in ("M82", "M83"): rel_e = cmd == "M83"; continue
        if cmd in ("G90", "G91"): abs_xy = cmd == "G90"; continue
        s = line.split(";", 1)[0]; v = {a: float(b) for a, b in NUM.findall(s)}
        if cmd == "G92":
            if "E" in v: E = v["E"]
            continue
        nxt = np.array([v.get(a, xy[j]) for j, a in enumerate("XY")])
        e = v.get("E", 0.) if rel_e else v.get("E", E)-E
        if "E" in v and not rel_e: E = v["E"]
        if e > 0 and (np.any(nxt != xy) or cmd[-1] in "23"):
            path = arc(xy, nxt, v, 1 if cmd[-1] == "3" else -1) if cmd[-1] in "23" else np.stack((xy, nxt))
            b = np.c_[path-off[:2], np.zeros(len(path))]@RB.T          # body XY
            if b[:, 0].max() >= xwin[0] and b[:, 0].min() <= xwin[1]:
                seg = np.linalg.norm(np.diff(b[:, :2], axis=0), axis=1); ln = seg.sum()
                if ln > 1e-6:
                    ew = e*(math.pi*1.75**2/4)/ln/h+(1-math.pi/4)*h
                    for a0, a1, sl in zip(b[:-1], b[1:], seg):
                        rows.append((L, zt-off[2], h, t, role, a0[0], a0[1], a1[0], a1[1], w, ew))
        xy = nxt
    dt = np.dtype([("L", "i4"), ("z", "f8"), ("h", "f8"), ("t", "i4"), ("role", "U40"), ("x0", "f8"), ("y0", "f8"), ("x1", "f8"), ("y1", "f8"), ("w", "f8"), ("ew", "f8")])
    a = np.array(rows, dtype=dt)
    a["L"] = np.round(a["z"]*1000).astype("i4")
    # registration: the item transforms of the sliced project must equal the ones written
    tr = re.findall(r'<item [^>]*transform="([^"]*)"', top)
    return a, hashlib.sha256(raw).hexdigest(), tr, spec

def wid(a):            # deposited bead width: flow-derived, bounded to the slicer's line width +-35 %
    return np.clip(a["ew"], .6*a["w"], 1.35*a["w"])

def is_aux(a): return np.array([any(k in r.lower() for k in AUX) for r in a["role"]])

def sample(a, step=.05):
    """densify segments -> points (L, z, h, t, role-aux flag, x, y, w, ux, uy)"""
    P = []
    aux = is_aux(a); W = wid(a)
    for i in range(len(a)):
        p0 = np.array([a["x0"][i], a["y0"][i]]); p1 = np.array([a["x1"][i], a["y1"][i]]); d = p1-p0; l = np.linalg.norm(d)
        n = max(2, int(l/step)+1); s = np.linspace(0, 1, n)
        q = p0+s[:, None]*d; u = d/l
        P.append(np.c_[np.full(n, a["L"][i]), np.full(n, a["z"][i]), np.full(n, a["h"][i]), np.full(n, a["t"][i]), np.full(n, aux[i]), q, np.full(n, W[i]), np.tile(u, (n, 1))])
    return np.concatenate(P)
