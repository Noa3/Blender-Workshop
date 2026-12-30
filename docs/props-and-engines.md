# Props from parts, and checks before an engine

Version 3.9 adds the commands `make` and `engine` and four topics: `part-kit`, `godot-names`, `roblox-limits` and `curves-to-cards`. The idea comes from [pull request 2](https://github.com/Noa3/Blender-Workshop/pull/2), which offered a model builder with ready-made models and an engine check. The parts worth keeping were written anew on 3.8. Run the `workshop.py` commands from `skills/blender-workshop`.

## Where to start

- **A stool, a lamp, a crate, a stall.** `python3 scripts/workshop.py section part-kit`: copy the stool, change the parts, run `make`.
- **Something is missing or falls through the floor in Godot.** `engine godot model.glb`, then `section godot-names`.
- **A hat, a coat or a character for Roblox.** `engine roblox model.glb --kind rigid`, `layered` or `body`.
- **The hair is gone in the GLB.** `section curves-to-cards`.

## What was measured

The shapes have volumes that can be calculated, so the right answer is known. The checks passed on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1. The third script breaks the code in 82 places; each fault is noticed. Run them from the root of the repository.

```sh
python3 docs/evidence/part_checks.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/hair_card_checks.py
python3 docs/evidence/part_faults.py
```

| Question | Observation | Limit |
|---|---|---|
| Are the shapes right? | Nine solids within 0.1% of the calculated volume, closed, faces outward, also mirrored copies and pipes with sharp corners. | Straight and round shapes; the bevel only between two bounds. |
| Does a picture keep its size? | Yes, and it is never mirrored, also not on mirrored copies. A first draft was wrong twice: plates kept the coordinates of the curve they were filled from, and every ball had those of a ball of 2 m. | A ball stretches the picture a little. |
| Is flicker found? | An overlap of 2,000 cm² was reported as 2,000 cm². Tilted planes are found too. Faces against each other and parts 3 mm apart stay quiet. | Flat faces in one plane, at most 1 mm apart. Undersides on the floor are left out, one plain color is only a note. |
| Are wrong drawings refused? | 25 wrong descriptions are named, among them crossing outlines, holes at the edge, pipes that turn back and unreadable pictures. Old results and the pictures of materials are kept. | A smooth curve may still cross itself between its points. |
| How long is a description? | A lantern of 11 parts 1.7 kB, a barrel 1.3 kB, a sword 1.1 kB, a market stall of 43 parts 2.6 kB. About 3 seconds each with the picture. | One computer, CPU only. |
| What does Godot do with names? | 20 objects, 11 empties, 11 mesh names, 3 materials and 8 animations went through Godot 4.8. `Front_Wheel` became a vehicle wheel, `Bicycle` repeats, the mesh name `Data_col` adds a collision body to an object with a harmless name. | Godot 4.8 with default import settings. |
| Does hair arrive in a GLB? | No. *Hair Curves* became an empty, without a warning. As cards 100 of 800 strands gave 1,000 triangles, all facing outward on a turned and stretched head. | A test head, no finished hairstyle. |
| Which cut-out value reaches Godot? | 0.5 after a *Round* node, drawn from both sides. | Godot 4.8. |

## Not taken over from the pull request

| Part | Reason |
|---|---|
| Ready-made models (house, car, tree and others) | They were rebuilt and looked at: several have visible faults. A description of parts covers more and can be corrected. |
| People, hair styles, beards, rig | A download of 13 MB and a second way beside `human-production`; not checked here. |
| Forty materials and woven cloth | `texture-real-size` and the material topics are here already, and node patterns do not survive a GLB. |
| Installer | The skill managers of Hermes, Claude Code and Codex install it, and the lookup runs from a plain download. |
| Search for Blender | Here already since 3.4. |
| Unity check | It asked for bone names, image sizes and LOD names without a run in Unity; `unity-export` is here. |

## Not run

No upload to Roblox and no import into Roblox Studio: `engine roblox` compares with the published pages, read on 2026-12-30. Holes, bounding boxes and attachments are not part of it. No finished game level from these props.
