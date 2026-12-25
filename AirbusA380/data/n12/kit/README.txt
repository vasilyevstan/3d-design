N12 conductor re-pack (2026-12-25 16:55-17:10). The builder's kit-n12 23d8e7c3 packed P3 = N11 white starter (f92c1c5f)
and C1 = d9 (44a9b87e), against binding N12-lead-amend1. It was chased at 16:20 and 16:40 with a 16:55 deadline; the conductor re-packed.
Only the P3 and C1 sources changed (mkspec.py). Tools: n11/air/work/a3_kit.py, kit_chain.py (KC_STALE_STAND = n11/air/b10/s3c/sliced.3mf,
because b10/s2 was cleaned), n12/air/kit/byte_id.py, n12/air/ts/g_tailstrike.py.

kit-n12.gcode.3mf   sha256 e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0
  P3 c/P3 6f5341ca1eea 9.326 h / 127.13 g / 233 (cap 9:25 / 128 / 235 PASS); C1 e1/prod p3 34a4aae2afad
  KIT 54.42 h / 684.64 g / 686 vs 68 / 920 / 800 PASS; G1W+G1A+P0 3.394 h / 38.27 g / 74 vs 3:35 / 40.2 / 78 PASS; STAND 1.487 h / 21.35 g PASS
  kit_chain bad=[] controls 6/6; BYTE-ID P1F/P1A/P2 == kit-b18 PASS, flip ctl FAIL OK
  G-TAILSTRIKE (hang n12-dep-hang.json, gear e1/prod) min over 9 states +2.2689 @10.25 hang-0.5 DEPOSIT PASS; 11.25 ctl +0.6553 FAIL OK
kit-n12rl.gcode.3mf sha256 ff714b428976f41dcc087d7cc13e9ea478d5e626bf41cf5d2a6801938d4bae90 (ruled alternative, unpublished)
  P3 charcoal 6f5341ca1eea; gear plates d9 (G1A db943c6e, C1 44a9b87e, P0 d3ce202f); KIT 54.43 h / 684.67 g / 686 PASS
  kit_chain 6/6; BYTE-ID PASS; G-TAILSTRIKE +2.7174 PASS; 11.25 ctl +1.3661 FAIL OK
Superseded: n12/air/kit/kit-n12.gcode.3mf 23d8e7c3, kit-n12rl.gcode.3mf 88bc91d5.
