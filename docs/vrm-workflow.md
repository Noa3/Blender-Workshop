# From Blender to VRM and live programs

Version 3.6 adds three topics, code for a fourth and a step for layered pictures. They came out of a [list of 20 projects around virtual characters](https://x.com/Jackmudr/status/2137560898793542011) and a [post on layered figures](https://x.com/yskim_3271/status/2137752830035603515), both read on 2026-12-29. What fits drawn 2D figures went into [Anime Studio](https://github.com/Noa3/Anime-Studio) instead.

## Where to start

From `skills/blender-workshop`:

- **The figure has to leave Blender as VRM.** `python3 scripts/workshop.py section vrm-export`
- **White shadows, solid lashes after switching to MToon.** `section soft-vrm`
- **Braids, ribbons and tails should swing.** `section vrm-spring-chain`
- **Which file does my program want?** `section avatar-receivers`
- **A drawing with clothes in layers.** `section layered-cutout`

## What was measured

VRM add-on 4.10.8 with VRM 1.0 on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1, the same result on all three. The figure is built by script: 17 body bones in an A-pose, six face keys, a braid of four bones.

| Question | Observation | Limit |
|---|---|---|
| Does "finished" mean that the figure is right? | No. Head assigned to an arm bone, figure looking along +Y, figure 1.5 cm to the head: the add-on alone exported all three without an error. The printed code stops on each, and also on strange or unbound meshes, curves, texts and collection instances, meshes locked against selection (the add-on leaves them out), a locked rig (it writes all meshes without their bones), a missing author, a figure off the floor, a rig set to VRM 0.x, a branching or incomplete spring. | Three were compared with the add-on alone, the others only refused. |
| Does an A-pose have to be changed first? | No, the file holds a T-pose, hands at shoulder height. | Default setting of the add-on. |
| Do face keys survive a *Subdivision*? | Yes, all six, on the finer mesh. | *Mirror* was tried by hand in 5.3.1 only. |
| Which moods stay empty? | 8 of 18 presets with six ARKit keys: angry, sad, relaxed, neutral and the four look directions. | With all 52 keys fewer stay empty. |
| Does the last bone of a braid swing? | Without an end it stood still. With one the four bones turned 55, 53, 77 and 82 degrees while the hips moved to and fro. | three-vrm 3.7.0, default stiffness. |
| Is the add-on's answer always the same? | Not in a session where rigs were deleted: it remembers bones by their address in memory until a file is opened. A test that built one figure after another without opening a file failed in 1 of 70 runs on macOS, with wrong bones on a correct rig; with a new file per figure in 0 of 70. | One run in 70 does not prove the cause. With such leftovers put in by hand, the add-on refused a correct figure. |
| What happens on a second run? | A renamed bone keeps its spring with the tuned stiffness, the title stays, no second end bone. | Springs taken off the list stay until you remove them in the panel; the code prints all. |
| What does the MToon switch change? | Shade color white, transparency gone, image multiplied by the old color. The printed code keeps `BLEND` and `MASK` with its threshold and tints the shadow. | *Principled* with one image or one color. Tiling, a UV Map node, a separate mask, an alpha slider, muted or inverted thresholds and other shaders are refused with a message. A second node with the same image file counts as its alpha: Blender's FBX import makes one. The threshold is found by calculating the nodes for 1001 alpha values, so it is exact to 0.001. Not noticed: materials linked from another file, the alpha of an image used as its color. |
| How many of the 52 tracking expressions do something? | 6 with six keys. The add-on writes the other 46 as well, empty; `vrm-export` reads the finished file and names them, also when a key was renamed after an earlier run. | They stay in the file: the guide of VMagicMirror asks for all 52. |

```sh
blender --command extension install-file -r user_default -e VRM_Addon_for_Blender-Extension-4_10_8.zip
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/vrm_checks.py
python3 docs/evidence/vrm_faults.py
```

The second script breaks the printed code in 39 places and expects a check to fail for each. `docs/evidence/vrm_receiver.mjs` opens the files in three-vrm in a headless browser; it is not part of the test suite.

Two characters of a private game went through the same code: all human bones were recognized, and hair, lashes and T-pose were right in three-vrm; the hair kept its threshold of 0.42. They have no face keys, so their expressions stayed empty.

## Not run

- Any of the live programs. What is said about them comes from their own pages.
- VRM 0.x (needed for VSeeFace), VRChat, Unity, a figure with all 52 face keys.

## Selection

| Project | License | Verdict |
|---|---|---|
| [VRM Add-on](https://github.com/saturday06/VRM-Addon-for-Blender) | MIT or GPL-3.0-or-later | **Used:** `vrm-export`, `vrm-spring-chain`, `soft-vrm`, `avatar-receivers` |
| [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) | GPL-3.0-or-later since 2.4.0, MIT before | Covered before: `live-blender` |
| [lilToon](https://github.com/lilxyzw/lilToon), [UniVRM](https://github.com/vrm-c/UniVRM) | MIT | Named in `avatar-receivers`, Unity only |
| [TalkingHead](https://github.com/met4citizen/TalkingHead) | MIT | Named: wants other bones and keys than a VRM |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) | Apache-2.0 | Named: 51 of the 52 ARKit keys |
| [XR Animator](https://github.com/ButzYung/SystemAnimatorOnline) | own terms | Named: body recording as BVH |
| [VMagicMirror](https://github.com/malaybaku/VMagicMirror), [AIRI](https://github.com/moeru-ai/airi) | MIT | Named: take VRM |
| [AITuberKit](https://github.com/tegnike/aituber-kit) | own license, commercial use paid | Named with this warning |
| [VTube Studio API](https://github.com/DenchiSoft/VTubeStudio), [Persona Engine](https://github.com/elevenyellow/handcrafted-persona-engine) | MIT, see repository | Named as Live2D only |
| [OpenSeeFace](https://github.com/emilianavt/OpenSeeFace), [Voice Changer](https://github.com/w-okada/voice-changer), [OBS Studio](https://github.com/obsproject/obs-studio) | BSD-2-Clause, MIT, GPL-2.0 | Left out: live operation, no Blender step |
| [Iki](https://github.com/zeikar/iki), [Mesh Avatar Studio](https://github.com/shinshin86/mesh-avatar-studio), [See-through](https://github.com/shitagaki-lab/see-through), [Still2Rig PSD](https://github.com/shinshin86/still2rig-psd), [Live2D Add Motion](https://github.com/shinshin86/live2d-add-motion-sample-web-ui) | MIT, Apache-2.0 | 2D figures: judged in Anime Studio |
