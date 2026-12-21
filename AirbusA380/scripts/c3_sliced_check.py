"""Gate the all-plates sliced file against the two gated projects, with a byte-flip negative control.
usage: c3_sliced_check.py AIRFRAME.3mf GEAR.3mf OUT.gcode.3mf
Every plate_N.gcode in OUT must equal, byte for byte (SHA-256), the gated project's plate G-code (P1-P3, P6, P7 from the
airframe project plates 1-5; P4, P5 from the gear project plates 1-2), and its stored md5 must match.
Control: a copy of OUT with one byte flipped in one plate G-code (the zip rewritten, CRCs valid) must FAIL."""
import sys, zipfile, hashlib, tempfile
from pathlib import Path

MAP = {1: (0, 1), 2: (0, 2), 3: (0, 3), 6: (0, 4), 7: (0, 5), 4: (1, 1), 5: (1, 2)}


def check(srcs, out):
    zs = [zipfile.ZipFile(s) for s in srcs]
    zo = zipfile.ZipFile(out)
    bad = []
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
    print(f"GATE all-plates gcode.3mf: 7 plates byte-equal to the gated projects (SHA-256 + stored md5): "
          f"{'PASS' if not bad else 'FAIL ' + str(bad)} | {out.name} sha256 {sha}", flush=True)
    with tempfile.TemporaryDirectory() as td:
        res = []
        for p in (1, 4):
            f = Path(td)/f"flip{p}.gcode.3mf"; flipped(out, f, p)
            res.append((p, check((air, gear), f)))
    ok = all(b == [p] for p, b in res)
    print(f"{'NEGATIVE CONTROL OK' if ok else 'NEGATIVE CONTROL FAILED'} one byte flipped in plate 1 / plate 4 G-code "
          f"(zip CRC valid) -> FAIL on {[b for _, b in res]}", flush=True)
    sys.exit(0 if not bad and ok else 1)
