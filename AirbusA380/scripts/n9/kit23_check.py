"""N8 kit-23 K-BYTES/B0 + totals: P2-P7 gcode/md5/json byte-equal to kit-21, P1 = R1 slice plate 1; control: one byte flipped per plate."""
import sys, zipfile, hashlib, re, io
K21, K22, P1 = sys.argv[1:4]
z21, z22, zp = zipfile.ZipFile(K21), zipfile.ZipFile(K22), zipfile.ZipFile(P1)
H = lambda b: hashlib.sha256(b).hexdigest()
def src(n): return (zp, "Metadata/plate_1.gcode") if n == 1 else (z21, "Metadata/plate_%d.gcode" % n)
def check(get):
    bad = []
    for n in range(1, 8):
        z, nm = src(n); a = z.read(nm); b = get(n)
        if a != b: bad.append(n)
    return bad
real = lambda n: z22.read("Metadata/plate_%d.gcode" % n)
bad = check(real)
print("GATE K-BYTES/B0 kit-23: P2-P7 byte-equal to kit-21 plates 2-7, P1 byte-equal to N9 V1b P1 slice: %s" % ("PASS" if not bad else "FAIL %s" % bad))
for n in range(1, 8): print("  P%d sha256 %s" % (n, H(real(n))))
cf = [n for n in range(1, 8) if check(lambda k: real(k)[:-1]+bytes([real(k)[-1] ^ 1]) if k == n else real(k)) == [n]]
print("%s K-BYTES: one byte flipped in each plate -> FAIL on %s" % ("NEGATIVE CONTROL OK" if cf == list(range(1, 8)) else "NEGATIVE CONTROL FAILED", cf))
def cost(z, n):
    g = z.read("Metadata/plate_%d.gcode" % n)[:4000].decode(errors="ignore")
    t = re.search(r"total estimated time: ([^;\n]+)", g); w = re.search(r"total filament weight \[g\] : ([\d.,]+)", g)
    return t.group(1).strip() if t else "?", sum(map(float, w.group(1).split(","))) if w else float("nan")
tot = 0; sec = 0
def s2(t):
    d = dict((u, int(v)) for v, u in re.findall(r"(\d+)([dhms])", t)); return d.get("d", 0)*86400+d.get("h", 0)*3600+d.get("m", 0)*60+d.get("s", 0)
for n in range(1, 8):
    t, w = cost(z22, n); tot += w; sec += s2(t); print("  P%d %s %.2f g" % (n, t, w))
print("kit-23 total %dh %02dm %02ds %.2f g (caps 36 h / 450 g / 4 slots)" % (sec//3600, sec%3600//60, sec%60, tot))
