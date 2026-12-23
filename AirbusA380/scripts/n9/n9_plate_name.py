"""Rename the P1 plate in a sliced kit; copy every other member byte for byte, then verify."""
import sys, zipfile, hashlib
src, dst = sys.argv[1], sys.argv[2]
OLD = b'value="P1 body (published N6 P1 = tail fallback N6-P1-TF5)"'
NEW = b'value="P1 body (N9 V1b tail: APU nozzle and metal collar)"'
MS = "Metadata/model_settings.config"
zin = zipfile.ZipFile(src)
with zipfile.ZipFile(dst, "w") as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename == MS:
            assert data.count(OLD) == 1, "P1 plate name not found exactly once"
            data = data.replace(OLD, NEW)
        zout.writestr(info, data, compress_type=info.compress_type)
a, b = zipfile.ZipFile(src), zipfile.ZipFile(dst)
assert [i.filename for i in a.infolist()] == [i.filename for i in b.infolist()], "member order changed"
diff = [n for n in a.namelist() if a.read(n) != b.read(n)]
assert diff == [MS], f"unexpected changed members: {diff}"
la, lb = a.read(MS).splitlines(), b.read(MS).splitlines()
changed = [(k, x, y) for k, (x, y) in enumerate(zip(la, lb)) if x != y]
assert len(la) == len(lb) and len(changed) == 1 and changed[0][0] == 4, f"model_settings diff: {changed}"
print("GATE PLATE-NAME: PASS - only", MS, "line", changed[0][0] + 1, "changed:")
print("  -", changed[0][1].decode().strip()); print("  +", changed[0][2].decode().strip())
# negative control: an extra one-byte change in plate_2.gcode must be detected
ctl = dst + ".ctl"
with zipfile.ZipFile(ctl, "w") as zc:
    for info in b.infolist():
        d = b.read(info.filename)
        if info.filename == "Metadata/plate_2.gcode":
            d = d[:-1] + bytes([d[-1] ^ 1])
        zc.writestr(info, d, compress_type=info.compress_type)
c = zipfile.ZipFile(ctl)
cdiff = [n for n in a.namelist() if a.read(n) != c.read(n)]
print("  control (one byte flipped in plate_2.gcode) ->", "FAIL (expected FAIL) NEGATIVE CONTROL OK" if cdiff != [MS] else "PASS - CONTROL BROKEN", cdiff)
import os; os.remove(ctl)
print("sha256", hashlib.sha256(open(dst, "rb").read()).hexdigest(), dst)
