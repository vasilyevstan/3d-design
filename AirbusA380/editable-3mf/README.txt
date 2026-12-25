Editable sources for kit-n12 (N12, AirbusA380.gcode.3mf sha256 e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0).
There is NO single combined editable project: the kit is packed from SEVEN per-plate Bambu Studio project files covering its
nine plates (G1-gear-G1W-G1A-C1.3mf holds three plates: G1W, G1A and the C1 cost:false coupon plate). They are the exact source files
kit_chain read when packing (file sha256 in SHA256SUMS; KIT-PLATES checks every kit plate G-code against its plate in these files,
sha256 + md5, 9/9 PASS). Each carries the meshes, object-level extruder + per-object/modifier settings and its own G-code.

  file                         kit plate(s)        N12 status
  P1F-fore-body.3mf            P1F                 unchanged, byte-identical to N11/N10 (b15G f139c)
  P1A-aft-body-tail.3mf        P1A                 unchanged, byte-identical to N11 (T3oT1)
  P2-wings-stabs-spars.3mf     P2                  unchanged, byte-identical to N11 (graft B)
  P3-engines-ndoors.3mf        P3                  N12: charcoal spinner-tip starters (n12/air/p3/c)
  G1-gear-G1W-G1A-C1.3mf       G1W, G1A, C1        N12 gear e1 prod (r8 front-low stop pads; the G1W plate G-code equals N11's)
  STAND-s4a.3mf                STAND (+ coupon)    N12 stand s4a, 10 deg (replaces N11 STAND-b10s3c.3mf)
  P0-fit-proof.3mf             P0                  N12 gear p0n12

Not re-checked this round: the N11 re-slice reproduction check (re-slicing each changed file reproduces its shipped grams and time)
was not repeated for the N12 files. They are the pack sources byte for byte; print the packed AirbusA380.gcode.3mf.
Caveats: a re-slice is not byte-identical to the shipped G-code (slicer nondeterminism), so the gates hold only for the packed file;
object-level layer-height overrides are ignored by the CLI/GUI path (print-level settings apply).
