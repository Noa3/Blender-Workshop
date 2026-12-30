# Blender Workshop

A skill for Hermes Agent, Claude Code, the Claude app and Codex. Model, shade, animate, and verify Blender scenes. Look up one action and one observable check for the current problem. Load a specific section next only if you need more detail.

[Install and try it](#install-and-try-it) · [What you need](#what-you-need) · [Local lookup](#local-lookup) · [See the Blender showcase](#blender-showcase)

## Install and try it

Pick your program. A skill is a set of instructions and scripts that your agent follows, so look through the source first. Claude Code and Codex fetch it with [Git](https://git-scm.com/downloads), which Windows does not bring along.

### Hermes Agent

Run these in the profile you use for chat:

```sh
hermes skills inspect Noa3/Blender-Workshop/skills/blender-workshop
hermes skills install Noa3/Blender-Workshop/skills/blender-workshop
```

Update with `hermes skills update blender-workshop`. If it answers that Hermes no longer uses skills.sh, run the install command again with `--force`. Call it with `/blender-workshop`.

### Claude Code

```sh
claude plugin marketplace add Noa3/Blender-Workshop
claude plugin install blender-workshop@noa3
```

Start a new session. Update with `claude plugin marketplace update noa3` and then `claude plugin update blender-workshop@noa3`. Call it with `/blender-workshop:blender-workshop`.

### Claude app

Turn on **Code execution and file creation** under **Settings → Capabilities**. Then open **Customize → Plugins**, choose **Add → Add marketplace**, enter `Noa3/Blender-Workshop` and add the plugin. A chat in the cloud can look things up but has no access to the Blender on your computer; use Claude Code for that. (These steps follow Anthropic's documentation and were not tried here.)

### Codex

```sh
codex plugin marketplace add Noa3/Blender-Workshop
codex plugin add blender-workshop@noa3
```

Start a new session. Update with `codex plugin marketplace upgrade noa3`. Call it with `$blender-workshop:blender-workshop`. Commands that start Blender may ask for permission.

### Other agents

Copy the folder `skills/blender-workshop` to where your agent looks for skills, for example `~/.agents/skills/`. Use one way per program, or the skill appears twice.

### Try it

Describe your problem in a new chat. The agent picks the skill by itself, or you call it by name:

```text
Use blender-workshop: Plants from my Geometry Nodes setup are scattered on a path. No Blender tools are available. Give me one action and one check.
```

Expected: choose `procedural`, preview the placement mask before instancing, and check that it excludes the path but includes the planting bed. This is guidance, not a verified Blender edit.

## What you need

The skill works on Windows, macOS and Linux.

| | Needed for | Notes |
|---|---|---|
| **Python 3.9 or newer** | the lookup and all commands below | No packages to install. |
| **Blender** | `caps`, `keys`, `orbit`, `strain`, `cuts`, `grid`, `intake`, `layers`, `feet`, `make`, `fit --overlay` and the scripts to paste | Found on `PATH` or where the official installer puts it. Elsewhere, pass `--exe` with the path. |

**Install Python if it is missing:**

- **Windows:** get it from [python.org](https://www.python.org/downloads/) or the Microsoft Store. Then type `python` (or `py`) wherever an example says `python3`.
- **macOS:** run `xcode-select --install`, or use [python.org](https://www.python.org/downloads/). The command is `python3`.
- **Linux:** it is usually there. The command is `python3`.

**Or use the Python inside Blender.** The official builds bring one, so nothing else has to be installed. Get the files with `git clone https://github.com/Noa3/Blender-Workshop.git` or *Code → Download ZIP*, open a terminal in the folder `skills/blender-workshop` and run:

```powershell
# Windows, PowerShell
& "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" scripts/workshop.py find -- 'measure girth'
```

```sh
# macOS
/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 scripts/workshop.py find -- 'measure girth'
```

The answer starts with `Section: tape-girth`. Two things to adapt:

- **Another Blender version:** change both version numbers in the path. On a Mac the last part differs too, for example `python3.11` in Blender 4.5; look into the `bin` folder.
- **Follow-up commands:** answers suggest commands that begin with `python` or `python3`. Put the long path in its place.

If Windows PowerShell 5.1 shows `â†’` or `Ã¼` in text that you pipe or save, run `[Console]::OutputEncoding = [Text.Encoding]::UTF8` first. The answers are always UTF-8.

Every change to the scripts is [tested on all three systems](https://github.com/Noa3/Blender-Workshop/actions/workflows/platforms.yml) with Blender 5.3.1. Macs with an Intel processor are not part of that test.

## Local lookup

In a checkout (`git clone https://github.com/Noa3/Blender-Workshop.git`) or the complete installed skill folder, from the repository root:

```sh
cd skills/blender-workshop
python3 scripts/workshop.py find -- 'Is this Mirror seam welded?'
python3 scripts/workshop.py find --style anime-90s --target godot -- '90s anime character for the game camera'
python3 scripts/workshop.py section --target godot godot-export
python3 scripts/workshop.py style anime-90s
python3 scripts/workshop.py find --profile cinematic -- 'delivery budget'
python3 scripts/workshop.py find --target godot --seen godot-export -- 'outline disappears when zooming out'
python3 scripts/workshop.py caps            # what the installed Blender offers; prints the --blender filter
python3 scripts/workshop.py spec part.json  # check an asset spec before modelling
```

`style NAME` gives the look's key decisions and one acceptance check. `--profile` sets a delivery budget, not a visual style. The first answer above tells you how to rule out two touching but open halves. The combined brief adds a target-camera test; the last query diagnoses a specific failure without reopening the export guide. Without Python, open the [short atlas](skills/blender-workshop/references/production-atlas.md). `caps` probes the installed build (engine ids, compositor, modifier-input API, nodes) because 4.5 LTS and 5.x differ under several recipes; `spec` validates a build spec with per-part provenance. `step`, `card`, `subject` and `check` are retained. See [the benchmark and migration guide](docs/retrieval-benchmark.md) to reproduce the before/after and isolated install.

### People and clothing

From `skills/blender-workshop`, choose **one** starting point. These are English instructions, not a generator or a model download. There is no default era or region.

```sh
python3 scripts/workshop.py section human-production
python3 scripts/workshop.py find -- 'fit body to photos'
python3 scripts/workshop.py find -- 'Jacke über Hemd'
python3 scripts/workshop.py find -- 'trousers clip when sitting'
python3 scripts/workshop.py find --seen garment-motion-check -- 'trousers clip when sitting'
```

The last command returns pointers instead of repeating the check. See the [workflow, sources and Blender checks](docs/human-workflow.md) or [browse by task](skills/blender-workshop/references/workshop-index.md).

### Working from character drawings

Start with `python3 scripts/workshop.py section avatar-production` in the skill folder. The [avatar workflow](skills/blender-workshop/references/figure-workflows.md#avatar-production) separates the full figure from the face, then brings them back together in motion. For a specific failure try `python3 scripts/workshop.py find -- 'hair looks like a cape'`. To compare two builds or assistants, use the [blind review exercise](docs/avatar-review.md).

- `python3 scripts/workshop.py fit fit.json` compares **manually marked** image points at a common scale. The [worked example](skills/blender-workshop/references/figure-workflows.md#avatar-fit) deliberately misses its fringe target by 6 mm. The command returns 1, not a false pass.
- `python3 scripts/workshop.py keys take.blend Face --arkit` opens a **trusted local scene** in a separate Blender process with automatic script execution disabled. Replace `Face` with the visible mesh object's name. Blender with NumPy is required for this optional command. Use `--key jawOpen` instead of `--arkit` to inspect one channel, and `--json` for per-weight measurements. The process never saves the scene. [What this checks and what needs a render](skills/blender-workshop/references/figure-workflows.md#avatar-keys).
- `python3 scripts/workshop.py orbit take.blend Face --json` checks whether the evaluated mesh moves when only the camera turns. Use a trusted local scene with a free camera and Blender with NumPy. [Setup and limits](skills/blender-workshop/references/figure-workflows.md#avatar-orbit).

For a single drawing, a sheet or a turn video, start with [reference choices](skills/blender-workshop/references/figure-workflows.md#avatar-sources). Try `python3 scripts/workshop.py find -- 'anime character turnaround'` to [review the weakest angle](skills/blender-workshop/references/figure-workflows.md#avatar-review). A stable mesh can still look wrong in profile.

### Shots and characters in motion

```sh
python3 scripts/workshop.py strain take.blend Skirt     # frames where the surface stretches, collapses or pops
python3 scripts/workshop.py cuts take.blend Hero        # does the movement continue across each camera cut?
python3 scripts/workshop.py feet walk.glb               # do planted feet slide, and how fast does this walk travel?
python3 scripts/workshop.py grid front.png --out front-grid.png   # read source-pixel coordinates for fit
python3 scripts/workshop.py section read-timing         # give the viewer one thing to understand at a time
```

`strain`, `cuts` and `feet` open a **trusted local scene** in a separate Blender process and never save it; `feet` also reads .glb, .gltf and .fbx. `grid` writes only the new PNG you name. All four need Blender with NumPy. They point at a frame to look at; they do not judge the look. New topics also cover the drawn turn angle, resizing a rig, expression switches, boiling lines, beats on markers, layered 2.5D, control passes for video models and interpolation. See [examples, measurements and sources](docs/shot-workflow.md). Scripts for switching between IK and FK without a jump and for limbs that spin between two keys are in `section ik-fk-switch` and `section rotation-flip`; [what was measured](docs/motion-workflow.md).

If `find` has no exact match, it now lists up to three close topics instead of stopping. Open the fitting one with `section ID`.

### Props from a short description

```sh
python3 scripts/workshop.py make stool.json --sheet stool.png --out stool.glb   # build it, look at it, check it
python3 scripts/workshop.py engine godot stool.glb      # names that Godot would turn into something else
python3 scripts/workshop.py engine roblox hat.glb --kind rigid   # published limits for triangles, bones, images and names
python3 scripts/workshop.py section part-kit            # all shapes and keys, with a stool to copy
```

`make` builds furniture, tools, lamps or crates from a JSON list of parts, so the agent writes one or two kilobytes instead of a Blender script. It draws one picture with four views and names surfaces that will flicker, parts that hang in the air and open edges. It writes only the files you name. `engine` reads a .glb or .gltf without Blender. See [what was measured and what is left out](docs/props-and-engines.md).

### Generated, scanned and downloaded models

```sh
python3 scripts/workshop.py intake model.glb            # hidden faults and where to look; also .gltf .obj .fbx .blend
python3 scripts/workshop.py section mesh-rebuild        # new topology without losing the look
python3 scripts/workshop.py find -- 'sleeve stays behind when the arm bends'
python3 scripts/workshop.py section web-viewer          # why the same GLB looks different in three.js or Babylon.js
```

`intake` opens the file in a separate Blender process and changes nothing. It names open rims, doubled surfaces, flipped faces, hidden shells, crumbs, transparency that is not connected and vertices that follow no bone. It cannot tell whether the model looks right. Further topics cover photo scans, Gaussian splats, real terrain, panoramas, rooms people can walk through, solved cameras and focus in a mirror. See [what was measured, with which version, and the sources](docs/outside-assets.md).

### Bodies that bend and blink

```sh
python3 scripts/workshop.py section twist-bones         # keep wrist and shoulder thick when they turn
python3 scripts/workshop.py section blink-mix           # blink during a smile without pushing the lid too far
python3 scripts/workshop.py section tape-girth          # bust, waist and hip of the posed mesh
python3 scripts/workshop.py section parametric-body     # choose a base body and know what its license allows
```

The first three contain short scripts to paste into Blender. See [what was measured and what was not run](docs/body-workflow.md).

### Repair a generated character and dress it

```sh
python3 scripts/workshop.py layers game.blend Body Shirt Jacket --frames 1 8 16   # does skin come through the clothes?
python3 scripts/workshop.py fit fit.json --overlay over.png --images front.png render.png   # lines of the drawing over the render
python3 scripts/workshop.py section stray-color         # skin color smeared into the hair
python3 scripts/workshop.py section carry-expressions   # keep the expressions after a new topology
```

`layers` opens a **trusted local file** and changes nothing; `--overlay` writes only the new PNG you name. Further topics: shadows of removed clothes, jagged outlines, a part from its front and side outline, and two expressions that fold together. See [measurements, sources and what was left out](docs/repair-workflow.md).

### Take a figure into a live program

```sh
python3 scripts/workshop.py section vrm-export          # leave Blender as VRM with the right bones, size and direction
python3 scripts/workshop.py section soft-vrm            # MToon without white shadows and solid lashes
python3 scripts/workshop.py section vrm-spring-chain    # hair and ribbons that swing to the last link
python3 scripts/workshop.py section avatar-receivers    # which file and which face keys a program wants
```

All four contain short scripts and need the free [VRM add-on](https://extensions.blender.org/add-ons/vrm/). See [what was measured and which programs were not run](docs/vrm-workflow.md).

### Make a street or landscape look real

```sh
python3 scripts/workshop.py section outdoor-air         # haze that does not swallow the sun, shadows, size of giants
python3 scripts/workshop.py section wet-ground          # puddles in the low spots, streaks between them
python3 scripts/workshop.py section window-rooms        # rooms behind windows without building them
python3 scripts/workshop.py section tile-repeat         # the same stain no longer comes back in a row
```

`water-depth` colors water by its real depth, `ground-tracks` keeps footprints in snow. All but the last contain short scripts to paste into Blender. See [what was measured and which ideas were left out](docs/scene-look.md).

### What's included

- A [workshop library](skills/blender-workshop/references/workshop-index.md) with workflows for modeling, texturing and UVs, Geometry Nodes, animation, rigging, rendering, and delivery.
- A [production atlas](skills/blender-workshop/references/production-atlas.md) with checks for specific subjects, plus an offline topic finder that runs on standard Python.
- The [creator notebook](skills/blender-workshop/references/learning-notebook.md#channel-register), [video study notes](skills/blender-workshop/references/library/video-studies.md#video-study-notes-01), and source links. The notes distinguish narration, sampled previews, written descriptions, and original workshop experiments.
- [Optional local lab scripts](skills/blender-workshop/references/portable-use.md) you can run separately with Blender, including a build-and-check exercise for the Tide Register gauge.
- [Production examples and proof](docs/production-research.md): an original courier in Blender and Godot, an independent head/light shadow control, and a same-object Cycles material diagnostic. Each includes editable generators, comparison images and measured controls. These examples and images live in the repository, outside the skill install.

**No `.blend` scenes are downloaded or installed.** The skill contains documentation, reference data, and Python source. It installs no Blender add-on and runs no lab automatically. Optional labs create their fixtures locally when you run them, rather than fetching project files. The preview images below stay in the repository, outside the skill download.

## Blender showcase

Three original workshop stills rendered in Blender Cycles. They illustrate the techniques covered by the guide; the editable scenes are not part of the public release.

### Night Current — Jellyfish

![An amber jellyfish with a translucent bell and fine trailing tentacles in deep blue water](docs/showcase/night-current.webp)

**Organic modeling and translucency.** The backlight keeps the folds visible through the bell and separates the fine tentacles from the blue water.

### Last Dispatch at Lumen Quay — Tram terminus

![A red tram under a glass station canopy, with a seated reader and warm lights reflected on the wet platform](docs/showcase/last-dispatch-at-lumen-quay.webp)

**Scene composition and wet materials.** The roof ribs lead toward the tram, and the warm pools of light make the platform read as wet without hiding the destination sign.

### Meridian No. 04 — Compass-style navigator

![A brass navigator with a teal dial, red needle, crisp graduations, and a knurled rim](docs/showcase/meridian-no-04.webp)

**Hard-surface modeling and product lighting.** The red needle leads the eye across the dial, while the edge light shows the case profile and knurling without washing out the graduations.

## Find it in the Hermes Skills Hub

Add the GitHub repo as a search source (a tap), then search by name:

```sh
hermes skills tap add Noa3/Blender-Workshop
hermes skills search blender-workshop --source github
```

Adding the tap is optional. If search does not return the skill yet, the exact install command above still works.

You can read the [field cards](skills/blender-workshop/references/field-cards.md) on GitHub without any agent.

Original workshop by Noa3. [MIT license](skills/blender-workshop/references/LICENSE.md).
