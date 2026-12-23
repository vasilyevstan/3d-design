"""u10p (post-STOP, no geometry change): tie the shipped kit-20 bytes to the gate inputs.
P4: sha256(kit-20 Metadata/plate_4.gcode) must equal the staged reopened P4 (kit20/p4gates/p4-u10-reopened/sliced.3mf plate_1).
P6 (stand D5): kit-20 Metadata/plate_6.gcode is staged as plate_1 of OUT/peg-kit20-run/sliced.3mf with run5 d5.json and
g-stand.json, so the A9/A5 peg gate's own 'deposit unchanged' row checks the kit-20 bytes against the gated D5 deposit."""
import hashlib, json, shutil, sys, zipfile
from pathlib import Path

R = Path(sys.argv[1]); OUT = Path(sys.argv[2])
KIT = R/"u10/kit20/out/AirbusA380.gcode.3mf"
sha = lambda b: hashlib.sha256(b).hexdigest()
ok = True
with zipfile.ZipFile(KIT) as z:
    g4, g6 = z.read("Metadata/plate_4.gcode"), z.read("Metadata/plate_6.gcode")
with zipfile.ZipFile(R/"u10/kit20/p4gates/p4-u10-reopened/sliced.3mf") as z:
    s4 = z.read("Metadata/plate_1.gcode")
kj = json.loads((R/"u10/kit20/out/kit20.json").read_text())["plates"]
r4 = sha(g4) == sha(s4) == kj["4"]["gcode_sha256"]
print("CHECK kit-20 P4 bytes: kit plate_4.gcode %s, staged reopened P4 plate_1 %s, kit20.json %s -> %s"
      % (sha(g4), sha(s4), kj["4"]["gcode_sha256"], "IDENTICAL" if r4 else "DIFFERENT"))
ok &= r4
run = OUT/"peg-kit20-run"; run.mkdir(parents=True, exist_ok=True)
for f in ("d5.json", "g-stand.json"):
    shutil.copy2(R/"stand/run5"/f, run/f)
with zipfile.ZipFile(run/"sliced.3mf", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("Metadata/plate_1.gcode", g6)
gs = json.loads((run/"g-stand.json").read_text())["gcode_sha256"]
r6 = sha(g6) == kj["6"]["gcode_sha256"]
print("CHECK kit-20 P6 (stand D5) bytes: kit plate_6.gcode %s, kit20.json %s -> %s; run5 g-stand.json %s; staged %s"
      % (sha(g6), kj["6"]["gcode_sha256"], "IDENTICAL" if r6 else "DIFFERENT", gs, run/"sliced.3mf"))
ok &= r6
sys.exit(0 if ok else 1)
