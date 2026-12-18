"""Draw a top-view thumbnail (512 px, transparent) of a plate's extrusion paths from its G-code."""
import sys, re, zipfile
from PIL import Image, ImageDraw
src, plate, out, size = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
g = zipfile.ZipFile(src).read(f"Metadata/plate_{plate}.gcode").decode()
segs = []; x = y = z = 0.; obj = False
for l in g.splitlines():
    if l.startswith("; start printing object"): obj = True
    elif l.startswith("; stop printing object"): obj = False
    elif l.startswith(("G0", "G1")):
        mx = re.search(r"X(-?[\d.]+)", l); my = re.search(r"Y(-?[\d.]+)", l); mz = re.search(r"Z(-?[\d.]+)", l); me = re.search(r"E(-?[\d.]+)", l)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if mz: z = float(mz.group(1))
        if obj and me and float(me.group(1)) > 0 and (mx or my): segs.append((x, y, nx, ny, z))
        x, y = nx, ny
xs = [s[0] for s in segs] + [s[2] for s in segs]; ys = [s[1] for s in segs] + [s[3] for s in segs]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); zmax = max(s[4] for s in segs)
S = 4 * size; m = 0.08 * S; k = (S - 2 * m) / max(x1 - x0, y1 - y0)
ox = (S - k * (x1 - x0)) / 2; oy = (S - k * (y1 - y0)) / 2
im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
base, top = (0x24, 0x35, 0x42), (0x9f, 0xb6, 0xc9)
for a, b, c, e, zz in sorted(segs, key=lambda s: s[4]):
    t = zz / zmax; col = tuple(int(base[i] + (top[i] - base[i]) * t) for i in range(3)) + (255,)
    d.line([(ox + k * (a - x0), S - (oy + k * (b - y0))), (ox + k * (c - x0), S - (oy + k * (e - y0)))], fill=col, width=max(1, int(k * 0.42)))
im.resize((size, size), Image.LANCZOS).save(out)
print(out, len(segs), "segments", f"x {x0:.1f}-{x1:.1f} y {y0:.1f}-{y1:.1f}")
