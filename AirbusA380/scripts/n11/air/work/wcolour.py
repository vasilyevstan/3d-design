"""B13c window-colour identity (B4 repaint guard): per-tool deposited filament (mm3, E>0 model moves, no support/purge/prime) inside
body X 6-100 and the fore tool-change count, modifier slice vs no-modifier reference of the same geometry.
PASS: every non-white tool within 1.0 % and >= ref - 0.5 mm3 lost... (any colour lost = repaint), tool changes equal.
usage: wcolour.py MOD REF LABEL"""
import sys, re, json, zipfile, math, numpy as np
V, Rf, lab = sys.argv[1:4]; FA = math.pi*0.875**2
def tally(d):
    pl = json.load(open(f"{d}/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); off = np.array(pl["bed_offset"])
    raw = zipfile.ZipFile(f"{d}/fore.gcode.3mf").read("Metadata/plate_1.gcode").decode(errors="ignore")
    vol = {}; tool = 0; role = ""; xy = np.zeros(2); z = 0; tc = 0; rel = True
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); continue
        if l[:1] == "T" and l[1:].strip().isdigit():
            t = int(l[1:]); tc += t != tool; tool = t; continue
        if not l.startswith(("G1 ", "G2 ", "G3 ")): continue
        v = dict(re.findall(r"([XYE])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        if "E" in v and float(v["E"]) > 0 and np.linalg.norm(n-xy) > 1e-9 and not any(k in role for k in ("support", "prime", "wipe", "flush", "purge", "skirt", "brim", "custom")):
            b = (np.r_[(xy+n)/2, z]-off)@RB.T
            if 6 <= b[0] <= 100: vol[tool] = vol.get(tool, 0.0) + float(v["E"])*FA
        xy = n
    return vol, tc
vm, tm = tally(V); vr, tr = tally(Rf); bad = []
for t in sorted(set(vm) | set(vr)):
    if t == 0: continue   # white carries the infill-density change
    a, b = vm.get(t, 0.0), vr.get(t, 0.0)
    if abs(a-b) > 0.01*max(b, 1e-9): bad.append("T%d %.1f vs %.1f mm3 (%+.2f %%)" % (t, a, b, 100*(a-b)/max(b, 1e-9)))
if tm != tr: bad.append("tool changes %d vs %d" % (tm, tr))
line = "WINDOW-COLOUR %s: X 6-100 per-tool mm3 mod %s vs ref %s; non-white within 1.0 %%, tool changes %d vs %d -> %s%s" % (
    lab, {k: round(v, 1) for k, v in sorted(vm.items())}, {k: round(v, 1) for k, v in sorted(vr.items())}, tm, tr, "PASS" if not bad else "FAIL", "" if not bad else " [" + "; ".join(bad) + "]")
print(line)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK WINDOW-COLOUR %s" if bad else "NEGATIVE CONTROL BROKEN WINDOW-COLOUR %s") % lab)
