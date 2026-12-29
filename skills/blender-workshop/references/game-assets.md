# Game assets and retro looks

Original workshop writing by Noa3. Earlier lab measurements describe the stated fixture, not the reader’s scene.

- [Design the game asset from the player camera backwards](#chapter-game-art)
- [Retro graphics, reimaginings and machinery that belongs in its world](#chapter-retro-and-machines)
- [The import check before the first fix](#engine-matrix)
- [Make a three.js or Babylon.js page look like Blender](#web-viewer)

<a name="chapter-game-art"></a>

## Design the game asset from the player camera backwards

Start with a contract, not a triangle count. Record **purpose**, normal viewing distance/coverage in pixels, target device and renderer, scale, pivot, interaction, expected simultaneous copies and texture limits. A hand-held hero item and a row of 100 corridor lamps need different tradeoffs. No target supplied? State one illustrative target and separate measured facts from suggested budgets.

### From sketch to handoff

1. **Choose a silhouette and a point of contact.** For a portable lamp, preserve the handle opening, body/foot separation and a lens large enough to read at gameplay size. Mark the bottom-center pivot and grasp point before increasing topology. Place it next to a known-size object in a test level. A bright emissive panel should be a visual cue even if the runtime does not let it cast light.
2. **Define clean construction.** Split the editable source by function; keep the low-poly export's material count intentional. Model silhouette, occluding shapes and prominent bevels; prefer a bake or texture for flush screws, markings and distant seams. If using a high-to-low bake, agree on triangulation, normal map space and seams, use a cage or explicit ray-distance settings, and inspect both sides of narrow gaps.[13][12]
3. **Assign UVs for the way the asset is seen.** Check a numbered square grid, orient prominent faces and budget more area for near/readable ones. Share mirrored islands only when the art is truly symmetric. Give atlases padding at the smallest mip that will be sampled; test a reduced texture, not just the authoring sheet. A tileable trim sheet suits repeated architectural edges, an atlas suits many small related surfaces and a unique set suits a close hero. The course shows a checker before painting.[69]
4. **Choose a portable material response.** Metallic–roughness glTF describes base color and surface parameters, not an arbitrary Blender node graph.[20][63] For core glTF the metallic–roughness texture stores **roughness in G** and **metallic in B** as linear data; base-color texture encoding is distinct. glTF uses meters and a right-handed coordinate system. Inspect the *exported* axes rather than manually rotating a mesh twice.[74] Keep the export free of backing planes, cameras and collision meshes unless the runtime convention explicitly asks for them.
5. **Author LODs from the same source at the same pivot.** LOD1 should remove small bevel loops, interior recess detail or small markings before narrowing the handle opening. Compare identical framing and the screen size near a switch. A reduction percentage is meaningless if the silhouette jumps, the anchor moves or a material is replaced by accident.
6. **Give physics its own representation.** Start with simple convex shapes for rigid interactive props; use several if an important opening must remain traversable. A single convex hull around a handle closes its hole by design. For static scene geometry, Godot also supports importer-specific collision naming (`-colonly`, `-convcolonly`); these are not promises in the generic glTF standard.[65] Test both a ray that should hit and an offset ray that should miss. If players must reach through a hole, add a third ray *through the hole*.

### Which quality bar?

| Use | Spend on | Practical acceptance |
|---|---|---|
| Repeated background prop | Few material changes, instancing when the runtime supports it, shared maps and simple collision | Silhouette clear at typical distance, no sparkle at mip/LOD transitions; measure frame time with the expected copy count. |
| Near, interactive desktop prop | Grip clearance, action pivot, visible edges, believable highlight and named parts if animation requires them | Looks correct held and at rest; UVs survive import; motion and physics meaningfully match play. Record units and renderable mesh bounds. |
| Hero asset / close inspection | Clean topological shading, sharper texture allocation on focal features, readable material separation and a disciplined source mesh | Rotating grazing light reveals no waves on flat panels; logo and other unique marks are legible at actual output. A portfolio render does not validate game performance. |

**Count after export.** UV seams and hard normals may split render vertices. Count exported triangles and material primitives, not only edit-mode polygons; GPU draw calls depend on renderer, batching, passes and copies.[20] Godot's automatic mesh LOD uses a screen-space metric; two separate `.glb` files do not configure automatic LOD just by existing.[64] Make an explicit game-side policy or use the target importer's LOD feature, then test resolution, field of view and motion at the transition.

**Independent proof.** In the original workshop test, Godot's runtime document reader imported the actual mesh arrays. The test built convex physics shapes from the isolated proxy and ran a hit/miss pair during a physics step.[75][76][77] This was an integration smoke test, not a benchmark or proof of GPU visual parity. See [advanced lab results](lab-notebook.md#chapter-advanced-labs) for the scope and repeat the checks with your own assets.

<a name="game-budget"></a>

### Budget what the player can see, not the authoring mesh

**Action:** Set the actual camera, internal resolution, device and largest simultaneous copy count before choosing a budget. Record exported triangle and material/mesh counts, texture dimensions/format/mips and skinning cost. For a first small test use one visible character and one palette atlas; increase only after measuring the target, not because a hero render has more detail. Give the eye/label sufficient texels at the lowest expected mip, with padded UV islands. Keep contact and pivot identical across variants. Remove interior geometry/details before a crop that defines the silhouette or a moving joint. After reducing, check thin trims and clothes with `layers` (`cover-check`).

**Pass:** In the target runtime, capture both sides of the LOD change, then run an out-and-back sweep during a representative clip. Compare imported and overridden shaders at one fixed distance before testing the switch. Automatic simplification and swapping authored mesh variants are different controls; identify which is active before tuning thresholds. Measure primitives, draw calls and GPU frame time at the intended copy count. One camera capture proves readability, not a platform budget. For a missing mouth or lid start with the [line-width A/B](quick/outline-distance.md).

<a name="unity-export"></a>

### Inspect the import and material replacement in Unity

**Action:** Name the Unity version and pipeline (Built-in, URP or HDRP). Unity 6's [Model Importer](https://docs.unity3d.com/6000.0/Documentation/Manual/ImportingModelFiles.html) supports FBX; use `.glb` only with a named importer such as [glTFast 6.14](https://docs.unity3d.com/Packages/com.unity.cloud.gltfast@6.14/manual/ImportEditor.html). Export a named clip and the intended pivot, normals and image data. Use a separate runtime material for dynamic face response; choose the matching pipeline shader and test under one designated key.

**Pass:** In Game view at native resolution, compare one known height and pivot, facing, first and bent poses, then the material under the same camera/light before and after replacement. Do not approve a pink material, mismatched tangents, missing blend shape or bad clip from a Blender preview. Turn multiple rendering changes into individual controls; a static baked albedo is not a working dynamic shader. Documented procedure, not a tested Unity build in this edition.

<a name="engine-matrix"></a>

## The import check before the first fix

**Action:** Put the untouched export beside a 1 m cue with an asymmetric front mark. Record importer, renderer and player camera. Fix coordinates, scale and facing first; animation naming and morphs second; materials third. glTF is right-handed, +Y up, metres, asset front +Z by specification — a second "fix" rotation in the receiver is usually one conversion too many.

**Pass:** The workshop's verified row: the original `Courier.glb` into Godot 4.5.1 kept 93 mesh instances, 168 surfaces, feet at 0.000 m, height 2.044 m, the named clip and all 32 unlit materials (`docs/evidence/godot.md` in the workshop repo). Unity, Unreal and three.js rows are documented-untested; the full matrix — LOD, collision, lightmap UVs, ORM packing, extension rules — is `docs/research/engine-delivery-matrix.md`.

**If it fails:** Pink or blank → load the uncompressed, embedded copy before touching the shader. Sideways, mirrored or huge → remove the second axis or scale conversion, don't rotate the camera. Frozen clip or missing expression → separate a missing `targets` morph from a missing animated weight. Popping or double marks → disable automatic mesh LOD while tuning authored visibility ranges.

<a name="chapter-retro-and-machines"></a>

## Retro graphics, reimaginings and machinery that belongs in its world

**By Noa3.** Write down what the audience should recognize before adding a retro filter or calling the asset futuristic. Use a color thumbnail, a moving camera and one functional detail as three different tests. These are design workflows; no era-accurate hardware implementation is claimed.

### PS1 versus PS2: choose a particular game and signal path

<a name="retro-ps1"></a>

#### Before adding PS1 wobble, isolate which artifact you want

The original PlayStation's affine texture interpolation can warp a slanted surface; quantized vertex placement and texture warping are different artifacts, and dithering is another choice entirely.[376] For a PS1-inspired asset start with a low-polygon silhouette, deliberate triangulation, small painted textures, limited value ramps and a low internal render resolution scaled to the delivery size. In Blender an Image Texture can use Closest interpolation; this reproduces nearest sampling, **not** affine interpolation or vertex snapping.[387] Exaggerate only the artifact present in your reference. For actual affine mapping in a suitable target shader, interpolate UV without perspective correction; an offline visual approximation is not console emulation. Compare a diagonal checker during a gentle dolly. If the checker swims while the mesh is entirely still under a static camera, that is not useful PS1 character.

<a name="retro-ps2"></a>

#### A PS2-inspired look is not a PS1 wobble filter

The PlayStation 2 Graphics Synthesizer applies perspective correction and supports bilinear/trilinear filtering with mipmaps; do not simply turn PS1 wobble up and rename it PS2.[377] Identify one game's geometry density, painted/baked lighting, vertex colors, alpha cards, fog distance and composited effects. In Blender block with modest geometry, author selective bevels and texture density, and light to the original scene's value groups. Separate display/scanline simulation from asset art: export a clean render first, then compare a delivery-display treatment. Tests: static close-up for palette/UV filtering, face or wheel silhouette in motion, distant clutter, a second camera that reveals where detail runs out. There is no universal PS1/PS2 triangle count or native presentation resolution for every title.

### Remaster, remake or reimagination?

Define the promise for *this* audience with a side-by-side board: **keep**, **translate**, **reinterpret**. A remaster brief might prioritize original geometry, camera and timing with cleaner presentation. A remake can rebuild form and materials while retaining a landmark, color hierarchy and emotional beat. A reimagination can deliberately change them, but should identify what still makes the work recognizable. These are working definitions, not a consumer survey. In the Resident Evil 4 remake interview, producer Yoshiaki Hirabayashi stresses respect for the original while noting different players cherish different things.[370]

Pick one iconic angle, one traversal or performance beat and one nuisance the old constraints imposed. Compare the new composition at the original shot's size and with sound off. Ask a returning viewer *what they recognized* and a newcomer *where they would look or go*. If the landmark vanishes behind physically correct clutter, restore its value and shape hierarchy rather than copying every polygon. Do not present a small feedback test as proof of what all fans want, or reproduce protected designs/assets without appropriate rights.

### Sci-fi, vintage and retrofuturism

“Vintage” specifies a time, available fabrication and a use history; “sci-fi” specifies what the imagined technology can do. They are not opposites. Design one working panel three ways: stamped metal, replaceable engraved plates, incandescent indicator and captive screws for a chosen historical reference; sealed modules, service hatches and embedded displays for one future; old housings retrofitted with future electronics for a hybrid. Put one access operation in the shot. Assign wear to the grip and replaceable part, not every bevel. Test a monochrome silhouette and remove labels: if the two eras are only sepia versus neon, revisit construction and interface logic.

### Grounded and game-readable spacecraft

On Voyager the antenna pointing, science instruments and command/attitude subsystems are visibly related to mission requirements.[372] For an original grounded spacecraft, write a mission first: where does it collect energy, reject heat, observe, communicate and dock? Block the craft and the clear fields of view of dish, instrument and radiator. Add service panels and insulation only after that layout makes sense. Give specular fragments a controlled size against a dark background, and check that the craft still reads from its intended solar direction. For a game-like ship, preserve these cues but exaggerate orientation, silhouette and faction color at play distance; make the thruster axis, camera side and collision proxy intentional. Compare one still hero image **and** a moving player-sized silhouette. Detail budgets and silhouettes of real craft are references, not requirements for fictional propulsion.

### Robots: hard shell, soft joint, readable performance

Choose industrial manipulator, humanoid service robot, toy, or graphic mecha. Name the task, reach, support polygon and service access; block the mechanism with rigid links and pivot axes. Sweep each joint to both working extremes *before* fitting shells. For a service robot leave room for cables/bellows and human controls; for an industrial arm read axis order and end-effector; for anime mecha favor characteristic limb proportions and clear joint silhouettes. Use hinge parents/limits for truly rigid pieces, a deform rig for bellows, and shape correctives only where a real flexible cover could stretch. Verify shielding/cables do not pass through the joint in the mid-pose, and that the stand/feet carry the load. Changing armor scale, line weight and value grouping should create style, not conceal a broken pivot.

### Sources

[370] https://www.gamepressure.com/newsroom/interview-yoshiaki-hirabayashi-about-resident-evil-4-remake/z75297 — Out of Love to Original. Interview with Yoshiaki Hirabayashi about Resident Evil 4 Remake
[372] https://science.nasa.gov/mission/voyager/spacecraft — Spacecraft - NASA Science
[376] https://www.copetti.org/writings/consoles/playstation — PlayStation Architecture | A Practical Analysis
[377] https://www.copetti.org/writings/consoles/playstation-2 — PlayStation 2 Architecture
[387] https://docs.blender.org/manual/en/4.5/render/shader_nodes/textures/image.html — Image Texture Node - Blender 4.5 LTS Manual

<a name="web-viewer"></a>
## Make a three.js or Babylon.js page look like Blender

**Action:** Settle the view transform first. Blender starts with AgX, both viewers with none. The last column is the largest difference on ten flat test colors, in levels of 255, in one desktop browser.

| Blender view | three.js r188 | Babylon.js 9.40 | three.js / Babylon.js |
|---|---|---|---|
| Standard | `NoToneMapping`, its default | its default | 1 / 5 |
| Khronos PBR Neutral | `NeutralToneMapping` | `TONEMAPPING_KHR_PBR_NEUTRAL` | 6 / 9 |
| ACES 1.3 (Blender 5) | `ACESFilmicToneMapping` | `TONEMAPPING_ACES` | 48 / 11 |
| AgX | `AgXToneMapping` | not built in | 32 / – |

- **Lamps:** export with *Punctual Lights* and *Lighting Mode ▸ Unitless*. One sun, point or spot on a matt wall then matched within 2%; with the default mode it was about 690 times too bright in three.js. In 5.2.6 LTS switch the scene to EEVEE before exporting: with Cycles active a sun of 3 was written as 1.
- **Missing:** area lights, the world and procedural nodes are not exported. Noise on *Roughness* vanished without a warning. Bake it, and rebuild lights in the page.
- **Camera move:** export with *Cameras*. Frame `f` plays at `f / fps`, not `(f - 1) / fps`, unless *Set All glTF Animation Starting at 0* is on. At 29.97 fps the times in the file are 0.2% too short, 0.12 s after a minute; use a whole frame rate when sound has to match. For a zoom add *Export Animation Pointer* and animation mode *Scene*; the default *Actions* wrote it only in 5.3.1. Babylon.js then plays it. three.js keeps the lens fixed: move the camera or set `fov` in code.
- **Effects:** the `postprocessing` package maps tones in its own `ToneMappingEffect`, by default AgX. Leave the renderer at `NoToneMapping` and use half-float buffers.

**Pass:** Put patches of gray, skin and your brand color beside the model. At the same frame and size page and render differ by no more than you accept. Repeat it on a phone; we did not test one.

**If it fails:** All white → lamp units. Dull and gray → tone mapping runs twice. Black → only area lights. A still page needs them → three-gpu-pathtracer supports area lights; compare it with Cycles first. Theatre.js offers a camera timeline in the browser, but its public repository has rested since April 2024 and its editor is AGPL-3.0.
