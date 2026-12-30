# Animation, cloth and handoffs

Original workshop writing by Noa3. Earlier lab measurements describe the stated fixture, not the reader’s scene.

- [Animation: block a motion, close the loop, deliver the frames](#chapter-animation-workflow)
- [Motion field study: what stays in contact?](#chapter-motion-field-study)
- [Production transfers: contact, capture and reusable assets](#chapter-production-transfers)
- [Anime follow-through: weight without the jelly tremor](#chapter-secondary-motion-direction)
- [A cloth file that still works on another machine](#chapter-cloth-cache-handoff)
- Shots: [readable timing](#read-timing) · [expression switch](#expression-switch) · [boiling lines](#line-boil) · [beats on markers](#beat-map)
- Keys and contact: [planted feet](#planted-foot) · [IK and FK](#ik-fk-switch) · [rotations that flip](#rotation-flip)

<a name="anime-2000s-digital"></a>

## Early-2000s digital anime: keep the drawing and the photography separate

**source:** Studio records date Ghibli's first digital paint to *Princess Mononoke* (1997) and its first fully digital feature to 1999; character colour moved from cel paint to a monitor for *Spirited Away* (2001), while Production I.G's *Blood* (2000) still penciled on paper and inked in software. The medium changed; the craft judgements did not (sources and per-decision checks: `docs/research/era-2000s-manga.md` in the workshop repo).

**Action:** Keep ink, character fills, the background plate and shot effects independently adjustable. Build a clean base composite before shot lighting; feed only a named effect pass to Glare, not a second copy of the frame, and keep facial ink out of that feed. Move plates and camera in software transforms, separate from held drawings.

**Pass:** At delivery size compare base and final composite on matching frame numbers: the gaze and cheek shadow read with the effects muted, the effect toggles off without repainting the character, and plate edges stay covered through the fastest move.

**If it fails:** Mute ink and effects separately. A line crawling on a held drawing is a registration or sampling problem first — fixing it by thickening every stroke is the classic regression. Do not infer decade-wide rules (brighter palettes, universal glow, softer faces) from these documented cases.

<a name="anime-90s-motion"></a>

## Design deliberate pose holds instead of slowing down the whole shot

**Action:** Lock the output frame rate first. Block one clear pose held long enough to read, a short change of head angle, then a new hold. Start on a 24 fps timeline, try held drawings/stepped blocking on pairs of frames where the expression should settle, and put denser drawings or keys only into the fast accent if needed. Animate the camera and the character on purpose; applying a Step modifier to all channels will also quantize camera motion.

**Pass:** Compare the same frame indices at both portrait and player size, then play the sequence at speed. Eye and pose should read even with the background flat; the contour stays quiet during holds. Check consecutive frames during the turn before adding motion blur. If the line sparkles in a genuine hold, inspect depth/occlusion and temporal samples; changing acting timing will not repair raster aliasing. If the silhouette is lost without ink, revise hair grouping or posing before adding line weight.

Use the [90s look card](quick/anime-90s.md) for the same camera and brief, and [follow-through](#chapter-secondary-motion-direction) only after the main action reads. The timing recipe is a workshop choice, not a claim that every 1990s production exposed the same drawings for the same number of frames. The original **Bellwater** test holds frames 1–6, turns on twos, overshoots on frame 13 and settles on frame 15. Its repo lab compares the close and game-size output and validates all 36 exposures.

<a name="anime-90s-references"></a>

## Choose which 1990s production decision to transfer

- In Studio Ghibli's *Princess Mononoke* gallery [009](https://www.ghibli.jp/gallery/mononoke009.jpg), the face reads through an angular fringe, nose and chin, a broad cheek/neck shadow and the warm plane against teal forest. In [007](https://www.ghibli.jp/gallery/mononoke007.jpg) group the fur into clear wedges; most strokes describe only the important tufts. **Transfer:** shape the cheek and hair masses before adding ink, and prove the shadow divides before painting interior detail.
- In *Only Yesterday* [008](https://www.ghibli.jp/gallery/omoide008.jpg), the rounded profile has a nearly flat face, fine warm-dark lines and a pale lamp pool on softer shelves. The more detailed phone scene [004](https://www.ghibli.jp/gallery/omoide004.jpg) uses a dark shirt shape against light patterned curtains. **Transfer:** design pose and contrast in the actual prop layout. Put lamp falloff in a separate layer; a heavy facial band is not inevitable.

These are observed gallery stills, not timing evidence. In his [2002 interview with Roger Ebert](https://www.rogerebert.com/interviews/hayao-miyazaki-interview), Miyazaki describes deliberate breathing space between actions and coordinating color with background. Try an intentional hold in your own scene, then judge it in playback. The original workshop turn has a plain background to isolate the face and outline; it does not reproduce the reference paintings.

<a name="chapter-animation-workflow"></a>

## Animation: block a motion, close the loop, deliver the frames

**Route: `animation`.** Does the motion communicate the intended beat at playback speed? Generate `Tide-Register.blend` locally with [the optional Tide Register exercise](portable-use.md#tide-register). Play frames **1–48** at **24 fps** twice. The needle sweeps past a reading, settles, holds briefly, then crosses the center toward the opposite side. Its spindle should not travel. This is a two-second mechanical test, not a character mocap example.

### 1. Block the idea before polishing the curve

Write down **what moves, what must stay planted, and when the viewer should notice the change**. Set the delivery frame rate and range in Output Properties before keying. Pick a camera or side view where the path is legible. Place a visible stationary reference at the joint or foot contact. On a copy of a mechanical asset, put the animated object's origin at the hinge, or parent it to a correctly placed pivot. Rotate by hand and undo; if the hub describes a circle, fix the pivot before setting keys.

At the first frame hover over the one transform you intend to animate (for the needle, **Z Rotation**) and press `I`. Move to the extreme, change that value, key it, then mark the return. Use the Dope Sheet to move a beat in time without changing the pose. Start with **Constant** interpolation (`T` over selected keys in the Dope Sheet or Graph Editor): you can now read each pose and hold without in-between motion disguising it.[293] For a body, block support, passing and landing poses from the camera; don't key every finger to solve a late landing.

| Tide Register beat | Frame(s) | What to look for |
|---|---:|---|
| Cross center | 1, 25 | Same location, opposite travel direction. Identical poses need not mean identical motion. |
| Overshoot | 10, 34 | The largest excursions, −59° and +59° around local Z. |
| Settle and hold | 14–17, 38–41 | The needle backs off to −52° or +52°, then stays still. |
| Close for inspection only | 49 | Matches frame 1 in pose and continues in the same direction. Exclude this duplicate from playback and export. |

### 2. Separate timing from spacing

**Timing** is when the needle reaches the mark; **spacing** is how far the tip travels between frames. If the beat is late, slide the relevant keys in the Dope Sheet. If the beat is on time but feels weightless, leave the frames in place and inspect the **Graph Editor**: slope indicates rate of change of that channel, not the full spatial path.[24] Start with one channel visible.

- **Constant** is for blocking, switches or a deliberate stepped move. The interpolation on a key governs the segment **after** that key.[293]
- **Linear** gives constant change in that channel between keys. Use it to test constant angular speed; it does not guarantee constant world-space speed on a multi-joint chain.
- **Bézier** shapes acceleration and deceleration. Use Auto Clamped handles as a first pass where overshoot is unwanted; set an explicit overshoot key where it is wanted. Flatten a hold with equal values and flat intervening curve, or use Constant on the hold's first key. Inspect the frames *between* hold keys. Matching the two values alone is not proof of a still hold.[24][293]

Track the **tip** or actual point of contact rather than just the object's origin. The origin of a correct hinge barely moves while the needle tip travels in an arc. For a character, calculate a **Motion Path** for the relevant bone over the shot range, update it after editing, and inspect the planted point against a world-space marker.[301] Fix a sliding foot at its contact or root motion first; smoothing the entire action blurs the impact. For body weight, facial transitions and a measured landing, use the [motion field study](motion.md#chapter-motion-field-study).

### 3. Inspect the seam, not just its endpoints

Duplicate the first pose at the closing frame to edit the curve; play only the unique frames. Step **48 → 1 → 2**. If the needle pauses at center, check both for an extra exported frame and for an unintended ease to zero at either end. If it lurches, compare direction and distance per frame on both sides. Match the outgoing and incoming tangent in the Graph Editor for a crossing at speed; a deliberate reversal at an extreme is a different requirement. This rule applies to a pose loop: a locomotion clip with intentional root travel needs a defined displacement per cycle instead of forcing its root back to zero.

**Tide Register, reproduced in Blender 4.5.9 LTS:** the check samples evaluated geometry at every played frame and the closure. The measured spindle drift and angular variation during the holds were **0.0**. The two steps either side of the seam were about **7.73° and 7.33°**, in the same direction; they need not be numerically identical. Two stills with the same pose would not establish any of this.

### 4. Character branch: transfer, correct, then assemble

For a native two-person example rather than a transferred clip, [Between Beats](figure-workflows.md#chapter-adult-figure-staging) shows how to catch a one-frame hand flip before it contaminates the baked swing of a wrist pendant.

Do not treat these as three names for the same operation. The following is a manual route (`untested` on your rig). Dunbar's examples use third-party add-ons; this workshop requires none to play the needle. Blender's NLA does **not** retarget a skeleton by matching strip names.[299][305][306]

| Job | What to do | What should survive the check |
|---|---|---|
| **Retarget** a performance onto another rig | Preserve an untouched take. Check source/target size, facing direction and rest poses. Map the pelvis/root, then torso, arms and legs by function. Choose where root translation belongs and whether the target limb controls are in FK or IK. Test one arm and a planted foot before processing the take.[299] | The intended limb bends on the intended axis, height is plausible, the root does not travel twice, and the support foot stays on its mark. If every pose is rotated, fix the rest-pose/basis mismatch, not every key. |
| **Correct** the resulting motion | Keep the transferred Action; make a working copy or a supported correction layer. Mark the bad contact interval. Set a pelvis or foot offset for that interval; taper it to zero outside it. Compare on/off over the interval plus the adjacent frames. Dunbar's *Animation Layers* is an add-on workflow, not a required native panel.[305][306] | The foot no longer slides or penetrates, but the rest of the performance has not shifted. If both legs drift, inspect the root before compensating both feet. |
| **Assemble** already compatible clips | Give each Action a meaningful name and confirm its assigned **Action Slot** belongs to the intended data-block. In Blender's Nonlinear Animation (NLA) editor, use Action strips to place and trim actions in scene time. Check the strip's action range, scene range, scale/repeat, influence, blend and extrapolation. Solo or mute tracks to locate doubled motion.[295][296][300] | At each cut, check support foot, root position, facing and speed. A crossfade can soften a pose change; it cannot reconcile a planted foot with a moving floor. Align the clips or correct contact before lengthening the blend. |

Use footage and motion data you have permission to use. Keep the original take and the editable actions; if the receiver needs sampled keys, bake a **delivery copy** and check it in the receiving application. A successful Blender preview is not an engine-import test. No capture suit, paid add-on or third-party motion file is supplied or required here.

### 5. Render a recoverable sequence

Set a new output folder, frame range, step **1**, frame rate, camera and resolution. Render a cheap preview at the intended fps; inspect the contacts, holds and seam twice. For a final, choose a numbered **PNG** sequence (or multilayer **OpenEXR** when compositing requires the passes), then **Render → Render Animation**. With a sequence, a failed frame can be rerendered without losing a nearly complete movie.[297]

Before encoding, verify exactly the intended consecutive filenames, read the images at the requested dimensions, and compare the first, extreme, hold and last poses. Encode the verified sequence at the **same** fps, then decode or play the movie and check its frame count, range and the repeated seam. If the movie is too fast but the PNGs are correct, fix the input fps at encoding; do not retime the Action. One final camera still is useful for finish and framing, not proof of movement.

**For tracking shots with linked motion:** derive a repeating ground tile's length from the wheel circumference times a whole number of turns. Drive the near and far scenery with the same displacement and let perspective supply the parallax; a stationary nearby landmark can appear attached to the subject. Match the crank path to the pedal platform's *top*, then cold-open the delivery scene and compare the evaluated sole height as well as the foot origin. Include the check pose in the rig but not the MP4. Compare a separately rendered closure still to frame one, then measure the last-to-first change on the decoded video against normal adjacent steps—identical endpoint poses alone do not detect a duplicate frame, reversal or encoding stutter.

For the stripe that travels on the needle, use the [texturing workflow](materials.md#chapter-texturing-workflow). For chapter starts, narration evidence and the boundaries of the mocap adaptation, use the [creator lessons and source notes](learning-notebook.md#chapter-surface-motion-sources).

The [Tide Register exercise](portable-use.md#tide-register) includes a checker for the generated file. Check rendered playback separately; a pivot and two keyed poses cannot prove timing.

### Sources

[24] https://docs.blender.org/manual/en/4.5/editors/graph_editor/fcurves/introduction.html — Introduction - Blender 4.5 LTS Manual
[293] https://docs.blender.org/manual/en/4.5/animation/keyframes/introduction.html — Blender 4.5 LTS: Keyframes and interpolation
[295] https://docs.blender.org/manual/en/4.5/editors/nla/strips.html — Blender 4.5 LTS: NLA Strips
[296] https://docs.blender.org/manual/en/4.5/animation/actions.html — Blender 4.5 LTS: Actions and Action Slots
[297] https://docs.blender.org/manual/en/4.5/render/output/animation.html — Blender 4.5 LTS: Rendering Animations
[299] https://www.youtube.com/watch?v=AutNCxcK0Xc — Jamie Dunbar: Motion Capture - Retargetting
[300] https://docs.blender.org/manual/en/4.5/editors/nla/sidebar.html — Blender 4.5 LTS: NLA Sidebar
[301] https://docs.blender.org/manual/en/4.5/animation/motion_paths.html — Blender 4.5 LTS: Motion Paths
[305] https://www.youtube.com/watch?v=uIf1kNTxvZo — Jamie Dunbar: Motion Capture - Animation Layers
[306] https://www.youtube.com/watch?v=64SDRd6zkDY — Jamie Dunbar: Motion Capture - combining animations

<a name="chapter-motion-field-study"></a>

## Motion field study: what stays in contact?

Use the first two lessons to plan a landing, the third to inspect the path *between* poses, and the last three to diagnose cloth. The timestamps below point into the original publishers’ videos. The exercises are transfers, not reconstructions.

**1. Block the landing before the limbs.** [SamBam Studios — Landing Animation](https://www.youtube.com/watch?v=oB_M_RGNqFY).[94] Evidence: narration plus 18 sampled storyboard images, roughly 25 seconds apart; not continuous playback. Image times, not instruction starts: **00:45** elongated body proxy; **01:05** two sphere shapes; **01:55** juxtaposed reference poses; **02:20** low, wide stance; **04:00** key, extreme, breakdown and in-between pose list. Put the sphere origin at its underside so squash does not lift it. Block fall, compression and recovery as holds; choose a breakdown for the route, not the arithmetic midpoint. Refresh the motion path after changing a curve. Transfer: retime a two-legged puppet to preserve its foot plants rather than copying the sphere timing. The source rig supplies accessory follow-through; this is not a cloth setup.[94]

**2. Spline the body without losing the hold.** [Blender Studio — Character Animation in Blender](https://www.youtube.com/watch?v=zhktftWbumE).[95] Evidence: public recap transcript and publisher chapter markers; these are entries in the **recap**, not the longer streams. **02:55** plan counter and prop contacts; **03:40** block torso beats first; **09:40** isolate body controls and bracket the end of a hold before splining, leaving face and fingers stepped; **28:10** stagger finger contacts and *reduce* an excessive bounce.[95] Transfer: open a hinged lid, keep it still, then test how little delayed ribbon motion is enough to read the stop.

**3. Test the path through a facial selector.** [Vertex Arcade — Blender 4.0 Facial Animation with NO RIGGING!](https://www.youtube.com/watch?v=1Is3oUvHwdM).[96] Evidence: public narration transcript, with title and uploader checked on the watch page; times are transcript block starts. **05:43** lock local Y while leaving X/Z free; **07:24** round the transform to snap; **10:43** drive a shape key by distance to its icon; **11:45** remove rounding for blends or snap more finely; **13:31** an intervening icon can activate during playback. The constraint holds the plane; the driver changes the mesh. Zero distance means full weight and one means zero *at the demonstrated spacing*.[96] Transfer: key a rubber ball from flat to tall; scrub for an unintended tilted shape and reroute the selector if needed.

**4. Fix the collider before tuning the cloth solver.** [Lewdineer — Making Cloth Interaction with Body Physics](https://www.youtube.com/watch?v=WuBD1Rz7VrM).[97] Evidence: narration transcript checked against timed captions. **01:52** restrict the collision proxy to the contact area; **09:46** shorten and cap a proxy that pinches; **10:36** rebind Surface Deform after changing topology. **11:31** subdivision before Cloth increases solver geometry; **13:56** subdivision after Cloth smooths the output; **14:37** put Solidify after Cloth and before final subdivision. The driving motion is already available; these are not universal clearance or quality settings.[97] Transfer: shorten a capsule collider under a loose cuff, rebind, then replay from the same starting state before changing solver steps.

**5. Release a seam, not the anchors.** [Angel S — How to rip clothes in blender](https://www.youtube.com/watch?v=amUGn13gukc).[98] Evidence: transcript and timed captions for the opening cloth strip and a later shading note. **00:21** the author's mid-simulation split jumps; **00:54** pre-split and pin matching boundaries; **01:25** use a seam-only group in Vertex Weight Mix; **01:39** add at *scene frame* 40, subtract at 41; **02:36** a final Weld reduces the shading break while the seam is held. This brittle, predetermined seam is not stress-driven tearing.[98] Transfer: stretch a streamer between pegs. Scrub the release frame and its neighbors; only the center should part.

**6. Separate gravity, solver cost and wind.** [Disabled Blenderman — Why Your Blender Flags Look Fake](https://www.youtube.com/watch?v=up3zVqyTIpM).[99] Independent baseline selected separately from the first five; evidence is timestamped narration. **00:47** apply rotation and scale; **01:42** reselect the pole-edge group to verify membership; **04:59** assign the pin group and enable self-collision. **05:39** sag without wind and slow evaluation are distinct; **06:04** simplify and retest; **06:35** aim the wind; **10:29** start the cache at *scene frame* −50 for pre-roll. A flag on a fixed edge is not a garment on a moving body.[99] Transfer: compare gravity-only and angled-wind runs with the same pennant; keep its pinned edge still and compare frame one with and without pre-roll.

### Original lab: one pivot change

In the locally generated `landing_pivots.blend`, blue (left) scales about its underside; orange (right) scales about its center. Both follow the same descent to frame 11. Examine the lowest mesh vertex rather than the object origin: at frame 14, both spheres have half their original height, yet only the orange sphere has a gap (0.5 Blender units). At frame 25 both touch again. The floor lies at world Z = 0. This is a transform comparison, not a physics simulation or footage from the lessons.

Set `PY` to the Python executable in a separate environment with `bpy` 4.5.9. From the skill directory, run:

```sh
OUT=$(mktemp -d) || exit 1
"$PY" -IB scripts/landing_lab.py build "$OUT/landing"
"$PY" -IB scripts/landing_lab.py verify "$OUT/landing"
```

Build refuses an existing output directory. Verify reopens the generated scene with scripts disabled, measures all 25 frames, and prints the measurements as JSON. It fails on a contact error. To render the three 384 × 240 stills for first contact, deepest squash and rest, add `--render` to the build command and use a new output directory. Those stills are not evidence for intervening frames.

### Sources

[94] https://www.youtube.com/watch?v=oB_M_RGNqFY — SamBam Studios: How to make a Landing Animation - Blender Animation Tutorial
[95] https://www.youtube.com/watch?v=zhktftWbumE — Blender Studio (presenter: Rik): Character Animation in Blender
[96] https://www.youtube.com/watch?v=1Is3oUvHwdM — Vertex Arcade: Blender 4.0 Facial Animation with NO RIGGING!
[97] https://www.youtube.com/watch?v=WuBD1Rz7VrM — Lewdineer: [Blender] Making Cloth interaction with Body Physics Tutorial
[98] https://www.youtube.com/watch?v=amUGn13gukc — Angel S: How to rip clothes in blender
[99] https://www.youtube.com/watch?v=up3zVqyTIpM — Disabled Blenderman: Why Your Blender Flags Look Fake – Fix It Now

<a name="chapter-production-transfers"></a>

## Production transfers: contact, capture and reusable assets

### A pickup that does not pop

Build the pickup exercise below, then open the generated `pickup.blend`. Play frames **1–18**. The orange token should follow the mint gripper across the gap, then stay on the right base while the empty gripper moves on. Scrub 4→5 and 11→12: neither switch should move the token. The two neighboring frames are deliberately stationary at each handover, separating a switch error from real travel.

1. For a rigid prop, add **Child Of** to the prop, targeting the carrier. Establish the offset at contact; in the UI use **Set Inverse** with other constraints on the owner inactive, before moving the target. Key the constraint's **Influence** rather than changing the object hierarchy mid-shot.[81]
2. For a hard grab, step from 0 to 1 rather than blending through half-influence. At release, first read the evaluated world pose while attached; transfer it to the prop's free transform, then switch influence to 0. Matching only the influence keys will not preserve the free pose. This fixture has no rotating parent and keys translation only; a rotated or scaled real rig needs the complete world transform converted into the correct parent space.
3. Test three independent properties: no discontinuity at either switch, constant relative offset *during* the carry, and no drift *after* release even when the carrier keeps moving. A smooth-looking still proves none of these. If the item jumps, isolate the offset and the free transform before smoothing the animation curves.

**Actual Blender 4.5.9 LTS result:** in a fresh process, all 18 frames evaluated. The token traveled 2.80 m during the carry; maximum change in its offset from the gripper was below 0.000001 m. The pickup jump, release jump and later token drift each measured 0.00 m; the freed carrier moved 1.53 m. Deleting the token's constraint caused the independent check to fail. This is a world-position test of one rigid token, not a test of finger forces or retargeted rotations. The check prints your new scene's results as JSON; add `--render` on a fresh build to create four camera frames locally.

With `PY` set to the isolated `bpy` interpreter, run from the skill directory:

```sh
OUT=$(mktemp -d) || exit 1
"$PY" -IB scripts/pickup_lab.py build "$OUT/pickup"
"$PY" -IB scripts/pickup_lab.py check "$OUT/pickup"
```

**When an add-on is justified:** Roman Volodin's Dynamic Parent automates a similar animated `Child Of` workflow. Its maintainer distinguishes current Blender 5 support from the earlier 4.x-compatible line. This lab uses the native constraint; it does not install the add-on or certify it for your version.[80][81]

**Two ways to diagnose a jump.** In Blender's short *Child Of Bone Constraint* demo, the 7.1 s frame shows the target selector; at 13.0 s both labeled bones have tilted. Inspect which object drives which before adjusting keys. Six frames were sampled; this is a visual observation, not a claim about an unshown inverse matrix.[91] In *Parenting — Blender 2.80 Fundamentals*, the presenter explains selecting the intended parent last around 1:52 and distinguishes clearing the parent from clearing it **while keeping the transform** at 6:14–6:46. The menu is visible at 6:20.[92] Use ordinary parenting for a fixed hierarchy; use keyed influence and pose matching for a handoff. Selecting the right parent cannot correct a mismatched release pose.

### Link or append? Prove who owns the next edit

* **One library, changes should propagate:** `File → Link`. If what you need to move is a linked collection, position a local collection instance. Do not promise that the linked source object itself becomes locally editable.[82]
* **One independent variant:** `File → Append` in a separate clean file. A pre-existing linked copy can change the result of an append, so test the intended starting state rather than clicking both commands in one file.[82]
* **Own checkpoint:** a one-unit shelf module was used by two clean consumers. Its source mesh was then doubled in X. After reopening both consumers, the linked shelf measured **2.0 units** and still pointed to a library; the appended shelf measured **1.0 unit** and had no library pointer. When sharing a linked project, move the project **with** its source library and reopen it. A local render is not a packaging test.

**Loading is not placing.** In Blender's *Asset Linking* lesson, the narration at 4:24–5:11 distinguishes the names available in a source file from the names requested by the receiving file. By 10:52 the script also creates a local instance; the later explanation around 14:48 separates linking data into the file from placing it in the scene.[93] If an item is listed in the data browser but absent from the camera, inspect the scene collection or instance before loading it again. A missing instance is different from a missing source file. Our shelf test above measures propagation, not every step of the film's import operator.

**Evidence boundary:** for the two longer Blender lessons, the complete publisher audio was processed into local speech-recognition notes, selected passages were checked, and six timed frames per lesson were examined. These notes are not publisher captions. No recordings, frame grabs, or transcripts are redistributed.

### Motion capture is not retargeting

FreeMoCap's project and author documentation separate first-recording checks, camera calibration, ground-plane setup and visualization in Blender. Start by confirming the capture pipeline itself works; a valid point track is not proof the target character is posed correctly.[84][85]

**Transfer exercise:** record or use a consented short clip with a planted foot, a quarter turn and a step. First check the source skeleton's up direction, scale, frame rate and rest pose. Then map the target rig. Plot or measure a foot in world space during the intended stance; compare before and after any smoothing. If the source foot stays put and only the target slides, inspect retarget scale, root translation and contact handling before filtering the capture. No real actor or camera calibration was tested for this edition.

For facial capture distinguish *registration* (consistent mesh correspondence) from *animation cleanup*. The Wrap4D release page describes 4D sequence processing; its creator's syllabus separates marker tracking, lip/eyelid contours, facial wrapping and intersection cleanup. These are publisher descriptions, **not** a reproduced commercial workflow or a watched course.[83][86] A neutral Blender exercise: make two expressions with identical topology and check the lid against the eyeball at an in-between frame. Matching vertex counts alone does not establish matching vertex order.

### Use an optional tool only when a native check is clear

| Problem | Native baseline first | What the publisher actually documents |
|---|---|---|
| Joint pinches or weights bleed across a gap | Pose the elbow at rest, halfway and near its limit. Correct a small group locally; keep rigid pieces out of smoothing. | **Smooth Weights** averages vertex-group weights. Surface vs. volume smoothing and symmetry mapping are different decisions. If nearby fingers share influence accidentally, test the neighborhood mode on one finger before a flood operation.[89] |
| A correction depends on several joint angles | Establish one corrective shape first. Test the desired pose, an intermediate pose and an unrelated pose. | Ingo Clemens distinguishes **RBF Nodes** (several driver values and output properties) from **Rapid SDK** (mapping a driving relationship). For a single hinge, the simpler relationship may suffice.[90] |
| Art direction says “put the highlight here” | Move one area light while the camera and exposure stay fixed. Compare reflection placement and shadow shape before adjusting power. | **SMagnusson's Light Painter** places lights based on indicated regions. It is a placement aid, not a material painter or proof of a physically measured source.[88] |
| Many shots or artists repeatedly redo the same work | On one test asset, write down whether the bottleneck is weights, a corrective shape or publishing. | Blender Studio lists **Easy Weights**, **Pose Shape Keys** and **Asset Pipeline** for distinct jobs. Read the individual tool and version requirements before adding a dependency.[87] |

No third-party extension is needed for the shipped exercise. A product page, a course listing and a demo reel are not interoperability or performance tests.

### Sources

[80] https://github.com/romanvolodin/dynamic_parent — Roman Volodin: Dynamic Parent — scope and version requirements
[81] https://docs.blender.org/manual/en/4.5/animation/constraints/relationship/child_of.html — Blender 4.5 LTS: Child Of Constraint
[82] https://docs.blender.org/manual/en/4.5/files/linked_libraries/link_append.html — Blender 4.5 LTS: Link & Append
[83] https://vimeo.com/429211419 — R3DS: Wrap4D release film — publisher description only
[84] https://github.com/freemocap/freemocap — FreeMoCap: original project documentation
[85] https://docs.freemocap.org — FreeMoCap: camera calibration, capture and Blender visualization
[86] https://faceform.com/wrap4d — Faceform: Wrap4D processing order and consistent topology
[87] https://studio.blender.org/pipeline/addons/overview — Blender Studio: optional add-ons by production task
[88] https://extensions.blender.org/add-ons/lightpainter — SMagnusson: Light Painter on Blender Extensions
[89] https://www.braverabbit.com/tools/smooth-weights-blender/documentation — Ingo Clemens: Smooth Weights for Blender — brush and symmetry map
[90] https://github.com/IngoClemens/blender/wiki — Ingo Clemens: tool guide — RBF Nodes and Rapid SDK
[91] https://video.blender.org/videos/watch/9b83a0d6-5a76-4e7d-8c9b-b00e0eac34ae — Blender Manual: Child Of Bone Constraint demonstration
[92] https://video.blender.org/videos/watch/9c41ef16-447e-42fe-87b7-bb24ab3b5802 — Blender: Parenting — Blender 2.80 Fundamentals
[93] https://video.blender.org/videos/watch/28799822-1788-4635-b95b-c17f58d49bb8 — Blender: Asset Linking | Scripting for Artists [12]

<a name="chapter-secondary-motion-direction"></a>

## Anime follow-through: weight without the jelly tremor

**By Noa3.** The anime panel in *Pressure & Release* is a **negative style reference for the tail**, even though it passed the contact tests. The small repeated shaking reads like literal gelatin. What to retain: local compression, support from the garment, a clear release and weight following the larger pose. What to change: concentrate the visible motion in a broad arc and let the contour become quiet. A physical pass is not an aesthetic sign-off. Do not silently re-render the old shot or make its damping values a default.

### Read the silhouette before tuning springs

Lock the camera, mute secondary motion and play the primary gesture. Mark when the support stops, then compare the free contour with a seam attached to the torso. Repeat with one broad return enabled. If the silhouette already settles at playback speed, leave the smaller controls muted. This is a proposed comparison on your own rig, not a measurement of someone else's animation.

### Build the motion in three passes

1. **Primary action:** block only the rib cage, support and contact driver. Mark entry, maximum load, first free frame and where the body itself becomes still. On a moving torso, place one tracking mark on a stable body landmark and one on the moving contour. Their *difference* is the secondary motion; a world-space trace mixes it with the whole gesture.
2. **Broad return:** begin with one low-frequency control across a coherent mass, a firmly supported attachment and less motion near the strap/anchor. Sculpt the pressed shape and one broad return with shape keys, or use a low-resolution cage. If using Blender Soft Body, goal weights control attachment to the desired positions and edge settings provide stiffness and damping; do not paste numbers from a custom solver into those controls.[374][375] Start with one readable follow-through and a clean settle. Add a smaller return only if it improves the pose at normal speed. A second oscillation is not an obligation.
3. **Local contact and final hold:** let the contact point indent locally while the wider region lags. Remove residual high-frequency animation *after* release; do not low-pass a baked surface through a moving collider. If the solver chatters only during contact, inspect collision thickness, coarse faces and substeps instead of increasing global damping until the whole performance goes dead. Recheck the [actual garment surface and any raised trim](figure-workflows.md#chapter-adult-figure-staging).

**Accept or reject it at the delivery camera:** compare rigid, broad-only and broad-plus-detail on the same stroke. Watch once at speed and without graphs: can you see weight transfer, and do you stop noticing the mechanism? Then inspect the torso-relative curve from the first free peak to rest. Count visible reversals above a stated screen-space noise floor and measure how long the silhouette keeps reversing; do not maximize overshoot as a score. Use a matte/clay pass and stable lighting to distinguish a shaking outline from sparkling highlights. In the final hold, a quiet drawing beats a technically active solver. A pleasing amount of overshoot in one framing is not a universal millimetre limit.

### Sources

[374] https://docs.blender.org/manual/en/4.5/physics/soft_body/settings/edges.html — Edges - Blender 4.5 LTS Manual
[375] https://docs.blender.org/manual/en/4.5/physics/soft_body/settings/goal.html — Goal - Blender 4.5 LTS Manual

<a name="chapter-cloth-cache-handoff"></a>

## A cloth file that still works on another machine

**Author: Noa3. Tested in Blender 4.5.9 LTS.** A `.blend` can open normally even when the intended simulated pose is missing. Test what the recipient will do: **open the delivery and jump straight to a late frame**. Playing forward from frame 1 first may quietly compute a replacement and hide a broken delivery.

### Decide what you are delivering

- **Editable setup:** include the starting geometry, pins, collisions, frame rate and solver settings. Tell the recipient to recompute; don't promise a specific cached performance.
- **Approved cloth motion:** include the actual bake. In the 4.5 point-cache workflow the default baked cache can be stored in the saved `.blend`; with **Disk Cache** enabled it is written next to the saved file under `blendcache_[filename]`. The separate **External** option uses an explicitly selected path; the cache name and index have to match. These are distinct workflows.[323]
- **Final images only:** deliver the approved image sequence. This preserves appearance, not editable fabric motion. Pack Resources is useful for eligible external assets; it is not a substitute for copying and testing a disk-cache directory.[324][323]

### Make a portable disk-cache delivery

1. Work in a copy with its intended final `.blend` filename. In **Physics Properties → Cloth → Cache**, set the shot's start and end, enable **Disk Cache** and bake. Save again. For this kind of bake, keep preview and render subdivision consistent on geometry feeding the solver. Changing the cloth mesh, its position or the cache range requires revisiting the bake; don't clear a working approved version in place.[19][323]
2. Archive the `.blend` **and its sibling cache folder** together. Record the Blender version, solver, frame range, pinned object/group and expected cache filenames. Keep the pair named consistently. Mark whether colliders, textures or linked libraries are required as separate resources. A successful ZIP integrity check proves readable bytes, not a usable pose.
3. Extract into a different directory. Make the authoring files unavailable. Start a fresh Blender process with scripts disabled. Seek directly to a late frame, back to an early one, then a middle one. Compare with known-good poses rather than a generic “Bake” indicator. Inspect the held seam as well as the free end. Try a second copy without the cache; the check should fail for the expected reason.
4. If the result changes, check the sibling folder name, frame coverage and bake version **before** altering pins, gravity or animation. A stale cache can exist and still belong to another edit. For delivery of a large shot, hash the approved cache members and store the versioned manifest alongside the archive. Do not generalize the point-cache directory naming to fluids, Geometry Nodes, or external Alembic/USD caches without testing their own formats.

### Worked example: the same native file, with and without its cache

In the original handoff test, the same saved cloth opened with and without its disk cache. The pose hung from its rail at frame 16 and projected nearly horizontally at frame 1. The native case study is not bundled; the procedure above applies to a cloth scene you bake yourself.

In Blender 4.5.9 the transferred disk bake reproduced the sequential reference at frames **16 → 4 → 12 → 8 → 1**, checking **all 77 vertices** each time (acceptance tolerance 0.1 mm). The free tip dropped 0.933 m and the chosen pin did not move. Removing just the sibling folder from a second copy of the **same baked `.blend`** gave a largest vertex error of **1.143 m** at the first seek, even though opening the scene succeeded. The earlier `technical.blend` could cold-seek without sidecars; it already contained frame data and was not evidence that *disk* caches travel inside a `.blend`.

Capture evaluated vertex positions from the approved run, then compare them with the relocated copy. A checker should not bake a replacement first. Use a missing-cache control to prove the check observes cached motion rather than successful file opening alone.

### Sources

[19] https://docs.blender.org/manual/en/4.5/physics/cloth/settings/cache.html — Cache - Blender 4.5 LTS Manual
[323] https://docs.blender.org/manual/en/4.5/physics/baking.html — Baking Physics Simulations - Blender 4.5 LTS Manual
[324] https://docs.blender.org/manual/en/4.5/files/blend/packed_data.html — Packed Data - Blender 4.5 LTS Manual

<a name="read-timing"></a>
## Give the viewer one thing to understand at a time

**Action:** Before animating, list the *reads*: what must be understood, in which order, with first and last frame. Each one needs time to be found, understood and to settle. Start a reaction after its cause, not on top of it. Make the action quick and its meaning slow: a short anticipation shows where to look, a hold lets it land. Lead the eye there first with a glance, a camera move or a light. Put the reads on timeline markers.

Render a viewport strip with one image every 3 frames at 24 fps. Go through it without the list and write per image: where does the eye go, what is understood by now?

**Pass:** Someone who has not seen the shot can retell the events in order after one viewing at full speed. No two important reads share frames. The last one holds before the cut.

**If it fails:** An event was missed → lengthen its read or delete another; do not squeeze both. Everything feels evenly busy → shorten the travel and lengthen the holds. The eye was elsewhere → fix the lead-in, not the acting.

**Studied example:** The last shot of the Claude Animation Base demo gives seven reads about 4 s: throw 0.15, flight 0.8, arrival 0.45, reaction 0.6, wave 0.45, answer 0.4, final hold 1.2. Its author reports that a first version of about 1.3 s could not be followed. Borrow the reasoning, not the numbers.

<a name="expression-switch"></a>
## Hide an expression switch inside a blink

**Action:** Use this for drawn faces: mouth or eye atlases, visibility swaps, or shape keys that look wrong halfway. At 24 fps close the eyes during the 2–3 frames before the switch, change *all* swapped parts on the closed frame and open over the next 3–4. The body carries the change: a small squash or lean just before, then about 10 frames into the new pose with slight overshoot. Fade blush or tint over about 7 frames. Key atlas indices, image offsets and visibility with *Constant* interpolation; keep lids and body on curves.

**Pass:** Step through it: no frame shows the old mouth with the new eyes or a half-blended face. At speed it reads as a change of mind, not as a cut. Eyes lead, the body follows, ornaments settle last.

**If it fails:** A flash of a wrong face → the parts switch on different frames, or an index is interpolated and runs through the pictures in between. It still snaps → the body does not take part; add the anticipation. It looks sleepy → shorten the closed time or let the brows move before the lids. For realistic blended faces use `chapter-expressions` instead.

Timing adapted from the emotion timeline of Claude Animation Base (MIT): 0.1 s closing, 0.14 s opening, 0.4 s settling, 0.3 s color. Adjust it to your character.

<a name="line-boil"></a>
## Let chosen lines boil in step with the drawings

**Action:** Boiling makes a line look redrawn at a steady rhythm. Decide which lines may do it. Keep sets, props and lettering on their own object or layer without the effect. On Grease Pencil add a *Noise* modifier, enable *Random* and raise *Position Factor* only until it shows at delivery size. If the drawings are keyed, set *Mode* to *Keyframes*: a line then changes only when its drawing does. For one held drawing or Line Art use *Steps* with *Step* 2.

For a mesh outline use Geometry Nodes: Scene Time frame → add 1 → divide by 2 → floor → W of a 4D Noise Texture → subtract 0.5 → small scale → offset of Set Position.

**Pass:** Step through eight frames. With keys on 1, 3, 5, 7 the lines change on 3, 5, 7 and hold in between; lines without the effect are identical throughout. At speed the line is alive and the drawing does not shake.

**If it fails:** It flickers on every frame → the rhythms are out of phase. In Blender 4.5 to 5.3 *Steps* changed on frames divisible by the step, so 2, 4, 6, exactly while a drawing keyed on 1, 3, 5 holds. Use Keyframes mode or move the pose keys to even frames. The whole figure drifts → the noise is not centered around zero. The face trembles → exclude eyes and mouth. Too nervous for a calm scene → hold three or four frames.

<a name="beat-map"></a>
## Put beats on markers without drift

**Action:** Measure the tempo and the time of the first downbeat in the *final* audio file. Compute every beat from the start instead of adding a rounded length:

```python
import bpy
scene, bpm, first, per_bar = bpy.context.scene, 128, 0.35, 4
fps = scene.render.fps / scene.render.fps_base
for n in range(64):
    name = f'{n // per_bar + 1}.{n % per_bar + 1}'
    scene.timeline_markers.new(name, frame=scene.frame_start + round((first + n * 60 / bpm) * fps))
```

The sound strip must start on the first scene frame. Put the contact or extreme pose on the marker and its anticipation before it. Cut on bar lines, accent on beats, and leave some beats empty. Set playback to *Sync to Audio*. If the music is made to order, pick a tempo with whole frames per beat: at 24 fps 120, 96, 90 or 80 BPM give 12, 15, 16 or 18.

**Pass:** In the encoded film the first, a middle and the last marked hit meet the sound.

**If it fails:** Good at first, early later → rounded lengths were added: 128 BPM at 30 fps is 14.06 frames per beat, and adding 14 is 2 frames early by beat 32. Constant offset → wrong first downbeat or strip start. Drifting back and forth → the recording has no fixed tempo; press M on each bar during playback. A tempo requested from a music generator is a wish, so measure the file.

<a name="planted-foot"></a>
## Keep a planted foot still, and give a walk its speed

**Action:** Before the first key, write per beat which foot, hand or seat carries the weight, from which frame to which, and which control carries the travel: the root or the body controls. Block the poses, then measure on a trusted local file:

`python3 scripts/workshop.py feet walk.glb`

It takes .blend, .fbx, .glb and .gltf (the last two are read at 24 frames per second), finds the foot bones by name (or name them: `feet take.blend foot.L foot.R`) and follows the soles over a level floor (`--floor 0.5`). A .blend is measured as the scene plays, other files clip by clip; `--clip Walk` picks one. Nothing is saved.

- **OK planted feet stay:** the travel fits the steps. Rolling from heel to toe counts as standing, and so does turning as long as one spot of the sole stays, or first the heel and then the ball. The ankle bone does not tell: in a test walk it moved 45 mm over a foot that never slid.
- **OK, walks in place:** a clip for a game. Move the figure at the printed speed. At any other speed play the clip at `speed / printed speed`.
- **CHECK slide, "it travels":** the figure is too fast or too slow for its steps. Change the travel to the printed speed, not the ankles.
- **CHECK slide, "no steady speed" or "a foot stays down":** the foot itself moves while it is down. Give its IK control the same world position on the first and last frame of the contact. In a cycle in place let it run back evenly: set the keys between landing and leaving to *Linear*. With default handles a step of 480 mm slid by 46 mm, with linear keys by 0.
- **CHECK floor:** the foot sinks in or never comes down. *No foot down* in some steps is right for a run and wrong for a walk.

**Pass:** No CHECK, or each reported frame was looked at from the side at floor height. Then play the clip in the engine at the printed speed with a line on the floor.

**If it fails:** Clean here, slides in the engine → compare the speed there, the play rate and the blend between two clips. Both feet leave the floor at the widest stride → lower the hips there; a straight leg does not reach. A foot scrapes while it swings forward → lift it with the knee. The knee pops as the leg straightens → lower the hips a little or bring the foot closer. A walk in place along a curve is reported as sliding, because only one straight speed is tried: measure it with its travel. Stairs, slopes, moving platforms and hands on a wall are not measured: compare that point with an Empty at the contact, frame by frame.

**Studied example:** In Kiaran Ritchie's recorded test (2026) a language model keyed a climb over three boxes in 21 minutes. The contacts mostly held, but it moved the root control instead of the IK controls and hung from the ledge by the fingertips. So name the contacts and the control that travels in the request.

<a name="ik-fk-switch"></a>
## Switch between IK and FK without a jump

**Action:** Use IK while a hand or foot is planted and FK while the limb swings freely. At the switch the other controls must already hold the same pose. Rigify has buttons for that in the sidebar. For your own two-bone IK with target and pole bones, work on a copy, set the first line and run it once per switch:

```python
import bpy
from mathutils import Matrix, Vector
RIG, LOWER, FRAME, TO = 'Rig', 'shin.L', 24, 'FK'    # the bone with the IK constraint; FRAME: first frame of the new mode
scene, rig = bpy.context.scene, bpy.data.objects[RIG]
bones = rig.pose.bones
lower = bones[LOWER]
ik = next((c for c in lower.constraints if c.type == 'IK'), None)
assert ik and ik.target == ik.pole_target == rig and ik.pole_subtarget and ik.chain_count == 2, 'Needs a two-bone IK with bones as target and pole'
upper, goal, pole = lower.parent, bones[ik.subtarget], bones[ik.pole_subtarget]
ends = {c: b for b in lower.children for c in b.constraints if getattr(c, 'subtarget', '') == goal.name}    # on the foot
chain, links = [upper, lower, *dict.fromkeys(ends.values())], [ik, *ends]
def key(which, frame):
    for b in which:
        turn = {'QUATERNION': 'quaternion', 'AXIS_ANGLE': 'axis_angle'}.get(b.rotation_mode, 'euler')
        b.keyframe_insert('location', frame=frame)
        b.keyframe_insert('rotation_' + turn, frame=frame)
def place(bone, matrix):
    bone.matrix = matrix
    bpy.context.view_layer.update()
def switch(value, frame):
    for c in links:
        c.influence = value
        c.keyframe_insert('influence', frame=frame)
scene.frame_set(FRAME - 1)
assert round(ik.influence) == (TO == 'FK'), 'The limb is in this mode already'
key([*chain, goal, pole], FRAME - 1)
switch(float(TO == 'FK'), FRAME - 1)
scene.frame_set(FRAME)
was = {b: b.matrix.copy() for b in chain}
hip, knee, foot = upper.head.copy(), lower.head.copy(), lower.tail.copy()
switch(float(TO == 'IK'), FRAME)
if TO == 'FK':
    for b in chain:
        place(b, was[b])
    key(chain, FRAME)
else:
    move = next((was[b] @ b.bone.matrix_local.inverted() for b in chain[2:]), Matrix.Translation(foot - goal.bone.head_local))
    place(goal, move @ goal.bone.matrix_local)
    along = (foot - hip).normalized()
    def bend(point):
        return (point - hip) - (point - hip).dot(along) * along
    assert bend(knee).length > .01 * (foot - hip).length, 'The limb is straight'
    far, turn = (pole.head - knee).length, Matrix.Identity(3)
    for _ in range(2):    # an unusual pole angle turns the knee; the second round turns the pole back
        spot = knee - bend(knee) + turn @ bend(knee).normalized() * far
        place(pole, Matrix.Translation(spot) @ pole.matrix.to_3x3().to_4x4())
        turn = bend(lower.head).rotation_difference(bend(knee)).to_matrix()
    key([goal, pole], FRAME)
scene.frame_set(FRAME)
off = max((b.matrix.translation - was[b].translation).length for b in chain)
print(f'{TO} from frame {FRAME}: joints moved {off:.5f}')
assert off < .002 * (upper.length + lower.length), 'The pose changed: another constraint drives this limb'
```

Earlier frames stay as they are. Tested with four bone rolls and pole angles on a turned, scaled rig: within 0.01 mm; without it the leg jumped 400 mm.

**Pass:** The printed distance is near 0. Joints, knee direction and foot stay from frame to frame over the switch.

**If it fails:** *The limb is straight* → its knee has no direction; switch a few frames earlier. *Another constraint* → a stretch, a limit or a second IK takes part; bake that limb. The pose drifts later → old keys of the controls that now lead; delete them.

<a name="rotation-flip"></a>
## Repair a limb that spins the long way round between two keys

**Action:** Both keys look right, but between them the limb whirls. One orientation can be written in several ways: a quaternion with all signs reversed, Euler angles 360° apart or with two axes turned by 180°. Scripts, retargeting and baking from matrices mix them. Work on a copy. The first run only lists such keys, in every action of this object, NLA strips included:

```python
import bpy
from mathutils import Euler
RIG, PART, WRITE = 'Rig', '', False    # PART of a bone name limits it; look at the list, then set True
rig = bpy.data.objects[RIG]
data = rig.animation_data
for action, slot in {(u.action, u.action_slot) for u in (data, *(s for t in data.nla_tracks for s in t.strips)) if u.action}:
    turns = {}    # an action can hold keys of other objects too
    for curve in (c for part in action.layers for strip in part.strips for bag in strip.channelbags if bag.slot == slot for c in bag.fcurves):
        if curve.data_path.endswith(('rotation_quaternion', 'rotation_euler')) and PART in curve.data_path:
            turns.setdefault(curve.data_path, {})[curve.array_index] = curve
    for path, curves in turns.items():
        four, bone = path.endswith('quaternion'), path.rpartition('.')[0]
        try:
            order = (rig.path_resolve(bone) if bone else rig).rotation_mode
        except ValueError:    # keys of a bone that is gone
            continue
        if four != (order == 'QUATERNION') or order == 'AXIS_ANGLE':    # left over from another mode
            continue
        curves = [curves.get(i) for i in range(4 if four else 3)]
        if None in curves or len({tuple(k.co.x for k in c.keyframe_points) for c in curves}) > 1:
            print('Left alone, its channels have different keys:', action.name, path)
            continue
        last, found = None, []
        for keys in zip(*(c.keyframe_points for c in curves)):
            now = new = [k.co.y for k in keys]
            if last and four and sum(a * b for a, b in zip(last, now)) < 0:
                new = [-v for v in now]
            elif last and not four:
                same = Euler(now, order).to_matrix().to_euler(order, Euler(last, order))
                if sum(abs(a - b) for a, b in zip(same, last)) < sum(abs(a - b) for a, b in zip(now, last)) - .5:
                    new = list(same)
            last = new
            if new != now:
                found.append(int(keys[0].co.x))
                for k, v in zip(keys, new) if WRITE else ():
                    k.co.y, k.handle_left_type, k.handle_right_type = v, 'AUTO_CLAMPED', 'AUTO_CLAMPED'
        for c in curves:
            c.update()
        if found:
            print('Repaired' if WRITE else 'Would repair', action.name, path, 'at', *found[:20])
```

A wheel meant to turn 360° between two Euler keys looks the same as a fault: leave it out with `PART`. Poses on the keys stay, handles of repaired keys become automatic. *Axis Angle* keys are not read. In the test the limb was up to 180° off between keys, afterwards 6°, the normal error at one key every 4 frames.

**Pass:** After writing, another run lists nothing. Play the frames between the keys; `strain` no longer reports an abrupt frame there.

**If it fails:** Nothing listed → quaternions always take the short way, so a turn beyond 180° needs a key halfway. *Left alone* → key all channels of the rotation in the same frames. Whirls at one tilt only → Euler angles lose an axis there; change the *Rotation Mode* order or use quaternions. One frame jumps in a baked clip → look for a switch (`ik-fk-switch`).
