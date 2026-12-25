# Blender Workshop for Hermes Agent

Model, shade, animate, and verify Blender scenes. Look up one action and one observable check for the current problem. Load a specific section next only if you need more detail.

[Install and try it](#install-and-try-it) · [Local lookup](#local-lookup) · [See the Blender showcase](#blender-showcase)

## Install and try it

Works on Windows, Linux and macOS with Python 3.9+ and nothing else. Download the repository (green **Code** button, then *Download ZIP*, or `git clone`) and run the installer from inside it. Windows: `python` or `py -3`; Linux and macOS: `python3`.

```sh
python tools/install.py                    # Hermes: ~/.hermes/skills (Windows: %USERPROFILE%\.hermes\skills)
python tools/install.py --target claude    # or --target codex, or --dest <skills folder>
```

On a PC without a checkout, save [`tools/install.py`](tools/install.py) alone and run it: it downloads the repository zip itself (one request, no GitHub login), copies the skill, runs two lookups to prove it works and says whether Blender was found.

The Hermes hub command also works, but it reads every file through the GitHub API, which allows only 60 requests an hour without a token, so on a fresh PC it can stop half way. If it does, use the installer above or set `GITHUB_TOKEN`.

```sh
hermes skills inspect Noa3/Blender-Workshop/skills/blender-workshop
hermes skills install Noa3/Blender-Workshop/skills/blender-workshop
```

Blender is found automatically: `--exe`, then `BLENDER_EXE`, then `PATH`, then the usual install folders (Program Files and Steam libraries on Windows, `/opt`, `/snap`, `~/blender*` on Linux, `/Applications` on macOS). Output is forced to UTF-8, so a Windows console no longer fails on arrows or umlauts.

In a new chat, try:

```text
/blender-workshop Make a slim person in a denim shirt and wool trousers, render it and export a GLB.
/blender-workshop Plants from my Geometry Nodes setup are scattered on a path. No Blender tools are available. Give me one action and one check.
```

The second prompt expects `procedural`: preview the placement mask before instancing and check that it excludes the path but includes the planting bed. That is guidance, not a verified Blender edit.

## Make a model in one command

```sh
python scripts/workshop.py make --list                    # 12 presets, 9 parts, 40+ materials
python scripts/workshop.py make humanoid build=slim shirt=silk pants=denim rig=true --render out/h --export out/h.glb
python scripts/workshop.py make lantern mat=brass --render out/lantern
python scripts/workshop.py make spec.json                 # presets and parts combined
```

The model comes out beveled or subdivided, smooth-shaded, with real materials (cotton, denim, wool, linen, silk and velvet have a thread structure at real size), standing on the floor and measured: one `FORGE_REPORT` line with size, triangles, open edges and floating parts. `--render` writes front, iso, side and top views plus a contact sheet. The LLM writes one command or a few lines of JSON instead of hundreds of lines of Blender code, looks once and corrects one value. See [the builder guide](skills/blender-workshop/references/portable-use.md#forge-make). `car` and `tree` are blockouts; `humanoid` is a clean stylised base to dress, not a finished character.

## Local lookup

In this checkout (or the complete installed skill folder), use Python 3.9+ with no extra dependencies. The examples say `python3`; on Windows use `python` or `py -3`. From the repository root:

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
python3 scripts/workshop.py grid front.png --out front-grid.png   # read source-pixel coordinates for fit
python3 scripts/workshop.py section read-timing         # give the viewer one thing to understand at a time
```

`strain` and `cuts` open a **trusted local scene** in a separate Blender process and never save it. `grid` writes only the new PNG you name. All three need Blender with NumPy. They point at a frame to look at; they do not judge the look. New topics also cover the drawn turn angle, resizing a rig, expression switches, boiling lines, beats on markers, layered 2.5D, control passes for video models and interpolation. See [examples, measurements and sources](docs/shot-workflow.md).

If `find` has no exact match, it now lists up to three close topics instead of stopping. Open the fitting one with `section ID`.

### Generated, scanned and downloaded models

```sh
python3 scripts/workshop.py intake model.glb            # hidden faults and where to look; also .gltf .obj .fbx .blend
python3 scripts/workshop.py section mesh-rebuild        # new topology without losing the look
python3 scripts/workshop.py find -- 'sleeve stays behind when the arm bends'
python3 scripts/workshop.py section web-viewer          # why the same GLB looks different in three.js or Babylon.js
```

`intake` opens the file in a separate Blender process and changes nothing. It names open rims, doubled surfaces, hidden shells, crumbs, transparency that is not connected and vertices that follow no bone. It cannot tell whether the model looks right. Further topics cover photo scans, Gaussian splats, real terrain, panoramas, rooms people can walk through, solved cameras and focus in a mirror. See [what was measured, with which version, and the sources](docs/outside-assets.md).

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

## Find it in the Skills Hub

Add the GitHub repo as a search source (a tap), then search by name:

```sh
hermes skills tap add Noa3/Blender-Workshop
hermes skills search blender-workshop --source github
```

Adding the tap is optional. If search does not return the skill yet, the exact install command above still works. The skill also has a [public listing on skills.sh](https://skills.sh/noa3/blender-workshop/blender-workshop).

You can read the [field cards](skills/blender-workshop/references/field-cards.md) on GitHub without using Hermes.

Original workshop by Noa3. [MIT license](skills/blender-workshop/references/LICENSE.md).
