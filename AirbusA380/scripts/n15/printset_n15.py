#!/usr/bin/env python3
"""N15 publish (conductor 22:15): the stl/ print set of the six N15 kit plates (P1F, P1A, P2, P3, G1, STAND).

--make OUTDIR
  Extract the shipped P1F (1Rb) printed parts from the kit's P1F source 3MF (kit/a20 plate 1 source, its plate G-code SHA-256
  checked against the kit) into plate-frame binary STLs, one file per 3MF normal part (suffix = AMS slot):
    Fuselage-fore-1.stl / -2.stl / -3.stl     fore-white / fore-charcoal / fore-alloy (the fore body, as in N12)
    Fuselage-fore-mouth-pad-R-1.stl / -L-1    Mouth-pad-R / Mouth-pad-L: the F8 option 2 removable spar-mouth pads (separate
                                              bodies: 0.000 mm3 overlap with the body, pulled off along +-Y after printing)
    Fuselage-fore-cradle-A-1.stl / -B-1       Belly-cradle-1 / Belly-cradle-2: the A15 removable belly cradle (two bodies, 0.24 gap)
  Modifiers and support blockers are not printed parts and are not extracted (as in N12).
  Write OUTDIR/parts.tsv for all six kit plates (P1F rows new; P1A/P2/P3/STAND rows carried from the repo parts.tsv with the
  N15 kit plate numbers; G1 rows = the G-SOURCE staging, gear/run8/publish-a20/stl/parts.tsv) and OUTDIR/SHA256SUMS for
  every STL of the post-publish stl/ folder.

--check STLDIR [--log F]
  G-PRINTSET-N15: for every kit plate 1-6 (plate G-code SHA-256 of the source 3MF == the kit's) and every AMS slot, the
  triangles of the stl/ files that parts.tsv maps to (plate, slot) == the placed triangles of that plate's normal parts of
  that slot in the source 3MF (order-free; each placed 3MF vertex snapped to the nearest STL vertex within 0.001 mm;
  zero-area STL facets ignored, Bambu drops them on import), every vertex within 0.001 mm both ways; and parts.tsv is
  one-to-one with the .stl files in STLDIR, its sha256 column equals each file, its plate G-code column equals the kit's.
  Controls (must FAIL): C-PRINTSET-N12-P1F (the repo N12 Fuselage-fore-1/2/3 in place of the N15 files),
  C-PRINTSET-DROP-CRADLE (Fuselage-fore-cradle-B-1.stl left out), C-PRINTSET-SHIFT (Stand-1.stl +0.049 X in memory),
  C-PRINTSET-LEFTOVER (a retired N12 file, BL-bogie-A-2.stl, left in STLDIR).
usage: printset_n15.py --make OUTDIR | --check STLDIR [--log F]"""
import sys, re, json, zipfile, hashlib, struct, argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

B = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n15/build")   # the build machine path (as every N15 script)
RR = B.parents[1]
REPO = Path("/Users/stanvasilyev/projects/pet/3d_design")
KITJ = B / "kit/a20/kit-n15-totals.json"
G1TSV = B / "gear/run8/publish-a20/stl/parts.tsv"
HDR = "file\tplate\tkit_plate_no\tams_slot\tsource_plate_gcode_sha256\tsha256\tsource"
P1F_FILES = {"Fuselage-fore-1.stl": (1, ["fore-white"]),
             "Fuselage-fore-2.stl": (2, ["fore-charcoal"]),
             "Fuselage-fore-3.stl": (3, ["fore-alloy"]),
             "Fuselage-fore-mouth-pad-R-1.stl": (1, ["Mouth-pad-R"]),
             "Fuselage-fore-mouth-pad-L-1.stl": (1, ["Mouth-pad-L"]),
             "Fuselage-fore-cradle-A-1.stl": (1, ["Belly-cradle-1"]),
             "Fuselage-fore-cradle-B-1.stl": (1, ["Belly-cradle-2"])}
LOG = [None]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def emit(s):
    print(s, flush=True)
    if LOG[0]:
        with open(LOG[0], "a") as f: f.write(s + "\n")


def gate(n, ok, t): emit("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t)); return ok
def ctl(n, passed, t): emit("CONTROL %s %s: %s" % (n, "fails the gate as required: NEGATIVE CONTROL OK" if not passed else "PASSES -> CONTROL BROKEN", t)); return not passed
def info(s): emit("INFO " + s)


def kit_plates():
    d = json.loads(KITJ.read_text())
    return [p for p in d["plates"] if p["slot"] != "PB-N15"], d["out_sha256"]


def parts3mf(path, plate):
    """placed normal parts of the objects on `plate`: list of (object name, part name, slot, V (n,3) float64, F (m,3))"""
    z = zipfile.ZipFile(path)
    top = z.read("3D/3dmodel.model").decode(); ms = z.read("Metadata/model_settings.config").decode()
    items = {m.group(1): np.array([float(x) for x in m.group(2).split()]) for m in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', top)}
    onplate = set()
    for pm in re.finditer(r"<plate>(.*?)</plate>", ms, re.S):
        if re.search(r'key="plater_id" value="%d"' % plate, pm.group(1)): onplate |= set(re.findall(r'key="object_id" value="(\d+)"', pm.group(1)))
    meshes = {}
    for n in z.namelist():
        if not n.startswith("3D/Objects/"): continue
        x = z.read(n).decode()
        for m in re.finditer(r'<object id="(\d+)"[^>]*>(.*?)</object>', x, re.S):
            V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(2)), float)
            F = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', m.group(2)), np.int64)
            meshes[("/" + n, m.group(1))] = (V, F)
        del x
    out = []
    for om in re.finditer(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', top, re.S):
        oid = om.group(1)
        if oid not in onplate: continue
        it = items.get(oid, np.array([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0], float))
        body = re.search(r'<object id="%s">(.*?)</object>' % oid, ms, re.S).group(1)
        oname = re.search(r'key="name" value="([^"]*)"', body).group(1)
        ohead = body.split("<part ", 1)[0]
        oe = re.search(r'key="extruder" value="(\d+)"', ohead)
        oslot = int(oe.group(1)) if oe else 1
        parts = {}
        for pm in re.finditer(r'<part id="(\d+)" subtype="([^"]+)"[^>]*>(.*?)</part>', body, re.S):
            g = dict(re.findall(r'key="([^"]+)" value="([^"]*)"', pm.group(3)))
            parts[pm.group(1)] = (pm.group(2), g.get("name"), int(g["extruder"]) if g.get("extruder") else oslot)
        for cm in re.finditer(r'<component p:path="([^"]+)" objectid="(\d+)"[^>]*transform="([^"]+)"', om.group(2)):
            sub, pname, slot = parts[cm.group(2)]
            if sub != "normal_part": continue
            V, F = meshes[(cm.group(1), cm.group(2))]
            t = np.array([float(x) for x in cm.group(3).split()])
            W = np.einsum("ij,jk->ik", V, t[:9].reshape(3, 3)) + t[9:]        # einsum: the Accelerate matmul raises spurious FP warnings
            W = np.einsum("ij,jk->ik", W, it[:9].reshape(3, 3)) + it[9:]
            if not np.isfinite(W).all(): raise SystemExit("non-finite placed vertex in %s/%s" % (oname, pname))
            out.append((oname, pname, slot, W, F))
    return out


def read_stl(p):
    b = Path(p).read_bytes(); n = struct.unpack("<I", b[80:84])[0]
    if len(b) != 84 + 50 * n: raise SystemExit("not a binary STL: %s" % p)
    a = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return a["v"].astype(np.float64)          # (n,3,3)


def write_stl(p, T, header):
    T = np.asarray(T, np.float64)
    nr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ln = np.linalg.norm(nr, axis=1, keepdims=True)
    nr = np.where(ln > 0, nr / np.where(ln > 0, ln, 1), 0)
    a = np.zeros(len(T), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    a["n"] = nr; a["v"] = T
    h = header.encode()[:80].ljust(80, b" ")
    Path(p).write_bytes(h + struct.pack("<I", len(T)) + a.tobytes())


def compare(stl_tris, W3, F3):
    """stl_tris (n,3,3) vs placed 3MF (W3, F3): (ok, detail). The 3MF vertices are mapped onto the STL's unique vertices (within
    0.001); every non-zero-area triangle must match one for one (multiset of sorted vertex-index triples), both ways. Zero-area
    triangles (|cross| <= 2e-12) carry no surface and are dropped on BOTH sides with the same test on the same (STL float32)
    coordinates -- Bambu drops some on import (the G1 alloy STLs the plate loaded hold 4 that its 3MF lacks); they are reported.
    (The first draft dropped them on the STL side only: an asymmetric compare that failed on every zero-area 3MF triangle.)"""
    def za(T): return np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) <= 2e-12
    Vs = stl_tris.reshape(-1, 3)
    U, inv = np.unique(Vs, axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
    zs = za(U[inv])
    kd = cKDTree(U); dq, iq = kd.query(W3)
    iq = np.where(dq <= 1e-3, iq, -1 - np.arange(len(W3)))
    i3 = iq[F3]; m3 = (i3 >= 0).all(axis=1)
    z3 = np.zeros(len(F3), bool); z3[m3] = za(U[i3[m3]])
    tp = np.sort(inv[~zs], axis=1); t3 = np.sort(i3[~z3], axis=1)
    d1 = float(dq.max()) if len(dq) else 0.0
    d2 = float(cKDTree(W3).query(U)[0].max()) if len(U) else 0.0
    tp = tp[np.lexsort(tp.T[::-1])]; t3 = t3[np.lexsort(t3.T[::-1])]
    same = tp.shape == t3.shape and bool((tp == t3).all())
    if same: un = (0, 0)
    else:
        a = {tuple(r) for r in tp.tolist()}; b = {tuple(r) for r in t3.tolist()}; un = (len(b - a), len(a - b))
    ok = same and max(d1, d2) <= 1e-3
    return ok, "non-zero facets 3MF/STL %d/%d (zero-area 3MF/STL %d/%d); unmatched 3MF/STL %d/%d; max vertex distance %.6f / %.6f" % (
        len(t3), len(tp), int(z3.sum()), int(zs.sum()), un[0], un[1], d1, d2)


def plate_sources():
    pl, ksha = kit_plates(); out = []
    for p in pl:
        src = Path(p["src"]); z = zipfile.ZipFile(src)
        g = hashlib.sha256(z.read("Metadata/plate_%d.gcode" % p["src_plate"])).hexdigest()
        out.append(dict(p, gsha_src=g))
    return out, ksha


# ------------------------------------------------------------------------------------------------------------------ make
def make(od):
    od.mkdir(parents=True, exist_ok=True)
    for f in od.glob("*.stl"): f.unlink()          # no stale file from an earlier make
    pls, ksha = plate_sources()
    bad = [(p["slot"], p["gsha_src"][:12], p["gcode_sha256"][:12]) for p in pls if p["gsha_src"] != p["gcode_sha256"]]
    if bad: raise SystemExit("source 3MF plate G-code != kit plate: %s" % bad)
    P = {p["slot"]: p for p in pls}
    p1 = P["P1F"]; parts = parts3mf(p1["src"], p1["src_plate"])
    byname = {pn: (s, W, F) for _, pn, s, W, F in parts}
    used = set(); rows = [HDR]; rel = Path(p1["src"]).relative_to(RR).as_posix()
    for fn, (slot, names) in P1F_FILES.items():
        T = []
        for nm in names:
            s, W, F = byname[nm]
            if s != slot: raise SystemExit("%s: part %s is slot %d, not %d" % (fn, nm, s, slot))
            T.append(W[F]); used.add(nm)
        T = np.concatenate(T)
        write_stl(od / fn, T, "MERIDIAN 380 N15 %s" % fn)
        rows.append("\t".join([fn, "P1F", str(p1["n"]), str(slot), p1["gcode_sha256"], sha(od / fn),
                               "extracted from %s plate_%d parts %s (%d facets)" % (rel, p1["src_plate"], " + ".join(
                                   "%s (%d)" % (nm, len(byname[nm][2])) for nm in names), len(T))]))
        info("P1F %-27s slot %d <- %s: %d facets, sha %s" % (fn, slot, " + ".join(names), len(T), sha(od / fn)[:16]))
    left = sorted(set(byname) - used)
    if left: raise SystemExit("P1F normal parts not extracted: %s" % left)
    # carried rows (P1A/P2/P3/STAND): the repo parts.tsv rows, N15 kit plate number; their gcode column must equal the kit's
    rr = [r.split("\t") for r in (REPO / "AirbusA380/stl/parts.tsv").read_text().splitlines()[1:] if r.strip()]
    for k in ("P1A", "P2", "P3", "STAND"):
        for r in rr:
            if r[1] != k: continue
            if r[4] != P[k]["gcode_sha256"]: raise SystemExit("%s row %s: plate G-code %s != kit %s" % (k, r[0], r[4][:12], P[k]["gcode_sha256"][:12]))
            f = REPO / "AirbusA380/stl" / r[0]
            if sha(f) != r[5]: raise SystemExit("%s: repo file sha != its parts.tsv row" % r[0])
            rows.append("\t".join([r[0], k, str(P[k]["n"]), r[3], r[4], r[5], r[6]]))
    g1 = [r for r in G1TSV.read_text().splitlines()[1:] if r.strip()]
    for r in g1:
        c = r.split("\t")
        if c[4] != P["G1"]["gcode_sha256"] or c[2] != str(P["G1"]["n"]): raise SystemExit("G1 row %s not on the kit G1 plate" % c[0])
    rows += g1
    (od / "parts.tsv").write_text("\n".join(rows) + "\n")
    # SHA256SUMS of the post-publish stl/ STL set
    sums = {}
    for r in rows[1:]:
        c = r.split("\t"); sums[c[0]] = c[5]
    (od / "SHA256SUMS").write_text("".join("%s  %s\n" % (sums[k], k) for k in sorted(sums)))
    info("parts.tsv: %d rows (%s); SHA256SUMS %d files; written to %s" % (
        len(rows) - 1, ", ".join("%s %d" % (k, sum(1 for r in rows[1:] if r.split("\t")[1] == k)) for k in ("P1F", "P1A", "P2", "P3", "G1", "STAND")), len(sums), od))


# ----------------------------------------------------------------------------------------------------------------- check
def load_sources():
    pls, ksha = plate_sources(); S = {}
    for p in pls:
        S[p["slot"]] = (p, parts3mf(p["src"], p["src_plate"]))
    return S, ksha


def run_check(stld, S, override=None, drop=(), shift=None, extra=()):
    """override: {(plate, slot): [paths]}; drop: file names left out; shift: (file, dx); extra: file names added to the dir listing"""
    rows = [r.split("\t") for r in (stld / "parts.tsv").read_text().splitlines()[1:] if r.strip()]
    files = sorted(p.name for p in stld.glob("*.stl") if p.name not in drop) + list(extra)
    bad = []; lines = []
    names = [r[0] for r in rows if r[0] not in drop]
    if sorted(names) != sorted(files) or len(set(names)) != len(names):
        bad.append(("one-to-one", sorted(set(names) ^ set(files))[:4]))
    for r in rows:
        if r[0] in drop: continue
        p = S[r[1]][0] if r[1] in S else None
        if p is None: bad.append((r[0], "plate %s not a kit plate" % r[1])); continue
        if r[2] != str(p["n"]) or r[4] != p["gcode_sha256"]: bad.append((r[0], "kit plate no/G-code"))
        f = stld / r[0]
        if f.exists() and sha(f) != r[5]: bad.append((r[0], "sha column"))
    for k, (p, parts) in S.items():
        if p["gsha_src"] != p["gcode_sha256"]: bad.append((k, "source 3MF plate G-code != kit"))
        for slot in sorted({s for _, _, s, _, _ in parts}):
            W = []; F = []; off = 0
            for _, _, s, Wp, Fp in parts:
                if s == slot: W.append(Wp); F.append(Fp + off); off += len(Wp)
            W = np.concatenate(W); F = np.concatenate(F)
            if override and (k, slot) in override: fl = override[(k, slot)]
            else: fl = [stld / r[0] for r in rows if r[1] == k and int(r[3]) == slot and r[0] not in drop]
            if not fl: bad.append((k, slot, "no STL")); continue
            T = []
            for f in fl:
                t = read_stl(f)
                if shift and Path(f).name == shift[0]: t = t + np.array([shift[1], 0, 0])
                T.append(t)
            ok, d = compare(np.concatenate(T), W, F)
            lines.append("  %-5s slot %d: %d file(s) %s: %s %s" % (k, slot, len(fl), ",".join(Path(f).name for f in fl)[:120], "==" if ok else "DIFF", d))
            if not ok: bad.append((k, slot, d[:80]))
    return bad, lines


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--make"); g.add_argument("--check"); ap.add_argument("--log")
    a = ap.parse_args()
    if a.log: LOG[0] = a.log; open(a.log, "w").close()
    if a.make: make(Path(a.make).resolve()); sys.exit(0)
    stld = Path(a.check).resolve()
    S, ksha = load_sources()
    info("kit %s; STL dir %s (parts.tsv sha %s)" % (ksha[:16], stld, sha(stld / "parts.tsv")[:16]))
    for k, (p, parts) in S.items():
        info("%s kit plate %d: source %s plate_%d G-code %s (kit %s); normal parts %d" % (
            k, p["n"], Path(p["src"]).relative_to(RR).as_posix(), p["src_plate"], p["gsha_src"][:16], p["gcode_sha256"][:16], len(parts)))
    bad, lines = run_check(stld, S)
    for l in lines: info(l)
    nsl = len(lines)
    gate("G-PRINTSET-N15", not bad, "6 kit plates, %d plate slots: each slot's non-zero-area stl/ triangles == its source 3MF normal "
         "parts' one for one (placed, order-free, vertices within 0.001; zero-area triangles dropped on both sides and reported); parts.tsv one-to-one with the %d STL files, sha and kit plate G-code columns equal %s" % (
             nsl, len(list(stld.glob("*.stl"))), bad[:4]))
    repo = REPO / "AirbusA380/stl"
    # the repo N12 body files in place of the N15 body files; the N15 pads and cradle stay in slot 1, so only the body differs
    s1 = [repo / "Fuselage-fore-1.stl"] + [stld / n for n in P1F_FILES if n.endswith("-1.stl") and n != "Fuselage-fore-1.stl"]
    b1, l1 = run_check(stld, S, override={("P1F", 1): s1, ("P1F", 2): [repo / "Fuselage-fore-2.stl"], ("P1F", 3): [repo / "Fuselage-fore-3.stl"]})
    for l in l1:
        if l.strip().startswith("P1F"): info("repo N12 P1F vs the shipped 1Rb:" + l)
    ctl("C-PRINTSET-N12-P1F", not b1, "the repo N12 Fuselage-fore-1/2/3.stl in place of the N15 P1F files: %s" % [x for x in b1 if x[0] == "P1F"][:3])
    b2, _ = run_check(stld, S, drop=("Fuselage-fore-cradle-B-1.stl",))
    ctl("C-PRINTSET-DROP-CRADLE", not b2, "Fuselage-fore-cradle-B-1.stl left out (row and file): %s" % b2[:2])
    b3, _ = run_check(stld, S, shift=("Stand-1.stl", 0.049))
    ctl("C-PRINTSET-SHIFT", not b3, "Stand-1.stl +0.049 X in memory: %s" % b3[:2])
    b4, _ = run_check(stld, S, extra=("BL-bogie-A-2.stl",))
    ctl("C-PRINTSET-LEFTOVER", not b4, "a retired N12 file (BL-bogie-A-2.stl) left in stl/: %s" % b4[:2])
