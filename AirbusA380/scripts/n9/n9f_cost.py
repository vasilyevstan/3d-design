"""N9 final P-COST on packed kit-23: kit total <= 36:00:00 / 450.00 g / 4 slots, P1 colour changes <= 295.
Changes counted as in t1_paths.py (consecutive distinct T0-T3 lines). Controls: P1 fixture 296 changes; kit +grams fixture."""
import sys, re, zipfile, json, hashlib
kit, k21, k22, outp = sys.argv[1:5]
z = zipfile.ZipFile(kit); OUT = []
def line(s): print(s); OUT.append(s)
a, b = zipfile.ZipFile(k21), zipfile.ZipFile(k22)
eq = [n for n in range(2, 8) if a.read("Metadata/plate_%d.gcode" % n) == b.read("Metadata/plate_%d.gcode" % n)]
line("kit-22 vs kit-21 plates 2-7 plate_N.gcode byte-equal: %s -> kit-23 (kit-21 + V1b P1) == kit-22 with P1 swapped: %s" % (eq, "YES" if eq == list(range(2, 8)) else "NO"))
def s2(t):
    d = dict((u, int(v)) for v, u in re.findall(r"(\d+)([dhms])", t)); return d.get("d", 0)*86400+d.get("h", 0)*3600+d.get("m", 0)*60+d.get("s", 0)
sec = gr = 0; ch = {}
for n in range(1, 8):
    g = z.read("Metadata/plate_%d.gcode" % n).decode(errors="ignore")
    t = re.search(r"total estimated time: ([^;\n]+)", g[:4000]).group(1).strip(); w = sum(map(float, re.search(r"total filament weight \[g\] : ([\d.,]+)", g[:4000]).group(1).split(",")))
    tl = re.findall(r"(?m)^T([0-3])\s*$", g); ch[n] = sum(x != y for x, y in zip(tl, tl[1:]))
    sec += s2(t); gr += w
    line("  P%d %s %.2f g, %d colour changes" % (n, t, w, ch[n]))
slots = len(json.loads(z.read("Metadata/project_settings.config"))["filament_colour"])
def gate(sec, gr, slots, c1):
    ok = sec <= 36*3600 and gr <= 450.00+1e-9 and slots <= 4 and c1 <= 295
    return ok, "kit-23 %dh %02dm %02ds / %.2f g / %d slots, P1 %d colour changes (caps 36:00:00 / 450.00 g / 4 slots, P1 <= 295)" % (sec//3600, sec%3600//60, sec%60, gr, slots, c1)
ok, s = gate(sec, gr, slots, ch[1]); line("P-COST: %s - %s; margins %dh %02dm, %.2f g" % ("PASS" if ok else "FAIL", s, (36*3600-sec)//3600, (36*3600-sec)%3600//60, 450-gr))
for name, args in (("P1 fixture 296 colour changes", (sec, gr, slots, 296)), ("kit +grams fixture (P1 +%.2f g -> kit 450.01 g)" % (450.01-gr), (sec, 450.01, slots, ch[1]))):
    c, s = gate(*args); line("  control P-COST %s -> %s (expected FAIL) %s | %s" % (name, "PASS" if c else "FAIL", "CONTROL BROKEN" if c else "NEGATIVE CONTROL OK", s))
open(outp, "w").write("\n".join(OUT)+"\n")
