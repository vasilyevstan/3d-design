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
| `Exterior-study.blend` | RQ133 with the R47 details and the R48 paint: self-contained, editable closed exterior study. The timeline switches between 11 cameras. Not a print file. |
| `views/` | Renders of the earlier rounds, which the REVIEW.md history refers to (`views/r19/`); round 20 goes in `views/r20/`. |

## Status

**Round 20, R55 windscreen corner:** [before and after](views/r20/windscreen-corner-glass-r55.jpg). The jagged glass fragments at each top corner of the windscreen are gone: the glass edge there now follows one clean arc inside the seal.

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

The file opens at the owner's angle (frame 11). Compare the rear three-quarter at 1, front at 2, side at 3, boot lip at 4, rear shoulder and lamps at 5, mouldings and mirrors at 6, windscreen at 7, rear opening at 8, whole rear at 9 and whole front at 10. The Blender file is the source for this study. Only the details, paint, windscreen seal, lamp optics, bumper fairing, roof header, fuel flap, bonnet fairing, lamp seats, rear lower edge, far pillar seal, tail-lamp ridge band, indicator taper, sill crease, rear liner ends, fog lamps, rear-window seal, grille, roof edge, door handles, body green, flush rear-window bead, fluted fog lenses, front bumper ends, boot-lid side shut lines, windscreen pillar turns, bonnet/wing corners, tail-lamp tiers, tail-lamp smoke, rear pillar panels and windscreen glass corners are rebuilt from RQ133, by `scripts/details.py`, `scripts/paint.py`, `scripts/windscreen2.py`, `scripts/optics.py`, `scripts/bumpers.py`, `scripts/roofslot_fuel.py`, `scripts/bonnet.py`, `scripts/tail.py s05`, `scripts/apron.py`, `scripts/windscreen3.py`, `scripts/taillamps.py a`, `scripts/indicator.py cand`, `scripts/sill.py cand`, `scripts/arch.py liner`, `scripts/foglamps.py`, `scripts/rearglass.py seal`, `scripts/grille.py`, `scripts/pillars.py cand`, `scripts/handles.py relief`, `scripts/paint.py tint --rgb 29,46,46`, `scripts/rearglass.py flush`, `scripts/foglamps.py flutes2`, `scripts/bumperend.py wrap`, `scripts/tailshoulder.py seam2`, `scripts/apillar.py cand`, `scripts/bonnetcorner.py noswage`, `scripts/taillamps.py mid`, `scripts/taillamps.py smoke`, `scripts/cpillarfoot.py buildA cand` and then `scripts/apillar.py rim`. Step 140 removed the Step 128 headlamp wipers, so `scripts/hlwipers.py` is left out. See REVIEW.md Steps 116–147 and the [earlier door hems and sill](views/r20/door-hems.jpg).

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
