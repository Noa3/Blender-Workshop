# Workshop retrieval and production handoff

## Current checkpoint: 3.9.0 — props from parts, checks for Godot and Roblox

Two commands and four topics. `make` builds a prop from a JSON list of parts, draws four views and names flicker, loose parts and open edges (`part-kit`). `engine` checks a GLB without Blender against the name rules of Godot and the published limits of Roblox (`godot-names`, `roblox-limits`). `curves-to-cards` brings hair curves into a GLB. The useful ideas of pull request 2 were written anew; its ready-made models, people and installer were left out. `docs/evidence/part_checks.py` and `hair_card_checks.py` run on Blender 4.5.18, 5.2.6 and 5.3.1, `part_faults.py` breaks the code in 82 places. The bundle stays at 50 files. Not run: an upload to Roblox. See [measurements and selection](props-and-engines.md).

## 3.8.0 — outdoor scenes and streets

Six topics, `outdoor-air`, `wet-ground`, `water-depth`, `tile-repeat`, `window-rooms` and `ground-tracks`, and the entry `light-shafts` for a chapter that was hard to find. They come from twenty picture cards on realistic 3D games; eight of the cards were here already, four were left out. `docs/evidence/look_checks.py` runs the printed code on Blender 4.5.18, 5.2.6 and 5.3.1, `docs/evidence/look_faults.py` breaks it in 40 places. The bundle stays at 50 files. Not run: a game engine, a real foot in the snow, all six in one finished scene. See [measurements and selection](scene-look.md).

## 3.7.0 — planted feet, IK and FK, flipped rotations

Three topics, `planted-foot`, `ik-fk-switch` and `rotation-flip`. The new command `feet` follows the soles of a .blend, .glb or .fbx, tells sliding from rolling and prints the speed at which a walk in place has to travel. `intake` now finds flipped faces. Shorter additions went to `avatar-sources`, `avatar-hair`, `human-retarget`, `mesh-intake` and `pose-strain`. The bundle stays at 50 files.

The questions come from [an agent skill without a license](https://github.com/kinithehound/character-modeling-skill.md/tree/0a03b064e46c3f1326985c26892fc2d5fbeffecc); no text or code of it is used. `docs/evidence/motion_checks.py` runs the printed code on Blender 4.5.18, 5.2.6 and 5.3.1, `docs/evidence/motion_faults.py` breaks it and the commands in 37 places. Reviewers refused two drafts: a turn on the heel counted as sliding, then a turning foot that skids counted as standing; a correct 30 fps GLB was refused; a foot with two constraints was switched by half; keys of a second object in the same action stayed broken without a word. These cases are checked now. Not run: stairs, moving platforms, a retargeted recording, playback in an engine. See [measurements and selection](motion-workflow.md).

## 3.6.0 — VRM export and live programs

Three topics, `vrm-export`, `vrm-spring-chain` and `avatar-receivers`; `soft-vrm` now carries code for MToon, and `layered-cutout` a way to take clothes off a drawn figure layer by layer. The VRM add-on reports success for figures with a wrong head, a wrong direction or a wrong size; the printed code stops there. A reviewer refused three drafts: they deleted expressions of the user, left out locked meshes, took curves along, lost transparency or the bones without a word; these cases are checked now. `docs/evidence/vrm_checks.py` runs it on Blender 4.5.18, 5.2.6 and 5.3.1, `docs/evidence/vrm_faults.py` breaks it in 39 places, `docs/evidence/vrm_receiver.mjs` opens the files in three-vrm. Not run: any of the live programs, VRM 0.x, a figure with all 52 face keys. See [measurements and selection](vrm-workflow.md).

## 3.5.0 — repair of generated characters, expressions and layers

Seven topics: `stray-color`, `clothes-shadow`, `jagged-outline`, `outline-loft`, `combination-key`, `carry-expressions` and `cover-check`. The command `layers` finds skin that comes through its cover, in any pose and also in GLB, FBX and OBJ files; `fit --overlay` lays the lines of the drawing over the render. Shorter additions went to `avatar-fit`, `avatar-sources`, `avatar-revision`, `avatar-hair`, `garment-details`, `garment-layers`, `human-reference-fit`, `parametric-body`, `ai-3d-models`, `mesh-intake` and `mesh-rebuild`. The bundle stays at 50 files.

The ideas come from the agent skill [character-3d](https://github.com/CheshireMew/character-3d) and the tutorials it links; code and text are our own. `docs/evidence/repair_checks.py` runs the printed code on Blender 4.5.18, 5.2.6 and 5.3.1, `docs/evidence/repair_faults.py` breaks it in 25 places. The four outfit topics of pull request 1 (`avatar-cut-in-pose`, `avatar-spring-rest`, `avatar-hair-sheet`, `avatar-layer-check`) are part of this release. Not run: the repair of one whole generated character, and `carry-expressions` on a finished face. See [measurements and selection](repair-workflow.md).

## 3.4.0 — Claude Code, the Claude app and Codex

The topics are unchanged. `.claude-plugin/marketplace.json` lets Claude Code, the Claude app and Codex install the skill from this repository. `docs/evidence/agent_checks.py` has Claude Code 2.1.336 and Codex 0.180.0 load it without an account and asks each what it sees; the workflow repeats that on Windows, macOS and Linux.

- **Metadata:** `version` and `author` stood outside `metadata`. Claude Code, Codex and Hermes ignore that, but the validators of the [Agent Skills standard](https://agentskills.io/specification) and of Anthropic refused the file, and uploads to claude.ai follow the same rule. Both accept it now. The description names more subjects, because Claude and Codex choose a skill by it.
- **Codex:** with the skill's own folder as plugin it reported "installed, enabled" and loaded nothing. The plugin is therefore the folder above it.
- **Working folder:** Claude Code and Codex stay in the project, where a printed `python3 scripts/workshop.py ...` led nowhere. Outside the skill folder answers now carry the full path.
- **Codex sandbox on Linux:** Blender 5.3.1 from the Arch packages printed its result and then hung, because the sandbox blocks PulseAudio. The skill's own Blender checks now run without sound and finish.

A reviewer solved three small tasks from an unrelated project folder with nothing but `SKILL.md`. Not tested: a conversation in which Claude or Codex uses the skill for a Blender task (no account was signed in), the steps in the Claude app, and the Codex sandbox on Windows and macOS.

## 3.3.1 — Windows and macOS

The topics are unchanged. `.github/workflows/platforms.yml` installs the official Blender 5.3.1 on Windows Server 2025, macOS 26 (Apple silicon) and Ubuntu 26.04 and runs the whole suite there. Against the 3.3.0 script it showed:

- **Windows:** the lookup stopped with `'charmap' codec can't encode character` as soon as an answer contained an arrow, in 62 of 127 topics. Hermes sets UTF-8 for its own processes; a plain console or another tool does not. The script now always writes UTF-8 with the same line ends as elsewhere.
- **Windows and macOS:** no command found Blender, because the installers leave `PATH` alone. The usual folders are searched now, newest version first, and `--exe` accepts `Blender.app`.
- **Windows:** answers told the reader to run `python3`, which not every installation there has; the [Python documentation](https://docs.python.org/3/using/windows.html) recommends `python` or `py`. They say `python` now.
- **Windows:** `grid` wrote through a link whose target did not exist instead of refusing the name.

With the fixes all 154 tests pass on the three systems; six are skipped on Windows, three on macOS and two on Ubuntu because they need another system or a missing Blender. The Python 3.9.6 of the Xcode tools and the Python inside Blender run the lookup as well, and the README commands for computers without Python are run as printed. The entry grew from 500 to 514 tokens. An independent review before the release found that a closed output stream stopped the lookup and that the README left beginners without the folder and the follow-up commands; both are corrected. Not tested: Macs with an Intel processor, Windows on ARM, Blender from Steam or the Microsoft Store, and the older lab scripts on Windows and macOS.

## 3.3.0 — bodies, twist helpers and blinking

Four topics, `twist-bones`, `blink-mix`, `tape-girth` and `parametric-body`, and additions to `avatar-eye`, `soft-vrm`, `pose-strain` and `human-proportions`. They came out of a study of anime-body 0.2.0; [the workflow](body-workflow.md) lists what was used, what was left out, every measurement with its limit and what was not run. The skill stays at 50 files. The catalog has 127 entries.

The evidence script extracts the printed code from the chapter and runs it on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1 with the same numbers. `docs/evidence/body_faults.py` puts 14 deliberate faults into that code; each makes a named check fail. An independent review before the release found helper names that broke mirrored rigs and a reversed description of `overrideBlink`; both are corrected. One rule of the source did not hold and was corrected: eye keys have to be divided by their sum before the blink scales them, not after.

## 3.2.0 — outside models, places and web viewers

Sixteen topics and one local check, `intake`, for things that were not built in Blender: generated, scanned and downloaded meshes, foreign textures, splats, real terrain, panoramas, solved cameras and pages in three.js or Babylon.js. Content was selected from 20 public repositories and one more that their list points to; [the workflow](outside-assets.md) names revisions, licenses, every measurement with its limit and what was not run. The skill stays at 50 files. The catalog has 123 entries.

Two reviewers checked this version twice, one the code and the lookup, one the text against its sources and against renders of their own. The first round found one blocking, sixteen major and seven minor problems, the second fifteen major and four minor ones, some of them caused by the first corrections. Each was reproduced or checked at the source, and all but two were fixed: a reading of *Cube Projection* came from a wall that stood on its short side in the reviewer's scene, and questions that open a section although they exclude its subject stay a known limit of the lookup. The corrections of the second round were checked with the reviewers' own files and the gates below, not by a third review.

- `intake` missed objects that only a collection instance or a modifier shows, joined shells that touch in one corner, took a real bone named `neutral_bone` for the exporter's placeholder, looked for hidden shells only inside the largest part and named only the first image with unused transparency. A name with a line break could fake a line of the report. The second round added sources that are hidden while their instances are seen, visible meshes that also serve as bone shapes, meshes in other scenes and the placeholder joint after a GLB was saved as .blend. Checking these showed that Blender leaves objects at zero after loading when their monitor icon is off or their collection is excluded, so their size and place were wrong; `intake` now evaluates copies of them in a scratch scene.
- `strain` called a mesh verified when a modifier had replaced its vertices. It now says that it cannot follow them.
- `cuts` averaged all vertices, so a densely meshed part spoke for the whole figure: a hand made a walk look 2.6 times as fast as it was. The center is now weighted by area. A wall that fills the picture is no longer out of frame, and a surface that only passes the corner no longer counts as visible: faces and edges are now cut exactly at the sides of the view.
- Several sections generalized one test scene or left out a condition. The code for solved cameras ignored different focal lengths in X and Y; the evidence script now runs the printed code itself. *Merge by Distance* does not average stored normals, *QuadriFlow* takes open sheets, bake rays start above the new mesh and run inwards, and no shadow reaches a splat as imported. Color differences to a web page are quoted as what they are, ten test colors in one browser.
- License notes for Hunyuan3D 2, HunyuanWorld and Stable Fast 3D name what applies to results, to users and to affiliated companies. The note on MCP for Blender separates what it sends by default from what needs consent.
- Phrases that need context no longer open a section. [The benchmark](retrieval-benchmark.md) lists what remains.

The web comparison also found that Blender 5.2.6 writes a sun of 3 as 1 while Cycles is active. The section says how to avoid it.

Gates: 135 tests in the system Python with Blender 5.3.1. The 49 scan and shot tests also pass on 4.5.18 LTS and 5.2.6 LTS, and so do both evidence scripts that use Blender. The isolated install is `safe`.

## 3.1.0 — shots and moving surfaces

Thirteen focused topics, three local checks (`strain`, `cuts`, `grid`) and suggestions when `find` has no exact match. Content was selected from 20 public repositories; [the shot workflow](shot-workflow.md) lists revisions, licenses, what was used, what was left out and every measurement with its limit. The skill stays at 50 files. The catalog has 107 entries.

Fixed along the way: a failing Blender probe printed the end of its own source instead of the reason. This also affected `keys` and `orbit` in 3.0. All probes now report the exception.

Two independent reviews ran the acceptance commands and their own scenes. The first found two major and twelve minor problems in the draft, the second three major and five minor ones in the corrected version. All were reproduced and fixed, except that five short phrases older than 3.1 still open a wrong section for some everyday questions:

- New listed phrases were too general and hid older answers. Narrowing the named ones was not enough; wording that needs context is now a `hint`, which leads to a suggestion and never opens a section. `tools/replay_lookup.py` measures this with 277 questions.
- `cuts` called a push into a static shot HOLD when the subject stayed centered, and later took a turning mesh for a push. It now reads position from the projected center of the subject and push or pull from lens and distance there. Clip planes are respected, and a run without any measurable cut stops with exit 2.
- `strain`, `cuts` and also the older `orbit` gave a clean result when a driver needed Python, which stays off in the probe. They now name the driver, also behind Geometry Nodes inputs and nested groups. The first version of this check crashed on a Boolean with a collection and on Action constraints.
- `strain` notices a modifier that swaps the visible part, also in a linked mesh. For a linked object it says that it cannot tell.
- `grid` reserves its file name, so a file that appears meanwhile is not replaced, and removes the empty file when it is terminated.
- Six sentences in the new sections claimed too much or cited the wrong upstream file.

Gates: 117 tests in the system Python with Blender 5.3.1. The 31 shot tests also pass on 4.5.18 LTS and 5.2.6 LTS. Both evidence scripts passed on all three versions. The isolated install is `safe`.

## 3.0.0 — people and clothing

See [the workflow, sources and Blender checks](human-workflow.md).

## 2.8.0 — character turnarounds

[Anime Character Studio by ycwdjb599-hub](https://github.com/ycwdjb599-hub/anime-character-studio/tree/3aa91990d03097249467a0c4fd301e08d36badee/skills/anime-character-studio) prompted this study. We reviewed its entry and reference, craft, body and quality guides for the distinction between matching a drawing and holding identity through a turn. These are independently written workshop procedures and a new local diagnostic, not a bundled dependency, preset or port of its scripts. No third-party assets are included. A video is optional; start from approved stills when they suffice.

The six new topics cover source conflicts, a camera-only orbit, in-between views, cheek cross sections, attached strokes and hair, and costume construction. The [review exercise](avatar-review.md) distinguishes sampled geometry from appearance. Blender 5.3.1 ran synthetic controls for a fixed mesh, a camera follower and a camera-driven shape key. No rendered likeness comparison or production character is claimed.

## 2.7.0 — avatar workflow and measured checks

Seven focused routes cover the first playable build, reference registration, eye geometry, isolated facial movement, costume fit, hair motion and stale assemblies. `fit` compares marked landmarks, not raw image files. `keys` measures evaluated geometry on a local relative-key mesh without saving. Both Blender probes use a restricted child environment: a Python installation earlier on PATH caused missing `math` and a false absence of Cycles in a Linux distribution build. Reproduced with Blender 5.3.1; the corrected probe found Cycles, CUDA and OptiX. Device enumeration does not establish rendering performance.

The [review protocol](avatar-review.md) separates lookup coverage from visual quality and gives solo builders a control. The numeric tests use synthetic data and a locally constructed Blender fixture. They establish neither a specific model's ability nor tracking compatibility. The spring checks use the [VRMC_springBone 1.0 terminology](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_springBone-1.0/README.md); the fitting procedure and review criteria are workshop guidance. No character assets are part of this update.

## Earlier checkpoints

- Baseline: public `main` at `f37fd49b62a58ae2f4eff4807e38cf30fffe0eff`, 49 source files in the skill, seven bundle tests passing. The similarly named private installed skill is not this baseline.
- Blender 5.3.0 ran the existing Mirror fixture: welded = 1 island/0 boundary edges; coincident with Merge off = 2/8 at **zero gap**; outside threshold = 2/8 at a 2 mm gap. The manual Blender 4.5 sections on Mirror and Select by Trait are the reference, not the evidence for these counts.
- Candidate runtime: `find` / `section` and six no-shell pages pass the focused tests; 147 older CLI calls are byte-identical and all 74 previous chapter IDs resolve. The 667-token starter yielded a 1,241-token full Hermes reply (40 linked paths, versus 48 on baseline); modeled routine paths saved 84–87% of loaded text using the same tokenizer. The local snapshot was assembled, scanned (`safe`) and installed with the real Hub code; 50 files, ZIP readback matched. The 16-file link-only starter keeps its six quick checks and does not suggest unavailable details.
- Native Blender 5.3 reruns: Mirror, both radial counts, Tide Register build/reopen, seed exclusion, deformation and expression. Explicitly zeroing new shape keys fixes two real 5.3 regressions without changing the expected readings. Evaluated scene and repeated captures, not old prose, are the evidence.
- Visual cases now reproduced and independently checked: the [original Courier](../examples/production/courier.md) and its head-only/light-only control, [native Godot capture of the same GLB](evidence/godot.md), and the [eight Cycles collar comparisons](../examples/production/metal.md). The long-path Godot test exposed and fixed a socket path bug; outputs stay outside the repo.
- [Source notes and production decisions](production-research.md) distinguish source stills, rendering and native observations; [the benchmark](retrieval-benchmark.md) explains the payload and quality measurements.
- Review of the first local candidate found renderer and target leaks, symptom ranking and Blender 5.0–5.2 version gaps, plus repeated, unbounded or unavailable continuations. The lookup now recognizes Markdown titles and ordered/unordered bilingual symptoms, routes URP/HDRP to Unity and offers the documented 5.0+ Circular Array without claiming a 5.0 or 5.2 Blender run. Tests cover renderer filters in a legacy parent, canonical `--seen` including nested content, and all 122 paged continuations of the first video volume. Full suite: **43 passed**, including three native Blender fixtures; separate Godot runner: **3 passed** with the generated GLB. No release or live Workshop installation update.
- Final independent runtime and packaging review passed on tree `203c10f8dda714ec41b39bbb3861aec987f678d9`: all six earlier findings cleared; the scoped check found no remaining logic or security blocker. This note records the verdict without changing the reviewed runtime or bundle.
- Before extending coverage, use a new real brief and the existing source/reproduction/inspection checks. The local evidence is not provider billing/cache data, a native Unity/VRM result, body LOD performance, or proof that a live cheek shader transfers through glTF.

## Working contracts

| Area | Files | Check |
|---|---|---|
| Runtime and migration | `skills/blender-workshop/`, `tests/` (except example-owned tests), benchmark | Leave `scripts/workshop.py step`, `card`, `subject`, `check` and all old IDs usable. `find` returns an action and check; `section ID` returns only a complete unit. Short Markdown is sufficient without Python. |
| Original character and face lab | `examples/production/courier.py`, `examples/production/check_courier.py`, courier/face images in `docs/evidence/` | Same original figure at portrait/game scale; controlled head-only/light-only angles, fixed-world negative; short animation and actual Blender renders. |
| Native engine handoff | `examples/production/godot/`, `examples/production/check_godot.py`, engine images in `docs/evidence/` | Import the exact generated `Courier.glb`; sample the imported action; capture from the active game camera at near/far settings; compare thin vs distance-readable face mark; document transfer boundary. |
| Realistic material lab | `examples/production/metal.py`, `examples/production/check_metal.py`, metal images in `docs/evidence/` | Same object, controlled changes to metalness, roughness, bevel and light; neutral and grazing views; real Cycles renders. |

Examples are workshop-owned source and generated proof only. Do not package Blender/Godot scenes, cached imports, external frames or rendered media inside the public skill. Do not edit the installed private skill or publish to GitHub from this task.

### Courier handoff

The builder exports `Courier.glb` to a fresh requested output directory. Stock glTF (Y up, metre units); original character fits roughly 2 m high, feet on ground, face toward Blender −Y (glTF/Godot +Z). Node names `Head`, `FaceContour`, `FaceContourFar` identify the head pivot and thin/wide authored facial marks (these are not the silhouette). The builder exports a visibly changing animation named `HeadTurn` (or reports the import-stable real name), and a flat/baked palette preview. All meshes are original. The Godot example may choose between the two facial marks at capture time; it must not represent a Blender-specific shader as transferred. Record exact settings and comparisons. Keep reproducible source, selected small images, and evidence JSON/notes; write generated `.glb`, `.blend`, render frames and `.godot/` only into working/output directories.

## 2.1 research-depth pass (2026-11-30)

Six parallel research units fed five dossiers under `docs/research/` (Arc-System cel, modern-anime shadow tinting, 2000s-era + manga render, realistic skin, engine delivery matrix; 123 sources in `docs/evidence/citation-ledger.json`, verified with `tools/check_citations.py --strict`). Runtime adds `--profile`, the `style` command, three style facets (`anime-2000s`, `arcsys`, `manga-ink`) and six catalog entries (`arcsys-cel`, `modern-cel-shadow-tint`, `anime-2000s-digital`, `manga-ink`, `skin-plastic`, `engine-matrix`); compact anchors sit in `character-surfaces.md`, `motion.md`, `production.md`, `materials.md`, `game-assets.md`. Legacy CLI output hashes are unchanged. Retrieval re-run and new-entry costs: `docs/retrieval-benchmark.md` §2.1; raw replay `docs/evidence/retrieval-2.1.json`. Blender 5.3.0 Cycles CPU measurements are labelled per claim; EEVEE, live engine imports beyond Godot and continuous playback remain untested. Local verification only — nothing was published.

Independent review of the first 2.1 commit returned `passed: false` with eight findings; all were fixed in the follow-up commit: a fourth legacy output hash (``check templates/handoff.json``) is now pinned; the modern-tint evidence chain accepts a freshly rebuilt Courier through structural checks (head empty, FaceSkin mesh with the FacePlate UV, SUN key) and records the input hash instead of gating on a stale save hash — the rebuilt run reproduced the archived comparison grid byte-for-byte and the same chroma readings (``+30.87…30.89``, |ΔL\*| < 0.04); the manga chain re-ran from the same rebuild — all twelve images decode to zero changed pixels and every ink-coverage reading matches exactly (the PNG byte hashes differ only in run-local text chunks). Round 2 then flagged three smaller points, also fixed: the tint dossier now cross-references the Arc-style vertex-colour threshold bias; the deep-path token counts were refreshed (the scope fixes made the sections cheaper, e.g. `shadow tint` 661 → 227 tokens); and the bundle zip writes fixed member timestamps, so a fresh verified build reproduces the published hash byte for byte. placeholder text no longer sits inside runnable commands; new sections no longer swallow the previous chapter's source lists; Blender 4.5/5.3 compositor and Thin-Wall behaviour are version-branched; dossier numbers carry reproduced labels; the Xrd threshold note matches the documented vertex-colour bias; the benchmark section now quotes the stored replay JSON directly. Verified bundle: `sha256:e7ed4363f27ae5620fa9eba104d47c78b86aedd6e2f8fb587dd375fe5ae6438d` (reproducible zip).

## 2.2 concept round: build-spec and critic-loop (2026-11-30)

Reviewed rtmandreyev/construct (Apache-2.0) and achimala/dream-loop (MIT); the verdict and the rejected scope are in `docs/concept-review.md`. Integrated workshop variants: `production.md#build-spec` with the stdlib validator `scripts/buildspec.py` (checked part tree, metre dimensions, joints, per-dimension provenance tags, one fix hint per problem, deterministic output, builder-hash contract) and `production.md#critic-loop` (target provenance stated, one lever per pass, JSONL ledger, second-reader verdict, three stop conditions). Measured entry reply after the change: 1,239 tokens (body unchanged at 663; the single extra token is the listed validator path). New probes: `find 'die grösse ist nur geraten'` 339 tokens, `find 'skript fertig aber unbewiesen'` 344 tokens. Suite 65 tests (bundle budget 50→52 with reason); bundle safe, zip `sha256:b75d40c8b6767461e7ddd3dd1c7c0b0712a3d1d7693e699dd1f7f033f438f996` (reproducible).

Open: the independent reviewer dispatch could not run — every openai-codex delegation model (gpt-6.2-sol, gpt-6.2-astra, gpt-6.1-sol) returned HTTP 400 "not supported when using Codex with a ChatGPT account" on 2026-11-30 (15:4x CET); all gates above were executed in-session instead. Once the route works again, re-run one reviewer dispatch over this section's acceptance list and record its verdict here. No publication.

## 2.3 review, version research and fixes (2026-11-30)

Self-review of 2.2 (the delegation route was down), with mutation tests as the independence substitute: 9 of 9 injected regressions in the new validator and probe are caught by `tests/test_spec_caps.py`. Findings and fixes: parts could claim published sizes without a source, booleans passed as sizes and values, joints were accepted on root parts, one parent loop was reported once per member, and `critic-loop` plus `docs/concept-review.md` misdescribed dream-loop (it already has explicit exits, stall rules and a gated ladder). The validator moved into `workshop.py spec` with Construct-style evidence marks (size and shape separately), and the test file budget went back to 50 — the `MAX_FILE_COUNT` of the Hermes skill scanner, which 2.2 had overridden.

Version research: `workshop.py caps` probed the official 4.5.17 LTS and 5.2.5 LTS builds (SHA-256 verified) and the local 5.3.0; differences are sourced in `docs/research/version-compat.md` (ledger now 133). The probe exposed real breakage in the bundle: on 5.x `lab.py mask` (EEVEE id), `light_group_lab.py` (compositor tree, MixRGB, File Output) and `lab.py rosette` / `verify_labs.py` (Geometry Nodes modifier inputs) failed. All are ported capability-first; the documented lab chain and the light-group lab now exit 0 on all three builds, with matching light-group readings. Skin card: Thin Wall is 5.2+, and 5.3 Subsurface Scale readings do not transfer to 4.5 (5.2 changed Random Walk scaling).

Gates: 67 tests; citations 133/133 strict; bundle safe, 50 files, zip `sha256:a8dde8e5b00a8b84810f69214e4a01d92445d53581102a417751f0ceddb6159d` reproduced by two builds; entry reply 1,257 tokens. Still open: an independent reviewer pass on 2.2/2.3 once the delegation route works. No publication.

## 2026-12-15 — 2.4.0 local avatar study

Visible source: supplied Japanese explainer 金髪と波のしっぽ (SHA-256 `104c2879c851903de4d190cf4b475737ab329cbcb6736ff1375755ea1437af20`), sampled frames and on-screen text, not a source project or a verified Blender recording. No source media included. Reference set 00:05/00:26; Python and depth 00:36–01:13; iris and mouth 01:24–01:44; hair and clothes 01:56–02:34; highlights and lines 02:44–02:52; rig and vowel slides 03:00–03:24; timing chart 03:56. See `avatar-build`, `avatar-turn`, `avatar-hair`, `avatar-acting` in figure-workflows.md.

Reproduced: `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/avatar_sections.py` on 5.3.1: four synthetic sections, 48 quads, width/depth checks passed. Untested: complete model, shape keys, hair, playback and export. 68 tests passed in the system Python environment. Isolated install safe, 50 files, ZIP SHA-256 `aed4f1d46a62850ab4c678bd09ce71286b9b200c4785d7b007ddcc3aa190ac63`. No publication.

## 2026-12-16 — 2.5.0 wood, floor and cloth materials

Workshop-authored material guidance, not a cited research dossier: six focused materials.md sections (`wood-species`, `floor-layouts`, `felt-fleece`, `wool-knit`, `woven-cloth`, `material-textures`), six catalog entries and five subject rows. Each section has Action, Pass and If-it-fails text; the text distinguishes design guidance from measured data.

Node probe: `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/materials_probe.py` on Blender 5.3.1 built the five shader graphs (Principled inputs Sheen Weight/Roughness/Tint and Wave directions present) without saving a .blend; output in `docs/evidence/materials-2.5.0.json`. No render or measured look was produced: appearance checks remain on the reader's build. 69 tests passed in the system Python environment; citations 133/133 strict; isolated install safe, 50 files, ZIP SHA-256 `1ff4faba58de325fdea5c541dadbe8076f67bca6467b9b97581b4e7cb2ebd2f7`. Retrieval replay in `docs/evidence/retrieval-2.5.0.json`: entry 684 body / 1,257 full tokens (staging path changes counts by a few tokens); new `find` stdout ranges 456–681 tokens. No publication.

## 2026-12-16 — 2.6.0 game texture maps

Workshop-authored game-delivery guidance added as five anchored materials.md sections: `game-texture-maps`, `normal-and-specular-maps`, `dirt-wear-game-masks`, `parallax-game-delivery`, `game-texture-examples` (five catalog entries, three new subject rows; existing `dirt` and `parallax` subject rows retargeted). The bundle stays at 50 files and the catalog at 50 entries. Sections distinguish maps, channel conventions, baking, POM and manual recipes; examples are labelled manual variations, not measured results.

Node probe: `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/game_textures_probe.py` on Blender 5.3.1 recorded Normal Map/Ambient Occlusion/Geometry/Bump/Displacement/Image/Principled sockets, bake properties and sRGB/Non-Color choices in `docs/evidence/game-textures-2.6.0.json`. No bake or render was run; POM and engine behaviour remain receiver tests. 70 tests passed; citations 133/133 strict; isolated install safe, 50 files, ZIP SHA-256 `8b5b2f7ec698f4b6435c7b115e425ac48ff110a0af2b1da4505d3cd4a667fe8e`. Replay in `docs/evidence/retrieval-2.6.0.json`: entry 684 body / 1,255 full tokens; new `find` stdout 577–751 tokens. No publication.
