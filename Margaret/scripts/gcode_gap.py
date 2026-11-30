"""Rev 22: read plate 5 G-code and check the print-in-place propeller units layer by layer.
python3 gcode_gap.py <unzipped 3mf dir> <plate no> <cx,cy guess> [<cx,cy guess> ...]
For each unit: axis centre from the stub-only layers (h > 3.3), then per layer the outermost pin bead and the innermost
rotor bead (radius of extrusion centrelines, sampled every 0.05 mm) and the free gap between their edges."""
import json, math, os, re, sys

d, plate = sys.argv[1], int(sys.argv[2])
guesses = [tuple(map(float, g.split(","))) for g in sys.argv[3:]]
path = os.path.join(d, "Metadata", "plate_%d.gcode" % plate)
z = 0.0; x = y = None; width = 0.42; lh = 0.2
AF = math.pi*(1.75/2)**2
segs = []                                   # (z, x0, y0, x1, y1, width from E: w = E*AF/(L*lh) + lh*(1-pi/4))
for line in open(path):
    if line.startswith(";"):
        m = re.match(r";\s*Z_HEIGHT:\s*([\d.]+)", line)
        if m:
            z = float(m.group(1))
        m = re.match(r";\s*LAYER_HEIGHT:\s*([\d.]+)", line)
        if m:
            lh = float(m.group(1))
        continue
    cmd = line.split(" ")[0]
    if cmd not in ("G0", "G1", "G2", "G3"):
        continue
    w = dict((t[0], float(t[1:])) for t in line.split(";")[0].split()[1:] if t[0] in "XYZEFIJ" and len(t) > 1)
    nx, ny = w.get("X", x), w.get("Y", y)
    e = w.get("E", 0.0)
    if x is not None and e > 0 and (nx, ny) != (x, y):
        if cmd in ("G2", "G3"):
            ccx, ccy = x+w.get("I", 0.0), y+w.get("J", 0.0)
            r0 = math.hypot(x-ccx, y-ccy)
            a0, a1 = math.atan2(y-ccy, x-ccx), math.atan2(ny-ccy, nx-ccx)
            if cmd == "G3":
                da = (a1-a0) % (2*math.pi) or 2*math.pi
            else:
                da = -((a0-a1) % (2*math.pi) or 2*math.pi)
            n = max(2, int(abs(da)*r0/0.05))
            P = [(ccx+r0*math.cos(a0+da*k/n), ccy+r0*math.sin(a0+da*k/n)) for k in range(n+1)]
        else:
            P = [(x, y), (nx, ny)]
        L = sum(math.hypot(q[0]-p_[0], q[1]-p_[1]) for p_, q in zip(P, P[1:]))
        wd = e*AF/(L*lh)+lh*(1-math.pi/4) if L > 1e-6 else 0.0
        for p_, q in zip(P, P[1:]):
            segs.append((z, p_[0], p_[1], q[0], q[1], wd))
    x, y = nx, ny
U = json.load(open(os.environ.get("PROP_JSON", os.path.join(d, "..", "..", "prop.json"))))["unit"]   # <build>/plate/x -> <build>/prop.json
HR, PR, BR, CR, HH, HC, CC, RH = (U["head_d"]/2, U["pin_d"]/2, U["bore_d"]/2, U["counterbore_d"]/2, U["head_h"],
                                  U["head_ch"], U["cb_ch"], U["roof_h"])
res = {}
for gi, (gx, gy) in enumerate(guesses):
    near = [s for s in segs if math.hypot((s[1]+s[3])/2-gx, (s[2]+s[4])/2-gy) < 6.0]
    stub = [s for s in near if 4.0 < s[0] <= 7.9]
    if not stub:
        res["unit%d" % gi] = {"error": "no stub layers"}; continue
    # axis centre: centre of the stub's bead loop = mean of its sampled points (loops are closed)
    pts = []
    for s in stub:
        L = math.hypot(s[3]-s[1], s[4]-s[2]); n = max(1, int(L/0.05))
        pts += [(s[1]+(s[3]-s[1])*k/n, s[2]+(s[4]-s[2])*k/n) for k in range(n)]
    cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
    layers = {}
    for s in near:
        L = math.hypot(s[3]-s[1], s[4]-s[2]); n = max(1, int(L/0.05))
        for k in range(n+1):
            px, py = s[1]+(s[3]-s[1])*k/n, s[2]+(s[4]-s[2])*k/n
            layers.setdefault(round(s[0], 2), []).append((math.hypot(px-cx, py-cy), s[5]))
    rows = []
    for zz in sorted(layers):
        if zz > 3.0:
            continue
        rr = layers[zz]
        # split at the design gap: pin beads lie inside r 1.25 (head) / 0.65 (pin), rotor beads outside r 0.85
        h = zz - 0.08 if zz > 0.2 else 0.1                     # slice plane = layer mid-height
        rs = (HR-HC+h if h < HC else HR) if h <= HH else max(PR, HR-(h-HH))       # pin profile radius
        rr_ = CR+CC-h if h < CC else (CR if h <= RH else max(BR, CR-(h-RH)))        # rotor bore radius
        split = (rs+rr_)/2
        pin = [(r, w) for r, w in rr if r < split]
        rot = [(r, w) for r, w in rr if r >= split]
        pin_out = max((r+w/2) for r, w in pin) if pin else None
        rot_in = min((r-w/2) for r, w in rot) if rot else None
        rows.append({"z": zz, "pin_beads": len(pin), "pin_outer_edge": round(pin_out, 3) if pin_out else None,
                     "rotor_inner_edge": round(rot_in, 3) if rot_in else None,
                     "free_gap": round(rot_in-pin_out, 3) if (pin_out and rot_in) else None})
    gaps = [r["free_gap"] for r in rows if r["free_gap"] is not None]
    res["unit%d" % gi] = {"centre": [round(cx, 3), round(cy, 3)], "layers": len(rows),
                          "pin_missing_layers": [r["z"] for r in rows if not r["pin_beads"]],
                          "min_free_gap": min(gaps) if gaps else None, "rows": rows}
print(json.dumps(res, indent=1))
