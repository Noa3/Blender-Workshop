# Bodies, twist helpers and blinking

Version 3.3 adds four topics. They came out of a study of [anime-body](https://github.com/aigamedev916/anime-body/tree/4aacaa28a10673ab5ef089005f35ece02b76667e) 0.2.0, a library and browser page that builds a stylized woman from numbers. The procedures and the code are written for this workshop and run inside Blender. No code, model, texture or data file of that project is included.

## Where to start

From `skills/blender-workshop`:

- **The wrist or shoulder gets thin when it turns.** `python3 scripts/workshop.py section twist-bones` splits one limb over helper bones, drives them and keeps sleeves in step.
- **Blinking during a smile pushes the lashes too far.** `section blink-mix` puts drivers on the eye keys.
- **Does the body have the waist I asked for?** `section tape-girth` measures the posed mesh.
- **Which base body, and may I pass it on?** `section parametric-body`.

## What was measured

The script extracts the code printed in the sections and runs it. All rows gave the same numbers on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1. Run it from the root of the repository:

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/body_checks.py
```

| Question | Observation | Limit |
|---|---|---|
| How thin does a twisted joint get? | With one blend the section shrinks to cos²(angle / 2): 59% at 80°, 25% at 120°, 1% at 170°. Three helper steps keep 88% at 120°, six 97%. | A straight round limb of 24 cm. |
| Does it survive mirroring? | One mesh half under a *Mirror* modifier, both sides split, left hand turned 120°: the right arm stays still, the left keeps 97%. | Bones named `.L` and `.R`; `Left`/`Right` names were only checked with Blender's name flip. |
| Does the same code serve a shoulder? | Upper arm turned 120°: 25% without, 97% with helpers that undo the twist. | The same limb, chest and arm in one line. |
| Can *Copy Rotation* feed the helpers? | Limited to Y it passed on 90°, 45° and 20° of a 90° twist with the wrist bent 0°, 45° and 70°. A driver on *Swing and Y Twist* read 90° each time. | Default Euler order. |
| What reaches a GLB? | Default sampling wrote keys for all six helpers, without sampling only the hand moved. *Preserve Volume* was gone after import. | One clip of 21 frames. |
| Do driven eye keys reach a GLB? | Only with the face as a child of the rig. With an *Armature* modifier alone there was no track for them. | Controls keyed on the rig, default options. |
| In which order are eye keys limited? | Dividing by the sum first and multiplying by 1 − blink second kept the lid inside its range in 447 mixes. In the reverse order half a blink over two full expressions adds up to 1.5. | Keys that move in a straight line. |
| Is the tape right? | 0.628 m on a cylinder of radius 0.1 m; straight across a notch; an arm beside the body stays separate; split seams are joined. A cylinder without a quarter of its wall reads 0.613 m and is reported with two open ends. | Horizontal cuts. |

`python3 docs/evidence/body_faults.py` breaks the printed code in 14 places, one at a time, and expects a named check to fail for each.

With `-- --body FILE` the first script also reads a standard body that you saved yourself with anime-body ("light" mesh, GLB):

| Question | Observation |
|---|---|
| What arrives in Blender? | 1.561 m, 82,074 triangles, 90 bones, 32 face movements and the attribute `_SHADE`. The 36 twist helpers have no constraint and no driver. |
| Does that matter? | Hand turned 120°: the thinnest section of the wrist keeps 32% as imported and 92% with drivers. At 80° 62% and 96%. |
| Do the stated measures hold? | Bust, waist, hip, thigh, calf and neck agree with the documentation within 0.4 mm. |
| Do the eye keys add up? | Lashes travel 33.2 mm in a blink and 51.6 mm with the laughing eyes on top. Half a blink over two expressions: 23.2 mm in our order, 29.7 mm in the order its README gives. |

## Not run

- An engine or a VRM importer. The constraints and `overrideBlink` are what the [VRM 1.0 specification](https://github.com/vrm-c/vrm-specification/blob/94e82dd346fa6cf0337c4421728640e5252dd38e/specification/VRMC_vrm-1.0/expressions.md) and the project document. The notes on MToon and three-vrm in `soft-vrm` are the project's.
- Building your own sliders as described in `parametric-body`. That part is manual advice.
- A dressed and animated character on this base.

## Selection

| Part of anime-body | Use here |
|---|---|
| Twist helpers (`twist.rs`) | Idea for `twist-bones`. Its order of helpers inside helpers, for a forearm that turns itself, is left out. |
| Eye rules (README) | `blink-mix`, with the order corrected. Its VRM files use `overrideBlink` instead, which weakens the blink. |
| Tape (`tape.rs`) | Idea for `tape-girth`: a tight loop around a section. |
| Sliding iris (`gaze.rs`) | One sentence in `avatar-eye`. |
| GLB and VRM notes (`body_convert`) | *If it fails* in `soft-vrm`. |
| Ranges that depend on each other | `parametric-body`. |
| Solver, mesh reduction, web page | Left out: needed for a generator, not for work in Blender. |
| `body_gen.bin`, models, `clothes.glb` | Left out. The [Model Data Terms 1.1](https://github.com/aigamedev916/anime-body/blob/4aacaa28a10673ab5ef089005f35ece02b76667e/LICENSE-MODEL.md) allow use in works with credit but not handing on the model. The code is under Apache-2.0. |
