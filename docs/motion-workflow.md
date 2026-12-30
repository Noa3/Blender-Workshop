# Planted feet, IK and FK, flipped rotations

Version 3.7 adds three topics, the command `feet` and a check for flipped faces in `intake`. The occasion was [model-anime-characters](https://github.com/kinithehound/character-modeling-skill.md/tree/0a03b064e46c3f1326985c26892fc2d5fbeffecc) by kinithehound, an agent skill for modelling, rigging and animating figures. It has no license, so nothing was copied: it served as a list of questions to put to this workshop, and the answers, code and measurements are our own. The posts and tutorials it links were opened as well.

## Where to start

From `skills/blender-workshop`:

- **The feet slide, or the engine needs a walking speed.** `python3 scripts/workshop.py feet walk.glb`, explained in `section planted-foot`
- **The leg jumps when IK goes off.** `section ik-fk-switch`
- **An arm whirls between two good keys.** `section rotation-flip`
- **Holes in the game, none in Blender.** `python3 scripts/workshop.py intake model.glb`, repair in `section mesh-intake`

## What was measured

`docs/evidence/motion_checks.py` builds legs with IK, shoes and a walk of exactly 1.2 m/s that lands on the heel and leaves over the toes. It then runs the code printed in the sections. Same results on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1:

```sh
blender -b --factory-startup --python-exit-code 1 -P docs/evidence/motion_checks.py
python3 -B -m unittest discover -s tests -p test_motion_workflow.py
python3 docs/evidence/motion_faults.py
```

| Question | Observation | Limit |
|---|---|---|
| Does `feet` find the speed of a walk in place? | 1.2 m/s in .blend, .glb and .fbx, below a *Subdivision*, and in a 30 fps clip, also as a GLB, which Blender reads at 24 fps; less than 1 mm of slide left. | A level floor, one constant speed in a straight line, soles without gaps. A walk in place along a curve is reported as sliding, 47 mm at 30° per second. |
| Does a rolling or turning foot count as sliding? | No. Rolling 0 mm, while the ankle bone of the same foot moved 45 mm. A turn of 60° on the heel, or on the heel and then the ball, below 2 mm. Reported: the same turn around a spot 60 cm behind the foot, and a turn during which the foot skids 18 cm. | One spot per contact, or two in turn. A turn that shuffles over more spots is reported. |
| Are two feet that drift together a walk in place? | No: without a foot that lifts it is reported as sliding. | A range that shows only part of a step is reported too; measure a whole cycle. |
| Shoes without weights, hanging on the foot bone? | Measured like skinned ones. | |
| Is a wrong travel found? | A figure at 1.5 m/s on steps for 1.2 m/s: both numbers are printed. | |
| Bézier or linear keys for a planted foot in place? | A step of 480 mm slid by 46 mm with default handles, by 0 mm with linear keys. | Two keys per contact. |
| Does the IK/FK script keep the pose? | Joints within 0.01 mm at the switch and in every earlier frame, with four bone rolls and pole angles, four rotation modes, a rig turned and scaled by 1.3. Without matching the leg jumped 400 mm. Two constraints on the foot are both switched. | Two-bone IK with target and pole bones in the same rig. |
| Does the rotation script repair the keys? | Between the keys up to 180° off before, 6.1° after, for quaternions and three Euler orders, on a bone and on the object, also where a program keeps the middle angle within 90° and turns the other two. The first run writes nothing, a further one after writing changes nothing. Keys of another object in the same action stay as they are. | One key every 4 frames of a fast turn; the rest is interpolation. A wheel that shall turn 360° between two Euler keys is listed as well. Keys of a rotation mode the bone no longer uses stay. *Axis Angle* keys are not read. |
| Does `intake` find flipped faces without false alarms? | Two turned faces on a ball: 8 edges, also in a GLB. 60 finished GLB models of several game projects: 57 without a report. The other three hold two different parts, and some triangles of both do face inwards (8 of 68, 176 of 1712). | Compares neighbors; a closed part that is inside out as a whole was reported before. |
| Can the normals be repaired directly on a GLB? | *Recalculate Outside* turned 8 wrong edges into 52. After *Merge by Distance* it left 0. | The ball above. |
| Where does a point of the front and side view lie in the oblique one? | `x cos a + y sin a`, checked against a camera at five angles. | Orthographic views, as on a model sheet. |

On an existing game character `feet` reported a walk in which both feet hang about 6 cm above the floor at the widest stride and scrape through it in both directions. The frame values confirmed that.

## What was taken over, and what was not

- **Taken up as questions:** contacts that must hold, controls that match before a switch, signs of quaternions, collapsed or turned faces in a delivered GLB, drawings checked against each other before modelling, a second row of hair behind gaps, the place of the human ear below animal ears.
- **Done differently:** the skill measures one point of a bone per contact and asks for separate heel and toe intervals. `feet` follows the soles, so rolling needs no intervals and the walking speed falls out of it.
- **Left out:** Cycles for every scene, because real-time looks need EEVEE and the receiver; a picture after every single attempt, `critic-loop` covers that with fewer; helpers for lofts and locks, `outline-loft` and `avatar-hair` do that.
- **From the linked posts:** the sheet with separate layers by [Yukichi](https://x.com/fe_yukichi/status/2132050622853820553) went into `avatar-sources`. [Kiaran Ritchie's test](https://x.com/kiaran_ritchie/status/2132892169233158294) of a model that keys a climb is the example in `planted-foot`; the video was transcribed and its frames looked at.

## Not run

A long prop on a bone, which raises the measured height and with it the limit of 1 %. Stairs, slopes and moving platforms; hands on a wall; Rigify's own switch; a retargeted recording; the second row of hair. No clip was played in an engine at the printed speed.
