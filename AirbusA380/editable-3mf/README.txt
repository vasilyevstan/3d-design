Editable sources for kit-b18 (N11, AirbusA380.gcode.3mf sha256 a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73).
There is NO single combined editable project: the kit is packed from SEVEN per-plate Bambu Studio project files covering its
nine plates (G1-gear-G1W-G1A-C1.3mf holds three plates: G1W, G1A and the C1 cost:false coupon plate). They are the exact source files
kit_chain v2 read when packing (file sha256 in SHA256SUMS; kit_chain binds their settings-record digest and plate G-code sha256 to
the packed kit, see data/kit-b18/kit-b18-packrec.json). Each carries the meshes, object-level extruder + per-object/modifier
settings (aft plate: Blocker-APU, Blocker-TAIL, Blocker-SHROUD; fore plate: Blocker-*, NSOCK-solid-collar, NCG ballast inset) and its own G-code.

  file                         kit plate(s)        N11 status
  P1F-fore-body.3mf            P1F                 unchanged, byte-identical to N10 (b15G f139c)
  P1A-aft-body-tail.3mf        P1A                 N11 T3oT1: T3 hinge groove, T1 upper rudder hinge, T7, M5 stbd APU intake (t1/w4/T3oT1-P1A)
  P2-wings-stabs-spars.3mf     P2                  N11 graft B: T5 elevator hinge + T6 split lines (t1/w4/B-P2)
  P3-engines-ndoors.3mf        P3                  unchanged, byte-identical to N10
  G1-gear-G1W-G1A-C1.3mf       G1W, G1A, C1        N11 gear d9 prod
  STAND-b10s3c.3mf             STAND (+ coupon)    N11 stand s3c (replaces N10 STAND-b10s2c.3mf)
  P0-fit-proof.3mf             P0                  N11 gear p0d9 rebuild

Re-slice check (repo 3MF lesson): each changed file was re-sliced with the Bambu Studio CLI (--slice 0) as published; every plate
reproduces the shipped grams, per-slot grams and support flag exactly and the time within 1 s (data/editable-3mf-reslice-check.txt).
Every object carries object-level extruder metadata; single-material plates (gear, P0, stand) use print-level process settings, as in N10.
Caveats: a re-slice is not byte-identical to the shipped G-code (slicer nondeterminism, N7 G-ZONE), so print the packed
AirbusA380.gcode.3mf; object-level layer-height overrides are ignored by the CLI/GUI path (print-level settings apply).
