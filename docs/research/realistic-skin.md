# Realistic skin: reading scattering before changing the shine

Provenance: `source:` cites a named reference; `reproduced:` ran in this Blender 5.3.0 / Cycles CPU environment with the command shown; `assessed:` judges an actual render at delivery size; `untested:` was not exercised. Commands assume a working copy with these scripts under `evidence/`; the archived scripts and outputs are in [docs/evidence/realistic-skin/](../evidence/realistic-skin/). Citations use the workshop ledger ([all sources](../evidence/citation-ledger.json)).

# Skin looks like plastic: read the ear before changing the shine


<a id="skin-looks-like-plastic" name="skin-looks-like-plastic"></a>

A white line on an ear is not proof that light passed through it. In the rear-lit control below, the opaque head already has that line. Watch the **inside of the ear fold**, the patch of cheek just in front of it, and the white reflection on the forehead. They answer different questions.

![Same closed-lid head under front and rear keys. Across each row: scattering off, modest Random Walk, longer scattering radius. Only the rear-lit ear changes from dark brown to orange to pale. A separate strip compares forehead glints.](../evidence/realistic-skin/skin-light-grid.webp)

**Action:** Lock the camera, display transform and exposure. Put one white area light beside the camera, then move just that light behind the ear. Under each light compare Subsurface Weight 0 and 1 at the **same** radius and scale. Only after that compare two scales at Weight 1. Leave base color and roughness alone.

**Pass:** More light reaches the inside of the backlit pinna, and the shadow cheek can warm without widening the forehead reflection. A front-lit ear need not glow. Compare like with like: across a row for the material, down a column for the light.

**If it fails:**

| Suspect | Change or inspect one thing | What would settle it? |
|---|---|---|
| **Form** | Inspect the jaw–cheek turn and ear bowl with a clay override, then check the profile. | If the ear is a flat disk or the cheek has no plane change in clay, fix the shape. Neither a red texture nor a larger radius creates the missing silhouette. |
| **Physical scale** | Measure the head and a thin ear section in scene units. On a static copy, correct an import-size error before touching the shader. | The RGB travel distances must be compared to actual thickness. A millimetre-scale test is meaningless on a head imported a hundred times too large. Check dimensions, not just whether object scale reads `1,1,1`. |
| **Transport** | Use a closed, consistently oriented mesh; in Blender 5.3 leave **Thin Wall off**. Compare the same backlight with SSS off. | Interior dark in both? Check holes, overlapping faces and lamp direction. Whole ear pale and cheek flooding red? Shorten **Scale** before repainting the ear. Thin Wall assumes zero thickness and ignores Method, Radius and Scale.[60] |
| **Surface finish** | Keep the source fixed. Increase only the roughness floor of a too-polished forehead. | In this rig (reproduced probe) the direct glint widened **13.8 → 19.8 px** when the roughness range changed from 0.17–0.23 to 0.31–0.37. Changing SSS did not repair that glint. |
| **Microtexture** | Mute only the fine height signal. Use scalar height → **Bump: Height** → Principled **Normal**. For a tangent normal image use **Non-Color → Normal Map**, with the matching UV.[61][62] | If removing pores changes the outline, the problem is not bump. Here (reproduced) muting bump changed the forehead crop by only **0.23 display luma codes** on average and the glint by **0.11 px**. Do not turn up grain to disguise bad form. |
| **Light size** | Restore the reference roughness; double the rectangular key's width and height together, at fixed position and normalized watts. | The glint widened **19.8 → 30.3 px** (reproduced). If a reflection is too tight across several materials, test the source before changing all their roughness maps. |

<a id="skin-ear-light-study" name="skin-ear-light-study"></a>

## What changed on the closed head

**reproduced:** These are 352 × 384 delivery renders from the archived probe, not material-preview spheres. The ear cup, rolled rim, closed lids, cheek and neck were modeled procedurally as one watertight mesh. Camera-ray intersections in the ear crop gave a median front-to-back chord of **2.51 mm**; the cheek crop gave **111.96 mm**. These are distances along the camera, not skin-layer thicknesses or photon paths.

| Key | Random Walk setting | Inner ear Y′ (0–255) | Shadow cheek a* (red–green) | Forehead glint width (px) |
|---|---|---:|---:|---:|
| Front | Off · Weight 0 | 66.5 | 9.6 | 19.8 |
| Front | Modest · Weight 1, Scale 3 mm | 59.0 | 9.7 | 19.8 |
| Front | Long · Weight 1, Scale 10 mm | 55.9 | 11.2 | 19.8 |
| Rear | Off · Weight 0 | 66.5 | 9.7 | 18.0 |
| Rear | Modest · Weight 1, Scale 3 mm | 165.3 | 15.6 | 18.0 |
| Rear | Long · Weight 1, Scale 10 mm | 204.8 | 25.1 | 18.0 |

- **Dark ear under backlight:** switching only Weight 0 → 1 raised the ear interior from **66.5 to 165.3**. With scattering off, moving the key from front to rear left this interior at **66.5** even though a bright outer rim appeared.
- **Pale ear, overly warm cheek:** shortening Scale from 10 to 3 mm restored the orange ear instead of making it brighter. Ear R−G rose **15.6 → 64.4** display codes, while shadow-cheek chroma C*ab fell **35.6 → 21.7**. The unchanged forehead glint rules out a roughness change in this comparison. This is a choice for this rig, not a target hue for people.

**What stayed locked.** Metric scale 1; object scale `(1,1,1)`; bust including neck **194.6 × 208.0 × 290.9 mm**. One opaque dielectric Principled: Metallic 0, IOR 1.45, Specular IOR Level 0.5; no coat, emission or refractive transmission. Subsurface method **Random Walk**, anisotropy 0, Radius `(1, 0.40, 0.22)` throughout. The two scales give nominal RGB distances **(3, 1.2, 0.66) mm** and **(10, 4, 2.2) mm**; the off control retains the 3 mm input but does not use it.

Three independent object-coordinate Noise fields: 98/m for pigment between linear RGB `(0.37, 0.149, 0.092)` and `(0.51, 0.230, 0.154)`; 176/m for roughness `0.31 + 0.06 × Fac`; 1350/m for height, Bump Distance 0.065 mm, Strength 0.23. No skin textures, scans, HDRIs or external assets. Visible sample noise is not evidence of pores.

Orthographic camera at `(404, −687, 28) mm`, looking at `(0, 0, −1) mm`; 255 mm vertical field, no depth of field. White 87 × 116 mm key, **3.75 W**, normalized, on a 395 mm arm about `(0,0,3) mm` at 21° elevation; only its azimuth changes, −23° / +149° measured from −Y toward +X. A 240 × 200 mm frontal return at `(160, −380, 100) mm`, 0.46 W, and the world (linear RGB `0.66, 0.72, 0.78`, strength 0.043) stay put.

Cycles CPU **5.3.0**, 96 fixed samples, seed 23, 8 threads, adaptive sampling/denoising off. RGB8 sRGB PNG, **AgX / None**, 0 EV, gamma 1, white balance and dither off. This is the metal lab’s default AgX look, not Blender’s separate *Standard* view. AgX desaturates highly exposed colors; do not infer pigment or physical transmittance from these display numbers.[63]

**How to challenge the readings.** Fixed original-PNG rectangles `[left, top, right, bottom)`, origin top left: cheek `[248,202,268,222)`, inside ear `[296,172,306,198)`. Y′ is the weighted sum of display RGB codes; a* and C*ab are mean per-pixel D65 Lab values of the displayed image. Neither is scene-linear energy. For highlight width, use the separate **scene-linear Glossy Direct** pass so brightening skin is not counted as extra shine. Average rows in the front band `[66,95,176,110)` or rear band `[230,78,313,92)` and measure the main peak at half its height above the local baseline. Exact filters, coordinates, per-cell settings, RGB means and repeat checks: [measurements](../evidence/realistic-skin/measurements.json).

**source:** Blender distinguishes Christensen–Burley (an approximation), Random Walk (volumetric, best on closed meshes), Random Walk (Skin) (color-dependent radius and different entry behavior) and Legacy (older albedo mapping). Weight blends diffuse and subsurface, Radius sets RGB scattering distances, and Scale multiplies those distances.[60] The Khronos PBR tutorial distinguishes light exiting at a different point from a local surface reflection.[68] In *Advanced Skin Rendering*, GDC 2007, Eugene d’Eon separates the view/light-dependent direct reflection from colored light exiting elsewhere (slides 32–36, 45–46); slide 59 contrasts narrower and wider layer responses.[65] This lab uses one Principled node; it does not reproduce that layered algorithm.

<a id="skin-engine-transfer" name="skin-engine-transfer"></a>

## What survives an engine handoff?

**source:** glTF 2.0 **core** has no field for a skin SSS profile, RGB scattering radius or Cycles sampling method. The normative material table (§5.19) and metallic–roughness fields (§§3.9.2–3.9.3, 5.22) specify base color, roughness/metalness and auxiliary textures, including a tangent-space normal.[7]

Khronos’ asset guide mentions diffuse transmission and volumetric scattering for skin/wax under **Future Developments**, not as core fields.[64] The registry lists diffuse transmission as a release candidate; its specification models an infinitely thin transmitting surface.[66][67]

The replacement volume-scattering proposal was an **open, unmerged PR** when checked on 2026-11-30.[70] A renderer may support more than core; do not promise a Principled round trip.

**Action:** Keep the editable source. On a UV-unwrapped delivery copy, bake original unlit pigment to sRGB base color, roughness to linear data (glTF **G**; metallic **B**, zero for this skin), and surface relief to a tangent normal. For procedural pigment, route just the color signal through Emission at strength 1 and bake **Emit** into the active image; use a separate linear target for roughness and a **Normal / Tangent** bake for the normal. Do not bake the lit ear, shadow or glint into albedo.[7][69] A thickness or region mask can be supplied separately if the receiver defines how to use it; it does not encode light transport.

**Pass:** On the target, assign its skin shader or diffusion profile at the imported mesh scale. Relight from front and back at matched framing. The ear interior should respond to the rear light; changing only the finish should change the glint. **If it fails:** view the unlit albedo and the normal in isolation; if a red halo is already in albedo, remove it. If only core PBR is supported, deliver an honest opaque fallback and state that the backlit response is missing.

**untested:** Anatomical accuracy, calibrated skin tones, other SSS methods/engines, pore fidelity in a hero close-up or animation, UV baking this head and a target-engine import. The clay and import-scale repairs above are diagnostic steps, not additional rendered variants.

<a id="skin-reproduce" name="skin-reproduce"></a>

## Reproduce offline

**reproduced:** Exact end-to-end command from the directory containing this draft (the output directory must be new or empty):

```sh
PYTHON=/usr/bin/python THREADS=8 sh evidence/reproduce.sh work/proof
```

The runner builds the original mesh, freezes each stop into a `.blend`, then launches a **fresh** Blender process to reopen and render each one. Stock Blender 5.3 handles the build and renders; the pixel checker uses ordinary Python with NumPy, OpenEXR 3 and Pillow with lossless WebP. No downloads or add-ons. The six matrix cells were rendered again from disk: all six beauty PNGs and glossy-pass pixel arrays matched their first renders on this machine. Replacing the modest rear beauty with the SSS-off image deliberately fails the **thin-ear** check, before any repeat-hash comparison. The [native commands](../evidence/realistic-skin/render-commands.jsonl) and [source ledger](../evidence/citation-ledger.json) are included. Choose another empty output directory for your own run.

<a id="skin-plastic-quick-card" name="skin-plastic-quick-card"></a>

## Quick card: skin looks like plastic

**Action:** Check form and thickness in clay. Lock camera and exposure. Switch scattering off/on under a white backlight; compare the *inside* of the ear, not its white outline.

**Pass:** The thin ear warms without widening the forehead glint. A front-lit ear is allowed to stay dark.

**If it fails:** Wrong outline → fix form. No through-light → check mesh closure, Thin Wall and metre scale. Pale ear and red cheek → shorten travel. Tight glint → isolate roughness from source size before adding pores. [See the measured controls.](#skin-ear-light-study)

## Sources

[60] Principled BSDF — Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/render/shader_nodes/shader/principled.html> (accessed 2026-11-30)
[61] Bump Node — Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/render/shader_nodes/displacement/bump.html> (accessed 2026-11-30)
[62] Normal Map Node — Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/render/shader_nodes/displacement/normal_map.html> (accessed 2026-11-30)
[63] Displays and Views — Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/render/color_management/displays_views.html> (accessed 2026-11-30)
[64] Real-time Asset Creation Guidelines — Textures and Shaders; Future Developments <https://github.com/KhronosGroup/3DC-Asset-Creation/blob/main/asset-creation-guidelines/RealtimeAssetCreationGuidelines.md> (accessed 2026-11-30)
[65] Advanced Skin Rendering (GDC 2007) <https://developer.download.nvidia.com/presentations/2007/gdc/Advanced_Skin.pdf> (accessed 2026-11-30)
[7] glTF™ 2.0 Specification, version 2.0.1 <https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html> (accessed 2026-11-30)
[66] glTF 2.0 Extension Registry <https://github.com/KhronosGroup/glTF/blob/main/extensions/README.md> (accessed 2026-11-30)
[67] KHR_materials_diffuse_transmission <https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_diffuse_transmission/README.md> (accessed 2026-11-30)
[68] Physically-Based Rendering: From Theory to glTF <https://github.khronos.org/glTF-Tutorials/PBR> (accessed 2026-11-30)
[69] Render Baking — Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/render/cycles/baking.html> (accessed 2026-11-30)
[70] KHR_materials_volume_scatter (replaces #1928) — PR #2453 <https://github.com/KhronosGroup/glTF/pull/2453> (accessed 2026-11-30)
