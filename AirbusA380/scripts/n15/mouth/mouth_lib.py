"""F8 shared helpers: P1F plate<->body frame, G-code road parsing, road stripping/planting for controls, sag_capsules runner."""
import json, math, re, subprocess, zipfile, hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
REPO = Path("/Users/stanvasilyev/projects/pet/3d_design")
KIT_N12 = REPO / "AirbusA380/AirbusA380.gcode.3mf"
HERE = Path(__file__).resolve().parent
SAG = HERE / "sag_capsules"
_place = json.loads((RR / "n10/air/a2/b15/f139c/a0-spec.json").read_text())["place"]["fore"]
RB = np.array(_place["bed_rot_body_to_bed"]); TB = np.array(_place["bed_offset"])
DZ = 8.27520751953125           # body Z = plate Z + DZ
LAYER = 0.12
CROP = dict(x=(119.2, 127.8), y=(16.3, 18.7), z=(19.8, 20.8))           # m1 (permanent-edit crop) = G-MOUTH crops
PADBOX = dict(x=(119.30, 127.85), y=(16.25, 18.65), z=(17.10, 20.40))   # pad classification box (pad bounds 119.353..127.8, 16.3..18.6, 17.128..20.355)
NUM = re.compile(r"([XYZEF])([-+]?(?:[0-9]*\.)?[0-9]+)")


def to_body(xy):
    q = np.atleast_2d(np.asarray(xy, float)) - TB[:2]
    return np.c_[(q[:, 0] + q[:, 1]) * math.sqrt(.5), (q[:, 1] - q[:, 0]) * math.sqrt(.5)]


def to_plate(bxy):
    b = np.atleast_2d(np.asarray(bxy, float))
    return np.c_[(b[:, 0] - b[:, 1]) * math.sqrt(.5), (b[:, 0] + b[:, 1]) * math.sqrt(.5)] + TB[:2]


def in_box(bx, by, bz, B, side=None):
    ay = abs(by)
    ok = B["x"][0] <= bx <= B["x"][1] and B["y"][0] <= ay <= B["y"][1] and B["z"][0] <= bz <= B["z"][1]
    if ok and side is not None: ok = (by > 0) == (side == "R")
    return ok


def read_plate(path, k=1):
    with zipfile.ZipFile(path) as z: return z.read("Metadata/plate_%d.gcode" % k).decode("ascii", "ignore")


def edit_roads(text, pred, action="strip", z_lo=None, z_hi=None):
    """Return G-code text where extruding G1 roads whose midpoint satisfies pred(px,py,nx,ny,z,role) are stripped (E removed,
    becomes a travel). Only moves between z_lo..z_hi (plate) are considered. Returns (text, n_edited)."""
    out = []; x = y = 0.; z = None; role = ""; n = 0
    for s in text.splitlines():
        if s.startswith("; Z_HEIGHT:"): z = float(s[11:])
        elif s.startswith("; FEATURE:"): role = s.split(":", 1)[1].strip()
        if s.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
            code = s.split(";", 1)[0]; q = dict(NUM.findall(code))
            nx, ny = float(q.get("X", x)), float(q.get("Y", y))
            if ("E" in q and float(q["E"]) > 0 and s.startswith("G1 ") and z is not None
                    and (z_lo is None or z >= z_lo - 1e-6) and (z_hi is None or z <= z_hi + 1e-6) and pred(x, y, nx, ny, z, role)):
                s = re.sub(r"\s*E[-+]?(?:[0-9]*\.)?[0-9]+", "", code).rstrip() + " ; F8-control stripped"; n += 1
            x, y = nx, ny
        out.append(s)
    return "\n".join(out) + "\n", n


import os
PAD_JSON = Path(os.environ.get("N15_PAD_JSON", str(RR / "n15/build/p1f/m-padp/build.json")))
PAD_EPS = 0.03     # endpoint tolerance on the CAD pad section (bead centres lie >= w/2 inside it)
_pad_rects = None
def pad_rects():
    """CAD pad sections per side, body frame: list of (zlo, zhi, x0, x1, y0, y1) incl. the two floor rails."""
    global _pad_rects
    if _pad_rects is None:
        J = json.loads(PAD_JSON.read_text()); _pad_rects = {}
        for sd, P in J["pads"].items():
            y0, y1 = sorted(abs(v) for v in P["y"]); R = [(r[0], r[1], r[2], r[3], y0, y1) for r in P["rows"]]
            zr = (J["pad_spec"]["floor"], J["pad_spec"]["rail_top"])
            R += [(zr[0], zr[1], xa, xb, y0, y1) for xa, xb in P["rails"]]
            _pad_rects[sd] = R
    return _pad_rects

def pad_pred(side=None):
    """a road is pad iff both endpoints lie inside the CAD pad section (grown PAD_EPS) of the course whose mid-height it
    occupies (course top z - 0.06, body frame). Host roads that enter the m2 X/Y range (the leaning aft bulkhead) are not
    pad. (N15 run: replaces the midpoint-in-PADBOX classifier, which swallowed host wall segments at X 127.456-127.816.)"""
    R = pad_rects()
    def f(px, py, nx, ny, z, role):
        zm = z + DZ - .06; b = to_body([[px, py], [nx, ny]])
        sd = "R" if b[:, 1].mean() > 0 else "L"
        if side is not None and sd != side: return False
        yy = np.abs(b[:, 1])
        for zlo, zhi, x0, x1, y0, y1 in R.get(sd, []):
            if zlo <= zm <= zhi and (b[:, 0] >= x0 - PAD_EPS).all() and (b[:, 0] <= x1 + PAD_EPS).all() and (yy >= y0 - PAD_EPS).all() and (yy <= y1 + PAD_EPS).all():
                return True
        return False
    return f


def roads(text, z_lo, z_hi, win_body=None, skip=("Prime", "Skirt", "Brim", "Custom", "Flush", "Wipe")):
    """extruding XY roads by plate layer top z: list of (role, p(2), n(2) plate, width_tag, width_E, h)"""
    out = defaultdict(list); x = y = 0.; z = None; h = .12; w = .42; role = ""; rel = True
    for s in text.splitlines():
        if s.startswith("; Z_HEIGHT:"): z = round(float(s[11:]), 5)
        elif s.startswith("; LAYER_HEIGHT:"): h = float(s[15:])
        elif s.startswith("; LINE_WIDTH:"): w = float(s[13:])
        elif s.startswith("; FEATURE:"): role = s.split(":", 1)[1].strip()
        elif s.startswith("M82"): rel = False
        elif s.startswith("M83"): rel = True
        elif s.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
            q = dict(NUM.findall(s.split(";", 1)[0])); nx, ny = float(q.get("X", x)), float(q.get("Y", y))
            e = float(q.get("E", 0)); L = math.hypot(nx - x, ny - y)
            if z is not None and z_lo - 1e-6 <= z <= z_hi + 1e-6 and e > 0 and L > 1e-7 and s[1] != "0" and not any(role.startswith(r) for r in skip):
                assert rel and s[1] == "1", "arcs/absolute E not handled"
                keep = True
                if win_body is not None:
                    b = to_body([[x, y], [nx, ny]])
                    keep = (max(b[:, 0]) >= win_body[0] and min(b[:, 0]) <= win_body[1] and max(b[:, 1]) >= win_body[2] and min(b[:, 1]) <= win_body[3])
                if keep:
                    wE = e * (math.pi * 1.75 ** 2 / 4) / L / h + (1 - math.pi / 4) * h
                    out[z].append((role, (x, y), (nx, ny), w, wE, h))
            x, y = nx, ny
    return out


def run_sag(text, only=-1):
    r = subprocess.run([str(SAG), ".46", ".006", "0", str(only), "0", "0", "0", "1", "1"], input=text.encode(), capture_output=True, check=True)
    rows = []
    for s in r.stdout.decode().splitlines():
        if not s.startswith(("FAIL", "EXEMPT")): continue
        t = s.split(); d = dict(status=t[0])
        for kv in t[1:]:
            if "=" in kv: k, v = kv.split("=", 1); d[k] = v
            elif "kind" not in d and not kv.startswith("obj"): d.setdefault("kind", kv)
        d["kind"] = t[4]
        d["z"] = float(d["z"]); xy = [float(v) for v in d["xy"].split(",")]; d["xy"] = xy
        for k in ("deep", "free", "chord_bow", "max"): d[k] = float(d[k])
        for k in ("bite", "bite_run"): d[k] = [float(v) for v in d[k].split(",")]
        b = to_body([xy])[0]; d["body"] = [round(b[0], 4), round(b[1], 4), round(d["z"] + DZ, 4)]
        d["crop"] = next((sd for sd in ("R", "L") if in_box(b[0], b[1], d["z"] + DZ - 1e-9, CROP, sd)), None)
        rows.append(d)
    return rows


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
