import sys, json, zipfile, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from dep_read import moves
sp = json.load(open("a2/b15/f137/a0-spec.json"))["place"]["fore"]; R, T = np.asarray(sp["bed_rot_body_to_bed"]), np.asarray(sp["bed_offset"])
raw = zipfile.ZipFile("a2/b15/f137/fore.gcode.3mf").read("Metadata/plate_1.gcode")
for i, obj, z, h, role, tool, w, e, pts in moves(raw):
    zz = z - T[2]
    if abs(zz - 13.2752) > 1e-3: continue
    P = (pts - T[:2]) @ R[:2, :2].T
    m = (np.abs(P[:, 0] - 27.9) < 0.6) & (np.abs(P[:, 1]) < 0.6)
    if m.any(): print("host z %.4f %s tool %d w %.3f obj %s pts %s" % (zz, role, tool, w, obj, np.round(P[m], 3).tolist()[:6]))
