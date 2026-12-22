"""(b) P2 isolated starts: the same c3_kit.starts() gate on the kit-11xK baseline (p0 surfaces), the N5 single slice
(surf/s1) and the k12 kit P2, so every isolated start is classed inherited (same object, layer within +-1 and bbox
within 0.5 mm in the baseline) or new.
    n5_p2starts.py BASE_DIR N5_DIR [KIT_3MF PLATE_INDEX]"""
import sys, json, zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import c3_kit as C


def boxes(d):
    """object world XY bbox from the sliced 3MF meshes (item @ component transforms); p0.json bbox_objects is 2-D and
    wrong for the standing wings"""
    import re
    from c3_slice import groups
    out = {}
    with zipfile.ZipFile(d/"sliced.3mf") as z:
        _, _, objs = groups(z)
        for name, (_, _, _, parts) in objs.items():
            lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
            for p in parts.values():
                t = z.read(p["path"]).decode()
                m = re.search(r'<object id="%s"[^>]*>.*?<vertices>(.*?)</vertices>' % p["id"], t, re.S)
                v = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(1)), float)@p["tf"][:3, :3].T+p["tf"][:3, 3]
                lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
            out[name] = [lo[0], lo[1], hi[0], hi[1]]
    return out


def owner(e, bx):
    """the object whose plate bbox (+1 mm) contains the start (starts() labels by nearest centre, which mislabels a
    start at a long wing's tip as the spar beside it)"""
    c = ((e[3][0]+e[3][2])/2, (e[3][1]+e[3][3])/2)
    inside = [n for n, b in bx.items() if b[0]-1 <= c[0] <= b[2]+1 and b[1]-1 <= c[1] <= b[3]+1]
    return min(inside, key=lambda n: (bx[n][2]-bx[n][0])*(bx[n][3]-bx[n][1])) if inside else e[0]


def centres(d):
    j = json.loads((d/"p0.json").read_text())
    return {n.rsplit("_", 1)[0] if n[-2:-1] == "_" else n: [(b[0]+b[3])/2, (b[1]+b[4])/2] if len(b) == 6 else [(b[0]+b[2])/2, (b[1]+b[3])/2]
            for n, b in j["bbox_objects"]}


def run(path, k, cen):
    with zipfile.ZipFile(path) as z:
        raw = z.read(f"Metadata/plate_{k}.gcode")
    return C.starts(raw, cen)


def rel(e, bx):         # owner by bbox, bounds relative to the owner's bbox corner (N5 re-places the wings on the plate)
    n = owner(e, bx); c = bx[n]
    return [n, e[1], e[2], (e[3][0]-c[0], e[3][1]-c[1], e[3][2]-c[0], e[3][3]-c[1])]


def same(a, b):
    return a[0] == b[0] and abs(a[1]-b[1]) <= 1 and np.max(np.abs(np.subtract(a[3], b[3]))) <= .5


def main():
    base, n5 = Path(sys.argv[1]), Path(sys.argv[2])
    cb, cn = centres(base), centres(n5)
    bb, bn = boxes(base), boxes(n5)
    rb = run(base/"sliced.3mf", 1, cb)
    rows = [("kit-11xK baseline", rb), ("N5 single slice", run(n5/"sliced.3mf", 1, cn))]
    if len(sys.argv) > 4:
        rows.append(("kit P2", run(Path(sys.argv[3]), int(sys.argv[4]), cn)))
    for lab, r in rows:
        print("%-18s isolated %d %s components %s" % (lab, len(r["isolated"]), [(e[0], e[1], round(e[2], 3), [round(v, 2) for v in e[3]]) for e in r["isolated"]],
                                                   {k: v for k, v in r["components"].items() if v != 1} or "all 1"), flush=True)
    for lab, r in rows[1:]:
        new = [e for e in r["isolated"] if not any(same(rel(e, bn), rel(f, bb)) for f in rb["isolated"])]
        print("%s: inherited %d %s, NEW %d %s" % (lab, len(r["isolated"])-len(new), [(owner(e, bn), e[1], round(e[2], 3)) for e in r["isolated"] if e not in new],
              len(new), [(owner(e, bn), e[1], round(e[2], 3), [round(v, 2) for v in e[3]]) for e in new]), flush=True)
    # control: the baseline against itself with one start moved 1.0 mm must be classed new
    if rb["isolated"]:
        e = list(rb["isolated"][0]); e[3] = tuple(v+1.0 for v in e[3])
        print("CONTROL P2 start moved 1.0 mm ->", "NEGATIVE CONTROL OK" if not any(same(rel(e, bb), rel(f, bb)) for f in rb["isolated"]) else "CONTROL PASSED (BAD)")
        e = list(rb["isolated"][0]); e[1] += 5
        print("CONTROL P2 start moved 5 layers ->", "NEGATIVE CONTROL OK" if not any(same(rel(e, bb), rel(f, bb)) for f in rb["isolated"]) else "CONTROL PASSED (BAD)")


if __name__ == "__main__":
    main()
