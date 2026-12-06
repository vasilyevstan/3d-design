"""Closed-surface check for the car STLs (default: every file in Antares/stl).

Corners closer than WELD (0.0001 mm) count as one vertex. For each file it counts
  open      edges used by one triangle (a hole),
  multi     edges used by more than two triangles (two surfaces touching along a line),
  flipped   edges whose two triangles run the same way (inconsistent winding),
  collapsed triangles with two corners welded together (zero area).
Exit code 1 if any count is not zero.

usage: python3 Antares/scripts/check_mesh.py [file.stl ...]
"""
import struct
import sys
from pathlib import Path

WELD = 1e-4
FACET = struct.Struct("<12fH")


def check(path):
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + 50 * n:
        raise SystemExit(f"{path.name}: not a binary STL")
    ids, directed, collapsed = {}, {}, 0
    for i in range(n):
        f = FACET.unpack_from(data, 84 + 50 * i)
        a, b, c = (ids.setdefault((round(f[k] / WELD), round(f[k + 1] / WELD), round(f[k + 2] / WELD)), len(ids))
                   for k in (3, 6, 9))
        if a == b or b == c or a == c:
            collapsed += 1
            continue
        for e in ((a, b), (b, c), (c, a)):
            directed[e] = directed.get(e, 0) + 1
    open_, multi, flipped = 0, 0, 0
    for (p, q), forward in directed.items():
        back = directed.get((q, p), 0)
        if p > q and back:
            continue  # already counted from the other direction
        total = forward + back
        if total == 1:
            open_ += 1
        elif total > 2:
            multi += 1
        elif forward == 2 or back == 2:
            flipped += 1
    return n, open_, multi, flipped, collapsed


def main():
    files = [Path(a) for a in sys.argv[1:]] or sorted((Path(__file__).resolve().parent.parent / "stl").glob("*.stl"))
    if not files:
        raise SystemExit("no STL files found")
    totals = [0] * 5
    for path in files:
        row = check(path)
        totals = [t + r for t, r in zip(totals, row)]
        if any(row[1:]):
            print(f"{path.name:32} triangles {row[0]:7}  open {row[1]}  multi {row[2]}  flipped {row[3]}  collapsed {row[4]}")
    print(f"{len(files)} files, {totals[0]} triangles: open {totals[1]}, multi {totals[2]}, "
          f"flipped {totals[3]}, collapsed {totals[4]} (corners within {WELD} mm welded)")
    sys.exit(1 if any(totals[1:]) else 0)


if __name__ == "__main__":
    main()
