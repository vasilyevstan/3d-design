"""N7 kit-21 gates on the all-plates file, each with negative controls. Exit 0 only if every gate PASSes and every
control FAILs as it must.
usage: kit21_check.py OUT.gcode.3mf [--p1 P1_SLICED.3mf] [--six]
GATE K-BYTES  every plate_N.gcode byte-equal (SHA-256) to its source plate (kit21_spec) and its stored md5 right;
              release identity: exactly N plates (+md5), no model objects/items, no external meshes.
GATE B0       P1 (default: published N6 P1 = tail fallback N6-P1-TF5), P2/P3 byte-equal to published c50f00ab; P5 (and P7)
              byte-equal to published N6 P4 (and P5), the shipped N6 table set; P4, P6 new (differ from published P4/P6)
              (P1 new too when --p1 is given); P4 = the reopened re-slice of u11b/p4 (N7 u11b final); P6 = run5 sha 50516a36 (peg proof: A4/A5 run5-vs-N6 evidence on the same byte pair).
GATE G-COST   per plate time, grams incl. purge, colour changes, slots; kit total <= 36:00:00 / 450.00 g / 4 slots;
              A5 P1 sub-cap vs published P1 (+0:30 / +5.5 g / +14 changes); A9 s6 P4 cap (<= 64 changes, <= 31.0 g, <= 2:35:00).
GATE G-SLOTS  (A9 5.7, C08) active AMS slots per plate from the packed slice metadata <filament id= color= used_g=>, consistent
              with the G-code (header '; filament:', T selects, per-slot grams) and the project (filament_colour[id-1]);
              the slot cap uses these slots (single-tool plates no longer read as [1]). Control: a fifth-slot mutant in the
              actual packed metadata (and activation) must FAIL."""
import sys, re, io, json, zipfile, hashlib, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[3]/"src/scripts")]
import kit21_spec as K
from c2_issue import plate_costs

p1, six, rest = K.args(sys.argv[1:])
out = Path(rest[0])
SPEC = K.plates(p1, six)
N = len(SPEC)
H = lambda b: hashlib.sha256(b).hexdigest()
pub = zipfile.ZipFile(K.PUB)
fails = []


def read_plate(path, o):
    with zipfile.ZipFile(path) as z:
        return z.read(f"Metadata/plate_{o}.gcode")


SRC = {n: read_plate(s, o) for n, (s, o, _) in SPEC.items()}


def identity(zo):
    names = zo.namelist()
    g = sorted(n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode", n))
    want = sorted(f"Metadata/plate_{k}.gcode" for k in range(1, N+1))
    model = zo.read("3D/3dmodel.model").decode()
    nobj, nitem = len(re.findall(r"<object\b", model)), len(re.findall(r"<item\b", model))
    ext = [n for n in names if n.startswith("3D/Objects/") or n.lower().endswith((".stl", ".obj", ".step"))]
    md5s = sorted(n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode\.md5", n))
    errs = []
    if g != want: errs.append(("plates", g))
    if md5s != sorted(w+".md5" for w in want): errs.append(("md5 members", md5s))
    if nobj or nitem: errs.append(("objects/items", nobj, nitem))
    if ext: errs.append(("external meshes", ext))
    return errs


def kbytes(path):
    with zipfile.ZipFile(path) as zo:
        bad = ["identity"] if identity(zo) else []
        for n in range(1, N+1):
            g = zo.read(f"Metadata/plate_{n}.gcode")
            md5 = zo.read(f"Metadata/plate_{n}.gcode.md5").decode().strip().upper()
            if H(g) != H(SRC[n]) or hashlib.md5(g).hexdigest().upper() != md5:
                bad.append(n)
    return bad


def rewrite(path, dst, plate, data=None, flip=False):
    with zipfile.ZipFile(path) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for i in zi.infolist():
            d = zi.read(i.filename)
            if i.filename == f"Metadata/plate_{plate}.gcode":
                if flip:
                    b = bytearray(d); b[len(b)//2] ^= 0x01; d = bytes(b)
                else:
                    d = data
                new = d
            zo.writestr(i, d)
    if not flip:                                     # recompute the stored md5 so only the bytes differ
        with zipfile.ZipFile(dst) as zi, zipfile.ZipFile(str(dst)+".2", "w", zipfile.ZIP_DEFLATED) as zo:
            for i in zi.infolist():
                d = zi.read(i.filename)
                if i.filename == f"Metadata/plate_{plate}.gcode.md5":
                    d = hashlib.md5(new).hexdigest().upper().encode()
                zo.writestr(i, d)
        Path(str(dst)+".2").replace(dst)
    assert zipfile.ZipFile(dst).testzip() is None


# ---- K-BYTES
bad = kbytes(out)
sha = H(out.read_bytes())
print(f"GATE K-BYTES {out.name}: {N} plates byte-equal to their sources (SHA-256 + stored md5), release identity "
      f"(N plates, 0 objects, 0 items, 0 external meshes): {'PASS' if not bad else 'FAIL ' + str(bad)} | sha256 {sha}", flush=True)
fails += [] if not bad else ["K-BYTES"]
res = []
with tempfile.TemporaryDirectory(dir=out.parent) as td:
    for p in (1, 4):
        f = Path(td)/f"flip{p}.gcode.3mf"; rewrite(out, f, p, flip=True); res.append(((p,), kbytes(f), [p]))
    alt1 = read_plate(K.T1R1_HELD, 1) if p1 is None else pub.read("Metadata/plate_1.gcode")
    f = Path(td)/"oldp1.gcode.3mf"; rewrite(out, f, 1, data=alt1); res.append(("held t1r1 P1" if p1 is None else "old P1", kbytes(f), [1]))
    f = Path(td)/"fb2p4.gcode.3mf"; rewrite(out, f, 4, data=read_plate(K.P4_SRC, 1)); res.append(("u11b/p4 pre-reopen P4", kbytes(f), [4]))
    f = Path(td)/"oldp4.gcode.3mf"; rewrite(out, f, 4, data=pub.read("Metadata/plate_4.gcode")); res.append(("old P4", kbytes(f), [4]))
ok = all(b == w for _, b, w in res)
print(f"{'NEGATIVE CONTROL OK' if ok else 'NEGATIVE CONTROL FAILED'} K-BYTES: one byte flipped in P1 / P4 (zip CRC valid), "
      f"{'held t1r1' if p1 is None else 'published N6'} P1 / published N6 P4 / pre-reopen u11b/p4 P4 bytes swapped in with md5 recomputed -> FAIL on {[(c, b) for c, b, _ in res]}", flush=True)
fails += [] if ok else ["K-BYTES control"]

# ---- B0
KEEP = ({1: 1} if p1 is None else {}) | {2: 2, 3: 3, 5: 4} | ({} if six else {7: 5})
NEW = ({} if p1 is None else {1: 1}) | {4: 4, 6: 6}
P4_REOPEN_SHA = H(read_plate(K.P4, 1))


def b0(get):
    bad = [n for n, o in KEEP.items() if H(get(n)) != H(pub.read(f"Metadata/plate_{o}.gcode"))]
    bad += [n for n, o in NEW.items() if H(get(n)) == H(pub.read(f"Metadata/plate_{o}.gcode"))]
    if H(get(6)) != K.P6_SHA:
        bad.append("P6 sha")
    if H(get(4)) != P4_REOPEN_SHA:
        bad.append("P4 not the reopened re-slice")
    return sorted(bad, key=str)


zo = zipfile.ZipFile(out)
real = lambda n: zo.read(f"Metadata/plate_{n}.gcode")
for n in range(1, N+1):
    s, o, t = SPEC[n]
    po = KEEP.get(n, NEW.get(n))
    print(f"  P{n} kit {H(real(n))[:8]}  published plate {po} {H(pub.read(f'Metadata/plate_{po}.gcode'))[:8]}  "
          f"({'kept' if n in KEEP else 'new'}) {t}", flush=True)
bad = b0(real)
print(f"GATE B0 {'P1 (= N6-P1-TF5)/' if p1 is None else ''}P2/P3 byte-equal to published c50f00ab, P5{'' if six else '/P7'} = published N6 P4{'' if six else '/P5'} "
      f"(N6 table set), {'' if p1 is None else 'P1/'}P4/P6 new, P4 = reopened u11b/p4 {P4_REOPEN_SHA[:8]}, P6 = run5 50516a36 (peg proof = the A4/A5 run5-vs-N6 evidence on the same byte pair, not 'equal to N6 P6'): {'PASS' if not bad else 'FAIL ' + str(bad)}", flush=True)
fails += [] if not bad else ["B0"]
res = []
for q in KEEP:
    def flip(n, q=q):
        b = bytearray(real(n))
        if n == q:
            b[len(b)//2] ^= 1
        return bytes(b)
    res.append((q, b0(flip) == [q]))
res.append(("P4 = published N6 P4", b0(lambda n: pub.read("Metadata/plate_4.gcode") if n == 4 else real(n)) == [4, "P4 not the reopened re-slice"]))
res.append(("P4 = pre-reopen u11b/p4", b0(lambda n: read_plate(K.P4_SRC, 1) if n == 4 else real(n)) == ["P4 not the reopened re-slice"]))
if p1 is None:
    res.append(("P1 = held t1r1", b0(lambda n: read_plate(K.T1R1_HELD, 1) if n == 1 else real(n)) == [1]))
res.append(("P6 off by one byte", "P6 sha" in b0(lambda n: real(n)[:-1] + bytes([real(n)[-1] ^ 1]) if n == 6 else real(n))))
ok = all(r for _, r in res)
print(f"{'NEGATIVE CONTROL OK' if ok else 'NEGATIVE CONTROL FAILED'} B0: one byte flipped in each kept plate, published P4 "
      f"or the pre-reopen u11b/p4 in place of the new P4, P6 off by one byte{', held t1r1 in place of P1' if p1 is None else ''} -> FAIL each: {res}", flush=True)
fails += [] if ok else ["B0 control"]

# ---- G-COST
rows, _ = plate_costs(out)
assert len(rows) == N
pubrows, _ = plate_costs(K.PUB)
CAP_S, CAP_G, CAP_SLOTS = 36*3600, 450.00, 4
fmt = lambda s: "%d:%02d:%02d" % (s//3600, s % 3600//60, s % 60)


def meta_slots(src):
    """A9 5.7: per plate active slots from slice_info <filament id color used_g> + consistency with G-code and project."""
    res = []
    with zipfile.ZipFile(src) as z:
        si = ET.fromstring(z.read("Metadata/slice_info.config"))
        cols = [c.upper() for c in json.loads(z.read("Metadata/project_settings.config"))["filament_colour"]]
        for j, pl in enumerate(si.findall("plate"), 1):
            fil = [(int(f.get("id")), f.get("color", "").upper(), float(f.get("used_g", 0))) for f in pl.findall("filament")]
            ms = sorted(i for i, c, g in fil if g > 0)
            raw = z.read(f"Metadata/plate_{j}.gcode")
            hd = re.search(rb"(?m)^; filament: ([\d,]+)\s*$", raw)
            gh = sorted(int(x) for x in hd[1].split(b",")) if hd else None
            ts = sorted({int(t)+1 for t in re.findall(rb"(?m)^T([0-9])\s*$", raw)})
            gr = [float(x) for x in re.search(rb"total filament weight \[g\]\s*:\s*([\d.,]+)", raw)[1].split(b",")]
            used = {i: g for i, c, g in fil}
            why = []
            if gh != ms:
                why.append("G-code header filament %s != metadata %s" % (gh, ms))
            if len(ms) > 1 and ts != ms:
                why.append("T selects %s != metadata %s" % (ts, ms))
            if len(ms) == 1 and ts not in ([], ms):
                why.append("single-tool plate selects %s" % ts)
            if len(gr) == len(ms):
                if any(abs(a-used[i]) > .011 for a, i in zip(gr, ms)):
                    why.append("grams %s != used_g %s" % (gr, [used[i] for i in ms]))
            elif len(gr) < max(ms or [0]) or sorted(k for k, v in enumerate(gr, 1) if v > 0) != ms:
                why.append("grams columns %s inconsistent with slots %s" % (gr, ms))
            for i, c, g in fil:
                if g > 0 and (i > len(cols) or cols[i-1] != c):
                    why.append("slot %d colour %s != project %s" % (i, c, cols[i-1] if i <= len(cols) else "none"))
            res.append(dict(plate=j, slots=ms, colours=[c for i, c, g in fil if g > 0], gcode_header=gh, selects=ts, grams=gr, why=why))
    return res


def slots(r):
    return set(r["meta_slots"])


META = meta_slots(out)
for r, m in zip(rows, META):
    r["meta_slots"] = m["slots"]
for m in META:
    print(f"SLOTS P{m['plate']} metadata {m['slots']} {m['colours']} | G-code header {m['gcode_header']} selects {m['selects'] or 'none'} "
          f"grams {m['grams']} | project colours match: {'OK' if not m['why'] else 'MISMATCH ' + str(m['why'])}", flush=True)
sbad = [m["plate"] for m in META if m["why"]]
print(f"GATE G-SLOTS (A9 5.7) metadata-based active slots, consistent with G-code and project on {len(META)} plates: "
      f"{'PASS' if not sbad else 'FAIL ' + str(sbad)}", flush=True)
fails += [] if not sbad else ["G-SLOTS"]


def cost_gate(rs, label=""):
    s = sum(r["seconds"] for r in rs); g = round(sum(r["grams"] for r in rs), 2); c = sum(r["transitions"] for r in rs)
    sl = set().union(*(slots(r) for r in rs))
    ok = s <= CAP_S and g <= CAP_G and len(sl) <= CAP_SLOTS
    return ok, s, g, c, sl


table = ["| Plate | Source | Time | Grams incl. purge | Colour changes | Slots |", "|---|---|---|---|---|---|"]
for n, r in enumerate(rows, 1):
    s, o, t = SPEC[n]
    table.append(f"| P{n} {t} | `{s.parent.name}/{s.name}` plate {o} | {r['time']} | {r['grams']:.2f} | {r['transitions']} | {sorted(slots(r))} |")
    print(f"PLATE P{n} {t}: {r['time']} {r['grams']:.2f} g {r['transitions']} colour changes slots {sorted(slots(r))}", flush=True)
ok, s, g, c, sl = cost_gate(rows)
table.append(f"| **Kit** | {N} plates | **{fmt(s)}** | **{g:.2f}** | **{c}** | **{sorted(sl)}** |")
print(f"GATE G-COST kit {fmt(s)} {g:.2f} g {c} colour changes {len(sl)} slots {sorted(sl)} (caps 36:00:00 / 450.00 g / 4 slots; "
      f"margin {fmt(CAP_S - s)} / {CAP_G - g:.2f} g) -> {'PASS' if ok else 'FAIL'}", flush=True)
fails += [] if ok else ["G-COST"]
d_s = rows[0]["seconds"] - pubrows[0]["seconds"]; d_g = rows[0]["grams"] - pubrows[0]["grams"]; d_c = rows[0]["transitions"] - pubrows[0]["transitions"]
p1ok = d_s <= 30*60 and d_g <= 5.5 + 1e-9 and d_c <= 14
print(f"GATE G-COST P1 sub-cap (A5 2.3) vs published N6 P1 {pubrows[0]['time']} {pubrows[0]['grams']:.2f} g {pubrows[0]['transitions']}: "
      f"+{fmt(d_s)} {d_g:+.2f} g {d_c:+d} changes (caps +0:30:00 / +5.50 g / +14) -> {'PASS' if p1ok else 'FAIL'}", flush=True)
fails += [] if p1ok else ["G-COST P1"]
r4 = rows[3]
p4cap = lambda r: r["transitions"] <= 64 and r["grams"] <= 31.0 + 1e-9 and r["seconds"] <= 9300
p4ok = p4cap(r4)
print(f"GATE G-COST P4 cap (A9 s6): {r4['time']} {r4['grams']:.2f} g {r4['transitions']} changes (caps 2:35:00 / 31.00 g / 64) -> {'PASS' if p4ok else 'FAIL'}", flush=True)
fails += [] if p4ok else ["G-COST P4"]
p4c = [("P4 with 65 colour changes", p4cap(dict(r4, transitions=65))), ("P4 at 31.01 g", p4cap(dict(r4, grams=31.01))), ("P4 at 2:35:01", p4cap(dict(r4, seconds=9301)))]
print(f"{'NEGATIVE CONTROL OK' if not any(v for _, v in p4c) else 'NEGATIVE CONTROL FAILED'} G-COST P4 cap: "
      + "; ".join(f"{n} -> {'PASS' if v else 'FAIL'}" for n, v in p4c), flush=True)
fails += [] if not any(v for _, v in p4c) else ["G-COST P4 control"]


def phantom(seconds=0, grams=0., slot=None):
    sg = [0.]*5
    if slot:
        sg[slot-1] = 0.01
    else:
        sg[0] = grams
    return dict(seconds=seconds, grams=grams, transitions=0, spool_grams=sg, time="phantom", meta_slots=[slot or 1])


def mutant5(src, plate, activate):
    """A9 5.7 control: the actual packed kit with a fifth slot added to `plate` in slice_info (<filament id=5 used_g=0.01>, the
    four reported grams columns kept); activate=True also names slot 5 in that plate's G-code header (activation)."""
    zin = zipfile.ZipFile(src); buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            b = zin.read(it.filename)
            if it.filename == "Metadata/slice_info.config":
                t = b.decode(); k = [m.start() for m in re.finditer(r"<plate>", t)][plate-1]
                e = t.index("</plate>", k); f0 = re.search(r"<filament [^>]*/>", t[k:e])[0]
                f5 = re.sub(r'id="\d+"', 'id="5"', re.sub(r'used_g="[\d.]+"', 'used_g="0.01"', re.sub(r'color="[^"]*"', 'color="#00FF00"', f0)))
                b = (t[:e] + f5 + "\n" + t[e:]).encode()
            elif activate and it.filename == f"Metadata/plate_{plate}.gcode":
                b = re.sub(rb"(?m)^(; filament: [\d,]+)", lambda m: m.group(1) + b",5", b, count=1)
            zo.writestr(it, b)
    buf.seek(0)
    return buf


ctl = [("+10 g phantom plate", rows + [phantom(grams=10.)], g + 10 > CAP_G),
       (f"phantom plate to 450.01 g (+{CAP_G - g + 0.01:.2f} g)", rows + [phantom(grams=round(CAP_G - g + 0.01, 2))], True),
       ("phantom plate to 36:00:01", rows + [phantom(seconds=CAP_S - s + 1)], True),
       ("a fifth slot", rows + [phantom(slot=5)], True)]
res = []
for name, rs, must_fail in ctl:
    r_ok = cost_gate(rs)[0]
    res.append((name, "FAIL" if not r_ok else "PASS", "must FAIL" if must_fail else "margin > 10 g: not discriminating"))
cok = all((r == "FAIL") == (m == "must FAIL") for _, r, m in res)
print(f"{'NEGATIVE CONTROL OK' if cok else 'NEGATIVE CONTROL FAILED'} G-COST: {res}", flush=True)
p1c = (rows[0]["seconds"] - pubrows[0]["seconds"] <= 30*60) and (rows[0]["grams"] + 5.51 - pubrows[0]["grams"] <= 5.5)
print(f"{'NEGATIVE CONTROL OK' if not p1c else 'NEGATIVE CONTROL FAILED'} G-COST P1 sub-cap: P1 + 5.51 g -> {'PASS' if p1c else 'FAIL'}", flush=True)
cok = cok and not p1c
mres = []
for act in (False, True):
    mm = meta_slots(mutant5(out, 6, act))
    mrows = [dict(r, meta_slots=m["slots"]) for r, m in zip(rows, mm)]
    cap_ok = cost_gate(mrows)[0]; m6 = mm[5]
    mres.append(("P6 + slot 5 in packed metadata" + (" and G-code header" if act else ""), sorted(set().union(*(set(m["slots"]) for m in mm))),
                 "cap " + ("PASS" if cap_ok else "FAIL"), "G-SLOTS " + ("FAIL" if m6["why"] else "PASS")))
    cok = cok and not cap_ok
m5 = all(r[2] == "cap FAIL" for r in mres)
print(f"{'NEGATIVE CONTROL OK' if m5 else 'NEGATIVE CONTROL FAILED'} G-COST/G-SLOTS fifth-slot mutant (A9 5.7, actual packed metadata, four grams columns kept): {mres}", flush=True)
fails += [] if cok else ["G-COST control"]
OUTD = Path(__import__("os").environ.get("KIT19_OUTDIR", out.parent)); OUTD.mkdir(parents=True, exist_ok=True)
Path(OUTD/"g-cost.md").write_text("\n".join(table) + "\n")
json.dump(dict(file=out.name, sha256=sha, p1=str(p1), plates={n: dict(source=str(SPEC[n][0]), plate=SPEC[n][1], title=SPEC[n][2],
          gcode_sha256=H(real(n)), time=rows[n-1]["time"], seconds=rows[n-1]["seconds"], grams=rows[n-1]["grams"],
          transitions=rows[n-1]["transitions"], slots=sorted(slots(rows[n-1]))) for n in SPEC},
          total=dict(time=fmt(s), seconds=s, grams=g, transitions=c, slots=sorted(sl)), fails=fails),
          open(OUTD/"kit21.json", "w"), indent=1)
print("KIT19", "PASS" if not fails else "FAIL " + str(fails), flush=True)
sys.exit(0 if not fails else 1)
