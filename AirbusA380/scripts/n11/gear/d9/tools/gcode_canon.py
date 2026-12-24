#!/usr/bin/env python3
"""Order-insensitive comparison of one plate's G-code in two sliced 3MFs (read in memory).
Per layer: the multiset of extrusion moves (G1/G2/G3 lines with E > 0, comments stripped, rounded as printed) and the per-feature
extrusion totals. Two plates are 'same paths' when every layer's multiset is equal (only the print order / travel differs).
usage: gcode_canon.py A.3mf B.3mf PLATE_INDEX"""
import re
import sys
import zipfile
from collections import Counter

EX = re.compile(r"\bE(-?\d*\.?\d+)")


def layers(path, k):
    with zipfile.ZipFile(path) as z:
        return layers_txt(z.read("Metadata/plate_%d.gcode" % k).decode("utf-8", "replace"))


def layers_txt(txt):
    L, cur, feat, fe, meta = [], Counter(), "?", Counter(), {}
    for ln in txt.splitlines():
        if ln.startswith("; CHANGE_LAYER") or ln.startswith(";LAYER_CHANGE"):
            if cur:
                L.append(cur)
            cur = Counter()
            continue
        if ln.startswith("; FEATURE:"):
            feat = ln.split(":", 1)[1].strip()
            continue
        if ln.startswith("; estimated printing time") or ln.startswith("; total filament"):
            meta[ln.split("=")[0].strip()] = ln.split("=", 1)[-1].strip()
        c = ln.split(";", 1)[0].strip()
        if c[:3] in ("G1 ", "G2 ", "G3 "):
            m = EX.search(c)
            if m and float(m.group(1)) > 0:
                cur[c] += 1
                fe[feat] += float(m.group(1))
    if cur:
        L.append(cur)
    return L, fe, meta


def compare(A, B):
    """A, B = layers_txt(...) results -> (layers differing, per-feature E deltas, (layers A, layers B), (moves A, moves B))"""
    (La, Fa, _), (Lb, Fb, _) = A, B
    nd = sum(1 for x, y in zip(La, Lb) if x != y) + abs(len(La) - len(Lb))
    dfe = {f: round(Fb.get(f, 0) - Fa.get(f, 0), 5) for f in sorted(set(Fa) | set(Fb)) if abs(Fb.get(f, 0) - Fa.get(f, 0)) > 1e-6}
    return nd, dfe, (len(La), len(Lb)), (sum(sum(x.values()) for x in La), sum(sum(x.values()) for x in Lb))


if __name__ == "__main__":
    a, b, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
    La, Fa, Ma = layers(a, k)
    Lb, Fb, Mb = layers(b, k)
    nd, dfe, _, moves = compare((La, Fa, Ma), (Lb, Fb, Mb))
    print("GCODE-CANON plate %d: layers %d / %d, layers whose extrusion-move multiset differs %d, extrusion moves %d / %d, per-feature E deltas %s, meta A %s B %s"
          % (k, len(La), len(Lb), nd, moves[0], moves[1], dfe or "none", Ma, Mb))
    sys.exit(0 if nd == 0 and not dfe else 1)
