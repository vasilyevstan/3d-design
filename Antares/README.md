# Antares: 150 mm sedan

This is a personal, non-commercial look-alike of the owner's first car, an early-1990s European executive four-door sedan. Like a game car, it is unbranded: it carries no maker's name, lettering, badge or registration number.
- **Paint:** satin dark green, almost black.
- **Windows:** open, with no glass.
- **Rear:** a boot spoiler.
- **Headlamps:** no headlamp wipers.

The work runs in two phases:
- **Phase A:** the closed exterior, judged on likeness only until the owner says it is 10/10.
- **Phase B:** opening doors, bonnet and boot, printed already assembled on a Bambu Lab P2S with no glue.

## Round 20: design first

Rounds 1–18 built the car from a 400-object generator (tag [`antares-r18-final`](https://github.com/vasilyevstan/3d-design/tree/antares-r18-final/Antares)). Round 19 rebuilt it as one subdivision shell fitted to a station table (tag [`antares-r19-final`](https://github.com/vasilyevstan/3d-design/tree/antares-r19-final/Antares)). It became recognisable, about 4/10 in the owner's eye, but its surfaces were lumpy and its parts did not meet. The reason, after a five-model review ([REVIEW.md](REVIEW.md), Step 60): the shape was guessed through Blender builds, never finished on a drawing, and the cage was dragged onto noisy traces with trim stuck on top.

Round 20 separates the two jobs:
1. **Design in 2D (plain Python, no Blender).**
   - About 13 smooth master curves, each typed (crease, shut, step, inset, proud) and sourced.
   - They are drawn over the registered photographs, the factory dimension drawings and points triangulated from several photographs of the same body.
   - Four sheets (body curves, line layout, face, tail) must each pass one number before any 3D starts.
   - The sheets are published as a short design book.
2. **Build in 3D once, from the curves.**
   - One mirrored, regular subdivision cage.
   - Shut lines, strips, lenses and grille pressed into that skin: no Booleans, no decals.
   - Wheels, mirrors, handles and the exhaust as separate keyed parts.
   - A fault seen in 3D is fixed in its sheet.
3. **Loop until the owner says 10/10.**
   - Every cycle must make a change he can see.
   - Each cycle ends with a "still wrong" line: the worst view and the three largest residuals in mm.

## Dimensions (target)

| | Model | Reference car |
| --- | ---: | ---: |
| Scale (by length) | 1:31.63 | |
| Length | **150.0 mm** | 4,744 mm |
| Wheelbase | 87.3 mm | 2,761 mm |
| Width (body) | 55.6 mm | 1,760 mm |
| Height | 45.2 mm | 1,429 mm |
| Front / rear track | 46.7 / 47.4 mm | 1,477 / 1,500 mm |

## Files

| File | Use |
| --- | --- |
| `agents/ref/` | `dimensions.json` (factory dimensions at scale), the registered cameras of the photographs (`cameras/`), the feature lines traced on them (`lines/`), the wheel circles and the protected cues. The photographs and brochure pages themselves are never committed. |
| `agents/OWNER_REMARKS.md` | The owner's remarks, R1–R48, and the trim sheet. |
| `REVIEW.md` | The review log, Steps 0–61 onwards. |
| `scripts/refs.py` | Registers the photographs' cameras and triangulates 3D points from several photographs (bundle adjustment); writes `agents/ref/points-solved.json`. |
| `scripts/design.py`, `scripts/design_seed.py` | The round-20 design stage: `seed [--keep design.json]`, `tune <curves> [--group]`, `sheets` (the design book in `views/r20/`, photo overlays outside the repository; exits 1 if a sheet fails; `--no-images` writes nothing), `roster`. |
| `agents/ref/design.json` | The design: 55 typed curves (profiles, band plans, lines drawn on the bands, lamps, fog lens and recess, grille, plate, front bumper seam, glasshouse headers, C-pillar edge, divider) with their evidence and rules. |
| `agents/ref/design-roster.json` | The required rows of each sheet, frozen by `design.py roster`; a sheet fails when one is missing or demoted to shown-only. |
| `scripts/body.py` | The round-20 body builder (builds 1–3, none shipped). `fit_cage` fits a regular subdivision cage to the design curves with a bending penalty. `Blender -b --factory-startup -P scripts/body.py -- OUTDIR 4 --bare` gives the fitted bare skin and its rejection test; without `--bare` it runs the full build with checks and renders. |
| `scripts/blueprint.py` | The round-19 station table generator, kept to seed the first round-20 design. |
| `scripts/details_p1.py` | P-1: moves exact lamp, plate and panel outlines from the design onto iteration 37's own surface and builds them with gates. `python3 details_p1.py export OUT`, then `Blender -b COPY.blend -P details_p1.py -- build OUT ITEMS --save X.blend`, then `python3 details_p1.py g2 OUT` for the photo rows. |
| `scripts/ca_gates.py` | C-A gates on rendered ray maps: lamp-cell colour (GC1), no bar (GC2), cell visibility (GC3), other objects unchanged (GC6), the band-to-pocket gap and the tail-panel brightness (G8). |
| `scripts/rear_spans.py`, `scripts/rear_metrics.py`, `scripts/landmarks.py` | Rear-view measurements on ray maps: frozen homologous rear spans (lamp, plate, chrome), the per-view photo-match metrics (`rear_metrics.py` loads the legacy `m2views.py` from `$ANTARES_TOOLS`, outside the repository) and photo/render landmark crops. |
| `scripts/details_cb.py` | C-B, the glasshouse on the C-A model: window chrome loop (b1), black B-pillar (b2), divider (b3), C-pillar band and local re-fair (cage). `python3 details_cb.py curves OUT.json` evaluates the design curves for Blender; `Blender -b C-A.blend -P details_cb.py -- build side,b1,b2,b3 OUT.blend` builds (settings via `CB_*` environment variables, the shipped set in REVIEW.md Step 67); `probe`, `hash` and `raymap` produce the gate inputs. |
| `scripts/details_cc.py` | C-C, the tail corner on the C-B model: spoiler lip (cc2), boot-lid corner shut line (cc3), rear chrome strip as one seated sweep (cc4) and plate pocket with its rim (cc5); cc1, the lid-corner roll, is kept but not shipped. `Blender -b C-B.blend -P details_cc.py -- build cc2,cc3,cc4,cc5 OUT.blend` (settings via `CC_*` environment variables, the shipped set in REVIEW.md Step 68); `probe`, `hash` and `raymap` produce the gate inputs. |
| `scripts/details_cd.py` | C-D, the nose on the C-C model: bumper lip and seam (`d2l`, `d2s`); the spoiler ends sunk into the skin (`d2s` with `CD_D2_SINK`) and the lamp-top fit (`d1`) are kept but not shipped; the fog lamps are moved by `details_p1.py` with `P1_FOG_D4=1`. `python3 details_cd.py curves OUT.json` evaluates the design curves; `Blender -b IN.blend -P details_cd.py -- build ITEMS OUT.blend` builds (settings via `CD_*` environment variables, the shipped chain in REVIEW.md Step 69); `probe` and `raymap` produce the gate inputs. |
| `scripts/details_caa.py`, `agents/ref/boot-strip.json` | C-AA: round both boot shoulders and fit the upper shut strip to the deck. Rebuild from C-D as described in REVIEW.md Step 70. |
| `scripts/details_cac.py` | C-AC: apply the rear lamp, centre panel and plate rim materials to C-AA (REVIEW.md Step 71). |
| `scripts/details_caf.py`, `agents/ref/front-split.json` | C-AF: retrim the headlamp and indicator lenses and move the lower frame joint on C-AC (REVIEW.md Step 72). |
| `scripts/details_caj.py` | C-AJ: add the rear lamp edge shading, reflector cells and smoked centre tier to C-AF (REVIEW.md Step 73). |
| `scripts/details_cam.py` | C-AM: continue the upper divider around each rear corner and darken the boot-lid inserts on C-AJ (REVIEW.md Step 74). |
| `scripts/details_cao.py` | C-AO: form a shallow scuttle and seat the two parked wiper assemblies on C-AM (REVIEW.md Step 75). |
| `scripts/details_cap.py`, `agents/ref/frame-seat.json` | C-AP: roll the front corner of the side-window frame and seat the recessed mirrors on C-AO (REVIEW.md Step 76). |
| `scripts/details_cau.py` | C-AU: roll the upper edges of the rear corner lamps and boot-lid inserts on C-AP (REVIEW.md Step 77). |
| `scripts/details_lo2.py` | C-LO2: revise the rear lamp colours and lower reflector on C-AU (REVIEW.md Step 78). |
| `scripts/details_fxg.py` | C-FXG: darken the grille backing and uprights and pick out the two slat edges on C-LO2 (REVIEW.md Step 79). |
| `scripts/details.py` | R47 details on RQ133, each item by flag: tail-lamp colours (`b7`), sunroof outline (`c1`), door lock (`c4`), plate colours (`c6`) and fog-lamp lens (`c8`); the headlamp bowls (`c2`) and flared exhaust tip (`c5`) are kept but not shipped. `Blender -b BASE.blend --python-exit-code 1 -P scripts/details.py -- build OUT.blend b7,c1,c4,c6,c8`; `render`, `check` and `photo` produce the evidence (REVIEW.md Step 116). |
| `scripts/paint.py` | R48 paint: sets the body colour (material `Matte`, default sRGB 27, 46, 40) and moves the bumpers, chin spoiler, body bumper zones and mirror housings to it. `Blender -b BASE.blend --python-exit-code 1 -P scripts/paint.py -- build OUT.blend [--rgb R,G,B]`; `tint OUT.blend --rgb R,G,B` changes only the colour of `Matte` and moves no faces; `ids DIR` renders any remaining black parts in magenta (REVIEW.md Steps 117 and 136). |
| `scripts/windscreen2.py` | R48 windscreen surround: one even matt seal band (pillars 0.80 mm, header 0.42 mm) with a painted land, and round washer jets; nothing moves. `Blender -b BASE.blend --python-exit-code 1 -P scripts/windscreen2.py -- build OUT.blend [uneven]` (`uneven` builds the must-lose control; REVIEW.md Step 118). |
| `scripts/windscreen3.py` | R48 far windscreen pillar: the pillar wall facing the glass takes body paint, the proud seal tube is lowered up to 0.27 mm and darkened, so the far seal reads 0.84–0.96 mm with a green strip beside it. Runs after `windscreen2.py`; a re-run is a no-op. `Blender -b BASE.blend --python-exit-code 1 -P scripts/windscreen3.py -- build OUT.blend [uneven]` (REVIEW.md Step 125). |
| `scripts/optics.py` | R48 front optics: one inboard headlamp field (3.6 × 2.3 mm) under the fluting and four 0.5 mm bands across each corner indicator; lens finish only, nothing moves. `Blender -b BASE.blend --python-exit-code 1 -P scripts/optics.py -- build OUT.blend [flat|eye]` (controls; REVIEW.md Step 119). |
| `scripts/bumpers.py` | R48 bumper fairing: the front intake slot's top edge made straight, and the chin and rear apron lower edges faired as smooth sweeps (moves ≤ 0.45 mm; strips stay seated). `Blender -b BASE.blend --python-exit-code 1 -P scripts/bumpers.py -- build OUT.blend [--report OUT.json]`; `metrics OUT.json` (REVIEW.md Step 120). |
| `scripts/roofslot_fuel.py` | R48 roof header and fuel flap: a body-colour strip closes the see-through slot above the side window trim (`s06`), and a flush 5.3 mm round fuel-flap shut on the right rear wing (`s09`). `Blender -b BASE.blend --python-exit-code 1 -P scripts/roofslot_fuel.py -- build OUT.blend s06 s09`; writes OUT.json with gates and controls (REVIEW.md Step 121). |
| `scripts/bonnet.py` | R48 bonnet fairing: the swage dent above each inner headlamp blended out, and the doubled outer bonnet shut above each lamp divider eased; body top skin only, in z, symmetric (≤ 0.30 mm). `Blender -b BASE.blend --python-exit-code 1 -P scripts/bonnet.py -- build OUT.blend [dent|step|erase|leak]`; `gates BASE.blend OUT.json` (REVIEW.md Step 122). |
| `scripts/tail.py` | R48 tail: the exposed bright shelf behind the tail lamps takes the dark seat finish (`s05`, published). `s03` (boot-lip shelf fairing) and `s04` (shoulder roll) are kept but not shipped. `Blender -b BASE.blend --python-exit-code 1 -P scripts/tail.py -- build OUT.blend s05`; writes OUT.json with gates and controls (REVIEW.md Step 123). |
| `scripts/apron.py` | R48 rear lower edge: the rear bumper skin's bottom 2 mm refaired into one smooth, symmetric curve, and the body apron tucked 0.1 mm above it (moves ≤ 1.75 mm, in z). `Blender -b BASE.blend --python-exit-code 1 -P scripts/apron.py -- build OUT.blend [wavy|skinwavy|v1|sil]` (controls; REVIEW.md Step 124). |
| `scripts/taillamps.py` | R48 tail-lamp bands: on both rear lens units the lower red boundary rises 0.28 mm and a 0.50 mm lighter, low-chroma ridge band sits above it, so each lamp reads red, smoke, ridge, red (`a`, published). Plane cuts and lens material only; nothing moves. The lower side-wrap edge (`b`) is kept but not shipped. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/taillamps.py -- build OUT.blend a [b] [ctl_uniform] [ctl_rigid]` (REVIEW.md Step 126). `mid` (after `a`) makes the middle tier one smoked blue-grey band with no dividers, brightens the red tiers to the rear photographs, clears small red islands, straightens the key between the units and closes the upper separator's notch; data in `agents/ref/taillamps-mid.json`. `Blender -b BASE.blend --python-exit-code 1 -P scripts/taillamps.py -- mid OUT.blend` (REVIEW.md Step 144). `smoke` (after `mid`) widens the pale strip under the middle tier to 0.50 mm and gives the outer unit's middle tier a darker smoke frame around a lighter inboard reflector block, as in the rear photographs; data in the `smoke` section of `agents/ref/taillamps-mid.json`. `Blender -b BASE.blend --python-exit-code 1 -P scripts/taillamps.py -- smoke OUT.blend` (REVIEW.md Step 145). |
| `scripts/indicator.py` | R48 front indicator taper: the outer indicator lens, its two frames and the body landing are warped together (up to 2.52 mm), so the outer end slopes and keeps a small lower turn; the bands, divider and inner lamp field stay. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/indicator.py -- build OUT.blend cand [unchanged|shift]` (REVIEW.md Step 127). |
| `scripts/hlwipers.py` | Withdrawn R48 headlamp wiper arms (REVIEW.md Steps 128 and 140). The owner's rule is no headlamp wipers, so `build` refuses to run; `remove` deletes `hlwiper_L` and `hlwiper_R` and checks that nothing else changes. `Blender -b BASE.blend --python-exit-code 1 -P scripts/hlwipers.py -- remove OUT.blend`. |
| `scripts/sill.py` | R48 sill crease: a crisp change of surface angle (11.6–14.0° more turn-in) along the bottom of the doors, just below the hem seam at z 8.9–9.5. It crosses the door shut and fades into both wheel openings; nothing above it moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/sill.py -- build OUT.blend cand [gap|groove]` (REVIEW.md Step 129). |
| `scripts/arch.py` | R48 rear wheel-arch liner ends (`liner`, published): the forward end of each rear liner is shortened in two steps, so no square dark tab hangs below the body edge; the lip, body and door shut do not move. Cameras from `agents/ref/arch-cameras.json`. The lip-balance mode is kept but not shipped. `Blender -b BASE.blend --python-exit-code 1 -P scripts/arch.py -- build OUT.blend liner [slit|noliner]` (REVIEW.md Step 130). |
| `scripts/foglamps.py` | R48 fog lamps: each pale lens is set 0.31 mm into a clean bumper opening inside a thin bezel (bright ends, dark top and bottom); the old step outline, pocket and slatted insert are removed and the bumper face is rebuilt flush. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/foglamps.py -- build OUT.blend [present] [hole] [v1=V1.blend]`; also `measure` and `render OUTDIR TAG` (REVIEW.md Step 131). `-- flutes2 OUT.blend` on the built file gives each lens a smooth image of fine flutes, a darker reflector field with a hot spot and bright end clips (UV map `flutes`, texture colour; numbers in `agents/ref/foglamps.json`); nothing moves (REVIEW.md Step 138). |
| `scripts/rearglass.py` | R48 rear-window seal: repaints the `rear surround` bead so only a thin dark seam (0.17–0.21 mm) shows round the rear glass; the rest of its visible face is body colour. `seal` moves no vertex. `flush`, run later on the sealed file, lowers the bead's outer half to the body surface (bead vertices only, up to 0.30 mm) and widens the seam to 0.27–0.30 mm. Bead layout and the `flush` block in `agents/ref/rearglass.json`. Each mode runs once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/rearglass.py -- build OUT.blend seal|flush` (controls `ctl_ring`, `ctl_break`, `ctl_lip`, `ctl_dark1`); gates by `-- measure OUT.json` on both files and `python3 scripts/rearglass.py compare BASE.json OUT.json OUT.gates.json [flush]` (REVIEW.md Steps 132 and 137). |
| `scripts/grille.py` | R48 grille openings: keeps the opening outline, the two thin bright rods and the uprights unmoved, cuts the flat panel behind them back to a dark floor about 1.06 mm deep and adds a third rail with the lower rod's section along the bottom of the opening. Exact Booleans on `body`; `bumper_front_skin` untouched. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/grille.py -- build OUT.blend [base] [shallow] [norods]` (controls); `-- gate SCRATCH` gates the open file against the repo blend (REVIEW.md Step 133). |
| `scripts/pillars.py` | R48 roof edge: `notch` raises the sunroof groove floor where it crosses the roof crown, so the side outline has no V-notches (painted roof moved 0); `sliver` repaints the 14 glass faces that showed as slits under the roof at the windscreen pillar tops (no vertex moves). Zones in `agents/ref/pillars.json`. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/pillars.py -- build OUT.blend cand` (or `notch`, `sliver`; controls `base`, `ctl_half`, `ctl_crown`, `ctl_spike`, `ctl_open`, `ctl_see`, `ctl_dot`); exits non-zero when a gate fails (REVIEW.md Step 134). |
| `scripts/handles.py` | R48 door handles: each black handle is rebuilt as a rounded lever 0.85 mm proud on a near-flush black plate with the old footprint; the lever's top edge uses the glossier black `Handle gloss`, and the light ring is gone. Only `handle_front` and `handle_rear` change. Lever shape in `agents/ref/handles.json`. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/handles.py -- build OUT.blend relief` (controls `ctl_flat`, `ctl_big`, `ctl_body`, `ctl_hole`, `ctl_spill`, `ctl_move`, `ctl_open`, `ctl_cross`); `-- render OUTDIR TAG [VIEW ...]` (REVIEW.md Step 135). |
| `scripts/bumperend.py` | R48 front bumper ends: each bumper skin's outer end becomes a smooth curve running diagonally down round the tyre (17.5° at the front camera) as a continuation of the arch lip; the body behind it is split along the curve and painted the arch liner's `Graphite`, and the lower arch lip slides under the skin end. The bumper face away from the end and the strip do not move. Curve and limits in `agents/ref/bumperend.json`. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/bumperend.py -- build OUT.blend wrap` (controls `hard`, `open`; also `masks` and `seethrough`; REVIEW.md Step 139). |
| `scripts/tailshoulder.py` | R48 boot-lid side shut line (`seam2`): the existing shut groove along each side of the boot lid is deepened to 0.28 mm and carries a thin swept insert `seam_core` (body-colour overlay, shallow bevel and a narrow dark slot tapering to the floor), so it reads as one thin dark line. Path and limits in `agents/ref/tailshoulder.json`. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/tailshoulder.py -- build OUT.blend seam2`, then `measure X.json` on base and result and `python3 scripts/tailshoulder.py compare BASE.json X.json OUT.gates.json` (controls `seam`, `ctl_twin2`, `ctl_gap`, `ctl_gouge2`, `ctl_break`; REVIEW.md Step 141). |
| `scripts/apillar.py` | R48 windscreen-pillar turn: `sil` re-fits each pillar crest along the windscreen normal to remove a facet; `arc` turns the glass edge, seal tube, seal flank and crest together on a 2.7 mm arc into the roof (was a 0.35 mm mitre), keeping their spacing so no slit opens. Data and limits in `agents/ref/apillar.json` (its `known_fail` lists the seal-facet gate). Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/apillar.py -- build OUT.blend cand` (controls `ctl_out`, `ctl_open`, `ctl_spike`, `ctl_see`, `ctl_slit`; REVIEW.md Step 142). `rim` (after `cand`) re-meshes the windscreen glass's rim in each top corner with even spacing on the glass's own fitted sheet, removing the jagged fragments; `known_fail` also lists its across-rim step. `Blender -b BASE.blend --python-exit-code 1 -P scripts/apillar.py -- build OUT.blend rim` (controls `ctl_rimbase`, `ctl_rimvert`, `ctl_rimface`, `ctl_rimcov`, `ctl_rimstep`; opt-in `bsnap` is not shipped; REVIEW.md Step 147). |
| `scripts/bonnetcorner.py` | R55 bonnet/wing corner: re-surfaces the saw-tooth rows on the wing roll above each indicator with a smooth fill of the surrounding skin that matches height and slope at the border, never across the bonnet shut or lamp seams; the faired vertices move along the normal only. `noswage` leaves the bonnet swage end as it is (the tapered end lost the blind review). Data and limits in `agents/ref/bonnetcorner.json` (its `known_fail` lists the band-end fold and close-up gates). Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/bonnetcorner.py -- build OUT.blend noswage` (controls `ridge`, `hole`, `repaint`; REVIEW.md Step 143). |
| `scripts/cpillarfoot.py` | R55 rear pillar panel: evens out the panel's twist by moving the door-frame seal edge inwards by up to 0.29 mm and the rear-window edge by up to 0.10 mm on smooth ramps (the door-frame trim, door glass, rear-window seal and quarter panel move with it), then fills the panel from its border, matching height and slope; mirror-exact. Data in `agents/ref/cpillarfoot.json` (`warp`). Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/cpillarfoot.py -- buildA OUT.blend cand` (controls `ctl_dent`, `ctl_step`; `measureA`, `renders` and `gatesA` check it; REVIEW.md Step 146). |
| `scripts/opticfield.py`, `agents/ref/opticfield.json` | R55 headlamp light and shade: the front lens faces of both headlamps (flutes and the Step 119 inboard field) carry one smooth greyscale image through UV map `opticfield` on private copies of their own materials: a bright inboard bowl, one broad bright return across the upper middle, darker toward the outer end and lower border. Lens finish only; nothing moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/opticfield.py -- build OUT.blend cand` (controls `flat`, `tint`, `checker`, `eye`, `erase`); `sig` and `compare` give the geometry gates (REVIEW.md Step 148). |
| `scripts/windowdepth.py`, `agents/ref/windowdepth.json` | R55 wheel windows: the outboard faces of `wheel_back_F/R` seen through the five wheel windows move to a private metallic copy of Graphite that carries one greyscale darkening image through UV map `windowdepth`, so the windows read near-black as in the side photograph. Finish only; nothing moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/windowdepth.py -- build OUT.blend cand` (controls `identity`, `black`, `blackflat`, `darksilver`, `sector14`, `rimarc`); `sig` and `compare` give the geometry gates (REVIEW.md Step 149). |
| `scripts/smokefield.py`, `agents/ref/smokefield.json` | R55 tail-lamp smoke: the outer tail lamp's smoke-frame faces outboard of the Step 145 block carry one packed float image through UV map `smokefield` on a private copy of their material: one broad darker shoulder and one soft lighter return. Finish only; nothing moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/smokefield.py -- build OUT.blend cand` (controls `flat`, `tint`, `checker`, `wide`); `sig` and `compare` give the geometry gates (REVIEW.md Step 150). |
| `scripts/welldepth.py`, `agents/ref/welldepth.json` | R55 wheel wells: the visible inner faces of the four wheel-arch liner objects move to a private metallic copy of Graphite with a darker colour, so the wells read near-black as in the side photograph. Finish only; nothing moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/welldepth.py -- build OUT.blend cand` (controls `identity`, `flatblack`, `tyreblack`, `spill`, `seam`, `glow`); `sig` and `compare` give the geometry gates (REVIEW.md Step 151). |
| `scripts/auxreturn.py`, `agents/ref/auxreturn.json` | R55 auxiliary recess: the painted faces between the near fog lamp and the centre air intake move to a private copy of the body paint with a packed colour field, a rounded dark inset with a lit lower return, as in the front photographs (near side only). Finish only; nothing moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/auxreturn.py -- build OUT.blend cand` (controls `black`, `erase`, `shift`, `bridge`, `mirror`, `offmask`, `spill`, `uvshift`); `sig` and `compare` give the gates (REVIEW.md Step 152). |
| `scripts/platechord.py`, `agents/ref/platechord.json` | R55 front plate near end: the front plate's near end slides up to 0.72 mm along the bumper, so that its white field starts where the front photograph's does; the far end and its corners stay pinned, and the frame, thickness and seating are unchanged. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/platechord.py -- build OUT.blend cand` (controls `translate1`, `normlift`, `bleach`, `bury`, `whitebody`, `delframe`, `remote`, `spill`, `uv`, `delface`, `sliver`, `spike`); `sig` and `compare` give the gates (REVIEW.md Step 153). |
| `scripts/roofseal.py`, `agents/ref/roofseal.json` | R55 sunroof seal: the faces of the existing sunroof seal groove move to a private black copy of their trim material, so that the sliding roof panel reads outlined as in the photographs. Finish only; nothing moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/roofseal.py -- build OUT.blend fallback` (the ruled finish; controls `gaps`, `paintspill`, `blackrect`, `offmask`, `spill`, `uvadd`, `deepen`, `crown`); `sig` and `compare` give the gates (REVIEW.md Step 154). |
| `scripts/indicatorlight.py`, `agents/ref/indicatorlight.json` | R55 corner indicators: the indicator's outer clear-glass faces and its four ribs move to private copies of their materials, brightened by a common gain, so that the glass reads bright and clear as in the photographs. Finish only; nothing moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/indicatorlight.py -- build OUT.blend cand` (controls `bandonly`, `swap`, `white`, `flat`, `spill`, `p54`, `wing`); `sig` and `compare` give the gates (REVIEW.md Step 155). |
| `scripts/wheelrelief.py`, `agents/ref/wheelrelief.json` | R55 wheel finish: on each wheel the rim lip band moves to a brightened private copy of the wheel silver, the walls of the five windows to a darkened copy, and the wheel back gets a soft return ring seen through the windows, as in the photographs. Finish only; nothing moves. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/wheelrelief.py -- build OUT.blend cand` (controls `identity`, `mustlose`, `allsilver80`, `sector14`, `blanket`, `blackback`, `filledhole`); `sig` and `compare` give the gates (REVIEW.md Step 156). |
| `scripts/linerend.py`, `agents/ref/linerend.json` | R55 rear wheel-arch liner end: the aft end of the rear liner and its wall turn up inside a fixed box, so that the black tongue that hung behind each rear tyre is gone and daylight shows there as in the side photograph. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/linerend.py -- build OUT.blend cand` (controls `extend`, `wedge2`, `glow`, `seam`, `tyreblack`, `noliner`, `hole`, `nowall`, `spike`, `block`, `farside`); `prove`, `tangent`, `render` and `check` give the gates (REVIEW.md Step 157). |
| `scripts/doorcore.py`, `agents/ref/doorcore.json` | R55 door shut lines: the groove cores of the front and centre door shuts take a private black, fully rough finish from the sill seam to their natural top ends, so that they read as dark lines as in the side photograph; the geometry is unchanged. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/doorcore.py -- run --variant fallback --save OUT.blend` (controls `--control A_erase1mm`, `A_stripe060`, `B_erase`, `B_bridge`, `B_thruchrome`; mutants `--mutant remote`, `delface`, `spill`, `wrongadj`, `uvswap`, `hidden`); `python3 scripts/doorcore.py compare BASE.json OUT.json` gives the ownership gate (REVIEW.md Step 158). |
| `scripts/bumperfold.py`, `agents/ref/bumperfold.json` | R55 rear bumper side: the false fold that read as a second moulding below the bright strip is refitted to one smooth panel inside a fixed box, with the outline, strip and trim unchanged. Run once. `Blender -b BASE.blend --python-exit-code 1 -P scripts/bumperfold.py -- build OUT.blend --fallback`; `check` gives the gates (REVIEW.md Step 159). |
| `scripts/rearwin.py`, `agents/ref/rearwin.npz` | R57 rear window: the glass foot, its opening and the surround move aft onto the edge traced in two rear left photographs, flush on the deck, with the top edge, pillars and side outline unchanged. Run once on Step 159. `Blender -b BASE.blend --python-exit-code 1 -P scripts/rearwin.py -- build OUT.blend`; `check` gives the gates (REVIEW.md Step 160). |
| `scripts/bootend.py`, `agents/ref/bootend.npz` | R57 boot end: the hook and hollow in the side outline are filled and the lid ends in one crisp dark lip line that fades out before each side shut. Only boot-end body vertices move (at most 0.31 mm). Runs on Step 159 or 160. `Blender -b BASE.blend --python-exit-code 1 -P scripts/bootend.py -- build OUT.blend`; `check` gives the gates (REVIEW.md Step 161). |
| `scripts/taillamps2.py`, `agents/ref/taillamps2.json` | R59 rear lamps: smoked outer reds, a darker smoked middle tier, a bright red cell at the inboard end of each top tier, and the boot-lid unit's middle bar in panel black. Colour only. `Blender -b BASE.blend --python-exit-code 1 -P scripts/taillamps2.py -- build OUT.blend cand` (REVIEW.md Step 162). |
| `scripts/frontlamps2.py`, `agents/ref/frontlamps2.json` | R60 front indicators: fine dark rib lines at the photographs' pitch on the indicator's front faces. Finish only. `Blender -b BASE.blend --python-exit-code 1 -P scripts/frontlamps2.py -- build OUT.blend cand` (REVIEW.md Step 163). |
| `scripts/paint2.py`, `agents/ref/paint2.json` | R59 paint gloss: the body paint `Matte` carries a fixed outdoor clear-coat reflection (one small image through UV map `paintgloss`, indexed by each paint corner's normal) over the unchanged green. Finish only. Run last, and re-run after any step that moves painted faces: `Blender -b BASE.blend --python-exit-code 1 -P scripts/paint2.py -- build OUT.blend cand` (REVIEW.md Step 164). Since Step 173 the reflection assumes a 17.5° downward view, measured on the owner's rear photographs. R65 F0 studio finish: `build OUT.blend cand3` replaces the outdoor image with a studio environment (sky gradient, dark horizon band, one long key and two short side soft-boxes; `paint2.json` `studio3`), same green, no vertex moved; any blend whose `Matte` is the R48 green can be previewed in it. Materials with the `paint2_gain` property (from `finish4.py`) are paint too, with the reflection scaled by their gain. Materials with a `paint2_lobe` [r0, r1, add] property (from `bootskin.py`) also get one soft sky band of strength `add` over reflection elevations r0–r1°. Gate: `-P scripts/paint2.py -- f0render DIR TAG` then `python3 scripts/paint2.py f0check DIR TAG` (P2/P5 lid+quarter std ≥ 45, p95 ≥ 180, clipped ≤ 2 %, face above the lamps ≤ 60 and dE ≤ 3). |
| `scripts/shutlines.py`, `agents/ref/shutlines.json` | R60 shut lines: new object `shut_gap`, thin black ribbons over the door, wing, bonnet and boot shuts so they read as dark gaps. `Blender -b BASE.blend --python-exit-code 1 -P scripts/shutlines.py -- build OUT.blend cand` (REVIEW.md Step 165). |
| `scripts/sail.py`, `agents/ref/sail.json` | R60 mirror sail: the front corner of each front door window on `tub` becomes a black triangular sail (material `Sail`) under the mirror. Geometry step (faces split): run before `paint2.py`. `Blender -b BASE.blend --python-exit-code 1 -P scripts/sail.py -- build OUT.blend cand` (REVIEW.md Step 166). |
| `scripts/bootform.py`, `agents/ref/bootform.npz`, `agents/ref/bootform.json` | R61 boot form: the boot end of `body` rebuilt from section curves (deck, one convex roll of radius 2.8 mm at the centre to 1.13 mm at the side shut, straight face leaning 10° to 4.2°); `seam_core` and `shut_gap` follow. Geometry step: run after `sail.py` and before `paint2.py`. `Blender -b BASE.blend --python-exit-code 1 -P scripts/bootform.py -- build OUT.blend`, then `check` (REVIEW.md Step 167). |
| `scripts/frontbumper.py`, `agents/ref/frontbumper.json` | R61 front plate: `plate_front_p1_lens` narrowed and set 0.62 mm back into a recess in the bumper with a 0.12 mm dark edge, the recess outline refitted as a smooth rounded rectangle with a softly rolled lip, and the body under the bumper skin set just behind it (tapered out at the side ends). Geometry step: run after `bootform.py` and before `paint2.py`. `Blender -b BASE.blend --python-exit-code 1 -P scripts/frontbumper.py -- build OUT.blend cand` (REVIEW.md Step 168). |
| `scripts/bootedge.py`, `scripts/bootfacet.py`, `agents/ref/bootedge.json`, `agents/ref/bootfacet.json` | R63 boot edge: the boot lid of `body` gets one crisp rounded corner (0.6 mm) between the deck and the rear face across the full width, and the corner above each tail lamp is sharpened down to the lamp surround; `seam_core` and `shut_gap` follow; outward moves only. Geometry steps: run `bootedge.py` then `bootfacet.py` after `frontbumper.py` and before `paint2.py`. `Blender -b BASE.blend --python-exit-code 1 -P scripts/bootedge.py -- build OUT.blend` (REVIEW.md Step 169). |
| `scripts/bootcorner.py`, `agents/ref/bootcorner.json` | R63 boot corners: above each tail lamp, the boot end of `body` is trimmed to one plane, which gives a flat rear face under the rolled shoulder with one crisp diagonal edge down to the lamp surround; also adds the lip along the lid's rear edge. Run it after `bootfacet.py` and before `paint2.py`: `Blender -b BASE.blend --python-exit-code 1 -P scripts/bootcorner.py -- build OUT.blend` (REVIEW.md Step 170). |
| `scripts/bootwarp.py`, `agents/ref/bootwarp.json`, `scripts/bumperplan.py`, `agents/ref/bumperplan.json` | R64 straight rear: the lid edge, tail panel and lamps are straightened across in plan by one smooth field, with the tail lamps and plate moved as rigid parts, the inset lamps regenerated flat in plan (no yaw), their outer ends blended into the tail lamps' translation, the hidden body behind them recessed so it cannot cut the lens, and the lid's rear face regenerated; `bumperplan.py` moves the rear bumper by the same field, read from `bootwarp.py`'s report. Run after `bootcorner.py` and before `paint2.py`: `Blender -b BASE.blend --python-exit-code 1 -P scripts/bootwarp.py -- build OUT.blend --report WARP.json` (REVIEW.md Steps 171–172; since Step 172 every gate passes, so `--keep` is no longer needed). Since R65 the bumper step is `bumperform.py`, which runs `bumperplan.py`'s plan move itself; `bumperplan.py` is kept as its plan-field library and is no longer run on its own. |
| `scripts/lamplift.py`, `agents/ref/lamplift.json` | R64 rear lamp lift and bright trim (REVIEW.md Step 174): the tail lamps rise 0.12 mm and the tail panel with its inset lamps and the plate 0.45 mm, each rigidly in z, while the lid face's lower band compresses so the lid foot rises 0.2 mm and the lid edge, lip, top, side shuts and bumpers stay put; the tail lamps' surrounds and a thin raycast strip along the lid foot, shut to shut (its rearward offset tapers at the ends so they stay inside the outline), take a bright trim material (paint2 unchanged); on the outboard-facing wall the tier dividers keep their material and the surround is a separate ribbon (`tail_lamp_side_trim`) raycast onto the wall along a smooth fit of its forward edge, so it reads as one even, unbroken band from the top corner to the bottom tier. Body folds over 4° are ray-tested from the 11 views and the photo cameras with `foldvis`: hidden ones are reported, visible ones gated. Run after `bootwarp.py` and before `quarternormals.py`: `Blender -b IN.blend --python-exit-code 1 -P scripts/lamplift.py -- build OUT.blend [cand|ctl_172|probe] --report R.json`, then `-b OUT.blend -P scripts/lamplift.py -- foldvis R.json FV.json`. |
| `scripts/quarternormals.py`, `agents/ref/quarternormals.json` | R64 quarter shading: on the upper rear quarter's shoulder of `body` (rear door shut to tail, waist to lid edge) the shading normals of the outer skin are set to those of a fair C2 surface fitted to the same vertices (fit rms 0.011 mm), so the 17.5° paint's haze band reads as one smooth reflection; no vertex moves. Run after `lamplift.py` and before `bumperform.py`/`paint2.py`: `Blender -b BASE.blend --python-exit-code 1 -P scripts/quarternormals.py -- OUT.blend`. |
| `scripts/rearform.py`, `agents/ref/rearform.json` | R65 rear region (boot end and hip, x ≥ 54): the region's outer skin is regenerated from design curves as one quad patch — the lid end one round roll (R 2.5), a straight hip flank with a constant bottom line from the lamp's top outer edge, a crisp deck-to-flank edge running down to the lamp corner, blended into Step 175's surface over x 54–65 and above the lid foot — and the shut slit, its core and the tub lip are rebuilt in the new mesh; everything outside the region (x < 53.5 or z < 23) and every other object is unchanged. Kept faces keep their custom normals. Needs `python3` with numpy and scipy (`RF_PY`). Run after `lamplift.py`/`quarternormals.py`/`bumperplan.py` (it works on their result, Step 175) and before `paint2.py`: `Blender -b IN.blend --python-exit-code 1 -P scripts/rearform.py -- build OUT.blend`. |
| `scripts/pillarform.py`, `agents/ref/pillarform.json` | R65 rear pillar region (body x < 54, both sides, selected by position): the rear window's side edge (outer edge of the `rear surround` bead) becomes a straight chord (bow 0.24 → 0.04 mm) and the bead, the body's window wall and the `tub` recess move with it; the pillar panel is a ruled surface from the edge to the door-frame seat, the foot runs into the deck plane in one crisp line (swell 0.30 → 0.12 mm), the shoulder is one fair B-spline field faded to Step 175/176 at x 54, and the whole move is faired (`disp_fair`) so no fold line crosses the pillar. Inner skin and the tub's hidden flange follow the outer skin. Run after `rearform.py` and before `bumperform.py`: `Blender -b IN.blend --python-exit-code 1 -P scripts/pillarform.py -- build OUT.blend cand`; gates: `-- dump DIR` for the chain without and with it, then `python3 scripts/pillarform.py gates BASEDIR CANDDIR OUT.txt` (edge bow ≤ 0.15, outline outside the region ≤ 0.05 mm, no inverted face, no new fold > 4° more than 1 mm from the window edge, bead and tub clearance change ≤ 0.05 mm and min not below the base, bumper/strip/exhaust/apron unchanged) and `rgate RNDDIR BASE TAG` on the P6/P2 renders (≤ 3 grey levels); the first build (c1) fails the fold, tub and render gates. The rear quarter's shoulder (rear door shut to x 54, waist up) gets a feature-aligned blend of its shut and x 54 sections, moving the skin by ≤ 0.2 mm, so its reflection is one straight rising band instead of a 2 mm step at x 42–47; gate: `-- proj PJ.npz`, then `python3 scripts/pillarform.py bgate PJ.npz RNDDIR BASE TAG` (band centre line within 0.3 mm of its best quadratic in P2 and P5; Step 177 fails at 0.42). Open: foot corner R 0.57 mm (target 0.3), the rear door chrome frame's S-bow. |
| `scripts/bumperform.py`, `agents/ref/bumperform.json` | R65 rear bumper section (RULING §R2): the only script that shapes `bumper_rear_skin`. It applies `bumperplan.py`'s plan move (the result must hash-equal Step 174's bumper, else it refuses), then makes the face vertical: below the crest under the strip, the outer face moves out to the crest line along the bumper (run, corner and side wrap), the lower arris keeps its shape and is carried along whole, and the inner face follows a z-smoothed copy of the move so the shell does not crease; the top, ledge, strip seat and plan outline are unchanged. On the side wrap the lower edge drops 1.4 mm forward of x 58, fading to none at the plan corner (|y| 25.4), as in the side photograph. R2B (RULING §R2 re-ruling): the whole run also gets the side photo's lower round (the lowest band curls forward on a quarter-ellipse into the underside, the lowest z kept) and the bottom rises about 1 mm at the rear corners (0.2 on the run, the centre kept); the hidden `body` apron behind the bumper (x ≥ 66, z < 14) is selected by position only and lifted clear above the curl, so it runs on Step 175's and on `rearform.py`'s body alike. Run after `rearform.py` and before `exhaustplace.py`/`paint2.py`, on a blend whose rear bumper is still Step 170's: `Blender -b BASE.blend --python-exit-code 1 -P scripts/bumperform.py -- build OUT.blend WARP.json cand`; gates: `-b X.blend -P scripts/bumperform.py -- probe X.npz` for Step 174 and the candidate, then `python3 scripts/bumperform.py gates S174.npz CAND.npz [CONTROL.npz ...]` (face lean ≤ 0.3 mm, bulge ≤ 1.0 mm, lower arris radius ≤ 0.4 mm, side-photo lower edge ± 0.4 mm, ledge ± 0.3 mm, centre lower edge, face height, plan outline, length, strip seat, no fold or turned face, no penetration, every other object unchanged; R2B adds the P2/P5 lower-edge outline (± 0.4 mm, |y| 0–27), the side-photo lower profile with the round, the owner-rear ends no lower than the centre, the apron hidden in all cameras, no visible open edge and no more skin–body overlap than Step 176; controls `ctl_lean`, `ctl_fold`, `ctl_turn`, `ctl_noapron`, `ctl_apron_show` and Step 174 (= `plan`) must fail). Open: the P2/P5 lower-edge gate (P2 and P5 disagree by a near-constant 0.4–0.5 mm; worst 1.0 mm at |y| 23 in P2) and a 28° fold at the lower corner from the coarse corner mesh (cycle 2 tried a finer lower band twice and dropped it: the section move already folds the corner's underside, so the corner needs its lower section lofted). |
| `scripts/exhaustplace.py`, `agents/ref/exhaustplace.json` | R65 exhaust: moves the `exhaust` object rigidly to the owner photographs' position (+0.44, −1.88, −0.24 mm from Step 175; P2+P5+P7 agree within 13 px) so its tip shows below the rear bumper's left corner in the rear-left photographs; nothing else changes. Run after `bumperform.py` and before `paint2.py`: `Blender -b BASE.blend --python-exit-code 1 -P scripts/exhaustplace.py -- build OUT.blend cand`. Gates: run `-b X.blend -P scripts/exhaustplace.py -- probe X.npz` for the blend before the move and for the candidate, then `-b -P scripts/exhaustplace.py -- gates CAND.npz REF.npz [CONTROL.npz ...]`. They check the share of the tip rim visible in frame in P2 and P5 (≥ 0.8 × the photo's share), the tip end against the P7 side photo (± 0.7 mm, the triangulation residual), clearance (≥ 0.2 mm), a rigid move and every other object unchanged; the visible pipe length and the P2+P6 plan triangulation are reported only (P6 is a different car). Variant `r2x` is the earlier R2X position (a control: it fails the rim and side gates). |
| `scripts/wheelform.py`, `agents/ref/wheelform.json` | C2 wheels (RULING §1 H1/H1r, Addendum A "H1 v2"): the five windows of every wheel face run out to the rim lip as in the owner's side photograph — spoke sides straight and parallel 2.93 mm apart from the inner chord (r 3.98) to the outer edge (r 6.03, at the disc's rim seat; the flat face ring outside the windows goes from 0.35 to 0.07 mm), corners r 0.30 / 0.10 — by a star map of each window's wall/chamfer loop, two thin-plate fields on the free face vertices (hub and disc rim seat anchored) and a monotone remap of the squeezed outer band; the outer wall is drafted 35° in the existing silver-wall material and a 35° cone band of that material (r 5.6–6.1) on the backing stands for the lit rim barrel (F3), the inner two-thirds stay black; rim diameter unchanged. The rear wheel parts move rigidly 0.375 mm outboard so the rear track is 47.42 mm. Run after `exhaustplace.py` and before `paint2.py`: `Blender -b BASE.blend --python-exit-code 1 -P scripts/wheelform.py -- build OUT.blend cand`. Gates: `-- measure X.json` and `-- render DIR TAG` for Step 178, the candidate and the controls, then `python3 scripts/wheelform.py gates DIR TAG CAND.json BASE.json c318 s178 ctlflat ctl065`: on the side photo's camera, both wheels, traced window outer edge 6.10 ± 0.20 mm, face ring (to the lip step) ≤ 0.10, inner end 4.06 ± 0.20, spoke 2.93 ± 0.15 at 0.62/0.70/0.78/0.84 R, outer-band (0.76–0.88 R) bright share ≥ 0.30; the dark window fraction (± 0.03 of 0.39/0.35 side, ± 0.04 of 0.072 front) is secondary and reported; rim diameter unchanged; rear track 47.42 ± 0.05 with rear tyre–arch and swept radial gap ≥ 0.30 mm and the rear liner gap not reduced. Controls must fail: 318d512 (b, b2, d), Step 178 (b, b2, e, a), `ctlflat` (v2 outline, flat black undrafted wall, no band: e), `ctl065` (outer arc r 4.55: b, b2, d, a). |
| `scripts/mirrorform.py`, `agents/ref/mirrorform.json` | R65 cycle 3 door mirrors (packet H3, Addenda E and E1): the housing `mirror` (both sides) is rebuilt as a loft of section rings from a wedge tip at the window-frame corner to the aft rim, and `mirror_glass` is refitted into the rim opening; nothing else changes. The front end moves 2.7 mm forward (the side photograph's tip) along the frame corner with the outboard face leaning in, so it does not grow outboard; the top, bottom and outer face aft of the taper stay at Step 180. The top is crowned: no flat strip, top-to-outer edge radius ≥ 1.2 mm, top-front ≥ 1.0 mm. Run after `wheelform.py` and before `finish4.py`: `Blender -b IN.blend --python-exit-code 1 -P scripts/mirrorform.py -- build OUT.blend cand`. Gates: `-- measure DIR/meas_TAG.json` and `-- render DIR/TAG` for the candidate, Step 180 and the controls, then `python3 scripts/mirrorform.py gates DIR CAND BASE CTL...`: the tip in the side photograph's camera (Step 180 fails, 2.75 mm short); the near mirror's top, bottom and outer edge in the front photograph's camera within 0.2 mm (`ctl_tall` and `ctl_longout` fail); the width in the owner's boot photograph's camera ≥ 73 px (`ctl_narrow` fails); the crown's flat width and edge radii at three stations (Step 180 and `ctl_box` fail); nothing changed outside the write set (`ctl_sail01` fails). The top's tone and the print checks (stalk section, the forward bridge, tip wall) are reported only; print checks wait for Phase B. Variants: `cand`, `f2` (+2.0 mm), `fwd` (no crown) and the controls. |
| `scripts/finish4.py`, `agents/ref/finish4.json` | R65 cycle 2 finish (packet B): materials only, no vertex moved, selected by object and position after the last geometry step. The headlamp's outward lens faces take one material, `Lens finish`, whose image is computed per texel through the `opticfield` UV map: a thin bright rim (0.10 mm, the photo's edge line), the round inboard reflector bowl and clear glass, blended by smoothsteps so the zone edges are smooth curves, not face steps; the indicator ribs become neutral clear/white bands (no tint). The `arch_lip_*` rolls take `Matte lip`, the same green with no reflection (paint2 gain 0), so the bright ring on the arch lips is gone. The shut grooves (`shut_gap`, `shut_arch`, `shut_bonnet`, the door-shut walls of `body`) go from black to metallic tones of the green set per shut by position (`Shut tone` k 1.5 for shut A and the rest, `Shut tone B` k 0.4 between the doors, `Shut tone C` k 3.5 behind the rear door), so each line's darkness matches the photo's. The exhaust's tip becomes bright metal. The valance satin row is withdrawn (Step 178 already passes it; satin moved it away from the photo). Run after every geometry step and before `paint2.py build cand3`: `Blender -b IN.blend --python-exit-code 1 -P scripts/finish4.py -- build OUT.blend`; gates: `-- masks DIR TAG`, paint2 `shots` (photo-front, photo-side, photo-rear-left-2, photo-rear-left-refined) and `-- zoom DIR TAG` (photo-front at ×1.5, beauty and albedo), then `python3 scripts/finish4.py gates DIR CTAG BASEDIR BTAG MASKDIR MTAG [PREVDIR PTAG]` (lens rim above bowl and bowl near the photo; rim width ≤ 0.2 mm; bowl-boundary staircase ≤ 2 px at ×1.5; indicator a\*b\* within one JND of the photo; arch-lip bright ring ≤ 10 % of Step 178's; shut line no wider than the photo's and its darkness 0.8–1.25× the photo's at shuts A/B/C; exhaust tip bright in P2/P5). Step 178 fails every ruled row, and the earlier candidate faf4dc0 fails the rim width, staircase, indicator and shut darkness rows. Open: the lens flutes' hatching at the lamp's top right, and the bowl is a pale disc without the photo's dark crescent and reflector detail. |
| `scripts/finish5.py`, `agents/ref/finish5.json` | R65 cycle 3 finish (packet B: the exhaust tip, then the headlamps and indicators): materials only, no vertex moved, selected by object, material and position about the tip's own axis after the last geometry step. The tip's inside (the inner wall and the lip's inner roll, radius < 1.08 mm) becomes `Tip bore`, near black and matt, so the end shows a dark bore with a thin bright rim; the outer barrel, outer lip and end ring become `Tip satin`, a satin grey metal (sRGB 200/202/204, roughness 0.3) in place of finish4's near-white tip. Run after finish4 and before `paint2.py build cand3`: `Blender -b IN.blend --python-exit-code 1 -P scripts/finish5.py -- build OUT.blend`; gates: `-- masks DIR TAG` on the input, paint2 `shots` (photo-side, photo-rear-left-2, photo-rear-left-refined), then `python3 scripts/finish5.py gates DIR MASKDIR MTAG CTAG [CTL_TAG ...]` (barrel L 160–180 with p99 ≤ 235 in photo-side and rear-left-2, Rec.601 luma; the inner 65 % of the end disc L ≤ 40). Step 180 (barrel 200/193, bore 74) and the cycle-2 matt tip (`build OUT ctl_matt`, barrel 114/98) fail; `build OUT ctl_move` (one tip vertex moved 0.05 mm) fails the no-move check. Open: the photos' bore is not black (a lit inner wall with soot), and the tip's 20° angled cut is geometry, left out. Headlamps (B2, no crescent: the photos' dark bowl sector moves with the camera): the shared lens image gets a soft bowl edge (smoothstep over ±0.8 mm, measured 10–90 % width about 1.0 mm against Step 180's 0.09 mm), bowl sRGB 235/239/242 over glass 218/222/225 (Step 180's disc contrast) with finish4's rim kept; both lamps share the image, so the layout is mirrored (0.00 mm). Indicators: one shelf profile every 0.9 mm (bright top 244, darker downward to 214, soft 0.3 mm drop) in place of the hard line every 0.45 mm. B2 gates: `-- lampkey DIR TAG` on the input, paint2 `shots` (photo-front, silver-front-left), then `ANTARES_PHOTOS=DIR python3 scripts/finish5.py gates2 DIR KEYDIR KTAG CTAG s180:a,d,w ctl_sticker:a,c,w ctl_crescent_flip:e ctl_onelamp:m`. Gates per RULING Addendum F: G-B2a′ is improvement-only, each lamp's mean |ΔL| in the critic's box at least 2 L below Step 180's (34.2 / 33.9 against 34.5 / 35.1; the hard-edged ctl-sticker fails at 40.4 / 38.5), because no lens material reaches the withdrawn absolute 30; G-B2b (left–right of those means) is retired, blind to its own control, and the mirrored-layout gate m replaces it (0.1 against ctl-onelamp's 11.8). Open: the fine vertical stripes on the lens are the lens mesh's faceting, unchanged. |
| `scripts/bootskin.py` | R66–R69 boot skin (REVIEW.md Steps 184–186, 189 and 190): the boot end, both rear quarters and the lid's whole rear face get one new skin, object `boot_skin`, the zero level of a field that blends the old `body` with a target solid (deck; on each quarter a convex rolled shoulder that leaves the deck tangent and turns down into a crisp crease at z 27.4; a straight flank; a rear face with a straight hip down to the lamp's outer top corner). Where the blend weight is small the skin takes the old body's own shading normals and the old skin is sunk under it gradually, so the hand-off behind the rear door and the deck show no ridge or outline; the old skin it covers is removed and it is cut at the lamp tops. The lid shut lines are laid straight in plan (to \|y\| 20.7 at x 70 from Step 189; 21.4 before) as a new dark ribbon `boot_shut`; the old `seam_core`/`shut_gap` pieces there are removed. The default `a` (Step 190) covers the whole deck aft of x 50.5–53 with a fitted deck whose rear edge is levelled per \|y\| column and from which the old shut-line groove is left out, keeps Step 189's own deck ahead of x 50.5–53, and rounds the lid's rear face more outboard (the rear corner's round grows by 0.85 mm over \|y\| 22.6–23.9); `s189` rebuilds Step 189, which is Step 186's skin with the shut lines' tail end 0.7 mm inboard; Step 186 runs the deck straight on at its own slope aft of x 68 and rounds the lid's rear edge at the centre with 0.35 mm (1.0 mm at the hip); `s186` rebuilds Step 186, `s185` Step 185 and `s184` Step 184's flat shoulder facet with its `paint2_lobe` sky band. Needs scipy and scikit-image in Blender's Python: `<Blender's python3> -m pip install --target DIR --no-deps scipy scikit-image lazy_loader`, then `ANTARES_BPYLIB=DIR`. Run after `finish5.py` and before `paint2.py build cand3`: `Blender -b IN.blend --python-exit-code 1 -P scripts/bootskin.py -- build OUT.blend [a\|s189\|s186\|s185\|s184\|ctl_none] [--report OUT.json]` (`ctl_none` is the no-op control). |
| `scripts/tailwarp.py`, `agents/ref/tailwarp_lift.json` | R68–R69 tail warp (REVIEW.md Steps 186–188 and 190): every tail object above the bumper (`body`, `boot_skin`, `boot_shut`, `lid_foot_trim`, the tail lamps and panel, `tub`) is moved forward by a monotone cubic over the height, 1.90 mm at the lamps' bottom, about 1.0 mm at their top and 1.20 mm on the lid, taken in over x 65–70 on the faces and x 58–74 on the deck; the lid's end is lifted by up to 0.19 mm so its rear edge stands level out to \|y\| 16 and rolls into the hip by \|y\| 21; the old body's centreline fin is sunk 0.05 mm under the lid skin. Step 187 adds a bumper stage: the rear bumper skin, its strip, the body behind and above it and the boot's inner tub (x > 56, z 11–19) move forward 0.90 mm at z 12, 1.30 at z 13 and 1.45 over z 14–17.8 (the strip's band rigidly, so its seat is unchanged), 0.55 on the shelf at z 18 and 0 at the lamps' bottom, faded in over x 56–68. Step 188 grows that move towards the bumper's ends by up to 0.18 mm (smoothstep over \|y\| 0–22), so it is rounder in plan. The exhaust, wheels, lamps and everything ahead of x 56 do not move. Step 190 (`a`): the lid end's lift is one value per lane (`agents/ref/tailwarp_lift.json`, 167 lanes over \|y\| 0–20.7, measured on the finished edge and fed back twice, faded out over \|y\| 20.7–23.5), so every lane's rear edge reaches its 65° point at z 31.32–31.34; every old-body vertex on the deck (x 50.5–70, \|y\| < 20.3) within −0.03 to +0.10 mm of the skin goes 0.05 mm under it. Plain numpy, no scipy. Run after `paint2.py build cand3`: `Blender -b IN.blend --python-exit-code 1 -P scripts/tailwarp.py -- OUT.blend [a\|s189\|s186\|ctl_none] [--report OUT.json]` (`a` is Step 190, `s189` Steps 188–189, `s186` Step 186, `ctl_none` the no-op control). |
| `scripts/lidroll.py`, `agents/ref/lidroll.json` | R69 lid roll (REVIEW.md Step 190), run last, after `tailwarp.py`: the skin-only top (`body` and `boot_skin`) is ray-cast on a 0.25 mm grid. Per x and side the lid's outer band (\|y\| 10–24) becomes a cubic section that rolls flush and convex into the quarter and ends at Step 189's skin less 0.15 mm with slope −0.275; ahead of x 51–64 the section keeps the lid's own height at \|y\| 19, so the band never climbs behind the front shut line. Just ahead of the rear edge (x 68–69) a smooth floor keeps the band within 0.10 mm of the lid's top, so the edge's rounding stays ≥ 0.30 mm; a smooth cap against Step 189's front crest covers the whole width. The change is weighted in from x 50.5 (52.5 under the rear window's surround) and out over x 68.0–69.5, and every object within 0.6–1.2 mm under the top moves with it. Each rear corner then drops by up to 0.95 mm (\|y\| 23.0–26.0, aft of x 67.7–68.5, above z 27.6–29.2) onto the straight hip line from the lid corner to the lamp's outer top corner, and the 20 body vertices ahead of x 47.7 that `bootskin.py` moves are set back to Step 189. Numbers in `lidroll.json`. Plain numpy, no scipy. `Blender -b IN.blend --python-exit-code 1 -P scripts/lidroll.py -- OUT.blend [ctl_none]` (`ctl_none` is the no-op control). |
| `Exterior-study.blend` | RQ133 with the R47 details and the R48 paint: self-contained, editable closed exterior study. The timeline switches between 11 cameras. Not a print file. |
| `views/` | Renders of the earlier rounds, which the REVIEW.md history refers to (`views/r19/`); round 20 goes in `views/r20/`. |

### Rebuilding the R70 boot

Start from `Antares/Exterior-study.blend` at `84e0827` (Step 190), not
from the current study. With the Blender Python dependencies described in
`scripts/bootskin.py`, run these from the repository root. Use an existing
scratch directory for `OUT`.

```sh
git show 84e0827:Antares/Exterior-study.blend > "$OUT/step190.blend"
blender -b "$OUT/step190.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/bootskin.py -- build "$OUT/skin.blend" r70 --report "$OUT/skin.json"
blender -b "$OUT/skin.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/paint2.py -- build "$OUT/study.blend" cand3 --boot-only
```

The source already contains the lower-tail changes. Do not run `tailwarp.py`
or `lidroll.py` again. The last command uses the packed studio paint and
updates only the rebuilt boot skin's reflection coordinates.

### Rebuilding the R71 rear window and boot

Use the published input for each step, not the current file. Set `ANTARES_BPYLIB` to the
existing SciPy directory described above, and `OUT` to a scratch directory.

```sh
git show 74a6576:Antares/Exterior-study.blend > "$OUT/step191.blend"
blender -b "$OUT/step191.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/deckwindow.py -- "$OUT/rebuilt192.blend" "$OUT/rear.json"
git show 77f38e9:Antares/Exterior-study.blend > "$OUT/step192.blend"
blender -b "$OUT/step192.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/deckwindow.py -- "$OUT/study.blend" "$OUT/corners.json"
```

`deckwindow.py` checks the input digest. It moves the opening, recess,
seal and boot together, fits the upper lid through the old section join,
and updates the studio reflection coordinates at moved corners only.
The second command pair uses the losslessly packed Step 192 input to
select only the lower corner and side-profile adjustment. Do not run
the full paint pass afterwards.

For Step 194, use the Step 191 input directly instead of chaining the
two earlier builds:

```sh
git show 74a6576:Antares/Exterior-study.blend > "$OUT/step191.blend"
blender -b "$OUT/step191.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/deckwindow.py -- "$OUT/study.blend" "$OUT/sides.json" --sides
```

This keeps the flatter header, brings the upper sides in and moves
both lower turns forward and out together. The deck from x = 52 mm
back to the rear edge retains the Step 193 geometry.

For Step 195, start from the published Step 194 study:

```sh
git show 8697db1:Antares/Exterior-study.blend > "$OUT/step194.blend"
blender -b "$OUT/step194.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lidfinish.py -- "$OUT/study.blend" "$OUT/lid.json"
```

`lidfinish.py` checks the source digest, repairs two buried folds,
narrows both shut lines and smooths the shoulders beside them. It
preserves the original encoded normals at untouched corners.

For Step 196, start from the published Step 195 study:

```sh
git show af72916:Antares/Exterior-study.blend > "$OUT/step195.blend"
blender -b "$OUT/step195.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/opening.json"
```

`backlight.py` reshapes the upper opening, its recessed surface and
both pillars together. It seats the hidden lip under the surround
without changing the lower seal or the boot.

For Step 197, start from the published Step 196 study:

```sh
git show e859905:Antares/Exterior-study.blend > "$OUT/step196.blend"
blender -b "$OUT/step196.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight_sill.py -- "$OUT/study.blend" "$OUT/sill.json"
```

`backlight_sill.py` straightens the lower rear opening and the outer
lip together. It samples the existing boot shoulders to shape the
deck behind the new edge. Both lower corner tips stay fixed.

For Step 198, use the same Blender Python environment as for the boot skin
(`ANTARES_BPYLIB` with SciPy and scikit-image). Start from Step 197:

```sh
git show 697ffcf:Antares/Exterior-study.blend > "$OUT/step197.blend"
blender -b "$OUT/step197.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/finish.json"
```

`backlight.py` selects the opening treatment by input digest and calls
`bootskin.finish_quarters` for the two flanks and the right filler shut.
Like the other `Shut gap` ribbons, `filler_shut` is a display-only
surface. Exclude it from printable shells.

For Step 199 use the same environment and the unmodified Step 198 study:

```sh
git show d119122:Antares/Exterior-study.blend > "$OUT/step198.blend"
blender -b "$OUT/step198.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/pillars.json"
```

For Step 200 use the same environment and the unmodified Step 199 study:

```sh
git show b49463e:Antares/Exterior-study.blend > "$OUT/step199.blend"
blender -b "$OUT/step199.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/sightline.json"
```

For Step 201 use the same environment and the unmodified Step 200 study:

```sh
git show 8c97128:Antares/Exterior-study.blend > "$OUT/step200.blend"
blender -b "$OUT/step200.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lidfinish.py -- "$OUT/study.blend" "$OUT/finish.json"
```

For Step 202 use the same environment and the unmodified Step 201 study:

```sh
git show bf44f69:Antares/Exterior-study.blend > "$OUT/step201.blend"
blender -b "$OUT/step201.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/returns.json"
```

For Step 203 use the same environment. The generator takes the exterior
from Step 202 and recuts only the original, unopened shell from Step 199:

```sh
git show d0d998c:Antares/Exterior-study.blend > "$OUT/step202.blend"
git show b49463e:Antares/Exterior-study.blend > "$OUT/step199.blend"
blender -b "$OUT/step202.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/sightline.json" "$OUT/step199.blend"
```

For Step 204 use the same environment and the unmodified Step 203 study:

```sh
git show 7e0dbb9:Antares/Exterior-study.blend > "$OUT/step203.blend"
blender -b "$OUT/step203.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/pillars.json"
```

For Step 205 the generator uses Step 204 for the exterior and clearance
measurements. It recuts the original shell, then restores the Step 204
pillar backing on that shell only:

```sh
git show 7583b03:Antares/Exterior-study.blend > "$OUT/step204.blend"
git show b49463e:Antares/Exterior-study.blend > "$OUT/step199.blend"
blender -b "$OUT/step204.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/envelope.json" "$OUT/step199.blend"
```

Step 206 uses the Step 205 study directly. It reshapes the upper
frame, fairs the painted pillars and trim, and repairs the two front
wing crests in one pass:

```sh
git show 5c28af2:Antares/Exterior-study.blend > "$OUT/step205.blend"
blender -b "$OUT/step205.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/finish.json"
```

Step 207 uses the Step 206 study. The same generator reshapes the
roof turn and both returns, then fits the crown, pillars and trim:

```sh
git show d563f46:Antares/Exterior-study.blend > "$OUT/step206.blend"
blender -b "$OUT/step206.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/roof.json"
```

Step 208 uses the Step 207 study. It seats the two roof returns,
rounds the corner above each side window and fairs the reflections
on the outward-facing paint:

```sh
git show 324954b:Antares/Exterior-study.blend > "$OUT/step207.blend"
blender -b "$OUT/step207.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/pillar.json"
```

Step 209 uses Step 208. It reshapes the lower rear pillars and smooths
the side-window trim, keeping the seal and both trim seats fixed:

```sh
git show a9b7f94:Antares/Exterior-study.blend > "$OUT/step208.blend"
blender -b "$OUT/step208.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/shoulders.json"
```

Step 210 uses Step 209. It reshapes the metal just outside both lid
shut lines, keeping the perimeter, shut lines and rear window fixed:

```sh
git show a7c1a9e:Antares/Exterior-study.blend > "$OUT/step209.blend"
blender -b "$OUT/step209.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lidfinish.py -- "$OUT/study.blend" "$OUT/deck.json"
```

Step 211 uses Step 210. It smooths the upper side-window trim on both
sides without moving the seats, the buried fold or the lower arc:

```sh
git show fa6434d:Antares/Exterior-study.blend > "$OUT/step210.blend"
blender -b "$OUT/step210.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/trim.json"
```

Step 212 uses Step 211. It rounds the flat spot in each shoulder above
the rear lamps, then measures the new metal to update the finish:

```sh
git show d91ab54:Antares/Exterior-study.blend > "$OUT/step211.blend"
blender -b "$OUT/step211.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lidfinish.py -- "$OUT/study.blend" "$OUT/roll.json"
```

Step 213 uses Step 212 and the fitted sections in `agents/ref/lid-crown.json`.
It smooths the lid just inside the two seams at the foot of the rear window:

```sh
git show edf7551:Antares/Exterior-study.blend > "$OUT/step212.blend"
blender -b "$OUT/step212.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lidfinish.py -- "$OUT/study.blend" "$OUT/crown.json"
```

Step 214 uses Step 213. It smooths the upper shoulder where the
reflection turns below each rear pillar:

```sh
git show b8e80b5:Antares/Exterior-study.blend > "$OUT/step213.blend"
blender -b "$OUT/step213.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lidfinish.py -- "$OUT/study.blend" "$OUT/shoulder.json"
```

Step 215 uses Step 214. It corrects the studio reflection at the centre
of the rear bumper without changing its shape:

```sh
git show e394722:Antares/Exterior-study.blend > "$OUT/step214.blend"
blender -b "$OUT/step214.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/paint2.py -- rear-seam "$OUT/study.blend"
```

Step 216 uses Step 215. It seats the painted body against the lid at
the outer end of each rear lamp:

```sh
git show bc7c991:Antares/Exterior-study.blend > "$OUT/step215.blend"
blender -b "$OUT/step215.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lidfinish.py -- "$OUT/study.blend" "$OUT/returns.json"
```

Step 217 uses Step 216. It smooths the roll above both front wheels:

```sh
git show a9306b2:Antares/Exterior-study.blend > "$OUT/step216.blend"
blender -b "$OUT/step216.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/bonnetcorner.py -- wing-roll "$OUT/study.blend"
```

Step 218 uses Step 217. It smooths the shoulders ahead of the front doors:

```sh
git show 612a85d:Antares/Exterior-study.blend > "$OUT/step217.blend"
blender -b "$OUT/step217.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/bonnetcorner.py -- wing-foot "$OUT/study.blend"
```

Step 219 uses Step 218. It seats the graphite edge below the rear lamps:

```sh
git show dc95e2c:Antares/Exterior-study.blend > "$OUT/step218.blend"
blender -b "$OUT/step218.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lamplip.py -- build "$OUT/study.blend"
blender -b "$OUT/step218.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lamplip.py -- gates "$OUT/study.blend"
```

Step 220 uses Step 219. It rebuilds the aft curve of each door mirror
from the original sections. `ctl_s218` in `mirrorform.json` retains
the earlier loft for comparison; `cand` now includes the rounded join.

```sh
git show 6ffcfde:Antares/Exterior-study.blend > "$OUT/step219.blend"
blender -b "$OUT/step219.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/mirrorform.py -- aft-join "$OUT/study.blend"
```

Step 221 uses Step 220. It curves the front wheelhouse liner ends
inwards to follow the painted sills. Use a fresh output path.

```sh
git show a0f1d6b:Antares/Exterior-study.blend > "$OUT/step220.blend"
blender -b "$OUT/step220.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/linerend.py -- front "$OUT/study.blend"
```

Step 222 rolls the lower bumper and the spoiler lip together below
the fog lamps. Use Step 221 and a new output path.

```sh
git show 084477b:Antares/Exterior-study.blend > "$OUT/step221.blend"
blender -b "$OUT/step221.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/frontbumper.py -- lower-join "$OUT/study.blend"
```

Step 223 reshapes the upper corners of both centre pillars on Step 222.
Use a new output path and the same `ANTARES_BPYLIB` as for the rear opening.

```sh
git show 84f58df:Antares/Exterior-study.blend > "$OUT/step222.blend"
blender -b "$OUT/step222.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/details_cb.py -- post-corners "$OUT/study.blend"
```

Step 224 tucks the leading ends of the front wheelhouse liners behind
the bumper. Start from Step 223 and use a new output path.

```sh
git show 82eb20f:Antares/Exterior-study.blend > "$OUT/step223.blend"
blender -b "$OUT/step223.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/linerend.py -- leading "$OUT/study.blend"
```

Step 225 curves the rear liners over the exposed painted returns.
Use a new output path and the same `ANTARES_BPYLIB` as for Step 223.

```sh
git show 667de65:Antares/Exterior-study.blend > "$OUT/step224.blend"
blender -b "$OUT/step224.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/linerend.py -- rear-return "$OUT/study.blend"
```

Step 226 seats the right fuel flap's dark outline just below the
surrounding metal. Start from Step 225, use a new output path and
set `ANTARES_BPYLIB` as for the boot skin.

```sh
git show 57d076e:Antares/Exterior-study.blend > "$OUT/step225.blend"
blender -b "$OUT/step225.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/bootskin.py -- filler-seat "$OUT/study.blend"
```

Step 227 reshapes the painted ends of the roof grooves above the
windscreen pillars. Use the same `ANTARES_BPYLIB` and a new output.

```sh
git show 5276dad:Antares/Exterior-study.blend > "$OUT/step226.blend"
blender -b "$OUT/step226.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/apillar.py -- terminal "$OUT/study.blend"
```

Step 228 fairs both rear pillars into the roof and the outer shoulders
below them. Use `ANTARES_BPYLIB` as above and new output paths. The
fit in `agents/ref/rear-roll.npz` is specific to the Step 227 mesh.

```sh
git show bd4e31f:Antares/Exterior-study.blend > "$OUT/step227.blend"
blender -b "$OUT/step227.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/rear-roll.json"
```

Step 229 rebuilds the painted roof edge above the two rear doors.
The fit in `agents/ref/roof-edge.npz` applies to the Step 228 study.
Use the same `ANTARES_BPYLIB` and new output paths.

```sh
git show fc61eb7:Antares/Exterior-study.blend > "$OUT/step228.blend"
blender -b "$OUT/step228.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/roof-edge.json"
```

Step 230 reforms the silver strip and its black return around both
rear side windows. Use the Step 229 study and `agents/ref/dlo-leg.npz`
with the same `ANTARES_BPYLIB` and fresh output paths.

```sh
git show af0bbf1:Antares/Exterior-study.blend > "$OUT/step229.blend"
blender -b "$OUT/step229.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/backlight.py -- "$OUT/study.blend" "$OUT/quarter-arc.json"
```

Step 231 rebuilds the two windscreen pillars from the Step 230 study
and `agents/ref/pillar-section.npz`. Use the same `ANTARES_BPYLIB`
and a new output path.

```sh
git show eb8070a:Antares/Exterior-study.blend > "$OUT/step230.blend"
blender -b "$OUT/step230.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/apillar.py -- pressing "$OUT/study.blend"
```

Step 232 forms the boot shut at both lower rear-window corners from
the Step 231 study and `agents/ref/shut-section.npz`. Use the same
`ANTARES_BPYLIB` and fresh output paths.

```sh
git show 949c7b7:Antares/Exterior-study.blend > "$OUT/step231.blend"
blender -b "$OUT/step231.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/lidfinish.py -- "$OUT/study.blend" "$OUT/shut.json"
```

Step 233 builds the painted band below both rear lamps from the Step 232
study and `agents/ref/lamp-band.npz`. Use the same `ANTARES_BPYLIB`
and a new output path.

```sh
git show f62e285:Antares/Exterior-study.blend > "$OUT/step232.blend"
blender -b "$OUT/step232.blend" --disable-autoexec --python-exit-code 1 -P Antares/scripts/rearform.py -- lamp-band "$OUT/study.blend"
```

## Status

**Below the rear lamps:** [Whole car and close-ups in both finishes](views/r20/lamp-band.png).
One painted band runs across the rear instead of a raised lip and a
hollow. A short glint remains under the outer lens corner.

**Boot shut:** [Both finishes and a close-up of the bend](views/r20/shut-section.png).
The gap now turns once into a straight, even line on each side.
The pale reflection on the dark green metal beside it remains.

**Windscreen pillars:** [Before and after, in paint and neutral grey](views/r20/pillar-section.png).
One rounded strip now runs from the windscreen seal to the silver
door frame, without the deep groove or the second strip of rubber.

**Rear side-window frame:** [Paint, grey, both low angles and visible silver width](views/r20/quarter-arc.png).
The strip no longer pinches almost shut halfway down the rear pillar.
There is still some narrowing and a small step where the frame meets the roof.

**Roof edge:** [Paint, neutral grey and the actual folds](views/r20/roof-edge.png).
The roll above each rear door now follows a single crease into the
corner. The silver side-window frame is separate from this strip.

**Rear pillars and shoulders:** [Low rear view, paint and neutral grey](views/r20/rear-roll.png).
The dip above the side-window trim and the notch in the shoulder
have been reduced on both sides. The rear seal and straight lower
window edge keep their previous positions.

**Roof corners:** [Paint and grey, both sides](views/r20/terminal-c69.png).
The white flash at each front pillar is gone. The seal and lining
are unchanged. The [whole-car surface review](views/r20/metal-review-c70.png)
also shows the wing, bumper and rear shoulder issues still open.

**Fuel flap:** [Right rear quarter in paint and neutral grey, with four close-ups](views/r20/filler-c67.png).
The shut line now follows the surrounding metal instead of dipping
into the groove at the sides. The lower lip still catches the light.

**Side windows:** [Centre pillars before and after, both sides and neutral grey](views/r20/posts-c61.png).
The front and rear openings now turn into the centre pillars without
the reverse notch. The door shut and chrome stay in place.

**Lower front bumper:** [Both corners, far outline and neutral grey](views/r20/join-c59.png).
The broad shelf under the fog lamps is now a narrow join. The lamps,
intake and lower spoiler wall stay in place.

**Front wheelhouses:** [Bumper ends](views/r20/leading-c62.png) and
[sill ends](views/r20/liners-c58.png). The black points ahead of and
behind the front tyres are gone. The painted sills, arches and wheels
are unchanged.

**Rear wheelhouses:** [Both sides and neutral grey](views/r20/return-c64.png).
The liners cover the bright diagonal tabs behind the tyres without
lowering the bottom edges or moving the painted arches.

**Door mirrors:** [Step 219 and Step 220, both sides and neutral grey](views/r20/mirrors-c56.png).
The outer wall now rounds into the rim without the dip that made the
reflection jog. The glass, rim and mounts are unchanged.

**Rear lamps:** [Both profiles, neutral grey and rear three-quarter](views/r20/lamps-c55.png).
The pointed ends below the lamps are gone. The outline still extends
0.30 mm (0.95 cm full size) beyond the photograph at that height.

**Front shoulders:** [Step 217 and Step 218, both sides and neutral grey](views/r20/shoulder-c51.png).
The reflection bends more gradually towards each front door. It still
widens at the seam.

**Surface progress:** [Both rear pillars and the front wing, Step 205 to Step 217](views/r20/surfaces-c50.jpg).
The paired views use the same light and camera on each side. The metal
beside the side windows is smoother and the front reflection is continuous.

**Round 21, R75 front wings:** [Step 216 and Step 217, wheel-level and front views](views/r20/wing-c50.png).
The reflection tapers more gradually over the wheel. The narrow stretch
closer to the headlamp remains.

**Round 21, R73–75 outer lamp ends:** [Step 215 and Step 216 in paint and grey](views/r20/return-c49.png).
The pale dot and broken line beside each lamp disappear at normal
resolution. A separate gap over the silver strip remains farther
around each corner in the low view.

**Round 21, R73 rear bumper:** [Step 214 and Step 215, with close-ups](views/r20/seam-c48.png).
The narrow reflection below the bright strip now crosses the centre
without a break. The neutral grey views are unchanged.

**Rear body and window opening:** [Steps 190, 209 and 214 side by side](views/r20/rear-progress-c42.jpg).
The straight rear view shows the change in the opening and the sightline
through the cabin. The two rear three-quarter views show the shoulders
in the same light. The last row shows the surfaces in neutral grey.
The uneven band above the lamps remains. Step 215 only closes a small
paint break at the bumper centre, not visible at this scale.

**Round 21, R73 shoulder below the pillar:** [Before, finish alone and Step 214](views/r20/bridge-c42.jpg).
The reflection runs straighter on both sides as it approaches the
pillar. A tighter turn remains at the pillar itself. The lower edge
and the straight rear view are unchanged.

**Round 21, R73 lid at the rear window:** [Before, finish alone and Step 213](views/r20/crown-c41.jpg).
The lid rises less behind the window. The dark patches at the corners
shrank by 27% and 28% in the two rear three-quarter views. Seen nearly
level from behind, the seam shadow thickens by two pixels at the corners.
The straight sill and the seams have not moved.

**Round 21, R73 rear shoulders:** [Before, finish alone and Step 212](views/r20/roll-c39.jpg).
The reflection above the lamps runs straighter on both sides. Its width
varies 27–46% less in the two rear views. It still rises beside the
pillar. The dark patches at the corners of the rear window are separate.

**Round 21, R75 upper window trim:** [Step 210 beside Step 211](views/r20/trim-c38.jpg).
The sharpest kinks on the silver strip are about half as sharp. Seen
from below, its edges turn 16–29% less but still pinch halfway down.
The painted metal and the rear opening are unchanged.

**Round 21, R73/R75 outer deck shoulders:** [Step 209, finish-only control and Step 210](views/r20/deck-c37.jpg).
The shallow hollows outside the lid seams are about 27% less deep.
The reflection now follows the shoulder more evenly on both sides.
The dark patches inside the seams at the foot of the window remain.

**Round 21, R75 lower pillars and window trim:** [Steps 205, 208 and 209](views/r20/finish-c36.jpg).
The metal rolls more evenly into the shoulders. In the low rear view,
the ripple measured on the paint alone fell by 29% on the left and
27% on the right. The lower bend in the silver strip is smoother.
The upper window corners and the curve higher up the strip still
differ from the photographs.

**Round 21, R75 roof returns and paint:** [Step 207 beside Step 208](views/r20/pillar-c34.jpg).
The tips no longer poke through the roof. Both pillars have a more
even reflection, but the wider dip beside the seal and the wavy trim
are still visible from below.

**Round 21, R75 roof and trim:** [Step 206 beside Step 207](views/r20/roof-c33.jpg).
The bright zigzag across the roof is gone. The paint on both pillars
is more even, and the silver strip turns more smoothly. The low rear
views still show a valley beside the seal and a bend in the lower trim.
Step 208 addresses the projecting return at the window corner.

**Round 21, R74–75 surface finish:** [Step 205 beside Step 206](views/r20/finish-c32.jpg).
The reflection over each front wheel is continuous. The upper rear
frame is narrower and the painted pillars are smoother. A low rear
view still shows a dip between the roof trim and seal, and a kink
in the chrome. The straight sill, boot and view through the cabin
stay fixed.

**Round 21, R74 rear window:** [Step 204 beside Step 205](views/r20/envelope-c29.jpg).
The view through the cabin is wider and the top is flatter. Across 57
rows the width error against the owner's photograph fell by 51.6%.
The top corners still turn in earlier than in the photograph. The
outside seal, straight sill and boot stay fixed. The thinner inner
header is for Phase A; see [Step 205](REVIEW.md) for the Phase B work.

**Round 21, R74 lower rear pillars:** [Step 203 beside Step 204](views/r20/pillars-c26.jpg).
The lower pillars and quarter-window trim now flare less beside the
rear opening. The seal, straight sill and view through the cabin stay
fixed. The opening still looks darker and narrower than in the owner's
photograph.

**Round 21, R74 through-view:** [Step 202 beside Step 203](views/r20/sightline-c25.jpg).
The view through the front opening is wider at the sides and upper
corners. The rear seal, straight lower edge and exterior panels stay
fixed. The arch still looks darker and the clear view is narrower than
in the owner's photograph.

**Round 21, R74 quarter-window returns:** [Step 201 beside Step 202](views/r20/returns-c24.jpg).
The dark backing now closes the daylight slits between the trim and
both rear pillars. The silver edge, painted panels and rear opening
stay in place. The close-ups show the change in gloss and grey.

**Round 21, R73 rear finish:** [Step 200 beside Step 201](views/r20/finish-c23.jpg).
The lid now has a smoother reflection behind the straight window edge.
The body returns above both lamps close a slit visible from below. The
chrome around the lenses stays. The two outer corner smudges remain.

**Round 21, R74 open sightline:** [Step 199 beside Step 200](views/r20/opening-c22.jpg).
The front and rear windows now open through the inner shell. From
directly behind, the smaller opening is the view through the front
window. From above, the dark lining hides the underside of the car.
The side windows remain closed recesses. No glazing or cabin fittings
were added.

**Round 21, R74 outer pillars:** [Step 198 beside Step 199](views/r20/pillars-c21.jpg).
The outer chrome and adjoining metal sit closer to the rear opening.
The complete rear seal, its straight lower edge and the dark recess
are unchanged. The comparison is of the exterior, not a view through
the cabin.

**Round 21, R73–R74 rear opening and finish:** [Step 197 beside Step 198](views/r20/finish-c20.jpg).
The upper window is wider, with a higher header and a broader rubber edge.
The straight lower edge and both returns stay fixed. The painted quarters
no longer carry vertical impressions from the filler recess. The dark
window recess is still opaque; the study does not model a view through
the cabin.

**Round 21, R72 lower rear window:** [Step 196 beside Step 197](views/r20/boot-c19.jpg).
The lower seal now runs straight for 34.42 mm (109 cm full size)
between the corner transitions. The boot side seams and the upper
window are unchanged. A faint dark streak remains on the deck just
behind the glass.

**Round 21, R71 rear window:** [Step 195 beside Step 196](views/r20/boot-c18.jpg).
The upper corners turn more smoothly and the sides no longer kink.
The pillar widths, far inset, sill bow and boot shape remain open.

**Round 21, R71 boot perimeter:** [Step 194 beside Step 195](views/r20/boot-c17.jpg).
Both shut lines are narrower. The parallel dark stripe on each
shoulder is gone. The window and centre of the deck have not moved.
The upper window turns and the curve of the sill remain open.

**Round 21, R71 window sides and pillars:** [Step 193 beside Step 194](views/r20/boot-c16.jpg).
The rear window now tapers more evenly from a wider sill to a narrower
top. Both pillars have a smoother reflection. The bright bend at the
start of each boot shut line remains under review. R71 remains open.

**Round 21, R71 lower window corners:** [Step 192 beside Step 193](views/r20/boot-c13.jpg).
The two lower turns now meet the start of the boot shut lines more
directly. The header and sill retain their widths. The middle of the
deck is closer to the side photograph; the last two stations still
appear high in that view. R71 remains open.

**Round 21, R71 rear window and boot:** [Step 191 beside Step 192](views/r20/boot-c12.jpg).
The opening is wider at the top with a flatter header. The deck now
slopes continuously to the rear roll instead of forming a central hump.
The lamps and bumper have not moved. The lower seal still turns up
briefly where it meets each quarter. R71 remains open.

**Round 21, R70 boot:** [Step 190 beside Step 191](views/r20/boot-c11.jpg).
The lid, rear face and both quarters now turn into the lamps as one
surface. The swollen corners and oval reflections above the lamps are
gone. The lamp tops are visible without moving the lenses. The vertical
highlight comes from the studio light. The edge appears low in one
rear-left view, but that camera's alignment at the boot is unverified.
Previous variant: Step 190 at `84e0827`.

**Round 21, R69 lid:** [before and after](views/r20/boot-c10.jpg). The bump on the lid's rear edge at each shut line is gone: the rear edge is now one straight, level line across the lid (the 65° point of its rounding within 0.02 mm of one height in all 331 lanes; Step 189 spread over 0.69 mm, 2.2 cm real), the lid's outer band rolls flush into each quarter, and each rear corner turns down onto the straight hip line to the lamp. In the rear-right photograph's camera the band between the lid's edge and the lamp tops now lies within 2.2 px of the photograph's (Step 189: 16 px). Still wrong: the quarter tops still read as separate humps beside the lid instead of one flat deck, and the rear corners show wavy highlights; the shut line's turn onto the rear face sits 0.10 mm further from the photograph (accepted deviation). Previous variant: Step 189 at `f5f7142`.

**Round 21, R68 shut lines:** [before and after](views/r20/boot-c9s.jpg). The lid's shut lines now reach the tail 0.7 mm (2.2 cm real) further inboard, straight in plan from the rear window to the lamps: in both rear-left photographs' cameras, where they meet the lamps' top corners they now sit within 0.30–0.77 mm of the photographs' (Step 188: 1.18–1.62 mm, 4–5 cm, outboard). Nothing else moved. Still wrong: the line is lifted 0.05 mm off the lid and its front end dips under the lid skin by up to 0.2 mm where the new skin meets the old one (hidden; inherited); the bright tick at each hip's lamp corner. A raised rear wing, as in the owner's green picture, is shown to him as a preview only, pending his choice. Previous variant: Step 188 at `e17744a`.

**Round 21, R68 bumper ends:** [before and after](views/r20/rear-c8r.jpg). The bumper's outer ends came forward by up to 0.18 mm more than its centre (about 0.6 cm real), so it is rounder in plan: its top-aft corner on the side photograph's diagonal now sits 0.47 mm (1.5 cm) full against 0.71 mm, inside the 0.60 limit, with the centre, the shelf and the strip's seat held. Still wrong: the owner still reads the boot's shape as wrong; the bright tick at each hip's lamp corner. Previous variant: Step 187 at `32cf395`.

**Round 21, R68 bumper:** [before and after](views/r20/rear-c8.jpg). Its top-aft corner is now brought in by the R68 bumper ends step above. The rear bumper moved forward under the tail by up to 1.45 mm (4.6 cm real): in the side photograph's camera its face and strip now sit within 0.43 mm of the photograph's (Step 186: up to 1.9 mm, 6 cm, aft), and the shelf between the lamps and the strip is 2.44 mm deep against the photograph's 2.67 (was 3.94). The arch end, the lamps and the exhaust did not move. Still wrong: the bumper's top-aft corner is 0.7 mm (2.3 cm) full (OPEN); the bright tick at each hip's lamp corner. Previous variant: Step 186 at `795280f`.

**Round 21, R68 boot:** [before and after](views/r20/boot-c7.jpg), its rear bumper now moved by the R68 bumper step above. The lid now ends in a level, crisp edge over a taller, flat rear face, as in the owner's green rear picture: the face above the lamps is about 0.45 of the lamp's height (Step 185: 0.35–0.39), and the edge stands level across the lid, then rolls into the hip. The whole tail above the bumper moved forward, by up to 1.9 mm (6 cm real) at the lamps' bottom, so in the side photograph's camera the rear edge and the lamp faces now sit within 0.37 mm and 0.16 mm of the photograph's (Step 185: 2.1 and 1.9 mm aft). Still wrong: the side corner outline is 0.5 mm (1.6 cm) full (OPEN); a small spike at each hip's turn onto the lamp; the rear bumper sits 1.1–2.6 mm (3–8 cm) too far aft. Previous variant: Step 185 at `1986b1a`.

**Round 21, R67 boot:** [before and after](views/r20/boot-c5.jpg), its lid end now replaced by R68 above. Each rear quarter is now a full rolled shoulder: it leaves the lid nearly level, then curves down into the crisp crease at lamp-top height, up to 0.66 mm (about 2 cm on the real car) higher at its top than Step 184's flat facet and up to 1 mm (3 cm) fuller in the middle. Step 184 read as a raised box on sloping hips, with an outlined panel on the lid and a ridge behind each rear door; both are gone. Measured against the owner's rear-left photographs, the quarter's outline now lies within 0.29 mm (about 1 cm) of the photographs', where Step 184 was up to 0.87 mm (2.8 cm) low. The hip, the lid's rear face and the lamps are unchanged. Still wrong: the hip's rounding is not measured; a small fleck at each lamp's front top corner.

**Round 21, R66 boot:** [before and after](views/r20/boot-c4.jpg), its quarters now replaced by R67 above. The boot end is rebuilt as one new skin over the old body. Each rear quarter is now a flat facet falling from the lid's side edge to a crisp crease at lamp-top height, over a straight, dark flank. The hip runs straight from the lid corner down to the lamp's outer top corner, and the lid's rear face is one clean surface with a straight upper edge across the full width. Before, the old rear corners were cut away by a 4–10 mm chamfer (up to about 30 cm on the real car), which made the boot look rounded and crumpled. In the owner's rear-left photograph's camera, each facet is now evenly bright over a dark flank, as in the photograph. Still wrong: in close-ups a small bright fleck sits at each lamp's front top corner, and a faint outline and dot show on the flank ahead of the lamp.

The [R65 lamps](views/r20/lamps-c3.jpg) are unchanged: the hard round disc that read as a sticker on each headlamp lens is gone (the reflector bowl now fades in softly and barely shows), both lamps match, and each indicator shows five soft shaded ribs instead of ten hard lines, as in the owner's photographs. No shape changed. Still wrong: at whole-car size the lenses read as pale panels rather than clear glass over a reflector.

The [R65 mirror length](views/r20/mirror-c3.jpg) and [exhaust tip](views/r20/exhaust-c3.jpg) are unchanged: each door mirror housing is 2.7 mm longer (about 8.5 cm on the real car) and reaches forward into the window corner as a rounded pod, as in the owner's side photograph; its height and outer edge are unchanged, so it stays inside the front photograph's outline. The exhaust tip is satin steel with a dark bore instead of a near-white tube. Still wrong: seen from behind, the mirror housings are about 7 % narrower than in the photograph.

The [R65 finish](views/r20/finish-c2.jpg) is unchanged: the headlamp lenses read as clear glass with a thin bright rim and no stepped tone edges, the indicators are clear, the shut lines are fine dark lines as dark as in the owner's side photograph instead of inked on, and the wheel arch lips no longer carry a bright ring. No shape changed. Still wrong: the headlamps lack the photographs' dark reflector detail.

The [R65 wheels](views/r20/wheels-c2.jpg) are unchanged: each wheel's five windows now run out to the rim lip between straight, parallel-sided spokes, and their outer walls catch the light, as in the owner's side photograph, so the wheels read open rather than as flat discs with holes. The rear wheels sit 0.4 mm further out on each side. Still wrong: the rim lip's highlight is softer than in the photographs.

The [R65 rear pillar](views/r20/rear-pillar-r65.jpg) is unchanged: the rear pillar and the rear quarter's shoulder forward of the boot end are rebuilt as one skin: the rear window's side edge runs straight, the pillar is a flat panel without the swelling at its foot, and the shoulder's reflection rises as one straight band into the boot end's, as in the owner's photographs. The change shows mainly in close-ups. Still wrong: the rear window's lower corner is rounder than in the photographs, and the rear door window's chrome frame along the pillar bends in an S.

The [R65 rear bumper](views/r20/rear-bumper-r65.jpg) is unchanged: as in the owner's photographs, the rear bumper's face now stands upright and its whole lower run rounds forward into the underside, which lifts its lower edge by up to about 2.5 mm (about 8 cm real); in the direct rear its ends no longer droop below the centre, and the exhaust's tip now shows below the left corner where the photographs place it. Still wrong: the lower corners read faceted in close-ups, and the exhaust tip is matt and sits a little low.

The [R65 boot end](views/r20/rear-end-r65.jpg), which rebuilt the boot end and hip behind the rear door shut from design curves as one skin with the lid ending in one round roll, is now replaced at the corners, quarters and rear face by the R66 boot skin above; the shoulder forward of it is unchanged.

The [R65 gloss finish](views/r20/gloss-r65.jpg) is unchanged: the green, which already matched the owner's picture, now has a glossy studio finish instead of a matte one, so the body shows reflections as in his photographs and its form can be judged. Still wrong: the rear quarter's reflection now shows its unevenness clearly; the rear end is rebuilt next at centimetre scale (`car-experts/PROCESS.md`, round 21).

The [R64 lamp trim](views/r20/lamp-trim-r64.jpg) is unchanged: as in the owner's boot photographs, each tail lamp has a bright surround and a thin bright strip runs along the foot of the boot lid from shut to shut. The tail lamps sit 0.12 mm higher and the tail panel with its small lamps and the plate 0.45 mm higher, so the boot lid's rear face is no longer too tall. Still wrong: in the side photograph the rear bumper's end meets the tail lamp, where the model leaves a gap of about half a millimetre.

The [R64 paint angle](views/r20/paint-angle-r64.jpg) is unchanged: the paint's reflection assumes the owner's photographs' downward view of about 17.5° instead of 3°, so the flat face above each tail lamp reads nearly black, as in the photographs, and the sides are closer to the photographs' near-black; the upper rear quarter's shading is smoothed so that it shows one broad soft reflection. Still wrong: a faint unevenness where the rear pillar meets the shoulder.

The [R64 straight rear](views/r20/rear-straight-r63.jpg) is unchanged: as in the owner's photographs, the boot lid's rear edge, the tail panel with its lamps and the rear bumper now run straight across the back instead of bowing about 2 mm rearward at the centre, so the tail no longer reads as a rounded pillow. The lamps keep their shape, the car's length is unchanged and the bumper keeps its ledge. Step 172 rebuilt the [small lamps beside the plate](views/r20/inset-flat-r64.jpg) flat in the straight tail panel, which removed the faint step above them.

The [R63 boot corners](views/r20/boot-corner-r63.jpg) are unchanged: the crumpled fold above each tail lamp is gone. As in the owner's photographs, the corner is now a flat rear-facing face, its top one crisp diagonal edge from the top of the boot-lid shut down to the lamp's top outer corner, with the top of the rear wing rolling smoothly over it, and a small lip runs along the lid's rear edge. Step 171 then straightened the rear end.

The [R63 boot edge](views/r20/boot-edge-r63.jpg) is unchanged: the boot lid no longer rolls over like a pillow into the tail lamps: as in the owner's photographs, the flat deck now turns down into the rear face along one crisp edge across the full width, the quarter's top edge carries on across the boot-lid shut, and the corner above each tail lamp is a defined vertical corner instead of a crumpled blob. Step 170 then rebuilt the corners above the lamps.

The [R61 front plate](views/r20/front-bumper-r61.jpg) is unchanged: the front number plate now sits in a shallow recess in the bumper with only a thin dark edge, as in the owner's photographs, and the recess lip rolls softly into it instead of stepping. Seen from the side the plate's end no longer shows past the bumper corner. Both blind reviewers preferred it.

The [R61 boot form](views/r20/boot-form-r61.jpg) is unchanged: the boot end is rebuilt as one surface: the lid now rolls over in one convex turn, tighter towards the side shuts as in the owner's photographs, into a flat rear face, without the hook, the dished face or the crumpled band the gloss showed along the lid's rear edge. Both blind reviewers preferred it. Step 169 then gave the lid a crisp rear edge.

The [R60 mirror sail](views/r20/mirror-sail-r60.jpg) is unchanged: each door mirror now sits on a black triangular sail in the front corner of the door window, as in the owner's photographs, instead of floating over the glass. Both blind reviewers preferred it in the close-ups; at whole-car size it is a tie.

The [R60 shut lines](views/r20/shut-lines-r60.jpg) are unchanged: the door, wing, bonnet and boot shuts now read as dark continuous gaps, as in the owner's photographs, instead of faint hairlines. Both blind reviewers preferred them (eight and seven of eight comparisons).

The [R59 paint gloss](views/r20/paint-gloss-r59.jpg) is unchanged: the paint now shows broad light and dark clear-coat reflection bands over the same green, so the bonnet, shoulders and boot read as shaped glossy panels instead of flat matte ones. Both blind reviewers preferred it in eleven of twelve comparisons. The gloss also shows surface ripples on the front wings, the bumpers and the boot lid's trailing edge that the flat paint hid; they are listed in REVIEW.md and are the next smoothness work.

The [R60 front indicators](views/r20/front-indicator-r60.jpg) are unchanged: each corner indicator now shows fine horizontal ribs at the pitch of the owner's front photographs, where it had four broad soft bands. Both blind reviewers preferred it in eight of ten comparisons and never preferred the old one.

The [R59 rear lamps](views/r20/rear-lamps-r59.jpg) are unchanged: the rear lamps are now smoked dark red with a dark smoked middle tier, where the model had a pale grey band, and each has a bright red cell at the inboard end of its top tier, as in the owner's rear photographs. Between them the boot-lid unit reads as two red slats on a black panel, without the grey bar it had. Both blind reviewers preferred the new lamps in every comparison.

The [R57 boot end](views/r20/boot-end-r57.jpg) is unchanged: seen from the side, the boot lid's rear edge no longer has a small hook over a hollow: it leans into the rear face in one smooth line, as in the owner's photographs, and from the rear left the lid still ends in one crisp dark line, which now fades out before each side shut without a tick. Both blind reviewers preferred it in every side view. From the rear left the line is a little weaker than before, and the lid's break still bows slightly more in plan than the photographs' line.

The [R57 rear window](views/r20/rear-window-foot-r57.jpg) is unchanged: the rear window's glass now reaches aft onto the boot deck as far as in the owner's two rear left photographs, flush with the deck: its bottom edge stood 1.7 mm short at the corners and up to 5.2 mm short in the middle, and now sits within 0.4 mm of the edge traced in both photographs. Seen from the side, the moved glass foot shows as a pale tongue on the deck behind the rear pillar; a dark band along the glass foot lost its blind review to the light rim the photographs show, so the tongue stays.

The [R55 rear bumper side](views/r20/bumper-fold-r55.jpg) is unchanged: the false fold that read as a second dark moulding below the rear bumper's bright strip is smoothed out, as in the owner's side photograph.

The [R55 door shut lines](views/r20/door-shut-r55.jpg) are unchanged: the front and centre door shuts read as continuous dark lines, as in the owner's side photograph.

The [R55 rear wheel-arch liner](views/r20/liner-end-r55.jpg) is unchanged: the black tongue that hung down behind each rear tyre is gone, and daylight shows between the tyre and the body behind it, as in the owner's side photograph.

The [R55 wheels](views/r20/wheel-relief-r55.jpg) are unchanged: a brighter machined rim lip, darker window walls and soft light behind the five windows, as in the owner's photographs.

The [R55 corner indicators](views/r20/indicator-glass-r55.jpg) are unchanged: they read as bright, clear ribbed glass, as in the owner's side and front photographs.

The [R55 sunroof seal](views/r20/sunroof-seal-r55.jpg) is unchanged: the sliding roof panel is outlined by a thin dark seal, as in the owner's front and side photographs.

The [R55 front plate](views/r20/plate-edge-r55.jpg) is unchanged: its white field starts as far out on the near side as in the owner's front photograph.

The [R55 auxiliary recess](views/r20/aux-recess-r55.jpg) is unchanged: between the near fog lamp and the centre air intake the front bumper now shows the small dark recess with a lit lower lip seen in the owner's front photographs; the far side stays plain, as in the photographs. A critic from another model family confirmed the green and the body-colour bumpers.

The [R55 wheel wells](views/r20/wheel-wells-r55.jpg) are unchanged: the wheel wells above the tyres now read near-black, as in the owner's side photograph, instead of a mid-grey band that merged with the tyres.

The [R55 wheel windows](views/r20/wheel-windows-r55.jpg) and [tail-lamp smoke](views/r20/taillamp-smoke-r55.jpg) are unchanged: the five windows in each wheel now read near-black, as in the owner's side photograph, instead of mid-grey, and each outer tail lamp's smoked middle tier carries a soft darker shoulder and a lighter return instead of one flat grey.

The [R55 headlamps](views/r20/headlamp-field-r55.jpg) are unchanged: each headlamp's clear lens shows light and shade from the reflectors behind it, a bright inboard bowl and a bright band across the upper middle, as in the owner's front photograph, in place of an almost flat pale field that read as a white slab.

The [R55 windscreen corner](views/r20/windscreen-corner-glass-r55.jpg) is unchanged: the jagged glass fragments at each top corner of the windscreen are gone: the glass edge there now follows one clean arc inside the seal.

The [R55 rear pillar](views/r20/c-pillar-panel-r55.jpg) is unchanged: the rear pillar panel between the rear window and the rear door glass now twists evenly, so the dark diagonal band in the owner's view is fainter and the creases at its foot are softer.

The [R48 tail-lamp smoke](views/r20/tail-lamp-smoke-r48.jpg) is unchanged: each outer tail lamp's smoked middle tier now has a lighter reflector block at its inboard end, and the pale strip under the middle tier is 0.50 mm wide, as in the rear photographs.

The [R48 tail-lamp tiers](views/r20/tail-lamp-tiers-r48.jpg) are kept: the tail lamps' red tiers are now a clear red, as in the rear photographs, and the middle tier is one smoked blue-grey band without dividers, with only the straight gap between the inner and outer units.

The [R55 bonnet/wing corner](views/r20/bonnet-wing-zipper-r48.jpg) is unchanged: the wing roll beside each bonnet shut, above the indicator, is now smooth: the two rows of small saw-teeth along the crease are re-surfaced from the skin around them, without touching the shut line.

The [R48 windscreen pillar turn](views/r20/a-pillar-turn-r48.jpg) is unchanged: each windscreen pillar now turns into the roof on a smooth 2.7 mm arc, with glass, seal and crest following it together, instead of a mitred corner that showed as a kink in the outline.

The [R48 boot-lid side shut](views/r20/boot-shut-r48.jpg) is unchanged: the shut line along each side of the boot lid, over the shoulder and down the rear face, now reads as one thin dark line, as in the owner's photographs, instead of a pale hairline.

The [R48 headlamp wiper removal](views/r20/no-headlamp-wipers-r48.jpg) is unchanged: the small dark wiper arms that Step 128 put on the headlamps are gone again: the owner's rule is no headlamp wipers, even where photographs show them. `scripts/hlwipers.py` can now only remove them.

The [R48 front bumper ends](views/r20/bumper-end-r48.jpg) are unchanged: each front bumper end now runs diagonally down round the tyre as a continuation of the arch lip, with the dark wheel arch right behind it, as in the owner's front photograph, instead of a near-vertical cut with a band of body colour before the arch.

The [R48 fog lenses](views/r20/fog-lens-r48.jpg) are unchanged: each fog lens now shows fine vertical flutes, a darker reflector field with a brighter hot spot and bright end clips, as in the owner's front photograph, instead of one flat pale grey.

The [R48 rear-window bead](views/r20/rear-bead-flush-r48.jpg) is unchanged: the rear window's surround now reads as one thin dark seal: the body-colour outer half of the bead lies flush with the body instead of standing up as a second contour beside the seam.

The [R48 body green](views/r20/paint-green-r48.jpg) is unchanged: the body paint is now a cooler dark green, sRGB 29, 46, 46, closer to the owner's photographs measured in daylight; it stays as dark as before and still reads green under studio light.

The [R48 door handles](views/r20/door-handles-r48.jpg) are unchanged: each black door handle now reads as a lever standing proud of the door, with a lit top edge and a dark gap beneath, as in the owner's photographs, instead of a flat pocket inside a grey ring.

The [R48 roof edge](views/r20/roof-edge-r48.jpg) is unchanged: the roof outline is now continuous: the sunroof groove no longer cuts two V-notches into it, and the glass slits at the tops of the windscreen pillars are closed.

The [R48 grille](views/r20/grille-r48.jpg) is unchanged: the grille now reads as three thin bright slats over two deep dark openings, as in the owner's photographs, instead of a flat grey panel behind two rods.

The [R48 rear-window seal](views/r20/rear-glass-seal-r48.jpg) is unchanged: the heavy dark outline round the rear window is now a thin seam, as in the owner's photographs.

The [R48 fog lamps](views/r20/fog-lamps-r48.jpg) are unchanged: each fog lamp is now a pale lens set slightly into a clean opening in the bumper, inside a thin bezel, as in the owner's photographs. The thick dark frame and the stepped outline round it are gone.

The [R48 sill crease](views/r20/sill-crease-r48.jpg) and [rear liner ends](views/r20/rear-liner-r48.jpg) are unchanged: a crisp crease now runs along the bottom of the doors where the sill turns under, as in the owner's side photographs. The square dark liner tab that hung below the body in front of each rear wheel is gone.

The R48 [tail lamps](views/r20/taillamp-bands-r48.jpg) and [front indicators](views/r20/indicator-r48.jpg) are unchanged: the middle of each tail lamp no longer reads as one solid black blank: the smoked band now ends in a lighter ridge before the lower red, as in the owner's rear photographs. The outer end of each front indicator now slopes back from the wing with a small lower turn, in place of a rounded capsule.

The [R48 far windscreen pillar](views/r20/far-pillar-r48.jpg) is unchanged: the far windscreen pillar no longer reads as one broad black band: it is now a thin dark seal, about 0.9 mm, with a green strip beside it, matching the near pillar and the owner's photographs.

The [R48 rear lower edge](views/r20/rear-edge-r48.jpg) is unchanged: the rear bumper now ends in one deep, smooth lower curve from each wheel arch to the centre, as in the owner's photographs. The body apron that hung below the bumper, and the knee by each wheel, are gone.

The [R48 tail-lamp seats](views/r20/lamp-seat-r48.jpg) are unchanged: the pale strip that read as a loose silver rail above each tail lamp is now the dark lamp seat, as in the owner's rear photographs.

The [R48 bonnet fairing](views/r20/bonnet-r48.jpg) is unchanged: the dent where the bonnet swage dived above each inner headlamp is smoothed out, and the doubled, pinched bonnet shut above each lamp divider is eased, so the bonnet reads as one smooth panel.

The [R48 roof header and fuel flap](views/r20/roof-fuel-r48.jpg) are unchanged: the thin gap above the side window trim, which showed light through and doubled the bright line along the roof, is closed in body colour. The right rear wing now has its flush round fuel flap, as in the owner's photographs.

The [R48 bumper fairing](views/r20/bumpers-r48.jpg) is unchanged: the painted bumpers are faired: the top edge of the front lower intake now runs straight, where it had a 0.5 mm hump under the plate, and the lower edges of the chin spoiler and rear apron are smoothed. The rear apron still hangs slightly below the bumper.

The [R48 front optics](views/r20/optics-r48.jpg) are unchanged: each headlamp now shows a broad inboard reflector field under the fluting, and each corner indicator has four horizontal bands, as in the owner's photographs, in place of two plain white blocks. The lens shapes are unchanged.

The [R48 windscreen seal](views/r20/windscreen-r48.jpg) is unchanged: each windscreen pillar now has one even near-black seal band, 0.8–0.96 mm wide, in place of a dark–green–dark stripe that pinched to 0.2 mm, with body paint outside it. The two washer jets on the bonnet are now round domes.

The [R48 paint](views/r20/paint-r48.jpg) is unchanged: body-colour bumpers, chin spoiler and mirror housings. Its green, first sRGB 27, 46, 40, is now sRGB 29, 46, 46 (R48 body green, above).

The [R47 details](views/r20/details-r47.jpg) are unchanged:
- smoked tail lamps with dim red bands, replacing bright red and pale strips;
- a yellow rear plate and a white front plate, both plain;
- framed clear fog-lamp lenses in place of slots;
- the sunroof outline in the roof;
- the lock beside each front door handle.

Apart from the bumper, bonnet and rear-edge fairing, the body shape is unchanged. The [lower door joints](views/r20/lower-door-joints.jpg) and boot spoiler are as in RQ133.

The file opens at the owner's angle (frame 11). Compare the rear three-quarter at 1, front at 2, side at 3, boot lip at 4, rear shoulder and lamps at 5, mouldings and mirrors at 6, windscreen at 7, rear opening at 8, whole rear at 9 and whole front at 10. The Blender file is the source for this study. Only the details, paint, windscreen seal, lamp optics, bumper fairing, roof header, fuel flap, bonnet fairing, lamp seats, rear lower edge, far pillar seal, tail-lamp ridge band, indicator taper, sill crease, rear liner ends, fog lamps, rear-window seal, grille, roof edge, door handles, body green, flush rear-window bead, fluted fog lenses, front bumper ends, boot-lid side shut lines, windscreen pillar turns, bonnet/wing corners, tail-lamp tiers, tail-lamp smoke, rear pillar panels, windscreen glass corners, headlamp light and shade, wheel windows, tail-lamp smoke, wheel wells, the auxiliary recess, the front plate's near end, the sunroof seal, the corner indicators' glass, the wheel finish, the rear liner ends, the door shut cores, the rear bumper's side, the rear window's foot, the boot end, the rear lamp colours, the indicator ribs, the shut lines, the mirror sails, the boot form, the front plate, the boot edge, the boot corners, the straight rear, the rear lamp lift and trim, the quarter shading, the rear region, the rear pillar, the paint gloss, the wheel windows, the rear track, the lamp, lip, shut and exhaust finish and the door mirror housings are rebuilt from RQ133, by `scripts/details.py`, `scripts/paint.py`, `scripts/windscreen2.py`, `scripts/optics.py`, `scripts/bumpers.py`, `scripts/roofslot_fuel.py`, `scripts/bonnet.py`, `scripts/tail.py s05`, `scripts/apron.py`, `scripts/windscreen3.py`, `scripts/taillamps.py a`, `scripts/indicator.py cand`, `scripts/sill.py cand`, `scripts/arch.py liner`, `scripts/foglamps.py`, `scripts/rearglass.py seal`, `scripts/grille.py`, `scripts/pillars.py cand`, `scripts/handles.py relief`, `scripts/paint.py tint --rgb 29,46,46`, `scripts/rearglass.py flush`, `scripts/foglamps.py flutes2`, `scripts/bumperend.py wrap`, `scripts/tailshoulder.py seam2`, `scripts/apillar.py cand`, `scripts/bonnetcorner.py noswage`, `scripts/taillamps.py mid`, `scripts/taillamps.py smoke`, `scripts/cpillarfoot.py buildA cand`, `scripts/apillar.py rim`, `scripts/opticfield.py build cand`, `scripts/windowdepth.py build cand`, `scripts/smokefield.py build cand`, `scripts/welldepth.py build cand`, `scripts/auxreturn.py build cand`, `scripts/platechord.py build cand`, `scripts/roofseal.py build fallback`, `scripts/indicatorlight.py build cand`, `scripts/wheelrelief.py build cand`, `scripts/linerend.py build cand`, `scripts/doorcore.py run --variant fallback`, `scripts/bumperfold.py build --fallback`, `scripts/rearwin.py build`, `scripts/bootend.py build`, `scripts/taillamps2.py build cand`, `scripts/frontlamps2.py build cand`, `scripts/shutlines.py build cand`, `scripts/sail.py build cand`, `scripts/bootform.py build`, `scripts/frontbumper.py build cand`, `scripts/bootedge.py build`, `scripts/bootfacet.py build`, `scripts/bootcorner.py build`, `scripts/bootwarp.py build`, `scripts/lamplift.py build`, `scripts/quarternormals.py`, `scripts/rearform.py build`, `scripts/pillarform.py build cand`, `scripts/bumperform.py build cand` (it replaces `scripts/bumperplan.py build cand` and runs its plan move), `scripts/exhaustplace.py build cand`, `scripts/wheelform.py build cand`, `scripts/mirrorform.py build cand`, `scripts/finish4.py build`, `scripts/finish5.py build` and then, last, `scripts/paint2.py build cand3`. Step 140 removed the Step 128 headlamp wipers, so `scripts/hlwipers.py` is left out. See REVIEW.md Steps 116–183 and the [earlier door hems and sill](views/r20/door-hems.jpg).

Previous studies: [R48 paint](views/r20/paint-r48.jpg), [RQ133 lower door joints](views/r20/lower-door-joints.jpg), [RQ91 silver window and body trim](views/r20/bright-trim.jpg), [RQ89 silver wheels](views/r20/wheel-silver.jpg), [RQ81 boot face and plate recess](views/r20/boot-face.jpg), [RQ77 clear corners and amber side repeaters](views/r20/front-signals.jpg), [RQ58 windscreen header](views/r20/header-study.jpg), [RQ49 wheel arches](views/r20/wing-edges.jpg), [RQ48 wheel-well lining](views/r20/wheel-wells.jpg), [RQ47 alloy wheels](views/r20/wheel-faces.jpg), [RQ43 upper door seams](views/r20/roof-joint.jpg), [RQ42 mirrors](views/r20/mirror-shells.jpg), [RQ40 two-bar grille](views/r20/front-opening.jpg) and [RQ37 rear window and boot lid](views/r20/rear-sill.jpg).

Earlier comparisons: [RQ36 lower windscreen and cowl](views/r20/windshield-return.jpg), [RQ34 door frames and quarter lights](views/r20/window-joints.jpg), [RQ33 smoother windscreen backing](views/r20/windshield-bow.jpg), [RQ32 slimmer front pillars](views/r20/windscreen-posts.jpg), [RQ31 roof and shorter rear opening](views/r20/roof-line.jpg), [RQ29 rear surround and backing](views/r20/rear-opening.jpg), [RQ27 wing and door mouldings](views/r20/strip-step.jpg), [RQ24 windscreen base and bonnet](views/r20/scuttle.jpg), [RQ22 rolled boot-lid spoiler](views/r20/boot-edge.jpg), [RQ18 fog lamps and lower intake](views/r20/lower-face.jpg), [RQ16 mirrors and windscreen foot](views/r20/cabin-study.jpg), [RQ14 spoiler ends, rear lamps and plate surround](views/r20/tail-study.jpg), [windscreen foot, wipers and headlamp rims](views/r20/front-study.jpg), [boot lid, spoiler and rear lamps](views/r20/rear-study.jpg), [windscreen, wings and rear bumper](views/r20/screen-and-deck.jpg), [cabin and boot](views/r20/exterior-refinement.jpg) and [lamp seats, trim and lower front return](views/r20/lower-return.jpg).

### Previous published exterior

**[C-FXG](https://github.com/vasilyevstan/3d-design/commit/885141938cfc26bf68be99f8482e4fe9436f8ac4):** the grille now reads as two dark openings separated by a bright edge. Only the finish changed. [Before and after](views/r20/fxg-grille.png) (REVIEW.md Step 79).
- **Mirrors:** [C-AP](views/r20/cap-mirrors.png) seated the mirrors inside the curved window trim instead of on blocks below it. The graphite housings have recessed silver panes (Step 76).
- **Windscreen:** [C-AO](views/r20/cao-wipers.png) replaced the two bars with curved blades, tapered arms and rounded pivot housings (Step 75). The far blade still drops too low towards the pillar.
- **Front lamps:** [C-AF](views/r20/caf-divider.png) widened the headlamps and narrowed the corner indicators, with the lower trim joint under each sloping divider. The upper tip still misses the notch where the bonnet should meet the lamp.
- **Nose:** the fog lamps sit on the traced outline, set into a shallow recess in the bumper (0.11 mm from the owner's front photograph, was 1.73); the seam under the bumper follows the lip. Open: the spoiler ends stop short of the wheel arch (a sunk end was tried and reverted), a bulb over each headlamp corner, the headlamps themselves, a lumpy bonnet where the photographs show one smooth panel with two faint swage lines, the fog lens's curled inner end in the silver car's view and a pale flap at the bumper's outer corner (Step 69).
- **Tail corner:** [C-AA](views/r20/caa-boot.png) smoothed both boot shoulders. The upper shut line is a single thin strip but still stops about 1.4 mm before the deck edge and does not meet the vertical line above the lamp. There is a small mark at the chrome strip's centre seam.
- **Glasshouse:** one continuous window-chrome loop with the lower rail along the belt, a flush black B-pillar, a thin quarter-light divider and a body-colour C-pillar band on the owner's car. Open: the C-pillar band top, the rear-screen header, the eave and rear-screen rim kinks, a lip at the A-pillar top and the chrome turn at the C-pillar foot (Step 67).
- **Tail lamps:** [C-AU](views/r20/cau-lamps.png) rolled the top edge onto the boot-lid inserts. The upper red band takes up 27.1% of the lamp height against 25.9% in the owner's photograph. [C-LO2](views/r20/lo2-lamps.png) added deeper claret bands and a neutral smoked centre while keeping that edge, the [C-AM dividers](views/r20/cam-lamps.png) and the [C-AC plate surround](views/r20/cac-lamps.png). The inner edge, narrow painted gap and shape of the reflector highlights remain open.
- **Cameras:** the owner's rear three-quarter and front photographs fit well only on their near halves, so their far halves are shown, not judged (Steps 68–69).
- **Design:** round d8Z is the current design (55 curves). C-AA is at da15978, C-D at 140e1b1, C-C at 9d3c8e9, C-B at 1a1438e, C-A at ed0c724, iteration 37 alone at e8aba70.
- **Open:** the rear window still looks too large to the owner. Its header and lower edge, the roof, the rear lamps and the unfinished boot joint need further work.
