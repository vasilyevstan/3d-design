# N9 final2 challenger — V1b, kit-23b

**VERDICT: ACCEPT** on the corrected gates. Packed kit SHA-256
`75e00185511375ba6dd1a07b4d4a47624158af496d9fb7182f2f90977bd1c6a9`;
P1 `c4ae8e63d3b9dfe9af2e4ea29d44c255cc757726caedb8a99cfb0b05c3965308`.
No model or repository edits. Results measure commanded stock from packed
G-code, not specimens printed on hardware.

| Gate | Specimen | Independent negative control |
|---|---|---|
| **P-NOZ-G PASS** | Union all model bead capsules on 18 midplanes, full X 281.40–282.45. Largest open exit gap **Ø0.109240 mm** vs **0.120**, at body Z 33.640165, circle centre (282.395366, −1.076830), **0.054634 mm** from exit. Largest open component whose MIC centre is farther than **0.35** measures **Ø0.002266 mm** vs **0.100** on this reconstruction (the forward extension is also **Ø0.002266**). As a stronger boundary check, erosion by radius 0.050 found **zero** non-enclosed components with any over-cap disk centre outside the exit band, even if the global MIC centre lies inside it. MIC solver tolerance 0.00001 mm; exact 0.050/0.060-radius erosion, no down-binning. | At Z 32.320165 cut only outer −Y capsules at X ≥282.25, including their half of the terminal turn (ownership split Y −0.764736 between the two axial tracks). **Ø0.199998 FAIL**, centre X 282.350001, W still **≥0.686169**, E still **≥282.450133** on that layer. Cutting only the axial strokes while retaining the whole end turn would wrongly give Ø0.061369; the fixture must include the outer half-turn. Separate skin-opening deletion at Z 31.960165 **FAIL Ø0.607913**, skin clearance zero. |
| **P-NOZ-W PASS** | Strict CAD-half-wall union: **0.400367 mm** minimum vs **0.400**, X 281.45–282.24. The inherited outer allowance yields **0.419989 mm**; the stricter reading binds this audit. | Replace actual intersecting tracks by 0.300 mm capsules over X 281.85–282.05 at Z 33.040165: **0.300005 / 0.300007 mm**, FAIL. |
| **P-NOZ-E PASS** | **36/36** finite same-half-wall components span X 281.45 and 282.24 with minimum connected reach **X 282.449590**, vs **282.400**. | Cut X 282.30–282.36 at Z 33.040165: raw reach **282.455520 / 282.455719**, connected **282.300000 / 282.300000**, FAIL. With two 0.02 × 0.02 tip flecks raw reach is **282.425 / 282.425**, connected stays **282.300 / 282.300**, FAIL. Delete +Y stock and the missing result fails rather than being skipped. |
| **L2′(c′) PASS** | Archived seated male, measured host entry minus male exit on frozen rays, including the 1,057 peg IDs. **0** new lateral witnesses. **5** new NLG +Z readings all **+0.115165 mm** versus limit **−0.024835** (N7 reference **−0.004835**). **6** lost BR shoulder columns informational. | Actual N7 BR +X receiver at L15 ray (148.000000, 10.785143, 8.560165) verified empty before depositing the specified capsule at (148.949589, 10.785143). **3** new rays; target **0.034437 mm** vs **0.064437**, FAIL; paired minima shift **0.000000**. BR −X metric control **0.070889 vs 0.073759**, FAIL; axis-only would falsely pass by **0.002870**. |
| **K-BYTES/B0 PASS** | P1 exactly equals standalone V1b and its embedded digest agrees. Against repo kit-21 `eee1ed38…`, P2–P7 each match byte-for-byte in G-code, MD5 member, plate JSON, both XML `<plate>` records, raw sequence records, and all five preview/picking images. Project settings, relationship files and objectless model match. P1 slot map matches baseline/standalone and project: **1 `#F3F1E9`, 2 `#383C42`, 3 `#A9ADB2`, 4 `#CF263B`**. | One flipped G-code byte per plate: **7/7** detected. Old kit `3a8cd338…`: raw G-code still matches but full B0 **FAIL**, six changed plate-name records. |
| **P-COST PASS** | **31:32:37 / 422.95 g / 4 slots**, vs **36:00:00 / 450.00 g / 4**. P1 **279→295** between-T or **280→296** including startup: **+16** either way; full kit **516** between-T changes. | In-memory fixture with one additional different T command yields **+17** in both counters, FAIL. |

The one disclosed internal void at Z **31.960165** is **Ø0.607815 mm**,
**0.441590 mm²**, X **281.421603–282.030305**. It is **0.398352 mm** from
skin, **0.419695 mm** from exit, and has no bore at that midplane. Above
and below leave **0.000000 / 0.002909 mm²** of the 0.025-eroded footprint
uncovered; maximum adjacent component overlapping the core is
**Ø0.035715 mm**, below **0.100**. All four exemption clauses hold.

Reproducers: [`n9_final2_probe.py`](n9_final2_probe.py),
[`n9-final2-nozzle.json`](n9-final2-nozzle.json),
[`n9-final2-kit23b-bytes.json`](n9-final2-kit23b-bytes.json),
[`n9-final2-kit23-bytes.json`](n9-final2-kit23-bytes.json),
[`n9-final2-kit23b-fit.json`](n9-final2-kit23b-fit.json).

```bash
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
F=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files
S="$F/A380-c3/review-N9"
B=AirbusA380/AirbusA380.gcode.3mf
V="$R/n9/r1/slice/v1b/P1-sliced.3mf"
K="$R/n9/r1/kit23b/AirbusA380-kit23b.gcode.3mf"
"$F/stand-env/bin/python" -B "$S/n9_final2_probe.py" nozzle "$K" "$B" "$V" "$S/n9-final2-nozzle.json"
"$F/stand-env/bin/python" -B "$S/n9_final2_probe.py" bytes "$K" "$B" "$V" "$S/n9-final2-kit23b-bytes.json"
"$F/stand-env/bin/python" -B "$S/n9_final_probe.py" "$K" "$B" "$V" \
  "$R/n7/r1/stand/run5/d5.json" "$R/n7/r1/src/scripts/n7_peg_expected_1057.json" \
  "$R/n7/r1/u11b" "$S/n9-final2-kit23b-fit.json" --only fit
```
