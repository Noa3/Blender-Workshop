# Supported Blender versions: what changed under the workshop's recipes

Provenance: `source:` cites a named reference; `reproduced:` ran in this environment with the command shown; `assessed:` judges an actual output; `untested:` was not exercised. Citations use the workshop ledger ([all sources](../evidence/citation-ledger.json)). Evidence: [docs/evidence/version-compat/](../evidence/version-compat/).

## Question

Which differences between the supported Blender builds break or change a workshop recipe, and how does a script or a person find out which branch applies to the build in front of them?

## Method

**source:** LTS releases receive critical fixes for two years and no new features or API changes.[133] **reproduced:** the official 4.5.17 and 5.2.5 Linux builds were taken from the release archive and checked against its published SHA-256 files;[132] both report themselves as `LTS` in `bpy.app.version_string`. The third build is the local 5.3.0 package (build 02f0899d78e3). 5.0 and 5.1 binaries were not probed; where a row names the release that introduced a change, that comes from its release notes.

**reproduced:** `python3 scripts/workshop.py caps --exe <build> --json` probes each build in a factory-startup background session. It sets engine and view-transform ids by assignment, reads the RNA property and function tables (`bl_rna`), creates and removes one temporary Principled material and lists Cycles device types. Records: [4.5.17](../evidence/version-compat/caps-4.5.17.json), [5.2.5](../evidence/version-compat/caps-5.2.5.json), [5.3.0](../evidence/version-compat/caps-5.3.0.json).

## What differs

| Area | 4.5.17 LTS | 5.2.5 LTS and 5.3.0 | Why (source) | Consequence for the workshop |
|---|---|---|---|---|
| EEVEE engine id | **reproduced:** only `BLENDER_EEVEE_NEXT` is accepted | only `BLENDER_EEVEE` | **source:** the id changed in 5.0.[124] | `lab.py mask` failed on 5.3 (below); scripts now try both ids. |
| Compositor tree | **reproduced:** `scene.node_tree`, `CompositorNodeComposite` | `scene.compositing_node_group`; no Composite node | **source:** the compositing tree became its own data block and the Composite node was removed in favour of Group Output;[125] `scene.node_tree` was removed and `scene.use_nodes` deprecated, always true, planned for removal in 6.0.[126] | `light_group_lab.py` failed on 5.3; the manga-ink card names both outputs. |
| Compositor mixing and file output | **reproduced:** `CompositorNodeMixRGB`; File Output with `base_path` and `file_slots` writes `name0001.exr` for a still | `CompositorNodeMixRGB` undefined, `ShaderNodeMix` works in the compositor; File Output has `directory`, `file_name`, `file_output_items`, and `format.media_type` must be `'IMAGE'` before `OPEN_EXR` is accepted | **source:** 4.5 deprecated the compositor Mix Color, Map Range, Math and similar nodes in favour of shader nodes for removal in 5.0;[131] 5.0 redesigned File Output (directory plus file name, frame number only for animation renders) and renamed the Alpha Over inputs to Background and Foreground.[125] | Ported in `light_group_lab.py`; the `media_type` step is a reproduced finding without a release-note line. |
| Geometry Nodes modifier inputs | **reproduced:** `mod[socket.identifier] = value` | ID-property access raises `id properties not supported for this type`; `getattr(mod.properties.inputs, socket.identifier).value = value` works | **untested:** which release between 5.0 and 5.2 introduced `mod.properties`. | `lab.py rosette` and `verify_labs.py` failed on 5.x; both now branch on `'properties' in mod.bl_rna.properties`. |
| Principled Thin Wall | **reproduced:** no input | input present | **source:** added in 5.2;[130] the surface becomes a zero-thickness slab, useful for paper, leaves and window sheets.[60] | Skin card says 5.2 and later. |
| Random Walk subsurface | **reproduced:** Burley, Random Walk, Random Walk (Skin) | adds `RANDOM_WALK_LEGACY` | **source:** 5.0 made Random Walk more accurate with multiple bounces;[128] 5.2 adjusted Random Walk radius scaling to match other renderers and converts older files to Random Walk (Legacy);[130] Legacy uses a different mapping from albedo to scattering parameters and will be deleted.[60] | The skin study's Scale readings come from 5.3; re-render before porting them to 4.5. **untested:** whether 4.5 Random Walk renders equal 5.2 Legacy. |
| Shader Raycast node | **reproduced:** absent | present | **source:** introduced in 5.1, EEVEE screen-space tracing.[129] | Matches the existing 5.1 note in `spaces.md`. |
| View transforms | **reproduced:** AgX, Filmic, Standard, Khronos PBR Neutral | adds ACES 1.3 and ACES 2.0 | **source:** 5.0 added ACES 1.3 and 2.0 views and a per-file working colour space.[127] | A 5.x shot graded in an ACES view has no 4.5 equivalent. |
| glTF exporter | **reproduced:** 4.5.51 | 5.2.42 and 5.3.43 | The exporter ships with Blender. | **untested:** export parity; the Godot-verified courier was exported from 5.3.0. |

**reproduced, unchanged on all three builds:** `Mesh.normals_split_custom_set`, corner normals and colour attributes; no `use_auto_smooth`; the Set Mesh Normal node; Grease Pencil v3 Line Art without the legacy modifier; Freestyle; Shader to RGB; the Principled Diffuse Roughness and Thin Film inputs; CPU, CUDA and OptiX device types on this machine.

## The bundled labs before and after the port

**reproduced:** before the port, 5.3.0 stopped `lab.py mask` with `enum "BLENDER_EEVEE_NEXT" not found in ('BLENDER_EEVEE', 'BLENDER_WORKBENCH', 'CYCLES')` and `light_group_lab.py` with `'Scene' object has no attribute 'node_tree'`; after the first fix `lab.py rosette` stopped at the modifier input. After the port the documented chain (`lab.py metal`, `rosette`, `mask`, `deformation.py`, `verify_labs.py`) and `light_group_lab.py` exit 0 on 4.5.17, 5.2.5 and 5.3.0 ([matrix](../evidence/version-compat/lab-matrix.json)). The scripts branch on probed capabilities, not version numbers.

**reproduced:** the light-group lab measures the same thing on every build. The three groups sum to the beauty pass within 2e-7 RMSE; removing the warm practical gives 0.566 on 4.5.17 and 0.561 on 5.2.5 and 5.3.0 ([4.5.17](../evidence/version-compat/light-groups-4.5.17.json), [5.2.5](../evidence/version-compat/light-groups-5.2.5.json), [5.3.0](../evidence/version-compat/light-groups-5.3.0.json)), and the practical changes the right half about three times as much as the left on all three. **assessed:** these are numeric records; no rendered frame was compared visually across versions.

## Pitfalls found while probing

- **reproduced:** on 5.3, `hasattr(bpy.types.Mesh, 'normals_split_custom_set')` and `hasattr(bpy.types.Scene, 'use_nodes')` return False although both exist. RNA functions and properties are listed in `bl_rna.functions` and `bl_rna.properties`.
- **reproduced:** `bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items` listed only `BLENDER_EEVEE` on 5.3 while Cycles and Workbench were available; registered engines are dynamic. Probe by assignment.
- **reproduced:** the distro 5.3.0 package found NumPy only after the shell's virtualenv and Python path variables were removed from the environment.

## Untested

5.0 and 5.1 builds; macOS and Windows builds; HIP, Metal and oneAPI devices; GPU-dependent EEVEE differences beyond the engine id; export parity across versions; numeric equivalence of 4.5 Random Walk and 5.2 Legacy.

## Sources

[60] Principled BSDF — Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/render/shader_nodes/shader/principled.html> (accessed 2026-11-30)
[124] Blender 5.0 release notes: EEVEE & Viewport <https://developer.blender.org/docs/release_notes/5.0/eevee/> (accessed 2026-11-30)
[125] Blender 5.0 release notes: Compositor <https://developer.blender.org/docs/release_notes/5.0/compositor/> (accessed 2026-11-30)
[126] Blender 5.0 release notes: Python API <https://developer.blender.org/docs/release_notes/5.0/python_api/> (accessed 2026-11-30)
[127] Blender 5.0 release notes: Color Management <https://developer.blender.org/docs/release_notes/5.0/color_management/> (accessed 2026-11-30)
[128] Blender 5.0 release notes: Cycles <https://developer.blender.org/docs/release_notes/5.0/cycles/> (accessed 2026-11-30)
[129] Blender 5.1 release notes: EEVEE <https://developer.blender.org/docs/release_notes/5.1/eevee/> (accessed 2026-11-30)
[130] Blender 5.2 LTS release notes: Rendering <https://developer.blender.org/docs/release_notes/5.2/rendering/> (accessed 2026-11-30)
[131] Blender 4.5 LTS release notes: Compositor <https://developer.blender.org/docs/release_notes/4.5/compositor/> (accessed 2026-11-30)
[132] Blender release archive with per-release SHA-256 files <https://download.blender.org/release/> (accessed 2026-11-30)
[133] Blender LTS programme <https://www.blender.org/download/lts/> (accessed 2026-11-30)
