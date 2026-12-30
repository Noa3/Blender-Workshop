# Game assets and retro looks

Original workshop writing by Noa3. Earlier lab measurements describe the stated fixture, not the reader’s scene.

- [Design the game asset from the player camera backwards](#chapter-game-art)
- [Retro graphics, reimaginings and machinery that belongs in its world](#chapter-retro-and-machines)
- [The import check before the first fix](#engine-matrix)
- [Make a three.js or Babylon.js page look like Blender](#web-viewer)
- [Export a figure as VRM](#vrm-export)
- [Let hair swing in a VRM](#vrm-spring-chain)
- [What a live program wants](#avatar-receivers)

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

<a name="godot-names"></a>
## Check names before Godot turns an object into something else

**Action:** Run `python3 scripts/workshop.py engine godot model.glb`. It needs no Blender. Godot reads hints from the end of a name, after `-` or `_`, in any case, and ignores digits behind it: `Front_Wheel`, `Window_Col.001`. With `$` the hint counts anywhere in the name. Rename in Blender (`WheelFront`), or switch off *nodes/use_name_suffixes* in the import settings.

| Ending | An object with a mesh | An empty or a light |
|---|---|---|
| `col`, `convcol` | stays and gets a collision body | nothing |
| `colonly`, `convcolonly` | turns into an invisible collision body | nothing |
| `rigid` | becomes a rigid body and falls | nothing |
| `vehicle`, `wheel` | goes under a vehicle body or wheel | the same |
| `navmesh`, `occonly` | turns invisible: navigation, occluder | nothing |
| `occ` | stays and gets an occluder | nothing |
| `noimp` | is left out | is left out |

The **mesh data** name counts too for `col`, `convcol` and `occ`: an object called `Wall` whose mesh is still called `Crate_col` gets a collision body. Materials: `alpha` makes them transparent, `vcol` uses vertex colors. An animation whose name begins or ends with `loop` or `cycle` repeats, so `Bicycle` does and `Walk_Loop_fast` does not.

**Pass:** Every CHECK is gone. A NOTE is a hint written with a hyphen, as in the Godot manual, so probably on purpose. The animations listed as repeating are those that should.

**If it fails:** An object is still missing → look at its material and scale in `godot-export`. Names are fine, but the collision is wrong → `-col` uses all triangles, `-convcol` one convex hull; build a simple shape with `-colonly` for anything that moves.

<a name="roblox-limits"></a>
## Check a model against the published limits of Roblox

**Action:** Export a GLB beside the FBX and run `python3 scripts/workshop.py engine roblox model.glb --kind rigid`. It needs no Blender. Kinds: `mesh` (default), `rigid` and `layered` for accessories, `body` for a character.

| | Triangles | Meshes | Images |
|---|---|---|---|
| `mesh` | 20,000 each | any | 4096 px |
| `rigid` | 4,000 | one | 2048 px |
| `layered` | 4,000 | one, with `NAME_InnerCage` and `NAME_OuterCage` | 2048 px |
| `body` | head 4,000, torso 1,750, each arm and leg 1,248 | 15, each with an outer cage | 2048 px |

2048 is the limit for the Marketplace. For all of them: one material per mesh, at most 4 bones per vertex, no weight on the root bone, bones at scale 1, one clip per file. The torso limit counts upper and lower torso together, a limb its three parts.

The 15 parts end in `_Geo`: `Head`, `UpperTorso`, `LowerTorso`, and for `Left` and `Right` each `UpperArm`, `LowerArm`, `Hand`, `UpperLeg`, `LowerLeg`, `Foot`. The outer cage of `LeftHand_Geo` is `LeftHand_OuterCage`.

FBX from Blender as Roblox describes it: *Path Mode* Copy with *Embed Textures*, *Apply Scalings* FBX Unit Scale, *Add Leaf Bones* off, *Bake Animation* only for a clip. `make --out model.fbx` writes with these settings; add `"join": true` and use one material.

**Pass:** No CHECK. Then import into Studio: this compares numbers and names with the published pages, it is no upload test.

**If it fails:** Too many triangles → `mesh-rebuild` or `lod`. More than 4 bones → *Limit Total* with 4, then *Normalize All*. Several materials → bake them into one image (`material-textures`). Holes, inner faces and flipped faces, which Roblox also refuses → `intake`. Limits change; compare the page named in the sources when an upload is refused.

<a name="curves-to-cards"></a>
## Turn hair curves into cards before they leave Blender

**Action:** glTF knows no hair. A *Hair Curves* object arrives in the GLB as an empty, and the exporter does not warn. Run this with the groomed hair and the head it grows on, then export the new object instead:

```python
import bpy
from mathutils.bvhtree import BVHTree

def hair_cards(hair, head, width=.008, every=1, strips=4):
    if hair.type != 'CURVES' or head.type != 'MESH': raise ValueError('expected hair curves and the head mesh')
    graph = bpy.context.evaluated_depsgraph_get()
    skin, world = BVHTree.FromObject(head, graph), hair.matrix_world
    into, back = head.matrix_world.inverted(), head.matrix_world.to_3x3().inverted().transposed()
    points, faces, uvs = [], [], []
    for number, curve in enumerate(list(hair.evaluated_get(graph).data.curves)[::every]):
        line, side, start, u, way = [world @ p.position for p in curve.points], None, len(points), number % strips / strips, [0]
        for a, b in zip(line, line[1:]): way.append(way[-1] + (b - a).length)
        if not way[-1]: continue
        for i, p in enumerate(line):
            along = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            flat = along.cross((back @ skin.find_nearest(into @ p)[1]).normalized())
            if side is None or flat.length > .2: side = flat.normalized() * width / 2
            points += [p - side, p + side]
            if i:
                k, low, high = start + 2 * i, way[i - 1] / way[-1], way[i] / way[-1]
                faces.append((k - 2, k - 1, k + 1, k))
                uvs += [(u, low), (u + 1 / strips, low), (u + 1 / strips, high), (u, high)]
    mesh = bpy.data.meshes.new('HairCards')
    mesh.from_pydata(points, [], faces)
    for corner, uv in zip(mesh.uv_layers.new(name='UVMap').data, uvs): corner.uv = uv
    mesh.shade_smooth()
    hair.users_collection[0].objects.link(bpy.data.objects.new('HairCards', mesh))
    print(len(faces) * 2, 'triangles')

hair_cards(bpy.data.objects['Hair'], bpy.data.objects['Head'], every=8)
```

`every=8` keeps each eighth strand: a card is wider than a hair. The picture holds `strips` locks side by side, roots at the bottom, transparent between the hairs. For a clean cut-out put a *Math* node set to *Round* between its Alpha and the shader; the GLB then says `MASK`. Leave *Backface Culling* off and bind the cards to the head bone.

**Pass:** The GLB lists a mesh for the hair. No scalp shows from the front, the side and above at the distance of the game; `hair-cards` says how to refine it.

**If it fails:** Hair thins out with distance → draw the hairs thicker toward the tips or lower the threshold; Godot 4.8 shows it as *Alpha Scissor Threshold*, 0.5 after *Round*. Cards stand on edge → wrong head object. Bald spots → lower `every`, or paint the scalp in hair color. Particle hair → convert it to curves first.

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

<a name="vrm-export"></a>
## Export a figure as VRM

**Action:** Install *VRM format* from *Preferences ▸ Get Extensions* (here 4.10.8). The figure stands on the floor and looks along −Y; modifiers and an A-pose may stay. Do colors (`soft-vrm`) and swinging hair (`vrm-spring-chain`) first. On a copy:

```python
import bpy, json
RIG, AUTHOR, OUT = 'Rig', '', '/full/path/figure.vrm'
rig = bpy.data.objects[RIG]
ext = rig.data.vrm_addon_extension
vrm = ext.vrm1
assert ext.spec_version == '1.0', 'Set to VRM 0.x: switch to 1.0 in the VRM panel'
assert not rig.hide_select, 'Make the rig selectable, else no mesh gets its bones'
loose = [o.name for o in bpy.context.visible_objects if (hasattr(o.data, 'materials') or o.instance_collection) and not (
    o.type == 'MESH' and not o.hide_select and (o.parent == rig and o.parent_type == 'BONE' or
                                                any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers)))]
assert not loose, f'Hide, or make selectable meshes with an Armature modifier for {RIG}: {loose}'
if not any(a.value for a in vrm.meta.authors):
    assert AUTHOR, 'Fill in AUTHOR'
    vrm.meta.authors.add().value = AUTHOR
vrm.meta.vrm_name = vrm.meta.vrm_name or RIG
bpy.ops.vrm.assign_vrm1_humanoid_human_bones_automatically(armature_object_name=RIG)
human = {k.value: rig.matrix_world @ rig.data.bones[h.node.bone_name].head_local for k, h in
         vrm.humanoid.human_bones.human_bone_name_to_human_bone().items() if h.node.bone_name}
head = human.get('head')
assert head and head.z == max(p.z for p in human.values()), 'Wrong bones: assign them in the VRM panel'
assert human['leftHand'].x > head.x > human['rightHand'].x, 'Turn it to look along -Y, or swap left and right'
feet = min(p.z for p in human.values())
assert .3 < head.z < 3 and abs(feet) < .3, f'Head at {head.z:.3f} m, feet at {feet:.3f} m: scale it, put it on the floor'
bpy.ops.vrm.assign_vrm1_expressions_automatically(armature_object_name=RIG)
assert bpy.ops.export_scene.vrm(filepath=OUT, armature_object_name=RIG) == {'FINISHED'}, 'Not exported'
data = open(OUT, 'rb').read()
moods = json.loads(data[20:20 + int.from_bytes(data[12:16], 'little')])['extensions']['VRMC_vrm']['expressions']
print('EMPTY', [n for kind in moods.values() for n, mood in kind.items() if not any('Binds' in k and mood[k] for k in mood)])
```

**Pass:** No error. Moods after `EMPTY` do nothing: bind keys to those you need. In the destination look at arms, blink and vowels (`aa` opens the jaw by half).

**If it fails:** *Not exported* → the console names the missing bone. *Wrong bones* or *Not exported* on a correct rig → save and open the file again: the add-on can mix it up with a rig deleted in this session. A part is missing → it was hidden. All moods empty → only key names of ARKit, MMD, VRChat and Ready Player Me are known. The add-on alone accepted a head on an arm, a figure looking along +Y and one 2 cm tall. Run on 4.5, 5.2 and 5.3; opened only in three-vrm 3.7.0.

<a name="vrm-spring-chain"></a>
## Let hair and ribbons swing in a VRM

**Action:** Every lock is a chain of bones without branches, weighted to the hair. The last bone of a chain never swings, so this gives it an end, then makes one spring per chain. Run it before `vrm-export`:

```python
import bpy
RIG, SPRINGS = 'Rig', ['braid1']    # first bone of each lock or ribbon
rig = bpy.data.objects[RIG]
ext = rig.data.vrm_addon_extension
assert ext.spec_version == '1.0', 'Set to VRM 0.x: switch to 1.0 in the VRM panel'
springs = ext.spring_bone1.springs
for first in SPRINGS:
    chain = [rig.data.bones[first]] + rig.data.bones[first].children_recursive
    assert all(len(b.children) < 2 for b in chain), f'{first} branches: list each branch'
    names = [b.name for b in chain]
    if not names[-1].endswith('_end'):
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        last, end = rig.data.edit_bones[names[-1]], rig.data.edit_bones.new(names[-1] + '_end')
        end.parent, end.head, end.tail, end.use_deform = last, last.tail, last.tail * 1.5 - last.head * .5, False
        names.append(end.name)
        bpy.ops.object.mode_set(mode='OBJECT')
    old = {j.node.bone_name for s in springs for j in s.joints}.intersection(names)
    assert not old or len(old) == len(names), f'{first}: remove its incomplete spring in the VRM panel'
    if not old:
        spring = springs.add()
        spring.vrm_name = first
        for name in names:
            spring.joints.add().node.bone_name = name
print('SPRINGS', [s.vrm_name for s in springs])
```

New joints have stiffness 1, drag 0.5 and no gravity. Tune them in the VRM panel under *Spring Bone*; another run keeps your values. Against hair in the neck add colliders there (not run here).

**Pass:** One entry per lock. In the destination every link swings in a quick turn, also the last one, and comes to rest.

**If it fails:** *Incomplete spring* → the chain got longer or its parts were changed; remove that spring and run again. An entry you no longer want stays until you remove it in the panel. Nothing swings → the mesh has no weights on these bones. Measured in three-vrm 3.7.0: four links turned 55 to 82 degrees while the hips moved to and fro; without the end bone the last one stood still.

<a name="avatar-receivers"></a>
## Which file and which keys a live program wants

**Action:** Choose the program first; it decides names and format. Taken from the projects' own pages, December 2026:

| Destination | File | Face |
|---|---|---|
| VMagicMirror, Warudo, AIRI, AITuberKit | VRM (`vrm-export`) | VRM presets: blink, five vowels, moods |
| VMagicMirror with *Perfect Sync* | VRM | also 52 expressions named like the ARKit keys |
| VSeeFace | VRM **0.x** only, which `vrm-export` does not write | presets of VRM 0.x, set in the add-on's panel |
| TalkingHead in a web page | GLB, Mixamo bone names, root `Armature` | 52 ARKit keys and 15 `viseme_…` keys on the mesh |
| Unity 2022.3 or later | VRM through UniVRM, or FBX (`unity-export`) | presets, or your own |
| VTube Studio, Persona Engine | Live2D | none: no 3D models |

- **Webcam:** MediaPipe sends 51 of the 52 ARKit keys. `tongueOut` is missing, so give it a hotkey.
- **Body by webcam:** XR Animator records BVH, VMD or glTF. Bring BVH in through `human-retarget`.
- **lilToon** is a Unity shader and is not part of a VRM. Set MToon for the VRM and lilToon in Unity.
- **Money:** AITuberKit needs a paid license for commercial use, and sample avatars carry terms of their own.

For *Perfect Sync*, check the 52 names with `keys FILE.blend Face --arkit`, then make the expressions and run `vrm-export`:

```python
import bpy
RIG = 'Rig'
ext = bpy.data.objects[RIG].data.vrm_addon_extension
assert ext.spec_version == '1.0', 'Set to VRM 0.x: switch to 1.0 in the VRM panel'
bpy.ops.vrm.assign_vrm1_expressions_from_arkit(armature_object_name=RIG)
print(len(ext.vrm1.expressions.custom), 'custom expressions')
```

`EMPTY` then names those without effect. Leave them in: VMagicMirror's guide asks for all 52 and allows empty ones.

**Pass:** `EMPTY` holds only keys you left out on purpose. In the program every tracked key moves the face, and a blink under a smile still closes (`blink-mix`).

**If it fails:** Face frozen with tracking on → names differ, or its expression is in `EMPTY`. The mouth moves twice → vowels and tracking run together; switch one off. Only the block was run here, none of the programs.
