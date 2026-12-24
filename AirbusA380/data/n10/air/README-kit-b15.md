
## Print-only archive (kit_chain v2, final challenger item 1)
The packed kit (`kit-b15F.gcode.3mf`) is a print-only archive. Its `Metadata/model_settings.config` holds only the plate records
(plater_id, plater_name, filament_map_mode, filament_maps, filament_volume_maps, file refs) and **no `<object>` records,
so it carries no editable object or part overrides**. Every editable recipe (per-object and per-part settings) lives
in the source 3MF of each plate. `work/kit_chain.py` digests these source recipes separately (K-RECIPE, Section A).
The pack-only metadata is gated per plate (K-PACK, Section B), for all nine plates including P1A, P2 and P3:
- the model_settings plate record and the slice_info plate record: index, filament_maps, limit_filament_maps,
  the object list, and every filament record;
- plate_N.json, gcode.md5, the thumbnails and filament_sequence.

Each record is re-derived from the source and matched against the frozen release record `kit-b15F-packrec.json`.
A packed `<object>` record fails the gate.
Controls: on in-memory pack copies, with every source and G-code byte frozen, these must fail, and do:
P1F filament_maps 4 4 4 4, P1A slice_info maps, a P2 object removed, P3 used_g +1, a stale stand source, and an injected
`<object>`. Log: `kit-chain-v2-b15F.log`.
