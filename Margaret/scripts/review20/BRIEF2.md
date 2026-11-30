# Review 20, round 2: final stand v7p (load, creep, seating)

The user asked whether the PLA boat bends the stand down and how the model physically sits on it (the fork may need a dip). The stand must stay light and minimalistic. Round 1 agreed on four things: dip to +25, a 6.5 mm neck, a spine instead of a thicker plate, and a pre-tilt only if needed. Please **challenge or defend** the final design below. Answer in 10 bullets or fewer; say "accept" or name a concrete change with its number.

## Final geometry (`files/yacht-build/v7o/stand/`, generator `files/stand_neck.py`)

- Size: 98.0 × 63.8 × 56.5 mm. Volume: 10.91 cm³ (base 6.59, neck 2.48, head 1.43, spine 0.68).
  - Sliced, no supports: **11.87 g** (v7o 10.61 g).
  - Printed with tree supports: 14.85 g, 51 min.
- **Neck**: lean 6.5 mm (TL), root section 8.0 × 5.6 mm. XR0 is −61.5.
- **Spine**: a 4 mm tall × 3 mm wide half-ellipse rib on the base centreline. It runs from the neck root, is full height to x −4, then has a cosine taper to x +10.
- **Fork head / dip**: the cradle runs forward to x +25 (v7o: +5). The pads are zero-gap on the hull bottom, x −34.1..+24.9.
  - Cradle rim: to slide forward 12 mm the boat must rise 0.966 mm.
  - Slope at rest: 5.37°. Holds up to 21.3° of forward table tilt.
  - Push to start sliding: 0.24 N.
  - G sits 27.3–31.7 mm inside both pad ends in every case. In v7o it was 8.6 mm from the fore end.
- **Pre-tilt**: the stand is built for the boat pitched **1.0° nose-up** about the hydro G (−3.69, 0.01, −3.6). Under load the stand droops about 1°, so the boat sits level on day one. The renders show the loaded, level state.
- **Lift-off path**: up 3 mm, forward 27 mm (was 29), then up.
  - 0 collisions over 827k vertex checks, majority-of-3-ray inside test.
  - Rudder closest approach: **1.47 mm**. With pre-tilt and a 29 mm slide it was 0.14 mm; the pinch was the rudder against the neck at slide 29.
- **Clearances**: fin to slot 0.40 mm, bulb to neck 4.0 mm, bulb to base 8.0 mm, rudder at rest 19.3 mm, fin TE to stop 0.40 mm.
- **Tipping**, minimum in any direction: 26.4° (69.4 g furler case) to 30.3° (89.4 g full cup).

## Load model and results

Masses: 63.9 g (paper sail), 67.9 g (display sail), 69.4 g (+ furler), 89.4 g (cup filled to capacity).

**FE** (`review20/stand_fe.py`):
- 3D QM6 bricks, printed shell plus a 15 % core at 5 % stiffness, E = 2300 MPa.
- Rigid boat (heave + pitch) on compression-only pad springs; one-sided table contact; active sets iterated to convergence.

Converged results, h = 1.4 mm, 67.9 g:

| Stand | Bow-down pitch |
|---|---|
| v7o | **3.02°**; base lifts 0.9 mm over x −68.5..−12.5 (a cantilever peel at the rear) |
| v7p, no spine | 2.54° |
| spine to −10 | 1.45° |
| spine tapered to +10 | 1.23° |
| **spine A (chosen)** | **0.92°**; lift 0.12 mm; layer tension 0.91 MPa |
| 6 mm spine | 0.95° |
| solid core | 0.77° (rejected: +1.4 g for −16 %) |
| glued to the table | 0.68° |

The final tilted stand at h = 1.4 reports 1.39°. That is voxel aliasing: the 0.31 mm tilt shift drops 64 voxels from the 4 mm spine (2032 → 1968 elements; same geometry, volume 10.94 vs 10.91 cm³).

At h = 0.7, both the tilted final and the untilted A plateau at **0.92–1.04°**. The table active set keeps changing by hundreds of nodes per iteration; a damped run is still going, so these values are not formally converged.

**Beam check** of the neck layers (from the spine top up): 0.83 MPa tension at z −40.5, depth 7.9 mm.

| Case | Safety factor | Elastic head rotation | 1 week (×1.8) | ×3 |
|---|---|---|---|---|
| 67.9 g | 18 | 0.32° | 0.57° | 0.95° |
| 89.4 g | 13.7 | 0.42° | — | 1.25° |

Creep: the printed PLA flexural creep modulus after 1 week is 0.56 × static (Fischbach & Weinberg, arXiv 2302.11240). ×1.8 is used for one week; ×3 is a long-term sensitivity, which a power-law creep model puts at about ×2.3–3.2 over 3 years at room temperature.

**Net boat attitude**, 67.9 g, total pitch ≈ 1.0° elastic, minus the 1.0° pre-tilt:

| Time | Attitude |
|---|---|
| Day one | ≈ 0° |
| One week | ≈ 0.8° bow-down |
| Long term (×3) | ≈ 2.0° bow-down; v7o would be ≈ 9° |

Advice for the user: keep the stand out of the sun and away from heat (PLA Tg is 55–60 °C).

## Questions

1. Is 1.0° the right pre-tilt?
   - 1.5° would centre the long-term band (+0.5° on day one to −1.5° long-term), but it lowers the rudder about 0.6 mm more on the lift-off path (gap ≈ 0.9 mm).
2. Is the evidence enough to ship? h = 1.4 is converged and h = 0.7 plateaus at 0.92–1.04°. If not, what single additional check would you require?
3. Is anything in the geometry or the seating still wrong? Renders:
   - `files/stage7o/render/stand-5.png` (port profile, loaded/level);
   - `files/stage7o/render/stand-3.png` (stand alone);
   - `files/stage7o/render/stand-1.png`;
   - `files/stage7o/render/stand-2.png`.
4. Anything to cut for "light and minimalistic"? The stand is +1.26 g over v7o.
