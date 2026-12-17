# People and clothing: use one check at a time

A person, a wardrobe and an animation can fail independently. Keep a short work record: **locked measurements → last passing pose → first failing view or frame → one next step**. Retrieve the step that changes the current decision; the lists below are alternatives, not a reading assignment. Run `python3 scripts/workshop.py section ID` from `skills/blender-workshop`. Use `find -- 'short symptom'` instead when the ID is unknown. To skip material already seen, put `--seen ID` before `--`.

## Three examples

- **Portrait from two photographs.** Use `human-reference-fit` to separate camera differences from shape. If profile depth fails while width passes, use `human-proportions`, not a skin shader. Once the clay turn holds, use `human-face-realism`, then `human-eyes` only if the blink exposes a problem. A single view leaves depth uncertain.
- **Overshirt on a seated performer.** Start at `garment-patterns`. Walk the shoulder seam and preserve ease. If a jacket cuts through the shirt at rest, check `garment-layers`; if it happens on the way into the chair, check `garment-motion-check`. Inspect the first failure in profile. Save a new bake after changing the cut. If only the plaid scale is wrong, use `garment-materials` instead.
- **Playable character.** Pick one grounded step and one spoken phrase. Check `human-retarget` for sliding, `human-speech` for timing and `character-game-export` for losses on import. Keep an editable copy with `character-package`. Judge the result in the intended engine, not only in a Blender viewport.

[Browse the topic index](../skills/blender-workshop/references/workshop-index.md). Historical clothing is an opt-in branch. The regional architecture and craft examples are not body or wardrobe defaults.

## Source boundary

The Blender instructions and test scenes are original workshop work. Design and review ideas came from reading [Humanoit](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/README.md) by Avetis Zakharyan and contributors, revision `577032eaa47d7a0e7d3e17f314a07f1b88553ba8`. These links record what was studied, not a runtime dependency or a claim that the upstream editor was run:

- [View alignment](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/docs/reference-fit.md), [body fit](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/src/app/auto-align/fit-body.js) and [face fit](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/src/app/auto-align/fit-face.js): separate image alignment, body estimates and locked measurements.
- [Feet](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/extremities/foot-rig.test.mjs), [nails](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/extremities/nail-seat.test.mjs), [eyes](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/eyes.test.mjs), [jaw](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/head/jaw.test.mjs) and [skin](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/creator-skin.test.mjs): test local features during movement.
- [Grooming](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/docs/hair.md), [cards](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/hair-studio/lock-cards.test.mjs) and [headwear](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/hair-studio/headwear.test.mjs): preserve the guide structure when changing presentation.
- [Clothing review](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/skills/humanoit-clothing/SKILL.md), [fabric](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/skills/humanoit-clothing/references/materials.md), [seams](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/clothing/panel-seams.test.mjs), [rest fit](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/src/clothing/rest-fit.js), [stretch fit](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/src/clothing/stretch-fit.js) and [layer order](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/src/clothing/layers.js): separate cut, fit, movement and appearance.
- [Retargeting](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/motion/retarget.test.mjs), [speech](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/motion/voice.test.mjs), [seating](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/tests/motion/sitting-preview.test.mjs) and [packages](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/docs/packages.md): check contacts, playback and reopening.

No upstream code, presets, models, maps, photographs or solver binaries are distributed here. See [component terms](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/LICENSES.md) before reusing assets separately. The workshop does not import Humanoit packages or run its fitting algorithms.

## Reproduce three small checks

Run from the repository root in a fresh background process:

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/human_checks.py
```

Observed with Blender 5.3.1, using [synthetic geometry](evidence/human_checks.py):

| Check | Observation | Limit |
|---|---|---|
| Two adjacent quads with split corner UVs | Shared endpoints moved 0, 7.5, 15, 22.5 and 30 mm at five shape-key weights. UVs stayed distinct. | No sewing solver or full garment. |
| Orthographic projection at 1000 × 1000 | Changing depth kept the front span at 220 px. Side span changed from 130 to 150 px. | Projection math, not a render or photo reconstruction. |
| Horizontal 9 × 9 cloth grid, one pinned edge | Maximum vertical pin error reported as zero. Free midpoint dropped about 0.120 m at frame 6 and 0.400 m at frame 12. | Gravity and pin response only. No body collision or fabric calibration. |

Expect `HUMAN_CHECKS_OK` and the Blender version. Solver values can vary. These checks do not establish visual quality, complete character animation or game compatibility.

## Retrieval cost, not billing

Against `c4274b8`, the Hermes entry content decreased from 738 to 504 tokens. The full `skill_view` JSON in the isolated run decreased from 1317 to 1078 tokens, including its file list. The wrapper varies with the installation path. The 58 unfiltered English and German `find` responses in [the test cases](../tests/test_human_workflow.py) used 155–193 tokens each (median 169); the 29 German `--seen` repeats used 23–29 (median 26). Counts use `o200k_base` with tiktoken 0.12.0 and the [retrieval harness](../tools/benchmark_retrieval.py), measuring response text only. They exclude prompts, tool framing, generated answers and provider caching. Other topics and filtered lookups can cost more.
