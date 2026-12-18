"""Rev 29: on-board PLA mass and centre of mass per printed object from a sliced Bambu project, in model coordinates.
usage: python3 gcode_com.py <unzipped 3MF dir> <layout.json> [object,...] > com.json
Every extrusion (supports, prime tower, purge and brim excluded, as gcode_mass.py) adds e x A x rho at the midpoint of its
move, at the layer's Z_HEIGHT minus half a layer. layout.json (plate_v7.py) gives each object's print rotation R and bed
offset o: p_bed = R p_model + o, so p_model = R^T (p_bed - o)."""
import glob, json, os, re, sys

D, LAY = sys.argv[1], json.load(open(sys.argv[2]))
WANT = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None
A, RHO = 3.14159265*(1.75/2)**2/1000.0, 1.26
md = os.path.join(D, "Metadata")
si = open(os.path.join(md, "slice_info.config")).read()
idname = {int(a): b for a, b in re.findall(r'identify_id="(\d+)" name="([^"]+)"', si)}
solo = {}
for blk in si.split("<plate>")[1:]:
    n = int(re.search(r'key="index" value="(\d+)"', blk).group(1))
    ids_ = [int(a) for a in re.findall(r'identify_id="(\d+)"', blk)]
    if len(ids_) == 1:
        solo[n] = ids_[0]
acc = {}
er = re.compile(r"E(-?[\d.]+)"); xr = re.compile(r"X(-?[\d.]+)"); yr = re.compile(r"Y(-?[\d.]+)")
for path in glob.glob(os.path.join(md, "plate_*.gcode")):
    pn = int(re.findall(r"plate_(\d+)\.gcode", path)[0])
    obj = solo.get(pn); feat = None; x = y = 0.0; z = 0.0; lh = 0.16
    for ln in open(path):
        if ln.startswith("; start printing object, unique label id:"):
            obj = int(ln.split(":")[1]); continue
        if ln.startswith("; stop printing object"):
            obj = solo.get(pn); continue
        if ln.startswith("; FEATURE:"):
            feat = ln.split(":", 1)[1].strip(); continue
        if ln.startswith("; Z_HEIGHT:"):
            z = float(ln.split(":")[1]); continue
        if ln.startswith("; LAYER_HEIGHT:"):
            lh = float(ln.split(":")[1]); continue
        if ln[:3] in ("G1 ", "G0 ", "G2 ", "G3 "):
            c = ln.split(";")[0]
            mx, my, me = xr.search(c), yr.search(c), er.search(c)
            nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
            if me and (mx or my) and float(me.group(1)) > 0 and obj is not None and feat and not feat.startswith("Support") \
                    and feat not in ("Prime tower", "Custom", "Brim", "Skirt"):
                nm = idname.get(obj, str(obj))
                if WANT is None or nm in WANT:
                    g = float(me.group(1))*A*RHO
                    a = acc.setdefault(nm, [0.0, 0.0, 0.0, 0.0])
                    a[0] += g; a[1] += g*(x+nx)/2; a[2] += g*(y+ny)/2; a[3] += g*(z-lh/2)
            x, y = nx, ny
out = {}
for nm, (g, sx, sy, sz) in acc.items():
    pb = [sx/g, sy/g, sz/g]
    L = LAY.get(nm)
    if L is None:
        continue
    R, o = L["rotation"], L["offset"]
    d = [pb[i]-o[i] for i in range(3)]
    pm = [sum(R[r][c]*d[r] for r in range(3)) for c in range(3)]   # R^T d (R rows as stored by plate_v7.py)
    out[nm] = {"total_g": round(g, 3), "com": [round(v, 3) for v in pm], "com_bed": [round(v, 3) for v in pb]}
print(json.dumps({"objects": out}, indent=1))
