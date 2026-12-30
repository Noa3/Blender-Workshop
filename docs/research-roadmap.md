# Research roadmap — Workshop 2.1 expansion

Baseline: `main` at `e3b8010` (reviewed tree `203c10f8dda714ec41b39bbb3861aec987f678d9` plus one status note). The 2026-11-30 expansion brief drives this roadmap. Status words: **covered** = cited knowledge plus a real 5.3.0 probe and tests in this repo; **partial** = present but thin, prose-only or unprobed; **missing**.

## Standing constraints

- The skill bundle stays at ≤ 50 files under `skills/blender-workshop/` and `SKILL.md` stays a short router (measured 667-token body). New deep research lives in `docs/research/`, short anchors in existing chapters, proof in `docs/evidence/`, new runnable tools in `examples/` or `tools/`.
- Retrieval keeps its contracts: `find` action + observable check, `section ID` bounded body, bilingual symptoms, stdlib-only offline CLI, 147 legacy calls byte-identical.
- Every claim keeps its provenance: `source:`, `reproduced:` (with command), `assessed:` (delivery-size view) or `untested`. No proprietary assets, frames, course content or shader code; original approximations only.

## Coverage matrix

| Brief area | Status now | Priority |
|---|---|---|
| 90s anime, Koikatsu-inspired, measured/modern cel, soft-VRM; face-shadow, outline-distance, Godot game-camera proof | covered (24 sources, 5.3/4.5 probes, Godot 4.5.1) | maintain |
| 1970s–1980s cel and anime-film painting | partial (video-study notes, no probe) | P1 |
| Early-2000s digital anime; manga ink + screentone render | covered ([era dossier](research/era-2000s-manga.md), 5.3.0 probes, anchors `anime-2000s-digital`, `manga-ink`) | done this pass |
| Arc System Works / Guilty Gear-style 2D-in-3D (custom normals, band ramps, hull outline) | covered ([arc dossier](research/arcsys-cel.md), split-normal sweep, anchor `arcsys-cel`) | done this pass |
| Genshin/Honkai-style modern anime shading (shadow tinting, face map, screen-space outline) | covered ([tint dossier](research/modern-game-cel.md), chroma probe, anchor `modern-cel-shadow-tint`) | done this pass |
| Realistic skin/SSS diagnosis ("skin looks like plastic") | covered ([skin dossier](research/realistic-skin.md), ear-through-light study, anchor `skin-plastic`) | done this pass |
| Cross-engine delivery matrix (glTF spec, Godot verified; Unity/Unreal/web/mobile) | covered ([matrix](research/engine-delivery-matrix.md), Godot row verified, others labelled documented-untested) | done this pass |
| Decision profiles (prototype…maximum-quality) + `style` lookup | covered (`--profile` facet, `style` command, 12 style cards) | done this pass |
| Version compatibility: runtime capability probe, 4.5 LTS / 5.2 LTS / 5.3 differences, bundled labs on all three | covered ([version dossier](research/version-compat.md), `workshop.py caps`, lab matrix) | done 2.3 |
| Photoreal humans (grooming, FACS, expressions), ArchViz, product/macro, automotive | missing | P1 |
| Character pipeline depth: hair cards/curves, cloth tailoring, CloudRig vs Rigify, lip sync | partial (deformation/correctives covered) | P1 |
| Terrain/erosion/GIS, cities, destruction, large-scale GN | partial (scatter exclusion study) | P1 |
| Simulation (cloth/fluid/fire/rigid), temporal-stability tests | partial (tide-register, deformation) | P1 |
| Lighting/render depth: volumetrics, HDRI, light groups, Cryptomatte, OpenEXR, comp/grade | partial (colour management in metal lab) | P1 |
| AI-assisted asset creation, photogrammetry, splats, cleanup/retopo evaluation | missing | P1 |
| Western cartoon, painterly/watercolor, claymation, plush, cyberpunk/steampunk, horror, abstract | partial (wood/floor/cloth guide added 2.5.0; plush and other styles missing) | P2 |
| Runtime capability detection for installed Blender/extensions | missing | P2 |
| 14-task visual benchmark suite with fixed cameras/seeds | 4 tasks exist (mirror, face, metal, Godot outline) | P1, list below |

## P0 scope of this pass

1. Arc-System-style cel mechanics with custom split normals probe (5.3.0, Cycles CPU).
2. Modern anime shadow tinting + face-map probe on the original courier head.
3. Early-2000s digital-anime production delta + manga halftone/screentone render probe.
4. Skin "plastic" diagnosis with SSS factor study under neutral and rim light.
5. Cross-engine delivery matrix (verified Godot row, spec-parsed Courier.glb, documented Unity/Unreal/web rows).
6. Runtime: `--profile` facet, `style` command, profile entries with acceptance criteria, legacy parity kept.

## Benchmark task list (implement over P1)

1990s anime character; Koikatsu-inspired OC; realistic portrait; stylized fantasy character; medieval building; procedural mountain; mechanical object; product render; game-ready animated character; PS1 environment; fabric material; cinematic environment; pixel sprite sheet. Each needs: references, acceptance criteria, fixed camera/light/seed, before/after pair, honest untested list.

## Working notes

- Citation discipline: ledger at `docs/evidence/citation-ledger.json`, checker `tools/check_citations.py` (`verify --strict`, `render`, `merge <sources.jsonl>`). New research merges its `sources.jsonl` into the ledger before drafting lands.
- New research drafts land in `docs/research/`; integrator wires catalog/quick-card entries only where a routine symptom benefits, then reruns retrieval tests, install verification and the token benchmark.
- 2026-11-30: review round 1 returned eight findings (see `docs/workshop-v2-status.md`); all fixed, modern/manga chains re-verified from a rebuilt Courier (byte-identical grid). P0 pass integrated. Dossiers, ledger (123 sources), anchors, `--profile`/`style`, 3 new facets and 6 entries are live; benchmark re-run in `docs/retrieval-benchmark.md` §2.1; bundle hash `sha256:e7ed4363f27ae5620fa9eba104d47c78b86aedd6e2f8fb587dd375fe5ae6438d`. P1 rows above are next; the engine matrix's Unity/Unreal/web rows stay documented-untested until a real import runs.
- 2026-11-30 (2.2): Construct and dream-loop reviewed (`docs/concept-review.md`); integrated as `build-spec` (checked asset description + builder-hash contract, validator `scripts/buildspec.py`) and `critic-loop` (target-provenance, one-lever passes, second-reader verdict, stop conditions). Bundle `sha256:b75d40c8b6767461e7ddd3dd1c7c0b0712a3d1d7693e699dd1f7f033f438f996`.
- 2026-11-30 (2.3): self-review of 2.2 with mutation tests; `spec` and `caps` subcommands; version matrix 4.5.17/5.2.5/5.3.0 fixed three broken labs; bundle `sha256:a8dde8e5b00a8b84810f69214e4a01d92445d53581102a417751f0ceddb6159d`. Next: an independent review once delegation works; 5.0/5.1 probes only if a user targets them; P1 rows above.

### 2.4.0 — Avatar construction (partial)

Drawing registration, cross sections, profile correction, swept hair and reaction timing are searchable. Synthetic ring construction passed; the next check is a posed turn with lips, hair and collar visible together. See `docs/workshop-v2-status.md`.

### 2.5.0 — Wood, floors and cloth (partial)

Wood species, floor layouts and textile families (felt/fleece, wool knit, woven cloth) and the Blender node/bake workflow are searchable; a Blender 5.3.1 node-graph probe passed for their shader graphs, with appearance not rendered or measured. See `docs/workshop-v2-status.md`.

### 2.6.0 — Game texture maps (partial)

Game map inventory and channel packing (base color, normal, roughness, metallic, specular/gloss, AO, height, emissive, opacity, masks), normal/specular generation, dirt/wear rules, parallax/POM delivery limits and three manual asset recipes are searchable. A Blender 5.3.1 node/bake-option probe passed without a bake or render; no measured look or target-engine POM test exists. See `docs/workshop-v2-status.md`.

### 3.1.0 — Shots and moving surfaces (partial)

Readable timing, expression switches, boiling lines, beats, cuts, layered 2.5D, control passes, interpolation, face capture, rig resizing and surface checks are searchable. Next: feed one Blender depth pass to a real video model and compare it with the playblast, try `read-timing` with a person who has not seen the shot, and render the smaller `strain` reports. See `docs/shot-workflow.md`.

### 3.2.0 — Outside models, places and web viewers (partial)

Mesh intake and rebuild, image-to-3D and photo scans, painted light, real texture size, skipped weights, furnished rooms, splats, terrain, panoramas, stable seeds, solved cameras, live sessions, mirror focus and web viewers are searchable. Next: run one generator and one photo reconstruction end to end, load a captured splat scene instead of synthetic ones, and compare the web page on a phone. See `docs/outside-assets.md`.

### 3.3.0 — Bodies, twist helpers and blinking (partial)

Twist helper bones, limits for combined eye keys, girths on the posed mesh and parametric base bodies are searchable. Next: open a rig with driven helpers in an engine and in a VRM viewer, and dress and animate one character on such a base. See `docs/body-workflow.md`.

### 3.5.0 — Repair of generated characters, expressions and layers (partial)

Stray colors, leftover clothing shadows, jagged outlines, parts from two outlines, combination keys, expressions on a new topology and skin under clothes are searchable; `layers` and `fit --overlay` check them. Next: take one generated character through every step up to an engine, carry the keys of a finished face with teeth and lashes, and write about animal ears and tails. See `docs/repair-workflow.md`.

### 3.6.0 — VRM export and live programs (partial)

Exporting a figure as VRM, MToon settings and the needs of live programs are searchable. Next: a figure with all 52 face keys in VMagicMirror with *Perfect Sync*, and the same figure in Unity through UniVRM. See `docs/vrm-workflow.md`.

### 3.7.0 — Planted feet, IK and FK, flipped rotations (partial)

Sliding feet, walking speed, the switch between IK and FK and rotations that flip are searchable; `feet` measures them. Next: play a clip in Godot at the printed speed, hands and seats as contacts, and stairs. See `docs/motion-workflow.md`.

### 3.8.0 — Outdoor scenes and streets (partial)

Haze and sun height, wet ground, water depth, repeating ground textures, rooms behind windows and tracks in snow are searchable. Next: rebuild `window-rooms` and `water-depth` as shaders in Godot from the same formulas and compare the pictures, and walk a rigged figure through `ground-tracks`. See `docs/scene-look.md`.

### 3.9.0 — Props from parts, checks for Godot and Roblox (partial)

Props from a list of parts, names in Godot, limits of Roblox and hair curves for engines are searchable; `make` and `engine` do the work. Next: import a checked model into Roblox Studio, and place a set of props in a Godot level. See `docs/props-and-engines.md`.
