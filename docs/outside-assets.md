# Outside models, places and web viewers

Version 3.2 adds sixteen topics and one local check for things that were not built in Blender: a generated or scanned mesh, a downloaded texture, a splat scan, real terrain, a camera solved from photos. It also covers the way out, into a three.js or Babylon.js page. Run the `workshop.py` commands from `skills/blender-workshop`.

## Where to start

- **A model from a generator, a scan or the web.** `python3 scripts/workshop.py intake model.glb` finds hidden faults and says where to look. Read `section mesh-intake` for the order of repairs, then `mesh-rebuild` if the mesh has to bend.
- **A sleeve or button stays behind when the arm bends.** `intake figure.blend` counts vertices without a bone. `section skipped-weights` shows how to transfer weights from a closed copy.
- **Bricks like loaves, or shadows painted into the texture.** `texture-real-size` and `generated-textures`.
- **A place instead of an object.** `room-walk`, `real-terrain`, `splat-scene` and `panorama-world`, each with the limit at which it stops working.
- **The web page looks different.** `web-viewer` compares color, lamps and camera with Blender.

`intake` reads .glb, .gltf, .obj, .fbx and .blend in a separate Blender process and changes nothing. It looks at the stored meshes of the active scene, hidden ones too, without modifiers, and lists meshes that it left out, for example from another scene. Open rims, doubled surfaces, hidden shells, crumbs, parts facing inwards and vertices without a bone come with positions; invalid vertices and triangles without area are counted, images with unused transparency are named. The text shows the first places, `--json` more of them. Exit code 0 means nothing was flagged, 1 means look at the reported place, 2 means the check could not run and says why. Use files from people you trust.

## What was measured

Every scene is built by the scripts, so the right answer is known. The first script passed on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1 with the same numbers, except for the two that are given as a range; its splat part needs 5.3. The third passed on the same three versions with three.js r188, Babylon.js 9.40.0 and Chromium. Run them from the root of the repository:

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/outside_assets_checks.py
python3 docs/evidence/room_walk.py
python3 docs/evidence/web_viewer_checks.py FOLDER     # its first lines name the npm packages
```

| Question | Observation | Limit |
|---|---|---|
| Why does a GLB fall apart when it is reduced? | One closed body of 1,986 vertices came back as 6 parts. Reduced to a tenth it had 216 to 219 open edges, changing from run to run; merged first none. | One body, *Decimate* in collapse mode. |
| Do touching parts stay apart? | No: two boxes that share the place of one face became one part with four edges of more than two faces. Merged one at a time they stay two. | Two cubes. |
| Does merging spoil the shading? | *Merge by Distance* left the stored normals of a hard-edged cylinder alone. The same merge through `bmesh.ops.remove_doubles` bent them by up to 5.8°. | One cylinder from a GLB. |
| May cloth go through a voxel remesh? | An open tube became 16 parts without volume, also with a *Solidify* that was not applied. With an applied wall of 1 cm it stayed in one part. | Voxels of 2 cm. |
| When does *QuadriFlow* refuse? | It took an open sheet. It refused faces that point in different directions and an edge with three faces. | A grid of 24 × 24 faces. |
| Do UVs survive a remesh? | *QuadriFlow* left none. *Voxel Remesh* with *Preserve Attributes* kept a map in which one 5 cm face spans 98 to 100% of the picture. | A sphere of 1 m. |
| Where do bake rays run? | They start *Extrusion* above the new mesh and run inwards. The original was found 5 cm behind it with extrusion 0, and 5 cm in front only with more than 5 cm. *Max Ray Distance* counts from the same start. | Parallel planes. |
| How far should a bake reach? | Texels that stayed empty or came from more than 3 cm away: 85% at extrusion 0, none at 1–3 cm, 3.6% at 10 cm. | A 1 m capsule with a thin one 4 cm beside it, not a character. |
| Do automatic weights report parts they skip? | No. 512 of 1,496 vertices had no weight and Blender answered *Finished*. A transfer from a closed copy reached all of them. | An arm with sleeve and button. |
| Which mapping belongs to a solved camera? | The code printed in the section is at most 0.0005 px off in five pinhole models, two of them with fx ≠ fy. Sensor fit *Auto* put a portrait picture 535 px off. | No lens distortion. |
| When does distance from the origin hurt? | A 10 cm grid was wrong by 3 mm at 100 km, 2.5 cm at 1,000 km and 10 cm at 2,600 km. | Stored vertex positions. |
| Does one repeat keep its size? | With one factor per axis every 2 × 2 m, with a shared one every 2.31 × 1.73 m. *Cube Projection* takes the proportions from the picture in the material: size 1 and a picture of 2:1 gave 2 × 1 m. On a slope of 44° both projections stretch it by 1.39. | A 4 × 3 m wall and a square texture. |
| Which way does a projected picture stand? | Upright on all four walls. On floors its top points to +Y with *Cube Projection*, to +X with *Box*. *Cube Projection* mirrors it on faces looking to −X, +Y and −Z, *Box* never. | Faces along the axes; *Box* rendered in Cycles. |
| Does a layout survive one deletion in Geometry Nodes? | Without an ID 7 of 11 other points changed, with *Set ID* before it none. | Random values on twelve points. |
| Where is a reflection in focus? | Stripe contrast 0.43 at mirror plus subject distance, 0.05 on the glass. | Cycles, 85 mm, f/1, subject in the middle of the picture. |
| How far may a camera leave a panorama? | The formula matched Cycles within 0.3 px at depths of 4, 5 and 100 m, also beside the axis, and the camera projection in landscape and portrait. | 10 cm of travel, sensor fit *Auto*, a camera that does not turn. |
| Do splats take light and shadow? | Not as imported: the same pixels with and without an object that throws a shadow are equal. With a *Diffuse BSDF* shadows fall on them, but the ground shows 0.095 instead of 0.408. A catcher in the same render removed the splats. | Synthetic splats in 5.3.1, no captured scene. |
| Is an overlap test enough for a room? | 1 of 200 random rooms was complete and usable, 14 with storage against the walls, 186 with a walk test after every piece on top, 39 when small pieces came first. | One room size, eight pieces, a square of 60 cm for the visitor. |
| Does a web viewer match Blender? | *Standard*: at most 1 of 255 levels apart in three.js, 5 in Babylon.js. ACES in three.js: 48. Blender 4.5 has no ACES view. | Ten flat colors, one desktop browser, software rendering. No phone. |
| Do lamps and cameras arrive? | With *Unitless* sun, point and spot within 2% in both viewers. Area lights are missing. At 29.97 fps the exporter writes times that are 0.2% too short. With *Export Animation Pointer* a zoom was written in *Scene* mode by all three versions, in *Actions* mode only by 5.3.1; Babylon.js played it, three.js did not. | One matt wall, one lamp, one camera. |

Three observations are worth knowing on their own:

- **Blender 5.2.6 writes a sun of 3 as 1** when Cycles is the active engine. With EEVEE it writes 3. Blender 4.5.18 and 5.3.1 write 3 with both.
- **Noise on *Roughness* disappears** in the glTF export without a warning in all three versions.
- **Blender 5.3.1 did not load one SPZ 4 file** without spherical harmonics, written by splat-transform 3.13.1. The same splats as SPZ 3 loaded, and so did SPZ 4 files with harmonics.

`intake` was also tried on files it was not built for. On `assets/1.glb` of the Hunyuan3D 2 repository (40,000 triangles) it found nothing to report. On `examples/tripo_carrot.glb` of UniRig (289,924 triangles) it reported six open edges in two rims and two triangles without area. An icosphere of 9 subdivisions, 1,310,720 triangles saved as GLB, took 12 to 15 seconds on a busy Ryzen 9 7950X3D.

Seen by hand, without a script: these files, the SPZ files above, and BlenderGIS with a small ASCII height grid in 4.5.18 and 5.3.1. Its own Python packages for other projections were not installed. In EEVEE a *Light Probe ▸ Plane* filled an empty mirror in all three versions, but the reflection stayed blurred at every focus distance.

## Search

The sixteen topics follow the rule from 3.1: a listed phrase must name its topic by itself, everything else is a hint that only leads to a suggestion.

Two agents that saw neither the index nor the sections wrote questions from one-line descriptions. The 64 of the first agent were used to add missing phrases, a reviewer's 90 to narrow phrases that were too general. The 48 of the second agent came afterwards and stand for unknown wording: the right topic came first for 39 and was among three for 41; five opened another section. Its 32 questions on neighboring subjects opened none of the new topics. The clear gaps are closed since, so this group no longer measures anything unknown either.

A listed phrase opens its section without understanding the sentence. *Remove Meshroom from the text on my logo* still opens `photo-scan`; 13 of 30 questions built for that purpose do something similar. Read the title before you follow a section.

All 1,528 phrases listed in 3.1 still open the same topic. The price of more topics is a little competition among suggestions: of the 46 questions on older topics 25 instead of 27 have the right topic in first place; 31 still have it among three. `python3 tools/replay_lookup.py --base 4000e55` repeats this.

With `o200k_base` a new topic costs 300–703 tokens (median 451), a list of suggestions 36–82 (median 59). The entry page grew from 547 to 566 tokens.

## Source boundary

The starting point was [a list of 20 repositories](https://x.com/elessarxi/status/2134564781247934936) for building 3D worlds with a coding assistant, and the article it quotes. We read their documentation and the relevant source at the revisions below. Text and code in the workshop are our own. No upstream code, model, texture or sample is included, and none of the tools is required.

| Project | Revision, license | Used for |
|---|---|---|
| [TRELLIS.2](https://github.com/microsoft/TRELLIS.2/tree/75fbf0183001ed9876c8dbb35de6b68552ee08bd) | `75fbf01`, MIT | What it delivers, open surfaces, opaque export |
| [Hunyuan3D 2](https://github.com/Tencent-Hunyuan/Hunyuan3D-2/tree/f8db63096c8282cb27354314d896feba5ba6ff8a) | `f8db630`, Tencent community license | Memory, light removed before painting, territory, limits on results and users |
| [Stable Fast 3D](https://github.com/Stability-AI/stable-fast-3d/tree/ff21fc491b4dc5314bf6734c7c0dabd86b5f5bb2) | `ff21fc4`, Stability AI community license | One roughness and metallic value per object, limits on revenue and results |
| [TripoSR](https://github.com/VAST-AI-Research/TripoSR/tree/107cefdc244c39106fa830359024f6a2f1c78871) | `107cefd`, MIT | Vertex colors or baked texture |
| [UniRig](https://github.com/VAST-AI-Research/UniRig/tree/6793c6640ff01c8fb389f3993434124bb43d2933) | `6793c66`, MIT | Correct the skeleton before the weights |
| [Infinigen](https://github.com/princeton-vl/infinigen/tree/3a33ea7191a9cece395eb572ee6136643b3c2a80) | `3a33ea7`, BSD-3-Clause | Large before small pieces, fixed seeds |
| [HunyuanWorld 1.0](https://github.com/Tencent-Hunyuan/HunyuanWorld-1.0/tree/57fa9f3a79eae1079c279968cdb9d82c75fa7c86) | `57fa9f3`, Tencent community license | Panorama in layers, territory |
| [VGGT](https://github.com/facebookresearch/vggt/tree/a288dd0f14786c93483e45524328726ab7b1b4ce) | `a288dd0`, VGGT license | Camera convention, picture size, COLMAP export, commercial weights |
| [nerfstudio](https://github.com/nerfstudio-project/nerfstudio/tree/50e0e3c70c775e89333256213363badbf074f29d) | `50e0e3c`, Apache-2.0 | Camera axes, poses before and after training |
| [SuperSplat](https://github.com/playcanvas/supersplat/tree/ad944eb8aca6eb0eff8c8e9f0e1848b269761b13) | `ad944eb`, MIT | Export formats for splats |
| [MCP for Blender](https://github.com/ahujasid/mcp-for-blender/tree/ed60f22a78d1a30e57178622092dcb6bda0fa9e6) | `ed60f22`, GPL-3.0 | Documented behavior only |
| [BlenderGIS](https://github.com/domlysz/BlenderGIS/tree/2add45ffec547f419cc77563a7fe976fd6c8f0c4) | `2add45f`, GPL-3.0 | Observed behavior only |
| [Poly Haven add-on](https://github.com/Poly-Haven/polyhavenassets/tree/014da32f2e3a3ac81782451c802efbdc5a00de93) | `014da32`, GPL-3.0 | Observed behavior only |
| [Meshroom](https://github.com/alicevision/Meshroom/tree/942b4440ea3a25929fc98dc7cd150813de308607) and [its manual](https://github.com/alicevision/meshroom-manual/tree/4fd87f1318af6865107884be3497ab3a22bc61d0) | `942b444`, MPL-2.0; manual `4fd87f1` | How to take the pictures, texturing after retopology |
| [three.js](https://github.com/mrdoob/three.js/tree/a0a285b3b91347fdfaa67202634224a6a30da5ab) | `a0a285b`, MIT | Tone mapping, lamps, camera clips |
| [Babylon.js](https://github.com/BabylonJS/Babylon.js/tree/05d3a916a50cc51ee489aeb2e227fd970175149a) | `05d3a91`, Apache-2.0 | Tone mapping, lamps |
| [postprocessing](https://github.com/pmndrs/postprocessing/tree/a1f103559d15cf56cbcbb15d4373711b09418f3f) | `a1f1035`, Zlib | Where tone mapping belongs |
| [three-gpu-pathtracer](https://github.com/gkjohnson/three-gpu-pathtracer/tree/0405d9ca8e8d019f4d51daad5a874dd4aafc32f2) | `0405d9c`, MIT | Area lights in a still page |
| [Theatre.js](https://github.com/theatre-js/theatre/tree/6ea82b938ea49609489f6377ded693ccc6ee8f5b) | `6ea82b9`, Apache-2.0, its editor `@theatre/studio` AGPL-3.0 | Camera timeline in the browser, state of the project |
| [Blender](https://projects.blender.org/blender/blender) | 4.5.18, 5.2.6 and 5.3.1, GPL | The program every check ran in; release notes for splats |

The article also points to [C++ 3D Styles](https://github.com/petergpt/cpp-3d-styles/tree/21d98c164488e72c8a36d21b4824247d39ea9118) (`21d98c1`, MIT). Its note on photographing a mirror led to `mirror-focus`; the numbers there are ours.

## Not tested

No generator, reconstruction, rigging model or MCP bridge was run. What `ai-3d-models`, `photo-scan` and `live-blender` say about them comes from their documentation. The splats were synthetic, the web pages ran in one browser on one computer. License remarks are a reading aid from December 2026, not legal advice: read the license before you use a tool.
