# Bellwater / Last Ferry

An original, noncommercial character study. The ferry courier has one hand hooked over the satchel strap and the other holding a tide-route card. The short visor, split queue and windblown neckerchief give the head and shoulders a direction before the face is large enough to read. This is an independent 1990s-cel design with a two-palette face inspired by the Koikatsu family, **not** a port or reproduction of a proprietary shader. No imported mesh, image, costume or motion is used.

[Portrait, 480 × 480](../../docs/evidence/courier-portrait.webp) · [Full figure, 300 × 360](../../docs/evidence/courier-figure.webp) · [Game-size figure, native 112 × 144](../../docs/evidence/courier-game.png) · [Play the 1.50 s turn](../../docs/evidence/courier-headturn.webp) · [Numeric record](../../docs/evidence/courier-readings.json)

## Build and check offline

Run from the repository root. `OUT` is a work directory: the builder replaces its named exports, frames and `shots.json`. The builder and bare GLB check need no Pillow; the evidence checker uses Pillow. An unrelated shell virtualenv initially hid the stock exporter's NumPy. The builder now finds the **already installed** package in Blender's base Python; it does not install anything or save preferences.

```sh
OUT=$(mktemp -d)/courier
# Add --export-only after "$OUT" for the game handoff alone; --preview renders only the two hero views.
blender -b -t 4 --factory-startup --disable-autoexec \
  --python-exit-code 2 -P examples/production/courier.py -- --output "$OUT"
python3 examples/production/check_courier.py "$OUT" --renders
# Optional: regenerate just the named proof images and JSON; use another destination for experiments.
python3 examples/production/check_courier.py "$OUT" --evidence docs/evidence
# Deliberately RED: run the identical signed-cheek criterion on the fixed-world renders. Exits 1.
python3 examples/production/check_courier.py "$OUT" --renders --candidate world
```

Blender **5.3.0**, Cycles CPU, 16 samples, seed 7, no animated seed, denoising, adaptive sampling, motion blur or dithering. Blackman–Harris width 1.05; Standard / None, exposure 0, gamma 1; RGB8 PNG. Orthographic scale: portrait 0.725 m, full/game 2.24 m, controls 0.558 m (240²), motion 0.695 m (176²). Camera targets and offsets are in `evidence()` in [the builder](courier.py). It **cold-reopens** the blend before rendering; the warm graph initially gave stale driver values. A second build in a fresh directory reproduced all **64 camera renders** pixel-for-pixel, identical GLB bytes and the same JSON readings. This compares runs on this machine, not portability of exact pixels across renderers.

## Turn the key; then turn the head

[Same-camera comparison, including the rejected world-space control](../../docs/evidence/face-turns.webp) · [Eye, crest and edge controls](../../docs/evidence/face-controls.webp) · [Backlight seam](../../docs/evidence/face-seam.webp)

1. Open `Courier.blend` in **Rendered** shading. Select `Head` → Object Properties → Custom Properties. To set head angles by hand, mute the `HeadTurn` Z-rotation F-curve; otherwise playback reasserts the held keys. Set `Head` Z to 0°. In Transform, change **`Key` Euler Z** from −68° to 0° to +68°, leaving Euler X at 53° and Y at zero. Move the sun's *direction*, not its location. The rose cheek should trade sides; the ink, glints and clothing should not change.
2. Hold `Key` Z at **+32°**. Test `Head` Z **−49°, 0°, +49°** with `WorldFixed=0`. On the −49° turn the shadow reaches the nose and lower cheek; on +49° it retreats. Set `WorldFixed=1` and repeat: the pose still turns, but the shader no longer subtracts the head yaw. Both versions agree at zero; the wrong one darkens the opposite turn. The checker counted **1,245 / 0** rose pixels in a fixed lower-face band at the two local-space extremes versus **110 / 566** in the rejected control. In the independent lamp sweep the whole-frame rose counts (screen left / right) went **37 / 3,139 → 3,020 / 14**.
3. Edit the field before elaborating the palette. `FaceSkin` has a shallow shaped nose, a planar `FacePlate` UV field and a packed 160² **Non-Color** image. `field_image()` rasterizes two independently shaped threshold contours into R and G; B reserves the small nose plane. The signed head-relative key chooses between R/G; a soft threshold mixes **#cc8080** and **#ffcca7**. This upright fixture evaluates yaw, fades out the horizontal contribution near an overhead key, and limits shadow advance with `BacklightCeiling=0.76`. It is not a full arbitrary-orientation light rig, a cast-shadow solution or a conventional skin BSDF.

| Symptom | Change on `Head` | What actually changed |
|---|---|---|
| A hard edge crawls or swaps cheeks | `EdgeSoftness` (threshold half-width) defaults to **0.028**. `SideBlend` defaults to **0.22** in sine-of-yaw units. | At fixed key −68°, widths 0.002 / 0.090 gave **214 / 877** intermediate-color pixels in the same lower-face crop. Across the 6° backlight seam, widths 0.01 / 0.22 on the *side selector* gave **815 / 0** changed pixels at Δ12. Widen the selector to stop that jump; widening the color edge solves a different problem. |
| The glint slides off its iris | `EyeAim` −1…+1 moves pupil, iris and glint together on each curved insert. Keep the fitted upper lash on the head; don't move it with gaze. | At +1 the two glint centers moved **4.31 / 4.37 px**, their pupils **4.35 / 4.32 px**. Both cream glints remained visible near their projected surface points at all three head angles. The far pupil is foreshortened at +49°; a dark pixel was present within one pixel of its projected center. No free eye rotation or blink is claimed. |
| Hair sparkle swims under a moving key | Keep the broad painted `Crest.*` on its own ribbon. `HairBandSlide` shifts it along lock growth; `HairBandGain` adjusts the light paint independently of skin. | Slide 0→1 moved the projected port-lock stripe **17.75 px**. Gain 0.86→0 changed its central sRGB pixel **(162,140,174) → (98,82,118)**. It is an authored accent, not an anisotropic reflection. |

## Motion and distance

[Selected exposures](../../docs/evidence/courier-timing.webp) · [Initial drawing](../../docs/evidence/courier-motion-01.png) · [Turn extreme](../../docs/evidence/courier-motion-13.png) · [Native line test with 5× loupe](../../docs/evidence/courier-distance.webp)

`HeadTurn` leaves the posed body still. At 24 fps: hold −18° on frames 1–6; turn on twos through 7/9/11 to a +30° overshoot on 13; settle at +26° on 15–24; return on 25/27/29 and hold −18° on 31–36. Across frames 1/5 and 17/23 the entire image held; the turn from 5→13 changed **9,006** pixels at Δ20. Against a no-mark render at each pose, the thin interior drawing still contributed **25–40** pixels at Δ12 on frames 1, 9, 13, 17 and 29. All 36 native renders matched their decoded playback exposures; the lossless animated WebP coalesced the holds into 10 states over 1,500 ms.

`FaceContour` and `FaceContourFar` are alternative **interior** mouth, nose and cheek ribbons, not a silhouette modifier. The thin master peaks at 2.5 mm; the 16 mm distant master drops one cheek slash. Compared with a no-mark control at native 112 × 144, thin/wide changed **1 / 7** pixels at Δ25 and **0 / 3** at Δ64. The close lash remains a separate mesh in every shot. Δ means maximum absolute RGB8-channel difference; the loupe is nearest-neighbor and is not the acceptance size.

## What the game gets

`Courier.glb` uses metres, Blender −Y forward → glTF +Z forward, glTF Y up. Ground root `Courier` is at the soles; exported Y bounds **0…2.0439 m**, `Head` pivot **(0, 1.553, 0)**. Both exact contour names are direct children of `Head`, with their vertices ahead of its pivot. Saved Blender: **thin shown, far hidden in both viewport and render**. GLB: **both meshes present**, with no portable default visibility switch; the receiver must make them mutually exclusive. The actual `HeadTurn` is an object-transform `STEP` clip, 48° from the first pose to the overshoot. There is no humanoid skeleton or gait.

The export happens **before** installing the Blender-only face controls. Its 32 flat `KHR_materials_unlit` palette entries, shaped eye/lock geometry and mark meshes are intentional. The game face is a fixed plain skin color, **not** a baked copy of the dynamic cheek shadow; painting colors and transforming `Head` transfer, the signed threshold, eye-aim drivers and hair gain do not. [Independent Godot import and active-camera captures](../../docs/evidence/godot.md). Uncompressed GLB SHA-256: `dc55434c8aa24bb9f2579d711bc0ee517826100c0abb7b518f87fd8926a901e0`. On this distro the exporter logged a missing optional MeshOptimizer library; no mesh compression was requested or used.
