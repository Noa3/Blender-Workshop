# Repair of generated characters, expressions and layers

Version 3.5 adds seven topics, one command and one option. They came out of a study of [character-3d](https://github.com/CheshireMew/character-3d/tree/5b5115cb8fca28b7c9dc37fa9e4d878d5b449695), an agent skill in Chinese for turning a drawing into a Blender character, of the [post about it](https://x.com/0xCheshire/status/2137553177897746551) and of the tutorials linked there. That project is under MPL-2.0. The procedures and the code here are written for this workshop; no code, text, model or picture of it is included.

## Where to start

From `skills/blender-workshop`:

- **Skin color in the hair, metal color on the cloth.** `python3 scripts/workshop.py section stray-color`
- **The sock is gone, its shadow stays.** `section clothes-shadow`
- **The edge of a lock has teeth.** `section jagged-outline`
- **Two drawings, no volume yet.** `section outline-loft`
- **Open mouth and pucker fold together.** `section combination-key`
- **New topology, expressions lost.** `section carry-expressions`
- **Does skin come through the clothes, in this pose or after reducing?** `python3 scripts/workshop.py layers game.blend Body Shirt Jacket --frames 1 8 16`, explained in `section cover-check`
- **Does the render follow the drawing?** `python3 scripts/workshop.py fit fit.json --overlay over.png --images front.png render.png`

## What was measured

The script extracts the code printed in the sections and runs it. The rows agree on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1; only the unchanged pixels of the first row differ by 0.004 in 4.5 and 5.2, which is rounding. Run it from the root of the repository:

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/repair_checks.py
```

| Question | Observation | Limit |
|---|---|---|
| Does the fill reach the true color? | Worst error on a spot over a known gradient 0.39, after 400 rounds 0.014, after 10 rounds still 0.33. Filled in from the neighbors on the flat image it was 0.53, because the island beside it is red. Pixels away from the spot did not change. | A smooth gradient; strands inside the spot are lost. |
| Does a UV seam through the spot matter? | Gray skin, the seam in the middle of the spot, blue around the islands: error 0.002, also after a second spot. An earlier draft read the image once per vertex and pulled the blue in. | Flat gray. |
| Which switch takes clothes out of an occlusion bake? | Leg under a sock: 0.00 with the eye or the monitor icon off, 1.00 with the camera icon off. | Cycles on the CPU. |
| Is a curve better than smoothing? | Dents of 2.5 mm on an arc of 12 cm: *Smooth Vertices* 20 times leaves the line 7.3 mm off, the curve 0.02 mm. Over 56° of the arc the curve itself is 1.2 mm off. | One open edge, four sound vertices. |
| Rings or a block cut from two outlines? | Volume against the true body: round arm 1.00 and 1.27, boxy torso 0.89 and 1.13. | Convex sections, 64 sides. |
| Does the third key add up? | Exact at both ends, a quarter at half and half. The sculpted pose without the subtraction is 156 mm off on a test face whose keys move 120 and 100 mm. The GLB carries the weight 0.25 in the middle. | Default export with sampling. |
| Do expressions survive a new topology? | Jaw travel 12 mm: 0.06 mm off with the lips in place. Mouth line 0.6 mm too high: the lower lip stays behind by 12.4 mm. Bound to a copy without the upper lip: 0.03 mm. | A curved patch with a slit, not a finished face. |

`python3 docs/evidence/repair_faults.py` breaks the printed code in 21 places, one at a time, and expects a check to fail for each.

`tests/test_repair_workflow.py` checks `layers` on tubes with a known dent, gap, slip and side count, and `--overlay` on a square with known corners. It also shows that a frill stays on its hem with *Array* before *Curve* and leaves it the other way round.

## Seen once, not reproducible here

The game and its figures are private, so nobody can repeat this from the repository. On its cast, rest pose, `layers` with skin under wool and linen passed 15 of 20 figures. In the other five it named places at both ears, 8 to 15 mm deep. Three were looked at: each place lies in the crumpled cloth of the cap, and on one an ear shows through a hole. Whether the other two show skin from another side was not checked. A player figure ran and sat through six frames each without a finding.

## What an independent review changed

A second agent tried to break the first draft in scenes of its own. It found results that were wrong without a message: `layers` called a shirt with a *Solidify* fine although it came through the jacket; `carry-expressions` wrote empty keys below *Mirror* or *Subdivision*; `combination-key` ignored masked keys; `stray-color` pulled foreign colors in at UV seams. Each case is now a check or a test. It also wrote 28 questions before reading the topics. The draft answered 12 with the right topic first, the release 27, but by then the missing phrases had been added; expect new wordings to do worse than 27.

## Not run

- The repair of a whole generated character from start to end. Each step was measured on its own scene.
- `carry-expressions` on a finished face with teeth, lashes and 50 keys.
- The generators and add-ons named: Hunyuan3D, Tripo, HairMesh, SiroinoSotai. What is said about them comes from their pages.
- `a * b` in the code of an engine.

## Selection

| Found there | Use here |
|---|---|
| Local cleaning of a stained texture | Idea for `stray-color`. Its script changes the image; this one leaves image and UVs alone. |
| Trimming a frayed edge | Idea for `jagged-outline`. |
| Body that stays clean when outfits change | Idea for `clothes-shadow`; the camera icon is our finding. |
| Third key for two mouth shapes, old expressions on a new mesh | Ideas for `combination-key`, `carry-expressions`; the warning about the lips is our finding. |
| Cutting a body from several outlines (video) | `outline-loft` uses rings instead, which kept round parts round. |
| Lines of the drawing over the model | `fit --overlay`. |
| Gaps between locks, air between cloth and body | `layers`. |
| Fixed start version for before and after, drifting colors in generated views, frill along a curve | One or two sentences in `avatar-revision`, `avatar-sources`, `garment-details`. |
| Hair workshop with its own file format, presenter videos, speech, project ledger, division of work among agents | Left out: tied to that project or not Blender knowledge. |
| Painting hair and eyes in a paint program, animal ears, sculpting fur | Left out this time. |

One linked page, `vfxgrace.com/8129-2`, refused every request and was not read. Of the three Bilibili videos the page and description were read, not the footage.
