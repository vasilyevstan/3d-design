Editable sources for kit-b15G (N10). There is NO single combined editable project for b15G: the kit is packed from
seven per-plate Bambu Studio project files, listed here with SHA256SUMS. These are the exact source files kit_chain v2 read
when packing (file sha256 below; P1F and gear also in data/SHA256SUMS-b15G); kit_chain binds their settings-record digest
("recipe" in data/kit-b15G-packrec.json) and their plate G-code sha256 to the packed AirbusA380.gcode.3mf. Each carries the meshes, the per-object and
modifier settings (fore plate: Blocker-*, NSOCK-solid-collar, NCG ballast inset) and its own sliced G-code.
Caveats: Bambu Studio re-slices on open/edit, so a re-slice is NOT byte-identical to the shipped G-code (the slicer is
nondeterministic at the ~0.8 mm^2 per-layer level, see N7 G-ZONE); and object-level layer-height/resolution overrides in
these projects are ignored by the Bambu CLI/GUI path we use (print-level settings apply). The packed
AirbusA380.gcode.3mf is print-only and carries no editable object overrides. The N9 files AirbusA380-P2S.3mf and
AirbusA380-gear-P2S.3mf are stale (N9 geometry) and should be removed.
