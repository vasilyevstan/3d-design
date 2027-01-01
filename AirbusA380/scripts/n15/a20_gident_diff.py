#!/usr/bin/env python3
"""A20-IDENT (A20.4: 'A19-IDENT re-based on lay_v01, with those zones declared'), port of a19_gident_diff.py (de0e8582):
the same clause-by-clause diff and site parser; REF = lay_v01, NEW = the A20 slice; zones = the A19 zones (below) UNION the
A20 G-G1-LOCAL zones in the unit frame (u = X - Xpin, v = Y - Ys, print z = body z + 1.80 + e): the 4 relief boxes
(|dX|,|dY| <= 2.25 of the socket centre, z land - 1.00 .. land) and the W tenons (v01 and v02 positions, land .. 21.575),
dilated 0.50 (|v| form: both boxes are v-symmetric to <= 0.059). SELF-CHECK (REF vs REF) and control C-GIDENT-ZONE-PLANT-A20
(one NEW in-zone site moved to z 3.20, outside every zone, must make the check FAIL-AS-WRITTEN) run in the same call.
A19 text follows. A19.3 'G-IDENT ... with differences only in the zones': clause-by-clause diff of the G-IDENT[G1] lines of lay_c and
lay_v01 (reader unchanged), each differing clause's (z, (u, v)) sites classified against the G-G1-LOCAL zones in the unit
frame: c994 land footprints ub_f / ub_h, |v| <= 1.82, dilated 0.50 in u and v, z >= 4.25 (a19_v01.py definition).
Light reader (text only). Usage: a20_gident_diff.py REF_LAY NEW_LAY A19_ZONE_RUN A20_RUN"""
import hashlib, json, re, sys
from pathlib import Path

REF, NEW, RUN, RUN20 = (Path(a) for a in sys.argv[1:5])
DIL, VZ, ZMIN = 0.50, 1.82, 4.25
print("INFO a20_gident_diff.py sha256 %s; REF %s NEW %s A19 zones from %s/build.json, A20 zones from %s/build.json" % (
    hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12], REF, NEW, RUN, RUN20))
B = json.loads((RUN / "build.json").read_text())["units"]


def lines(lay):
    out = {}
    for l in (lay / "paths-gear.log").read_text().splitlines():
        m = re.match(r"GATE G-IDENT\[G1\] (\w+) (PASS|FAIL): (.*)", l)
        if m: out[m.group(1)] = (m.group(2), m.group(3))
    return out


def clauses(t):
    return [c.strip() for c in t.split(";")]


SITE = re.compile(r"\(([-0-9.]+), ([-0-9.]+), '(?:G1|PJ)', \(([-0-9.]+), ([-0-9.]+)\)\)"      # (h, z, src, (u, v))
                  r"|\('(?:G1|PJ)', ([-0-9.]+), [-0-9.]+, [-0-9.]+, \(([-0-9.]+), ([-0-9.]+)\)\)"  # (src, z, insc, wall, (u, v))
                  r"|\([-0-9.]+, ([-0-9.]+), ([-0-9.]+), ([-0-9.]+), (?:None|[-0-9.]+), 'C[^']*'\)"  # (insc, z, u, v, d, tag)
                  r"|at \(([-0-9.]+), \(([-0-9.]+), ([-0-9.]+)\)\)"                                   # max .. at (z, (u, v))
                  r"|'z': ([-0-9.]+), 'mid': \(([-0-9.]+), ([-0-9.]+)\)")                           # flow road dicts


def sites(c):
    out = []
    for m in SITE.finditer(c):
        g = [x for x in m.groups()]
        if g[0] is not None: z, u, v = float(g[1]), float(g[2]), float(g[3])
        elif g[4] is not None: z, u, v = float(g[4]), float(g[5]), float(g[6])
        elif g[7] is not None: z, u, v = float(g[7]), float(g[8]), float(g[9])
        elif g[10] is not None: z, u, v = float(g[10]), float(g[11]), float(g[12])
        else: z, u, v = float(g[13]), float(g[14]), float(g[15])
        out.append((z, u, v))
    return out


ZONLY = re.compile(r"\(([-0-9.]+), ([-0-9.]+)\)")  # 'worst before (raw)' (h, z) pairs: z only


def zsites(c):
    return [float(m.group(2)) for m in ZONLY.finditer(c)] if c.startswith("worst before (raw)") else []


B20 = json.loads((RUN20 / "build.json").read_text())["units"]
LAND20 = {"W": 17.875, "B": 10.320}; SOCK20 = {"W": (167.875, 31.140), "B": (184.875, 13.160)}; HALF20, DEPTH20 = 2.25, 1.00
Z20 = {}
for _n, _u in B20.items():
    if _n[0] not in LAND20: continue
    _x, _y = SOCK20[_n[0]]; _y = _y if _n[1] == "R" else -_y; _dz = 1.80 + _u["e"]; _l = LAND20[_n[0]]
    _c = (_x - _u["Xpin"], _y - _u["Ys"])
    bx = [("relief", (_c[0] - HALF20, _c[0] + HALF20), max(abs(_c[1] - HALF20), abs(_c[1] + HALF20)), (_l - DEPTH20 + _dz, _l + _dz))]
    if _n[0] == "W":
        _yt = [31.199, 31.140] if _n[1] == "R" else [-31.199, -31.140]
        _vv = [yt - _u["Ys"] + s * 1.40 for yt in _yt for s in (-1, 1)]
        bx.append(("tenon", (166.85 - _u["Xpin"], 168.90 - _u["Xpin"]), max(abs(v) for v in _vv), (_l + _dz, 21.575 + _dz)))
    Z20[_n] = [(k, (uu[0] - DIL, uu[1] + DIL), vm + DIL, (zz[0] - DIL, zz[1] + DIL)) for k, uu, vm, zz in bx]
print("INFO A20 zones (unit frame, dilated %.2f): %s" % (DIL, "; ".join("%s %s u %.3f..%.3f |v| <= %.3f z %.3f..%.3f" % (
    n, k, uu[0], uu[1], vm, zz[0], zz[1]) for n in sorted(Z20) for k, uu, vm, zz in Z20[n])))


def in_zone19(unit, z, u, v):
    if z < ZMIN - 1e-9: return False
    ln = B[unit]["lands"]
    return any(ln[k][0] - DIL <= u <= ln[k][2] + DIL and abs(v) <= VZ + DIL for k in ("over", "hang"))


def in_zone20(unit, z, u, v):
    return any(uu[0] <= u <= uu[1] and abs(v) <= vm and zz[0] <= z <= zz[1] for _, uu, vm, zz in Z20.get(unit, []))


def in_zone(unit, z, u, v):
    return in_zone19(unit, z, u, v) or in_zone20(unit, z, u, v)


def compare(A, N, label, quiet=False):
    tot_in = tot_out = unloc = in20 = 0
    verdicts_same = all(A[k][0] == N[k][0] for k in A) and set(A) == set(N)
    for unit in sorted(A):
        ca, cn = clauses(A[unit][1]), clauses(N[unit][1])
        if len(ca) != len(cn):
            if not quiet: print("INFO %s clause count differs %d / %d" % (unit, len(ca), len(cn)))
            tot_out += 1; continue
        for i, (x, y) in enumerate(zip(ca, cn)):
            if x == y: continue
            s_new = [s for s in sites(y) if s not in sites(x)]
            s_old = [s for s in sites(x) if s not in sites(y)]
            cls = [("IN" if (unit in B and in_zone(unit, *s)) else "OUT", s) for s in s_new + s_old]
            in20 += sum(1 for c, s in cls if c == "IN" and not in_zone19(unit, *s))
            zn, zo = zsites(y), zsites(x)
            cls += [("OUT(z<4.25)" if z < ZMIN else "Z-ONLY", (z,)) for z in [z for z in zn if z not in zo] + [z for z in zo if z not in zn]]
            nin = sum(c == "IN" for c, _ in cls); nout = sum(c.startswith("OUT") for c, _ in cls)
            tot_in += nin; tot_out += nout
            where = "OUTSIDE" if nout else ("in-zone" if nin else "unlocalised (unit-wide count only; sites unchanged)")
            unloc += (not nout and not nin)
            if not quiet:
                print("DIFF %s clause %d [%s]: lay_v01: %s || new: %s || sites %s" % (unit, i, where, x[:300], y[:300], cls[:8]))
    ok = tot_out == 0 and verdicts_same
    t = ("G-IDENT[G1] verdicts lay_v01 %s / new %s (same %s); differing sites in the zones %d (of them only in the A20 zones %d), outside %d; "
         "clauses differing only in unit-wide counts %d (A20.4 A20-IDENT: A19-IDENT re-based on lay_v01; zones = A19 zones + A20 G-G1-LOCAL zones)" % (
             {k: A[k][0] for k in sorted(A)}, {k: N[k][0] for k in sorted(N)}, verdicts_same, tot_in, in20, tot_out, unloc))
    return ok, t


A, N = lines(REF), lines(NEW)
ok, t = compare(A, N, "main")
print("CHECK A20-IDENT %s: %s" % ("PASS" if ok else "FAIL-AS-WRITTEN", t))
oks, ts = compare(A, A, "self", quiet=True)
print("SELF-CHECK lay_v01 vs lay_v01: %s: %s" % ("PASS" if oks else "FAIL", ts))
# control: move one NEW in-zone site (first site of a differing clause that is in a zone; else of any clause) to z 3.20
plant = None
for unit in sorted(N):
    if unit not in B: continue
    cn = clauses(N[unit][1])
    for i, y in enumerate(cn):
        for m in SITE.finditer(y):
            ss = sites(m.group(0))
            if ss and in_zone(unit, *ss[0]):
                z = ss[0][0]; txt = m.group(0); k = txt.find("%s" % repr(z)) if False else None
                zs = [g for g in m.groups() if g is not None]
                # the z field of the site text: the first numeric group equal to z (the (h, z, ...) form lists h first)
                zi = [j for j, g in enumerate(zs) if abs(float(g) - z) < 1e-12][0]
                parts = list(zs); parts[zi] = "3.20"
                new_txt = txt
                off = 0
                for j, g in enumerate(zs):
                    pos = new_txt.find(g, off)
                    if j == zi: new_txt = new_txt[:pos] + "3.20" + new_txt[pos + len(g):]; break
                    off = pos + len(g)
                cn2 = list(cn); cn2[i] = y.replace(txt, new_txt, 1)
                plant = (unit, i, txt, new_txt, "; ".join(cn2)); break
        if plant: break
    if plant: break
if plant:
    N2 = dict(N); N2[plant[0]] = (N[plant[0]][0], plant[4])
    okc, tc = compare(A, N2, "plant", quiet=True)
    print("CONTROL C-GIDENT-ZONE-PLANT-A20 (%s clause %d site %s -> %s) %s: %s" % (
        plant[0], plant[1], plant[2][:80], plant[3][:80],
        "fails the in-zone check as required: NEGATIVE CONTROL OK" if not okc else "PASSES -> CONTROL BROKEN",
        ("CHECK A20-IDENT FAIL-AS-WRITTEN: " if not okc else "CHECK A20-IDENT PASS: ") + tc))
else:
    print("CONTROL C-GIDENT-ZONE-PLANT-A20 PASSES -> CONTROL BROKEN: no in-zone site found to plant")
