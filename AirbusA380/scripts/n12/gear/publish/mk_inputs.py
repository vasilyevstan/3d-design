"""final_run_n12.sh step 1 (stand-env python):
  PY mk_inputs.py <kit.gcode.3mf | printset SHA256SUMS> <stl-dir> <handoff.txt> <OUT> <supersedes text> <stand dir> <pitch> <pitch source>
Writes inputs.json (next to this script) from inputs.template.json: kit / kit_stl_dir / kit_handoff (relative to R), kit_tag, kit_sha256
(the handoff's 'kit <path> sha256 <64>' or 'printset <path> sha256 <64>' line; final_run_n12.sh checks the file against it), the stand
(b10s2_dir / stand_obj / stand_label from <stand dir>), pitch_world + pitch_source (the stand builder's settled S-AXIS pitch),
kitrows_dir (n12/gear/kitrows/<kit_tag>), swap_json, out_blend (<OUT>/AirbusA380.blend) and supersedes."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = json.loads((HERE / "inputs.template.json").read_text())
R = Path(T["R"])
kit, sd, ho, out = (Path(a).resolve() for a in sys.argv[1:5])
sup, stand, pitch, psrc = sys.argv[5], Path(sys.argv[6]).resolve(), float(sys.argv[7]), sys.argv[8]
txt = ho.read_text()
m = re.search(r"\b(kit|printset) (\S+) sha256 ([0-9a-f]{64})", txt)
assert m, "no 'kit|printset <path> sha256 <64>' line in the handoff"
assert (R / m.group(2)).resolve() == kit, ("handoff kit path != the kit argument", m.group(2), kit)
mode = m.group(1)
if mode == "kit":
    tag = re.fullmatch(r"(kit-[\w.-]+?)\.gcode\.3mf", kit.name).group(1)
    desc = "final kit %s (%s)" % (tag, kit.name)
else:
    tag = "printset-" + sd.name
    desc = ("N12 pre-kit print set %s: P1F/P1A/P2/C1/G1W = kit-b18 bytes, G1A = e1 sliced.3mf plate 2 (r8 alloy bogie pads), P0 = p0n12, "
            "Stand-1 = %s sliced.3mf, P3 = %s" % (sd.name, stand.name, re.search(r"P3 = ([^;]+?)(?:; |\.)", txt).group(1)))
rows = re.findall(r"^([0-9a-f]{64})  (\S+\.stl)  (.+)$", txt, re.M)
sub = "; ".join("%s %s %s" % (a, b, c[:8]) for a, b, c in re.findall(r"(\S+) sliced: (\S+\.3mf) sha256 ([0-9a-f]{64})", txt))
rel = lambda p: str(Path(p).relative_to(R))
I = dict(T)
I.update(kit=rel(kit), kit_sha256=m.group(3), kit_mode=mode, kit_tag=tag, kit_handoff=rel(ho), kit_stl_dir=rel(sd), kit_desc=desc,
         kit_short=tag, kitrows_dir="n12/gear/kitrows/%s" % tag, swap_json=rel(HERE / "swap-kit.json"), out_blend=str(out / "AirbusA380.blend"),
         supersedes=sup, b10s2_dir=rel(stand), stand_obj="stand-%s" % stand.name, stand_label="N12 %s (%s)" % (stand.name, rel(stand)),
         pitch_world=pitch, pitch_source=psrc,
         stand_gates=dict([("N12 %s" % stand.name, rel(stand.parent / (stand.name + "-gates-world.log")))] * (stand.parent / (stand.name + "-gates-world.log")).exists()
                          + [(k, v) for k, v in T["stand_gates"].items() if not k.startswith("N12 ")]),
         airframe_label="N12 %s (kit-b18 airframe: f139c fore + T3oT1 aft, graft B stabilisers)" % tag,
         ship_set="N12 = %s (%s sha256 %s; handoff %s; %d body-frame rows): %s; sub-kits %s; gear e1 prod references, stand %s. Every blend "
                  "object = its %s print STL registered into the body frame (kit_rows.py -> n12/gear/kitrows/%s)" % (
                      tag, rel(kit), m.group(3), rel(ho), len(rows), desc, sub or "-", rel(stand), sd.name, tag))
(HERE / "inputs.json").write_text(json.dumps(I, indent=1))
print("INPUTS %s %s %s stl %s handoff %s stand %s pitch %.3f out %s" % (mode, tag, m.group(3)[:8], rel(sd), rel(ho), rel(stand), pitch, out))
