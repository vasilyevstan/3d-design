"""N12 pre-kit PRINT SET (stand-env python), the stand-in for the final kit until it lands:
  PY mk_printset_n12.py --stand DIR --p3 kit-b18|SLICED.3mf[:PLATE] --out DIR
Builds a kit-style print-frame STL dir (<part>-<slot>.stl + parts.tsv + SHA256SUMS + handoff-printset.txt) from the deposits:
  P1F, P1A, P2, C1 (and P3 when --p3 kit-b18) = byte copies of n11/air/a3/stl-b18 (kit-b18, R6 BYTE-ID);
  G1W = byte copies of stl-b18 (e1 plate 1 gcode a6b8766a = kit-b18 plate 5, same bytes), re-checked against the e1 plate gcode;
  G1A = extracted from n12/gear/e1/prod/sliced.3mf plate 2 (deposited a422e370; the 8 changed alloy bogies + unchanged parts);
  P0  = extracted from n12/gear/p0/p0n12/sliced.3mf (deposited bdb49cff; not a display object);
  STAND = Stand-1.stl extracted from <stand>/sliced.3mf plate 1;
  P3 (--p3 SLICED.3mf[:PLATE]) = extracted from that plate (names must equal the kit-b18 P3 names).
Extraction = the plate's meshes as the slicer holds them (3D/Objects/*.model, component then build-item transform = plate frame), one
STL per part volume, named <source_file stem>-<slot> (white 1, charcoal 2, alloy 3, red 4). The extractor is validated on kit-b18 first:
the d9 sliced.3mf plate 2 and the s3c stand sliced.3mf must reproduce stl-b18 G1A / Stand-1 facet for facet (EXTRACT-CHECK), and a
control (e1 G1A plate vs stl-b18) must differ (NEGATIVE CONTROL OK).
handoff-printset.txt = 'printset <rel SHA256SUMS> sha256 <64>', the six kit-b18 airframe body-frame rows verbatim, the stand-body row,
and one '<plate> sliced: <3mf> sha256 <64> (plate_<n>.gcode <sha>)' line per extracted plate.
FINAL KIT MODE (main_kit): PY mk_printset_n12.py --stand DIR --kit KIT.gcode.3mf --kit-spec kit-inputs.json --out DIR
builds the print set from exactly the kit's plate sources (KIT-SLOT: every source plate G-code == the kit plate, else exit 1; P3 starter
volumes merged into the charcoal GP7270-<E>-2) and writes handoff-kit-n12.txt ('kit <rel kit> sha256 <64>' first); see main_kit."""
import argparse, hashlib, json, re, shutil, sys, zipfile
from pathlib import Path
import numpy as np

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
B18 = R / "n11/air/a3/stl-b18"
HO18 = R / "n11/air/a3/kit-b18-handoff.txt"
E1 = R / "n12/gear/e1/prod/sliced.3mf"
P0N12 = R / "n12/gear/p0/p0n12/sliced.3mf"
SLOT = {"white": 1, "charcoal": 2, "alloy": 3, "red": 4}
DT = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def rel(p):
    return str(Path(p).resolve().relative_to(R))


def mat(s):
    v = [float(x) for x in s.split()]
    M = np.eye(4)
    M[:3, :3] = np.array(v[:9]).reshape(3, 3).T  # 3MF row-vector convention: p' = p . M + t
    M[:3, 3] = v[9:12]
    return M


def mesh(xml, oid):
    m = re.search(r'<object id="%s"[^>]*>(.*?)</object>' % oid, xml, re.S)
    body = m.group(1)
    V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), dtype=np.float64)
    F = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), dtype=np.int64)
    return V, F


def extract(path, plate, meta=None):
    """{name: (float32 facets (n,3,3), plate gcode sha)} for every part volume of plate <plate> (number or plater_name).
    meta (dict, optional) receives {name: dict(extruder (part metadata, else the object's), ext_src, subtype, source_file)}."""
    z = zipfile.ZipFile(path)
    top = z.read("3D/3dmodel.model").decode()
    cfg = z.read("Metadata/model_settings.config").decode()
    plates = re.findall(r"<plate>(.*?)</plate>", cfg, re.S)
    pl = None
    for p in plates:
        no = re.search(r'key="plater_id" value="(\d+)"', p).group(1)
        nm = re.search(r'key="plater_name" value="([^"]*)"', p).group(1)
        if str(plate) in (no, nm):
            pl, pno = p, int(no)
    assert pl is not None, (path, plate)
    oids = re.findall(r'key="object_id" value="(\d+)"', pl)
    gsha = hashlib.sha256(z.read("Metadata/plate_%d.gcode" % pno)).hexdigest()
    items = {m.group(1): mat(m.group(2)) for m in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', top)}
    cache, out = {}, {}
    for oid in oids:
        ob = re.search(r'<object id="%s"[^>]*>(.*?)</object>' % oid, top, re.S).group(1)
        co = re.search(r'<object id="%s">(.*?)</object>' % oid, cfg, re.S).group(1)
        for c in re.finditer(r'<component p:path="([^"]+)" objectid="(\d+)"[^>]*transform="([^"]+)"', ob):
            fp, pid, Tc = c.group(1).lstrip("/"), c.group(2), mat(c.group(3))
            part = re.search(r'<part id="%s"[^>]*>(.*?)</part>' % pid, co, re.S).group(1)
            src = re.search(r'key="source_file" value="([^"]+)"', part).group(1)
            stem = Path(src).stem
            m = re.fullmatch(r"(.+)__(white|charcoal|alloy|red)", stem)
            name = "%s-%d" % (m.group(1), SLOT[m.group(2)]) if m else stem
            if fp not in cache:
                cache[fp] = z.read(fp).decode()
            V, F = mesh(cache[fp], pid)
            T = items[oid] @ Tc
            W = V @ T[:3, :3].T + T[:3, 3]
            assert name not in out, (path, name)
            out[name] = (W[F].astype(np.float32), gsha, pno)
            if meta is not None:
                pe = re.search(r'key="extruder" value="(\d+)"', part)
                oe = re.search(r'key="extruder" value="(\d+)"', co.split("<part", 1)[0])
                st = re.search(r'<part id="%s"[^>]*?subtype="([^"]+)"' % pid, co)
                meta[name] = dict(extruder=int(pe.group(1)) if pe else (int(oe.group(1)) if oe else None), ext_src="part" if pe else "object",
                                  subtype=st.group(1) if st else None, source_file=src)
    return out


def write_stl(p, T, title):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)).astype(np.float32)
    rec = np.zeros(len(T), dtype=DT)
    rec["n"], rec["v"] = n, T
    Path(p).write_bytes(title.encode()[:80].ljust(80, b" ") + len(T).to_bytes(4, "little") + rec.tobytes())


def load(p):
    b = Path(p).read_bytes()
    return np.frombuffer(b, dtype=DT, count=int.from_bytes(b[80:84], "little"), offset=84)["v"]


def same(a, b):
    return a.shape == b.shape and float(np.abs(a.astype(np.float64) - b.astype(np.float64)).max()) <= 1e-5


def extract_check(B18T):
    """EXTRACT-CHECK: the extractor reproduces kit-b18 (d9 plate 2 -> stl-b18 G1A; s3c stand -> Stand-1); CONTROL: e1 plate 2 must differ.
    -> (lines, ok, parts differing in the control, the e1 plate-2 extraction)."""
    lines = []
    d9 = extract(R / "n11/gear/d9/prod/sliced.3mf", 2)
    g1a18 = [r[0] for r in B18T if r[1] == "G1A"]
    bad = [n for n in g1a18 if n[:-4] not in d9 or not same(d9[n[:-4]][0], load(B18 / n))]
    st3 = extract(R / "n11/air/b10/s3c/sliced.3mf", 1)
    sok = len(st3) == 1 and same(next(iter(st3.values()))[0], load(B18 / "Stand-1.stl"))
    ok = not bad and sorted(d9) == sorted(n[:-4] for n in g1a18) and sok
    lines.append("EXTRACT-CHECK d9 sliced.3mf plate 2 -> %d parts, = stl-b18 G1A %d/%d facet for facet; s3c sliced.3mf plate 1 -> Stand-1 %s -> %s" % (
        len(d9), len(g1a18) - len(bad), len(g1a18), "same" if sok else "DIFFERS", "PASS" if ok else "FAIL"))
    e1 = extract(E1, 2)
    nd = sum(not same(e1[n[:-4]][0], load(B18 / n)) for n in g1a18 if n[:-4] in e1)
    lines.append("CONTROL EXTRACT-CHECK-e1: e1 sliced.3mf plate 2 vs stl-b18 G1A: %d of %d parts differ -> %s" % (
        nd, len(g1a18), "FAIL (as required) NEGATIVE CONTROL OK" if nd else "PASS (CONTROL BROKEN)"))
    return lines, ok, nd, e1


def fkey(T):
    a = np.ascontiguousarray(np.asarray(T, dtype=np.float32).reshape(len(T), 9))
    return np.sort(a.view([("", a.dtype)] * 9).ravel())


def eqset(a, b):
    """the same facets: exact float32 corners, any facet order."""
    return len(a) == len(b) and bool((fkey(a) == fkey(b)).all())


def eqtol(a, b, tol=1e-5):
    """-> (same facets within tol mm per corner coordinate, any facet order (a bijection by nearest 9-vector), max deviation mm)."""
    from scipy.spatial import cKDTree
    if len(a) != len(b):
        return False, float("inf")
    A, Bm = np.asarray(a, np.float64).reshape(len(a), 9), np.asarray(b, np.float64).reshape(len(b), 9)
    j = cKDTree(Bm).query(A, k=1)[1]
    dev = float(np.abs(A - Bm[j]).max())
    return bool(len(np.unique(j)) == len(j) and dev <= tol), dev


def gcode_sha(path, plate):
    with zipfile.ZipFile(path) as z:
        return hashlib.sha256(z.read("Metadata/plate_%d.gcode" % int(plate))).hexdigest()


def kit_plates(kit):
    """{plater_name: (plate number, plate G-code sha256)} of a sliced kit."""
    out = {}
    with zipfile.ZipFile(kit) as z:
        cfg = z.read("Metadata/model_settings.config").decode()
        for p in re.findall(r"<plate>(.*?)</plate>", cfg, re.S):
            no = int(re.search(r'key="plater_id" value="(\d+)"', p).group(1))
            nm = re.search(r'key="plater_name" value="([^"]*)"', p).group(1)
            out[nm] = (no, hashlib.sha256(z.read("Metadata/plate_%d.gcode" % no)).hexdigest())
    return out


def main_kit(a, B18T, B18S):
    """--kit KIT --kit-spec JSON: the print set from exactly the kit's plate sources (JSON plates: slot, src, plate). Every source plate G-code must
    equal the kit plate G-code of that slot (KIT-SLOT; any mismatch: exit 1). P1F/P1A/P2 = kit-b18 stl-b18 bytes (their plates are the kit-b18
    plates), re-proved facet for facet on the source plate; G1W/G1A/C1 = gear e1 prod plates 1/2/3 (C1 named C1-<part>); P0 = p0n12 (P0-<part>);
    STAND = <stand>/sliced.3mf (one part, Stand-1); P3 = the charcoal-starter plate: P<k>-<name>_1 -> <name>, and each P3-GP7270-<E>-starter volume
    (extruder 2) is merged into GP7270-<E>-2, the charcoal print part (13 names = kit-b18). AMS-SLOT: every part's -<k> = its source extruder."""
    KIT, SD, OUT, SPEC = Path(a.kit).resolve(), Path(a.stand).resolve(), Path(a.out).resolve(), Path(a.kit_spec).resolve()
    spec = {s["slot"]: s for s in json.loads(SPEC.read_text())["plates"]}
    ksha = sha(KIT)
    lines, ok, nd, _ = extract_check(B18T)
    fail = [] if ok and nd else ["EXTRACT-CHECK"]
    KP = kit_plates(KIT)
    src = {}
    for slot, s in spec.items():
        p, pl = Path(s["src"]).resolve(), int(s["plate"])
        g = gcode_sha(p, pl)
        kno, kg = KP.get(slot, (None, None))
        lines.append("KIT-SLOT %-5s kit %s plate_%s.gcode %s == source %s plate_%d.gcode %s -> %s" % (
            slot, ksha[:8], kno, (kg or "-")[:16], rel(p), pl, g[:16], "MATCH" if kg == g else "MISMATCH"))
        src[slot] = (p, pl, kno, g)
        if kg != g:
            fail.append("KIT-SLOT " + slot)
    sok = src.get("STAND", (None,))[0] == SD / "sliced.3mf"
    if sorted(KP) != sorted(spec) or not sok:
        fail.append("KIT-SLOTS")
    lines.append("KIT-SLOTS kit %s sha256 %s (spec %s): %d/%d source plate G-codes == kit plate G-codes; kit plates %s = spec slots %s; STAND src = "
                 "--stand %s/sliced.3mf %s -> %s" % (rel(KIT), ksha, rel(SPEC), sum(KP.get(k, (0, 0))[1] == v[3] for k, v in src.items()), len(spec),
                                                     ",".join("%s=%d" % (k, v[0]) for k, v in sorted(KP.items(), key=lambda x: x[1][0])),
                                                     "same" if sorted(KP) == sorted(spec) else "DIFFER", rel(SD), "yes" if sok else "NO",
                                                     "PASS" if not fail else "FAIL"))
    if fail:
        print("\n".join(lines))
        sys.exit(1)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    rows, sub, ams, chk = [], [], [], []

    def row(fn, slot, note):
        rows.append([fn, slot, str(src[slot][2]), re.search(r"-(\d)\.stl$", fn).group(1), src[slot][3], sha(OUT / fn), note])

    def put(fn, slot, T, ext, note=""):
        assert not (OUT / fn).exists(), fn
        write_stl(OUT / fn, T, "MERIDIAN 380 N12 %s" % fn)
        row(fn, slot, "extracted from %s plate_%d (%d facets)%s" % (rel(src[slot][0]), src[slot][1], len(T), note))
        ams.append((fn, int(re.search(r"-(\d)\.stl$", fn).group(1)), ext))

    def subkit(slot):
        p, pl, kno, g = src[slot]
        sub.append("%s sliced: %s sha256 %s (plate_%d.gcode %s)" % (slot, rel(p), sha(p), pl, g))

    def normal(meta, n):
        return meta[n]["subtype"] in (None, "normal_part")

    # P1F / P1A / P2: kit-b18 bytes; stl-b18 parts.tsv plate G-code == the kit plate; every stl-b18 file == one normal part of the source plate
    for slot in ("P1F", "P1A", "P2"):
        meta = {}
        ex = extract(src[slot][0], src[slot][1], meta)
        exk = {n: fkey(v[0]) for n, v in ex.items()}
        hit, cov = {}, set()
        for r in [r for r in B18T if r[1] == slot]:
            fn, plate, no, aslot, gsha, h = r[:6]
            assert gsha == src[slot][3] and no == str(src[slot][2]), (slot, fn, gsha, no, src[slot])
            k = fkey(load(B18 / fn))
            hit[fn] = [n for n, v in exk.items() if len(v) == len(k) and bool((v == k).all())]
            shutil.copyfile(B18 / fn, OUT / fn)
            assert sha(OUT / fn) == h == B18S[fn], fn
            row(fn, slot, "kit-b18 stl-b18 byte copy (n11/air/a3/stl-b18/%s) = %s plate_%d part %s facet for facet" % (
                fn, rel(src[slot][0]), src[slot][1], ",".join(hit[fn]) or "NONE"))
            if len(hit[fn]) == 1:
                cov.add(hit[fn][0])
                ams.append((fn, int(aslot), meta[hit[fn][0]]["extruder"]))
        norm = sorted(n for n in ex if normal(meta, n))
        good = all(len(v) == 1 for v in hit.values()) and sorted(cov) == norm
        chk.append(good)
        lines.append("SOURCE-CHECK %s stl-b18 %s = %s plate_%d normal parts %s facet for facet (%d/%d); not printed (other subtypes): %s -> %s" % (
            slot, ",".join(sorted(hit)), rel(src[slot][0]), src[slot][1], ",".join(norm), sum(len(v) == 1 for v in hit.values()), len(hit),
            ", ".join("%s %s" % (n, meta[n]["subtype"]) for n in sorted(ex) if not normal(meta, n)) or "none", "PASS" if good else "FAIL"))
        subkit(slot)
    # G1W / G1A / C1: gear e1 prod plates 1/2/3; P0 = p0n12; STAND = the stand's sliced.3mf (one part)
    b18n = lambda slot: sorted(r[0] for r in B18T if r[1] == slot)
    for slot, fmt in (("G1W", "%s.stl"), ("G1A", "%s.stl"), ("C1", "C1-%s.stl"), ("P0", "P0-%s.stl"), ("STAND", "Stand-1.stl")):
        meta = {}
        ex = extract(src[slot][0], src[slot][1], meta)
        assert all(normal(meta, n) for n in ex), (slot, meta)
        assert slot != "STAND" or len(ex) == 1, (slot, sorted(ex))
        for n, (T, gsha, pno) in sorted(ex.items()):
            put((fmt % n) if "%s" in fmt else fmt, slot, T, meta[n]["extruder"])
        names = sorted(r[0] for r in rows if r[1] == slot)
        if slot == "G1W":
            eq = names == b18n("G1W") and all(same(ex[n[:-4]][0], load(B18 / n)) for n in names)
            chk.append(eq)
            lines.append("SOURCE-CHECK G1W e1 plate_1 %d parts = stl-b18 G1W (kit-b18 plate 5, same plate G-code a6b8766a) names and facets %s -> %s" % (
                len(names), "same" if eq else "DIFFER", "PASS" if eq else "FAIL"))
        if slot == "C1":
            eq = names == b18n("C1")
            nd = sum(not same(ex[n[3:-4]][0], load(B18 / n)) for n in names if (B18 / n).exists())
            chk.append(eq)
            lines.append("SOURCE-CHECK C1 e1 plate_3 %d parts, names = stl-b18 C1 %s; geometry differs from d9 C1 (kit-b18) in %d/%d (N12 coupons, info) -> %s" % (
                len(names), "same" if eq else "DIFFER", nd, len(names), "PASS" if eq else "FAIL"))
        subkit(slot)
    # P3: the charcoal-starter plate
    meta = {}
    ex = extract(src["P3"][0], src["P3"][1], meta)
    assert all(normal(meta, n) for n in ex), meta
    st = {re.fullmatch(r"P3-(GP7270-\w+)-starter", n).group(1): n for n in ex if re.fullmatch(r"P3-(GP7270-\w+)-starter", n)}
    base = {re.fullmatch(r"P\d-(.+?)_1", n).group(1): n for n in ex if re.fullmatch(r"P\d-(.+?)_1", n)}
    assert len(st) + len(base) == len(ex), (sorted(ex), st, base)
    p318 = b18n("P3")
    nm_ok = sorted("%s.stl" % b for b in base) == p318
    out3, info = {}, []
    for b, n in sorted(base.items()):
        T = ex[n][0]
        e = b.rsplit("-", 1)[0]
        if b.endswith("-2") and e in st:
            T = np.concatenate([T, ex[st[e]][0]])
            info.append("%s = %s (%d) + %s (%d)" % (b, n, len(ex[n][0]), st[e], len(ex[st[e]][0])))
        out3[b] = T
        put("%s.stl" % b, "P3", T, meta[n]["extruder"], "; + %s (%d facets, extruder %d) merged" % (st[e], len(ex[st[e]][0]), meta[st[e]]["extruder"])
            if b.endswith("-2") and e in st else "")
        if b.endswith("-2") and e in st:
            ams.append(("%s.stl (starter)" % b, 2, meta[st[e]]["extruder"]))
    eng = sorted(st)
    c1 = [eqtol(np.concatenate([ex[base[e + "-1"]][0], ex[st[e]][0]]), load(B18 / ("%s-1.stl" % e))) for e in eng]
    c2 = [eqtol(ex[base[e + "-2"]][0], load(B18 / ("%s-2.stl" % e))) for e in eng]
    c3 = [eqtol(ex[base[e + "-3"]][0], load(B18 / ("%s-3.stl" % e))) for e in eng]
    cn = eqtol(ex[base["N-doors-1"]][0], load(B18 / "N-doors-1.stl"))
    n188 = [len(ex[st[e]][0]) == 188 for e in eng]
    sx = [meta[st[e]]["extruder"] == 2 for e in eng]
    okc = lambda c: sum(x[0] for x in c)
    mdev = max(x[1] for x in c1 + c2 + c3 + [cn])
    p3ok = nm_ok and len(eng) == 4 and okc(c1) == okc(c2) == okc(c3) == 4 and cn[0] and all(n188) and all(sx)
    chk.append(p3ok)
    lines.append("STARTER P3 %s plate_%d: %s; names = kit-b18 P3 (13) %s; -1_1 + starter = stl-b18 -1 %d/4 (max dev %.1e mm), -2_1 = stl-b18 -2 %d/4, "
                 "-3 = stl-b18 -3 %d/4, N-doors-1 = stl-b18 %s (facet bijection within 1e-5 mm; max dev all %.1e mm); starters 188 facets %d/4, "
                 "extruder 2 %d/4 -> %s" % (rel(src["P3"][0]), src["P3"][1], "; ".join(info), "yes" if nm_ok else "NO", okc(c1), max(x[1] for x in c1),
                                            okc(c2), okc(c3), "yes" if cn[0] else "NO", mdev, sum(n188), sum(sx), "PASS" if p3ok else "FAIL"))
    k1 = [not eqtol(load(OUT / ("%s-1.stl" % e)), load(B18 / ("%s-1.stl" % e)))[0] for e in eng]
    k2 = [not eqtol(load(OUT / ("%s-2.stl" % e)), load(B18 / ("%s-2.stl" % e)))[0] for e in eng]
    for nm, what, v in (("-1", "white, starter removed", k1), ("-2", "charcoal, starter added", k2)):
        lines.append("CONTROL STARTER%s: kit-b18 GP7270-<E>%s vs this print set GP7270-<E>%s (%s): %d/4 differ -> %s" % (
            nm, nm, nm, what, sum(v), "FAIL (as required) NEGATIVE CONTROL OK" if all(v) else "SAME (CONTROL BROKEN)"))
        chk.append(all(v))
    U = np.concatenate([ex[base[eng[0] + "-1"]][0], ex[st[eng[0]]][0]]).copy()
    U[len(U) // 2, 1, 2] += np.float32(5e-5)
    cu = eqtol(U, load(B18 / ("%s-1.stl" % eng[0])))
    lines.append("CONTROL STARTER-TOL: %s -1_1 + starter with one corner Z +5e-5 mm vs stl-b18 -1: max dev %.1e mm -> %s" % (
        eng[0], cu[1], "FAIL (as required) NEGATIVE CONTROL OK" if not cu[0] else "SAME (CONTROL BROKEN)"))
    chk.append(not cu[0])
    subkit("P3")
    bad_ams = [x for x in ams if x[1] != x[2]]
    chk.append(not bad_ams)
    lines.append("AMS-SLOT %d volumes: print-file -<k> == source-plate extruder %d/%d%s -> %s" % (
        len(ams), len(ams) - len(bad_ams), len(ams), (" BAD " + str(bad_ams)) if bad_ams else "", "PASS" if not bad_ams else "FAIL"))
    rows.sort(key=lambda r: (int(r[2]), r[0]))
    (OUT / "parts.tsv").write_text("file\tplate\tkit_plate_no\tams_slot\tsource_plate_gcode_sha256\tsha256\tsource\n" +
                                   "".join("\t".join(r) + "\n" for r in rows))
    (OUT / "SHA256SUMS").write_text("".join("%s  %s\n" % (r[5], r[0]) for r in sorted(rows)))
    cover = sorted({int(r[2]) for r in rows}) == sorted(v[0] for v in KP.values())
    chk.append(cover)
    HO = HO18.read_text()
    air = re.findall(r"^([0-9a-f]{64})  (\S+\.stl)  (.+)$", HO, re.M)
    air = [x for x in air if not x[1].endswith("stand-body.stl")]
    assert len(air) == 6, air
    sb = SD / "stand-body.stl"
    txt = ["kit %s sha256 %s (N12 final kit, conductor pack; print set mk_printset_n12.py --kit)" % (rel(KIT), ksha),
           "Print-frame STLs: %s (%d STL + parts.tsv + SHA256SUMS sha256 %s), extracted from exactly the kit's plate sources (%s): P1F/P1A/P2 = "
           "kit-b18 bytes, P3 = %s (starter merged into GP7270-<E>-2), G1W/G1A/C1 = %s, P0 = %s, STAND = %s; every source plate G-code == the kit plate."
           % (rel(OUT), len(rows), sha(OUT / "SHA256SUMS"), rel(SPEC), rel(src["P3"][0]), rel(src["G1A"][0]), rel(src["P0"][0]), rel(src["STAND"][0])),
           "Body-frame STLs for AirbusA380.blend:"]
    txt += ["%s  %s  %s" % x for x in air]
    txt.append("%s  %s  stand-%s" % (sha(sb), rel(sb), SD.name))
    txt += sub
    txt.append("kit-b18 source: n11/air/a3/kit-b18-handoff.txt sha256 %s (airframe body-frame rows)" % sha(HO18))
    (OUT / "handoff-kit-n12.txt").write_text("\n".join(txt) + "\n")
    allok = all(chk)
    lines.append("PRINTSET %s: kit %s, %d STL (%s), kit plates %s covered, SHA256SUMS %s, stand %s, P3 %s (charcoal starter in -2) -> %s" % (
        rel(OUT), ksha[:8], len(rows), ", ".join("%s %d" % (p, sum(r[1] == p for r in rows)) for p in ("P1F", "P1A", "P2", "P3", "G1W", "G1A", "STAND", "C1", "P0")),
        "all 9" if cover else "NOT ALL", sha(OUT / "SHA256SUMS")[:16], rel(SD), rel(src["P3"][0]), "PASS" if allok else "FAIL"))
    (OUT / "printset.log").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if not allok:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stand", required=True)
    ap.add_argument("--p3", default="kit-b18")
    ap.add_argument("--kit", help="final kit .gcode.3mf: build the print set from exactly its plate sources (with --kit-spec)")
    ap.add_argument("--kit-spec", help="the kit's kit-inputs json (plates: slot, src, plate)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    SD, OUT = Path(a.stand).resolve(), Path(a.out).resolve()
    B18T = [l.split("\t") for l in (B18 / "parts.tsv").read_text().splitlines()[1:] if l.strip()]
    B18S = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in (B18 / "SHA256SUMS").read_text().splitlines() if ln.strip()))
    if a.kit:
        assert a.kit_spec, "--kit needs --kit-spec"
        return main_kit(a, B18T, B18S)
    lines, ok, nd, e1 = extract_check(B18T)
    if not ok or not nd:
        print("\n".join(lines))
        sys.exit(1)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    rows, sub = [], []
    p3src = None
    if a.p3 != "kit-b18":
        f, _, pl = a.p3.partition(":")
        p3src = (Path(f).resolve(), pl or "1")
    for r in B18T:
        fn, plate, no, slot, gsha, h = r[:6]
        if plate in ("P1F", "P1A", "P2", "C1", "G1W") or (plate == "P3" and p3src is None):
            shutil.copyfile(B18 / fn, OUT / fn)
            assert sha(OUT / fn) == h == B18S[fn], fn
            rows.append([fn, plate, no, slot, gsha, h, "kit-b18 stl-b18 byte copy (n11/air/a3/stl-b18/%s)" % fn])
    # G1W: e1 plate 1 gcode must equal the kit-b18 G1W plate gcode (then the kit-b18 bytes are the deposited part)
    with zipfile.ZipFile(E1) as z:
        e1p1 = hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest()
    g1w18 = {r[4] for r in B18T if r[1] == "G1W"}
    assert g1w18 == {e1p1}, ("G1W plate gcode e1 != kit-b18", e1p1, g1w18)
    ext = [("G1A", "6", E1, 2, e1), ("P0", "9", P0N12, 1, None), ("STAND", "7", SD / "sliced.3mf", 1, None)]
    if p3src:
        ext.append(("P3", "4", p3src[0], p3src[1], None))
    for plate, no, src, pl, pre in ext:
        parts = pre if pre is not None else extract(src, pl)
        for n, (T, gsha, pno) in sorted(parts.items()):
            fn = ("P0-%s.stl" % n) if plate == "P0" else ("Stand-1.stl" if plate == "STAND" else "%s.stl" % n)
            assert not (OUT / fn).exists(), fn
            write_stl(OUT / fn, T, "MERIDIAN 380 N12 %s" % fn)
            slot = re.search(r"-(\d)\.stl$", fn).group(1)
            rows.append([fn, plate, no, slot, gsha, sha(OUT / fn), "extracted from %s plate_%d (%d facets)" % (rel(src), pno, len(T))])
        sub.append("%s sliced: %s sha256 %s (plate_%d.gcode %s)" % (plate, rel(src), sha(src), pno, gsha))
    if p3src:
        p3n = sorted(r[0] for r in rows if r[1] == "P3")
        p318 = sorted(r[0] for r in B18T if r[1] == "P3")
        assert p3n == p318, ("P3 names differ from kit-b18", p3n, p318)
    rows.sort(key=lambda r: (int(r[2]), r[0]))
    (OUT / "parts.tsv").write_text("file\tplate\tkit_plate_no\tams_slot\tsource_plate_gcode_sha256\tsha256\tsource\n" +
                                   "".join("\t".join(r) + "\n" for r in rows))
    (OUT / "SHA256SUMS").write_text("".join("%s  %s\n" % (r[5], r[0]) for r in sorted(rows)))
    HO = HO18.read_text()
    air = re.findall(r"^([0-9a-f]{64})  (\S+\.stl)  (.+)$", HO, re.M)
    air = [x for x in air if not x[1].endswith("stand-body.stl")]
    assert len(air) == 6, air
    sb = SD / "stand-body.stl"
    txt = ["N12 pre-kit print set (mk_printset_n12.py; stand-in for the final kit). printset %s sha256 %s" % (rel(OUT / "SHA256SUMS"), sha(OUT / "SHA256SUMS")),
           "Print-frame STLs: %s (%d STL + parts.tsv + SHA256SUMS). Airframe P1F/P1A/P2 + C1 + G1W = kit-b18 bytes (R6); P3 = %s; G1A, P0, Stand-1 extracted from the deposits."
           % (rel(OUT), len(rows), "kit-b18 bytes" if p3src is None else "extracted from %s plate %s" % (rel(p3src[0]), p3src[1])),
           "Body-frame STLs for AirbusA380.blend:"]
    txt += ["%s  %s  %s" % x for x in air]
    txt.append("%s  %s  stand-%s" % (sha(sb), rel(sb), SD.name))
    txt += sub
    txt.append("kit-b18 source: n11/air/a3/kit-b18-handoff.txt sha256 %s; kit n11/air/a3/kit-b18.gcode.3mf a60e8fa5" % sha(HO18))
    (OUT / "handoff-printset.txt").write_text("\n".join(txt) + "\n")
    lines.append("PRINTSET %s: %d STL (%s), SHA256SUMS %s, stand %s, P3 %s -> PASS" % (
        rel(OUT), len(rows), ", ".join("%s %d" % (p, sum(r[1] == p for r in rows)) for p in ("P1F", "P1A", "P2", "P3", "G1W", "G1A", "STAND", "C1", "P0")),
        sha(OUT / "SHA256SUMS")[:16], rel(SD), a.p3))
    (OUT / "printset.log").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
