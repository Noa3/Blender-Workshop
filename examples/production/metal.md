# The guide collar: is it the finish, the edge, or the light?

Lower the key and watch the **two rectangles on the front-left shoulder**. They move on both metal and glossy plastic. The better clues are the dark reflection across the top ring and the thin line around the foot.

![The same guide collar under a 50° and a 10° split key: bare metal above, dielectric below.](../../docs/evidence/metal-material-light.webp)

## Four comparisons, one object

The original collar has a crowned shoulder, spanner flats and a recessed through-bore. Compare each variant **to the reference in its row**. Compare the same column between rows for light alone; the camera never moves.

| Key elevation above horizontal | Reference: bare metal | Material only | Finish only | Form only |
|---|---|---|---|---|
| 50° / neutral | 1 · `neutral-metal` | 2 · `neutral-plastic` | 3 · `neutral-rough` | 4 · `neutral-tight` |
| 10° / grazing | 5 · `grazing-metal` | 6 · `grazing-plastic` | 7 · `grazing-rough` | 8 · `grazing-tight` |
| Value changed from the reference | Metallic **1**, Roughness **0.12**, lip radius **1.20 mm** | Metallic **1 → 0** | Roughness **0.12 → 0.48** | Lip radius **1.20 → 0.12 mm** |

![Same 1:1 shoulder and foot crops: reference, roughness-only, then small-radius-only; neutral and grazing rows.](../../docs/evidence/metal-finish-edge.webp)

- **Material:** the metal reflects a black card as a strong notch in the bright top ring. The dielectric stays tan between glints; the notch is fainter. [Principled Metallic](https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/principled.html#inputs) at 1 gives a base-color-tinted reflection without a diffuse component; at 0 there is a specular layer over the base.[1]
- **Finish:** the rough metal merges the left pair into a broad patch and almost loses the black card, but keeps its rounded foot. Roughness controls the microfacet reflection, not the geometric lip.[1]
- **Form:** the 0.12 mm lip nearly loses the long highlight at the foot and hardens the bore boundary. The rectangular reflections remain distinct. Measure the edge before polishing the shader. The six-segment circular bevel's offset equals the radius at the **90° flange lip**, not at every angled joint.
- **Light:** at 10° the pair separates and sits lower; the right rectangle and the notch across the top stay put. Move a recognizable source before painting a highlight into the color.

## What was locked

**Part:** 69 × 74 × 20.11 mm, metric scale 1, object scale `(1, 1, 1)`. One opaque Principled; linear Base Color `(0.73, 0.39, 0.18)`, IOR 1.5, Specular IOR Level 0.5, Coat Weight 0. No texture or HDRI.

**Camera and display:** orthographic, 95 mm across; position `(105, −165, 112) mm`, target `(0, 0, 10.5) mm`. Cycles CPU, 96 fixed samples, seed 23, denoised; 512 × 352 RGB8 PNG, sRGB, AgX / None, 0 EV, gamma 1. AgX desaturates highly exposed colors; exposure is applied before conversion ([Render Settings](https://docs.blender.org/manual/en/4.5/render/color_management.html#render-settings)).[2]

**Reflection rig:** white strips 36 × 62 mm at 0.16 W and 15 × 62 mm at 1/15 W, with an 18.5 mm unlit gap. Only the pitch of their 140 mm boom changes (pivot height 12 mm, azimuth −132°). The rear panel (70 × 110 mm, 0.13 W), its 10 mm-wide black blade, right return (86 × 67 mm, 0.025 W), floor and world stay fixed.

## Painted or coated metal

Model what the camera sees. **Opaque pigmented paint** is a dielectric finish; at a chip, mask it away to reveal a separate bare metal. Intermediate coverage belongs at the boundary, not across the entire part. **Clear lacquer** leaves the substrate visible: use a metallic base for bare alloy or a dielectric base for paint, then adjust the separate [Coat Weight and Roughness](https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/principled.html#coat).[1] These are setup choices, not renders of paint film, chips or metallic flakes.

## Reproduce and challenge the result

From the repository root (POSIX shell), with stock Blender. No add-ons or image packages are required for the renders or checker. The builder refuses a nonempty output directory.

```sh
OUT=$(mktemp -d "${TMPDIR:-/tmp}/metal-lab.XXXXXX")
blender --factory-startup -b -t 8 --python-exit-code 1 \
  --python examples/production/metal.py -- --out "$OUT"
blender --factory-startup -b "$OUT/metal.blend" --python-exit-code 1 \
  --python examples/production/check_metal.py
```

Inspect frames 1–8 in `metal.blend`. The checker reads the four animated controls, measures the evaluated flange and tests regions of the original PNGs. It writes `metal-check.json`. Optional plates: `python3 examples/production/check_metal.py --plates "$OUT"` (Pillow ≥10.1 with WebP).

**Negative control:** substitute the reference PNG for rough metal in a copy. With the scene untouched, the checker must exit nonzero: `neutral: roughness did not soften the reflected flag`.

```sh
BAD=$(mktemp -d "${TMPDIR:-/tmp}/metal-false-rough.XXXXXX")
cp "$OUT/metal.blend" "$OUT"/*.png "$BAD/"
cp "$BAD/neutral-metal.png" "$BAD/neutral-rough.png"
blender --factory-startup -b "$BAD/metal.blend" --python-exit-code 1 \
  --python examples/production/check_metal.py
```

**Blender 5.3.0 results:** the neutral top-ring crop's 90th–10th percentile span was **124.1** display codes for metal, **25.3** for plastic, **2.1** for rough metal and **121.6** for the tight lip. The bright key moved from **y = 192.0 to 206.5 px** in the left-shoulder crop (top-left origin). The measured flange tangent inset was **1.2002 vs 0.1200 mm**. All eight re-renders from the reopened scene matched the original pixels on this machine. [Frame manifest and crop measurements](../../docs/evidence/metal-check.json).

These display-PNG measurements apply only to this camera, rig and AgX setting. They do not identify an alloy or measure scene-linear reflectance. The 0.12 mm lip is subpixel here. Manual references are for 4.5 LTS; execution was on **5.3.0**, not 4.5.

## Sources

[1] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/principled.html — Blender 4.5 LTS Manual — Principled BSDF, Inputs (Metallic and Roughness)
[2] https://docs.blender.org/manual/en/4.5/render/color_management.html — Blender 4.5 LTS Manual — Color Management, Render Settings (View Transform and Exposure)
