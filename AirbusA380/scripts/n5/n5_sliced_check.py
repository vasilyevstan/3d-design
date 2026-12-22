"""Gate the all-plates sliced file against the two gated projects, with a byte-flip negative control.
usage: c3_sliced_check.py AIRFRAME.3mf GEAR.3mf OUT.gcode.3mf
Every plate_N.gcode in OUT must equal, byte for byte (SHA-256), the gated project's plate G-code (P1-P3, P6, P7 from the
airframe project plates 1-5; P4, P5 from the gear project plates 1-2), and its stored md5 must match.
Control: a copy of OUT with one byte flipped in one plate G-code (the zip rewritten, CRCs valid) must FAIL."""
import sys, zipfile, hashlib, tempfile
from pathlib import Path

MAP = {1: (0, 1), 2: (0, 2), 3: (0, 3), 6: (0, 4), 4: (1, 1), 5: (1, 2)}   # N5 kit-12


def identity(zo):
    """C07 release identity: exactly plate_1..plate_6 G-code (+ md5), zero model <object>/<item>, no external meshes"""
    import re
    names = zo.namelist()
    g = sorted(n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode", n))
    want = [f"Metadata/plate_{k}.gcode" for k in range(1, 7)]
    model = zo.read("3D/3dmodel.model").decode() if "3D/3dmodel.model" in names else ""
    nobj, nitem = len(re.findall(r"<object\b", model)), len(re.findall(r"<item\b", model))
    ext = [n for n in names if n.startswith("3D/Objects/") or n.lower().endswith((".stl", ".obj", ".step"))]
    md5s = [n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode\.md5", n)]
    errs = []
    if g != sorted(want): errs.append(("plates", g))
    if sorted(md5s) != sorted(w+".md5" for w in want): errs.append(("md5 members", md5s))
    if nobj or nitem: errs.append(("objects/items", nobj, nitem))
    if ext: errs.append(("external meshes", ext))
    return errs, dict(plates=len(g), objects=nobj, items=nitem, external=len(ext))


def check(srcs, out):
    zs = [zipfile.ZipFile(s) for s in srcs]
    zo = zipfile.ZipFile(out)
    bad = []
    if identity(zo)[0]:
        bad.append("identity")
    for n, (k, o) in sorted(MAP.items()):
        g = zo.read(f"Metadata/plate_{n}.gcode")
        ref = zs[k].read(f"Metadata/plate_{o}.gcode")
        md5 = zo.read(f"Metadata/plate_{n}.gcode.md5").decode().strip().upper()
        if hashlib.sha256(g).digest() != hashlib.sha256(ref).digest() or hashlib.md5(g).hexdigest().upper() != md5:
            bad.append(n)
    return bad


def flipped(out, dst, plate=1, at=0.5):
    with zipfile.ZipFile(out) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for i in zi.infolist():
            d = zi.read(i.filename)
            if i.filename == f"Metadata/plate_{plate}.gcode":
                b = bytearray(d); j = int(len(b)*at); b[j] ^= 0x01; d = bytes(b)
            zo.writestr(i, d)
    assert zipfile.ZipFile(dst).testzip() is None


if __name__ == "__main__":
    air, gear, out = (Path(a) for a in sys.argv[1:4])
    bad = check((air, gear), out)
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"GATE all-plates gcode.3mf: 6 plates byte-equal to the gated projects (SHA-256 + stored md5): "
          f"{'PASS' if not bad else 'FAIL ' + str(bad)} | {out.name} sha256 {sha}", flush=True)
    with tempfile.TemporaryDirectory() as td:
        res = []
        for p in (1, 4):
            f = Path(td)/f"flip{p}.gcode.3mf"; flipped(out, f, p)
            res.append((p, check((air, gear), f)))
    errs, idn = identity(zipfile.ZipFile(out))
    print(f"GATE C07 release identity: {idn} errors {errs} -> {'PASS' if not errs else 'FAIL'}", flush=True)
    bad = bad or ([] if not errs else ["identity"])
    with tempfile.TemporaryDirectory() as td:     # older P1 bytes (OLD_P1 env: a gated older P1 project) with recomputed md5
        import os
        old = os.environ.get("OLD_P1")
        f = Path(td)/"oldp1.gcode.3mf"
        ob = zipfile.ZipFile(old).read("Metadata/plate_1.gcode")
        with zipfile.ZipFile(out) as zi, zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as zo:
            for i in zi.infolist():
                d = zi.read(i.filename)
                if i.filename == "Metadata/plate_1.gcode": d = ob
                if i.filename == "Metadata/plate_1.gcode.md5": d = hashlib.md5(ob).hexdigest().upper().encode()
                zo.writestr(i, d)
        assert zipfile.ZipFile(f).testzip() is None
        res.append((1, check((air, gear), f)))
        print(f"  control older P1 bytes ({Path(old).parent.name}, md5 recomputed) -> {res[-1][1]}", flush=True)
    ok = all(b == [p] for p, b in res)
    print(f"{'NEGATIVE CONTROL OK' if ok else 'NEGATIVE CONTROL FAILED'} one byte flipped in plate 1 / plate 4 G-code "
          f"(zip CRC valid) -> FAIL on {[b for _, b in res]}", flush=True)
    sys.exit(0 if not bad and ok else 1)
