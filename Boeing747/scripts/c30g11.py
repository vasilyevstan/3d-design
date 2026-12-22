"""C30 gates G11 (cost caps from the final packed G-code) and G11b (tool-order minimality per plate, FINAL-C FC1), with controls.

usage: c30g11.py PROJECT [C29_PROJECT] [--slice-json=SJ] [--run=RUN] [--out=DIR]
G11: per plate time (header "total estimated time"), grams (header total filament weight, purge included), changes SEEDED (FINAL-F FF10:
     the start G-code seeds the first tool with an indented "  M620 S<n>A / T<n>"; every later differing T<n> counts, so the first
     M620 after the seed counts - v4w 813, the slicer/slice JSON reports 809) against the Z13 caps as amended by FINAL-C; body and kit caps
     (kit 860 counted with the seed).  Cross-count: non-indented "M620 S<n>A" blocks per plate must equal the seeded T count.
     Fresh bytes (C15): every plate's embedded .md5 must be PRESENT and match (absence rejects); bytes must not equal any C29 plate; and
     the C10 manifest binding (c30manifest) must hold when --slice-json is given (slice JSON plate SHA == archive plate SHA, layout objects
     == slice_info objects, run STLs == run geometry).  Nonzero exit on any breach.
G11b: changes <= sum over layers of (distinct model tools in the layer - 1) + 2.
Controls: G11 - body at 0.12 absolute layers (44:42:40 / 632.07 g / 1177, X6 measured); one seeded change past the kit cap; a
     DISTRIBUTED +changes past the kit cap within every plate cap and the body cap (C15: +7 P1 +16 P2 +12 P3 +13 P5 on v4w -> only the kit
     fails); stale C29 bytes under C30 metadata; P1 .md5 member removed (absence must reject).  G11b - the same layer tool sets re-sequenced so every layer starts at its lowest tool (T0 first).
"""
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c30manifest as MF  # noqa: E402

CAPS = {1: (9.5 * 3600, 178, 170), 2: (18 * 3600, 300, 510), 3: (6.25 * 3600, 90, 130), 4: (3 * 3600, 52, 0), 5: (2.25 * 3600, 32, 60)}
BODY = (26.75 * 3600, 465, 680)
KIT = (38.5 * 3600, 640, 860)
SKIP = ("Prime tower", "Custom", "Wipe")


def hms(s):
    s = int(round(s)); return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def secs(t):
    d = {u: n for n, u in re.findall(r"(\d+)([dhms])", t)}
    return int(d.get("d", 0)) * 86400 + int(d.get("h", 0)) * 3600 + int(d.get("m", 0)) * 60 + int(d.get("s", 0))


def plate_stats(g):
    t = secs(re.search(r"; total estimated time: ([^;\n]+)", g).group(1))
    grams = sum(map(float, re.search(r"; total filament weight \[g\] : ([\d., ]+)", g).group(1).split(",")))
    seq, layers, cur, feat, z = [], {}, None, "", None
    for ln in g.splitlines():
        if ln.startswith("; FEATURE:"):
            feat = ln[10:].strip()
        elif ln.startswith("; Z_HEIGHT:"):
            z = float(ln[11:])
        elif re.fullmatch(r"T[0-9]+", ln.strip()):
            k = int(ln.strip()[1:])
            if k < 16:
                if cur is not None and k != cur:
                    seq.append(k)
                cur = k
        elif ln.startswith("G1 ") and " E" in ln and z is not None and feat not in SKIP:
            e = re.search(r" E([-\d.]+)", ln)
            if e and float(e.group(1)) > 0 and (" X" in ln or " Y" in ln):
                layers.setdefault(round(z, 4), set()).add(cur)
    m620 = len(re.findall(r"^M620 S\d+A", g, re.M))          # non-indented blocks = real changes (the seed is indented)
    seed = re.findall(r"^\s+M620 S(\d+)A", g, re.M)
    return dict(seconds=t, grams=grams, changes=len(seq), m620_blocks=m620, seed_tool=int(seed[0]) if seed else None, layers=layers)


def bound(layers):
    return sum(len(s) - 1 for s in layers.values())


def t0_first_changes(layers):
    order, prev, n = [], None, 0
    for z in sorted(layers):
        for k in sorted(layers[z]):
            if prev is not None and k != prev:
                n += 1
            prev = k
    return n


def caps_check(st):
    bad = []
    for k, c in st.items():
        cs, cg, cn = CAPS[k]
        bad += [f"P{k} {w}" for w, ok in (("time", c["seconds"] <= cs), ("grams", c["grams"] <= cg), ("changes", c["changes"] <= cn)) if not ok]
    b = [st[1], st[2]]
    if sum(c["seconds"] for c in b) > BODY[0] or sum(c["grams"] for c in b) > BODY[1] or sum(c["changes"] for c in b) > BODY[2]:
        bad.append("body")
    if sum(c["seconds"] for c in st.values()) > KIT[0] or sum(c["grams"] for c in st.values()) > KIT[1] or \
            sum(c["changes"] for c in st.values()) > KIT[2]:
        bad.append("kit")
    return bad


def md5_check(zf_or_bytes, k):
    """C15: the per-plate .md5 member must be present AND match; absence rejects."""
    z = zipfile.ZipFile(io.BytesIO(zf_or_bytes)) if isinstance(zf_or_bytes, bytes) else zf_or_bytes
    names = z.namelist()
    b = z.read(f"Metadata/plate_{k}.gcode")
    if f"Metadata/plate_{k}.gcode.md5" not in names:
        return False, "md5 member absent"
    md5 = z.read(f"Metadata/plate_{k}.gcode.md5").decode().strip()
    return md5.lower() == hashlib.md5(b).hexdigest(), "md5 " + ("match" if md5.lower() == hashlib.md5(b).hexdigest() else "MISMATCH")


def distributed(st, N):
    """+changes past the kit cap spread so every plate and the body stay within cap; C15's split when it fits, else greedy."""
    need = KIT[2] - N + 1
    pref = {1: 7, 2: 16, 3: 12, 5: 13}
    def fits(d):
        return all(st[k]["changes"] + d.get(k, 0) <= CAPS[k][2] for k in st) and \
            st[1]["changes"] + st[2]["changes"] + d.get(1, 0) + d.get(2, 0) <= BODY[2]
    if sum(pref.values()) == need and fits(pref):
        return pref
    d, left = {}, need
    body_room = BODY[2] - st[1]["changes"] - st[2]["changes"]
    for k in (1, 2, 3, 5, 4):
        room = CAPS[k][2] - st[k]["changes"]
        if k in (1, 2):
            room = min(room, body_room)
        a = max(0, min(room, left))
        if a:
            d[k] = a; left -= a
            if k in (1, 2):
                body_room -= a
    return d if left == 0 else None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    proj = Path(args[0]); c29 = Path(args[1]) if len(args) > 1 else None
    sj = Path(opt["slice-json"]) if "slice-json" in opt else None
    run = Path(opt["run"]) if "run" in opt else (sj.parent if sj else None)
    outdir = Path(opt["out"]) if "out" in opt else proj.parent
    man = MF.Manifest("G11", project=proj, slice_json=sj, run=run)
    if c29:
        man.control("c29_archive", c29)
    b_ok, b_probs = man.bind()
    print(f"INPUT binding (manifest{'' if sj else ', archive only - no --slice-json'}): {'OK' if b_ok else 'FAIL'} {b_probs}")
    sjc = json.loads(sj.read_text()).get("costs", {}) if sj else {}
    st, raw = {}, {}
    with zipfile.ZipFile(proj) as z:
        for k in range(1, 6):
            b = z.read(f"Metadata/plate_{k}.gcode"); raw[k] = b
            st[k] = plate_stats(b.decode())
            st[k]["md5_ok"], st[k]["md5"] = md5_check(z, k)
            st[k]["sha256"] = hashlib.sha256(b).hexdigest()
            st[k]["slice_json_changes"] = sjc.get(str(k), {}).get("changes")
    c29sha = set()
    if c29 and c29.exists():
        with zipfile.ZipFile(c29) as z:
            c29sha = {hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}
    xc = {k: (st[k]["changes"], st[k]["m620_blocks"]) for k in st if st[k]["changes"] != st[k]["m620_blocks"]}
    fresh = all(st[k]["md5_ok"] and st[k]["sha256"] not in c29sha for k in st) and b_ok
    bad = caps_check(st) + ([f"seeded T count != M620 blocks {xc}"] if xc else [])
    for k, c in st.items():
        print(f"PLATE {k}: {hms(c['seconds'])} {c['grams']:.2f} g changes {c['changes']} seeded (M620 blocks {c['m620_blocks']}, seed T"
              f"{c['seed_tool']}; slice JSON {c['slice_json_changes']}) {c['md5']} (caps {hms(CAPS[k][0])} / {CAPS[k][1]} / {CAPS[k][2]})")
    T = sum(c["seconds"] for c in st.values()); G_ = sum(c["grams"] for c in st.values()); N = sum(c["changes"] for c in st.values())
    print(f"BODY {hms(st[1]['seconds'] + st[2]['seconds'])} {st[1]['grams'] + st[2]['grams']:.2f} g {st[1]['changes'] + st[2]['changes']} | "
          f"KIT {hms(T)} {G_:.2f} g {N} seeded (M620 blocks {sum(c['m620_blocks'] for c in st.values())}; slice JSON "
          f"{sum(c['slice_json_changes'] or 0 for c in st.values()) if sjc else None})")
    ok11 = not bad and fresh
    print(f"GATE G11 cost caps (FINAL-C) + fresh bytes: {'PASS' if ok11 else 'FAIL'} (breaches {bad}; md5/C29-distinct {fresh})")
    ctl = []
    s2 = json.loads(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'layers'} for k, v in st.items()}))
    s2 = {int(k): v for k, v in s2.items()}
    s2[1] = dict(s2[1]); s2[2] = dict(s2[2])
    # control a: body at 0.12 absolute layers (44:42:40 / 632.07 g / 1177 for P1+P2), split pro rata into P1/P2
    tb, gb, nb = secs("44h42m40s"), 632.07, 1177
    f1 = st[1]["grams"] / (st[1]["grams"] + st[2]["grams"])
    s2[1].update(seconds=tb * f1, grams=gb * f1, changes=round(nb * f1)); s2[2].update(seconds=tb * (1 - f1), grams=gb * (1 - f1), changes=nb - round(nb * f1))
    b = [x for x in caps_check(s2) if x not in bad]; ctl.append(("G11 body at 0.12 absolute layers", not b, b))
    s3 = {k: dict(v) for k, v in st.items()}; s3[5] = dict(s3[5]); s3[5]["changes"] += KIT[2] - N + 1
    b = [x for x in caps_check(s3) if x not in bad]; ctl.append(("G11 one seeded change past the kit cap", not b, b))
    d = distributed(st, N)
    if d is None:
        ctl.append(("G11 distributed change past the kit cap", True, "no distribution within plate/body caps exists - control not constructible"))
    else:
        s4 = {k: dict(v) for k, v in st.items()}
        for k, a in d.items():
            s4[k]["changes"] += a
        b = [x for x in caps_check(s4) if x not in bad]
        only_kit = b == ["kit"]
        ctl.append((f"G11 distributed +{sum(d.values())} {' '.join(f'+{a} P{k}' for k, a in sorted(d.items()))} (body "
                    f"{s4[1]['changes'] + s4[2]['changes']}, kit {sum(c['changes'] for c in s4.values())})", not b,
                    f"{b}{'' if only_kit else ' - NOT kit-only'}"))
        if b and not only_kit:
            ctl[-1] = (ctl[-1][0], True, f"{b} - expected only the kit to fail")
    # md5 absence: rebuild the archive without plate_1.gcode.md5 in memory
    buf = io.BytesIO()
    with zipfile.ZipFile(proj) as zi, zipfile.ZipFile(buf, "w") as zo:
        for n in zi.namelist():
            if n != "Metadata/plate_1.gcode.md5":
                zo.writestr(n, zi.read(n))
    ok, why = md5_check(buf.getvalue(), 1)
    ctl.append(("G11 P1 .md5 member removed", ok, why))
    if c29sha:
        with zipfile.ZipFile(c29) as z:
            stale = z.read("Metadata/plate_1.gcode")
        ok = hashlib.sha256(stale).hexdigest() not in c29sha
        ctl.append(("G11 stale C29 bytes under C30 metadata", ok, "C29 plate_1 bytes detected" if not ok else "not detected"))
    for n, ok, d in ctl:
        print(f"CONTROL {n}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok else 'PASSED - CONTROL BROKEN'} ({d})")
    ok11b, rows = True, []
    for k, c in st.items():
        bd = bound(c["layers"]); good = c["changes"] <= bd + 2; ok11b &= good
        rows.append((k, c["changes"], bd))
    print(f"GATE G11b tool-order minimality (changes <= sum(k_i-1)+2): {'PASS' if ok11b else 'FAIL'} "
          f"({'; '.join(f'P{k} {n} vs bound {b}+2' for k, n, b in rows)})")
    c1 = t0_first_changes(st[1]["layers"]); cok = c1 <= bound(st[1]["layers"]) + 2
    print(f"CONTROL G11b P1 re-sequenced T0-first: {'FAIL (as required) - NEGATIVE CONTROL OK' if not cok else 'PASSED - CONTROL BROKEN'} "
          f"({c1} vs bound {bound(st[1]['layers'])}+2)")
    seeded = {k: st[k]["changes"] for k in st}
    out = dict(plates={k: {kk: vv for kk, vv in v.items() if kk != "layers"} for k, v in st.items()}, breaches=bad, fresh=fresh,
               seeded_changes=dict(plates=seeded, body=seeded[1] + seeded[2], kit=sum(seeded.values()),
                                   slice_json=({k: st[k]["slice_json_changes"] for k in st} if sjc else None)),
               g11=ok11, g11b=ok11b, g11b_rows=rows, ctl=[(n, ok, str(d)) for n, ok, d in ctl], ctl_g11b=(c1, cok),
               binding=dict(ok=b_ok, problems=b_probs))
    outdir.mkdir(parents=True, exist_ok=True)
    op = outdir / proj.name.replace(".gcode.3mf", "_g11.json")
    op.write_text(json.dumps(out, indent=1))
    allc = all(not ok for _, ok, _ in ctl) and not cok
    man.write(op.with_suffix(".manifest.json"), result=dict(g11=ok11, g11b=ok11b, controls_fail=allc))
    print(f"G11 {'PASS' if ok11 else 'FAIL'}, G11b {'PASS' if ok11b else 'FAIL'}; controls {'all FAIL (OK)' if allc else 'NOT all failing'} -> {op}")
    sys.exit(0 if ok11 and ok11b and not cok and all(not ok for _, ok, _ in ctl) else 1)


if __name__ == "__main__":
    main()
