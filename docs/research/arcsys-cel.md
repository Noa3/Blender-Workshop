# Arc System Works-style cel shading in Blender

Provenance: `source:` cites a named reference; `reproduced:` ran in this Blender 5.3.0 / Cycles CPU environment with the command shown; `assessed:` judges an actual render at delivery size; `untested:` was not exercised. Commands assume a working copy with these scripts under `evidence/`; the archived scripts and outputs are in [docs/evidence/arcsys-cel/](../evidence/arcsys-cel/). Citations use the workshop ledger ([all sources](../evidence/citation-ledger.json)).

# Keep the cheek shadow with the drawing, not the camera

<a name="arcsys-cel"></a>

### What Guilty Gear Xrd actually controls

**source:** In his GDC 2015 talk, Arc System Works technical artist Junya Christopher Motomura separates three decisions: the light vector, the surface normal and the threshold between lit and unlit. A vertex-color channel biases the threshold in selected places; each character gets a key direction chosen for its idle pose, which can be animated in cutscenes. Major features, especially the face, get edited normals. The material's lit color and shadow tint are authored rather than supplied by one universal gray. See the presenter's notes, pp. 17–23; the game site and GDC identify the talk.[33][25][26]

**source:** Think about *when* a cheek shape appears, not just which way its normals point. CGWORLD's CEDEC report on **Xrd -REVELATOR-** describes a triangle beneath the eye made to enter shadow at a different time from its surroundings.[35] Motomura's later modeling talk advises laying out polygons for the intended shadow boundary; edited normals can also misdirect a hull extrusion or give the wrong shadow after a facial bone turns (slides 79–82).[34]

**source:** Outer ink, inner ink and animation are separate jobs. Xrd uses an expanded dark hull with artist-controlled width; interior marks use a different UV-and-texture method. Poses were held without automatic in-betweens and reshaped for the camera, not made sprite-like by the shader alone (GDC pp. 24–25, 27–29).[33] In 4Gamer's interview Motomura describes weighting a cheek line thicker and tapering it toward the chin.[28]

<a name="arcsys-panel-normals"></a>

### Give the cheek its own normals without flattening the head

**Action:** Work on a smooth head. Lay an edge down the intended cheek diagonal. Set **one unit direction in object space** for the face corners on each side; several adjacent faces can share a direction. Keep the reference head's positions, material and camera unchanged. **source:** In Blender 5.3, a polygon indexes a slice of `Mesh.loops`; `corner_normals` is a read-only result. Use `mesh.normals_split_custom_set(normals)`, not the per-vertex setter or the undocumented `mesh.custom_normal_layer`.[29] **reproduced:** `sh evidence/blender_probe.sh check_api.py` found that property absent from the installed RNA and instance; two loops sharing vertex 0 retained different normals. [Readback](../evidence/arcsys-cel/api.json).

**reproduced:** `sh evidence/blender_probe.sh daymark.py panel 0 beauty` uses this assignment pattern. Supply one normalized direction per face in `panel_direction`; the same vertex can receive a different direction on its neighbor's loop.

```python
by_loop = [None] * len(mesh.loops)
for face in mesh.polygons:
    for i in face.loop_indices:
        by_loop[i] = panel_direction[face.index]
mesh.normals_split_custom_set(by_loop)
mesh.update()
```

**Pass:** **reproduced:** `sh evidence/blender_probe.sh daymark.py panel 0 beauty` wrote 912 corner directions on the same 240-vertex cage as the smooth control. The least requested-versus-readback dot was above 0.99999. **assessed:** In the [native-size comparison](../evidence/arcsys-cel/comparison.png), the outside cheek stays a stripe beside the mouth at +12°; on the smooth head, pink reaches the nose and lip. The coat and eye design are not redrawn between rows.

**If it fails:** **reproduced:** `sh evidence/render_all.sh && python3 evidence/measure.py evidence` retains a [rejected +12° jaw](../evidence/arcsys-cel/untuned_+12_beauty.png). The broad front chin changed from lit to midtone as one piece. Retip the two central jaw rows before moving a stop that affects the whole face. The tracked jaw sample then stayed lit at all three angles. Do not judge a panel from the center pose alone.

<a name="arcsys-dot-ramp"></a>

### Choose two or three exact bands in Cycles

**Action:** **source:** `Geometry → Normal` gives the world-space shading normal; `True Normal` gives the geometric face normal.[31] **reproduced:** `sh evidence/blender_probe.sh daymark.py panel 0 beauty` uses `Normal → Normalize → Dot Product` with `normalize(−0.80, −0.52, +0.31)`, pointing **surface → key** in world space. Map **−1…1 → 0…1**, then use a **Constant Color Ramp → Emission (Strength 1) → Surface**. The original face stops are **0.00 / 0.30 / 0.65**, with sRGB swatches **#9B5361 / #DB8C7B / #FFCE9A**. Keep the key world-fixed for this test. This is a palette decision, not scene lighting or a cast shadow.

**Pass:** **reproduced:** `sh evidence/render_all.sh && python3 evidence/measure.py evidence` found three solid skin values in the neutral ID pass. Removing the middle stop and retaining the light stop at 0.65 gave two. The ID pass substitutes gray for color; black means *not skin*, not a fourth band.

**If it fails:** **untested:** Preview the mapped dot before the ramp. Check that a normal pointing toward the key is light before shifting every stop. If only the jaw fails, compare the retipped patch above. **source:** Xrd also used local threshold bias; that control is not reproduced here.[33]

<a name="arcsys-hull"></a>

### Inflate the contour separately from the painted cheek

**Action:** **reproduced:** `sh evidence/blender_probe.sh daymark.py panel 0 beauty` copies the closed head **before** editing normals. On that plain carrier use **Solidify**: thickness **+0.027** Blender units, **Offset +1**, **Flip Normals on**, **Rim off**, **Material Offset 1**. Keep only generated slot 1 (Delete Geometry, Face domain, select the slot-0 carrier material); otherwise a coincident original remains. On the inward shell use `Geometry: Backfacing → Mix Shader`, **0 = ink Emission, 1 = white Transparent BSDF**. From outside, the near side is now a backface; ink from the far side shows beyond the solid head. Keep lids and mouth as separate marks. **source:** Blender documents the flip, rim and material-index offset; Backfacing returns 1 for the back side.[30][31]

**Pass:** **reproduced:** `sh evidence/render_all.sh && python3 evidence/measure.py evidence` replaced **337** pure background pixels with pure ink when all hulls were enabled, yet changed **0 of 1,477** tested flat interior cheek pixels. **assessed:** In the [hulls-off control](../evidence/arcsys-cel/panel_+00_no-hull.png) the cap and coat lose the dark contour; the eyes and mouth keep theirs.

**If it fails:** If the face fills with ink, isolate the shell and check winding and Mix order before reducing thickness. **reproduced:** `sh evidence/blender_probe.sh check_api.py` found outward slot 0 at unit distance on a cube and inward slot 1 at distance 1.1 with +0.1 thickness. **untested:** For a distorted or open garment, check rim faces, scale, line width at distance and the posed hull on the actual mesh. A fixed thickness in these units is not a screen-pixel target.

<a name="arcsys-cheek-sweep"></a>

### Count moving boundaries in the right coordinate system

**reproduced:** From the directory containing this draft, run `sh evidence/render_all.sh && python3 evidence/measure.py evidence`. One exact render invocation inside the wrapper is `blender -b -t 4 --factory-startup --disable-autoexec --python-exit-code 1 --python evidence/daymark.py -- evidence panel 0 beauty`. Original **Daymark** head/torso; orthographic camera, same world key and ramp, head-only yaw −12° / 0° / +12°, 160 × 200, Cycles CPU 5.3.0, 8 samples, seed 17, no adaptive sampling or denoising. editable scene: rebuild via [daymark.py](../evidence/arcsys-cel/daymark.py) · [1:1 grid](../evidence/arcsys-cel/comparison.png) · [measurements and controls](../evidence/arcsys-cel/measurements.json).

**reproduced:** `python3 evidence/measure.py evidence` counts a boundary pixel if its band differs from the right or lower neighbor. The table gives the number that **appeared or disappeared** between poses (edge-mask XOR), not every fill pixel that changed. Cheek ROI: x = 53…121, y = 81…109 from top left. Keep only sites classified as skin in all six ID renders, with a one-pixel guard against non-skin. The second comparison reprojects the neutral cheek surface into each pose before comparing; nearest-pixel sampling still counts one-pixel shifts.

| Comparison | Eligible sites | Smooth: −12→0 / 0→+12 | Authored: −12→0 / 0→+12 |
|---|---:|---:|---:|
| Same screen pixels | 1,389 | 44 / 40 | 98 / 86 |
| Same cheek surface | 1,622 | 79 / 91 | 22 / 53 |

**assessed:** At delivery size, the authored diagonal travels across the picture *with the cheek*. A quieter edge on the screen is not necessarily a better-attached shadow. **untested:** Three static poses cannot establish flicker-free playback, profile lighting or stability through a full turn.

<a name="arcsys-delivery-limits"></a>

### What this profile does not prove

**source:** 4Gamer reports that the Xrd team changed its **UE3 skeletal-mesh importer** to keep authored normals rather than recompute them. That is a production-specific warning, not a modern Unity or Unreal setting.[27] Blender's glTF exporter documents vertex-normal export, material mappings, and a double-sided/backface-culling setting; it does not specify a portable version of this Cycles node tree.[32]

**untested:** For an engine delivery, export evaluated outward geometry and a separate inward ink shell, preserve imported split normals, rebuild the ramp with the receiver's coordinate convention, and test culling with the actual skinned head. Repeat the turn and a zoom in the player camera. No EEVEE, Unity, Unreal, Godot, glTF round-trip, rig deformation, variable-width hull, UV line method or production animation was tested here. Do not call this an Arc System Works shader, a *Strive* reconstruction or runtime parity.

### Quick-card insert: the cheek shadow swims on a turn

**Action:** Group the cheek's corner normals; hold the ramp, camera and world key fixed. **reproduced:** `sh evidence/render_all.sh`.

**Pass:** Check the edge against the mouth as well as against the screen. **assessed:** [Three matched poses, shown 1:1](../evidence/arcsys-cel/comparison.png).

**If it fails:** Test the jaw's tilt before shifting the whole ramp; if only the ink breaks, check the [geometric hull](#arcsys-hull). **reproduced:** `sh evidence/render_all.sh && python3 evidence/measure.py evidence`.

**reproduced:** `sh evidence/blender_probe.sh reopen.py` cold-opened the Daymark scene rebuilt by [daymark.py](../evidence/arcsys-cel/daymark.py) with live hull modifiers and no linked libraries, external images or embedded text. It rerendered the center pose with identical decoded pixels. The builder supplies all geometry, colors, marks and nodes; no game asset, lecture image or shader code is included. [Cold-open check](../evidence/arcsys-cel/reopen.json).

*Integration:* Use the anchors above in `character-surfaces.md` or retain this as a research page. Source numbers are local; merge by URL ([mapping against the pinned workshop revision](../evidence/arcsys-cel/source-id-map.json)). In [sources.jsonl](../evidence/citation-ledger.json), `date` is the access date and `published` is the source date where known.

## Sources

[25] GuiltyGearXrd’s Art Style: The X Factor Between 2D and 3D — notes on the game site <https://www.ggxrd.com/Motomura_Junya_GuiltyGearXrd.pdf> (accessed 2026-11-30)
[26] GuiltyGearXrd’s Art Style: The X Factor Between 2D and 3D — GDC 2015 session record <https://www.gdcvault.com/play/1022031/GuiltyGearXrd-s-Art-Style-The> (accessed 2026-11-30)
[27] The secrets of Guilty Gear Xrd -SIGN-’s anime-like real-time 3D graphics, part 1, p. 1 (Japanese) <https://www.4gamer.net/games/216/G021678/20140703095> (accessed 2026-11-30)
[28] The secrets of Guilty Gear Xrd -SIGN-’s anime-like real-time 3D graphics, part 1, p. 2 (Japanese) <https://www.4gamer.net/games/216/G021678/20140703095/index_2.html> (accessed 2026-11-30)
[29] Mesh(ID) — Blender 5.3 Python API <https://docs.blender.org/api/5.3/bpy.types.Mesh.html> (accessed 2026-11-30)
[30] SolidifyModifier(Modifier) — Blender 5.3 Python API <https://docs.blender.org/api/5.3/bpy.types.SolidifyModifier.html> (accessed 2026-11-30)
[31] Geometry Node — Blender 5.3 Manual, Shader Nodes <https://docs.blender.org/manual/en/5.3/render/shader_nodes/input/geometry.html> (accessed 2026-11-30)
[32] glTF 2.0 — Blender 5.3 Manual, Import/Export <https://docs.blender.org/manual/en/5.3/addons/import_export/scene_gltf2.html> (accessed 2026-11-30)
[33] GuiltyGearXrd's Art Style: The X Factor Between 2D and 3D — presenter slides and notes <https://media.gdcvault.com/gdc2015/presentations/Motomura_Junya_GuiltyGearXrd.pdf> (accessed 2026-11-30)
[34] Anime-style character modeling tips from the Guilty Gear Xrd development staff (Japanese) <https://www.slideshare.net/slideshow/guilty-gear-xrdtips-124324946/124324946> (accessed 2026-11-30)
[35] Making it look more like anime: the latest in cel-look 3D for games and animation (Japanese) <https://cgworld.jp/article/201609-cedec-cell.html> (accessed 2026-11-30)
