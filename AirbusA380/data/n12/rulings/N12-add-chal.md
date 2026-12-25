# N12 challenger — final addendum (A2.3/A2.4)

**Release verdict: ACCEPT** on the following frozen pair, with the lead's disclosed centred-only gear swing scope. The deposited lift and its required K-NECK control are complete. K-NECK proves detection of a planted interference during lift-off; it does not distinguish full-angle sampling from endpoint sampling.

- `R/n12/conductor-pack/kit-n12.gcode.3mf`: `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`.
- `R/n12/publish/gear/AirbusA380.blend`: `cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`.

`R` is `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012`. Scope: independent spot-check of the unchanged packed P3, final blend and stand, and staged publish hashes. Part 1 results and the completed C1-MATCH v2 controls are in `N12-chal-val.md`.

## C01 — final artifact and publish-set identity: PASS

Independently streamed the two SHA-256s above and hashed every entry of the **restaged** `R/n12/publish/gear/SHA256SUMS` (`da3fd0aa1051795f810ef8a2947d3f61e3b64923a2ac62b895a46a6ed206bfa5`, 19:20:25 EET; supersedes `28bddbf3…`). **213/213** entries match, with 213 unique relative paths and no symlinks; `shasum -a 256 -c` also returns 213 OK / 0 BAD. `publish-files.txt` adds the manifest itself, making **214** paths. The other **28** files in the staging directory are the explicitly excluded reproducible N11 render tree and `display-geo.npz`. The restaged `DISCLOSURE-kitmatch.md` hashes to `89767c4eb133c0a2eaf4309f679839e07660ce4bc7b8a82a7c5ba352a58462e0`; both frozen input hashes remain unchanged. Eleven owner boards are present in the hashed set; the final manifest records **8/8** board checks true. `gear/fin/final-run.out` (run 2, DONE 19:12:27) records KIT-PLATES **9/9**, KIT-MATCH **115/115** across 58 printed parts, and **11/11** negative controls. I checked the bindings and hashes, not a rerun of all 115 geometry comparisons.

The staged conductor `kit-inputs-n12.json` ends with the correct amendment assignments: C1 e1 `34a4aae2` and P3 N12 charcoal `6f5341ca`. For clarity, keep only that current assignment in `note` (an earlier segment still says N11 P3 and b18 C1, but is superseded by the final segment). No kit-byte change is needed. The documentation draft expressly discloses that the centred-only swing gate does **not** certify the **0.11 mm** loaded off-bearing play; no physical P0/kit print is claimed.

## C02 — P3 material assignment: CLOSED

Opened the exact final BLEND, grouped connected faces from actual mesh edges, and read polygon material slots and Principled BSDF base colours. All four starters (InL, InR, OutL, OutR) are distinct connected components in `GP7270-<E>-2`, **96 vertices/188 faces apiece**. All **752** faces use `AMS2 charcoal #383C42` (linear RGB 0.039546/0.045186/0.054480), not an object-name inference. Component bounds are **2.60010 × 1.45457–1.45462 × 1.45457–1.45462 mm**. P3's packed G-code is `6f5341ca1eeae355…`; the released slot and source slice match.

Recounted ID-image pixels under the two registered cameras: N12 **0/0 white**, **832/828 charcoal**, **0/0 other**. The actual N11 control has **833/831 white**, **0/0 charcoal**, so it fails the same zero-white criterion. The final log attributes positive charcoal reads to every engine in at least one camera (**513/511/319/317** px); hidden-starter and reverted-one-starter controls both fail. This verifies the charcoal substitution, not removal of the starter.

## C06 — final-blend and packed tail strike: CLOSED

Queried evaluated Stand and Table scene matrices after view-layer update, registered the body on fore-white and checked aft-white (max residuals **1.81e−6 / 2.59e−6 mm**). Fitted the actual bogie rotations from paired alloy meshes; clipped **24 exterior meshes** against the rearmost outer-tread X plane at each tested state, including edges crossing the cut. The saved pose is **9.858999°** with **+3.001739 mm** clearance (runway Z 47.166205, body Z 50.167944). World angles WR/WL/BR/BL are **+7.8391/+7.8500/+2.1101/+2.1401°**.

| Reader/check | Measured result |
|---|---|
| Independent final-blend spot check, 10.25°/−0.5° | **+2.432197 mm**; cut X **196.144775**; limiting fore-white body point **(245.107729, −0.000012, 12.700228)**. The finalized reader independently reports the same minimum in its 348-state band sweep. |
| Packed replay of the same state | **+2.376587 mm**; cut X **196.14149**; P1F bed Z **4.52**, G-code index **513259**, body **(245.29870, 0.00069, 12.67521)**; lowest tread A0-BL, P6 Z **0.80**. |
| A2.3 | **min +2.376587 ≥ +2.00 mm**; reader difference **0.055610 ≤ 0.20 mm**. |
| Actual N11 blend `0f02364e…`, 14.88° | **−5.468330 mm**; FAIL as required. |
| Same final N12 blend at 11.25°, hang −0.5/0/+0.5° | **+0.726088 / +0.822800 / +0.919231 mm**; all FAIL against +2.00. +10 mm world-Z shift changed the spot checks by **0 mm** at reported precision. |

The earlier fixed-cut air reader (+2.2689/+2.3290) is withdrawn, not the evidence above.

## C07 — deposited S-STAND: CLOSED

Independently extracted kit P7 G-code `c98026832589a0ca2c84a4b08cbcf23e68c30493eee4f7c2150a02db55deb4ee`, byte-equal to s4a's slice. Bounded the layer bead capsules in Y and Z, registered the e1 hang/fixed bodies, swept the table geometry from −7° through each upper angle with a **0.5°** mesh grid and subtracted the angular half-step displacement (up to **0.057 mm** on the limiting body gear); also bounded the interval between loaded pitch samples. Ignoring X only reduces separation. The independent lower bound is **4.40976 mm** for static and sweep: BL-bogie-B alloy inward extent **8.61000**, stand maximum half-width **4.20024** where gear and stand heights can coincide. The builder's deposited three-dimensional readings are **4.575 mm static** vs **0.50**, and **4.410 mm sweep** vs **0.15**, using **19** registered bodies. Its static witness is BR-bogie-B at **(1.34, 8.64, 53.81)**, CG 161.797 and 9.859°, and the sweep witness is BR-bogie-B at 2° and CG 166.775.

The official deposited world run stopped after the nominal sweep; its widened-neck line is for predicted gear (**0.007/0.001 mm**, FAIL). Independently widened the packed stand's bead-outline slabs to **±9.5 mm** with the same layer scaling. A BL-bogie-B charcoal vertex at world **(1.058, −9.241, 48.079)** enters the widened P7 slab at bed **Z 48.08**, stress seat 9.907° and bogie angle 8.5°: measured **0.000 mm** distance versus **0.15 mm** required. The empty-input control also fails with **19 missing** bodies. The predicted run's stand-only S-PRINT is on the same packed P7 bytes, not an extrapolation across stand variants.

## C08 — G-LIFT v4d nominal and required K-NECK: CLOSED

The deposited run `air/s4/s4a-glift-d-dep.log` names the e1 hang set, the P7 SHA above, and the same packed P1F G-code `669ed9a8…` used for the 0.05 mm belly grid and slab-side samples. Verified the **0.080 mm** cover rationale against the saved generator (the 0.05 mm sampled edge/tread bound is **0.0791 mm**). Four seat poses and **109** bogie angles through the largest upper endpoint, at 0.25°, are reported. The lift samples include the exact **14.0441 mm** end, not just the 0.05 mm lattice.

| Check | Deposited reader / control |
|---|---|
| Non-rib | **0.181 ≥ 0.100 mm**, rear at t=0. |
| Ribs | **86** isolated layers, worst change **+0.0000 ≥ −0.0100 mm**. |
| Non-mating | **0.430 ≥ 0.300 mm** conservative; exact **0.535 mm**, off-pad belly at **(−7.945, −4.700, 59.906)**, CG 161.797, pitch 9.859°, t=0. |
| L1, 5° off-axis | **−0.675 mm** overlap at t=9.95, front; FAIL as required. |
| L2, 0.230 mm stand shift | **0.200 mm** conservative; FAIL as required. |
| K-BUMP, 0.30 × 0.30 × 0.50 mm off-pad belly plant | **0.246 mm** conservative at t=0; FAIL as required. |
| K-NECK, 0.6 mm radius neck plant | **−0.266 mm** conservative at BR-bogie-B **+9.00°**, t **6.05 mm**; FAIL as required against 0.30. The deposit and prediction agree. |

At 19:30 EET, read the final numerical control in both v4d logs, not the earlier nominal `GATE G-LIFT v3 -> PASS` or the nominal-only exit status. The deposited plant extends **4.360 mm** from **(2.695, 4.200, 55.280)** over layers **Z 54.68–55.88**, seeded against BR-bogie-B **−5.75°** at CG 166.775 (original separation **4.410 mm**). At the logged full-sweep witness I independently found BR-bogie-B charcoal inside a subset of that planted stock using packed P7 slab edges and the registered gear vertices: **0.05998 mm** penetration at **(2.95001, 8.69266, 54.98002)**, bed Z **55.04**, pitch **9.907°**. The probe used 0.50 mm instead of 0.60 mm radii to cover the reconstructed column direction and printed-coordinate rounding; subtracting the 0.150 + 0.031 + 0.025 mm margins gives approximately **−0.266 mm**, agreeing with the reader.

**Control limitation (disclose, no model change):** The endpoint-only diagnostic also reads **−0.266 mm**, so do not claim the plant can only be found with intermediate-angle samples. v4d's endpoint INFO uses the global W maximum (+19.14°), omitting distinct B upper endpoints (+13.30/+13.35°). An independent restricted probe found **0.05996 mm** penetration at the actual BR hang and t **6.65**, and **0.05999 mm** at BR's +13.30° upper endpoint and t **1.80** (both stress pitch **9.967°**), confirming the limitation even with per-hand endpoints. The ruled full-angle gate does include the B endpoints and its required planted fault is detected.

## Final

**ACCEPT** on frozen kit `e62fb58e…` and blend `cee0dadf…`; both full SHA-256s above rechecked unchanged. `s4a-glift-d-dep.log:54` satisfies C08: the full-angle reader reports **−0.266 mm < 0.300 mm** at BR-bogie-B **+9.00°**, lift **6.05 mm**, with `NEGATIVE CONTROL OK`. The endpoint-only FAIL is informational and does not establish intermediate-angle discrimination.
