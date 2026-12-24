import sys, re, os, json, zipfile, collections, math, numpy as np, trimesh
from scipy.spatial import cKDTree
pl = json.load(open(f"{V}/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); off = np.array(pl["bed_offset"])
S = json.load(open(os.environ.get("SOCK_JSON", "a2/b8/sockets_v3/sockets.json")))["sockets"]; BAY = "--no-bay-mask" not in A
def body(P, z): return (np.c_[P, np.full(len(P), z)]-off)@RB.T
def bedxy(bp): return (np.asarray(bp)@RB + off)
FA = math.pi * 0.875**2
def read(d):
    """per layer z: list of moves (tool, p0, p1, w, wE, seamflag) for outer-wall extrusions; arcs split into 0.05 chords"""
    raw = zipfile.ZipFile(f"{d}/fore.gcode.3mf").read("Metadata/plate_1.gcode").decode(errors="ignore")
    mv = collections.defaultdict(list); seams = collections.defaultdict(list); xy = np.zeros(2); z = 0.; role = ""; w = 0.42; h = 0.12; tool = 0; inloop = False
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); inloop = False; continue
        if l.startswith("; LAYER_HEIGHT:"): h = float(l.split(":")[1]); continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); inloop = False; continue
        if l[:1] == "T" and l[1:].strip().isdigit(): tool = int(l[1:]); continue
        if not l.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
        v = dict(re.findall(r"([XYEIJ])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        ext = "E" in v and float(v["E"]) > 0 and np.linalg.norm(n-xy) > 1e-9
        if role == "outer wall" and ext:
            if not inloop: seams[z].append(xy.copy()); inloop = True
            E = float(v["E"])
            if l.startswith(("G2", "G3")):
                c = xy + np.array([float(v.get("I", 0)), float(v.get("J", 0))]); r = np.linalg.norm(xy-c)
                a0 = math.atan2(*(xy-c)[::-1]); a1 = math.atan2(*(n-c)[::-1]); cw = l.startswith("G2")
                da = (a1-a0) % (2*math.pi); da = da-2*math.pi if cw else da
                if abs(da) < 1e-9: da = -2*math.pi if cw else 2*math.pi
                k = max(2, int(abs(da)*r/0.05)+1); ang = a0+da*np.linspace(0, 1, k); P = c+r*np.c_[np.cos(ang), np.sin(ang)]; L = abs(da)*r
            else:
                P = np.r_[[xy], [n]]; L = float(np.linalg.norm(n-xy))
            wE = (E*FA/L)/h + h*(1-math.pi/4) if L > 0 else w
            for p0, p1 in zip(P[:-1], P[1:]): mv[z].append((tool, p0, p1, w, wE, L))
        elif np.linalg.norm(n-xy) > 1e-9: inloop = False
        xy = n
    return mv, {k: np.array(v) for k, v in seams.items()}