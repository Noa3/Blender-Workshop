# Read the workshop or run a local exercise

Start with the [field cards](field-cards.md) or the [library](workshop-index.md). To use a card in another chat tool, copy it as text and describe the brief and the tools that are actually available. A response without scene evidence should say `untested`.

## Offline commands

Run these from the installed skill directory, or from `skills/blender-workshop/` in a checkout. From any other folder give the full path of `scripts/workshop.py`; the `workshop.py` commands in the answers then carry it too. Lookup, `spec`, `fit` and `engine` use Python 3.9+ and only the standard library. On Windows type `python` or `py` instead of `python3`. They do not open Blender, modify scenes, install anything or contact a service. `caps`, `keys`, `orbit`, `strain`, `cuts`, `grid`, `intake`, `layers`, `feet`, `make` and `fit --overlay` explicitly start a local Blender process. Use a trusted executable and scene. None saves the scene; `grid` and `fit --overlay` write the one new PNG you name, `make` the picture and the model. Blender is taken from `PATH`, then from the folder of the official Windows or macOS installer, newest version first; `--exe` names another one. The subprocess receives a limited runtime environment, not an activated Python environment. If your distribution depends on additional paths, compare `caps` with a clean terminal before concluding a renderer is missing.

No Python on the computer: the official Blender builds contain one that runs all these commands. Windows: `C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe`. macOS: `/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13`. Adapt the version numbers (`python3.11` in Blender 4.5) and use the same path for the commands that answers suggest. The longer shell blocks further down use `$(...)` and `\` at the line end; on Windows run them in Git Bash.

In the Codex sandbox on Linux a Blender from the distribution's packages finishes its work but never quits, because PulseAudio is blocked there. The commands above switch sound off. Start your own background runs with `ALSOFT_DRIVERS=null blender -b ...`. The official builds of 4.5.18 and 5.2.6 quit normally.

For a character use [the production sequence](figure-workflows.md#avatar-production). `python3 scripts/workshop.py fit fit.json` checks a [landmark table](figure-workflows.md#avatar-fit). `python3 scripts/workshop.py keys scene.blend Face --key jawOpen --json` checks [isolated movement](figure-workflows.md#avatar-keys) with the NumPy supplied by Blender. `python3 scripts/workshop.py orbit scene.blend Face --json` checks [world-space drift](figure-workflows.md#avatar-orbit) while moving the camera at a single frame. Compare [rendered angles](figure-workflows.md#avatar-review) separately. These are local checks, not approval of the model.

For moving characters and shots, `strain scene.blend Skirt` finds [stretched or collapsed surface and abrupt frames](figure-workflows.md#pose-strain), `cuts scene.blend Hero` compares [direction and speed across camera cuts](production.md#cut-match), and `grid drawing.png --out drawing-grid.png` prints [source-pixel coordinates](figure-workflows.md#avatar-grid) for `fit`. `fit fit.json --overlay over.png --images drawing.png render.png` lays the lines of the drawing over the render. `layers scene.blend Body Shirt --frames 1 8` finds [skin that comes through its cover](figure-workflows.md#cover-check). `feet walk.glb` measures [whether planted feet slide and how fast a walk in place has to travel](motion.md#planted-foot). Exit 0 means nothing was flagged, 1 means look at the reported place, 2 means the check could not run and says why.

`make stool.json --sheet stool.png --out stool.glb` builds [a prop from a list of parts](modeling.md#part-kit), shows it from four sides and names flickering surfaces, loose parts and open edges. `engine godot model.glb` finds [names that Godot reads as import hints](game-assets.md#godot-names), `engine roblox model.glb --kind body` compares with [the published limits of Roblox](game-assets.md#roblox-limits). Both use the exit codes above.

For a generated, scanned or downloaded model, `intake model.glb` names [open rims, flipped faces, hidden shells, crumbs, unused transparency and vertices without a bone](modeling.md#mesh-intake) and says where to look. It reads the stored meshes of the active scene without modifiers and lists what it left out. It also reads .gltf, .obj, .fbx and .blend, uses the same exit codes and changes nothing. A model file can carry anything its author put in; use files from people you trust.

```sh
python3 scripts/workshop.py find -- 'Schatten springt beim Kopfdrehen'
python3 scripts/workshop.py find --style anime-90s --target godot -- '90s anime character for the game camera'
python3 scripts/workshop.py section --engine cycles face-shadow-controls
python3 scripts/workshop.py style anime-90s --seen godot-export
python3 scripts/workshop.py find --profile cinematic -- 'delivery budget'
python3 scripts/workshop.py find --target godot --seen godot-export -- 'outline disappears when zooming out'
python3 scripts/workshop.py list
python3 scripts/workshop.py subject horse
python3 scripts/workshop.py step procedural
python3 scripts/workshop.py card game --mode inspect --json
python3 scripts/workshop.py check templates/handoff.json
```

`subject` still prints a matching chapter link and acceptance check. Search without a query to list older topics, or run `section horses` to read the section for that subject ID. `find` matches German/English names and symptoms. A recognized multiword symptom outranks a style mention in the same brief. Unknown wording returns up to three *closest topics* by text similarity instead of an answer; open the fitting one with `section ID` or rephrase. `style NAME` returns a compact look card and skips IDs passed with `--seen`. `find --help` lists the style, [delivery profile](production.md#production-profiles), target, engine and Blender release filters; pass the same relevant filters to `section`. Unity's URP/HDRP and Godot's Compatibility/Forward+/Mobile narrow `--target game` to their own runtime. A Blender renderer can still describe authoring for a separate game target. Use `--` before a quoted free-text query if it might begin with a hyphen.

`section ID` reads the actual text by focused ID, subject ID or legacy anchor. Older long sections return their lead plus child IDs at heading boundaries. If the entire ID list does not fit, copy the printed `--page` command to see the next IDs without repeating the lead. `--budget` is a soft character limit: a complete recipe can exceed it rather than lose its test. `--seen ID` (repeatable) skips already read entries and their aliases in this task; it stores nothing on disk.

The [short Markdown atlas](production-atlas.md) opens one quick entry without Python. A single-file or link-only loader is a starter, not the full archive: copy/install the complete skill folder for all chapters, cross-references and lab scripts. `check` validates a handoff record and its local evidence paths, not the quality or origin of the evidence. For `observed` use `inspect` or `edit` mode with a real, nonempty evidence file relative to the report. Keep `untested` if the scene was not checked.

## Optional Blender labs

The [lab notebook](lab-notebook.md) describes the study controls and what was measured. Run a generator only when you want to create a local study. It is separate from installation. Work in a fresh background process and point output at a new directory. Do not load a user's open scene into a generator. The older exercises were developed in Blender 4.5.9 LTS; check each recipe for the tested release. Some rendering tests require a working Cycles or EEVEE graphics setup.

For a lightweight modeling check, compare welded and unwelded instances in memory:

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python scripts/mirror_seam.py -- compare
```

Expected: `MIRROR_SEAM` with measurements for three variants. Judge seam vertices, not just whether the front camera hides a gap.

### Tide Register

Build the animated gauge locally to try both UV placement and pivot motion. No textures, add-ons or scene files need to be downloaded. Run both commands in separate Blender processes:

```sh
OUT=$(mktemp -d)
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python scripts/build_tide_register.py -- "$OUT/Tide-Register.blend"
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python scripts/check_tide_register.py -- "$OUT/Tide-Register.blend"
```

The second run should print `TIDE_CHECK` with motion and baked-texel readings. Open the generated scene and compare frames 10 and 34: the print should follow the needle and the needle should stay on its spindle. Those two frames do not prove that the loop plays smoothly; check playback separately.

### Using the Blender Python module

If you already have a separate Python environment with Blender's `bpy` 4.5.9 package, you can run the same scripts with that interpreter. For example, set `PY` to its Python executable, then run `"$PY" -IB scripts/mirror_seam.py compare`. Do not confuse Blender’s Python environment with the standard-library topic finder. The [first labs](lab-notebook.md#chapter-first-labs) document setup and output checks for the larger exercises.
