# Production decisions and evidence

A short entry tells you what to do next; this notebook records why. This follows Hermes's documented progressive disclosure between the entry and deeper references.[3] **Source** means a published manual, public implementation or sampled production frame; **reproduced** means an actual script, scene or engine run; **visual judgment** means an inspected render/capture with limits. They are not interchangeable. None of the demonstrations requires a proprietary character, texture or film frame.

## Compare two 1990s productions before choosing a shadow

**Visible sources — four official gallery stills.** Studio Ghibli dates *Only Yesterday* to 1991 and *Princess Mononoke* to 1997.[15][16] These are observations of the named images, not a style classification for either whole film.

| Scene sample | What is visible | Workshop decision before shading |
|---|---|---|
| *Princess Mononoke*, `mononoke009` | Ashitaka's nose, chin and fringe make a sharp profile against the mottled teal forest. A broad mauve-brown cheek-to-neck shadow leaves a peach front plane. Fine ear/collar lines are lighter than the brow and hair shapes; diffuse cyan shafts sit behind crisp red and blue costume patches.[20] | Model front cheek and jaw as readable planes. Author one connected shadow region for the main angle, and check silhouette and value before drawing ear or fabric detail. |
| *Princess Mononoke*, `mononoke007` | San's ivory fur breaks into groups against the foliage and pale wolf; taupe wedges and short strokes selectively describe the tufts.[21] | Use three or four large hair/fur clumps with overlapping value shapes. Reserve a few drawn internal cuts instead of outlining every strand. |
| *Only Yesterday*, `omoide008` | Rounded hair, a sloped profile and bent forearms stage the seated drawing pose. The pale face is nearly flat. Fine warm-dark lines, pink clothing and cream apron separate it from washed blue-green shelves; the lamp's glow is much softer than the character's contour.[22] | Stage the figure with hair, apron and forearms already separated in clay/flat value. Put the lamp falloff on an independent background plane; do not add a dark face band just because the decade matches. |
| *Only Yesterday*, `omoide004` | A tucked knee and lowered head describe the phone pose. A broad darker shape on the violet top stands against lighter striped curtains and the cool balcony. The room has a busier painted prop layer than `008`.[23] | Keep the pose readable against the real prop layout, not a blank wall. Use soft detail behind the focal edge rather than thickening every contour. |

**Timing source:** in his 2002 interview with Roger Ebert, Miyazaki uses the space between claps to explain purposeful pauses (*ma*), and discusses setting color in relation to the background.[24] It is a general production/pacing discussion, not evidence of the exposures, keyframes, or editing of these four stills. For an original transfer, hold a listening pose, use a short change on twos, then settle. Lock camera and background while judging the character. Use faster exposures only where the accent needs them.

**Reproduced and inspected:** [Bellwater / Last Ferry](../examples/production/courier.md) is an original 2.044 m courier, not a copy of the references. The angular fringe, cap, scarf gap and bent forearms were modeled before lighting; the face uses a peach/rose pair and drafted eye/lip marks. On the [480² portrait](evidence/courier-portrait.webp) the brow and large eyes lead; at [112 × 144](evidence/courier-game.png) the cap/scarf and the silhouette of the arms remain readable, while some fine mouth and cheek strokes become marginal. The fixture uses a plain background to isolate those changes, not a reproduction of painted backgrounds. At 24 fps [the 36-frame turn](evidence/courier-headturn.webp) holds, turns on twos and settles. Reopened renders of the sampled holds match pixel-for-pixel; the line still contributes distinct pixels at every sampled close pose. This is evidence for a short upright turn, not a complete rig, gait, or universal anti-aliasing claim.

## Assign ownership of the Koikatsu-inspired face shadow

**Public source, not the base game.** The pinned community KKBP-era `importcolors.py`, L602–611 and L620–636, selects light/dark palette groups and gives blush, mouth interior, lipstick and eyeline separate controls. L649–661 adds separate colors and fades for hair.[18] The pinned `importeverything.py`, L555–576, loads upper, lower and `Kage` eyeline maps and separate left/right eye inputs; L606–622 shows a separate `_HGLS` `hairShine` texture with its own UV choice.[19] This establishes separable inputs, not a proprietary blend function or how a light moves the shine. The KKBP wiki *Special materials: Eyes*, *Toon shading*, *Permanent light/dark* and *Outlines* describes an exporter-created eye texture, a ramp threshold, red force-light/blue force-dark, and an outline opacity fallback (alpha-mask R → main texture alpha → opaque). These are distinct red channels. The wiki does not specify precedence for overlapping force masks; its *Cycles support* disables outlines in that mode.[17]

**Workshop approximation:** two UV threshold contours, a designated key expressed relative to the upright head, a continuous side blend at the change of mask, and lit/shadow palettes. Neither this head-local method nor `max(lit,R)×(1−B)` for optional overlap is claimed as KKBP or the base game's algorithm. Keep the eye aperture and lash on the head, but carry a painted glint with its iris; use an independent editable stripe along a hair lock, not a second accidental physical catchlight.

**Reproduced:** [rendered independent head/key sweeps and a rejected control](evidence/face-turns.webp) use a fixed camera. The band trades sides as the key rotates; at fixed key it spreads on one head turn and retreats on the other. The world-fixed control reverses the intended response and fails the same numeric gate. [Control crops](evidence/face-controls.webp) show why `SideBlend` stops a selector jump, while `EdgeSoftness` adjusts the band width. Iris/glint displacement and hair-stripe gain were checked separately. The lab is a yaw/altitude-specific art direction exercise, not arbitrary head orientation, blink, physical hair scattering or proprietary visual parity. [Controls, settings and repro commands](../examples/production/courier.md#turn-the-key-then-turn-the-head).

## Transfer a graphic character without silently changing the look

**Source — Godot 4.5 and glTF 2.0.** Godot 4.5 recommends `.glb`/`.gltf`; direct `.blend` import invokes Blender's export path and does not preserve Blender's shader system.[4] The glTF specification §3.4 uses Y up and metres; §3.9 defines the supported materials and linear roughness/metal channels (G/B); §3.11 covers animation.[7] Blender 4.5's glTF manual, *Meshes* and *Exported Materials*, explains tessellation, split vertices and the exporter's supported Principled-compatible maps and unlit materials.[8]

**Decision:** Keep one reusable export recipe. Before export, verify feet/pivot, name a clip, assign the runtime palette deliberately and make a plain-color variant for a differential check. A fixed, portable color or unlit texture is a valid artistic choice; it does not make the head turn *the shader*. If the design needs dynamic shadow masks, export the linear data per face and implement the threshold and nominated light in the target shader. Compare the unmodified import and override at the same camera, pose and light. Import and playback are different gates from visual parity.

**Camera and cost:** Set resolution, FOV/distance, expected visible copies and device. Count material primitives, split vertices/triangles, animation tracks and textures *after import*. Godot exposes automatic mesh decimation with a pixel threshold, separately from artist-authored visibility ranges (including hysteresis); learn which system is changing your image before adjusting it.[5][6] Compare a neutral hold, the largest bend and the LOD boundary from the actual Game view. On a 512² RGBA8 atlas a complete mip chain is about **1.33 MiB** uncompressed; 1024² is about **5.33 MiB**. Those are raw texel sums, not an imported asset's measured memory. Godot's compression settings and mips must be checked in the actual project; a smaller GLB download is not evidence of lower GPU memory.[14] If the face is less than a few dozen pixels tall, try simplifying or enlarging one mark before increasing the atlas for the whole figure.

**Reproduced in Godot 4.5.1:** [Native game-camera evidence](evidence/godot.md) uses exactly the GLB produced by Blender (SHA-256 verified). At 640 × 360 and a 32° vertical FOV, the 1.23 m near camera shows the eye, mouth and fine hatching. At 8 m the pose, cap, scarf and eyes still read; the line is a marginal signal that requires a matched capture. We inspected both far images and compared them to the same no-mark frame: the thin mark produced **0** high-contrast pixels and the wide mark **9** (Δ ≥ 64 in at least one RGB8 channel). At the lower threshold even the thin mark has a few affected pixels: it does not literally vanish. This is a read at final size, not a comparison between resized portraits. Both variants are interior geometry, and the silhouette is unchanged. The scene switches the mark at 6 m; it is not automatic body LOD or a continuous playback benchmark. Nine native seeks sampled 44° of the 48° authored turn, with a stationary pivot. The same transferred unlit palette ignored a new directional key; Blender's dynamic cheek shader and drivers did not transfer. No target shader parity, skeletal animation, crowds or GPU frame-time performance is claimed.

**Unity alternative:** Unity 6's Model Importer documents FBX workflows, material extraction and animation clips. A named glTF importer such as glTFast 6.14 gives a separate documented editor workflow.[9][10] Choose the actual pipeline, port the dynamic graph there and inspect play/clip preview from its Game camera. Unity is documentation-only in this edition, not another tested target.

## Choose a physical control for metal that looks like plastic

**Source — Blender 4.5 LTS:** *Principled BSDF → Inputs, Specular, Coat* distinguishes diffuse/dielectric layers from a bare metal's tinted specular reflection, and defines roughness and the additional coat separately.[12] *Color Management → View Transform* explains the high-exposure response of AgX.[13]

**Decision:** Lock scale, camera and view transform. Compare a dielectric vs bare metal at the same base color and roughness, then a roughness-only change, a bevel-only change and a light change. A small bevel shifts the edge highlight and may alter silhouette; a wider light can broaden the reflection even with fixed roughness. Test size separately at a fixed position and direction if roughness and source size are ambiguous. Paint sits on the metal as a dielectric surface; expose the substrate only where intended. Do not judge material identity from hue or a black reflection alone.

**Reproduced and visually inspected:** [same-collar Cycles comparison](../examples/production/metal.md), Blender 5.3.0. At a neutral 50° and grazing 10° key angle, both the bare metal and dielectric show moving bright rectangles. The dark reflection notch on the top ring is more discriminating in this rig. Roughness 0.12 → 0.48 spreads the shoulder reflection; reducing the lip from 1.20 to 0.12 mm largely removes the thin foot highlight without the same loss of contrast in the top ring. The fixture varies key angle, not size. The eight images were checked at 512 × 352 and reopened; a deliberately substituted polished image fails the roughness control. The [shape/finish crops](evidence/metal-finish-edge.webp) and [frame readings](evidence/metal-check.json) are tied to the stated AgX settings and cannot identify an alloy or characterize coated/pigmented samples.

## Extend the style without cloning the export instructions

- **Modern game cel**: use a body ramp and a separate face decision; verify fixed-key/head-turn and fixed-head/key-turn, then use the same renderer-specific export check.
- **Measured cel**: measure all bands under the same key and view transform, then choose thresholds from the actual head. Exact swatch design and physical cast shadows are different render jobs.
- **Soft VRM**: MToon 1.0 documents separate shade color/texture, two controls for threshold position and feather and explicit outline width modes.[11] Choose what the receiver reads before authoring an effect. This is a documented workflow, not a VRM import result.
- **Semi-real**: keep measured form/eye seating and one useful physical response. Diagnose waxy cheeks with separate coat and scattering comparisons. Preserve the existing character-surface notes for source/version-specific DAZ controls; do not call a Blender graph a proprietary material replica.
- **PS1/PS2**: the [retained comparison](../skills/blender-workshop/references/game-assets.md#chapter-retro-and-machines) separates interpolation/filtering from display effects. Use a moving diagonal checker under the specific game's chosen style rather than a generic retro preset. This is source-backed guidance, not console emulation or a console performance measurement.

## Small native controls maintained alongside the style labs

- **Mirror (Blender 5.3.0):** the manual separates Merge distance and Clipping; Non-Manifold/Boundaries selects edges at holes and boundaries.[1][2] The [zero-gap negative control](evidence/mirror-5.3.json) and the welded box have identical exterior dimensions but differ in island count and face adjacency. Run `section mirror-seam-check` from the skill for the exact in-memory command. It does not test self-intersections on an arbitrary source.
- **Path exclusion (Blender 5.3.0):** `examples/production/scatter.py` evaluates a Geometry Nodes mesh (two adjacent faces, local `X > 0` eligibility, Poisson min distance 0.32). Seeds 4 and 19 gave 20 and 15 bed points, zero path points; removing only the mask at seed 4 admitted 37 path points. [Positions and spacing](evidence/scatter-5.3.json) are measured from evaluated points, not estimated from a thumbnail. This does not prove leaves cannot overhang the path.
- **Bent joint and shape key (Blender 5.3.0):** the existing deformation fixture builds a 50° joint pose, measures `0.84524` tip travel with `0.0` root travel, plus a `0.15` shape-key lift. The untouched baseline incorrectly sampled the rest after the new key was already weighted at 1. Explicitly set zero before measuring rest; the original expected deltas and tests are unchanged. [Fresh native measurements](evidence/deformation-5.3.json).
- **Corrective eyelids (Blender 5.3.0):** a captured mix is an inactive reference, not another shape to add. Setting its weight to zero before forming the relative corrective restores the positive combined gap while solo controls/other eye stay unchanged. The existing check still rejects the intersecting negative combination and verifies 25 combinations. This does not prove a weighted garment contact or a whole-face rig.

Read the concise [production atlas](../skills/blender-workshop/references/production-atlas.md) for day-to-day use. Re-run the small native cases with `python3 -B -m unittest discover -s tests -p test_native_examples.py -v`.

## Sources

[1] https://docs.blender.org/manual/en/4.5/modeling/modifiers/generate/mirror.html
[2] https://docs.blender.org/manual/en/4.5/modeling/meshes/selecting/all_by_trait.html
[3] https://hermes-agent.nousresearch.com/docs/user-guide/features/skills
[4] https://docs.godotengine.org/en/4.5/tutorials/assets_pipeline/importing_3d_scenes/available_formats.html
[5] https://docs.godotengine.org/en/4.5/tutorials/3d/mesh_lod.html
[6] https://docs.godotengine.org/en/4.5/tutorials/3d/visibility_ranges.html
[7] https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
[8] https://docs.blender.org/manual/en/4.5/addons/import_export/scene_gltf2.html
[9] https://docs.unity3d.com/6000.0/Documentation/Manual/ImportingModelFiles.html
[10] https://docs.unity3d.com/Packages/com.unity.cloud.gltfast@6.14/manual/ImportEditor.html
[11] https://github.com/vrm-c/vrm-specification/tree/master/specification/VRMC_materials_mtoon-1.0
[12] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/principled.html
[13] https://docs.blender.org/manual/en/4.5/render/color_management.html
[14] https://docs.godotengine.org/en/4.5/tutorials/assets_pipeline/importing_images.html
[15] https://www.ghibli.jp/works/mononoke
[16] https://www.ghibli.jp/works/omoide
[17] https://kkbpwiki.github.io/material
[18] https://raw.githubusercontent.com/MediaMoots/KK-Blender-Shader-Pack/7b42f660c7ec95fcc46c1d72e043d6146616df57/importing/importcolors.py
[19] https://raw.githubusercontent.com/MediaMoots/KK-Blender-Shader-Pack/7b42f660c7ec95fcc46c1d72e043d6146616df57/importing/importeverything.py
[20] https://www.ghibli.jp/gallery/mononoke009.jpg
[21] https://www.ghibli.jp/gallery/mononoke007.jpg
[22] https://www.ghibli.jp/gallery/omoide008.jpg
[23] https://www.ghibli.jp/gallery/omoide004.jpg
[24] https://www.rogerebert.com/interviews/hayao-miyazaki-interview
