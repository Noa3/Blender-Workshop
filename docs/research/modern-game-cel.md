# Modern anime game cel: shadow tinting and transfer

Provenance: `source:` cites a named reference; `reproduced:` ran in this Blender 5.3.0 / Cycles CPU environment with the command shown; `assessed:` judges an actual render at delivery size; `untested:` was not exercised. Commands assume a working copy with these scripts under `evidence/`; the archived scripts and outputs are in [docs/evidence/modern-game-cel/](../evidence/modern-game-cel/). Citations use the workshop ledger ([all sources](../evidence/citation-ledger.json)).

# Modern game cel: tint the shadow without moving it


<a name="modern-cel-style-profile" id="modern-cel-style-profile"></a>

## Choose what the cheek, hair and silhouette should do

**Action:** Block the cheek and jaw so the far eye reads in three-quarter view. Group the fringe into broad locks; leave a gap around the eye before adding ink. Under one neutral key, use a normal-to-light ramp on the coat and an authored shadow on the face. Give hair, cloth and skin their own swatches; try peach → rose on skin and a cooler shade on cloth. Put a narrow highlight along a lock, not across the whole head. **untested:** these are design choices for a new character, not game-wide palette rules.

**source:** Ben Ayers’s *Genshin Impact* study distinguishes a warm accent **at the band edge**, a head/light-relative face map, and a silhouette rim approximated in compositing. A warm edge is not the colour of the whole shadow, and neither requires physical subsurface scattering.[36] Gaolingx’s fan reconstruction describes separate hair/body ramps: the light response chooses a position **along** a ramp; a material ID chooses **which row** to read. Changing the row is not moving the terminator.[43]

**source:** Jack He’s *Honkai Impact 3rd*-era presentation shows layered diffuse ramps and a vertex-colour mask that reduces facial diffuse (slides 22–26), then strand-directed hair accents (31–35).[40] The *Star Rail* **fan** project documents separate face, eye-shadow, hair and body materials, including distinct face-shadow and eye-shadow colour inputs.[42] Do not attribute one facial algorithm to both titles.

**Pass:** **assessed:** In the [original courier comparison](../evidence/modern-game-cel/comparison.png), at **160 × 168 per view**, the −28° shadow crosses beneath both eyes and leaves a small peach patch at the right jaw. At +28° it retreats to the left cheek. The amber eyes and dark fringe remain distinct in both rows. Only the courier’s face material is under study, not a complete game look. The neutral row also exposes the unchanged peach neck: use the jaw join to judge whether two part palettes belong together.

**If it fails:** **untested:** If the expression disappears, inspect silhouette and lash/cheek overlap with rim and outline off. If only the cloth looks wrong, preview its material ID before changing the key. If the entire face looks pink, bypass the final colour grade and check which input received the tint.

<a name="modern-cel-shadow-tint" id="modern-cel-shadow-tint"></a>

## Tint the shade input, not the light or the mask

`../courier/Courier.blend` is a Courier rebuilt from source per [courier.md](../../examples/production/courier.md); the probe verifies its named data (Head, FaceSkin with the FacePlate UV, the SUN key) instead of a save hash.

**Action:** **reproduced:** `/usr/bin/python3 -B evidence/run.py --blend ../courier/Courier.blend` builds the editable `CourierShadowTint.blend`. On `FaceSkin`, switch the factor of **Shade look / neutral to rose** between **0** and **1**. That node feeds only the shadow socket of **Shadow → lit skin**; keep the other socket at `#FFCCA7`. The final lit weight mixes shadow → lit into Emission, strength 1. Do not use this paint mix as a cast-shadow solver.

1. Keep the decision separate. The courier’s packed `FacePlate` UV field stores opposing cheek thresholds in R/G and a nose reserve in B. The upright rig uses key yaw relative to head yaw to blend the two fields and sweep their threshold. This is an authored order field, **not** a measured signed-distance field or the visor’s projected shadow. An Arc System Works-style rig biases the same kind of threshold through a vertex-colour channel instead ([arcsys-cel.md](arcsys-cel.md)). **reproduced:** `/usr/bin/python3 -B evidence/run.py --blend ../courier/Courier.blend`.
2. Set A to neutral grey `#979797` and B to rose `#CC8293` in the **sRGB hex picker**. These have nearly equal measured lightness. The lit peach has display-HSV hue 25°; rose is 346° (a −39° turn across red). Display-HSV saturation goes from 0% (grey) to 36% (rose). Grey has **no defined hue**; it is an explicit control, not the result of dimming the peach. Do not put an HSV filter over the beauty. **reproduced:** `/usr/bin/python3 -B evidence/measure.py`.
3. **source:** Read painted colour as colour; mark numeric thresholds and IDs **Non-Color** so a display transfer does not change the decision.[44] Blender documents `Shader to RGB` as EEVEE-only; do not use it for this Cycles graph.[41] **untested:** the EEVEE route is documented, not rendered here.

**Pass:** **reproduced:** `/usr/bin/python3 -B evidence/run.py --blend ../courier/Courier.blend` rendered each A/B image in a fresh Blender **5.3.0** process: Cycles CPU, 8 samples, seed 7, no denoising or adaptive sampling, Standard/sRGB, exposure 0. Hold the orthographic camera and white Sun fixed (Euler X 53°, Z +83°). Change only head yaw across columns and only the face shadow endpoint down each column.

| Head yaw | Cheek pixels | Jaw pixels | Upper temple pixels | Mean ΔC\*ab: cheek / jaw / temple |
|---:|---:|---:|---:|---|
| −28° | 1,140 | 696 | 242 | +30.89 / +30.89 / +30.89 |
| 0° | 921 | 500 | 162 | +30.89 / +30.89 / +30.89 |
| +28° | 835 | 243 | 86 | +30.89 / +30.87 / +30.89 |

**reproduced:** `/usr/bin/python3 -B evidence/measure.py` selected visible skin from **co-rendered** UV, coverage and lit-weight passes, not by searching for rose pixels. Inside each UV region require coverage ≥0.99999 and lit weight ≤0.01. Decode the delivery PNG to linear sRGB, convert to CIELAB D65, then average paired differences in `C*ab = hypot(a*, b*)`. Across the nine region means, |ΔL\*| was below 0.04. The A/B decision and UV passes matched exactly; fully lit skin and non-face control pixels changed by **0 RGB8 levels**. [Settings, region bounds, counts and readings](../evidence/modern-game-cel/measurements.json).

**If it fails:** **reproduced:** `/usr/bin/python3 -B evidence/measure.py --no-op` deliberately substitutes the neutral frame for both looks; the same chroma check rejects it. **untested:** If swapping shade also moves the edge, display the lit weight alone and remove any palette input upstream of it. If only the value changes, check the shade swatch and colour space before widening the ramp. Do not use ΔC\* > 20 as an art standard; it is a check for these two swatches.

<a name="modern-cel-transfer" id="modern-cel-transfer"></a>

## Transfer the maps; rebuild the decisions

| Control | What to carry; what the renderer must do |
|---|---|
| Part colour vs face shape | **source:** Keep original lit/shade colour maps separate from numeric part IDs and face thresholds. A row selector picks a palette; a head-relative light comparison decides which pixels use it.[43][36] For the courier, preserve UVs and channel meanings; implement the head-to-key transform, side blend and nose exception in the receiver. **untested:** that receiver shader. |
| MToon shade position vs colour | **source:** In MToon 1.0 **Shade Color / Shading Shift**, `shadeColorFactor × shadeMultiplyTexture` supplies the shadow colour (texture encoded sRGB, evaluated linear). `shadingShiftFactor` plus `shadingShiftTexture.scale` times its **linear R** channel biases **N·L**; positive shift favours lit. `shadingToonyFactor` controls feather; higher is sharper. Neither control rotates hue. A static shift mask is not a replacement for the courier’s two head-relative thresholds.[37] |
| Rim vs atmosphere | **source:** MToon’s parametric rim adds a view-angle edge; Fresnel power/lift shape it, `rimMultiplyTexture` masks it, and `rimLightingMixFactor` runs from emission-like (0) to affected by surrounding light (1).[37] A distance blend serves another purpose: Blender’s **Mist** pass maps surface distance to 0–1 to fade farther objects.[39] **untested:** try a restrained rim on the backlit lock; mix the distant plane toward sky colour by depth. Toggle each alone—fog should not trace the nose, nor should the rim wash out the whole face. |
| Outline width vs outline detection | **source:** MToon 1.0 **Outline Width**: set `outlineWidthMode` to `none`, `worldCoordinates` or `screenCoordinates`. The first draws nothing; the others interpret `outlineWidthFactor` in **metres** or as a **fraction of screen height**, respectively. The screen unit is not a fixed pixel count across resolutions. `outlineWidthMultiplyTexture` scales local width with its linear **G** channel. Screen-relative *width* does not require a post-process edge detector; the spec describes a front-culled outline pass.[37] He’s slides separately show geometry outlines (40–41) and image-space normal/depth detection (42).[40] **untested:** compare near/far **perspective** views at one output height, then change the height. A world-width stroke should project thinner at distance; a screen-height stroke should retain its relative width unless the receiver clamps it. |

**Action:** **source:** Stock glTF exports recognized material patterns, not executable Blender node graphs or drivers.[38] Use a deliberately baked unlit colour for a **fixed** look. For a dynamic avatar, export the original data with explicit UV/channel bindings and rebuild the decision. A VRM-aware exporter/receiver can exchange the defined `VRMC_materials_mtoon` properties; supporting the extension does not import this custom face graph. The spec permits an unlit fallback where MToon is unsupported.[37]

**Pass:** **reproduced:** `/usr/bin/python3 -B evidence/export_probe.py` cold-exported **FaceSkin only** at A and B. The two GLBs were byte-identical. Both retained `TEXCOORD_0` and the exact packed threshold PNG—but the stock exporter bound it to **`emissiveTexture`**, not a face-shadow input. The texture survived; its meaning did not. [Parsed materials, bindings and hashes](../evidence/modern-game-cel/gltf-structure.json). This is a file-structure check, not a receiver render.

**If it fails:** **untested:** In the receiver, show the threshold as data first, then restore the two swatches. With the head fixed, orbit the nominated key; with the key fixed, turn the head. If the patch stays baked in place, inspect the runtime material assignment before repainting. No game assets, frames, or shader code are needed for this test.

<a name="modern-cel-quick-card" id="modern-cel-quick-card"></a>

## Quick card — change a cheek shadow’s colour

**Action:** Keep the lit swatch and face mask fixed. Send grey and rose candidates to the **shadow input only**. **reproduced:** `/usr/bin/python3 -B evidence/run.py --blend ../courier/Courier.blend`.

**Pass:** **assessed:** At [delivery size](../evidence/modern-game-cel/comparison.png), the cheek changes colour without moving its edge, tinting the eye whites or repainting the hair.

**If it fails:** **untested:** Show the mask alone. Fix a moving cheek in head/light space; fix a grey cheek in the palette. [Tint recipe](#modern-cel-shadow-tint) · [What travels](#modern-cel-transfer).

## Sources

[36] Blender NPR: Recreating the Genshin Impact Shader <https://bjayers.com/blog/9oOD/blender-npr-recreating-the-genshin-impact-shader> (accessed 2026-11-30)
[37] VRMC_materials_mtoon v1.0: Lighting, Rim Lighting, Outline, Fallbacks (pinned) <https://github.com/vrm-c/vrm-specification/blob/34382a55dcc0802863dac0b964b1ca41eaa90a6b/specification/VRMC_materials_mtoon-1.0/README.md> (accessed 2026-11-30)
[38] Blender 5.3 Manual: glTF 2.0, Exported Materials <https://docs.blender.org/manual/en/5.3/addons/scene_gltf2.html> (accessed 2026-11-30)
[39] Blender 5.3 Manual: Passes, Data / Mist <https://docs.blender.org/manual/en/5.3/render/layers/passes.html> (accessed 2026-11-30)
[40] From mobile to high-end PC: Achieving high quality Anime style rendering on Unity (Unite Tokyo 2018) <https://www.docswell.com/s/UnityJapan/KWLQP5-unite-tokyo-20183rd> (accessed 2026-11-30)
[41] Blender 5.3 Manual: Shader To RGB Node <https://docs.blender.org/manual/en/5.3/render/shader_nodes/color/shader_to_rgb.html> (accessed 2026-11-30)
[42] StarRailNPRShader: Material (fan Unity URP project, pinned) <https://github.com/stalomeow/StarRailNPRShaderDocs/blob/dc13cfb4f0769c9973b26db0d504635364f0ec7b/docs/en/character/material.md> (accessed 2026-11-30)
[43] GenshinCelShaderURP: character-shading study, Ramp and SDF sections (pinned) <https://github.com/Gaolingx/GenshinCelShaderURP/blob/f8c41f8bfc838f2277243d1776148e5c64abac55/README.md> (accessed 2026-11-30)
[44] Blender 5.3 Manual: Color Spaces, Linear Workflow / Non-Color <https://docs.blender.org/manual/en/5.3/render/color_management/color_spaces.html> (accessed 2026-11-30)
