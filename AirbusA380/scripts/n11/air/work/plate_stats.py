import zipfile, re, sys, json
def stats(p):
    z = zipfile.ZipFile(p); si = z.read("Metadata/slice_info.config").decode()
    out = []
    for g in sorted(n for n in z.namelist() if re.match(r"Metadata/plate_\d+\.gcode$", n)):
        gc = z.read(g).decode(errors="ignore")
        tc = len(re.findall(r"^M620 S(\d+)A", gc, re.M))
        tcs = re.findall(r"^T(\d+)\s*$", gc, re.M)
        sw = sum(1 for a, b in zip(tcs, tcs[1:]) if a != b) if tcs else 0
        out.append(dict(plate=g, changes=tc-1 if tc else 0, Tseq=sw))
    pred = re.findall(r'key="prediction" value="(\d+)"', si); wt = re.findall(r'key="weight" value="([\d.]+)"', si)
    fil = re.findall(r'<filament id="(\d+)"[^>]*used_g="([\d.]+)"', si)
    for o, a, b in zip(out, pred, wt): o.update(time_h=round(int(a)/3600, 3), grams=float(b))
    out.append(dict(filaments=fil)); return out
for p in sys.argv[1:]: print(p, json.dumps(stats(p)))
