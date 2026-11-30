# Courier in Godot: a mark that survives the far camera

At 8 m, the original thin mouth and cheek marks produced **no high-contrast pixels** at native size; the wide, simplified version selected by the game produced **9**. Eight thin-mark pixels still differed at the lower contrast threshold: the thin lines did not literally vanish. The outline, clothing, eyes and camera did not change between the far frames.

### Near · authored thin mark

![Godot portrait of the courier in a red cap; the thin mouth, nose and two short cheek strokes are visible.](godot-near-thin.webp)

### Far · same thin mark (negative)

![Native 640 by 360 far game view: the courier is visible from cap to boots, but the mouth nearly blends into the face.](godot-far-thin.webp)

### Far · distance mark

![Identical far game view with a short, darker mouth accent; the silhouette has not been thickened.](godot-far-wide.webp)

All three are uncropped **640 × 360 lossless WebPs** read from the active game viewport. Open the far images at 100%; an enlarged face or a browser-scaled thumbnail is not the test. `FaceContourFar` uses broader strokes and drops one cheek accent; it is an alternate mesh, not an outline post-process.

## What the engine measured

| Check | Observed in this take |
|---|---|
| Geometry and scale | 93 mesh instances, 168 material surfaces; feet at Y = 0.000 m, top at 2.044 m. The ground pivot is `(0, 0, 0)` and `Head` is at `(0, 1.553, 0)` m. Both mark meshes are children of `Head`; even their rearmost vertices are over 0.130 m in front of the pivot on +Z. |
| Animation | The imported `HeadTurn` track targets `Courier/Head`. Nine native seeks over 1.50 s found −18° at 0 s, +26° at 0.75 s and −18° at 1.50 s. The pivot moved 0 m while the mark center traveled up to 0.120 m from its first position. |
| Camera | One current `/root/GameDisplay/Game/Stage/GameCamera`, 32° vertical FOV, 4× MSAA, clip 0.05–50 m. Near `(0, 1.7435, 1.23)` m; far `(0, 1.0220, 8.00)` m. The far subject occupied **67 × 163 px**; all shots were pinned to the same −18° head pose at 0 s. |
| Materials | 32 unshaded `StandardMaterial3D` palette entries, no bound textures. Duplicating `FaceContour`'s first material and changing only `albedo_color` from `#633b50` to `#ff00ff` changed 138 near pixels at 24/255. Restoring it and adding a front-side directional key at energy 2.0 changed **no RGB8 bytes**. There is no native `EdgeSoftness` property or metadata on `Head`: the Blender-driven cheek threshold did not transfer. |
| Budget | For **one** dialogue NPC, the illustrative limit is 32,000 base triangles in the active meshes and one 512² base-color page. The whole figure with both marks totals 29,198 triangles; with the unused mark hidden, near is 29,178 and far is 29,174. These are mesh counts before screen culling. Switching at 6 m trades line weight, **not** body complexity. A proposed ≤ 8,000-triangle crowd LOD is **not met or tested**; surface counts are not draw-call or frame-time measurements. |

Native counts versus a same-camera **no-mark** frame (maximum absolute RGB channel difference). The 24/255 difference boxes of both far variants lie within the projected mark area, not on the silhouette.

| Active mark | Δ ≥ 24/255 | Δ ≥ 64/255 |
|---|---:|---:|
| Near thin | 138 | 92 |
| Far thin | 8 | 0 |
| Far wide | 19 | 9 |

## Reproduce or audit

The [runner and instructions](../../examples/production/godot/README.md) describe the gates and how to generate the input. With the paths set there, this is the command for the recorded take:

```sh
python3 examples/production/check_godot.py --godot "$GODOT4" \
  --glb "$WORK/courier/Courier.glb" --action HeadTurn --out "$WORK/godot/verified-02"
```

- Runtime: **`4.5.1.stable.official.f62fdbde1`**, OpenGL 3 Compatibility, private virtual KWin/Wayland display. Godot reported **NVIDIA GeForce RTX 3080**, not a dummy renderer. The headless importer was a separate invocation.
- Input and staged `Courier.glb` SHA-256: `dc55434c8aa24bb9f2579d711bc0ee517826100c0abb7b518f87fd8926a901e0`.
- [Measured JSON](godot-report.json) includes each shot's image hash, exact camera and head transforms, all nine animation samples, the native material inventory and all acceptance checks. The four `control-*.webp` frames, detailed commands and full import logs are regenerated in `--out`; only the three teaching images are included here.
