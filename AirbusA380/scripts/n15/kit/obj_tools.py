"""Per-object filament from a sliced plate's G-code: the tool active during extrusion (G1 ... E>0) inside each object's
'; start printing object' .. '; stop printing object' block; objects named from slice_info. usage: obj_tools.py A.3mf PLATE [B.3mf PLATE]"""
import sys, re, zipfile, hashlib
def read(f, n):
    z = zipfile.ZipFile(f); g = z.read("Metadata/plate_%d.gcode" % n).decode(errors="ignore")
    si = z.read("Metadata/slice_info.config").decode(); pr = [r for r in re.findall(r"<plate>.*?</plate>", si, re.S) if re.search(r'key="index" value="%d"' % n, r)][0]
    names = dict(re.findall(r'<object identify_id="(\d+)" name="([^"]*)"', pr))
    t, cur, out = None, None, {}
    for ln in g.splitlines():
        m = re.match(r"M620 S(\d+)A", ln)
        if m: t = int(m.group(1)) + 1; continue
        m = re.match(r"; start printing object, unique label id: (\d+)", ln)
        if m: cur = m.group(1); continue
        if ln.startswith("; stop printing object"): cur = None; continue
        if cur and ln.startswith("G1") and re.search(r" E[0-9.]*[1-9]", ln) and t: out.setdefault((cur, names.get(cur, "?")), {}); out[(cur, names.get(cur, "?"))][t] = out[(cur, names.get(cur, "?"))].get(t, 0) + 1
    fil = re.findall(r'<filament id="(\d+)"[^>]*used_g="([\d.]+)"', pr)
    return {k: sorted(v) for k, v in out.items()}, fil, hashlib.sha256(g.encode()).hexdigest()[:12]
A = read(sys.argv[1], int(sys.argv[2]))
for k, v in sorted(A[0].items(), key=lambda x: x[0][1]): print("  %-6s %-14s filaments %s" % (k[0], k[1], v))
print("  used_g", A[1], "gcode", A[2])
if len(sys.argv) > 3:
    B = read(sys.argv[3], int(sys.argv[4])); same = {k[1]: v for k, v in A[0].items()} == {k[1]: v for k, v in B[0].items()}
    byname = lambda D: sorted((k[1], tuple(v)) for k, v in D.items())
    same = byname(A[0]) == byname(B[0]) and A[1] == B[1]
    print("  B used_g", B[1], "gcode", B[2])
    print("GATE RESLICE-COLOURS: per-object filaments and per-filament grams of the CLI re-slice == packed plate -> %s" % ("PASS" if same else "FAIL"))
    C = byname(A[0]); C[0] = (C[0][0], tuple(sorted(set(C[0][1]) ^ {1})))
    print("CONTROL RESLICE-COLOURS-first-object-filament-1-toggled -> %s" % ("PASS -> NEGATIVE CONTROL BROKEN" if C == byname(B[0]) else "FAIL (as required) NEGATIVE CONTROL OK"))
