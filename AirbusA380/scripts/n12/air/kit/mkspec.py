"""Conductor re-pack per N12-lead-amend1: copy the builder's kit specs, change only P3 (charcoal starter) and, for kit-n12, C1 (N12 coupons)."""
import json
from pathlib import Path

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12")
P3C = str(R / "air/p3/c/P3.gcode.3mf")
C1N = str(R / "gear/e1/prod/sliced.3mf")
OUT = R / "conductor-pack"

for name, swap_c1 in (("n12", True), ("n12rl", False)):
    spec = json.loads((R / f"air/kit/kit-inputs-{name}.json").read_text())
    changed = []
    for p in spec["plates"]:
        if p["slot"] == "P3":
            changed.append(("P3", p["src"], P3C)); p["src"], p["plate"] = P3C, 1
        if p["slot"] == "C1" and swap_c1:
            changed.append(("C1", p["src"], C1N)); p["src"], p["plate"] = C1N, 3
            p["title"] = "C1 G1 control coupons (gear N12 e1 prod)"
    (OUT / f"kit-inputs-{name}.json").write_text(json.dumps(spec, indent=1))
    for c in changed:
        print(name, *c)
