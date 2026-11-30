# Courier: check the face at gameplay distance

Import the **same** [`Courier.glb` produced by Blender](../courier.py), play its named head turn, then move Godot's game camera. The question is not whether the portrait looks good enlarged: does the mouth still register on a full figure roughly 160 pixels tall? [Native images and measured result](../../../docs/evidence/godot.md).

## Run it

From the repository root, use Python 3.11+ and the official Linux Godot **4.5.1 stable** editor executable. The game uses stock GDScript; there is no plugin, Python imaging dependency, export template, or network step. The default capture needs either `Xvfb` with `xvfb-run`, or `kwin_wayland --virtual` with `dbus-run-session`. It does not open a window on the user's desktop.

```sh
# Set these to real paths. WORK must be outside this repository.
export GODOT4=/absolute/path/to/Godot_v4.5.1-stable_linux.x86_64
export WORK=/absolute/path/to/work
export COURIER_GLB="$WORK/courier/Courier.glb"

# Skip this producer step if the shared GLB already exists.
blender -b --factory-startup --python-exit-code 1 --python examples/production/courier.py -- \
  --output "$WORK/courier" --export-only

python3 examples/production/check_godot.py --godot "$GODOT4" \
  --glb "$COURIER_GLB" --action HeadTurn --out "$WORK/godot/take-01"
```

Look for `PASS`, [`godot-report.json`](../../../docs/evidence/godot-report.json), and `godot-near-thin.webp`, `godot-far-thin.webp`, `godot-far-wide.webp` in the take directory. Every run needs a fresh or empty `--out`. The runner copies the GLB without rewriting it, checks the SHA-256 from inside Godot, and keeps `.godot/`, the imported scene, controls, logs and `commands.txt` in the take. `--headless` is used **only** for the editor import and named-action preflight. Visuals come from the displayed game's 640 × 360 `SubViewport` after two post-draw signals. On an intentionally selected display, `--display x11` or `--display wayland` opts out of the private display.

To inspect the staged project interactively, run `"$GODOT4" --path "$WORK/godot/take-01/project"`. Press **N** for the near camera, **F** for far, **T** to force the thin mark, **R** to replay. Open the staged project, not this source directory.

## What passes

- **Import:** Measure transformed vertices, not Blender edit-mode counts. Feet must be within 3 cm of the floor, the top 1.80–2.20 m above it, the root within 2 cm of the origin, and the head pivot at 1.40–1.80 m. Both authored mark meshes must descend directly from `Head` and sit more than 2.5 cm in front of it on Godot +Z. No corrective scale or turn is applied.
- **Action:** Require `AnimationPlayer.has_animation()` on the exact name; a missing name fails and lists the imported actions. Sample nine times inside the engine. The head must rotate by more than 8°, its pivot wander less than 2 cm, and its attached line center travel over 1 cm.
- **Camera:** Keep one current `Camera3D`, a 32° vertical perspective FOV and a fixed 640 × 360 target. Place it at Z = 1.23 m for the portrait and 8.00 m for the full figure; change only aim height to reframe. At far the figure must cover 110–190 native rows. Capture every comparison at `HeadTurn` time 0 with manual animation processing.
- **Mark:** At Z ≥ 6 m select `FaceContourFar`; force `FaceContour` at the *same far camera* for the rejected shot. Hide both for a baseline. In native RGB8, count pixels whose largest absolute channel difference from that baseline is at least 64/255. The near thin mark needs ≥ 6; the far wide mark needs ≥ 8, at least twice far thin, and at least 6 more. Differences at 24/255 must also lie inside the projected mark bounds (2 px AA allowance). These gates are specific to this face and camera.
- **Material:** Change only the thin mark's imported `albedo_color` on a temporary duplicate, then restore it. An added directional key must leave the restored unlit shot byte-identical. The Blender `Head["EdgeSoftness"]` driver and painted light-dependent cheek shader are **not** exported; this is the flat `KHR_materials_unlit` palette, not a port of those nodes. Tangent generation is off because this untextured palette doesn't need normal maps or UVs on every part.

**Example budget, not a hardware guarantee:** one speaking NPC on desktop; allow 32,000 base triangles across the enabled meshes (before screen culling) and at most one shared 512 × 512 base-color page. The fixture uses a face-mark switch, not automatic geometry LOD. If used for crowds, try a separate ≤ 8,000-triangle far body, consolidate material surfaces, and profile the actual copy count. Neither a crowd mesh nor frame-time results are supplied here.

Godot captures use a separate, private Wayland socket directory. If the output path is long, the runner selects a short parent from `XDG_RUNTIME_DIR` or `TMPDIR`; neither the project nor the evidence needs to move. The test covers a deliberately deep output path.

Run the native positive and missing-action regression tests after setting `GODOT4` and `COURIER_GLB` above:

```sh
mkdir -p "$WORK/godot/test-tmp"
TMPDIR="$WORK/godot/test-tmp" PYTHONDONTWRITEBYTECODE=1 python3 examples/production/godot/test_runner.py -v
```
