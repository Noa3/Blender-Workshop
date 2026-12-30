---
name: blender-workshop
description: Use for Blender scene work. Model, shade, animate, check. Covers materials, light, game assets, rigged avatars and VRM, anime shading, clothing, rooms, shots, export, and the check of generated, scanned or downloaded models.
license: MIT
compatibility: Needs Python 3.9 or newer for the offline lookup. Blender is needed only for the scene checks. Reads without a shell too.
metadata:
  author: Noa3
  version: "3.9.0"
  hermes:
    tags:
      - blender
      - modeling
      - materials
      - animation
      - rendering
      - game-assets
---

# Blender Workshop

Define one visible pass condition in the delivery camera or engine. Keep style separate from destination. Check the installed Blender with `caps` before scripting.

Use the [offline lookup](scripts/workshop.py): `python3 scripts/workshop.py find -- 'short symptom'`. Outside the folder of this file (`skill_dir`) give the script's full path and stay in your project. Needs Python 3.9+; on Windows type `python`. Pass a topic, never raw shell input. Optional filters before `--`: `--style`, `--profile`, `--target`, `--engine`, `--blender`. `No exact match` lists suggestions, not an answer: open the one that fits. Stop after one useful check. For more, use `section ID`; skip repeats with `--seen ID`. See [commands](references/portable-use.md) or the [no-shell atlas](references/production-atlas.md).

People and clothing: `section human-production` or `section garment-patterns`. Art: `section avatar-sources`. [Rigged avatars](references/figure-workflows.md#avatar-production): check landmarks (`grid`, `fit`), camera drift (`orbit`), expression (`keys`), then surface and pops in the clip (`strain`), sliding feet (`feet`) and skin through clothes (`layers`); then `section vrm-export`. Shots: `section read-timing`; compare motion across cuts with `cuts`. Generated, scanned or downloaded models: run `intake`, then `section mesh-intake`. A prop made of parts: write JSON for `make` (`section part-kit`), not a script. Before Godot or Roblox: `engine`. Load only the failing step.

Inspect read-only. Edit an authorized copy with unknown scripts disabled. Change one condition; reopen and inspect at delivery size and on adjacent frames. Export alone is not an engine check. Report action, observation and evidence; mark manual advice `untested`.

Maintain the [library](references/workshop-index.md) in English. Record source revisions separately from experiments and renders. Test English and German queries plus a nearby fault. Ship source, not scenes.

Starter entries: [seam](references/quick/mirror-seam.md) · [face](references/quick/face-shadow.md) · [90s anime](references/quick/anime-90s.md) · [Godot](references/quick/godot-export.md) · [outline](references/quick/outline-distance.md) · [metal](references/quick/metal-plastic.md). Lookup data: [focused index](references/quick/catalog.json), [cards](assets/route-cards.json), [subjects](assets/production-subjects.tsv). [Field cards](references/field-cards.md) · [MIT license](references/LICENSE.md).
