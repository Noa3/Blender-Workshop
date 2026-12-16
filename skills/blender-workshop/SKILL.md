---
name: blender-workshop
description: Use for Blender scene work. Model, shade, animate, verify.
version: 2.7.0
author: Noa3
license: MIT
metadata:
  hermes:
    tags: [blender, modeling, materials, animation, rendering, game-assets]
---

# Blender Workshop

## A normal Blender task

**Rigged avatar or VTuber?** Start with `python3 scripts/workshop.py section avatar-production` or the [avatar sequence](references/figure-workflows.md#avatar-production). Compare the whole figure and head separately (`fit`), test movement (`keys`), then judge the assembled clip, not just parts.

Choose **what must pass** in the delivery camera or target engine: shape, contact, shadow, timing, import or another observable check. Identify the style separately from the destination. Use the stated Blender version and renderer; before running Blender scripts, `python3 scripts/workshop.py caps` reports what the installed build offers. Ask one question only if the missing detail changes the approach.

1. From `skill_dir`, run the [offline lookup](scripts/workshop.py): `python3 scripts/workshop.py find -- 'symptom or short brief'`. Before `--`, filter by `--style`, `--profile` (delivery budget), `--target`, `--engine` or `--blender`. Quote a short topic, not raw shell text. Use the action and check; for a look alone, run `style NAME`.
2. If that is enough, stop retrieving. Otherwise run `python3 scripts/workshop.py section ID` for the next ID, keeping any relevant filters. Reuse earlier results; `--seen ID` suppresses repeats. For a broad route use `step` or `card`; for an older named topic use `subject` and then its `chapter-…` ID. See [command examples](references/portable-use.md).
3. No shell? Start with the [short atlas](references/production-atlas.md) and open only the chosen small Markdown entry. Don't load a whole research volume to answer a routine question.

**Manual:** give an action and expected observation; say `untested`. **Inspect:** stay read-only. **Edit:** inspect first, use an authorized copy, and change one condition. Keep scripts from unknown scenes disabled. Reopen or run the actual output. A successful export isn't an engine check; inspect the real camera and adjacent frames at delivery size. Report action → check → evidence or `untested`.

## Maintaining the workshop

Research widely here, not on each routine task. Look up new sources when a concrete gap, version conflict or unusual failure matters. Record the exact source and version, distinguish document/visible-source observations from workshop reproduction and inspected renders, and keep experimental scenes out of the skill bundle. See the [library](references/workshop-index.md) for archived workflows and labs. Install the complete folder for the historical chapters and examples.

Starter entries: [seam](references/quick/mirror-seam.md) · [face](references/quick/face-shadow.md) · [90s anime](references/quick/anime-90s.md) · [Godot](references/quick/godot-export.md) · [outline](references/quick/outline-distance.md) · [metal](references/quick/metal-plastic.md). Lookup data: [focused index](references/quick/catalog.json), [cards](assets/route-cards.json), [subjects](assets/production-subjects.tsv). [Field cards](references/field-cards.md) · [MIT license](references/LICENSE.md).
