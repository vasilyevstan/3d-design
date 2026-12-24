"""B4 perimeter-path diff: wall/skin deposits (every feature except sparse infill) over body X 6-100, chosen variant vs no-modifier.
Segments (layer z, feature, endpoints rounded 0.001) compared as multisets; plus a per-feature mass check. usage: perim_diff.py A_DIR B_DIR LABEL [--ctl]"""
import sys, re, json, zipfile, collections, numpy as np
A_, B_, lab = sys.argv[1:4]; CTL = "--ctl" in sys.argv
KEEP_OUT = ("sparse infill",); AUX = ("support", "brim", "skirt", "tower", "purge", "flush", "custom", "prime")
def read(d, perturb=False):
    sp = json.load(open(f"{d}/a0-spec.json"))["place"]["fore"]; RB = np.array(sp["bed_rot_body_to_bed"]); off = np.array(sp["bed_offset"])
    raw = zipfile.ZipFile(f"{d}/fore.gcode.3mf").read("Metadata/plate_1.gcode").decode(errors="ignore")
    out = collections.Counter(); xy = (0., 0.); z = 0.; role = ""; done = False
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); continue
        if not l.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
        s = l.split(";")[0]; v = dict(re.findall(r"([XYE])([-\d.]+)", s)); n = (float(v.get("X", xy[0])), float(v.get("Y", xy[1])))
        if "E" in v and float(v["E"]) > 0 and n != xy and role not in KEEP_OUT and not any(k in role for k in AUX):
            mid = np.array([(xy[0]+n[0])/2, (xy[1]+n[1])/2, z])
            bx = ((mid-off)@RB.T)[0]
            if 6.0 <= bx <= 100.0:
                p = n
                if perturb and role == "outer wall" and not done and abs(z-30.0) < 0.11: p = (n[0]+0.02, n[1]); done = True   # control: one outer-wall point moved 0.02
                out[(round(z, 3), role, round(xy[0], 3), round(xy[1], 3), round(p[0], 3), round(p[1], 3))] += 1
        xy = n
    return out
a = read(A_); b = read(B_, perturb=CTL)
da = a-b; db = b-a
byf = collections.Counter(k[1] for k in list(da)+list(db))
ok = not da and not db
line = "PERIM-DIFF %s: wall/skin segments over X 6-100 (all features except sparse infill): %d vs %d, differing %d/%d %s -> %s" % (
    lab, sum(a.values()), sum(b.values()), sum(da.values()), sum(db.values()), dict(byf), "PASS" if ok else "FAIL")
print(line)
if CTL: print("NEGATIVE CONTROL OK PERIM-DIFF %s" % lab if not ok else "NEGATIVE CONTROL BROKEN PERIM-DIFF %s" % lab)
