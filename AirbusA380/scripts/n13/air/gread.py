"""air2 shared G-code reader: per-layer extrusion segments (feature, tool, width, layer h, x0,y0,x1,y1), arcs at 0.05."""
import re, math, zipfile, collections, numpy as np
NUM = re.compile(r"([XYZEIJ])(-?\d*\.?\d+)")
def read(p3, plate=1):
    g = zipfile.ZipFile(p3).read("Metadata/plate_%d.gcode" % plate).decode(errors="ignore")
    L = collections.defaultdict(list); z = 0.0; h = 0.2; w = 0.42; feat = ""; tool = 0; x = y = 0.0
    for l in g.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); continue
        if l.startswith("; LAYER_HEIGHT:"): h = float(l.split(":")[1]); continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): feat = l.split(":", 1)[1].strip(); continue
        if l[:1] == "T" and l[1:].strip().isdigit(): tool = int(l[1:]); continue
        if not (l.startswith("G1 ") or l.startswith("G0 ") or l.startswith("G2 ") or l.startswith("G3 ")): continue
        c = l.split(";")[0]; v = dict((k, float(q)) for k, q in NUM.findall(c))
        nx, ny = v.get("X", x), v.get("Y", y)
        if v.get("E", 0) > 0 and (nx != x or ny != y):
            if c[:2] in ("G2", "G3"):
                cx, cy = x + v.get("I", 0), y + v.get("J", 0); r = math.hypot(x - cx, y - cy)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx); sg = -1 if c[:2] == "G2" else 1
                sw = ((a1 - a0) * sg) % (2 * math.pi) or 2 * math.pi; n = max(2, int(math.ceil(sw * r / 0.05)) + 1)
                th = a0 + sg * np.linspace(0, sw, n); pts = np.c_[cx + r * np.cos(th), cy + r * np.sin(th)]
                for i in range(n - 1): L[z].append((feat, tool, w, h, *pts[i], *pts[i + 1]))
            else:
                L[z].append((feat, tool, w, h, x, y, nx, ny))
        x, y = nx, ny
    return L
def key(s): return (s[0], s[1], round(s[4], 3), round(s[5], 3), round(s[6], 3), round(s[7], 3))
