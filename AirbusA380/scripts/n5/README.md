# N5 scripts (MERIDIAN 380, kit-11 x 1.45460, gear fixed down)

- These are the `n5_*.py` build and gate scripts plus `memguard.py`. Generic helpers (c2_*, c3_*, coupon_*, airframe_plates, ...) are imported from `../` (AirbusA380/scripts). Those helpers are byte-identical to the repo copies.
- Paths resolve relative to the script location: `N5 = parents[2]` is the N5 work root, and `R = parents[3]` is the round root that holds the kit-11 inputs (kit-11/, pose-13/, fair-09/, fair-08n/, roof-stand-05/, n4/src/scripts). To rebuild, put the scripts in `<R>/n5/src/scripts/` with those inputs next to them.
- Run every heavy step under `memguard.py` (16 GB RSS, 15 GiB free disk).
- Order:
  1. Body: n5_body_fb2, n5_p1, n5_g1, n5_sitecheck, n5_g12.
  2. Wing: n5_wing, n5_surfaces.
  3. Gear: n5_gear, n5_gearkit, n5_legfix, n5_gearplates, n5_g9, n5_g9w2, n5_c03, n5_g7l.
  4. Stand: n5_stand, n5_g14c.
  5. Kit: n5_kit14 (gear project) or n5_kit, then n5_sliced, n5_sliced_check, n5_g13.
  6. Views: n5_scene, n5_g15, n5_f2pair.
