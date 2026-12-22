"""C31 FINAL-J J-7 colour-change count: ONE canonical rule (c30slice_lib.colour_changes / header()['changes']).

usage: c31m620.py OUT_JSON P5.gcode.3mf PJT.gcode.3mf [P3.gcode.3mf] [HELD_KIT.gcode.3mf]

Rule: lines matching ^\\s*M620 S([0-3])A strictly between "; MACHINE_START_GCODE_END" and the end G-code, each counted only when
its slot differs from the loaded slot; the loaded slot starts as the last start-G-code load.  raw_m620 (whole file) and unload
(M620 S65535) are INFO.

Gates
  M620-FIXTURE  the canonical parser reads 3 on the synthetic fixture (2 start loads, 3 in-print changes, 1 same-slot reload,
                S65535).
  M620-P5       P5 changes == 44 (FINAL-J1) and <= cap 50.
  M620-PJT      PJ-T31 changes == 0 (cap 0).
Controls (must FAIL)
  - whole-file parser on the fixture (reads 6); in-print loads without the slot-change test (4); first in-print change dropped,
    43-style (2);
  - the P5 cap/doc gate fed 43, and fed 46.
INFO: P3 prototype and the HELD plates read from their archive bytes (C30 v4w kit, plates 1-4) with the same parser.
"""
import json
import re
import sys
import zipfile
import hashlib
import os
from pathlib import Path

import c30slice_lib as L

P5_EXPECT, P5_CAP, PJT_CAP = 44, 50, 0
FAILS, BAD = [], []

FIXTURE = """; HEADER_BLOCK_START
; HEADER_BLOCK_END
  M620 S0A   ; start load 1
  T0
  M621 S0A
  M620 S0A   ; start load 2 (loaded slot 0)
  T0
; MACHINE_START_GCODE_END
; Z_HEIGHT: 0.2
M620 S3A
T3
; Z_HEIGHT: 0.36
M620 S3A
T3
M620 S1A
T1
; Z_HEIGHT: 0.52
M620 S0A
T0
; MACHINE_END_GCODE_START
M620 S65535
"""
FIXTURE_EXPECT = 3


def gate(name, ok, val):
    print(f"GATE {name}: {'PASS' if ok else 'FAIL'} {val}", flush=True)
    if not ok:
        FAILS.append(name)
    return ok


def control(name, gate_ok, val):
    print(f"CONTROL {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if not gate_ok else 'BROKEN (gate PASSES)'} {val}", flush=True)
    if gate_ok:
        BAD.append(name)


def whole_file(g):
    return len(L.M620_LOAD.findall(g))


def in_print_no_slot_test(g):
    s = g.find("; MACHINE_START_GCODE_END"); e = g.find("; MACHINE_END_GCODE_START", s)
    return len(L.M620_LOAD.findall(g[s:e if e >= 0 else len(g)]))


def first_dropped(g):
    """43-style: the first in-print load is treated as an initial load."""
    s = g.find("; MACHINE_START_GCODE_END"); e = g.find("; MACHINE_END_GCODE_START", s)
    ks = [int(k) for k in L.M620_LOAD.findall(g[s:e if e >= 0 else len(g)])]
    return sum(a != b for a, b in zip(ks, ks[1:]))


def plate(path, k=None):
    with zipfile.ZipFile(path) as z:
        if k is None:   # single-plate files: the one plate G-code present
            ps = [s for s in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", s)]
            assert len(ps) == 1, f"{path}: {ps}"
            g = z.read(ps[0]).decode()
        else:
            g = z.read(f"Metadata/plate_{k}.gcode").decode()
    h = L.header(g)
    return {kk: h[kk] for kk in ("hms", "seconds", "grams", "changes", "raw_m620", "unload", "t_seq_changes", "layers", "sha256")}


def p5_cap_gate(n):
    return n == P5_EXPECT and n <= P5_CAP


def main():
    out = Path(sys.argv[1]); p5, pjt = Path(sys.argv[2]), Path(sys.argv[3])
    p3 = Path(sys.argv[4]) if len(sys.argv) > 4 else None
    held = Path(sys.argv[5]) if len(sys.argv) > 5 else None
    R = dict(gate="J-7 M620 canonical", manifest_sha256=os.environ.get("C31_CASE_SHA"),
             lib_sha256=hashlib.sha256(Path(L.__file__).read_bytes()).hexdigest())
    n, raw, unl = L.colour_changes(FIXTURE)
    R["fixture"] = dict(changes=n, raw=raw, unload=unl)
    gate(f"M620-FIXTURE canonical parser reads {FIXTURE_EXPECT} on the synthetic fixture", n == FIXTURE_EXPECT,
         f"changes {n} (raw {raw}, unload {unl})")
    for nm, fn in (("whole-file parser", whole_file), ("in-print loads, no slot-change test", in_print_no_slot_test),
                   ("first in-print change dropped (43-style)", first_dropped)):
        v = fn(FIXTURE)
        control(f"M620-FIXTURE {nm}", v == FIXTURE_EXPECT, f"reads {v}")
    c5 = plate(p5); R["P5"] = dict(c5, path=str(p5))
    gate(f"M620-P5 changes == {P5_EXPECT} (cap {P5_CAP})", p5_cap_gate(c5["changes"]),
         f"{c5['changes']} (raw_m620 {c5['raw_m620']}, unload {c5['unload']}, T-seq {c5['t_seq_changes']}) {c5['hms']} {c5['grams']} g "
         f"sha {c5['sha256'][:12]}")
    for v in (43, 46):
        control(f"M620-P5 cap/doc gate fed {v}", p5_cap_gate(v), v)
    cj = plate(pjt); R["PJT"] = dict(cj, path=str(pjt))
    gate(f"M620-PJT changes == {PJT_CAP}", cj["changes"] == PJT_CAP, f"{cj['changes']} (raw {cj['raw_m620']}) {cj['hms']} {cj['grams']} g")
    if p3:
        c3 = plate(p3); R["P3_prototype"] = dict(c3, path=str(p3))
        print(f"INFO M620 P3 prototype (not archived): {c3['changes']} (raw {c3['raw_m620']}, unload {c3['unload']}, "
              f"T-seq {c3['t_seq_changes']}) {c3['hms']} {c3['grams']} g", flush=True)
    if held:
        R["HELD"] = {}
        with zipfile.ZipFile(held) as z:
            ks = sorted(int(re.search(r"plate_(\d+)", s)[1]) for s in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", s))
        for k in ks:
            c = plate(held, k); R["HELD"][k] = c
            print(f"INFO M620 HELD plate {k} (archive {held.name}): {c['changes']} (raw {c['raw_m620']}, unload {c['unload']}, "
                  f"T-seq {c['t_seq_changes']}) {c['hms']} {c['grams']} g", flush=True)
    R.update(fails=FAILS, controls_broken=BAD, result="PASS" if not FAILS and not BAD else "FAIL")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(R, indent=1))
    print(f"SUMMARY c31m620: gate fails {len(FAILS)}, controls passing (BAD) {len(BAD)} -> {R['result']}", flush=True)
    sys.exit(0 if R["result"] == "PASS" else 1)


if __name__ == "__main__":
    main()
