# Shots and moving surfaces

Version 3.1 adds thirteen topics and three local checks for the step after modeling: a character moves, a shot tells something, a clip leaves Blender. It also changes what happens when a search finds nothing. Run commands from `skills/blender-workshop`.

## Where to start

- **A garment looks fine in the bind pose and breaks in the walk.** `python3 scripts/workshop.py strain take.blend Skirt` names the worst frame and the bones there. Render that frame, then read `section pose-strain`.
- **Two shots do not connect.** `python3 scripts/workshop.py cuts take.blend Hero` compares direction and speed on both sides of every bound camera. `section cut-match` explains the result.
- **A drawing has to become a head.** `grid` shows source-pixel coordinates, `fit` compares them, `section drawn-turn-angle` finds the yaw that matches a three-quarter drawing.
- **The action is over before anyone understands it.** `section read-timing`, then `beat-map` if there is music.

Exit code 0 means nothing was flagged, 1 means look at the reported place, 2 means the check could not run and says why. None of the commands saves a scene. `grid` writes one new PNG and refuses to overwrite.

## What was measured

Synthetic scenes with known answers are in [the tests](../tests/test_shot_workflow.py). The numbers quoted in the sections come from the two scripts below. Tests and scripts passed on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1:

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/anime_shot_checks.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/depth_control_pass.py
```

| Question | Observation | Limit |
|---|---|---|
| Does "30°" in a drawing mean 30° on a 3D head? | With eyes at ±25° on a rigid ball a flat camera keeps 63% of the far eye at 30°. 46% needs about 40°, or 34° with an 85 mm lens nine radii away. | Projection of a ball, not a face. |
| When does Grease Pencil noise change? | *Steps* 2 changes on frames 2, 4, 6. Drawings keyed on every odd frame change on 3, 5, 7 with *Keyframes*. | Generated lines, no artwork. |
| Does a layered picture survive depth? | Scaling a card by its distance leaves the resting picture unchanged; the parallax formula matched the camera projection. | Flat cards. |
| Does a depth pass stay stable? | Fixed limits and *Raw* kept a wall at 0.018 in three frames. Scaled per frame it went from 0.20 to 0.04. *Standard* lifted it to 0.144. | Cycles, one sample, 160 × 90 px. No video model was run. |
| What does *Apply Scale* do to a rig? | A bone-parented object ended up 2.10 m instead of 0.40 m above its joint. Location keys kept their old values. The recipe in `rig-resize` restored the object. | Factor 2, one simple rig. |
| Do springs survive a resize? | In a one-joint copy of the published VRM rule, doubling the length doubled the settling time. Doubling stiffness and gravity as well restored settling and droop. | No collision, no receiver. |

Three observations needed other software and are not part of the test suite:

- **VRM add-on 4.10.7** in Blender 4.5.18 and 5.3.1, with an avatar scaled by 2: *Apply Scale* alone exported a head capsule offset of 1.8 m instead of 0.1 m. With the recipe the exported offset, tail and radius were all exactly doubled. `stiffness`, `gravityPower` and `hitRadius` had to be multiplied by hand.
- **@pixiv/three-vrm-springbone 3.7.0**: a point 0.8 units away from a capsule on a node scaled by 2 was measured correctly with the tail untouched, and reported as a collision (−0.2) with the tail multiplied as the scaling guide says.
- **`strain` on four imported game characters**, 45 pairs of clip and mesh: no report of abrupt motion, seven surface reports. Renders were inspected for the most severe case, a skirt at 22% in the run and 6% in the walk. Both showed cloth wrapped around each thigh. The five reports between 1% and 2%, all on tight clothing, were not rendered.

`grid` had a modest effect for a reader that is already good: on two synthetic drawings one vision model read 14 known points with a mean error of 1.0 px from the plain picture and 0.3 px with the grid. Its main use is that `--mark` makes a wrong reading visible.

## Search: suggestions instead of a dead end

`find` used to answer only when a listed phrase appeared in the question. We wrote 63 questions in new wording before measuring, 46 of them about topics that 3.0 already had. Version 3.0 found 11 of those 46. Version 3.1 names the right topic first for 27 of them and lists it among at most three suggestions for 31. For the 17 questions about new topics it was 9 and 10. So wording still matters: about a third of the questions on older topics still miss.

A listed phrase still wins and returns the section. That makes each phrase a promise: it has to name its topic without any context. The first draft of 3.1 broke it. *Apply scale*, *upscale* and *on twos* hid older, better answers, for example `unity-export` behind `rig-resize`; in 73 generally worded questions the draft opened 32 sections that did not answer them. Narrowing those phrases left two, both already present in 3.0. But then a reviewer wrote 50 questions against the remaining phrases, and 28 of them opened the wrong section: *events overlap* or *face tracking* only make sense in context. Such wording is now a hint. It leads to a suggestion and never opens a section. One of the 50 is left, opened by *avatar*, which 3.0 already listed.

The same reviewer had written 75 everyday questions before opening the index, 38 of them on something the workshop covers. The right topic is now first for 25 and among three for 29 (3.0: 4). Five open a wrong section, all through short phrases older than 3.1, such as *mirror* for mirroring a pose. A few phrases on webcams and resizing avatars were added after reading these questions.

Without a listed phrase the reply starts with `No exact match` and gives topic names, never a section that might be mistaken for the answer. A suggested topic must share a word with the question in its name or listed phrases. Suggestions are still often beside the point when the workshop has nothing on a subject: 55 of the 73 general questions and 4 of 16 unrelated ones received some. Read the title before opening one.

The questions, the accepted topics and the replay are in the repository: `python3 tools/replay_lookup.py --base b636d5d`. All 1,188 phrases listed in 3.0 still open the same topic.

Response size with `o200k_base`: entry page 547 tokens (3.0: 504), a new topic 312–522 (median 385), a list of suggestions 36–85 (median 55).

## Source boundary

The starting point was [a list of 20 repositories](https://x.com/elessarxi/status/2135308953512731082) for making anime with a coding assistant. We read their documentation and the relevant source at the revisions below. Text and code in the workshop are our own; no upstream code, model, artwork or sample is included, and none of the tools is required.

| Project | Revision, license | Used for |
|---|---|---|
| [Claude Animation Base](https://github.com/JohnHeibel/ClaudeAnimationBase/tree/0ac8bf2b31942376cb6b8c4074715595d512acd2) | `0ac8bf2`, MIT | Reads and holds, expression switch, line boil |
| [HyperFrames](https://github.com/heygen-com/hyperframes/tree/20225c450a3033574e2127e50704189e1dc5a15d) | `20225c4`, Apache-2.0 | Measuring motion across a cut, push and pull |
| [Mesh Avatar Studio](https://github.com/shinshin86/mesh-avatar-studio/tree/239565b3b81d4d28ef4f25e720e54d01cdd2d946) | `239565b`, MIT | Stretch and second-difference metrics, coordinate grid |
| [LangCore Live2D Studio](https://github.com/Misakago/langcore-live2d-studio/tree/e259b2833eefd822c8b7baba7c9e8c0ab4f0dcb8) | `e259b28`, AGPL-3.0 | Published eye-width measurements only |
| [three-vrm](https://github.com/pixiv/three-vrm/tree/d381848d37a6342b9e4b0c1dc94a91e0d0b95648) | `d381848`, MIT | Springs and colliders at another scale |
| [Kalidokit](https://github.com/yeemachine/kalidokit/tree/6437947da2f889fdf241b84745b53082f9e881a8) | `6437947`, MIT | Hidden eye and wink rules for face capture |
| [See-through](https://github.com/shitagaki-lab/see-through/tree/fc4440db7c076518e313f378e28b1504e9886a95) | `fc4440d`, Apache-2.0 | Layer separation as input for 2.5D |
| [LayerDiffuse](https://github.com/lllyasviel/sd-forge-layerdiffuse/tree/b1e66511e3a405a9e671da0755fc5356e033e97f) | `b1e6651`, Apache-2.0 | Transparent elements as input for 2.5D |
| [Wan 2.2](https://github.com/Wan-Video/Wan2.2/tree/1ea34ff48f87168174e12956e200b1d908b1c5ff) | `1ea34ff`, Apache-2.0 | Clip length and rate |
| [AniSora](https://github.com/bilibili/Index-anisora/tree/6cdce3a17548d7ff0f2e05978469f134da25e68e) | `6cdce3a`, Apache-2.0 | Clip length and rate, frames at start, middle or end |
| [AniDoc](https://github.com/robbyant-research/AniDoc/tree/77e0696cea9df7bb1cd2c254ba21639d3a6ab8f8) | `77e0696`, Apache-2.0 | Line-art coloring as a use for a Blender line pass |
| [Video2X](https://github.com/k4yt3x/video2x/tree/7db9c18d6278bbad9c3eda0e4e4ae210f9a688eb) | `7db9c18`, AGPL-3.0 | Observed default: scene detection is off |

Read without adding a topic:

- [FramePack](https://github.com/lllyasviel/FramePack/tree/97fe5dbe06ac1f337ece08935b1076a35eefeeb9) generates long clips from one image and a prompt. We found no control input that Blender could feed.
- [ACE-Step 1.5](https://github.com/ACE-Music/ACE-Step-1.5/tree/2e59c9d00d62c86ddb3d3b779203a20663f001f7) accepts a tempo and a length. That only supports the advice in `beat-map` to choose the tempo first and measure the file afterwards.
- [CosyVoice](https://github.com/QwenAudio/CosyVoice/tree/06becc8476ae40d1cb9afe8143e7311e650a301c) and [Open-LLM-VTuber](https://github.com/Open-LLM-VTuber/Open-LLM-VTuber/tree/992309c0aa19845960228f880013d4685fde93b5) cover voices and conversation. `human-speech` already covers timing speech on a rig.
- [EasyVtuber](https://github.com/yuyuyzl/EasyVtuber/tree/f7dd2de4df93c878b0171f47346ff66414a863e6) and [Inochi2D](https://github.com/Inochi2D/inochi2d/tree/08aa172c65b2f908aa8393301ce6fa85415da4d7) animate 2D characters without a Blender step.
- [Remotion](https://github.com/remotion-dev/remotion/tree/777b161e6c879258c331ae5a08816c1614fde424) and [p5.js](https://github.com/processing/p5.js/tree/05375dd40876692195b4dbf3fe2f6eea6508b733) build video and drawings in code. Remotion's license depends on the size of the organization using it.

## Not tested

No video model, upscaler or layer separator was run. `face-capture`, `expression-switch` and `read-timing` are editing advice from the studied projects and have not been tried with an audience or a recorded take. The checks read geometry and projection. They cannot judge likeness, appeal, lighting or whether a joke lands.
