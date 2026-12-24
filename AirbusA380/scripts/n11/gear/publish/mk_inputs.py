"""final_run.sh step 1 (stand-env python): PY mk_inputs.py <kit.gcode.3mf> <stl-dir> <handoff.txt> <OUT> <supersedes text>
Writes inputs.json (next to this script) from inputs.template.json for this kit: kit / kit_stl_dir / kit_handoff (relative to R), kit_tag
(kit-bNN from the file name), kit_sha256 (the handoff's 'kit <path> sha256 <64>' line; final_run.sh checks the file against it),
kit_desc / airframe_label / ship_set (from the handoff rows), kitrows_dir (n11/gear/kitrows/<kit_tag>), swap_json, out_blend
(<OUT>/AirbusA380.blend) and supersedes. swap_rows is dropped: every blend object comes from the kit (kit_rows.py)."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = json.loads((HERE / "inputs.template.json").read_text())
R = Path(T["R"])
kit, sd, ho, out = (Path(a).resolve() for a in sys.argv[1:5])
sup = sys.argv[5]
txt = ho.read_text()
m = re.search(r"kit (\S+\.gcode\.3mf) sha256 ([0-9a-f]{64})", txt)
assert m, "no kit sha line in the handoff"
assert (R / m.group(1)).resolve() == kit, ("handoff kit path != the kit argument", m.group(1), kit)
tag = re.fullmatch(r"(kit-b\d+)\.gcode\.3mf", kit.name).group(1)
DESC = {"kit-b16": "P1A T3o aft (T3 hinge groove, T7, M5 starboard; T1, T2 and the M5 port withdrawn), P2 N10 stabilisers (T5/T6 withdrawn)",
        "kit-b18": "P1A T3oT1 aft (T1 upper rudder hinge, T3 hinge groove, T7, M5 starboard; T2, T4 and the M5 port withdrawn), "
                   "P2 graft B stabilisers (T5 elevator hinge, T6 split lines)"}
SHORT = {"kit-b16": "T3o aft, N10 stabilisers", "kit-b18": "T3oT1 aft, graft B stabilisers"}
assert tag in DESC, ("add the kit description for", tag)
rows = re.findall(r"^([0-9a-f]{64})  (\S+\.stl)  (.+)$", txt, re.M)
sub = "; ".join("%s %s %s" % (a, b, c[:8]) for a, b, c in re.findall(r"(\S+) sliced: (\S+\.3mf) sha256 ([0-9a-f]{64})", txt))
rel = lambda p: str(p.relative_to(R))
I = dict(T)
I.pop("swap_rows", None)
I.pop("p1a", None)
I.update(kit=rel(kit), kit_sha256=m.group(2), kit_tag=tag, kit_handoff=rel(ho), kit_stl_dir=rel(sd), kit_desc=DESC[tag], kit_short=SHORT[tag],
         kitrows_dir="n11/gear/kitrows/%s" % tag, swap_json=rel(HERE / "swap-kit.json"), out_blend=str(out / "AirbusA380.blend"), supersedes=sup,
         airframe_label="N11 %s (f139c fore + %s)" % (tag, SHORT[tag]),
         ship_set="N11 final = %s (%s sha256 %s; handoff %s; %d body-frame rows): P1F = N10 shipped fore f139c, %s; sub-kits %s; gear d9 prod "
                  "references (P0 = the kit plate), stand b10 s3c. Every blend object = its %s print STL registered into the body frame "
                  "(kit_rows.py -> %s)" % (tag, rel(kit), m.group(2), rel(ho), len(rows), DESC[tag], sub or "-", Path(rel(sd)).name,
                                           "n11/gear/kitrows/%s" % tag))
(HERE / "inputs.json").write_text(json.dumps(I, indent=1))
print("INPUTS %s %s stl %s handoff %s out %s" % (tag, m.group(2)[:8], rel(sd), rel(ho), out))
