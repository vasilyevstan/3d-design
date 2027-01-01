#!/usr/bin/env python3
"""A19.3 'G-IDENT ... with differences only in the zones': clause-by-clause diff of the G-IDENT[G1] lines of lay_c and
lay_v01 (reader unchanged), each differing clause's (z, (u, v)) sites classified against the G-G1-LOCAL zones in the unit
frame: c994 land footprints ub_f / ub_h, |v| <= 1.82, dilated 0.50 in u and v, z >= 4.25 (a19_v01.py definition).
Light reader (text only). Usage: a19_gident_diff.py REF_LAY NEW_LAY REF_RUN"""
import hashlib, json, re, sys
from pathlib import Path

REF, NEW, RUN = (Path(a) for a in sys.argv[1:4])
DIL, VZ, ZMIN = 0.50, 1.82, 4.25
print("INFO a19_gident_diff.py sha256 %s; REF %s NEW %s zones from %s/build.json" % (
    hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12], REF, NEW, RUN))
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


def in_zone(unit, z, u, v):
    if z < ZMIN - 1e-9: return False
    ln = B[unit]["lands"]
    return any(ln[k][0] - DIL <= u <= ln[k][2] + DIL and abs(v) <= VZ + DIL for k in ("over", "hang"))


A, N = lines(REF), lines(NEW)
tot_in = tot_out = 0
tot_unloc = [0]
verdicts_same = all(A[k][0] == N[k][0] for k in A) and set(A) == set(N)
for unit in sorted(A):
    ca, cn = clauses(A[unit][1]), clauses(N[unit][1])
    if len(ca) != len(cn):
        print("INFO %s clause count differs %d / %d" % (unit, len(ca), len(cn))); continue
    for i, (x, y) in enumerate(zip(ca, cn)):
        if x == y: continue
        s_new = [s for s in sites(y) if s not in sites(x)]
        s_old = [s for s in sites(x) if s not in sites(y)]
        sv = s_new + s_old
        cls = [("IN" if (unit in B and in_zone(unit, *s)) else "OUT", s) for s in sv]
        zn, zo = zsites(y), zsites(x)
        cls += [("OUT(z<4.25)" if z < ZMIN else "Z-ONLY", (z,)) for z in [z for z in zn if z not in zo] + [z for z in zo if z not in zn]]
        nin = sum(c == "IN" for c, _ in cls); nout = sum(c.startswith("OUT") for c, _ in cls)
        sv = cls
        tot_in += nin; tot_out += nout
        where = "OUTSIDE" if nout else ("in-zone" if nin else "unlocalised (unit-wide count only; sites unchanged)")
        tot_unloc[0] += (not nout and not nin)
        print("DIFF %s clause %d [%s]: lay_c: %s || lay_v01: %s || sites %s" % (
            unit, i, where, x[:300], y[:300], cls[:8]))
ok_sites = tot_out == 0
print("CHECK A19-GIDENT-ZONES %s: G-IDENT[G1] verdicts lay_c %s / lay_v01 %s (same %s); differing sites in the zones %d, outside %d; clauses differing only in unit-wide counts %d "
      "(A19.3 'G-IDENT with differences only in the zones'; zones as G-G1-LOCAL)" % (
          "PASS" if (ok_sites and verdicts_same) else "FAIL-AS-WRITTEN",
          {k: A[k][0] for k in sorted(A)}, {k: N[k][0] for k in sorted(N)}, verdicts_same, tot_in, tot_out, tot_unloc[0]))
