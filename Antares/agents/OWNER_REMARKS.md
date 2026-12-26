# The owner's standing remarks

These are the owner's own requirements and complaints, in his words as closely as they can be unbranded. **Every candidate's
brief quotes the open ones, and every reviewer of the panel (`car-experts/`) answers each one in scope "fixed" or "not fixed"
with the image that shows it.** A remark is closed only when the owner says so; until then it stays open, however good the
numbers look.

| # | Remark | Where to look |
|---|---|---|
| R1 | A look-alike of the owner's first car, 150 mm long, dark green (almost black); doors, bonnet and boot lid open; printable as it is, without glue, on a Bambu Lab P2S. Glass may be skipped. | whole car; `check_motion` |
| R2 | A very high level of detail: it must not look like a child's drawing. Finesse everywhere. | all close-ups |
| R3 | "The nose is wrong; the bonnet near the front lights is the wrong shape." | bonnet front edge, lamp corners, wing/bonnet corner |
| R4 | "There is no curve between the headlamps, check the pictures." "It is not a viewing angle effect." The bonnet front edge is one straight, level line from lamp to lamp (master photo; the snow photo). Earlier settlements that made it climb or sweep back (G01, G02, F01, the "lip rise") are **void**. | bonnet front edge, front and high front 3/4 |
| R5 | "The hood is still wrong, all the remarks I told you before are still wrong." Never close R3, R4 or the lamp/wing corner from numbers alone: the owner closes them. | nose at the owner's angles |
| R6 | The shape of the back of the car is wrong; the rear corner shape is wrong (the owner's close-up of the rear corner); there must be an exhaust pipe. | tail, rear 3/4, top |
| R7 | The door must not end on the roof: check how the door outline meets the glasshouse on the real car. | side, rear 3/4 |
| R8 | No holes, no broken or uneven surfaces, no shapes nobody can explain ("what is that?"). | close-ups at 12 mm field of view |
| R9 | Reviews use the real photographs, side by side with the model, from matched cameras. Instructions are specific, measured, deliberated and disputed before they become a plan. | `car-experts/PROCESS.md` |
| R10 | Loop until every reviewer gives 10 for similarity, quality and ease of build. | exit rule |
| R11 | Keep the local files current so the owner can open and check them: the closed exterior is `Antares/Exterior-study.blend` (the opening model `Antares/Antares.blend`). After every push, fast-forward the owner's own checkout of the repository too, so the files he opens are the pushed ones. | every pass |
| R12 | Everything lives in the `3d-design` repository, in the `Antares` folder. No other repository. | repository |
| R13 | **Owner's screenshot, round 16: the front door window and A-pillar.** A bright strip curls into a hook at the foot of the A-pillar, a short loose bright piece floats inside the window opening, and dark diagonal bars cross the open window: the glasshouse reads as a skeleton, not a car. | side, front door window, A-pillar foot, through the openings |
| R14 | **Owner's screenshot, round 16: the bonnet from the front.** The front edge still droops between the lamps, the bonnet top is lumpy with blotchy highlights, the outer corners fold over the lamps, the lamps read as flat grey slabs. | front view, bonnet, lamp corners |
| R15 | **Owner's screenshot, round 16: the round flap on the rear quarter** sits on a stepped ledge with a black notch under it. | right rear quarter, flap, the ledge and strip below it |
| R16 | **Owner's screenshot, round 16: an end corner seen from the side** is a bulbous lump with a vertical seam through it. Find where on the model this was taken. | side view of the body ends |
| R17 | **Owner's screenshot, round 16: the tail from behind.** A boxy boot with cushion-like rolled corners, an L-shaped black line at one corner that the other side does not have, small red bars for lamps. | rear view, boot lid, tail lamps, shut lines |
| R18 | **Owner's screenshot, round 16: looking into an open window** shows a large flat panel and loose bright rails and posts: it does not read as a car. | through the side and rear window openings |
| R19 | "What you have now is terrible, it is even worse than it was." (Said about a half-built live state in round 16.) The reading "the round-16 model is not a base" is **overruled by R29**. | whole car |
| R20 | "Do not invent shapes." Every line comes from a reference; a shape no reference shows is not built (`car-experts/PROCESS.md`). | every change |
| R21 | "You can take images from the internet, you can compare." Use internet photographs and factory dimensions of the same body; compare in images. | reference pack |
| R22 | "The plan should be endless loop until you get it right." | exit rule |
| R23 | It is a **sedan** (the owner's word), four doors. | wording, whole car |
| R24 | "When you are done looping and the likeness is 10/10 save this model and in another blender file modify this model to have opening doors, trunk and the hood; run that in the loop to preserve the original model likeness, ease of print." | opening phase (Phase B, `car-experts/PROCESS.md`) |
| R25 | **Owner's screenshot, Stage 1.1 plain body (front 3/4 from above):** "it is not 7/10, it is -5/10". The analysts' 5-7 scored outline millimetres; the owner scores what he sees: a pillowed nose band with grooves instead of headlamps, no grille or bumper, a domed bonnet, tiny black wheels. Likeness is scored only side by side with his photos in the print palette (glance pairs, `agents/tools/review.sh`); the owner's number is the anchor. | whole car at the owner's angles, palette render |
| R26 | **Owner's screenshot, Stage 1.1 side view:** "the side view is also wrong if you compare with reference pictures". Against the side photograph: the nose is a pointed sloping wedge where the real car has a tall blunt lamp and bumper face; the tail is a tall rounded cushion where the real one is crisp and vertical with a lamp unit and a separate bumper bar; the wheels are flat grey discs; the side has no rubbing strip, chrome line, black sill or window frames; and in the matched side camera the model's nose and tail run about 1-1.3 mm beyond the photo outline (the one-sided compare did not count model excess). | side view, matched side photo, two-sided outline |
| R27 | "Make sure that judges are able to distinguish those problems with the model in the future." Every candidate's validation answers each of the owner's screenshots with the same view of the candidate and says whether the problem is still visible; likeness is judged on glance pairs in the print palette; the outline compare is two-sided. (The round-17 blind calibration was retired with that system, R29.) | every judging run |
| R28 | **Owner's screenshots, round 17 Stage 2a:** "these are wrong shapes": the front view (beak bonnet over small slab lamps, a proud chin), the side view (pointed wedge nose, rolled cushion tail), and a close-up of a rolled edge with a highlight and a second line inside it. No candidate may show a rolled edge with a doubled line. | front, side, every body edge close-up |
| R29 | "You were closer before you started from scratch, at least there was some resemblance, that means that our system does not work." "Scratch our agent system and learn from the Boeing project." The round-17 loft and agent system are retired; the base is the round-16 closed study; the work runs as Boeing-style candidates (`car-experts/PROCESS.md`). | process, base |
| R30 | "Still keep on looping without asking me until you get the 100% similarity." The loop runs autonomously; the owner is not asked between candidates. | exit rule |
| R31 | "If you are working in an open blender - I do not see any marginal even improvement." (Round 18, during c7, a 1.75 mm axle move that ran seven disputes.) Every candidate must make a change the owner can see at his cameras. | every candidate |
| R32 | "Indeed there is not much change, we agreed that first we make the model, then we figure out opening doors, trunk, hood and the printing." Until he says the likeness is 10/10, the closed study is judged on likeness only; print, stock, clearance, slice and opening gates belong to Phase B (R24). | process, gates |
| R33 | "Make substantial changes that affect the model and lead it to the right direction, if you will be changing small minor items we will work forever." (Round 18, after c23–c27.) Candidates c28–c34 rebuilt whole regions. | every candidate |
| R34 | "I see changes in the model, but it becomes more skewed and way worse." (Round 18, after c34.) The multi-object generator is retired. | whole car |
| R35 | "Would it be better if the analyst first will iterate over a sketch … deliberate the options with different models, create a plan that would loop in the cycle. Will erase the current 3d model and create it from scratch." Round 19 rebuilds the body from scratch as one shell over a blueprint (REVIEW.md, Step 50). | process, base |
| R36 | "Do not stop for my look, iterate, I will be providing my inputs on the way, make sure files are on the drive and also being committed to the repo." "You had no problems drawing boeing 747 and aerobus a380, learn from those sessions." | exit rule, process |
| R37 | (Round 19, iteration 24) "This is not 10/10, but there is some resemblance, I would say it is 4/10, review the details, discuss with models how to ensure we move in the right direction with the design." The owner's number is the anchor. | whole car |
| R38 | (Round 19, iteration 37) "I think you are getting there ... there are too many inconsistencies on the body - not smooth surfaces, cracks, parts not matching each other; the similarity is getting there - you really think that this is similarity 10/10? the models really judged so? really? the challenger did not challenge that?" Smooth surfaces, no cracks, parts that meet; the challenger must say what is still wrong. | every surface and join |
| R39 | (Round 20) Review the earlier work gently, deliberate with models why it could not produce a good result, plan a looped implementation that iterates over the **design** first and then creates the 3D model; "if you can find better sources to draw the design of a car - go ahead". Choices: loop until he says 10/10; the design book is published without waiting for him; this round ends at the closed exterior (Phase A). | process, references |
| R40 | (Round 20, option A) "The sketches are very basic but maybe they can be a basis for drawing a model, if the face and tail still a miss - you need to correct it." Taken as the go-ahead for option A (face and tail as patches bounded by the design curves). | face, tail, process |
| R41 | (Round 20, after P-1 shipped the exact tail lamps) "Why did you stop looping? I think we are getting somewhere, you need refinement, detail smoothness, correctness of the rear lamps, roof, start looping - discuss with different models how to move forward." The loop never stops at a publish; the next cycle starts at once. | rear lamps, roof, smoothness, process |
| R42 | (Round 20) The owner sees better resemblance but the rear window looks too large, the tail lights are wrong and there are strange bumps on the boot. Additional sources are welcome. Step 70 reduces the bumps; it does not resolve the window or lights. | rear window, tail lamps, boot corners |
| R43 | (Round 20) The owner sees progress but wants smoother surfaces and more references. Check the front shield, tail lights, rear bumper shape, rear window shape and side mirrors. "the rear spoiler is also off - just noting" Keep the spoiler and review its profile and ends together with the boot-lid shut. | windscreen and front, tail lamps, rear bumper, rear window, mirrors, boot spoiler |
| R44 | "I do not see any improvement in the model for the last 2 days. review how you design, we are not moving anuywhere" Check the actual surfaces against the last version the owner saw, not just the latest trim or render. | whole car at the same cameras |
| R45 | On the low front three-quarter view of RQ4: "this is amazing! very well done! I think now smoothness of the surfaces, rear spoiler corrections and windshield corrections". Keep the stance and cabin proportions from that view. | owner angle, windscreen, bonnet, rear corner and side profile |
| R46 | (Round 20, after RQ81) "you are on the right track, it starts to resemble, same comments as I gave you last time and I do not see marginal improvement, I think you have to rethink how to proceed". None of the rethink's packets shipped: the single-panel and whole-front refits lost lines, and the windscreen corners tied in the blind check. The spoiler and bumper packets were stopped: one was overtaken by a parallel session, the other's possible change was too small to see (car-experts/LESSONS.md). Run one loop per car. | process, smoothness, windscreen, spoiler |
| R47 | (Round 20, after RQ128) "very good progress, you still need to work on the detail, smoothness of the surfaces and the rear spoiler, windshild as well". | details, every painted surface, boot spoiler, windscreen |
| R48 | (Round 20, after the R47 details) "I see the last change to the model was done at midnight today only. I think you need to select the corect green color, bumpers should be also the color of the body, work on smoothness and detail of the surfaces". The owner's instruction overrides the earlier dark-bumper ruling (Step 106). | paint colour, bumpers, every painted surface, details |
| R54 | (Round 20, after Step 139) "no wipers on the head lights, we discussed that already". Step 128 had added headlamp wiper arms from a photograph against the trim sheet below; Step 140 removes them and `scripts/hlwipers.py build` now refuses to run. Check every packet against the trim sheet before it is built. | headlamps |
| R55 | (Round 20, after Step 141, on a viewport view of the left rear pillar panel between the rear window and the rear door glass) "smoothness of the surfaces - compare with the refernces and this part plus the spoiler- check with rerefences and consult with other models you are off there". The panel shows a dark diagonal valley, a bright blob at the pillar foot and a lump at the bottom. | rear pillar panel, every painted surface, boot spoiler |

**Trim sheet (owner, round 17):** master photograph = the black sedan in a yard, front three-quarter; rear boot spoiler: yes;
headlamp wipers: no; windows: open (no glass); free sources only (no bought drawing).

**Round 16 (owner):** "almost all the corrections I gave you are still wrong". R3-R8 and R13-R18 stay open on the restored
round-16 base. The owner's screenshots are kept with the photographs, outside the repository.

**Round 18 (R29, R30):** the round-17 analysts, judges, scores and calibration are retired. Each candidate is reviewed,
ruled, challenged, built and validated by the four-model panel in `car-experts/` (lead, challenger, defender, shape
critic); the loop ends only when the owner says the likeness is 10/10.

Open question for the owner (not a loop item): glass. He said it can be skipped; it can be offered as an optional add-on.

**Round 19 (R34–R36):** the body is rebuilt from scratch as one mirrored subdivision shell over an orthographic
blueprint and a numeric station table, as the aircraft were built. The round-18 generator, tools and print files are
kept only at the git tag `antares-r18-final`. The loop runs without stopping for the owner's look; he gives input as it
comes.

**Round 20 (R37–R40):** design first. The shape is settled in 2D sheets drawn over the registered photographs and the
factory drawings, and only then built once as one designed skin (REVIEW.md, Step 60). Round 19 is kept at the git tag
`antares-r19-final`.
