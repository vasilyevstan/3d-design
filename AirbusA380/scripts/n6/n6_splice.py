"""N6 k15: splice the shipped N5 P5 (gear project plate 2) bytes into the k15 gear project so P5 stays byte-equal to 193ca60.
usage: n6_splice.py K15_GEAR.3mf K14_GEAR.3mf OUT.3mf
Copies every Metadata/*plate_2* member and the plate-2 <plate> block of slice_info.config from k14; everything else from k15."""
import sys, re, zipfile, hashlib

new, old, out = sys.argv[1:4]
zn, zo = zipfile.ZipFile(new), zipfile.ZipFile(old)
p2 = lambda n: re.search(r"(^|/|_)plate_2(\.|_)", n.split("Metadata/")[-1]) is not None and n.startswith("Metadata/")
mine = {n for n in zo.namelist() if p2(n)}
blocks = lambda t: re.findall(r"  <plate>.*?</plate>", t, re.S)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zw:
    for n in zn.namelist():
        if p2(n):
            continue
        b = zn.read(n)
        if n == "Metadata/slice_info.config":
            t, to = b.decode(), zo.read(n).decode()
            bn, bo = blocks(t), blocks(to)
            assert len(bn) == len(bo) == 2
            b = t.replace(bn[1], bo[1]).encode()
        zw.writestr(n, b)
    for n in sorted(mine):
        zw.writestr(n, zo.read(n))
z = zipfile.ZipFile(out)
h = lambda zz, n: hashlib.sha256(zz.read(n)).hexdigest()
assert h(z, "Metadata/plate_2.gcode") == h(zo, "Metadata/plate_2.gcode")
assert h(z, "Metadata/plate_1.gcode") == h(zn, "Metadata/plate_1.gcode")
print("SPLICE P4", h(z, "Metadata/plate_1.gcode")[:8], "P5", h(z, "Metadata/plate_2.gcode")[:8], "members from k14:", sorted(mine))
