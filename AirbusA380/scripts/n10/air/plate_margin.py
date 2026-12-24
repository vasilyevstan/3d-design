import zipfile, re, sys, numpy as np
for p in sys.argv[1:]:
    g = zipfile.ZipFile(p).read("Metadata/plate_1.gcode").decode(errors="ignore")
    body = g.split("; MACHINE_START_GCODE_END")[-1] if "MACHINE_START_GCODE_END" in g else g
    body = body.split("; MACHINE_END_GCODE_START")[0]
    xs, ys = [], []; role = ""; tower = []
    for line in body.splitlines():
        if line.startswith("; FEATURE:"): role = line[10:].strip(); continue
        if line.startswith(("G1 ", "G2 ", "G3 ")) and " E" in line and "E-" not in line:
            m = re.search(r"X([-\d.]+)", line); n = re.search(r"Y([-\d.]+)", line)
            if m and n:
                (tower if "tower" in role.lower() or "prime" in role.lower() else xs).append((float(m[1]), float(n[1])))
    a = np.array(xs); lo, hi = a.min(0), a.max(0)
    t = np.array(tower) if tower else None
    print(p, "model+brim+support XY %s..%s margin %.2f" % (lo.round(2), hi.round(2), min(lo.min(), 256-hi.max())),
          "tower", (t.min(0).round(1).tolist(), t.max(0).round(1).tolist()) if t is not None else None)
