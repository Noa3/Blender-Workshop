# Read the workshop, build a model or run a local exercise

Start with the [field cards](field-cards.md) or the [library](workshop-index.md). To use a card in another chat tool, copy it as text and describe the brief and the tools that are actually available. A response without scene evidence should say `untested`.

## Build a finished model in one command

Use this first when the job is "make a model". It replaces hand-written bmesh/bpy code: presets and parts come out beveled or subdivided, smooth-shaded, with real materials, standing on z = 0, and are measured at the end. Z up, metres, figures look along -Y (Blender front view, glTF).

<a name="forge-make"></a>
## Make, look once, correct one thing

```sh
python scripts/workshop.py make --list                      # presets, parts, materials (Windows: python or py -3)
python scripts/workshop.py make lantern mat=brass --render out/lantern --export out/lantern.glb
python scripts/workshop.py make humanoid build=slim shirt=silk pants=denim --render out/h --export out/h.glb rig=true
python scripts/workshop.py make my_spec.json
```

Blender is found by itself (PATH, `BLENDER_EXE`, usual install folders on Windows, Linux, macOS); otherwise pass `--exe`. Exit 0 = clean, 1 = the report lists issues, 2 = could not run.

Read the one `FORGE_REPORT` line (size in m, triangles, open edges, floating parts, floor contact). Then open `sheet.png` once: front and side for the silhouette, iso for shape and material. Change one value, run again. Do not rebuild from scratch.

A spec combines presets and parts. Every part takes `loc`, `mat`, optional `bevel` or `finish`, and `mirror: "x"` to weld a half to its twin:

```json
{"make": [{"preset": "table", "mat": "darkwood", "w": 1.6}],
 "parts": [{"kind": "lathe", "name": "vase", "profile": [[0,0],[.06,0],[.09,.12],[.04,.24],[.05,.3]], "loc": [0,0,.78], "mat": "ceramic"}],
 "stage": "warm", "render": "out/scene", "export": "out/scene.glb"}
```

From your own Blender script: `sys.path.insert(0, '<skill>/scripts'); from forge import *`, then `reset(); box(...); stage(); render('out'); report()`.

<a name="forge-humanoid"></a>
## People and avatars

`humanoid` builds a realistic person on the CC0 MakeHuman body (anatomy, hands with fingers, face, feet), not from primitives. The first call downloads about 13 MB once (`workshop.py assets`; raw.githubusercontent.com, no login) into the user cache; offline it falls back to a stylised `mannequin`.

```sh
python scripts/workshop.py make humanoid gender=1 age=34 tone=olive hair=short hair_color=chestnut beard=full shirt=denim pants=wool --render out/p
python scripts/workshop.py make humanoid gender=0 age=24 hair=long hair_color=blond hair_mode=cards rig=true --export out/p.glb
```

Options: `gender` 0..1, `age` in years, `build` (weight) and `muscle` 0..1, `race` (`{"asian":.5,"caucasian":.5}`), `tone` (pale fair olive tan brown dark), `h` height, `hair` (bald buzz short medium long curly), `hair_color` (black darkbrown brown chestnut auburn red blond platinum grey white), `beard` (none stubble short full mustache), `eyes` colour, `shirt` `pants` `shoes` (any fabric or colour), `sleeve` (short long none), `length` (long capri shorts), `clothed=false`, `rig=true`.

What you get: skin with subsurface, pores and darker lips; eyes with iris, limbal ring and clear coat; brows; hair and beard grown on the scalp and face (see below); shirt, trousers and shoes cut from the body surface with planar hems, ease, fold lines and real fabric; optional 163-bone MakeHuman skeleton with its published weights, clothes, shoes and cards inheriting the nearest body weights. Shape the person before dressing it: look at front and side, then close-ups of face, hands and fabric (`--render` writes `sheet.png`; for a close-up call `stage()`, set `bpy.context.scene['forge_frame'] = [x, y, z, size]` and `render()` from your own script). Not covered: teeth and tongue, individual face sculpting (the MakeHuman face targets are not fetched), loose garments such as skirts and coats, cloth simulation. Check the result with `fit`, `keys`, `orbit` and `strain`, and read [human production](figure-workflows.md#human-production) for what goes on top.

<a name="forge-hair"></a>
## Hair and beard: strands for Blender, cards for engines

Two routes from the same grooming (`hair_mode`):

- **strands** (default): Blender hair curves with Principled Hair BSDF (melanin and redness set by `hair_color`), clumped around guide strands, tapered, combed by style and bent by gravity, kept off head and neck by colliders. Use this for renders in Cycles. Stubble is 20,000 hairs of 2 mm; a full beard 16,000.
- **cards**: ribbon meshes along the guide strands with UVs into a generated strand atlas (alpha, colour baked in). This is what an engine can take: a glTF export carries meshes only. Checked on Blender 5.3: exporting strand hair writes empty nodes (`hair`, `beard`, `brow` with no mesh), so a game needs `hair_mode=cards`. Cards are exported as `alphaMode: MASK`, `alphaCutoff: 0.3`, `doubleSided: true`.
- `both` keeps both for a scene that renders and exports.

Engine notes (from the sources below, not tested in Godot here): Godot imports cards as alpha scissor at 0.5; fine strands vanish at that value, so lower the scissor to about 0.15 and turn on Alpha Antialiasing = Alpha To Coverage with MSAA, and keep culling off. A hair-card material in Godot 4.2 lost its Blender Mapping node (issue 93228): write UVs in the mesh, as here, and do not rely on Mapping nodes. Prefer MASK over BLEND to avoid sorting flicker, and reserve BLEND for a sparse outer layer. Budget: 4,000 to 12,000 triangles of cards for mobile or stylised, 18,000 to 45,000 for PC. Hero close-ups: strands, not cards. Sources: [Mint guide](https://docs.mint.gg/guides/blender-particles-hair-curves-grooming-and-real-time-game-export-guide), [HumGen3D export to Godot](https://humgen3d.com/docs/process/export-to-godot), [Godot issue 93228](https://github.com/godotengine/godot/issues/93228).

How to do it by hand, in order: 1. Place roots only where hair grows (hairline about 7 cm above the eye line at the centre, lower at the temples; ears free; beard from the jaw line to below the lower lip, bare lips and nose). 2. Guides first (150 to 600), then children that follow their guide more with length. 3. Length, comb and gravity per style; check silhouette from the side. 4. Colour from melanin and redness, not from a brown RGB. 5. Keep the cards route separate and measure it (triangles, alpha mode) before the engine sees it. Procedural skin, eye and cloth shaders do not survive a glTF export (they export as constants); bake them to textures before delivery.

<a name="forge-textiles"></a>
## Cloth that already looks like cloth

Name the fabric, do not describe it: `cotton denim wool linen silk velvet leather fabric` (and `hair`). Each gets a thread structure at real size (plain weave, twill, knit loops, slub, satin floats, pile), colour that breaks up along the threads, fibre noise, and sheen. Recolour with `mat('denim', color='#7a1f2b')` or `"shirt": "#7a1f2b"` for a plain tint. Close-up hero shots: render at 1024 px or more, since the weave is millimetres wide. Hard surfaces: `steel brushed chrome gold brass copper iron rust paint ceramic plastic rubber glass`.

<a name="forge-engines"></a>
## Engine delivery check

`python3 scripts/workshop.py engine model.glb --target roblox|unity|godot [--kind avatar|accessory|layered|prop]` reads a glTF with no Blender and prints triangles per mesh, bones, textures, then ERROR (the engine rejects it) and WARN lines; exit 1 on any error. Roblox: 20,000 triangles per mesh, 4 bone influences, none on the root, textures up to 2048, R15 `<Part>_Geo` meshes and R15 bone names, body-part budgets (head 4,000, torso 1,750, limbs 1,248), layered clothing 4,000 with `<Name>_InnerCage` and `<Name>_OuterCage` and `_Att` attachments. Unity: Humanoid bone roles present, power-of-two textures, `_LOD0` naming, smoothness is 1 - roughness. Godot: hair as alpha MASK and double sided (not BLEND), names ending in import tags (`-col`, `-noimp`, `-loop` ...), 4 influences, bake procedural nodes first. A glTF is triangulated, so n-gons and watertightness are not checked. Run it on the exported file, fix what it names, run it again.

<a name="forge-limits"></a>
## Limits

Measured with Blender 5.3 as a Python module; written for 4.2 LTS and later. `car` and `tree` are good blockouts, not hero models. Renders use Cycles on the CPU at low samples: judge form and material, not noise. No scene is read or saved except the files you name. Not done yet: baking procedural skin and fabric into texture files for glTF (the export keeps flat colours), an R15-named Roblox export of the humanoid, laces and teeth, and any real import test in Roblox Studio, Unity or Godot.

## Offline commands

Run these from the installed skill directory, or from `skills/blender-workshop/` in a checkout. Lookup, `spec` and `fit` use Python 3.9+ and only the standard library. They do not open Blender, modify scenes, install anything or contact a service. `caps`, `keys`, `orbit`, `strain`, `cuts`, `grid` and `intake` explicitly start a local Blender process. Use a trusted executable and scene. None saves the scene; `grid` writes the one new PNG you name. The subprocess receives a limited runtime environment, not an activated Python environment. If your distribution depends on additional paths, compare `caps` with a clean terminal before concluding a renderer is missing.

For a character use [the production sequence](figure-workflows.md#avatar-production). `python3 scripts/workshop.py fit fit.json` checks a [landmark table](figure-workflows.md#avatar-fit). `python3 scripts/workshop.py keys scene.blend Face --key jawOpen --json` checks [isolated movement](figure-workflows.md#avatar-keys) with the NumPy supplied by Blender. `python3 scripts/workshop.py orbit scene.blend Face --json` checks [world-space drift](figure-workflows.md#avatar-orbit) while moving the camera at a single frame. Compare [rendered angles](figure-workflows.md#avatar-review) separately. These are local checks, not approval of the model.

For moving characters and shots, `strain scene.blend Skirt` finds [stretched or collapsed surface and abrupt frames](figure-workflows.md#pose-strain), `cuts scene.blend Hero` compares [direction and speed across camera cuts](production.md#cut-match), and `grid drawing.png --out drawing-grid.png` prints [source-pixel coordinates](figure-workflows.md#avatar-grid) for `fit`. Exit 0 means nothing was flagged, 1 means look at the reported place, 2 means the check could not run and says why.

For a generated, scanned or downloaded model, `intake model.glb` names [open rims, hidden shells, crumbs, unused transparency and vertices without a bone](modeling.md#mesh-intake) and says where to look. It reads the stored meshes of the active scene without modifiers and lists what it left out. It also reads .gltf, .obj, .fbx and .blend, uses the same exit codes and changes nothing. A model file can carry anything its author put in; use files from people you trust.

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
