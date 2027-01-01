#!/usr/bin/env python3
"""N15 display blend input: the P1F aircraft parts of the 1Rb slicer project (p1f/a17-src/fore.3mf, the project whose slice
p1f/a17-slice is kit/a19 plate P1F, plate G-code b186e416) written as body-frame STLs for build_n15_blend.py.
Parts written: fore-white, fore-charcoal, fore-alloy, Mouth-pad-R, Mouth-pad-L (the aircraft normal parts of object 1000).
Not written: Belly-cradle-1/-2 (the removable cradle, not part of the displayed aircraft), support blockers and modifiers.
Frame: body = (local + C - OFF) @ RB.T (p1f_mouths / p1f_patch / p1f_cradle: 3MF local = body @ RB + OFF - C).
Gate G-P1F-SRC: the part set of object 1000 is exactly the 5 aircraft parts + the 2 cradle parts + settings parts, every
  written STL re-read and mapped back to local equals the 3MF part (same triangle count, max vertex error <= 0.001 mm).
Control C-P1F-SRC-CRADLE: the same check with Belly-cradle-1 named as an aircraft part must FAIL (the set rule).
usage: p1f_body_1rb.py OUTDIR"""
import sys, re, json, zipfile, hashlib
from pathlib import Path
import numpy as np, trimesh
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1f_mouths as PM  # noqa: E402

B = Path(__file__).resolve().parents[3]            # n15/build
SRC = B / "p1f/a17-src/fore.3mf"
SLICE = B / "p1f/a17-slice/fore.gcode.3mf"
AIR = ("fore-white", "fore-charcoal", "fore-alloy", "Mouth-pad-R", "Mouth-pad-L")
CRADLE = ("Belly-cradle-1", "Belly-cradle-2")
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
LINES = []
def emit(s): print(s, flush=True); LINES.append(s)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

z = zipfile.ZipFile(SRC); cfg = z.read("Metadata/model_settings.config").decode()
parts = re.findall(r'<part id="(\d+)" subtype="([^"]+)">\s*<metadata key="name" value="([^"]+)"', cfg)
normal = [n for i, s, n in parts if s == "normal_part"]; pid = {n: int(i) for i, s, n in parts}
emit("INFO 1Rb project %s sha %s; object_1.model sha %s; parts %s" % (SRC.relative_to(B), sha(SRC),
     hashlib.sha256(z.read("3D/Objects/object_1.model")).hexdigest(), [(n, s) for i, s, n in parts]))
gz = zipfile.ZipFile(SLICE); pg = hashlib.sha256(gz.read("Metadata/plate_1.gcode")).hexdigest()
emit("INFO 1Rb slice %s plate G-code sha %s (kit/a19 P1F b186e416...: %s)" % (SLICE.relative_to(B), pg, pg.startswith("b186e416")))
X = z.read("3D/Objects/object_1.model").decode()
def part(n):
    b = re.search(r'<object id="%d"[^>]*>(.*?)</object>' % pid[n], X, re.S).group(1)
    V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b), float)
    F = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
    return V, F
def set_ok(aircraft): return sorted(normal) == sorted(list(aircraft) + list(CRADLE)) and not (set(aircraft) & set(CRADLE))
rec = {"src": str(SRC), "src_sha256": sha(SRC), "slice": str(SLICE), "slice_plate_gcode_sha256": pg, "parts": {}}
errs = {}
for n in AIR:
    V, F = part(n)
    with np.errstate(all="ignore"): Vb = (V + PM.C - PM.OFF) @ PM.RB.T
    p = out / ("%s.stl" % n)
    trimesh.Trimesh(Vb, F, process=False).export(p)
    m = trimesh.load(p, process=False, force="mesh")          # re-read, map back to local, compare with the 3MF part (triangle soup)
    with np.errstate(all="ignore"): L = m.vertices[m.faces] @ PM.RB + PM.OFF - PM.C
    e = float(np.abs(L - V[F]).max()) if len(m.faces) == len(F) else 9.9
    errs[n] = (len(F), len(m.faces), e)
    rec["parts"][n] = dict(stl=str(p), sha256=sha(p), tris=int(len(F)), max_err=e,
                           bbox_body=[np.round(Vb.min(0), 4).tolist(), np.round(Vb.max(0), 4).tolist()])
    emit("INFO %-14s %8d tris -> %s sha %s; body bbox %s..%s; re-read max |local err| %.2e" % (n, len(F), p.name, rec["parts"][n]["sha256"][:12],
         rec["parts"][n]["bbox_body"][0], rec["parts"][n]["bbox_body"][1], e))
ok = set_ok(AIR) and all(a == b and e <= 0.001 for a, b, e in errs.values())
emit("GATE G-P1F-SRC %s: object 1000 normal parts %s = 5 aircraft parts + %s; every body STL maps back to its 3MF part (max %.2e mm <= 0.001, "
     "triangle counts equal)" % ("PASS" if ok else "FAIL", sorted(normal), list(CRADLE), max(e for _, _, e in errs.values())))
c = set_ok(AIR + ("Belly-cradle-1",))
emit("CONTROL C-P1F-SRC-CRADLE %s: Belly-cradle-1 listed as an aircraft part -> set rule %s" % (
     "fails the gate as required: NEGATIVE CONTROL OK" if not c else "PASSES -> CONTROL BROKEN", c))
rec["lines"] = LINES
json.dump(rec, open(out / "p1f-1Rb.json", "w"), indent=1)
sys.exit(0 if ok and not c else 1)
