"""N7 kit-21 gate K-PROJ (c3_sliced_check-style): every print-file plate is byte-equal to its editable-project plate, the project
md5 members are right, and the project objects that were not replaced are byte-equal to the published N6 projects.
usage: kit21_projcheck.py PRINT.gcode.3mf AIRFRAME.3mf GEAR.3mf [--six] [--p1] (--p1: airframe object_1 was replaced)"""
import sys, re, zipfile, hashlib
from pathlib import Path

a = sys.argv[1:]
six = "--six" in a
p1rep = "--p1" in a
pf, air, gear = (Path(x) for x in [x for x in a if not x.startswith("--")][:3])
PUBDIR = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf")
MAP = {1: ("air", 1), 2: ("air", 2), 3: ("air", 3), 4: ("gear", 1), 5: ("gear", 2), 6: ("air", 4), 7: ("gear", 3)}
if six:
    MAP.pop(7)
H = lambda b: hashlib.sha256(b).hexdigest()
zp, za, zg = zipfile.ZipFile(pf), zipfile.ZipFile(air), zipfile.ZipFile(gear)
Z = {"air": za, "gear": zg}
nplates = lambda z: len([n for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)])

def plates_of(z):
    return {int(re.search(r"(\d+)", n).group(1)): z.read(n) for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}
def md5s_of(z):
    return {int(re.search(r"(\d+)", n).group(1)): z.read(n).decode().strip().upper() for n in z.namelist()
            if re.fullmatch(r"Metadata/plate_\d+\.gcode\.md5", n)}
P = plates_of(zp)
PR = {k: plates_of(z) for k, z in Z.items()}
PM = {k: md5s_of(z) for k, z in Z.items()}

def check(P, PR, PM):
    bad = []
    if sorted(P) != sorted(MAP):
        bad.append(f"print file plates {sorted(P)} != {sorted(MAP)}")
    for n, (proj, k) in MAP.items():
        g = PR[proj].get(k)
        if g is None or P.get(n) != g:
            bad.append(f"P{n} != {proj} plate {k}")
        elif hashlib.md5(g).hexdigest().upper() != PM[proj].get(k):
            bad.append(f"{proj} plate {k} md5 member wrong")
    for proj in PR:
        extra = sorted(set(PR[proj]) - {k for p, k in MAP.values() if p == proj})
        if extra:
            bad.append(f"{proj} plates {extra} not in the print file")
    return bad

bad = check(P, PR, PM)
print(f"GATE K-PROJ plates: {'PASS' if not bad else 'FAIL ' + '; '.join(bad)} ({len(MAP)} print plates = airframe {nplates(za)} + gear {nplates(zg)} project plates, byte-equal, md5 OK)")
ok = not bad

pa, pg = zipfile.ZipFile(PUBDIR / "AirbusA380-P2S.3mf"), zipfile.ZipFile(PUBDIR / "AirbusA380-gear-P2S.3mf")
REPL = ("3D/Objects/object_1.model", "3D/Objects/object_13.model") if p1rep else ("3D/Objects/object_13.model",)
kept_a = [n for n in pa.namelist() if n.startswith("3D/Objects/") and n not in REPL]
kept_g = [n for n in pg.namelist() if n.startswith("3D/Objects/")]
diff = [n for n in kept_a if za.read(n) != pa.read(n)] + [n for n in kept_g if zg.read(n) != pg.read(n)]
print(f"GATE K-PROJ objects: {'PASS' if not diff else 'FAIL ' + str(diff)} (airframe {len(kept_a)} kept object files incl. N-doors, gear {len(kept_g)} object files byte-equal to published N6; replaced: airframe {'object_1 (P1 body), ' if p1rep else ''}object_13 (P6 stand))")
ok &= not diff

ctl = []
n1 = 1
P_bad = dict(P); g = bytearray(P[n1]); g[len(g) // 2] ^= 1; P_bad[n1] = bytes(g)
ctl.append(("P1 one byte flipped in the print file", bool(check(P_bad, PR, PM))))
PR_bad = {k: dict(v) for k, v in PR.items()}
g = bytearray(PR_bad["gear"][1]); g[100] ^= 1; PR_bad["gear"][1] = bytes(g)
ctl.append(("gear plate 1 (P4) one byte flipped in the project", bool(check(P, PR_bad, PM))))
PR_sw = {k: dict(v) for k, v in PR.items()}
PR_sw["gear"][2], PR_sw["gear"][3] = PR["gear"][3], PR["gear"][2]
ctl.append(("gear plates 2/3 swapped", bool(check(P, PR_sw, md5s_of(zg) and {**PM, "gear": {**PM["gear"], 2: PM["gear"][3], 3: PM["gear"][2]}}))))
PR_pub = {"air": plates_of(pa), "gear": PR["gear"]}
ctl.append(("published N6 airframe project in place of the kit-21 one", bool(check(P, PR_pub, {"air": md5s_of(pa), "gear": PM["gear"]}))))
PM_bad = {k: dict(v) for k, v in PM.items()}; PM_bad["air"][4] = "0" * 32
ctl.append(("airframe plate 4 md5 member wrong", bool(check(P, PR, PM_bad))))
first = pa.namelist()
diff_ctl = [n for n in kept_a if (za.read(n) if n != "3D/Objects/object_14.model" else za.read(n)[:-1] + b" ") != pa.read(n)]
ctl.append(("N-doors object file with its last byte changed", bool(diff_ctl)))
for name, failed in ctl:
    print(f"NEGATIVE CONTROL {'OK' if failed else 'FAILED'} K-PROJ: {name} -> {'FAIL' if failed else 'PASS'}")
ok &= all(f for _, f in ctl)
print("K-PROJ", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
