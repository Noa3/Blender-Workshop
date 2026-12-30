# Anatomy, rigging and contact

Original workshop writing by Noa3. Earlier lab measurements describe the stated fixture, not the reader’s scene.

- People and clothing: [start here](#human-production) · [fit](#human-reference-fit) · [patterns](#garment-patterns) · [review](#character-review)
- Avatar from drawings: [head](#avatar-build) · [mouth turn](#avatar-turn) · [hair](#avatar-hair) · [acting](#avatar-acting)
- Measure and check: [read coordinates](#avatar-grid) · [drawn turn angle](#drawn-turn-angle) · [surface in motion](#pose-strain) · [resize a rig](#rig-resize) · [face capture](#face-capture)
- Bodies and helpers: [parametric body](#parametric-body) · [girth](#tape-girth) · [twist bones](#twist-bones) · [blink and expression](#blink-mix) · [two expressions that fold](#combination-key) · [expressions on a new mesh](#carry-expressions) · [skin under clothes](#cover-check)
- [Functional anatomy: build the adult figure from the support up](#chapter-human-anatomy)
- [Characters: build the person before the costume](#chapter-character-contact)
- [Adult figure studies: stage contact, then add the effects](#chapter-adult-figure-staging)
- [Figure studies: blocking, retargeting, condensation and light](#chapter-figure-source-map)

<a name="human-production"></a>
## Build a person for a shot, not a preset

**Action:** Record use, style, units, closest framing and one decisive pose. Without a reference, choose stature, build, stance and garment fit explicitly. Block a neutral body; approve front and side before face, hands and hair. Rig a bend before dressing. Work inside out; review the moving silhouette before pores. For a specific fault, retrieve only that step.

**Pass:** A clay turn and a dressed action identify the same person at delivery size. Keep a short handoff: locked measurements / last passing pose / largest remaining mismatch / next ID.

**If it fails:** Remove clothes and lighting tricks. Fix the first failing stage; do not change every downstream detail or assume a period, region or body preset.

<a name="human-proportions"></a>
## Block the body from measurements

**Action:** Set units and floor; mark sole, knee, hip pivot, waist, shoulder, chin and crown without shoes or hair. Record known lengths separately from estimated ratios. At each torso level use front width and profile depth around its own center to loft rings; bridge pelvis and rib cage with a flexible waist. Measure circumference along a closed section (`tape-girth`), not across a photo.

**Pass:** Recheck locked lengths in the same neutral pose. The side view retains chest, back and seat depth while both soles meet the floor.

**If it fails:** If a width fix flattens the profile, edit ring depth and center independently. Never force a fixed head count onto a measured body.

<a name="human-reference-fit"></a>
## Fit multiple views without sculpting the lens

**Action:** Use one body and one camera per image. Set floor, perspective, crop and stance before proportions; account for pose differences on the rig. Mask occlusion and loose cloth. Lock measured dimensions. Record signed projected errors (model minus reference in pixels) at visible landmarks per view. Compare mask intersection / union only on the valid region. Reserve an oblique view if available.

If only the side view is wrong, move points along the line of sight of the front camera: along Y for an orthographic front, toward or away from the camera for a perspective one. The front outline then stays. Look at the front again all the same: another part may now lie on top.

**Pass:** One change reduces the intended error without sacrificing another view or support. Report missing views as uncertain, not reconstructed fact.

**If it fails:** Uniform drift suggests camera alignment; a localized mismatch across views suggests shape. A projected gap is not a tape measurement.

<a name="human-anatomy"></a>
## Give joints room to bend

**Action:** Place rib cage and pelvic bowl on the spine curve. Connect the sternum to each shoulder through the clavicle; let the shoulder blade travel with overhead reach. Place elbow and knee pivots inside the masses. Run supporting loops across the compression side and along the outer stretch. Test a grasp, reach and squat on coarse weights.

**Pass:** Bony landmarks survive; tissue compresses on the inside and the outside keeps volume without a rubber hinge.

**If it fails:** Isolate bone motion, then weights, then topology. Add a pose corrective only for the residual deformation, and verify it fades at rest.

<a name="human-variation"></a>
## Separate identity from pose and wardrobe

**Action:** Keep a neutral Basis and stable vertex order. Separate length, breadth, soft tissue and local asymmetry from pose correctives. Try each shape key at zero, midpoint and maximum, then likely pairs. Reposition joints and contact targets for changed limb lengths; refit garments on the evaluated body. Save named presets, not destructive edits.

**Pass:** Reset restores the base. Two different builds keep foot contact, elbow placement and the intended garment ease in the same action.

**If it fails:** If combinations collapse, inspect additive overlap. Use a bounded combination corrective or separate rig variant; never assume body dimensions from demographic labels.

<a name="human-face-realism"></a>
## Fit a face in depth before adding expression

**Action:** Start with neutral skull, jaw hinge and dental arch. Fit brow, socket, cheekbone, nose base, lip projection, chin and ear root in front and profile. Turn through three-quarter under broad light. Add supported asymmetry only after aligning head rotation. Keep expression keys separate from identity; measure brow travel relative to the rigid skull.

**Pass:** Untextured planes retain likeness through the turn; returning from a smile restores neutral landmarks.

**If it fails:** If only one camera works, revisit focal length and depth before sculpting. If the brow rides the head, subtract rigid motion before judging expression.

<a name="human-eyes"></a>
## Fit lids around a moving globe

**Action:** Position globes and rotation centers from both views. Wrap a thick lid margin over each sphere with fixed corners. Drive upper and lower lid arcs separately; correct the midpoint, not just closure. Aim both eyes at a shared target; vary pupil aperture without scaling the globe, iris boundary or sclera. Let lighting create the corneal glint.

**Pass:** Check half and full blinks while looking up, sideways and down. No white slit at full closure, globe penetration, detached lashes or doubled highlight.

**If it fails:** Solo one eye without lashes or glare. Correct pivot and lid path first; then combine blink and gaze with a local corrective.

<a name="human-mouth"></a>
## Keep teeth seated while speaking

**Action:** Model curved dental arches, gums, tongue and a dark inner cavity. Bind the upper row to the skull, lower row to the jaw. Start rotation near the ear, add forward travel for wider opening if supported. Shape lip roll and corner compression separately from jaw travel. Keep tongue clearance behind the teeth.

**Pass:** In side view the lower teeth follow the jaw exactly once. Closed lips, an open vowel and an F sound do not expose a gap through the head.

**If it fails:** Disable lip keys, check parenting plus armature for double transforms, then restore one driver at a time.

<a name="human-skin"></a>
## Register skin detail across expressions

**Action:** Use one aligned UV set for pigment, roughness, fine normals and feature masks. Keep lighting out of base color; sample color as color, masks and normals as data. Vary oil response locally before adding scale-matched pores. Anchor freckles and makeup to skin. Blend expression wrinkles only in compressed regions; check scattering at actual scene scale.

**Pass:** A moving key light moves highlights, not freckles. A smile stretches detail with the cheek; neutral removes the compression signal. Check neck seams and distant shimmer.

**If it fails:** Disable scattering, detail normals and cosmetics in turn. Fix UV, tangent or color-space mismatch before changing skin tone.

<a name="human-hands-feet"></a>
## Make grasps and steps hold up close

**Action:** Block a cupped palm, staggered knuckle arc, opposing thumb and tapered digits. Seat curved nails partly inside the last segment; fold creases on the compression side. Shape a heel pad, raised medial arch and toe fan. Place the ball pivot under the forefoot, not at the toe tips. Test a cylinder grasp and heel lift.

**Pass:** Pads meet the prop before fingertips tunnel. Nails stay seated, the arch survives loading and toes roll off last.

**If it fails:** Inspect side silhouettes and bone centers without polish. Correct segment length and pivot before adding crease keys.

<a name="hair-guides"></a>
## Build a groom from rooted guides

**Action:** Mark hairline, temples, crown and intentional part openings on a scalp cap. Attach curve roots to the deforming scalp. Comb a few guide families from roots through mid-length to tapered tips. Block volume from front and side before interpolation; add curl around each guide with varied phase. Keep density, width and clump radius separate.

**Pass:** Turn the head under rim light. Roots follow, part lines stay open and the back has depth without an inflated shell.

**If it fails:** Hide children and flyaways. Repair guide direction and missed scalp patches locally; increasing density cannot fix floating roots.

<a name="hair-cards"></a>
## Convert locks to readable cards

**Action:** Trace curved strips along approved clumps. Align root-to-tip UVs with a padded strand atlas. Narrow the mesh to the opaque footprint; use a second angled strip only where the first disappears edge-on. Keep direction masks linear and follow the target shader axes. Test alpha cutoff, backfaces and mip levels on bright and dark backgrounds.

**Pass:** The silhouette survives a turn at the intended distance. Roots stay covered, tips taper and the lower LOD keeps the part.

**If it fails:** Inspect alpha alone. Fix padding or cutoff for halos, strip angle for gaps, then remove redundant overlap before adding cards.

<a name="hair-headwear"></a>
## Fit hats without damaging the base groom

**Action:** Duplicate the groom state or use a reversible compression control. Mark the inner brim and the visible exit line. Flatten covered lengths along the skull, preserving attached roots; deflect escaping locks around the rim. Mask only fully hidden strands and fit motion colliders to the worn state.

**Pass:** Nod and turn, then remove the hat. No protruding crown, missing sideburns or changed bare hairstyle.

**If it fails:** If hair snaps at the rim, widen the blend band. Rebuild secondary motion from the hat pose rather than deleting the base guides.

<a name="garment-patterns"></a>
## Draft panels with deliberate ease

**Action:** Choose close stretch, fitted woven or loose drape. Measure the dressed layer beneath. At each section: finished girth = body girth + chosen ease. Example: 96 cm chest + 8 cm ease gives 104 cm, or 26 cm per symmetric quarter before seam allowances. Split front and back to match depth; mark grain, darts, openings and notches on flat panels. Preserve an unmodified pattern.

**Pass:** Walk the stitch lines between notches, excluding allowances. The opening permits dressing or has a closure. Verify reach on a coarse mock-up.

**If it fails:** For drag lines toward the armhole, check sleeve pitch and missing ease before relaxing the solver. Negative ease requires a tested stretch direction.

<a name="garment-seams"></a>
## Join fabric while preserving the cut in UV space

**Action:** Label paired stitch lines by endpoints and intermediate notches. Reverse one traversal if needed; compare arc length per span. Distribute intentional gathers locally. For a continuous mesh, match sample counts and weld corresponding vertices only; keep separate UVs per face corner. For Cloth sewing, connect separate edges with loose sewing edges first, not an accidental weld.

**Pass:** Bend the joined mesh at several weights. Shared endpoints stay closed, both UV islands retain their direction and hems remain open. Inspect the whole seam, not just its ends.

**If it fails:** A twist suggests reversed pairing. A gap after deformation suggests duplicate vertices or mismatched weights. Do not merge the entire garment by distance.

<a name="garment-drape"></a>
## Choose stretch or gravity before tuning folds

**Action:** Use skinned fit and correctives for snug stretch; preserve excess length and simulate free spans for loose cloth. Check applied scale and even mesh density. Start with a horizontal grid pinned on one edge; advance sequentially. On the garment enable body collision, leave initial clearance, pin supports only and settle before motion. Add render thickness after Cloth.

**Pass:** Pinned points follow support; unpinned fabric falls. Tension lines lead to anchors, compression bunches at contacts and the resting hem stops drifting.

**If it fails:** Check pins and gravity first. Isolate self-contact from body collision. Tune bending on the swatch, not by increasing stretch everywhere. Rebuild the cache after each physical change.

<a name="garment-layers"></a>
## Fit the stack in wear order

**Action:** Declare layer order per region, including tuck boundaries. Fit the base, settle the shirt, then fit the jacket against the evaluated inner surface. For a one-way solve, freeze or bake the inner motion as a collider. Budget collision gaps and final visible thickness separately. Keep coverage masks reversible per outfit. A ray through a frill can cross cloth, air and cloth: add up the pieces between entry and exit, not first to last. Check the finished stack with `layers` (`cover-check`).

**Pass:** Reach, sit, swap the shirt and switch back. Neck, cuff and waistband stay ordered; removing the jacket reveals intact fabric. Loading the same outfit in another order gives the same result.

**If it fails:** Solo each adjacent pair. Correct the first crossing and refit all layers above it; never permanently erase hidden body geometry.

<a name="garment-materials"></a>
## Calibrate fabric against a measured swatch

**Action:** Compare a lit and backlit sample. Count visible repeats across a known distance: 25 ribs across 5 cm means 2 mm pitch. Set UVs in the flat cut, align grain by panel and preserve stretch in motion. Separate yarn color, roughness, fiber sheen and small relief. Use actual openings or a tested opacity path for mesh fabric, not a glossy dark color.

**Pass:** A cuff and torso share plausible yarn scale; knit columns stretch with the elbow, not the camera. Compare front, grazing and distant views.

**If it fails:** If weave swims, check rest UVs. If it sparkles, reduce high-frequency normal contrast or filter detail before raising texture resolution.

<a name="garment-details"></a>
## Build hems, fasteners and stitching at the right scale

**Action:** Use a folded edge profile where the silhouette shows a return; keep it out of the simulation cage. Space stitches by distance along the seam, not vertex count. Use curves for close shots and bake small relief for distance. Place buttons on the supporting placket, align holes opposite and leave real overlap. Pair zipper tracks before adding teeth.

**Frill:** duplicate the hem edge and convert it to a curve. Model one fold along X, as wide as the hem length divided by the number of folds. Give it *Array* with *Merge* first, then *Curve* on the hem. The other way round it left the hem in our test. The sewn edge keeps the length of the hem, only the free edge swings.

**Pass:** Inspect an open cuff and a bent elbow. No paper edge, floating stitches or hardware stretching with the knit.

**If it fails:** If trim drifts, attach to the evaluated seam, then inspect modifier order. If folds double in thickness, remove redundant shells.

<a name="garment-footwear"></a>
## Fit shoes around a loaded foot

**Action:** Build a last around the weighted foot with toe room and sock allowance. Trace heel seat, ball line and rocker profile; separate outsole, upper and tongue. Raise the heel by changing the foot pose and support plane, not stretching the shin. Weight the toe box around the ball for flexible soles; keep rigid soles coherent.

**Pass:** During stance, heel and intended tread touch the floor. At toe-off, the upper creases without revealing toes or folding a hard heel.

**If it fails:** Check sole thickness and ankle offset before adjusting the whole root. For rigid boots constrain the motion to the boot, not the reverse.

<a name="garment-accessories"></a>
## Keep rigid accessories rigid

**Action:** Choose a bone for rigid following or a stable triangle on the deformed surface for local contact. Store triangle indices, barycentric weights and offset; rebuild orientation from a consistent edge and normal. In Blender a three-vertex parent can supply a local frame. Seat glasses at bridge and ears. Deform straps separately from the rigid buckle.

**Pass:** Nod, bend and swap outfits. Frames do not shear, bridge contact persists and hidden straps leave no orphaned hardware.

**If it fails:** Check for double parenting, flipped or collapsed triangles and topology edits. Rebind invalid anchors; do not reuse vertex indices across remeshing.

<a name="garment-motion-check"></a>
## Find the first crossing in motion

**Action:** Run rest → reach → stride → sit on a real seat proxy → stand → rest. Compare body against inner cloth, neighboring layers against each other and outer fabric against props. Inspect crotch, knees, elbows, cuffs and hem from back and side. Record the first failing frame, layer pair and direction. Check intervening samples on fast motion where the solver supports them.

**Pass:** Replay from rest and inspect the final thick mesh. No pop, penetration, hovering seat or stretched texture at contact and release.

**If it fails:** If already wrong at rest, fix cut and clearance. If wrong only in motion, check collider timing and increase simulation steps before adding a corrective.

<a name="garment-cache"></a>
## Invalidate only the cloth states that changed

**Action:** Record mesh order, cut and scale, rest shape, pins, body and lower-layer revisions, collision settings, physics, action, frame range and frame rate. Distinguish fitted rest geometry from a motion bake. Keep the last accepted cache; use a new version for changed inputs. A shader tint alone need not invalidate physics unless it drives geometry.

**Pass:** A cold sequential replay matches the approved contact frames. A changed hem or body requires a fresh fit and dependent outer solves; changing only color leaves positions unchanged.

**If it fails:** If scrubbing shows stale geometry, verify cache path, object, take and frame range. Recompute from the first changed dependency, not just the visible frame.

<a name="historical-clothing"></a>
## Derive dress from context, not a universal costume

**Action:** Specify place, date range, wearer, occupation, season and activity. Compare dated local depictions with surviving cuts or textile records. Separate observed silhouette and closures from inferred hidden layers. Record plausible fiber, loom width, grain, repairs, footwear and tool access. Draft underlayers first. For fictional work label invented substitutions.

**Pass:** The wearer can perform the task; the back and underside are plausible. Each conspicuous choice has evidence or an explicit reconstruction note.

**If it fails:** If sources conflict, keep alternatives separate. Do not import a later national costume, modern zipper or a single region by default.

<a name="human-retarget"></a>
## Retarget the action, not raw bone angles

**Action:** Align neutral poses, axes, units and frame rates. Map semantic chains and rest offsets. Transfer local rotation deltas in target rest axes, not raw Euler channels. Scale root travel to stride, choose one root-motion owner and mark support intervals. Use IK to plant feet and hands; adjust pelvis reach and pole vectors before baking. `feet` measures what still slides (`planted-foot`).

**Pass:** Compare the same contacts on two builds. The planted point stays fixed in world space, knees track and a seated pelvis meets the prop. Replay the baked clip without source constraints.

**If it fails:** Check root travel twice applied, then rest offsets and limb length. Do not freeze the ankle across a toe roll.

<a name="human-speech"></a>
## Time speech independently of emotion

**Action:** Record audio start, duration and output frame rate. Map timestamps with start frame + seconds × effective fps. Bind named visemes explicitly; flag missing targets. Block M/B/P closure, F/V lip-to-teeth contact and vowel openings. Blend transitions through adjacent sounds, keep jaw ownership singular and layer emotion separately.

**Pass:** Play with sound at speed, then inspect closure, widest vowel and silence in profile. Final timing matches audio; reset returns to neutral with no held vowel.

**If it fails:** A constant offset suggests start time; increasing drift suggests time base. Mute emotion and jaw tracks separately before reshaping lips.

<a name="character-game-export"></a>
## Preserve the dressed character in the receiver

**Action:** List supported bones, influence count, morphs, cloth, hair, materials and clip names for the target. Export a copy. Normalize weights, preserve bind transforms and convert unsupported controls to supported animation. Use cards or meshes for unsupported strands and skinned cloth or supported caches for drape. Do not assume a GLB plays a Blender simulation.

**Pass:** Import in a clean target scene. Check scale, axes, rest pose, blink, hair alpha, wardrobe, planted step and sit at gameplay distance. Record losses and actual runtime cost.

**If it fails:** Compare the first divergent stage: evaluated Blender mesh, reimport, receiver. If cloth freezes, inspect what was exported before retuning physics.

<a name="character-package"></a>
## Reopen an editable outfit outside the authoring scene

**Action:** Separate editable patterns, body and rig compatibility, materials, attachments and optional variants from the baked delivery copy. Record units, IDs, dependencies, rights and preview pose. Use relative paths or pack allowed resources only. Do not include private photos, restricted models or unrelated caches.

**Pass:** Open a relocated copy without the source directory, load a fresh compatible wearer, change one color and remove then reapply the outfit. Verify masks, layer order, attachments and action playback.

**If it fails:** Identify missing maps or incompatible topology explicitly. Restore stable references or rebind; a thumbnail is not a reusable outfit.

<a name="character-review"></a>
## Judge the weakest view of the assembled outfit

**Action:** List three defining traits, e.g. cropped length, rib spacing and rolled cuff depth. Lock pose, camera, exposure and crop; compare equal-size full figures, then the least convincing detail. Check empty space at armpits, hem and ankle, follow overlaps, count repeats and compare light response under a second light. For text briefs use stated criteria, not invented photographic accuracy.

**Pass:** Keep before and after for the largest mismatch. Recheck the opposite angle and adjacent frames at delivery size. State what was measured, rendered, visually inspected or not tested.

**If it fails:** Correct silhouette before seams, fabric before wear. If improvement only holds under one light or angle, reject that fix; stop when criteria pass or report the unresolved gap.

<a name="chapter-human-anatomy"></a>

## Functional anatomy: build the adult figure from the support up

**Author: Noa3 · Blender 4.5.9 LTS.** The practical directions below are workshop proposals, not a tested scene or a prescription for how an individual must move. Start with three marks in your reference: where the body bears weight, where a bone is close enough to the surface to track, and where soft tissue changes shape. A trouser crease can help with the last mark; it is a poor substitute for the first two.

### Measure the person, not the drawing convention

Here is one *bounded* reference population. ANSUR II measured US Army personnel (active duty, Reserve and National Guard) in October 2010–April 2012; the public working databases are stratified subsets, not a random sample of civilians. [429] The table below is an independent calculation on those public files, not a transcription of the report's tables. Keep records where `Age >= 18`: 1,985 women and 4,081 men, ages 18–58 in each group. Within each file, sort the measured millimetre field, take inclusive linearly interpolated percentiles, convert to centimetres and round to one decimal. Use `stature`, not `Heightin`. [429]

| Measurement in cm | Women: P5 / median / P95 | Men: P5 / median / P95 |
|---|---:|---:|
| Standing stature [429] | 152.5 / 162.6 / 174.0 | 164.8 / 175.5 / 187.0 |
| Sitting height [429] | 80.3 / 85.7 / 91.2 | 86.0 / 91.8 / 97.7 |
| Horizontal arm span [429] | 152.9 / 165.7 / 180.3 | 168.0 / 181.2 / 195.7 |
| Seated overhead fingertip reach [429] | 120.7 / 130.9 / 141.3 | 131.6 / 142.6 / 154.0 |

A 170 cm figure lies inside **both** middle-90% stature intervals. Among the 24 men in the adult file measured at exactly 170.0 cm tall, sitting height ran from 82.5 to 95.2 cm. Those are observed extremes in a small subgroup, not design limits. [429] Even at a given stature the other rows are not lookup values: a median arm span and median sitting height need not belong to the same person. A percentile is a rank within a specified group, not a proportion of a body. Neither sex presets nor an all-95th-percentile character follow from these numbers. Age also belongs on the sheet: this sample has no one over 58. Comparing different age groups in a single survey cannot tell you how one person's skeleton or posture will change over time. For an older character, collect age- and task-matched reference rather than bending the back of a median soldier. [429]

**Reproduce the measurements on the character.** Make a separate measurement pose, without shoes, hair volume or the scene's expressive slouch. Record distances and pose together; a fingertip coordinate without a shoulder pose is not a reach specification.

- **Stature:** floor to crown (vertex), not sole-object origin to hair tips. Orient the head using the handbook's horizontal line from right tragion at the ear to right orbitale at the lower orbital rim; do not level the nose. [430]
- **Sitting height:** level seat surface to vertex with the figure sitting erect. Do not include the seat height. Stature minus sitting height is a useful *vertical difference*, not femur length. Compare seated eye line separately when matching a car or desk. [430]
- **Span:** tip to tip of the middle fingers, arms extended horizontally against the wall, palms facing out. This includes shoulder breadth and both hands. Do not force it to equal height. [430]
- **Overhead reach:** in the seated protocol measure vertically from the seat to the right middle fingertip with the arm overhead; do not cheat the distance by leaning the torso. A reachable *grip* is another problem: pose the hand around the actual rail and check the thumb, not just the longest fingertip. [430]

**Two casting tests.** Give two figures the same standing crown height. For the first, transfer more of that height into the legs; for the second, into the seated trunk. Put them on the same bench: the seat-to-crown distances should now differ even if their standing silhouettes framed alike. Next keep the first figure's skeleton unchanged but change its abdominal and thigh padding. Sit it again. Solve the contact and hand clearance anew rather than spreading the hip sockets to correct a surface collision. These are deliberately invented contrasts, not reconstructions of survey participants.

### From a surface mark to a working joint

Mark the same points in front, profile and rear three-quarter views. Place small temporary empties at the surface landmarks and a differently named set at estimated internal pivots. Rotate one segment a little: **which mark should move with it?** If the elbow point stays on the upper arm when the forearm bends, a beautifully shaded elbow still fails this test.

**Axial skeleton.** The mobile column has seven cervical, twelve thoracic and five lumbar vertebrae above the sacrum and coccyx. In profile the neck and lower back curve in the opposite direction to the thoracic and sacral regions. [431] Block a pelvis with a sacral back plane, a rib cage with a sternum plane and a head with a jaw plane. Connect the three; do not begin with a smooth tube. Draw a line across the front points of the iliac crests (ASIS), and locate the ischial tuberosities underneath, where a seated pelvis meets its support. [432] For a hip hinge, turn the pelvic block over the thighs and carry the rib cage with it. For a curl toward the belt, change the rib-to-pelvis angle and distribute the bend up the intervening chain. Compare the distance from sternum to belt in the two profiles. If both actions make the same notch at the navel, change the allocation of rotation before sculpting a fold.

**Shoulder.** Trace sternum → clavicle → acromion. The acromion belongs to the scapula and makes the bony shoulder tip; the upper-arm ball sits in the scapula's glenoid, not in that tip or the outer deltoid contour. [433][434] Put the upper-arm pivot inside the cap. Give the girdle its own control: test reaching forward, drawing the elbow back, and reaching up. Forward reach should allow scapular protraction, not just arm rotation. [435] Upward rotation of the scapula and elevation of the humerus are coupled, but not by a universal gear ratio: a study of 13 healthy subjects found that the relative contributions changed across increments of scapular-plane elevation. Its whole-arc result is not a setting to enter on every rig. [436] Track the back edge of the shoulder blade and the shoulder tip while scrubbing. Let the blade turn and travel around the rib cage, then aim the humerus relative to that moving socket. Contrast an overhead shelf reach with a forward wall press at shoulder level: copying the same shrug into both brings the neck into the action for the wrong reason.

**Elbow, forearm, hand.** The elbow hinge involves the humerus and ulna; the projecting olecranon is part of the ulna. [434][437] Put the hinge through the elbow, not on its rear tip. In forearm pronation the distal radius crosses the ulna; in supination the bones return to a parallel arrangement. The direction the palm faces in world space also depends on the shoulder pose. [435] Bend the elbow, keep the upper arm still and turn a key in a lock. Track the thumb side from wrist toward elbow: spread the twist through the forearm rather than wringing a single ring of wrist vertices. Then test the same key-turn with an extended elbow. A twist solution that works only because the elbow is bent is not ready for the shot.

Opposition brings thumb tip toward fingertip at the thumb's base joint, not by bending the thumb tip alone. [435] Give the thumb a base inside the palm. For a mug, build the finger arcs around the handle and leave a credible thumb counter-contact. For a flat palm on glass, uncurl the digits separately and check pads against the plane. The same hand should read without a glove seam serving as the knuckle line.

**Hip and knee.** The femoral head meets the acetabulum inside the hip; the palpable greater trochanter is a lateral projection, not that ball's centre. [434][438] In a leg-lift test the lateral marker should travel with the thigh, while the anterior crest markers travel with the pelvis. Check from above as well as from the front. The knee is a modified hinge: the femoral condyles roll and glide on the tibia, and the patella lies in the quadriceps tendon anterior to them. [434][434] Approximate the bend axis between the condyles, behind the patella. In a deep squat keep the anterior knee readable as the shin and thigh approach. If the thigh seems to lengthen or the knee opens like a hinged box, inspect the axis and length first. Add a local tracking helper or corrective for the anterior contour only if the two long segments already track.

**Ankle and foot.** At the ankle the talus meets the distal tibia and fibula; use the malleoli as external guides to a pivot *between* them. Dorsiflexion brings the top of the foot toward the shin; plantar flexion points it away. Inversion and eversion involve joints within the hindfoot rather than simple rotation at the talocrural hinge. [434][435] Build separate controls for ankle pitch, heel lift around the forefoot and toe bend at the metatarsal heads. Trace heel, first and fifth metatarsal heads and the inside arch. The foot has medial and lateral longitudinal arches as well as a transverse arch. [439] Do not carve an identical inside arch on the outer edge or force the entire sole to touch a plane. For a boot, test the outsole against the ground and the ankle within the boot: a planted shoe can still conceal a detached leg.

**Face close-up.** The zygomatic arch runs from the cheek toward the area above the ear canal; jaw opening combines hinge and glide at the temporomandibular joint. [440][434] Use cheek arch, orbital rims, chin and jaw angles to establish the hard planes before sculpting expression. Seat lids around the globes and test closure. Open the mouth once barely and once widely; inspect the chin path and lower teeth against the skull from profile. If the lower incisors sweep an enormous arc while the cheek caves in, revisit the jaw pivot and its forward travel before painting a dark mouth corner.

### Muscle is an action; skin is a surface

A concentric action shortens a muscle under load; during an eccentric action it lengthens under tension; an isometric action can produce tension without changing joint angle. A biceps curl and its controlled lowering demonstrate why moving down is not the same as switching the flexors off. [441] Compare three takes with the same mug: lift, arrest halfway, lower slowly. Key the hand path first; give the elbow flexor mass a different effort in the hold than in an unloaded arm hanging at that angle. A bend angle can drive a crease; it cannot by itself tell you the weight of the mug.

Quadriceps extend the knee and the hamstring group flexes it; the posterior lower-leg compartment contributes plantar flexion. [442][442] Compare rising from a chair to lowering into it: in the controlled descent the knee can flex under load while the extensors brake it. Do not inflate the back of the thigh just because the knee is flexed. Compare that shape with a free heel drawn toward the seat against resistance. For a close calf, distinguish the mass above from the narrowing down toward the heel instead of scaling the entire shin to signal effort.

Deep fascia surrounds musculoskeletal structures; connective-tissue sheaths also organize muscle itself. They are not a second outline to emboss around every belly. [443][444] The hypodermis contains cushioning adipose and loose connective tissue; subcutaneous fat commonly collects around hips, buttocks, thighs and abdomen. The palms and soles have specialized thick skin. [445][446][445] Model the *specific distribution*, not a global surface offset. Compare an exposed bony elbow with a padded seat contact on the same figure. Trace which landmarks remain legible in both; soften transitions over the padded regions rather than erasing the underlying joint. Include thickness in profile as well as breadth in front view.

**Contact study:** put a forearm on a hard table, then on a soft cushion. On the table, flatten just the bearing patch, ease adjacent tissue out of its way and preserve the distant silhouette. On the cushion share the displacement between arm and prop and show the trough relaxing after release. Inspect a slice perpendicular to the support: a black contact shadow is not proof the surfaces meet. Do not trigger this deformation from elbow flexion alone; a bent arm held in air should not acquire a flat underside. Use an animator-controlled contact value when the load or support is not encoded in the skeleton.

### Bind the mesh so the diagnosis stays readable

1. **Fit rest geometry and axes.** On a copy, place pelvis, thigh, shin, foot, upper arm and forearm bones; add separate controls for scapula, limb twist and foot roll only where they solve a visible action. Use local axes consistently on the two sides and keep control bones nondeforming. Before painting, rotate each deform bone in isolation. An unexpected plane of movement is not a skinning defect.
2. **Place rows where the surface changes direction.** At the elbow, route one band across the bend and reserve rows on either side; leave room on the inner arm for the rows to gather. At the shoulder, run edges out of chest and back into the upper arm rather than circling the armhole with a dense, isolated cuff. Put topology junctions away from the armpit's deepest fold. Test the low-resolution cage first; subdivision can hide an edge without fixing the path its vertices take.
3. **Paint by ownership, then blend.** With Armature modifier vertex groups, bone names identify the mesh groups they affect. Preserve Volume changes how rotation is blended; it does not infer where a shoulder blade belongs. [447][447] Assign the olecranon area primarily to forearm, protect the chest from arm twist, and taper influences across the hinge instead of smoothing the whole limb. Inspect one group at a time, normalize the intended deform groups, and test for wrong-side or unweighted islands. Compare Preserve Volume on/off at the *same* twisted pose before adding geometry.
4. **Correct the residual, not the whole pose.** Suppose the hinge tracks but a flexed elbow loses its tip. Add a Basis and a relative key named `ElbowFlex.L`; relative shapes are defined against the Basis or another specified key. [18] Keep topology and vertex order unchanged. With the armature still evaluating, edit the active key's small local patch with the deformed edit cage visible where supported. Restore the missing tip and ease the inside fold; do not copy the already-posed whole arm into a pre-armature shape key or it will bend twice. If cage editing is ambiguous, make a small rest-space edit first and observe its direction in the pose. Return to neutral and set the key to zero. Preview manually at zero, halfway and full bend before attaching a driver to the intended local bend axis. If it fires while twisting a straight forearm, filter the rotation channel; if it fixes only one extreme and pops in transition, soften the response or make an intermediate target.

### Walk and support: stage the transfer, not two foot poses

Stance and swing are phases of one limb. In an ordinary heel-first walk the loaded foot progresses through heel, ankle and forefoot rockers: first the foot lowers, then the body advances over it, then the heel lifts for departure. A walking cycle includes double support as weight passes between feet. [439][448] For a shot, mark where each heel and forefoot actually bears weight on the world floor. At first contact pin the relevant heel patch, not the entire foot bone. In midstance let the shin advance over the lower foot. At departure keep the bearing forefoot patch steady while allowing the heel to travel. Release that final patch before swinging the leg. Do not set an unvarying percentage of frames from a textbook: use the actor's pace and the surface in the shot.

**Contrast a cautious step with a brisk one.** In the cautious take, give the incoming foot time to accept weight before the other leaves. In the brisk take, let the trunk continue forward across the exchange. Review frame by frame from the side with ground markers; then watch at speed without them. If the body stalls every time the feet overlap, move the pelvis through the handoff instead of fixing it to the midpoint. If a planted foot slides, check root motion and foot target parenting before adding a compensating ankle key.

**Contrast standing with sitting.** A still figure holding a rail may use feet and hand as supports; a seated figure may use seat and thighs as well as feet. Identify which support would change the pose if removed. For a chair rise, play pelvis and trunk forward while the seat still bears weight, release the seat, then finish the rise over the feet. If the seat unloads while the feet are still reaching for the floor, change the starting foot placement or seat height, not the facial expression.

**Shot acceptance.** Scrub entry, maximum load and release in a plain clay view, from the final camera and one view across its sightline. At each stage ask: does the support patch meet its surface; does the *right bone* carry the observed landmark; does the silhouette retain the person's proportions; and does the fold disappear when its cause is gone? Fix in that order: contact and pose → pivot and segment lengths → weights and topology → residual corrective → shading. Keep the smallest before/after crop that shows what the fix changed.

### Sources

[18] https://docs.blender.org/manual/en/4.5/animation/shape_keys/introduction.html — Introduction - Blender 4.5 LTS Manual
[429] https://mreed.umtri.umich.edu/mreed/downloads/anthro/ANSUR2Distribution.zip — 2012 Anthropometric Survey of U.S. Army Personnel: Methods and Summary Statistics; ANSUR II public working databases (University of Michigan distribution)
[430] https://mreed.umtri.umich.edu/Anthro/ANSUR%20II%20Measurement%20Definitions.pdf — Measurer’s Handbook: US Army and Marine Corps Anthropometric Surveys, 2010–2011
[431] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/the-vertebral-column — The Vertebral Column – Anatomy & Physiology
[432] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/the-pelvic-girdle-and-pelvis — The Pelvic Girdle and Pelvis – Anatomy & Physiology
[433] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/the-pectoral-girdle — The Pectoral Girdle – Anatomy & Physiology
[434] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/anatomy-of-selected-synovial-joints — Anatomy of Selected Synovial Joints – Anatomy & Physiology
[435] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/types-of-body-movements — Types of Body Movements – Anatomy & Physiology
[436] https://pmc.ncbi.nlm.nih.gov/articles/PMC3377910 — Assessment of scapulohumeral rhythm for scapular plane shoulder elevation using a modified digital inclinometer
[437] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/bones-of-the-upper-limb — Bones of the Upper Limb – Anatomy & Physiology
[438] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/bones-of-the-lower-limb — Bones of the Lower Limb – Anatomy & Physiology
[439] https://www.ncbi.nlm.nih.gov/books/NBK587361 — Anatomy, Bony Pelvis and Lower Limb: Arches of the Foot
[440] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/the-skull — The Skull – Anatomy & Physiology
[441] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/nervous-system-control-of-muscle-tension — Nervous System Control of Muscle Tension – Anatomy & Physiology
[442] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/appendicular-muscles-of-the-pelvic-girdle-and-lower-limbs — Appendicular Muscles of the Pelvic Girdle and Lower Limbs – Anatomy & Physiology
[443] https://my.clevelandclinic.org/health/body/23251-fascia — Fascia Tissue Function
[444] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/skeletal-muscle — Skeletal Muscle – Anatomy & Physiology
[445] https://pressbooks-dev.oer.hawaii.edu/anatomyandphysiology/chapter/layers-of-the-skin — Layers of the Skin – Anatomy & Physiology
[446] https://my.clevelandclinic.org/health/body/23968-subcutaneous-fat — Subcutaneous Fat: What You Need to Know About the Fat Beneath Your Skin
[447] https://docs.blender.org/manual/en/4.5/modeling/modifiers/deform/armature.html — Armature Modifier - Blender 4.5 LTS Manual
[448] https://www.ncbi.nlm.nih.gov/books/NBK557684 — Forensic Gait Analysis

<a name="joint-contact"></a>

## A bent joint loses volume or contact

**Action:** In clay, compare rest, a half bend and the intended loaded bend in two views. Mark the pivot and planted contact in world space. Pose the joint without garment or detail, inspect neighboring bone weights and compare the same bend with/without Preserve Volume when appropriate. Keep corrective shape and skin weights separate.

**Pass:** The outer bend stays rounded, the inside fold has room, and the supported point remains where it was planted. If the pivot moves, fix skeleton or root motion before weight painting. If only clothing intersects, inspect neutral spacing and add a corrective only where the contact requires it. Check the real camera between keys, not just the rest pose. See [body/contact workflow](#chapter-character-contact).

<a name="chapter-character-contact"></a>

## Characters: build the person before the costume

**Author: Noa3.** Start with the shot. A commuter waiting on a platform has to convince us that they have weight, even when their face occupies only a few pixels. Choose a specific action: waiting while watching the tram, for instance. Get a front, side and three-quarter reference for that action (your own photos or licensed references); match the eye level and approximate focal length. Keep the unlit silhouette alongside the reference. Bigger skin textures cannot fix a backward knee.

### From reference to a body that can bend

For two interacting adult figures, open [the fingertip-contact and atelier study](figure-workflows.md#chapter-adult-figure-staging). It checks both participants, the particular two digits and the frames between poses. A foot standing still by itself does not establish the partner's contact.

1. **Block the support and gesture.** Mark the floor, supporting heel and ball, ankles, kneecaps, hip sockets, pelvic tilt, base of the neck and head angle. Draw the line of action through the rib cage and pelvis. For an ordinary still stance, can you tell which foot carries more weight? For a moving pose judge the momentum into and out of the pose instead of requiring the center of mass always to be over one foot.
2. **Sculpt large masses from two directions.** Lay in rib cage and pelvis separately with space for the waist. Check the side profile of glute, thigh, patella, calf and Achilles. The hinge is not at the visible front of the patella. Place the widest portions of thigh and calf from reference rather than tapering each bone symmetrically. Shape the shoe last over a blocked-in foot; its outsole, not its object origin, meets the floor. Mirror the neutral form if useful, not the weight-bearing pose. Review a neutral clay turntable before folds, hair or accessories.
3. **Decide where the mesh must deform.** Draw loops around eyelids and mouth according to closure; put spare rows both above and below the knee and elbow. Place poles away from the primary fold. Retopologize one bend first, not the entire body at once. Test an open hand, a fist, a bent knee and a seated hip. If the inside knee pinches to a point and the outside collapses, inspect edge spacing and weights before subdividing. Keep a neutral source mesh and the same vertex order for corrective shapes.[18]
4. **Fit clothes to the posed volume.** Establish waistband, crotch depth, shoulder seams, elbows and hem against the underlying body. Pull fabric tight at tension points; compress it on the inside of a bend. Check the gap between the thighs, a coat crossing a shin, a sole penetrating a platform, and a hand apparently cut off by a cuff. Review in silhouette, side view and final camera. Don't use a coat or camera crop to excuse an unverified pair of legs.
5. **Only build face and groom detail that survives the shot.** Seat eyeballs in the sockets; wrap lids around the globes and check full closure without globe penetration. Test a blink, lip seal and a voiced-to-closed-mouth transition. Look for eye direction in both eyes before adding corneal highlights. Establish asymmetric hair masses in silhouette before adding guide clumps and flyaways. Test skin under a large neutral light and a raking light; painted highlights or excessive subsurface scatter turn when the light should. Specific pore scale, skin color and facial proportions need subject reference, not a fixed material preset.

Blender Studio describes animator feedback on anatomy and appeal **during** construction of its Rain character, and a sequence from exploratory sculpt and facial poses to mesh, shading and lighting. Rain is a stylized production example, not a scanned human or a photorealism benchmark.[314]

### Bind, diagnose, correct

- Put deform bones at the intended joint centers in rest pose and mirror bone roll deliberately. Keep IK targets, poles and other controls out of deform groups. For a simple planted leg, use a two-link IK chain ending at the ankle; give the knee a small initial bend or an explicit pole. Test a squat in front **and** profile: a flat or reversed chain can choose the wrong side. Separate foot roll for heel lift from ankle translation.
- Make gross assignments first; inspect individual deform groups around thigh, shin, pelvis and opposite leg. Pose the joint to see what each group pulls. Normalize **deforming** influences, check for unweighted vertices and wrong-side contamination; protect intentional locked groups. Blender's Normalize All respects locked groups and its subset setting matters.[313] A sum of one means a complete assignment, not the right assignment. A boot weighted entirely to the opposite ankle can pass a numerical sum check.
- Bend through rest, intermediate and deep flexion; compare the kneecap from the front, calf volume from the side, and inner-leg clearance from below. If weights alone cannot preserve a specific crease or bulge, sculpt a corrective against the posed error and drive it by the intended local bend. Check the half-pose and zero pose as well as the target. Shape keys are a native tool for facial targets and local refinement; they are not a substitute for locating the joint correctly.[18]
- For animation: block contact, load, pass, release. Plot heel and ball paths in world space. Hold the planted contact, not an entire rigid foot through its roll. Remove root/foot double motion before polishing hands and head. Check real-time playback, slow playback and the side view. Return to [clip timing and retargeting](motion.md#chapter-animation-workflow) for mismatch at clip boundaries.

### Tested exercise: make a foot fail on purpose

In the original lower-body cutaway, compare the rest and bent poses as the pelvis bridge lowers. On your own posed figure, track a landmark on each sole relative to the floor rather than reading only the controller location.

Readback on the reopened file: 25 frames; pelvis lowered 0.145 m; worst shin-to-ankle gap under 0.06 mm; sole drift under 0.001 mm. Muting left IK opened a gap of about 0.153 m. Separate mesh bands and simplified shoes isolate the mechanism; these figures do **not** measure anatomical accuracy or convincing performance. Rebuild in a fresh directory with the study script (historical tool, not included) using `build`, then `check` in another process. The two camera proofs and `support-check.json` sit beside the native file.

**Stop rule for a person in a finished image:** check a crop at delivery resolution, not just the overall composition. Can another reader point out the pelvis, supporting knee and bearing foot? Does a seated figure load the seat rather than hover over it? If not, return to the pose or framing. Do not mark the character approved on the strength of a rig test.

**Lumen Quay, a worked correction.** Trace the clock dial to its brass pin and green mast in the README preview. For a seated figure, follow each thigh around its own knee to its boot, then inspect the weight-bearing contact between the seat and the figure in a side view of your own model.

### Sources

[18] https://docs.blender.org/manual/en/4.5/animation/shape_keys/introduction.html — Introduction - Blender 4.5 LTS Manual
[313] https://docs.blender.org/manual/en/4.5/sculpt_paint/weight_paint/editing.html — Editing Weight Paint · Blender Manual 4.5
[314] https://studio.blender.org/blog/introducing-rain — Introducing: Rain – Blog — Blender Studio

<a name="chapter-adult-figure-staging"></a>

## Adult figure studies: stage contact, then add the effects

**By Noa3.** Use this route for a life drawing or classical nude, a draped figure, dancers, an embrace, or an intimate scene between fictional adults. Nudity is a costume decision, not a pose or a genre. Establish what the people are doing and how the audience should read it. A scene can be tender, tense or matter-of-fact without changing the mesh.

### From a brief to a readable shot

1. **Write one sentence with a visible verb.** “Two adult dancers test their distance by touching index fingertips, then lower their hands” is actionable. Decide the exact contact surface, who initiates and who responds. Decide separately whether the deliverable is a still or a timed shot, how much anatomy is shown and which view matters. Ask only if the answer changes the work. Use fictional adults or age-confirmed, consenting adult references. With a real performer, agree separately on recording, likeness, intended pose, use and sharing. A model license is not a person's release. Do not upload private reference or motion capture to a service by default; keep it out of public handoffs and previews.
2. **Build the set to the people.** Put the support surfaces at measured heights; fix the camera and put down the heel, ball, seat or other load points before dressing the room. Block the rib cage and pelvis as distinct masses. In a standing pair, stagger the feet and soften the knees to suit the reach. In an embrace, decide which arm passes in front, where a palm meets a shoulder, and what the pelvis and rib cage do in response. Check the camera silhouette, a reverse view and one view along the contact normal. Darkness or depth of field must not be the only thing keeping limbs apart.
3. **Give each contact a time and an owner.** Block apart → first touch → hold or slide → release. In a handclasp only one rig should own a shared target; do not parent the hands to one another. An IK target can keep a wrist steady, but bone origin, wrist, fingertip and garment surface are different places.[26] Put an elbow pole on the intended side, avoid a dead-straight chain, then inspect the *deformed surfaces*. In a kiss or cheek contact, stage the head tilt, nose clearance and chin/shoulder overlap before adding expression. If bodies float apart in profile, repair spacing or the contact shape; changing the lens only hides it.
4. **Fix deformation locally.** Check shoulder volume under a raised arm, the inner elbow at half-bend, the waist beside the pelvis, and the back of a flexed knee. First inspect the actual deform groups and their neighbors; normalization alone cannot fix a wrong assignment.[313] For a pressure mark, add a local corrective shape keyed only over the loaded interval; test both released and half-loaded states.[18] For drapery, keep the animated body, a simple collision proxy, and the visible cloth separate. For a driven patch, bind Surface Deform in a matching rest state; changing target topology calls for a new bind.[348] Verify the seam and an unpinned point, not just the attractive side of the mesh. None of these mechanisms automatically gives realistic flesh or a complete costume.
5. **Evaluate the scene in layers.** First clay and contact at the final camera size. Next face, gaze, skin and fabric under a broad neutral light and a moving rim. Skin color should not carry a fixed specular highlight; verify where a highlight travels before adding pores. Last, enable wetness, fog, hair and loose elements one at a time. Watch a normal-speed preview and step consecutive frames near contact. Look at the feet and fingertips again with every effect on. Save the baseline so a later artist can isolate a bad pass.

### Worked example: Between Beats

**Historical case study, not a download.** Recreate the contact test with two simple figures in your own scene; the native files and base meshes are not supplied.

In the original Blender 4.5 study, two fictional adult casts touched index fingers. Frame 18 was the held contact, with separate contact and reverse cameras. The terracotta and celadon surfaces were deliberately stylized; the exercise tests geometry and timing, not skin realism.

| Question | Try it on a copy | What the Blender 4.5.9 readback established |
|---|---|---|
| Do the intended fingertips meet? | At 18, switch from `01 | Atelier` to `03 | Contact detail`. Move `Celadon | Rig` **+0.12 m in world X**. | On frames 14–22 the closest sampled vertex-to-opposite-surface distance between the two distal index regions was about **0.30 mm**, with no intersecting faces in the selected reaching hands on any of the 36 whole frames. Moving the partner opened the fingertip gap to **120.3 mm**. This is near-contact, not pressure simulation. |
| Do the feet stay on the floor? | Look for four separate soles, then follow each ankle back to its own knee. | Four sole regions were checked independently against the nominal tile-top plane; their vertex positions did not drift across the shot. This measures placement, not body weight or ground reaction force. |
| Can two correct key poses conceal a bad in-between? | Watch the arm during the **approach**, not just on the hold. When generating quaternion keys, choose the sign nearest the preceding rotation **before** inserting each key. Recheck the skinned finger path afterward. | An earlier build passed the held-contact test while a fingertip-region center jumped **458 mm in one frame**. After sign continuity was fixed, its worst step across either hand was **34.3 mm**. Changing the charm's damping would have treated the symptom. |
| Is the pendant attached, rigid or lagging? | Scrub 14–22. Watch the gold mount and teal drop separately. On a copy, unlink the `Charm | Swing` action and set its Y rotation to zero. | The mount was stationary through the hold, but the drop continued to move. Its largest sideways offset was **22.1 mm** (frame 15), versus zero with angular motion removed. The chain length stayed fixed. The motion is a **baked, single-plane damped pendulum** driven from the wrist path; re-time the wrist and it needs rebaking or rekeying. No live soft-body or cloth solver is hidden here. |
| Is the floor wet or is the light simply brighter? | In `Basalt | damp polish`, change only the **Wetness** Value from 1 to 0. Compare `Floor-Damp.png` with `Floor-Dry.png` near the foreground grout and feet. | Two matched Cycles renders use the same camera, light, exposure, frame and seed. The damp state locally sharpens reflections by changing roughness, not by darkening the base color. There are no simulated raindrops in this scene. |

The native file contains both editable rigs, geometry, keyframes, cameras, floor mask and lights; it requires no add-on or external image. Both figures use the same **CC0 MakeHuman body mesh**.[344]

The skeleton and skin weights also come from MakeHuman.[345][346] The builder selects the body faces, discards helpers, normalizes incoming deform weights and fits the figures to two scales. These are not two people sculpted from scratch.

The original exercise used separately licensed source data.[350] Workshop staging, motion and teaching by Noa3.

The independent check reopened the original scene with embedded scripts disabled, evaluated all 36 frames and left both deliberate breakages unsaved. Repeat that method on your own disposable copy.

### Test a pressure-and-release shot

For the reference clips, timing observations and a no-jitter review procedure, use [anime follow-through: weight without the jelly tremor](motion.md#chapter-secondary-motion-direction).

**Stylized follow-through:** “jelly” or *Wackelpudding* means that the mass gives and follows through, not that the surface should tremble like literal gelatin. The anime side of *Pressure & Release* had too much small, repeated shake. Keep it as a technical comparison, **not an approved aesthetic preset**. Start with a single broad follow-through, at most a restrained secondary return if it reads better, then a quiet hold. Do not add procedural noise or a wiggling vertex layer as a substitute for weight. Count reversals after the support stops; first watch the silhouette at playback speed, then check a tracked seam relative to the torso. If the outline is still but the highlight crawls, inspect shader/denoiser flicker before changing the spring. These are art-direction starting points, not universal counts, times or tissue constants.

Use the same probe path, scale, supports and camera on both sides of a naturalistic/stylized comparison. Change the return dynamics, not the depth of the stylized probe. A cel shader is a separate choice. Describe a bonded clothing shell as bonded; it cannot demonstrate fabric slipping over skin.

Do not accept a soft-body poke because the collision **nodes** clear the sphere or the total volume looks stable. Check signed local cell volumes as well. After baking, reopen the file and find the closest point on the **rendered garment triangles and raised binding** on every delivered frame. A sphere can cut through the space between perfectly nonpenetrating nodes. In that case project intermediate patch samples, converge the last contact pass, then repeat the mesh-surface test without loosening its tolerances. As a negative control, disable the shell animation on a disposable copy while keeping the same stroke: the checker should detect the rigid-shell intersection.

For a displacement graph, cast a ray along the fixed actuator axis and subtract its rest reading. Track a material point separately: that point can slide sideways out of the loaded region, so its motion and the indentation beneath the probe need not match. Compare the first *free* outward peak, the final residual and a no-input control. Distinguish a custom bake from a native Soft Body modifier, and a plausibly damped artistic response from measured human tissue.

### Transfer it to a more complex scene

- **Two adults in a narrow doorway, one helping the other up:** mark the last frame loaded on the seat and the first loaded on the foot. Choose the hand that transmits weight. Check the supporting forearm and shoulder from behind, then have someone identify who is supporting whom from the clay preview. This is a proposed next shot, not a verified lift.
- **Cloth and soft secondary motion:** keep a rigid control copy. Drive one attachment first (the working cuff is an example); compare amplitude, phase, clearance and settling. For soft tissue use a small local cage or a corrective driven by a pose, with the surrounding area anchored. For a skirt or towel use a simplified body collider; confirm that its pins follow the performer at the shot's frame rate. Do not confuse a delayed rotation, a deforming surface, and a colliding simulation. For a worked delivery test see [the relocated cloth bake](motion.md#chapter-cloth-cache-handoff).
- **Wet skin, glass or floor:** put the wet boundary where water arrives or drains. Check a roughness-only mask beneath a fixed reflected card first; add raised beads or streaks only if the camera can resolve them. Keep moving droplets separate from the resting film and from splashes. A real example of curve-based condensation and its limits is in the [source map](figure-workflows.md#chapter-figure-source-map).[351] The [rain and wear lab](materials.md#chapter-wear-and-finishing) measures particle fall; it is not a shot of rain colliding with a person.
- **Atmosphere:** render a clean silhouette, then put a bounded volume only where the backlight crosses the room. Check the beam with light on/medium off and vice versa. A Mist pass may separate the silhouettes in post, but it does not prove that light scattered between them. Use the [measured beam controls](lighting.md#chapter-light-field-study) instead of increasing fog until the bodies disappear.[349]

**Approval limit:** this is a short study of fixed stances, near-contact and secondary motion. The casts share a base morphology, the faces do not perform, and the rigid fingertips do not compress. The numeric checks cover selected surfaces on whole frames, not complete-body collision, subframe motion blur, dermatological realism, or a film-quality full performance. For close-up human skin, draped moving bodies or sustained acting, provide a separate reference-matched shot and inspect it at its actual delivery size.

### Sources

[18] https://docs.blender.org/manual/en/4.5/animation/shape_keys/introduction.html — Introduction - Blender 4.5 LTS Manual
[26] https://docs.blender.org/manual/en/4.5/animation/constraints/tracking/ik_solver.html — Inverse Kinematics Constraint - Blender 4.5 LTS Manual
[313] https://docs.blender.org/manual/en/4.5/sculpt_paint/weight_paint/editing.html — Editing Weight Paint · Blender Manual 4.5
[344] https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs/base.obj — MakeHuman CC0 data · 3dobjs/base.obj
[345] https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/rigs/default.mhskel — MakeHuman CC0 data · rigs/default.mhskel
[346] https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/rigs/default_weights.mhw — MakeHuman CC0 data · rigs/default_weights.mhw
[348] https://docs.blender.org/manual/en/4.5/modeling/modifiers/deform/surface_deform.html — Surface Deform Modifier - Blender 4.5 LTS Manual
[349] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/volume_scatter.html — Volume Scatter - Blender 4.5 LTS Manual
[350] https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md — MakeHuman · asset license, separate from program code
[351] https://www.youtube.com/watch?v=TLOXzVKV_4M — condensation with geometry nodes

<a name="chapter-figure-source-map"></a>

## Figure studies: blocking, retargeting, condensation and light

Use each source for what can actually be checked. A sampled pose shows a contact; it does not disclose a rig or solver. The exercises below use workshop assets.

### Four independent sources

- **Blocking.** SamBam Studios' landing study shows an extended pose at 105 s, a labeled blocking pass on the platform at 220 s, then a denser keyframe editor at 340 s. These are sampled frames, not joint coordinates.[94] **Transfer:** mark approach, first touch and separation before interpolating. Check every intervening frame, not just the contact pose.
- **Retargeting.** CGDive's creator chapters distinguish import (7:57), a rest-pose issue (9:06) and its correction (10:09); the visual samples distinguish the capture tool from the skeleton in Blender.[352] **Transfer:** compare source and target at rest, then one loaded pose with a planted heel. Do not smooth a whole clip to repair a single bad bind. No capture service was used for the workshop figures.
- **Condensation.** Default Cube's narration instances streak curves on the point distribution and discusses the profile swept along a curve. The sampled views at 145, 305 and 470 s progress from a node graph to branching surface marks. They do not establish a particular numeric setting.[351] **Transfer:** on a glass test plate, view the outline from the side to distinguish raised drops from a flat roughness mask. The floor exercise only tests the latter kind of surface response; it does not reproduce the tutorial.
- **Light in air.** Samples at 66, 138 and 212 s in Olav3D Tutorials' Eevee lesson show a visible spotlight cone in a dark car scene; the property values are not legible.[347] Blender's Volume Scatter belongs on the **Volume** input, not Surface.[349] **Transfer actually exercised elsewhere in this workshop:** compare [light + medium, light alone, and medium alone](lighting.md#chapter-light-field-study) from the side in Cycles. That is not an Eevee version-equivalence test.

Start the independent [adult figure and contact study](figure-workflows.md#chapter-adult-figure-staging) for the native scene, animation and failure checks. The original workshop images, staging, actions and tests are credited to **Noa3**; third-party tutorials keep their original credits.

### Sources

[94] https://www.youtube.com/watch?v=oB_M_RGNqFY — SamBam Studios: How to make a Landing Animation - Blender Animation Tutorial
[347] https://www.youtube.com/watch?v=OwCh7SeXP8o — Blender Tutorial: Quick Volumetric Lighting for Beginners in EEVEE
[349] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/volume_scatter.html — Volume Scatter - Blender 4.5 LTS Manual
[351] https://www.youtube.com/watch?v=TLOXzVKV_4M — condensation with geometry nodes
[352] https://www.youtube.com/watch?v=qLfrrtJNWP8 — Plask.ai: AI mocap from Video (+ Blender workflow)

<a name="avatar-production"></a>
## Take a VTuber from drawings to a reviewable performance

**Action:** Save a first full figure and a 3–5 second playable clip before spending the budget on polish. Use one build owner. Work through these checkpoints in order, even if the brief lists every feature at once. At each step keep a known-good copy and write `revision | change | check | evidence | open`.

1. Open every source and crop (`avatar-sources`). Label view, priority, allowed traits and uncertainty. Mark asymmetric features as anatomical side → scene axis → image side; check front and rear. Use `avatar-fit` twice: whole figure in the drawn pose, then head. Block body, head, hair mass and outer costume together. Do not fit finished accessories to a changing body.
2. Check the base under camera motion (`avatar-orbit`). Hide hair and ink. Inspect clay front, profile, both three-quarters and from below. Restore the real eyes, brows and hair. Check likeness again at stream size. Block a blink and a vowel now. A good bald head can still read as the wrong character.
3. Pin the base, rest transforms and comparison pose (`avatar-revision`). After an edit refit clothes before hair and jewelry. Render the assembly with secondary motion off, then on. For a solo review, hold out an angle and compare anonymized A/B frames; mark this self-review, not independent approval.
4. Reopen the saved scene and play the encoded turn, blink, smile and stop (`avatar-review`). Reimport the actual export, then repeat in the destination. Keep data checks, visual results, synthetic replay, device tracking and capture as separate results.

**Pass:** A reviewer can reproduce the full shot and the first failing frame from the same revision. A still, key count or generated script is not a motion test.

**If it fails:** Stop at the first broken dependency. After two attempts without improvement, isolate camera, silhouette, deformation or material with one control instead of adding detail. Reserve time to deliver the last working files and name the missing checks.

<a name="avatar-fit"></a>
## Measure a drawing and a render in the same frame

**Action:** Use native image pixels, origin top left, not the zoomed review sheet. Choose one known span per view: projected pupil centers in a level, forward-looking head; eye line to floor on the same vertical for the body. Compare like poses and projections. Record which surface draws each edge. Hair can bound visible skin without bounding the cheek. A cuff is not a wrist joint. Do not treat an inferred dimension as measured anatomy.

Save this synthetic example as `fit.json` and run `python3 scripts/workshop.py fit fit.json` (add `--json` for positions). Replace the coordinates with your own readings. For an assumed span, label the assumption in `source`. Use a separate file for each registration.

```json
{"source":"front drawing, assumed eye span", "candidate":"take 3 front", "span_mm":60,
 "reference_px":[[20,40],[70,40]], "render_px":[[30,60],[130,60]],
 "checks":[{"feature":"chin tip", "owner":"skin", "ref_px":[45,110], "got_px":[80,200], "tolerance_mm":2},
           {"feature":"right fringe in image", "owner":"hair", "ref_px":[80,50], "got_px":[160,80], "tolerance_mm":3}]}
```

To see it, add `--overlay fit.png --images front.png render.png` (needs Blender): the lines of the drawing lie in red over the render, moved and scaled by the two anchors only. Clay shows it best. Never shift single strands of the drawing until they match.

**Pass:** One uniform scale per image, origin at anchor midpoint, no stretching. Use independent checkpoints on both sides. Here the chin matches, the fringe is 6 mm too far right. Exit 1: outside tolerance or unresolved below one native pixel. Exit 2: invalid input, e.g. reversed or tilted anchors. Exit 0: entered points within tolerance, not proof of likeness. The tool does not read the images or model uncertainty in the anchors.

**If it fails:** Check units, image orientation, crop and surface ownership before sculpting. On an eye 40 px wide, one pixel already tilts the line between its corners by 1.4°. For angled art use a matched camera instead of warping the drawing. Inspect the silhouette overlay and a withheld oblique view: a perfect frontal fit can hide a flat mask.

<a name="avatar-eye"></a>
## Fit the iris and lid to a shallow anime eye

**Action:** Measure the visible width, maximum gap, location of that gap, corner tilt and exposed iris independently. Draw a section through the socket. For a spherical surface of radius R at lateral offset x the depth loss is `R - sqrt(R² - x²)`. If the lid bulges, compare a larger radius at a recessed center while keeping the target opening. Size the iris from the opening, not a fixed fraction of R. A cropped asymmetric helper's bounding box does not locate the pupil; use the actual gaze center.

For projected iris travel d along one axis, start at `asin(d/R)` radians from neutral. Recompute eye-bone angles, lid follow, animation and export limits together. If the rotating white exposes a corner or pierces the temple, use a stationary white under a moving curved iris and separate highlights. A flat iris in front of a white that is no sphere around the eye bone sinks in when rotated: slide it with four keys (left, right, up, down) instead. Check that the receiver preserves these weights. Keep the rim behind both lids. Build the blink along the surface, not a chord through the eye; add an intermediate correction if necessary.

**Pass:** Inspect both eyes at 0/25/50/75/100% closure, then one wink, wide, smile plus blink, and blink at gaze limits. Render front, oblique, low and high. Use a flat contrasting eye material to find leaks. No eye pixels through a closed lid, no double lash, no uncovered corner or cheek bump. Inspect the moving frames between poses.

**If it fails:** Hide highlights, lashes and outlines separately. If clay fails, fix the lid path or eye envelope. If only the dressed face fails, check follower weights, material order and outline masks before moving the socket.

<a name="avatar-keys"></a>
## Audit facial motion, not the number of names

**Action:** On a trusted local copy, run `python3 scripts/workshop.py keys take.blend Face --arkit`. Replace `Face` with the exact visible mesh object. For a different convention or a split rig use `--key jawOpen --key mouthClose` instead of `--arkit` on each owning mesh. Add `--json` for maximum local displacement per weight. Requires Blender with NumPy. No save. Automatic script execution is disabled; this is not a sandbox for untrusted scenes.

The probe detaches this shape-key datablock's animation and drivers in a disposable process. It zeros relative keys, samples evaluated vertices in the current view layer at 0, ¼, ½, ¾ and 1 per key, then checks neutral again. Use stable vertex order and a fixed pose. Exit 1 flags missing, muted, clamped, changing-count or non-moving channels (threshold 1e-7 Blender units). Exit 2 means the probe could not complete. The 52-name profile is not a requirement for all rigs; bone-driven or corrective-only controls need separate tests.

**Pass:** Also inspect a sheet with the original drivers active. Check anatomical sides, which regions moved and which stayed fixed. Exercise smile × jaw, squint × brow and blink × gaze at partial as well as full weights on each face variant. Compare teeth and tongue to the lips. Test a phrase over an emotion; neither layer should double the jaw motion. Two keys that only fold together need a third one (`combination-key`). Keys lost after a new topology: `carry-expressions`. In a script set the value yourself: `shape_key_add` started keys at 0 in Blender 4.5, but at 1 in 5.2 and 5.3.

**If it fails:** Check masks and key basis before repainting. Compare the zeroed result with the pinned base. Never overwrite a changed body with an old Basis. Identical displacements can still be mislabeled; a moving vertex proves neither meaning nor tracking.

<a name="avatar-tailoring"></a>
## Fit a costume in the presentation pose

**Action:** Compare bare and clothed silhouettes in the same pose and projection. Sample both edges at shoulder, elbow, cuff, waist, hip, knee and hem. Record widths, centers and gaps separately. Compare a sleeve to the arm surface, not to the joint center. If bare anatomy is already wider than the costume target, revisit pose or base before thinning cloth.

Fit inner layers first. Inspect the evaluated outer garment before anchoring jewelry or draping hair. Test rest, relaxed, arms up, bent elbow, stride and seated poses. Temporarily color skin and lining differently; inspect underarms, collar, inner thighs and wrist at delivery size. Repeat with the intended export body mask. Keep the uncut body in the editable file.

**Pass:** The long shot matches the intended stance, negative spaces and hem. In close-up each layer terminates cleanly, buttons and chains stay seated and no unexpected skin flashes through folds. Repeat after changing the rest pose or weights.

**If it fails:** Compare neutral first. A neutral failure points to construction or a stale base. A pose-only failure suggests weights, thickness or a missing corrective. A vertex-only clearance test can miss crossing faces; `layers` finds them (`cover-check`). Examine rendered edges and intermediate frames. Do not hide a wrong silhouette by deleting skin.

<a name="avatar-springs"></a>
## Keep long hair separate from a coat in motion

**Action:** Turn springs off. Mark the outer width at shoulders, upper arms, elbows and tips on both sides, plus the depth in profile. For straight hair, vary the broad bend, depth and taper of groups, not just individual tips. Match the negative spaces. Check the front curtain against cheek, lash, ear and collar with actual clothing. If the shoulders and tips line up but the middle misses, alter the path, not the gloss.

Play the same turn → stop → reverse with springs off, on, then in the receiver. Compare root, middle and tip positions and the rendered width after settling. For VRM 1.0, inspect the final tail node, collider group links and evaluation space. Draw joint hit radii and the actual spheres/capsules at rest and at peak turn. Neck protection attached only to a turning head can move away from the neck.

**Pass:** Roots stay seated, tips settle without collapsing into a narrow strip, no clipping at cheeks or sleeves on slow or quick turns, nods or a raised arm. Check both joint distances and the skinned sheet between joints. Record worst frame, depth and area affected; repeat after reset at two frame rates.

**If it fails:** Wrong with springs off → guide or weights. Only after settling → compare gravity against rest direction. Joints clear but mesh crosses → check lock width, interpolation and collider coverage. Only in player → compare transforms, step size and exported groups before retuning stiffness.

<a name="avatar-cut-in-pose"></a>
## Cut clothes in the drawn pose, then send them to rest

**Action:** Pose the rig like the approved drawing and build each garment there. Compare at the drawing's scale, then weight the garment against the *posed* body. With its transforms applied and *Preserve Volume* off, move every vertex to the rest pose through the inverse of its own blend:

```python
import bpy, numpy as np
ob = bpy.context.object
rig = next(m.object for m in ob.modifiers if m.type == 'ARMATURE')
blend = {g.index: np.array(rig.pose.bones[g.name].matrix @ rig.data.bones[g.name].matrix_local.inverted())
         for g in ob.vertex_groups if g.name in rig.pose.bones}
for v in ob.data.vertices:
    parts = [(g.weight, blend[g.group]) for g in v.groups if g.group in blend]
    m = sum(w * b for w, b in parts) / sum(w for w, _ in parts)
    v.co = np.linalg.solve(m, [*v.co, 1])[:3]
```

Sew before this step. The first row of a sleeve or coat tail copies the weights of the bodice at that very spot of the open edge, interpolated between the two edge vertices. Hold this row while smoothing the rest of the panel.

**Pass:** Shown in the drawn pose, the skinned garment equals the cut; a synthetic two-bone sleeve came back within 0.001 mm. Now raise the arms by 45°, lean and turn, and measure the widest distance along each sewn edge instead of looking for holes.

**If it fails:** A hole opens at the armpit → the sleeve edge was smoothed on its own and follows the arm. On one coat sewing cut the widest gap from 14.1 to 1.5 mm. The gap is equal in every pose → print its position before changing the limit; ours was the back vent, open by design. Vertices fly away → the blend is almost singular: the pose is too far from rest or the weights mix opposite bones.

<a name="avatar-spring-rest"></a>
## Make the drawn shape the resting shape of the springs

**Action:** Hold the presentation pose, run the springs for three seconds and list the rotation of every joint. Nothing moved, so nothing should turn. A flared coat tail or a lock over the shoulder was drawn with gravity already in it; the solver must not pull it down a second time. For a VRM joint at angle θ from vertical, choose a droop δ and cap its gravity:

`gravity ≤ stiffness · tan δ / (sin θ − tan δ · cos θ)`

Vertical joints keep their full value. Next cut each hit radius to the clearance the drawing leaves, shrink colliders that already contain a joint, and let a coat meet hips and legs only.

Of long hair, only the piece above the collar follows the head. Blend it across the nape into a chain whose parent is the *neck*, which takes the smaller share of every turn.

**Pass:** The rule gave exactly 0.5° in a one-joint simulation at θ = 5–80°. On a full figure the largest resting rotation fell from 43° to 0.7° and a folded coat tail opened. Then play turn, bow, recovery and stop: hair stays on the back in the bow and settles without hanging in the air.

**If it fails:** A tail is folded in the first frame → resting drift, not motion; more drag only hides it. Hair floats as if under water → its whole length hangs on the head. A lock jumps at the start → it begins inside a collider. Right here, wrong in the receiver → compare gravity, hit radius and collider groups per joint.

<a name="avatar-hair-sheet"></a>
## Lay locks on one sheet and keep the scalp below it

**Action:** For combed, mostly straight hair draw five to eight guide curves per side from parting to tip and join them to one smooth surface. Cut each lock as a strip *of that surface*: its cross-section comes from the neighboring guides, plus a lens-shaped thickness. Keep strips flat on the head and let the relief grow in the fall. Two to four neighbors lean together and leave as one point; vary width and length. The scalp is skin tight, ends under the center line of the first lock and rises to a low ridge below the parting.

Render every lock in its own color and the scalp gray, from front, side, top and back. Then set the head beside the drawing at one scale and compare four numbers: dip of the crown at the parting, hairline above the eyes, inner edge of the hair at eye level and where the framing lock ends on the jaw. Give that lock its own two guides; it cannot come from the sheet.

**Pass:** The four numbers fit; layer and seam counts cannot see them. Ours were all green with a 14 mm notch where the drawing dips 5, a hairline 11 mm too high and no framing lock. No gray at hairline, parting or ear. The crown has a smooth outline. The same view in final colors still reads as hair, not as a cap.

**If it fails:** A smooth helmet that breaks into strips at the temple → the scalp lies above the locks. A bright slit along the parting → combed roots stand off the skull, ours by 12–25 mm. Bare skin above the ear → find where the ear leaves the skull with rays from the side; our guess was 15 mm too high. A beaded parting → roots too narrow or too thick. Corners on the crown → more rings on the head, fewer in the straight fall.

<a name="avatar-layer-check"></a>
## Count layers that come through and prove the count works

**Action:** Rank the layers, for example skin < shirt < vest < coat. Cast parallel rays from eight directions at the evaluated meshes. An inner layer counts as coming through when it is hit first and an outer one follows within 6 mm. Repeat in the drawn pose and, once the springs have settled, looking aside, nodding, leaning and with raised arms.

Then push one layer out by 12 mm on purpose and run the same count. For one inner part under its covers the command `layers` does the comparison (`cover-check`); this recipe also ranks several layers and looks from outside.

**Pass:** The planted fault is found; the real figure stays under a limit set beforehand. Report rays, share and mean position, and open that spot in a render. For scale: 631 hits for a planted vest, at most 2 of about 39,600 rays on the finished figure.

**If it fails:** The planted fault stays invisible → hidden object, wrong modifiers or reversed faces; no earlier result counts. A lid "cuts the eye" but no render shows it → the check measured a helper sphere; aim rays at the eye mesh that is really built, once open and once closed. Clean numbers, visible hole → this test sees order, not gaps: measure [sewn edges](#avatar-cut-in-pose).

<a name="avatar-revision"></a>
## Keep a render tied to its exact inputs

**Action:** Give each pass an empty output folder. Record base file hash, vertex order, rest transforms, pose, build script revision, maps, spring data and camera beside the output. Require every part to identify the same inputs it depends on. Use `blender -b --factory-startup --disable-autoexec --python-exit-code 3 -P build.py` for a trusted builder. Check its exit status before opening the result. Inspect `caps` if imports fail: a different Python earlier on PATH can break a distribution build even without a virtual environment variable.

Check the assembled zero pose against the expected base, not against its own Basis. Compare stable vertex IDs and coordinates in one space. If topology matches, transfer only reviewed deltas relative to the correct source key, not the old rest mesh. Otherwise remap and verify or rebuild. Refit dependents after any base or comparison-pose change. Do not read live generator code while it is being rewritten.

For before and after, fix one start: the last version from before this job, not the previous save. Twenty small steps each look harmless. Use the same camera, crop, light, pose and expression for original, start and candidate, with the version written on each.

**Pass:** Reopen the exact saved candidate, check expected parts and dependencies, render it and decode a short video from that revision. Publish the complete versioned folder together. A failed build cannot expose an older frame as its result.

**If it fails:** Stop on mismatched IDs, counterpart files, missing maps or missing expected modules. Isolate a partial build as a diagnostic, never a release. For unexpected identical renders compare the loaded file and material values before modifying lights again.

<a name="avatar-sources"></a>
## Turn drawings and video into a build plan

**Action:** For a likeness, open the approved art first. For a targeted edit, keep the accepted model as the baseline; do not restart intake. A head study needs no body rig. Record `feature | anatomical side | source and frame | measured, inferred or disputed | test view`. Separate character design from pose, lighting and lens distortion. If the request is to invent a character, label your design choices instead of treating them as measurements.

- **One image:** mark eye corners, chin, parting and collar. Treat skull depth, the far ear and rear hairstyle as unknown. Block two plausible depths, render both at the same oblique angle and keep the simpler defensible choice. Ask for a side view only if the ambiguity changes the result materially.
- **Sheet:** align levels and scale per panel. Keep the front for spacing and a clean profile for projection. Reserve one oblique for review. If you may have one drawn, ask for layers on the same canvas and in one neutral pose: the full figure from the front, both sides, back and an oblique; the body in plain base clothes without hair; the outfit alone; the hair alone and the fringe alone; ears; brows, lashes, eye whites and irises. Then the forehead, the neck and the ear are drawn where hair and collar hide them.
- **Do the panels agree?** A landmark has the same height in every view. The front gives its distance `x` from the body axis, positive toward the character's left, the side its depth `y`, positive toward the back. Seen from the character's left at the angle `a` it must lie at `x * cos(a) + y * sin(a)`: a nose tip 90 mm in front of the axis is 64 mm off at 45°. Name the panel you follow. Trace one asymmetric feature across the panels before assuming which side is shown. A missing clip is not a reason to stop.
- **Turn video:** scrub forward and back. Pick frames by visible pose, not equal time intervals. Log timestamps, near ear, expression and occlusions. Compare the first and returning front after registration. If a clip changes eye spacing, swaps a pin or invents a braid, discard that feature's measurement, not the whole view. Treat synthetic views as hypotheses; never silently replace approved art or upload it to generate new angles. Generated from one another, they drift: a purple tint gets more purple each time. Start every one from the original and take colors only from there.

**Pass:** Each important feature has an owner and a view that can contradict it. Example: the front fixes a clip's side, a clean turn shows its attachment, a blurred rear frame says nothing about its clasp.

**If it fails:** Check mirroring, gaze and perspective before moving vertices. Keep conflicting evidence visible and name the assumption in the handoff. Never average two incompatible designs into a third.

<a name="avatar-orbit"></a>
## Does the mesh move when only the camera moves?

**Action:** On a trusted local copy, save a neutral frame with a free, unparented, unanimated scene camera without constraints, aimed at the head. In the skill directory run `python3 scripts/workshop.py orbit take.blend Face --json`. Use the exact visible mesh object name. By default the pivot is its initial world origin; for a head above a root at the feet, supply the actual center, e.g. `--pivot 0 0 1.6` in Blender units. Keep the camera off the vertical pivot axis. Requires Blender with NumPy.

The probe keeps time fixed, rotates the camera around world Z in 30° increments and restores its starting pose at 360°. It compares evaluated vertex positions by index in world space against the original sample. Use stable topology and ordering. `--tolerance` is an absolute distance in Blender units (default `0.00001`), not pixels or a percentage. Exit 0: within limit; 1: motion detected; 2: invalid or unmeasurable test. No render or scene save. Automatic script execution is disabled, so scripted dependencies may not run. This is not a sandbox.

**Pass:** The base stays still at the sampled poses. Check eyes, attached ink and hair meshes independently. This cannot rule out motion between samples, a flat model, shader tricks, render-only modifiers or defects on another frame. Use `avatar-review` for actual images.

**If it fails:** Inspect the largest displacement angle. Check parenting and constraints, then camera inputs to drivers and modifiers. Compare a copy with just the suspected influence muted. For deliberate gaze tracking or a shot correction, document the exception and test with it off and on. Do not loosen the limit to hide a sliding face.

<a name="avatar-review"></a>
## Find the first view where identity breaks

**Action:** Lock the delivery camera settings, pivot, neutral pose, lights, exposure and crop. Render a named baseline. Make two small contact sheets: one without hair or ink in clay, one fully dressed in the intended renderer. Include both profiles, back, front, obliques on both sides and a view from above and below. Keep the camera distance fixed. Use actual rendered frames, not projected landmarks alone.

Pick the weakest transition. Example: at 60° the far eye escapes the cheek. Inspect 45°, 52.5°, 60°, 67.5° and 75° side by side. With lashes hidden, a visible white outside the face suggests socket depth or missing occlusion; a floating dark line alone suggests a lash or outline problem. Change only that layer in a candidate. Recheck the same strip, the opposite side, the approved front and a view not used to fit it. Keep a row: `revision | angle | expected edge | observed failure | one change | regression check`.

**Pass:** The character remains recognizable through the difficult interval without a new flaw in an accepted view. Play a full turn at delivery speed, then step across the loop boundary. For N equally spaced playback frames use angles `360*i/N` for `i=0..N-1`. Render the duplicate endpoint only for comparison; including it in playback can create a pause. Repeat a blink and vowel through the weak angle.

**If it fails:** If the clay breaks, return to the skull and socket. If only the finished view breaks, toggle ink, hair and highlights separately. Roll back a regression. If two edits do not improve the failing interval, deliver the best verified state with the unresolved frame, not a likeness percentage.

<a name="avatar-cheek"></a>
## Front and profile agree, but the three-quarter face looks wrong

**Action:** Lock the approved projection and expression. On the far side, measure the skin gap from the outer eye corner to the face outline at the same height. Hide hair, ink and lashes to identify which surface actually makes that edge. Compare just before and after the gap disappears. Do not move the eyes apart to correct a cheek contour.

**Why a third view matters:** In top view, draw an eight-point ring with axis points `(±1, 0)`, `(0, ±1)` and the four corners `(±d, ±d)` in cyclic order. Compare `d=0.6` and `d=0.8`. With a level orthographic camera, scale 4 and a square 1000 px frame, both rings span 500 px from the front and side. At 45° their widths are about 424 and 566 px. These are projected vertex extents checked in Blender 5.3.1, not rendered faces or anatomy targets.

On a copy, pin the center profile and widest points. In top view adjust only the arc between the outer socket and temple, protecting the rear skull. Blend the change into adjacent loops, less at the brow and jaw. Check the corresponding lid, lash, blink and smile shapes after the edit. On a rig, compare neutral and posed results before accepting a rest edit.

**Pass:** The far corner becomes occluded at the intended stage without a cheek spike. Front spacing, profile, opposite turn and a slightly lower camera remain convincing. Repeat with hair and ink restored.

**If it fails:** If all edges drift together, check lens and head angle. If the clay holds but a dark spur remains, isolate the lash or outline instead of sculpting a hollow. If a contact fails only during a blink, inspect lid motion in `avatar-eye`.

<a name="avatar-ink"></a>
## Keep face lines and hair ribbons attached

**Action:** In a neutral render separate three kinds of mark: a boundary that changes silhouette, a stroke on a surface and a light response. Give the fringe a scalp-following mass first. Split it into a few tapered locks with different overlap lengths. On a guide curve use a flattened profile, set tilt at the bend and give the edge enough thickness to survive a grazing view. Inspect the root from above and the gap behind the ear from below before adding flyaways.

For an eyebrow or lip stroke, draw the path on the intended surface. On a copy use a subdivided strip with a Shrinkwrap modifier targeting only that patch, not the whole assembled head. Limit projection distance and inspect which side it hits at the corner. Prefer a painted UV mark for a flush line if the receiver cannot preserve the attachment. For a fringe glint, mask a band in the lock's own UVs; do not paint a second silhouette. Compare flat color, ink only and the final highlight separately.

**Pass:** At delivery size the fringe has depth without a helmet edge. Turn through both temples, lift the brow, blink and smile. No detached strokes, highlights crossing gaps, duplicate lashes or back-facing streaks. Check the exported pose if the attachment is baked.

**If it fails:** A line jumping to the opposite lip needs a narrower target or different projection, not more offset. A ribbon disappearing edge-on needs a section or tilt change. If it vanishes only at distance, inspect line width and filtering before adding geometry.

<a name="avatar-costume"></a>
## Build a readable costume around the moving figure

**Action:** Start with a flat three-value thumbnail. Identify the largest color break, the negative space that identifies the pose and one small accent. Example: a short pale jacket above a dark pleated skirt, an open elbow gap and one copper clasp. Fit the silhouette without the clasp. Use a separate inner facing for a visible turned cuff. Carry seam lines over the shoulder and around the back; mark inferred closures rather than repeating front trim on the rear.

Build one trim sample across a bend before duplicating it. For flat piping, mark a narrow band in garment UV space. For raised piping, duplicate a strip from the fitted garment with its weights, offset along the garment normals and inspect the ends. Do not bind a moving sleeve stripe rigidly to the torso. Give a rigid clasp one stable attachment instead of stretching it with the seam. Check the transition from lining to shell from below.

**Pass:** At thumbnail size the jacket length and elbow gap still read without decoration. At close range, lift the arms, bend the elbow halfway and fully, twist the torso and sit. The band follows the seam, the clasp stays seated and the lining does not flash through. Inspect the back as well as the portrait.

**If it fails:** A gap already visible at rest points to the cut or offset. A gap appearing only in flexion calls for comparing weights and modifier order. For an export, check the evaluated result after reimport; a static mesh conversion does not prove a live attachment.

<a name="avatar-build"></a>
## Build an avatar from drawings: fit the hidden skull first

**Action:** Put front and side drawings on perpendicular image empties. Align chin and eye line at the same scale. Use the back for volume and ties; reserve a three-quarter view as a blind check. Never stretch a three-quarter drawing into a profile. Mark the hair-free crown as an estimate. Block the body, then the bare head, before fitting accessories.

In Blender, start with a low-count mesh circle in the horizontal plane. Extrude successive rings through chin, jaw, mouth, eyes, temples and crown. For each height record **front width, profile front limit and profile back limit**. Scale the ring across the face to the width; in depth, place its center halfway between the limits and use half their separation as radius. A narrower chin can also move forward. Keep corresponding vertices aligned; shape cheeks in the oblique view. This is a volume guide, not eyelid or mouth topology.

**Pass:** Hide hair, turn to the withheld view and compare chin projection, cheek break and back of skull. Restore hair and check that the head still fits inside it. Save matching views after face, hair, costume and first smile.

**If it fails:** Right width but recessed chin? Slide only the lower rings in depth. If both views miss the eyes, recheck registration before adding rings.

**Visible study (00:05–01:13):** Six drawings, two rotations sampled at 24 views each, Python-defined sections and a diagram of 23 sections interpolated to 229 levels. These are example counts, not a mesh budget. Workshop check (Blender 5.3.1): four synthetic 16-point rings matched their specified widths and depth limits. The full likeness and rig remain untested.

<a name="avatar-turn"></a>
## Keep the mouth readable through a turn

**Action:** Finish a neutral face with hair hidden. Compare the iris palette to the drawing without highlights, then restore one highlight layer. Lock camera distance, light and expression. Capture front, 45°, 75° and profile on both sides. Compare the visible mouth span against the cheek silhouette, not the full frontal mouth width.

If the line collapses early, try a corrective shape key on a copy. Move the visible corner along the cheek, preserving the lip seal and center. Key the influence by hand for the test turn; fade it toward the front. Compare off/on at the same angle and inspect the intervening frames. Keep the effect shot-specific unless the receiver can reproduce the view dependence.

**Pass:** One mouth line stays on the face without popping or exposing the far corner. Repeat with a blink and a vowel. Lashes and mouth marks should not acquire a second outline.

**If it fails:** Disable outlines first. If the line returns, fix line overlap rather than widening the mouth. If the jaw silhouette is wrong even without ink, return to the head sections. Do not force a hidden corner through the profile.

**Visible study (01:24–01:44, 02:52):** Iris colors, a same-angle 75° mouth comparison and restrained eye/mouth outlines. Shape keys are a workshop option, not an observed implementation.

<a name="avatar-hair"></a>
## Sweep one lock before layering the hairstyle

**Action:** Pin a tie behind the ear. Shape one guide curve in front and side views; place the widest bend before drawing flyaways. Sweep a flattened bevel profile along it. Adjust point radius for the tied root, fuller middle and tapered tip; adjust tilt separately. Follow a stripe down one edge to reveal unwanted roll. Duplicate only after the silhouette works. For a whole head the free add-on [HairMesh](https://github.com/riel-gab/hairmesh) (GPL-3.0, Blender 5.1 or newer) stretches editable locks between such curves; untested here. Offset the inner lock in depth, not merely in color.

Fit jacket body, hood, sleeves and collar separately. Check the collar lining from the side with the arm raised. Give hair a broad highlight and the fastener a small glint; test the silhouette with both disabled.

**Pass:** At three-quarter view the lock clears the ear and raised collar. The stripe stays on the same edge through the bend; the tie stays seated when the head turns.

**If it fails:** A flip in the still calls for checking curve direction and tilt. A flip only in motion calls for checking chain roll and weights. Fix clearance in the guide before adding delayed motion. Teeth along the edge of a lock: `jagged-outline`. Scalp between the locks: `layers head.blend Scalp Hair` tells how much is bare. Try a second row of wider, darker locks behind the gaps before widening the front ones, so the tips stay apart (untested). Hide the fringe once: the forehead behind it must be whole. With animal ears, the side hair has to cover the place of the human ears from the side, the back and with a tilted head.

**Visible study (01:56–02:26, 02:44):** A 14-point guide, varying ring width and orientation, layered locks, a separate collar and distinct highlight shapes. The bevel and stripe tests are workshop adaptations.

<a name="avatar-acting"></a>
## Test a rig with a short recognition beat

**Action:** Test a head turn and stop with secondary chains muted. Check blink, gaze, brows and vowel shapes individually, then blend blink plus speech and smile plus speech. Stage a small ear cue (if present), gaze shift, head turn, hand greeting and smile in that order. Add the hair root to the head motion first, then offset successive controls toward the tip. Give a tail its own rhythm.

**Pass:** In a silent preview the gaze finds the target before the hand rises. After the head settles the tip finishes, but the tie never slides. Scrub the collar crossing and both eyelid extremes. Check again at playback speed in the destination.

**If it fails:** If everything moves together, separate gaze and head starts. If hair swims, remove delay at the root and shorten downstream offsets. If a vowel opens a blink, isolate shared shape-key vertices before changing timing.

**Visible study (03:00–03:24, 03:56):** The slides report seven bones per ponytail, about 0.062 s between neighbors and 32 tail bones. The reaction chart labels ear 0.12 s, gaze 0.25 s, face 0.73 s, hand 1.35 s, smile 2.10 s. Use the order, not a fixed frame count. The diagram does not establish a physics solver, rig format or export support.

<a name="avatar-grid"></a>
## Read drawing coordinates from a grid

**Action:** Run `python3 scripts/workshop.py grid front.png --out front-grid.png` and open the new PNG. Its labels are pixels of the original file, origin top left, y down, as `fit` expects. For eyes or a mouth crop first: `--region 740 1130 1480 1300 --step 20` means left, top, right, bottom. Write the readings down, then test them: `--mark 764 1226`, repeated per point, draws numbered crosses with an open center. Read the render the same way. The source stays unchanged and an existing PNG is never overwritten. Requires Blender with NumPy.

**Pass:** Every cross surrounds the corner or edge you named. A second reading from a fresh crop agrees within the tolerance you will enter in [`fit`](#avatar-fit). At 1.2 mm per pixel, a 3 px disagreement already spends 3.6 mm.

**If it fails:** If the command says the view is reduced, use a smaller region. If all points miss by the same amount, the numbers came from a resized preview instead of the labels. On a thick or soft line decide once whether you read its center or its outer edge, and do the same in both images. A mark shows where you read, not that two drawings agree with each other.

<a name="pose-strain"></a>
## Find the frame where the surface breaks

**Action:** On a trusted local copy run `python3 scripts/workshop.py strain take.blend Skirt` with the exact name of a visible mesh. Repeat for body, hair and each garment. Every frame of the scene range is compared with the rest pose. `--range 1 24` limits it, `--frames 1 12 18` checks single stress poses, `--rest 1` compares with that frame when the bind pose is not the intended shape. `--json` lists all frames. Nothing is saved.

- **Surface:** share of the area stretched or squashed beyond 2x (`--limit`), the worst frame and the vertex groups there.
- **Motion:** frames where a vertex changes speed at least five times more abruptly than usual in this clip.
- **Folded edges:** neighbors turned against each other. A deep elbow crease has some.
- **Drivers:** scripts stay off. A driver that needs Python is named in a CHECK line because its pose is missing; bake it to keys in a copy. If a modifier swaps the visible part, the command stops: measure each state with its own `--rest` and `--frames`. Only for an object linked from another file it cannot tell and says so.

**Pass:** No CHECK, or each reported frame was rendered from the side that shows it and accepted. Include the extremes the shot or game can reach: arms up, deep sit, widest stride, tilted head with an open mouth. For scale: on one imported game character the skirt read 0% in idle, 6% in the walk and 22% in the run. Renders showed it wrapping each thigh like trousers, with the hem pulled to a spike. The body stayed at or below 0.1% in every clip.

**If it fails:** A skirt or coat stretched between two thighs → it follows each leg separately; share weights across the gap, add a cloth chain or simulate. A collapsed ring at one joint → spread the twist over extra bones (`twist-bones`) or correct it with a shape key. One abrupt frame → look for a stepped key, a quaternion sign flip (`rotation-flip`), an IK switch (`ik-fk-switch`) or a constraint turning on. A deliberate impact also reports; note it and move on. A small broken area can still ruin a face, and a clean report says nothing about intersections or appeal.

<a name="drawn-turn-angle"></a>
## Match the drawn turn, not the angle on the slider

**Action:** Measure both eyes corner to corner in the approved front and in the three-quarter drawing. Divide each by its own front width. Do the same on clay renders at yaw 15, 20, 25 … 50 with the delivery lens. Choose the yaw whose far-eye ratio matches and judge cheek, nose and chin there.

A drawn "30°" can turn further than 30°. In the one hand-rigged Live2D reference that the LangCore project measured, slider 30 keeps 46% of the far eye and 104% of the near one, and that project's own renderer rotates its head surface by about 38° there. On a rigid ball with eyes at ±25°, a flat camera leaves 63% and 110% at 30°; the far eye reaches 46% near 40°. An 85 mm lens nine head radii away needs about 34°. Eye placement matters too: at 30° the flat view keeps 73% with eyes at ±15° and 52% at ±35°. (Projection checked in Blender; measure your own head.)

**Pass:** Far and near ratio fit at one yaw without scaling an eye. Nose tip and chin travel the way they do in the drawing. The mirrored turn holds as well.

**If it fails:** Far eye right, near eye too wide → change lens or camera distance. No yaw fits both → the sockets sit too flat or too round: `avatar-cheek`, then `avatar-eye`. Only the last bit of exaggeration is missing → one corrective shape key driven by yaw, zero at the front and separate per side. Do not shrink the far eye object; lids and lashes would come apart.

<a name="rig-resize"></a>
## Resize a finished rig without losing what hangs on it

**Action:** Work on a copy. Select the armature and its meshes with the armature active, in Object Mode. Each mesh must be a child of the armature; one that only carries the modifier keeps its size while the bones grow. *Apply ▸ Scale* alone misplaces bone-parented objects: a prop 20 cm above the head joint landed 2.10 m above it instead of 40 cm (factor 2, Blender 4.5.18, 5.2.6 and 5.3.1). Put them back in the same step:

```python
import bpy
rig, factor = bpy.context.object, 1.2
held = [o for o in bpy.data.objects if o.parent == rig and o.parent_type == 'BONE']
rig.scale *= factor
bpy.context.view_layer.update()
wanted = {o: o.matrix_world.copy() for o in held}
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.context.view_layer.update()
for o, matrix in wanted.items():
    o.matrix_world = matrix
```

Then multiply stored distances by `factor`: bone location keys and, for VRM springs, `stiffness`, `gravityPower` and `hitRadius`. Leave `dragForce`. The VRM add-on 4.10.7 scaled collider radii by itself here, so read them before changing them.

**Pass:** Props, colliders and soles sit where they sat before, relative to the body. A step covers `factor` times the distance. A quick head turn settles in the same time with the same droop.

**If it fails:** Feet slide → location keys kept the old size. Hair turns limp → springs still use the old values: in a one-joint copy of the VRM rule, doubling only the length doubled the settling time. Hair bounces more at a low frame rate → drag acts per frame; at 0.1 our copy overshot 12° at 30 fps and 3° at 144, at 0.4 not at all. If three-vrm scales the avatar at run time, collider offsets and capsule tails already follow the node. Its scaling guide multiplies the tail once more, which caused a false hit in our 3.7.0 test.

<a name="face-capture"></a>
## Clean a face capture before touching the rig

**Action:** Keep the raw recording as its own action and edit a copy. Start each take with two seconds of neutral face, three full blinks and a wide open mouth. Map every channel from *this* closed and open reading to 0 and 1, then clamp, separately per eye. When the head turns past about 30°, the tracker guesses the hidden eye: give it the visible eye's value. Otherwise let both lids follow the more closed eye unless the difference is large enough to be a wink. Smooth brows and head more than lids and lips; a blink lasts only a few frames.

**Pass:** Lids meet in every recorded blink, stay open between them and do not flutter during a turn. Lips close on the same frames as in the reference video. Compare at speed and on the two worst frames.

**If it fails:** Lids never close → the closed reading is missing or clamped too early. One eye winks during turns → the hidden-eye rule is off or uses the wrong side. Lips come late → the filter adds delay; run it forward and backward offline or reduce it there. Curves right but the face wrong → test the rig with `avatar-keys`.

**Studied values:** Kalidokit (MIT) switches to the visible eye beyond 0.5 rad of head yaw and accepts a wink only from a difference of 0.8. Use them as a start, not as a target. Manual advice, untested on a recorded take here.

<a name="twist-bones"></a>
## Spread a twist over helper bones before the wrist collapses

**Action:** Where the skin blends between two bones, twisting them apart thins the limb: 59% of the cross-section is left at 80°, 25% at 120°. Three helper steps keep 88% at 120°, six keep 97%. Save a copy, stay in Object Mode with the armature visible. The Y axis of both bones must run along the limb, as in rigs built in Blender. Set the first two lines and run once per limb:

```python
import bpy, re
rig, limb, source = bpy.data.objects['Rig'], 'Forearm', 'Hand'
steps, reach = 6, 1.0
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
own, names, shares = rig.data.edit_bones[limb], [], {}
for k in range(steps + 1):
    share = k / steps - (source == limb)
    # ForearmTwist1.L: mirroring needs the side at the end
    names.append(re.sub(r'(?i)([._ -][lr]|[._ -]?(left|right))?$', rf'Twist{k}\g<1>', limb, count=1) if share else limb)
    if share:
        new = rig.data.edit_bones.new(names[k])
        new.head = own.head.lerp(own.tail, reach * k / steps)
        new.tail, new.roll, new.parent = new.head + own.vector * .1, own.roll, own
        shares[names[k]] = share
bpy.ops.object.mode_set(mode='OBJECT')
for name, share in shares.items():
    rig.pose.bones[name].rotation_mode = 'XYZ'
    driver = rig.pose.bones[name].driver_add('rotation_euler', 1).driver
    driver.expression, read = f'twist * {share}', driver.variables.new()
    read.name, read.type, of = 'twist', 'TRANSFORMS', read.targets[0]
    of.id, of.bone_target, of.transform_space = rig, source, 'LOCAL_SPACE'
    of.transform_type, of.rotation_mode = 'ROT_Y', 'SWING_TWIST_Y'
bone = rig.data.bones[limb]
skins = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature() == rig and limb in o.vertex_groups]
for skin in {o.data: o for o in skins}.values():
    groups = [skin.vertex_groups.get(n) or skin.vertex_groups.new(name=n) for n in names]
    old, local = skin.vertex_groups[limb], bone.matrix_local.inverted() @ rig.matrix_world.inverted() @ skin.matrix_world
    for v in skin.data.vertices:
        if weight := next((g.weight for g in v.groups if g.group == old.index), 0):
            at = steps * min(1, max(0, (local @ v.co).y / bone.length / reach))
            low = min(int(at), steps - 1)
            old.remove([v.index])
            for k, part in ((low, low + 1 - at), (low + 1, at - low)):
                if part:
                    groups[k].add([v.index], weight * part, 'REPLACE')
    skin.data.update()    # a Mirror modifier must notice the new groups
```

Sleeves on the same rig are split alike. With a *Mirror* modifier run both sides, or the mirrored half follows this one. For a shoulder use the upper arm as `limb` and as `source`: its helpers then undo the twist toward the chest. `reach = .65` ends them before the elbow blend. Afterwards run *Limit Total* (4 for most engines) and *Normalize All*.

*Copy Rotation* limited to Y is no substitute: with the wrist bent 70° its default order passed on 20° of a 90° twist. This driver reads the twist alone, even with scripts disabled.

**Pass:** Turn the hand 80° and 120° each way, straight and with a bent wrist. The wrist keeps its thickness, the elbow tip and the other arm stay still, no ring shows. The exported clip has keys for the helpers: glTF wrote them by default, not without *Sampling Animations*.

**If it fails:** The wrist flips past 180° → the reading jumps from +180 to −180; keep the hand inside. Thin in the engine only → *Preserve Volume* hid it in Blender and is not in a GLB. The engine turns the hand itself (IK, tracking) → helpers must be driven there. VRM 1.0 has a roll constraint for the forearm; the negative shares of a shoulder also need an aim constraint (documented, not run here).

<a name="blink-mix"></a>
## Mix blink and expression so that the lid stops when closed

**Action:** Keys that move the same lid add up. On one avatar a full blink moved the lashes 33 mm; blink plus laughing eyes moved them 52 mm, far past the closed line. First divide the other eye keys by their sum if it exceeds 1, then multiply them by 1 − blink. In this order all weights together never pass 1; the other way round, half a blink over two full expressions adds up to 1.5. Animate controls on the rig; drivers write the keys, separately per eye so that a wink works:

```python
import bpy
rig, face = bpy.data.objects['Rig'], bpy.data.objects['Face']
others, blink = ['joy', 'wide', 'half', 'squint'], 'blink'    # keys that move the lid, without the side
blocks = face.data.shape_keys.key_blocks
absent = {name + side for name in [*others, blink] for side in ('Left', 'Right')} - set(blocks.keys())
assert not absent, f'Not on this face: {absent}'
for side in ('Left', 'Right'):
    keys = dict(zip('abcdefghijklmnopqrstuvwxy', (name + side for name in others)), z=blink + side)
    total = ' + '.join(k for k in keys if k != 'z')
    for name in keys.values():
        rig[name] = 0.0
        rig.id_properties_ui(name).update(min=0, max=1)
    for letter, name in keys.items():
        driver = blocks[name].driver_add('value').driver
        for k, control in keys.items():
            read = driver.variables.new()
            read.name, read.targets[0].id, read.targets[0].data_path = k, rig, f'["{control}"]'
        driver.expression = 'z' if letter == 'z' else f'{letter} * (1 - z) / max(1, {total})'
```

Mouth and brow keys may be added freely. A smaller iris is no lid key. Move existing keyframes of these keys to the controls first; a driven key ignores its own. For a GLB make the face a child of the rig; with only an *Armature* modifier the export had no track for the keys. In an engine write the same rule in code.

VRM 1.0 goes the other way: `overrideBlink` set to `blend` weakens the blink by the strength of the expression, so a fully laughing avatar does not blink at all. Use that or this rule, not both (documented, not run here).

**Pass:** At blink 1 the lid line is the same under every expression. At blink 0.5 with each expression at 1, no lash enters the cheek and the eye never reopens on the way down.

**If it fails:** One expression still overshoots → its key also moves the lid but is missing in `others`. The closed eye leaks at blink 1 alone → repair the lid itself with `avatar-eye`.

<a name="combination-key"></a>
## Two expressions fit alone but fold together

**Action:** Jaw open is good, pucker is good, both together crease the corner of the mouth. Leave the two keys alone and add a third one that acts only when both are on.

1. Set both keys to 1 and **all others to 0**. In the menu beside the list choose *New Shape from Mix*, call it `open_pucker`, set the two back to 0 and the new one to 1. Sculpt the mouth as it should look.
2. The new key now holds the whole face. Added to the other two it doubles them: 156 mm beside the target in our test, whose keys move 120 and 100 mm. Run this once; it keeps only the difference and lets it fade in with both:

```python
import bpy
import numpy as np
A, B, BOTH = 'open', 'pucker', 'open_pucker'
ob = bpy.context.object
keys = ob.data.shape_keys
block = keys.key_blocks
def read(key):
    flat = np.empty(len(key.data) * 3, 'f')
    key.data.foreach_get('co', flat)
    return flat
def motion(key):    # what the key really adds, with its mask
    group = ob.vertex_groups.find(key.vertex_group)
    mask = [next((g.weight for g in v.groups if g.group == group), 0) if group >= 0 else 1 for v in ob.data.vertices]
    return (read(key) - read(key.relative_key)) * np.repeat(mask, 3)
assert not any(k.value for k in block[1:] if k.name not in (A, B, BOTH)), 'Set the other keys to 0 and make the third key again'
assert not (block[A].mute or block[B].mute), 'Unmute both keys and make the third key again'
old = keys.animation_data.drivers if keys.animation_data else ()
path = block[BOTH].path_from_id('value')
assert all(d.data_path != path for d in old), 'Already done: this key has a driver'
block[BOTH].data.foreach_set('co', (read(block[BOTH]) - motion(block[A]) - motion(block[B])).astype('f'))
driver = block[BOTH].driver_add('value').driver
for letter, name in (('a', A), ('b', B)):
    value = driver.variables.new()
    value.name, target = letter, value.targets[0]
    target.id_type, target.id = 'KEY', keys
    target.data_path = block[name].path_from_id('value')
driver.expression = 'a * b'
ob.data.update()
```

**Pass:** With one key alone nothing changes. With both at 1 you see exactly what you sculpted. At 0.5 and 0.5 a quarter of the correction is on, without a jump on the way.

**If it fails:** The fold is there already at half → `min(a, b)` in the driver comes in earlier. It folds only while blinking → that is the lid, see `blink-mix`. In an engine the driver is gone: an exported animation carries the finished values (0.25 at half and half in our GLB), but a face moved live needs `a * b` in its own code.

<a name="carry-expressions"></a>
## Carry the expressions over to a new mesh

**Action:** After a retopology the shape keys are gone. *Data Transfer* does not know them, *Surface Deform* does. Put both faces in the same place with the same neutral look, armatures in rest position. Take a full copy of the old face (Shift+D, not the linked Alt+D), so that its drivers can go:

```python
import bpy
old, new = bpy.data.objects['Old face copy'], bpy.data.objects['New face']
assert old.data.users == 1, 'Linked copy: the original would lose its drivers'
assert not new.data.shape_keys or not any(k.value for k in new.data.shape_keys.key_blocks[1:]), 'Set the keys of the new face to 0'
keys = old.data.shape_keys
keys.animation_data_clear()
for key in keys.key_blocks:
    key.value, key.mute = 0, False
bpy.context.view_layer.objects.active = new
carry = new.modifiers.new('Carry', 'SURFACE_DEFORM')
carry.target = old
bpy.ops.object.modifier_move_to_index(modifier='Carry', index=0)    # before Mirror, Subdivision and Armature
bpy.context.view_layer.update()
bpy.ops.object.surfacedeform_bind(modifier='Carry')
assert carry.is_bound, 'Not bound: look for edges with three faces in the old mesh (intake)'
for key in keys.key_blocks[1:]:
    key.slider_max = max(1, key.slider_max)
    key.value = 1
    bpy.context.view_layer.update()
    bpy.ops.object.modifier_apply_as_shapekey(keep_modifier=True, modifier='Carry')
    new.data.shape_keys.key_blocks[-1].name = key.name
    key.value = 0
new.modifiers.remove(carry)
basis, *all_keys = new.data.shape_keys.key_blocks
assert any((a.co - b.co).length > 1e-6 for key in all_keys for a, b in zip(key.data, basis.data)), 'Nothing arrived'
```

**Lips and lids decide.** Each vertex follows the nearest old face. A vertex of the lower lip that lies closer to the old upper lip stays up when the mouth opens. In our test a new mesh with its lips in place was within 0.1 mm; with the line between the lips 0.6 mm too high the lower lip stayed where it was, 12 mm off. So first compare the two mouth lines from the front. If they cannot meet, run it twice, against a copy of the old face without upper and one without lower lip, and join the halves by vertex group.

**Pass:** Every expression at 1 looks the same on both faces, seen from front and side. `keys` finds every name moving. A slow blink closes without a gap.

**If it fails:** One lip or lid stays behind → see above. Teeth, lashes or brows do not follow → bind them the same way, each on its own. Corrections with a driver need it again (`combination-key`). Weights are a separate step: *Data Transfer ▸ Vertex Groups ▸ Nearest Face Interpolated*, then `pose-strain`.

<a name="cover-check"></a>
## Does the skin stay under the clothes?

**Action:** Run `python3 scripts/workshop.py layers game.blend Body Shirt Jacket --frames 1 8 16`: first the inner part, then everything that lies over it, by exact name of object or material. Also for .glb, .fbx and .obj. It samples 20,000 points of the inner part near the cover and looks outwards and inwards along the surface:

- **covered:** the cover lies in front. *Thinnest gap* tells how much room is left for motion and for a lighter version.
- **THROUGH:** the cover lies behind the surface. You get depth and places; fly there and look.
- **exactly the same place:** both surfaces share one position and will flicker.
- **a second wall:** thick cloth hides its own faults, because its lining still looks covered. Of a *Solidify* only the outer side is compared. Thickness that is baked in, as in every GLB, gives a CHECK with place and depth. A finger beside a ring does so too; look there once.
- **bare:** no cover near. Normal for hands and face. For a scalp under hair it is the gap you are looking for.

Use it for skin under clothes, scalp under hair, a gem under its thin trim. To rank several layers see `avatar-layer-check`. Check the poses that strain the cloth: arms up, sitting, a wide step. After *Decimate* run it again on the light version: straight chords cut into round forms. A sleeve 2 mm above an arm 10 cm thick still cleared it with 12 sides; with 11 the skin came through.

**Repair in this order:** more room or a smaller body under the cloth; the same weights on both layers (`skipped-weights`, *Data Transfer*); a corrective key for the one pose. For a finished game outfit remove or mask the skin that is never seen, and keep the whole body in the working file.

**Pass:** Every pose of the clip prints OK, or you looked at the named place and it is meant to cross, such as a shirt tucked into a belt.

**If it fails:** Most of it is THROUGH → names swapped, or the inner faces point inwards. Nothing near → a larger `--reach`. A hand that touches the hip counts as through too. It samples points: a tiny tip can be missed, and it does not see transparency or materials that hide faces.

<a name="tape-girth"></a>
## Measure a girth like a tape around the body

**Action:** Hold the arms away from the torso. This cuts the posed mesh horizontally and pulls a tight loop around each separate outline, straight across hollows as a tape does:

```python
import bpy, bmesh
from mathutils import geometry

def girths(name, height):
    """[(girth, middle x, open ends)] in meters, largest first."""
    obj, bm = bpy.data.objects[name], bmesh.new()
    bm.from_object(obj, bpy.context.evaluated_depsgraph_get())
    bm.transform(obj.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)    # imported meshes are split along UV seams
    cut = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0, height), plane_no=(0, 0, 1))
    edges = {e for e in cut['geom_cut'] if isinstance(e, bmesh.types.BMEdge)}
    left, found = set(edges), []
    while left:
        stack, ring = [left.pop()], set()
        while stack:
            for v in stack.pop().verts:
                ring.add(v)
                near = left.intersection(v.link_edges)
                left -= near
                stack += near
        ends = sum(len(edges.intersection(v.link_edges)) < 2 for v in ring)
        points = list({v.co.to_2d().freeze() for v in ring})
        loop = [points[i] for i in geometry.convex_hull_2d(points)]
        found.append((sum((a - b).length for a, b in zip(loop, loop[1:] + loop[:1])), sum(p.x for p in loop) / len(loop), ends))
    bm.free()
    return sorted(found, reverse=True)

print(max((girths('Body', 1.14 + i * .002)[0], i) for i in range(21)))
```

A body measure is a rule, not a height: bust and hip are the largest loop inside a band of a few centimeters, the waist the smallest. Note band and pose with the number. Garment girth minus body girth at the same height is the ease for `garment-patterns`.

**Pass:** Open ends are 0. A test cylinder of radius 0.1 m reads 0.628 m. On a body generated with stated measurements, bust, waist, hip, thigh, calf and neck came out within 0.4 mm.

**If it fails:** Bust jumps by a hand's width → the arm joined the loop; raise it or cut lower. Open ends above 0 → the outline has a hole or seams more than 0.01 mm apart. The tape bridges it or falls into several loops, and the number can look right: the cylinder without a quarter of its wall reads 0.613 m. A tilted limb reads too large → turn it upright first; the cut is horizontal.

<a name="parametric-body"></a>
## Start from a parametric body

**Action:** Decide what the base must allow before choosing it: sex, age, style, triangle budget, and whether you will pass the *model* on or only a picture, video or game.

- **Ready-made:** [anime-body](https://github.com/aigamedev916/anime-body) 0.2.0 builds a stylized woman from 38 numbers in the browser or by library and saves GLB or VRM. No man, hair or clothes yet; 82,000 triangles at its lightest. Its models may go into games, videos and images, also sold, with the stated credit. Handing on the model itself is not allowed, not even dressed, converted or in an asset pack, so keep it out of public repositories. Read its Model Data Terms before use; the Apache license covers only the code. For realistic people see `chapter-makehuman-morphs`. Free to change and to hand on: *SiroinoSotai*, a rigged anime body whose [shop page](https://booth.pm/ja/items/8268676) states CC0 (not opened here).
- **Your own:** one mesh, one relative shape key per measure, vertex order and weights unchanged. Build each key at both ends of its range, read the result with `tape-girth` and store measure, minimum and maximum. Joints must move with the shape: place them again for each body, before animating. Where two measures depend on each other (a hip encloses both thighs), narrow the range and say so instead of clamping silently. This bullet is manual advice, untested here.

After importing such a GLB check what arrived. From anime-body in Blender 5.3.1: height, 90 bones, 32 face movements and the `_SHADE` attribute were there. Its 36 twist helpers had no constraint or driver, only a custom property `twist`, so the wrist kept 32% of its section at 120°; driven, 92%. Their twist axis is X, not Y, so read `SWING_TWIST_X` and use the stored shares instead of building new helpers. The skin glows by design; give it your own material.

**Pass:** Three bodies, both extremes and one mixed, stand on the floor, keep closed armpits and crotch in T-pose, arms down and sitting, and match their numbers on the tape. The license note and the credit lie next to the file.

**If it fails:** Skin passes through itself only at one combination → limit that pair, not the whole slider. Elbows bend beside the crease → the joints stayed at the old size. The face changes with the weight → separate head and body keys at the neck.
