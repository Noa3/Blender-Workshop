# Materials, UVs and optical surfaces

Original workshop writing by Noa3. Earlier lab measurements describe the stated fixture, not the reader’s scene.

- [Materials, light and camera](#chapter-materials-light)
- [Texturing: from a seam to two usable maps](#chapter-texturing-workflow)
- [Materials by optical behavior and physical scale](#chapter-surface-recipes)
- [Relief, surface history, glass and transmitted light](#chapter-optical-surfaces)
- [Worn surfaces, secondary motion and the final composite](#chapter-wear-and-finishing)
- [Skin looks like plastic: read the ear first](#skin-plastic)
- [Wood species: grain, pores and finish](#wood-species)
- [Floors: layout, joints and wear decide the read](#floor-layouts)
- [Felt and fleece: matted fibers, not a weave](#felt-fleece)
- [Wool knit: columns, loops and stretch](#wool-knit)
- [Woven cloth: warp, weft and slubs](#woven-cloth)
- [Material textures: generate once, inspect everywhere](#material-textures)
- [Game texture maps: what each map is for](#game-texture-maps)
- [Normal and specular maps: build and verify](#normal-and-specular-maps)
- [Dirt and wear maps: author rules, then bake](#dirt-wear-game-masks)
- [Parallax in games: height, POM and fallbacks](#parallax-game-delivery)
- [Game texture examples: three asset recipes](#game-texture-examples)
- Outside textures: [painted light and dead channels](#generated-textures) · [stray color](#stray-color) · [real size of a tile](#texture-real-size)
- [The shadow of removed clothes](#clothes-shadow)
- For streets and landscapes: [wet ground](#wet-ground) · [water with a bottom](#water-depth) · [break the repeat](#tile-repeat) · [rooms behind windows](#window-rooms)

<a name="chapter-materials-light"></a>

## Materials, light and camera

### Build a test stand instead of guessing sliders
Compare a sphere, a slightly rounded cube and a flat sample under the same large area light. Matte gray and mirror controls help distinguish light color from the reflected environment. Lock camera, exposure and view transform during comparisons. A glossy black sphere with no recognizable light source says little about roughness.

### PBR recipes in the Shader Editor
Principled BSDF combines diffuse, metallic, transmission and subsurface components under additional layers such as coat.[3] `Metallic` is not highlight strength: bare metal shows its color in reflections; paint puts a nonmetallic color layer over it. Start pure metal/dielectric at 1/0 respectively. Intermediate values are for mixed texels or masks, not a general realism control.[3]

| Surface | Build and test |
|---|---|
| Satin brass | Warm Principled base color, Metallic 1. Limit `Noise (Fac) → Map Range → Roughness` to a narrow range (center 0.30 in the lab, not 0–1). A broad softbox and a dark environment edge produce readable reflection bands. Move the light in a variant: a true reflection travels; a painted highlight does not. |
| Ceramic/enamel | Nonmetallic colored base, controlled roughness, optionally a finer coat layer. A narrow bevel and a clean reflected light often sell the glaze better than heavy noise.[1][3] |
| Wood/stone | Set separate scales for large color structure, medium roughness variation and fine height detail. Check coordinates on the object. Run wood grain along the fibers, not equally along all axes. Do not feed the same structure at equal strength into color, roughness and bump. |
| Glass/clear coat | For solid glass, use closed geometry with thickness, Transmission Weight and suitable IOR. Place bright and dark strips behind it to reveal refraction.[3] Alpha fading is not glass. If it looks black, check the background, normals, overlapping walls and engine first. |
| Skin/cloth/hair | Check subsurface at actual object scale; lips, sclera and wet eyelid rims need distinct materials. Put cloth silhouette and folds in geometry, fiber response in roughness/sheen.[3] Cycles offers Principled Hair BSDF for realistic hair curves. Check clumps and highlight direction in backlight.[33] For anime, shape the large hair masses before individual fibers. |

**Image textures:** Albedo/base color is usually sRGB. Set numerical roughness, metallic, height and normal data to `Non-Color` to avoid color transformations on measurements.[11][12] Normal texture → **Normal Map** → BSDF Normal. Height map → **Bump: Height** → Normal. Bump changes the shading normal, not the silhouette.[30] For combined details, Normal Map → Bump `Normal`, then Bump → BSDF `Normal`. For actual displacement, check subdivision and silhouette separately. Do not paint hard shadows into albedo for a scene that needs relighting.

### Product lighting: one lamp at a time
1. Start matte gray. Place a key to the side and slightly above, large enough for the desired shadow edge. Design the **size** and **position** of the reflected light shape before adjusting energy. When changing size, check the Blender version's power and normalization settings.[22]
2. Begin with a darker far side. Add only enough fill to read the important form. A rear strip separates edges from the background. If lighting looks flat, reduce fill/world or move the key farther to the side before doubling material contrast.
3. The metal lab has separate key, rim and front reflection lights. Disable one via render visibility, compare from the same camera, then restore it. Knurling must remain visible as geometry.
4. Use an orthographic camera for technical comparisons or patterns at constant scale. For perspective, choose viewpoint and the relative size of foreground/background first, then focal length for framing. Add depth of field only after approving the form; focus on a named object.[23]

**Character acceptance test:** From a fixed camera, compare key only, key + fill, rim only, then all three. Fill should reveal the shadow cheek without erasing the key direction. In isolation a good rim reads at an ear or hair edge, not as a second frontal key. The Blender Fundamentals comparisons at 00:50, 01:15/01:20 and 01:30 show these distinct jobs.[47]

### Color management, rendering and diagnosis
- **Realism:** Start with AgX; it does not replace lighting. **Graphic palette:** Compare Standard when neutral exposure should show the chosen bands directly. Calculate in scene-linear space and apply the display transform once. An OpenEXR master and a PNG for visual approval serve different purposes.[11][35]
- **Cycles:** Test a camera crop containing difficult shadows/highlights. Adjust adaptive sampling/noise threshold, then compare denoised and raw crops: thin embossing and pores must survive.[14] For animation, inspect consecutive frames; a clean still does not prove temporal stability.
- **Symptoms:** Smooth but chalky → test light cards and roughness separately. Reversed lettering/normals → UVs and tangent basis. Dirty relief → reduce Bump Distance relative to object scale. Wrong red after export → compare source color space, display transform and target viewer. Do not assume shaders outside Principled/bitmap PBR are glTF-portable.[20]

[Sources](sources.md).

<a name="metal-light-controls"></a>

### Separate a form error from a material or lighting error

**Setup:** Work in metre scale; compare the same rounded object, crop, exposure, white balance and AgX view transform. Use a neutral studio and a strip that reflects along the edge; hold camera and world fixed. The [Principled inputs](https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/principled.html#inputs) distinguish dielectric diffuse/specular layers from a bare metal's tinted specular reflection. [AgX](https://docs.blender.org/manual/en/4.5/render/color_management.html#view-transform) can desaturate bright exposures. Do not compensate by repainting base color before checking the transform.

| Change one factor | What to inspect | First correction |
|---|---|---|
| Metallic 1 ↔ 0 at the same neutral light and roughness | Does the body retain diffuse pigment when the bright source is absent from the reflection? | Keep substrate metal at 1; assign paint/varnish its own dielectric boundary or model coating explicitly. |
| Roughness only, with the grazing strip fixed | Does the highlight spread without a silhouette change? | Correct the mask or treat inverse gloss correctly. Boxy edge still wrong? Check form. |
| Bevel radius only, with strip and roughness fixed | Does only the edge catch a readable ribbon instead of a one-pixel broken line? | Measure radius against the object; use geometry when the silhouette changes, not a bright texture seam. |
| Light size only, at the same position and angle | Does the stripe width and shadow softness change on multiple materials? | Fix lighting before changing roughness everywhere. Exact brightness also depends on power/normalization and environment. |

**Pass:** At delivery size identify which change affected clay, diffuse color, highlight width or background reflection. Keep neutral and grazing stills and the settings. One attractive beauty image does not separate these causes. The **guide collar** lab in the repository changed key elevation, not size: both metal and plastic showed the moving rectangles, while the black reflection notch separated them at matched roughness. Narrowing the lip removed the highlight around the foot without erasing the same notch. See [the short diagnosis](quick/metal-plastic.md).

<a name="chapter-texturing-workflow"></a>

## Texturing: from a seam to two usable maps

**Route: `material`.** Can the print stay in the right place while its finish responds to the light? Generate `Tide-Register.blend` locally with [the optional Tide Register exercise](portable-use.md#tide-register). At frame 10, render the camera. Find the pale band near the tip of the red needle. Scrub to the opposite extreme, frame 34: the band should turn with the needle, not stay at the same place on the dial. The needle is the worked example; the cylinder and paint exercises below are manual variations (`untested` in your file).

### 1. Decide what the coordinates must follow

| If the mark belongs to… | Start with | First check |
|---|---|---|
| A particular face: lettering, a painted scratch, a needle stripe | A named UV map feeding the Image Texture's **Vector** input | Rotate the part; the mark still covers the same face and points the same way. |
| A volume of material: a block of stone or a turned wooden handle | Object coordinates from the part or a deliberately chosen reference object, then Mapping | Double the length of a test copy. Is the grain meant to stretch or are there meant to be more rings? Move the reference independently to see what anchors the pattern. |
| A quick procedural sketch sized to one mesh's bounds | Generated coordinates | Compare a short and a long copy before committing to the pattern's physical scale. A convincing swatch is not a scale reference. |

UVs describe a surface layout; Generated and Object coordinates are different inputs, not interchangeable presets.[57] Note the part dimensions and intended viewing distance. On a static practice mesh with nonuniform object scale, apply **Scale** on a copy before unwrapping. Do not apply transforms to a rigged or animated asset just to fix a texture. Check the UVs or Mapping node first.

### 2. Unwrap where a break can be tolerated

Try a capped cylinder in the **UV Editing** workspace. In mesh Edit Mode select the top and bottom boundary loops and one longitudinal chain on the back. **Edge → Mark Seam**. Select the faces and use **UV → Unwrap**. Expect two caps and one continuous side wall. The lengthwise seam opens the wall; cap seams alone leave it a closed tube. Put the longitudinal cut away from a front label or at a material join. A tileable image does not hide an arbitrary change of phase across a mesh seam.[298]

Feed a numbered UV grid to Base Color temporarily. Inspect the actual object from front, back and end: numbers upright on the label, squares not stretched, comparable square size on surfaces that need the same detail. **Average Islands Scale**, then **Pack Islands** with space for filtering where independent pieces need comparable texel density.[294] A large hero label may deliberately get more space. Keep painted or baked islands unique unless the marks are intentionally identical; stacked mirrored islands also mirror text and wear. If one column kinks, fix that island or seam before raising image resolution.

### 3. Build one mask, then choose what it controls

**Paint when the position tells a story.** Add an Image Texture with a new named image, such as `Wear_mask`, set its color space to **Non-Color**, and select that image as the paint target in **Texture Paint**. Start black, then paint one white stroke on a place that would be handled. Preview the mask alone. Can you find the same stroke on the model and in the Image Editor? If it paints elsewhere, check the active image, face/material assignment and UV map before changing the brush. Save the painted image using **Image → Save As** or pack it into the `.blend`; save the project and reopen it. A saved mesh is not proof that an external paint image was saved.[292][308]

**Use nodes when the rule is easier to describe than to paint.** For a straight printed ring use `UV → Separate XYZ → Y → Color Ramp`. Give the band two boundaries, not a threshold that colors the entire tip. For cell edges try Voronoi **Distance to Edge** into a narrow Color Ramp and inspect the mask before connecting a **Mix Color** node.[304] Make one large-scale feature read before adding noise. If every edge is equally worn, multiply the rule by a hand-painted mask rather than adding more noise everywhere.

Let the mask choose two base colors and, independently, two roughness values. A pale marking need not be glossier. Paint over a metal body is ordinarily a dielectric top surface; use metallic where the mask actually exposes metal, not anywhere the color happens to be bright. A scratch that changes the outline needs geometry, not darker paint. See [surface recipes](materials.md#chapter-surface-recipes) for further samples.

### 4. Wire color and data by meaning

| Image role | Interpretation and destination | Check before blaming the light |
|---|---|---|
| Base color in a conventional color PNG | **sRGB** → Principled **Base Color** | No painted-in highlight or cast shadow if the asset must relight. |
| Roughness, metallic, paint mask, height | **Non-Color** → the matching scalar socket; height goes to **Bump → Height** | A white roughness patch should broaden the reflection under the same light. Do not apply a display transform to these values.[11][30] |
| Gloss / smoothness | Read as data. For a source defined as the inverse of roughness, calculate `1 − gloss` once | The glossy reference patch should have the narrower highlight. Check the supplier's convention; do not invert an existing roughness map. |
| Tangent-space normal | **Non-Color** → **Normal Map** node's **Color** → Principled **Normal**, with the UV set used to bake it | Light from two sides. Check the source's OpenGL/DirectX Y convention if dents appear raised; don't invert all three channels.[12] |

To combine height and normals, send **Normal Map → Bump: Normal**, then **Bump: Normal → Principled: Normal**. Height is scalar; an RGB normal encodes a direction. Neither displaces the silhouette by itself.[12][30] Compare finishes in the same camera crop with one broad light at a grazing angle. Changing the exposure, light and roughness at once makes the result impossible to diagnose.

### 5. Bake without baking in the light

Use **Cycles** when delivering ordinary images from nodes. Keep the editable source material. On a UV-unwrapped copy, make an unconnected **Image Texture** node for the first destination and click it so it is the **active** node in the baking material. A target visible in the Image Editor is not necessarily the bake target.[13] For several material slots, set the active target in every participating material or isolate one on a test piece.

1. For a procedural base color, temporarily connect the **color signal** to **Emission: Color** with strength 1, then **Emission → Material Output: Surface**. Bake type **Emit** to the color destination. This copies the signal, not the lit appearance. For a same-surface bake leave **Selected to Active** off.
2. Make a **different** target for roughness, set it to **Non-Color**, select its node and feed the roughness scalar to Emission instead. Bake **Emit** again. Restore the source shader afterward. A tangent normal is not a grayscale emission pass: use a **Normal** bake with the required space and target UVs.[13]
3. Leave margin around islands and enough padding for the lowest delivered texture size. Save or pack each result. Build a fresh material using only the output images; assign it to the **visible faces**. On the reopened file, check two known patches and the UV registration. Seeing the images in a list does not prove that the renderer uses them.

**Tide Register, reproduced in Blender 4.5.9 LTS:** the editable `Print master | editable stripe separations` uses a flat UV test piece. Two separate 256 × 256 Emit bakes are packed. The needle's upper face uses `Needle face | baked witness band` and UV map `Blade print`. The red and pale sample roughnesses reopened at **0.2784** and **0.7020**, respectively (design values 0.28 and 0.70). The dark sides intentionally use a different material. This tests color and roughness, not a normal bake, painted brush stroke or high-to-low projection.

### When it looks wrong

- **Black bake:** check the active destination node, selected mesh, nonempty UV map, and the signal reaching the active Material Output. Try a constant white emission on a small spare target. Do not overwrite a good map to troubleshoot.
- **Pale band vanishes after reopening:** inspect the material on the top face, its UV node, and whether each image is packed or resolvable relative to the project. A pink missing-file surface and a valid black mask are different failures.
- **Visible border on a repeating tile:** test a 3 × 3 repeat at delivery size. Inspect both axes and the corners in base color **and** in the data maps. Baking an image does not make its opposite borders match.[309] Do not hide a roughness seam by editing only the color.
- **High-to-low normals show neighboring parts:** isolate the pair on a duplicate, check the active low-poly receiver and cage/ray distance, then inspect the silhouette under moving light.[13] For engine delivery, check the imported result in the [game-art route](game-assets.md#chapter-game-art), not just the Blender viewport.

Continue with the [animation workflow](motion.md#chapter-animation-workflow) to check a marking over time, or open the [creator lessons and source notes](learning-notebook.md#chapter-surface-motion-sources) to see what each tutorial actually supports.

The [scene builder](../scripts/build_tide_register.py) performs both Emit bakes and packs them in the locally generated scene. Inspect the two packed images in Blender’s Image Editor. Check color and roughness independently while scrubbing the needle.

### Sources

[11] https://docs.blender.org/manual/en/4.5/render/color_management.html — Color Management - Blender 4.5 LTS Manual
[12] https://docs.blender.org/manual/en/4.5/render/shader_nodes/vector/normal_map.html — Normal Map Node - Blender 4.5 LTS Manual
[13] https://docs.blender.org/manual/en/4.5/render/cycles/baking.html — Render Baking - Blender 4.5 LTS Manual
[30] https://docs.blender.org/manual/en/4.5/render/shader_nodes/vector/bump.html — Bump Node - Blender 4.5 LTS Manual
[57] https://docs.blender.org/manual/en/4.5/render/shader_nodes/input/texture_coordinate.html — Texture Coordinate Node - Blender 4.5 LTS Manual
[292] https://docs.blender.org/manual/en/4.5/sculpt_paint/texture_paint/introduction.html — Blender 4.5 LTS: Texture Paint — Introduction
[294] https://docs.blender.org/manual/en/4.5/modeling/meshes/uv/editing.html — Blender 4.5 LTS: Editing UVs
[298] https://www.youtube.com/watch?v=VKqOFMr6Ns0 — Blender Inferno: How to UV Unwrap a Cylinder in Blender 4.5 for Beginners!
[304] https://www.youtube.com/watch?v=X7NXotJUkUA — Blender Inferno: The Voronoi Texture in Blender 4.5 - In Depth Blender Lesson
[308] https://www.youtube.com/watch?v=bR4HtqxA9tk — Ryan King Art: Texture Paint Metallic Maps and Edge Wear (Blender Tutorial)
[309] https://www.youtube.com/watch?v=VAjGtE678o0 — Ryan King Art: Bake Procedural Materials to Tileable Texture Maps (Blender & Gimp Tutorial)

<a name="chapter-surface-recipes"></a>

## Materials by optical behavior and physical scale

Keep a sample object and the actual object. A sphere is good for highlights but hides a distorted floor tile; a flat board exposes tiling but not the shape of a reflection. The supplied library uses six equal beveled coupons, fixed lighting, a striped backing card for glass, and extra oak and linen close-ups. It is a stylized, editable practice collection, not a collection of measured scans.

| Material | Editable graph or geometry in the library | What to inspect / when to change approach |
|---|---|---|
| **Honed limestone** | Low-frequency 3D Noise → warm Color Ramp and a restrained Roughness range. A separate fine Noise feeds Bump at very small distance. Retain the large machined edge in geometry.[55][30] | Under raking light, the bevel should read before individual pores. If the texture looks like camouflage, narrow the color range; if the stone looks waxy, inspect roughness and studio reflections before changing the hue. |
| **Fired clay tile** | Brick Texture in the floor's local XY plane; set brick width, row height, offset and mortar separately. Color varies per tile; its mortar factor drives inverted shallow Bump. The library uses 0.58 by 0.29 local-meter pattern inputs at scale 1.[53] | Check the tile against a foot or seat, turn the slab and look along grout lines. Bump does not produce a chipped silhouette; use mesh for foreground broken edges. Do not copy the XY projection onto a wall without rotating the vector. |
| **Oiled oak** | Stretched 3D Noise supplies fibers; a small distorted Wave contribution breaks the fiber bundles into grain lines. Scale the coordinates anisotropically, keep the long grain aligned with the board's local Y, then grade with a warm two-color ramp.[54][55][58] | Look at two adjacent boards. Perfect ruler-straight stripes are not wood; too much distortion looks like marble. This coupon is a long-grain approximation, not end grain or a knot model. For close furniture, give the end cut a dedicated projection. |
| **Bronze with oxide** | A ramp turns noise into an oxidation mask. Drive three responses from the same mask: warm reflective bronze vs. green oxide, higher roughness on the oxide and a mostly nonmetallic oxide response. Do not just tint the entire metal teal.[3] | Move a white card across the reflection. The highlight should break where oxide appears. The example uses noise to teach the response; on a hero prop guide the mask with creases, rain streaks and protected vs. rubbed areas. |
| **Cast sea glass** | Closed rounded coupon, Principled Transmission Weight 1, IOR 1.46 and a small roughness. Put a striped card *behind* it. The glass is not made by lowering alpha.[3] | Read the backing through the center and the refraction at the bevel. If it appears white, verify thickness, normals, background and transmission bounces. Use a volume absorption model if the reference specifically needs thickness-dependent color; this simple coupon does not model it. |
| **Woven linen** | Crossed Wave fields multiplied together → small color contrast and shallow Bump; Principled sheen produces a different grazing response. Use real draped geometry for the edge hanging over the gallery bench.[54][30][3] | The close view shows the illustrative weave; the distant shot should read as fabric from folds and edge thickness. If the weave shimmers in motion, reduce its contrast/frequency or bake/filter it instead of adding samples to every frame. |

#### Coordinates are a design decision

`Generated` coordinates fit an object's bounding box; `Object` coordinates can reference an object, while UVs follow the authored layout.[57] For equal-sized floor tiles across separately placed modules, use a shared coordinate reference or aligned UVs and agree which transform is authoritative. For an animation, use UVs or a coordinate frame attached to the part when the pattern must stay with it. A Mapping node transforms the incoming coordinates; the apparent texture motion depends on mapping type.[58] To diagnose a swimming or stretched pattern, render a numbered checker, move *just* the object or origin, then rerender. The library bakes dimensions into each coupon's mesh so its default local unit is meaningful.

#### Build up the surface in three scales

1. **Construction:** silhouettes, thickness, seams and intersections live in geometry if they affect the outline. 2. **Finish:** distinguish metal from oxide, paint from a bare edge or a wet patch from dry ground with a coverage mask. A wet ceramic patch generally needs different reflectance/roughness more than simply darker albedo. 3. **Microstructure:** bring in pores, scratches or weave last. Preview the scalar field before feeding the shader; `F1` Voronoi distance, its cell color and `Distance to Edge` are different signals, not interchangeable noise outputs.[56]

**Other style routes.** For hand-painted wood, keep large brush-shaped value groups, paint only the important edge accents and test with a neutral light. For anime architecture, reduce albedo variation around the focal outline; only distant facades should lose contrast. For real-time, bake the appearance needed by the target instead of exporting a tangle of Blender-only procedural nodes. Treat normal and roughness images as data, not display color; check the tangent basis and green-channel convention in the destination.[12][20] See the [game asset handoff](game-assets.md#chapter-game-art).

<a name="chapter-optical-surfaces"></a>

## Relief, surface history, glass and transmitted light

**By Noa3.** Choose a lighting test before picking a material. Use the same framing, exposure, backdrop and transform for both halves of a comparison. If something changes the silhouette, a shading normal alone is not enough. If the brief says “glows through”, first ask whether the object produces light or is lit from behind.

### Height, bump, normals, parallax and geometry

**Choose by what's visible.** Put a brick relief or a letterpress mark at the intended size. Save three views: face on, grazing, and in silhouette against white. A height image is a scalar, a tangent normal is a direction, and true displacement changes the surface; Blender distinguishes bump-only shading from geometric displacement.[12][30][364] Load a linear height or normal image as Non-Color. For a tangent-space normal, `Image Color → Normal Map Color → Principled Normal`; for height, `Image → Bump Height → Normal`. To combine them, feed the normal map result into `Bump Normal`. Do not feed a color-managed purple bitmap straight into a shader normal or normalize a height image like a vector.

**Parallax** is a view-dependent offset of sampling coordinates; a one-sample offset is not the same as a heightfield intersection search.[357] For an engine POM material, transform the view direction into tangent space; walk along that direction through normalized height layers, bracket the first crossing, refine the UV there. Sample albedo, roughness **and** detail normal at that same UV. Specify whether white means high; cap offsets near grazing angles, keep UV islands padded and fade the effect at distance. Compare the checker painted across the seam with the camera left and right. If the feature must break the actual mesh outline, cast a physical shadow or collide, use sufficient subdivision/displacement or explicit geometry. A Blender bump graph is not a portable POM shader; validate the consuming engine independently. Do not sell one-off view offsets as universal native Blender POM.

### A dirt map is a placement hypothesis

Adobe's Dirt generator uses baked mesh maps including curvature, AO, position and world-space normals to create a monochrome dirt mask; Blender's AO node measures occlusion, not dirt.[382][383] Use that distinction to tell a story: recess grime near a gasket, dust on upward-facing shelves, grease where a hand actually touches, rain dragging dirt *down from a source*. A polished button may be **cleaner** than its surround.

Build separate masks: `recess seed × noise breakup`, `up-facing weight × exposed area`, and a painted contact/cleaning exclusion. Invert an AO bake if white means unoccluded and cavities must receive grime. Preview each mask in emission before using it to blend base color, roughness and a very small height contribution. Test in a moving highlight; if the story vanishes without darkening the albedo, the finish is missing. For game delivery, bake wear at known UV scale, pad islands and test a lower mip. Reject equal rust on plastic, edge wear on every edge or ambient shadow permanently burned into the product label.

### Clear, frosted, tinted and layered glass

| Look | Build | Diagnostic and first correction |
|---|---|---|
| Clear drinking/architectural glass | Give the wall actual thickness and consistent outward normals; model a lip or bevel that catches a card. Use Glass BSDF or Principled transmission, and choose IOR for the specified material. Glass BSDF combines refraction and grazing reflection.[361] | Put black/white cards behind and to the sides. Blank glass may need something to reflect, not a higher IOR. Check duplicate faces, sealed air bubbles and the wall profile first. |
| Frosted or etched | Add surface roughness locally; fixed-scale micro-normal only where polishing or etching changes. Keep the opposite polished face distinguishable where appropriate. | Move the background pattern away from the sheet: the pattern should soften rather than simply darken. If everything looks like milky plastic, strip volume scattering off first. |
| Colored optical glass | Use a clear surface and `Volume Absorption → Material Output.Volume` on a closed volume; density controls absorption.[362] Model thick and thin sections using the same material. | Edge paths should attenuate differently from thin faces. If a tint looks painted on at both thicknesses, check units, density and whether the mesh encloses a volume before tinting albedo. |
| Laminated, coated or smoked glazing | For a close-up, separate the glass and interlayer with believable depth and no coincident faces. Use a coating only if two interfaces/highlights are actually needed. Treat smoked absorption and rough frosting independently. | Inspect two depths and a grazing reflection; compare the single-interface control first. Multiple sheets with coplanar surfaces create false black edges. For a distant facade a simplified exterior glass shell may read better and cost less. |

### Backlit sheet, thick scattering solid, or emitter?

For a thin paper lantern, leaf or shell, mix a front diffuse component and **Translucent BSDF** using a thickness/mask map; it supplies diffuse transmission, not clear refraction.[363] Put an actual light behind the sheet and switch it off: the transmitted component must lose its source. For thick wax or skin, use a closed model and scale-aware subsurface scattering under localized side/back light; changing radius is different from adding emission.[3] For an LED, hot filament or panel, use an emissive element with its housing, reflector and diffuser as separate surfaces; Blender's emission node has color and strength inputs.[386] Compositor glare is a lens/image effect and cannot make the housing receive the missing light. If the whole diffuser stays unnaturally bright with its internal source disabled, check for self-emission leaked into the diffuser graph.

**What was actually run:** [the optional backlight control](../scripts/probe_backlight.py) placed an ideal sheet in a black world with a single light behind it. In Blender 4.5.9 LTS Cycles, a central scene-linear RGB average went from **1.8423 to 0** when the backing lamp was disabled on the Translucent sheet; the opaque diffuse control was **0** in both cases and the emitter stayed at **0.6500**. These are relative pixel measurements in one diagnostic setup, not measurements of paper or a skin preset. The script uses a disposable empty background process and removes its temporary EXRs. It does not produce a film or modify an existing shot.

### Paper and posters: print master versus photographed object

Create the design as a flat master with actual type, margin, trim, live area and print-provider bleed. Adobe distinguishes extending artwork into bleed from placing crop marks that indicate trim.[380] Do not rely on a perspective render for a print-ready file. In Blender UV the *trimmed* rectangle, give the sheet a small bend and place curl/attachment according to glue, pins or clips; vary roughness between uncoated paper, glossy ink and foil. For a billboard use viewing distance and word hierarchy, not microscopic fibers. Check one straight-on proof for legibility and one raking-light detail for edges/shadows. If a TV/poster composite must preserve readable legal text, composite type from the master after framing rather than inventing sharpening detail.

### Sources

[3] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/principled.html — Blender 4.5 LTS: Principled BSDF
[12] https://docs.blender.org/manual/en/4.5/render/shader_nodes/vector/normal_map.html — Normal Map Node - Blender 4.5 LTS Manual
[30] https://docs.blender.org/manual/en/4.5/render/shader_nodes/vector/bump.html — Bump Node - Blender 4.5 LTS Manual
[357] https://developer.nvidia.com/gpugems/gpugems2/part-i-geometric-complexity/chapter-8-pixel-displacement-mapping-distance-functions — Chapter 8. Per-Pixel Displacement Mapping with Distance Functions
[361] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/glass.html — Glass BSDF - Blender 4.5 LTS Manual
[362] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/volume_absorption.html — Volume Absorption - Blender 4.5 LTS Manual
[363] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/translucent.html — Translucent BSDF - Blender 4.5 LTS Manual
[364] https://docs.blender.org/manual/en/4.5/render/materials/components/displacement.html — Displacement - Blender 4.5 LTS Manual
[380] https://helpx.adobe.com/ee/indesign/how-to/set-print-bleed.html — How to set a print bleed in InDesign
[382] https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/effects/generators/dirt — Dirt | Adobe Substance 3D Painter
[383] https://docs.blender.org/manual/en/4.5/render/shader_nodes/input/ao.html — Ambient Occlusion Node - Blender 4.5 LTS Manual
[386] https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/emission.html — Emission - Blender 4.5 LTS Manual

<a name="chapter-wear-and-finishing"></a>

## Worn surfaces, secondary motion and the final composite

**Author: Noa3.** Use a small repeatable shot: a painted station handrail emerging from shelter into rain. Keep the camera, exposure, light and frame the same between controls. Make a dry, clean baseline. The steps below are production exercises, not claims that the whole tram platform has physically simulated rain.

### Author the maps by asking what happened here

| What happened | Where it belongs | What proves it |
|---|---|---|
| Passengers rubbed paint smooth | Paint a broad hand-contact mask in UV space. Lower roughness locally before changing color at all. | A long reflected area light narrows on the grip, not on every upper edge. Move the light: the polished zone stays put, the highlight moves. |
| Paint chipped through to metal | Combine a sparse, hand-placed chip mask with fine breakup. Use it to select **two material states**: paint (dielectric) and exposed substrate. Keep primer as a separate layer if visible. | Inspect metallic as data, then the beauty. Bare conductive metal should not extend through intact paint. Don't turn rust metallic just because the substrate is iron. |
| Water and dirt ran downward | Paint drainage paths from a joint or lip, interrupted by ledges. Give sheltered undersides a different mask. Apply the wet response over the underlying paint, not in place of its history. | A duplicate under cover should not have the same wetness. A chip can be dry or wet. If every map is the same grayscale noise, the story is missing. |
| Fine nicks and larger damage broke the profile | Use height → Bump for fine relief, tangent normal for transferred detail, displacement with sufficient geometry or a modeled bevel for the outline. | Sweep a grazing light past the surface; compare the silhouette against the clean mesh. Bump alone should not carve the outline. |

**Make the maps, don't just wire them.** Unwrap the low mesh and inspect a numbered checker. Paint a unique contact mask on a named image; save or pack and reopen. For procedural roughness or metalness, route **one scalar** through Emission into an active Non-Color bake target and bake Emit in Cycles. For base color, bake unlit color into an sRGB target; never treat a lit beauty as albedo. Work each channel in isolation before packing channels for a particular export contract. The [Tide Register exercise](materials.md#chapter-texturing-workflow) includes two packed bakes you can inspect.[13]

For a high-to-low normal bake: keep a clean low mesh with final UVs and intended triangulation, plus an aligned high-detail source. On the low material(s) select the target Image Texture; select source(s) then the low object **last/active**. Choose Cycles **Normal**, **Tangent**, **Selected to Active**. Start with a small cage/extrusion; look for misses at deep recesses and projections from nearby pieces. Isolate a part or use a fitted cage before increasing ray distance indiscriminately. Save the map, reopen it as **Non-Color → Normal Map (Tangent, matching UV) → Principled Normal**. Inspect with a moving light on both sides of a UV seam. Don't flip green unless the receiving tangent convention actually requires it. Bake AO to its own non-color image if requested; do not bake it into albedo by default. Preserve a higher-precision linear height master before reducing bit depth. These are manual variations, not additional bakes claimed for the gauge.[12][13]

### Make the physics effect earn its cost

1. **Choose the observation.** Static damp floor? Shader and contact shadows may be enough. Drops crossing a backlight? Use sparse instanced drops or an emitter. A scarf hitting a shoulder? Use cloth, pinned where sewn, with a collision proxy. A tank filling and sloshing needs a different solver. Do not start a fluid domain for a still wet handrail.
2. **Establish scale and timing.** Set scene units, gravity and fps; lock the collision mesh and animation version. For cloth, start coarse with stable collision clearance, pin the sewn edge, run from the cache start, then compare the pin and a free corner before raising mesh density. Bake a final cache into a versioned path; reopen with the original build/cache location unavailable to catch missing dependencies.[19]
3. **For rain, separate emission, flight and impact.** Emit from a plane above the visible region; choose start/end, seed, parent count and lifetime so drops reach the surface. Make drop instances small relative to known geometry. Backlight the sweep; inspect silhouettes against both dark and bright surfaces. Add splashes only at surface hits and keep mist a separate contribution. A glint on a puddle does not prove a particle collision. For a loop compare birth, death and density on both sides of the seam.[315]
4. **Test the simplest mechanism first.** The included [rain probe](../scripts/rain_probe.py) evaluated a new 24-particle emitter in Blender 4.5.9. Frames 1/4/9/16 held 0/24/24/0 live drops. Between frames 4 and 9 they fell about 0.316 m on average under gravity and 0 m in the zero-gravity control. The locally generated [technical lab](lab-notebook.md#chapter-first-labs) shows a cloth strip dropping at its free corner while its pinned edge holds. These are solver checks, **not** a rendered rain simulation, collision or portable cache test.

### Finish in compositing without hiding mistakes

- Render a short sequence of multilayer scene-linear EXRs, not just an encoded movie. Keep a Combined baseline. Add only passes with a named job: Cryptomatte for a selective trim, Mist or depth for distance separation, emission or light groups to control lamps. Inspect the ungraded beauty, individual passes and alpha on a checker. A pass is not always a display-ready color image.[60]
- Set one view transform for shot review. Composite in scene-linear, keep the linear master, and apply the delivery view transform **once** to display output. Compare the bright metal edge and the dark figure under the same exposure. Put a matte over black **and** over white to catch alpha fringes. If glare makes a clock rod disappear, lower it or fix the bracket and its lighting; a grade cannot attach geometry.[11]
- Compare denoise on/off on crops of eyes, hair, fabric, railings and wet highlights. Play adjacent frames: sparkling roughness or a disappearing thin rod can pass on a still. Inspect the decoded delivery movie at normal speed, compare frame count, cadence and crop with the image sequence, and keep a silent or audio specification explicit. Never use bloom, depth of field or grain to conceal unsupported props or broken anatomy.

### Sources

[11] https://docs.blender.org/manual/en/4.5/render/color_management.html — Color Management - Blender 4.5 LTS Manual
[12] https://docs.blender.org/manual/en/4.5/render/shader_nodes/vector/normal_map.html — Normal Map Node - Blender 4.5 LTS Manual
[13] https://docs.blender.org/manual/en/4.5/render/cycles/baking.html — Render Baking - Blender 4.5 LTS Manual
[19] https://docs.blender.org/manual/en/4.5/physics/cloth/settings/cache.html — Cache - Blender 4.5 LTS Manual
[60] https://docs.blender.org/manual/en/4.5/render/layers/passes.html — Passes - Blender 4.5 LTS Manual
[315] https://docs.blender.org/manual/en/4.5/physics/particles/emitter/emission.html — Emission · Blender Manual 4.5

<a name="skin-plastic"></a>

## Skin looks like plastic: read the ear before the shine

**Action:** Lock camera, display transform and exposure. Put one white area light beside the camera; then move only that light behind the ear. Under each light compare Subsurface Weight 0 and 1 at the same radius and scale; only after that compare two scales. Judge the inside of the ear fold, the shadow cheek and the forehead glint — they answer different questions.

**Pass:** In the workshop's 5.3.0 fixture (median ear chord 2.5 mm), backlit Weight 0→1 raised the ear interior from 66.5 to 165.3 display luma while the forehead glint held its width; with scattering off, a white rim line still appears — a rim is not through-light. A front-lit ear may legitimately stay dark. Shortening Scale 10→3 mm rewarmed the ear (R−G 15.6→64.4 codes) while cooling the cheek.

**If it fails:** Ear a flat disc or cheek plane missing in clay → fix form before shading. Ear pale and cheek flooding red → shorten travel distance. Glint too tight → change exactly one: the roughness floor widened it 13.8→19.8 px, doubling the light 19.8→30.3 px (workshop 5.3.0 fixture). Thin Wall (5.2 and later; absent in 4.5) assumes zero thickness and ignores Method/Radius/Scale. The Scale readings above come from 5.3, after 5.2 changed Random Walk radius scaling; re-render before porting them to 4.5 or to a file converted to Random Walk (Legacy). glTF core carries no skin-scattering field: bake unlit pigment, roughness and tangent normal, and rebuild the transport in the receiver (full readings: `docs/research/realistic-skin.md` in the workshop repo).

<a name="wood-species"></a>
## Wood species: grain, pores and finish

**Action:** Identify timber on the actual board or furniture part by **grain direction, ring spacing, pore and ray visibility, figure and finish**, not by a generic brown color. Lock camera and exposure, add a grazing strip light, and keep one object as the control. In Blender, give each species its own swatch; do not stretch one "wood" material across oak, walnut and pine.

| Species | What reads at arm's length | Grain and pores | Start finish (test your render) |
|---|---|---|---|
| **Oak** | warm mid-brown; bold cathedral grain and pale ray flecks on quarter-sawn faces | ring-porous, large open pores; strong figure | oiled or waxed: satin, pores visible under grazing light |
| **Walnut** | dark chocolate to grey-brown; calmer, sometimes wavy figure | semi-ring-porous, medium pores; tight grain | satin oil or lacquer; broad highlight |
| **Pine / spruce** | pale yellow to amber; knots and resin streaks | softwood; wide light/dark growth bands; dents easily | matte oil or wax, or thin lacquer; show softness |
| **Maple / birch** | cream to pale honey; subtle curl | diffuse-porous, tiny pores; fine close grain | satin clear finish; restrained stripe contrast |
| **Cherry** | warm red-brown that darkens with light | diffuse-porous, small pores; smooth grain | oil or satin; gentle sheen |
| **Teak** | golden to dark brown streaks; slightly oily | medium open grain, alternating bands | oiled semi-matte; water beads |

**Build it in Blender:** Texture Coordinate (UV for a mapped board, Object for a repeated swatch) → Mapping. Run the long grain along the board's local Y (or UV V). Stretched Noise with low scale along the grain gives long fibers; a low-distortion Wave band across it supplies growth lines; a second coarse Noise per board shifts color and tint. Use separate ColorRamp ranges for heartwood/sapwood and finish, roughening the surface with a low-contrast Roughness ramp. Pores: small-scale Noise/Voronoi → low Strength Bump; keep knots sparse and shape them from a separate mask. End grain needs a different projection: a long-grain material wrapped around a cut end reads as painted stripes. Image scans need tileable albedo, roughness and normal/height maps; align grain on each board and hide the repeat at joints.

**Pass:** At arm's length and at delivery distance, two adjacent boards look like one species without being copies; grain follows length; pores and ray flecks show in grazing light; finish is judged from highlight width and roughness, not just a darker color. **If it fails:** uniform stripes → add distortion and vary the cut per board; marble look → reduce distortion and large color contrast; plastic → raise roughness and remove coat; grain across the ends → remap coordinates or use an end-grain material; wrong species → compare ring spacing and pore/ray shape with a photo of that species.

<a name="floor-layouts"></a>
## Floors: layout, joints and wear decide the read

**Action:** Fix scale before texture. Measure one foot, door frame or known tile from the reference and set plank width, tile module, joint width and room axes. A floor is geometry plus material; a flat quadrilateral with a brick texture is not enough for a foreground floor. Check the floor from standing eye height and in the final camera.

| Floor type | Layout and geometry | Material and wear check |
|---|---|---|
| **Plank floor** (boards, laminate) | parallel boards, staggered end joints; start around 12–20 cm wide and 1.2–2.4 m long; small chamfer or 1–3 mm gap | grain runs along each board; each board varies slightly in color and roughness; wear at doors and the walked path |
| **Parquet / herringbone** | small blocks laid at 90° in herringbone or basket pattern; bevel every block; grain turns with each block | per-block grain direction and end joints; pattern scale relative to foot; joints break reflection |
| **Tile / stone slab** | grid aligned to the walls; real grout recess (not only bump); slightly varied tile height and edge chips | per-tile color and roughness; grout is matte and recessed; terrazzo aggregates read as embedded chips |
| **Carpet / felt-like mat** | thick soft plane with rolled edge; no hard grid; compressed footpath | matte, high roughness, sheen or nap; see [felt and fleece](#felt-fleece) |

**Build it in Blender:** For a hero floor, model one board or tile with a beveled edge and instance it in a staggered array (Geometry Nodes or array modifiers); vary UV offset, rotation and roughness with per-instance random. Brick Texture can draw a mortar or plank mask on a distant flat floor, but it cannot give a beveled silhouette or break a grazing reflection; keep it for background or pair it with real joint geometry. Rotate the Mapping vector with the floor plane (do not map a floor onto a wall). For tile, vary per-tile color and roughness; for terrazzo, mask aggregate cells inside the slab. Always inspect a floor corner, threshold and edge against a reference object.

**Pass:** Under one fixed grazing light, joint edges catch a highlight and break reflections; every plank or block has its own grain direction; the module reads correctly at a foot and door; no obvious repeated tile; a threshold or edge shows real depth. **If it fails:** wallpaper look → add bevels, joint recess and per-board variation; swimming pattern in a camera move → use stable UV or object coordinates; wrong size → check against the reference foot or door; herringbone grain runs straight → rotate grain with each block; too clean → add roughness variation, edge chips and walked-path wear; parallax at a joint → model the recess instead of bump only.

<a name="felt-fleece"></a>
## Felt and fleece: matted fibers, not a weave

**Action:** Choose felt or fleece when the reference shows a dense nonwoven mat: no warp/weft grid, soft thick folds and fuzzy cut edges. Lock the camera; light with a grazing strip plus a low rim light to expose the nap. First give the object real thickness (Solidify or a modeled shell) and rounded edges; then shade.

- **Felt:** pressed matted fibers, an even matte surface. Cut edges stay crisp but show a fine halo; folds are thick and rounded.
- **Fleece:** loftier and softer, with irregular tufts, slight pilling and a brighter grazing halo.

**Build it in Blender:** Principled BSDF with a dyed base color; add low-contrast large Noise for mottling. Keep the surface matte (start at high roughness) and use **Sheen Weight**, **Sheen Roughness** and a slightly lighter **Sheen Tint** for the soft grazing response (check the socket names on your Blender build). Layer two Noise scales into Bump: larger soft clumps and very fine fiber micro-bump; keep bump distance small. For a close hero edge, add sparse short hair curves or a modeled fuzz ring only where the silhouette needs fibers; do not cover the whole form in fur. Do not use Brick/Wave weave grids, a hard coat or alpha fading. A scanned felt albedo/normal pair is fine if it tiles; align its scale to the object and hide seams.

**Pass:** In the delivery camera, grazing light gives a soft bright halo and visible fuzz on the silhouette; moving the light shifts the sheen instead of producing a hard plastic highlight; the edge has thickness and the fold is soft; at thumbnail size the form is a simple muted mass, not sparkling noise. **If it fails:** reads as velvet → remove directional anisotropy and reduce sheen contrast; reads as woven cloth → delete the repeat grid and lower pattern contrast; looks plastic → raise roughness, lower coat, add sheen; no fuzz visible → add thickness and a sparse curve/edge halo; noisy speckle → reduce micro-bump and color contrast; shimmer in motion → lower bump contrast or bake/filter at distance.

<a name="wool-knit"></a>
## Wool knit: columns, loops and stretch

**Action:** Recognise the construction before adding fuzz: stockinette is columns of V-shaped loops; ribbing has alternating raised and recessed columns; cables are crossing braids. Count stitches or estimate pitch from a known body width and match stitch size to the camera. Knit columns run along the garment's length and must follow its panels, not a world-space projection. Decide where the garment stretches (elbow, knee, shoulder) before calling the pattern done.

**Build it in Blender:** Unwrap the garment panel with the stitch columns along V. Texture Coordinate (UV) → Mapping; a Wave band or Brick offset at stitch pitch gives columns/ribs; a skewed second Wave or low-detail Noise can suggest loop heads and yarn irregularity. Use a low-contrast ColorRamp, shallow Bump and high roughness; add a modest Principled **Sheen Weight/Roughness** for the wool halo. On chunky knits, model a repeatable stitch or column with curves or beveled geometry and instance it, or sculpt the main ribs; silhouette loops matter more than shader micro-detail. Add sparse short fuzz curves where close-up light catches the sleeve, and vary yarn thickness slightly to avoid a printed grid. Keep cables and ribs in the UV/geometry, not only in Bump.

**Pass:** At delivery distance the columns run continuously down the garment and remain legible over a bent elbow; a moving light shows a soft yarn halo, not a plastic glint; stitch size matches the zipper, button or body width; seams keep column direction; fuzz is visible only on close silhouettes. **If it fails:** pattern stretches at a bend → fix UV layout or model the yarn; pattern swims while the body moves → repack UVs or bind to the garment; too regular → vary stitch spacing, yarn thickness and Bump; too shiny → raise roughness and use sheen, not coat; looks like corduroy → restore V-loop direction and soft halo; pattern disappears at distance → increase stitch contrast or scale slightly, or add a modeled rib silhouette.

<a name="woven-cloth"></a>
## Woven cloth: warp, weft and slubs

**Action:** Identify the weave and thread pitch. Plain weave (canvas, muslin) crosses warp and weft over-under; twill (denim) makes diagonal wales; linen shows irregular thick/thin slubs and creases; satin has long floats and directional gloss. Warp runs along the garment length; rotate the panel, not the shader, when the grain must change. Judge the weave at the closest camera distance and its color and folds at delivery distance.

**Build it in Blender:** UV or Object coordinates → Mapping; feed two Wave bands rotated 90° to each other (warp and weft), multiply them for color variation and Bump, and add stretched Noise along the threads for slubs. Keep thread pitch matched to real scale: the close-up should show individual crossings, while the wide shot should read as cloth, not a checkerboard. Use high roughness and only gentle Sheen for cotton/linen; use Anisotropic/Tangent controls only for satin-like gloss, not as a default cloth highlight. Model folds, hems, seams, loose threads and thickness in geometry; normals do not give an edge. Tiled scans need a 3×3 seam check on albedo, roughness and normal; bake tileable maps for an engine that cannot sample Blender's procedural nodes.

**Pass:** In close-up the crossed threads read with slight irregularity and the correct warp direction; at delivery distance the pattern settles into folds and color; grazing light shows weave without moiré; seams align and the edge has thickness; cloth hangs from gravity, not a solid shell. **If it fails:** moiré or shimmer in motion → lower micro-contrast or bake/filter at distance; flat paper look → add thickness and folds; checkerboard too regular → uneven thread pitch and stretched-noise slubs; denim reads as canvas → add diagonal twill and worn indigo on high points; linen too noisy → separate coarse slubs from fine threads; pattern floats over folds → fix UVs or use a triplanar/object mapping only where appropriate.

<a name="material-textures"></a>
## Material textures: generate once, inspect everywhere

**Action:** Separate authoring from delivery. Live procedural materials are for Blender renders; bake a material before it goes to a game engine or shared asset. First fix world scale and orientation, then choose UV (garments, unique props) or Object/Generated coordinates (boards, repeated swatches). A texture is not a synonym for bump: base color, roughness, height and normal answer different questions.

**Node toolkit (verified on 5.3.1; confirm sockets on your build):** Texture Coordinate → Mapping sets orientation and anisotropic scale. Noise Texture gives irregular color, pores, slubs and mottling. Wave Texture (Bands or Rings, with Distortion) makes growth rings, ribs and thread bands. Voronoi Texture (Distance, Color, Distance to Edge) makes cells, aggregate or pores. Brick Texture draws a plank/tile/mortar mask, not geometry. ColorRamp, Mix/Multiply and Bump connect them; Normal Map converts image normals; Principled BSDF **Sheen Weight/Roughness/Tint**, **Coat**, **Anisotropic** and **Roughness** carry the finish. Keep base color, roughness and height on separate chains; never drive all three from the same mask at equal strength.

**Bake and portability:** Select an Image Texture node as the bake target and bake in Cycles: Base Color to an sRGB image; Roughness, Metallic, Height and Normal to Non-Color images. Emission bake captures procedural masks; tangent-space normal maps need matching UVs. Check image padding, pack the files and test a 3×3 repeat of each map. glTF carries image PBR maps, not arbitrary Blender procedural nodes; rebuild or bake sheen/anisotropy where the target supports it. `scripts/workshop.py caps` reports what the installed Blender offers; `docs/evidence/materials-2.5.0.json` records the node check for this pass.

**Pass:** Each new swatch (wood, floor, felt, wool, woven) holds at close-up, delivery distance and far view: no visible tiling seam, no moiré on a moving camera, grain and threads follow the part, and a grazing light reveals the intended bump or sheen. A baked copy matches the procedural look in the target viewer. **If it fails:** visible repeat → randomize mapping or make tiles seamless; shimmer → reduce micro-contrast or resolution, or filter the bake; flat → check roughness and bump scale before adding more noise; wrong behavior in the engine → rebuild from baked maps, do not expect procedural nodes to transfer; missing sockets → check Blender version and node names with `caps`.

<a name="game-texture-maps"></a>
## Game texture maps: what each map is for

**Action:** Start from the receiver's material model and list which maps it reads. Exporting a map the shader ignores costs memory and changes nothing. Read the [physical distinctions](materials.md#chapter-optical-surfaces) and [bake steps](materials.md#chapter-texturing-workflow) first; this table is the game-delivery inventory. Color maps are sRGB; Normal, Roughness, Metallic, Specular, AO, Height and masks are linear data (Non-Color) unless the receiver documents another convention.

| Map | Stores | How games use it | Common failure |
|---|---|---|---|
| **Base Color / Albedo** | unlit surface color | multiplied by light; bake unlit color to an sRGB image | painted highlights or cast shadows |
| **Normal** | tangent-space surface tilt (XYZ) | shades detail without changing silhouette; Non-Color → Normal Map | sRGB or wrong green convention |
| **Roughness** | microsurface; white = rough | controls highlight spread; scalar in a mask map | copying gloss into it |
| **Metallic** | 0 dielectric / 1 bare metal | selects metal reflection; mask only where bare metal shows | using it as "more shiny" |
| **Specular / Gloss** | legacy reflectance strength/tint, or inverse roughness | Specular/Gloss targets; not interchangeable with Roughness | mixing both conventions |
| **Ambient Occlusion** | modeled contact occlusion | darkens crevices in material/shader; optional R channel | using it as real shadow lighting |
| **Height / Displacement** | scalar elevation, white = high (record the sign) | Bump, height-to-normal, parallax/POM; true displacement changes silhouette | expecting a normal map to change outline |
| **Emissive** | emitted color/strength | lit signs, lamps, UI; keep separate from diffuse | compensating for a missing light |
| **Opacity / Alpha** | cutout or blend coverage | foliage/decals; test sorting and edge filtering | using alpha as glass |
| **Dirt / Wear / Masks** | grayscale rule maps | drive blends for Base Color, Roughness, Metallic and Bump | shipping unused masks or raw noise |

**Packing examples:** glTF 2.0 core uses a metallic–roughness image (**G = roughness, B = metallic**, linear), base color sRGB, tangent normal, occlusion (R) and emissive. An ORM mask commonly stores AO/Roughness/Metallic in R/G/B, but channel order is a project convention; other engines put roughness in alpha or use a separate specular map. Write the channel map into the asset notes, inspect the imported material in the target engine on a flat plane, and keep textures as PNG/EXR at the resolution the delivery profile allows. A packed mask is data; do not set it to sRGB.

**Pass:** For each map, a named receiver input or export slot consumes it; a flat plane in the target engine shows base color, normal, roughness/metallic and masks at the right strengths; packed channels match the documented layout and sRGB flags. **If it fails:** a map changes nothing → check that the receiver reads it and the channel order; colors look washed out → check sRGB vs Non-Color; metal looks flat → fix the Metallic mask; normal lighting looks wrong → check tangent and green convention.

<a name="normal-and-specular-maps"></a>
## Normal and specular maps: build and verify

**Action:** Choose the target workflow before the first bake: metallic–roughness uses Normal + Roughness + Metallic; a legacy specular/gloss target uses Specular + Gloss. A normal map changes shading, not geometry; Bump and Normal are not interchangeable files. The [high-to-low setup](materials.md#chapter-texturing-workflow) covers receiver, cage and tangent details.

**Generate a tangent normal in Blender:** (1) For sculpted detail, keep a clean low mesh with final UVs and a matching high-detail copy; select the low mesh **last/active** and bake **Normal → Tangent → Selected to Active**. (2) For procedural materials, build a grayscale height (Noise/Wave/Voronoi → ColorRamp; white = high), rebuild it on a subdivided copy and bake, or convert the height with a height-to-normal tool; a Bump node output is not a file. (3) For hand-painted height, paint a Non-Color height map, then convert or displace a subdivided copy. Save a linear height master too if parallax may be needed.

**Wire and check it:** Image Texture (data only) → Non-Color → **Normal Map** (`Tangent`, matching UV map) → Principled Normal. On a flat test plane the raised feature must point toward the light in the same direction as the height; if it inverts, check the receiver's green convention (OpenGL +Y vs DirectX −Y) and flip green only if that target requires it. Inspect a UV seam on a curved part, one shallow and one deep feature, and the lowest mip; noisy or faceted normals usually mean too little bake resolution, a bad cage or ray distance, or aggressive compression.

**Specular in practice:**
- **Metallic–roughness:** leave dielectric Specular at the material default (Principled `Specular IOR Level` / `Specular Tint`); use Metallic only for bare metal. Add a specular value where the target exposes one for strong dielectrics (wet, varnish, coated glass), not for every surface.
- **Specular/Gloss target:** a specular map stores broadband reflectance and tint, not roughness; gloss is `1 − roughness` only after verifying the receiver's convention. Paint broad regions and derive from the same Principled source; bake via Emission into a Non-Color image. Never cast a roughness image into a Specular slot without conversion. If the engine asks for a smoothness channel, invert roughness once at export, not in the creative source.

**Pass:** Relief moves with the light without changing the silhouette; a bevel and a recess show no seam on the normal map; specular regions change highlight width/intensity like the reference instead of carrying a painted highlight; converting a test patch from metallic–roughness to specular/gloss preserves its look. **If it fails:** dents read as bumps → check green/tangent convention; black patches → bake margin or target UV; washed-out detail → check normal strength and color space; flat-looking metal → check the Metallic mask rather than adding Specular; roughness/gloss inverted → verify conversion before editing textures.

<a name="dirt-wear-game-masks"></a>
## Dirt and wear maps: author rules, then bake

**Action:** Build dirt from location rules, not one global noise. Pick two or three that match the asset's story: cavity grime, top dust, edge wear, drips or hand polish. The [optical chapter](materials.md#chapter-optical-surfaces) explains why AO is not dirt; this is the game-authoring recipe.

**Blender sources:** Cycles `Ambient Occlusion` node or **Bake → AO** for crevice contact; Geometry → `Pointiness` (Cycles) or a curvature/cavity map for convex edges and concave corners; Object/Generated Z or normals for upward-facing dust; stretched Noise along world Z for drips; Texture Paint on a named Non-Color image for masks that only the story knows (clean label, polished handle). Use a ColorRamp to narrow each rule before multiplying it by a hand-painted exclusion mask. Preview each mask through Emission on the model; do not stack Noise over Noise without a clear location.

**Four worked masks:**
1. **Cavity grime:** inverted AO × small Noise → ColorRamp → mix desaturated dark brown into Base Color and raise Roughness; optionally add a very small Bump for crust. Keep the albedo shift modest; grime often reads mostly through roughness and reduced contrast.
2. **Chipped paint / edge wear:** curvature mask → narrow ColorRamp → sparse Noise breakup → mask chooses two material states: intact paint (dielectric, painted color) vs exposed substrate (Metallic 1 where metal, different Roughness). Exclude clean handles with the painted mask; not every edge is worn equally.
3. **Ground dust:** world-Z gradient near the floor × upward-facing normal → desaturate and lighten Base Color, raise Roughness. Fade before the handle; test a duplicate shelf where dust must not appear on the underside.
4. **Drips / streaks:** stretched Noise along the vertical axis × a painted path from seam or lip → darken Base Color and alter Roughness along the streak. The source must sit above the streak; stop at ledges.

**Bake and deliver:** Combine the chosen masks in the node tree, then bake each scalar (Roughness, Metallic, AO if requested) through Emission to Non-Color images and Base Color to sRGB (see [bake workflow](materials.md#chapter-texturing-workflow)). Keep the same UV layout, padding and 3×3/low-mip check. A dirt map is not a shadow or lightmap; never bake scene illumination into it. For engine-side mask blends, export the mask as a separate grayscale channel only if the material actually samples it.

**Pass:** At delivery distance grime sits in recesses and contact areas, wear follows the handled edges, dust lies on top surfaces, and drips run from a real source; moving the highlight leaves dirt fixed to the geometry; the mask survives a lower mip. **If it fails:** everything is equally dirty → multiply by a painted exclusion mask and lower Noise contrast; dirt vanishes at distance → increase rule contrast/feature size or resolution; edge wear floats mid-face → check curvature source scale; rust on plastic → fix material/state masks; banding → use 16-bit masks or smoother ramps before baking.

<a name="parallax-game-delivery"></a>
## Parallax in games: height, POM and fallbacks

**Action:** Decide what the player must see: relief shading, view-dependent depth, or a real silhouette. Bump/Normal gives shading relief; parallax gives view-dependent depth on a flat or low surface; true geometry changes the outline and casts shadows. The [parallax definition](materials.md#chapter-optical-surfaces) explains the math; this is the game-delivery checklist.

**Height map first.** Author a grayscale height (white = high; write the convention in the asset notes): Brick joints, Wave rings or Noise pores → ColorRamp, sculpted high-poly, or measured displacement. Height and normal can share the same source. Do not try to reconstruct accurate height from a normal map. Store height as a linear texture or in a packed channel your target supports, and test tile seams in the height map itself.

| Delivery level | What it adds | How to deliver |
|---|---|---|
| **Normal/Bump** | shading relief only; cheapest | Normal Map → Principled Normal; confirm under grazing light and at lower mips |
| **Parallax / POM** | view-dependent depth; outline stays flat | set up the target engine's parallax material function; feed height, tangent-space view and step count; sample Base Color/Roughness at the displaced UV; keep a normal-map fallback |
| **True displacement / geometry** | silhouette, self-shadow and collision | model or subdivide the recess; test memory and frame time; use real geometry for thresholds and openings |

**Blender and export:** Blender Bump/Normal nodes do not provide portable POM. A single UV offset is not parallax occlusion mapping. Offline, subdivide and displace real geometry for true depth. For a real-time target, supply the height map and build/test POM inside that engine's shader or material function; core glTF has no standard parallax shader or POM slot. Parallax depth is a view effect, not a physical recess: shadows and collisions still need geometry. Keep high layer counts for hero close-ups only and fade to normal mapping at distance.

**Pass:** From face-on, 45° and grazing angles, depth inside joints shifts consistently with the camera and never pulls texture through a wall; the silhouette stays stable; the normal fallback remains acceptable; there is no shimmer, UV swimming or seam bleeding; a quality toggle reduces layers without a brightness jump. **If it fails:** depth reverses when the camera moves → check height sign (white high/low) and tangent-space view direction; warped or stretched depth at edges → pad UV islands and clamp offsets; stair-step bands → increase steps or fade to normal earlier; dark halos → reduce offset or depth; missing shadow → accept the limitation or use real geometry; too slow on target → fewer layers, lower resolution or normal fallback.

<a name="game-texture-examples"></a>
## Game texture examples: three asset recipes

**Manual variations, not measured results.** Keep a flat test plane and a small version of the asset beside one reference object at the delivery camera.

1. **Chipped painted steel panel (Normal + Specular/Metallic + Dirt).** Model a beveled plate and a high-poly version with dents and bolt heads; unwrap the low plate, bake Tangent Normal and AO. Make a curvature/pointiness edge mask → narrow ramp → Noise breakup, then combine with hand-painted excludes. Base Color = paint colour mixed to bare steel through the mask (Metallic 1 only on exposed metal); Roughness = paint vs steel; add cavity grime from inverted AO in crevices and dust near the floor. Pack channel maps for the target. **Check:** a moving strip light travels across paint and steel differently, chips stay at handled edges, and the panel silhouette never changes when the normal map is muted.
2. **Brick wall with parallax option (Height + Normal + AO + Albedo).** Brick Texture + Noise gives joints and chips; turn the grayscale height into a normal by baking a subdivided copy (or a height-to-normal tool) and bake AO for mortar. Vary brick color and roughness per cell and keep mortar matte. In the engine, feed the same height into its POM material and compare at 45° and grazing angles against the normal-only fallback. **Check:** mortar looks recessed as the camera moves, tiles repeat without seams, and disabling POM leaves a clean normal-mapped wall.
3. **Worn wooden floor (Normal + Roughness + Dirt/AO).** Build the staggered board layout as geometry (see [floors](#floor-layouts)); run grain along each board, add pores through small Bump or Normal only where close-up light shows them, and bake AO for board gaps. Use a world-space footpath mask to lower roughness and dry or desaturate traffic lanes; add dust to corners with inverted AO × Noise. **Check:** a single low grazing light breaks at each bevel, board grain turns per board, wear follows the walked path without changing the albedo everywhere, and a 3×3 tiled test shows no seam at the lowest mip.

**Pass:** Each recipe holds at the delivery camera and one grazing-light view; muting a map changes only its intended property; a 3×3 tile or lowest mip has no seam. **If it fails:** muting the normal changes the silhouette or does nothing → check tangent and wiring; dirt looks painted-on → rebuild from AO, curvature and painted masks; POM swims → reduce the offset or fall back to the normal map.

<a name="generated-textures"></a>
## Textures from a photo or generator: find painted light and dead channels

**Action:** Show only the base color: *Viewport Shading ▸ Solid ▸ Color ▸ Texture*. A shadow under the chin, a highlight or one bright side is painted light. Then light the model once from the left and once from the right. What does not move is paint.

- **Remove it at the source:** photograph in even light, or use a tool that takes the light out before painting; Hunyuan3D 2 and Stable Fast 3D are built to do so. Otherwise clone from clean areas of the same material.
- **Channels:** glTF keeps roughness in the green and metallic in the blue channel of one picture. Set it to *Non-Color*.
- **One value for everything:** Stable Fast 3D writes a single roughness and a single metallic value. Skin, cloth and buckle need their own: split the material or paint a mask.
- **Opacity:** TRELLIS.2 exports its GLB as opaque and leaves the alpha in the color image. Connect *Alpha* to the Principled BSDF. `workshop.py intake` reports this when the image sits directly on *Base Color*. Alpha is for cut-outs such as lace and leaves; glass needs *Transmission*.

**Pass:** With the lamp left and right the shading mirrors. Metal, cloth and skin answer the light differently. Lace and leaves are cut out and nothing else is.

**If it fails:** Everything looks like plastic → one roughness for all; compare `metal-plastic`. The whole object sorts wrongly after connecting alpha → give the see-through part its own material. The seam shows after repainting → paint in 3D across it, not on the flat image. One spot in a foreign color → `stray-color`.

<a name="stray-color"></a>
## Take a stray color out of a generated texture

**Action:** Generators smear neighbors into each other: skin in the hair, metal on cloth. First show only the base color (*Solid ▸ Color ▸ Texture*). If the spot is missing there, it comes from the material. Healing the flat image pulls in foreign colors at UV borders. *Blur Attribute* fills from the clean surface around it; image and UVs stay.

In *Weight Paint* mark the spot and one ring around it in the group `Stain`, weight 1, then run this in Object Mode. Every further spot needs a new group:

```python
import bpy
IMAGE, GROUP, ROUNDS = 'Base', 'Stain', 400   # rounds: at least (vertices across the spot) squared
ob = bpy.context.object
assert ob.data.uv_layers and GROUP in ob.vertex_groups and GROUP not in ob.modifiers, 'Needs a UV map and a new painted group'
group = ob.vertex_groups[GROUP].index
spot = {v.index for v in ob.data.vertices if any(g.group == group and g.weight > 0 for g in v.groups)}
slots = {p.material_index for p in ob.data.polygons if spot.issuperset(p.vertices)}
assert len(slots) == 1, 'Paint whole faces of one material'
shader = ob.material_slots[slots.pop()].material.node_tree
base = next(n for n in shader.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']
used = {n.image.name for n in shader.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.size[0]}
assert base.is_linked and IMAGE in used, f'IMAGE must be one of {used}'
tree = bpy.data.node_groups.new(GROUP, 'GeometryNodeTree')
for way in ('INPUT', 'OUTPUT'):
    tree.interface.new_socket('Geometry', in_out=way, socket_type='NodeSocketGeometry')
def pin(sockets, name): return next(s for s in sockets if s.name == name and s.enabled)
def named(name, kind, source=None, domain='POINT'):    # read an attribute, or store one
    node = add('GeometryNodeStoreNamedAttribute' if source else 'GeometryNodeInputNamedAttribute')
    node.data_type, node.inputs['Name'].default_value = kind, name
    if not source:
        return pin(node.outputs, 'Attribute')
    node.domain = domain
    link(source, pin(node.inputs, 'Value')); link(chain[-1].outputs[0], node.inputs['Geometry'])
    chain.append(node)
add, link = tree.nodes.new, tree.links.new
chain = [add('NodeGroupInput')]
image, blur = add('GeometryNodeImageTexture'), add('GeometryNodeBlurAttribute')
image.inputs['Image'].default_value = bpy.data.images[IMAGE]
link(named(ob.data.uv_layers.active.name, 'FLOAT_VECTOR'), image.inputs['Vector'])
named(GROUP + ' raw', 'FLOAT_COLOR', image.outputs['Color'], 'CORNER')    # per corner: seams stay clean
blur.data_type, blur.inputs['Iterations'].default_value = 'FLOAT_COLOR', ROUNDS
link(named(GROUP + ' raw', 'FLOAT_COLOR'), pin(blur.inputs, 'Value'))
link(named(GROUP, 'FLOAT'), blur.inputs['Weight'])
named(GROUP + ' color', 'FLOAT_COLOR', pin(blur.outputs, 'Value'))
named(GROUP + ' mask', 'FLOAT', named(GROUP, 'FLOAT'))
link(chain[-1].outputs[0], add('NodeGroupOutput').inputs[0])
ob.modifiers.new(GROUP, 'NODES').node_group = tree
bpy.ops.object.modifier_move_to_index(modifier=GROUP, index=0)    # before Subdivision
mix, color, where = map(shader.nodes.new, ['ShaderNodeMix'] + ['ShaderNodeAttribute'] * 2)
mix.data_type, color.attribute_name, where.attribute_name = 'RGBA', GROUP + ' color', GROUP + ' mask'
for a, b in ((where.outputs['Fac'], 0), (base.links[0].from_socket, 6), (color.outputs['Color'], 7)):
    shader.links.new(a, mix.inputs[b])
shader.links.new(mix.outputs[2], base)
```

**Pass:** In *Material Preview* the spot is gone. *Solid* still shows the old image.

**If it fails:** A shadow of the spot stays → more rounds, or paint one ring more. Strands inside the spot are gone → paint them again. For a GLB bake it first: *Diffuse*, only *Color*, *Metallic* 0, into a new image.

<a name="clothes-shadow"></a>
## The shadow of removed clothes stays on the skin

**Action:** Take the clothes off and look at the skin in *Solid ▸ Color ▸ Texture*, then as *Attribute*. A line of the sock or the hem that is still there was painted or baked into something the skin keeps:

- **Occlusion map or baked color:** bake it again without clothes. Switch them off with the **camera icon** (*Disable in Renders*). The eye and the monitor icon do not count for a bake. In our test the leg under a sock hidden with either of them still came out black, 0.0 instead of 1.0; with the camera icon off it was clean.
- **Color attribute:** it often holds a second copy of the same shadow. Check it on its own.
- **Mask or decal in the material:** mute one input after the other until the line disappears. The one that did it is the cause.

Afterwards keep one clean skin for all outfits. A drawn shadow belongs to the garment: a mask that is switched with it, or a real shadow in the engine. Not both, or the spot turns too dark.

**Pass:** Without clothes no trace of hem, strap or cuff is left, while blush, knuckles and the skin's own folds remain. With the clothes back on, the contact looks as before.

**If it fails:** Gray clay shows the dent too → the body itself was squeezed for this outfit; put that into a shape key that comes and goes with the garment. Clean in Blender but not in the engine → it still loads the old map; check the file name in the export.

<a name="texture-real-size"></a>
## Give a tiling texture its real size

**Action:** Find out how many meters one repeat covers. Poly Haven shows it on the page of the texture, such as *3m wide* for Brick Wall 001. Apply the object's scale. Then choose one way:

- **Flat face with UVs from 0 to 1:** set the *Mapping* scale to `wall width / texture width` and `wall height / texture height`. A 4 × 3 m wall with a 2 × 2 m texture needs 2 and 1.5. One shared factor cannot be right for both: the one that keeps the area, 1.73, repeats every 2.31 × 1.73 m.
- **Many walls and boxes:** assign the material first, then *UV ▸ Cube Projection* with *Cube Size* equal to the shorter side of the texture. *Correct Aspect*, on by default, takes the other side from the picture: size 1 and a picture of 2:1 gave repeats of 2 × 1 m. *Mapping* stays at 1.
- **No UVs:** for a square texture *Object* coordinates and *Box* projection, scale `1 / texture size` on every axis.

Both projections keep the picture upright on walls along the X and Y axes. On floors its top points to +Y with *Cube Projection* and to +X with *Box*, which matters for boards. *Cube Projection* mirrors it on faces that look to −X, +Y or −Z; lettering shows it. Both stretch it on slopes, at 45° by 1.4: unwrap roofs instead.

**Pass:** Next to a figure of known height one brick, tile or board has its real size. Two neighboring objects show the same size.

**If it fails:** Bricks like loaves → wrong factor. Stretched in one direction → use both axes. Different from object to object → a scale is not applied. The repeat becomes visible → `material-textures`.

Poly Haven's textures, models and HDRIs are CC0 and free on its website. Its Blender add-on, which sets this size for you, is sold (code GPL-3.0). It measures the average area, so it also needs UVs in proportion.

<a name="wet-ground"></a>
## Wet ground: puddles in the low spots, streaks between them

**Action:** Give the ground its real unevenness first. Then let one height decide everything: water stands below `level`, is flat there and ends in a level line. The code changes the *Principled BSDF* in the active material slot; its color and roughness textures stay in use.

```python
import bpy

def wet(mat, level=0.0, uneven=.04, spots=.5, damp=.4):
    """level: water level, world height in m; uneven: height of dips the mesh lacks, m; spots: dips per meter;
    damp: share of the dry roughness left between the puddles."""
    if not mat: raise ValueError('the active slot has no material')
    tree = mat.node_tree
    if any(n.label == 'Puddles' for n in tree.nodes): raise ValueError('this material is wet already')
    skin = [n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED' and n.outputs[0].links]
    if len(skin) != 1: raise ValueError('expected one connected Principled BSDF')
    def add(kind, *values, **settings):
        node = tree.nodes.new('ShaderNode' + kind)
        for key, value in settings.items(): setattr(node, key, value)
        for socket, value in zip(node.inputs, values):
            if hasattr(value, 'links'): tree.links.new(value, socket)
            else: socket.default_value = value
        return node.outputs
    def num(op, *values): return add('Math', *values, operation=op)[0]
    def mix(kind, first, a, b, out):
        node = tree.nodes.new('ShaderNodeMix'); node.data_type = kind
        for socket, value in zip((node.inputs[0], node.inputs[first], node.inputs[first + 1]), (pool, a, b)):
            if hasattr(value, 'links'): tree.links.new(value, socket)
            else: socket.default_value = value
        return node.outputs[out]
    here = add('NewGeometry')
    dips = add('TexNoise', here['Position'])[0]; dips.node.inputs['Scale'].default_value = spots
    high = num('MULTIPLY_ADD', num('SUBTRACT', dips, .5), uneven, add('SeparateXYZ', here['Position'])[2])
    shore = add('MapRange', high, level, level + max(uneven, .01) / 20, 1, 0); shore[0].node.label = 'Puddles'
    pool = shore[0]
    def old(name):
        socket = skin[0].inputs[name]
        if socket.links: return socket.links[0].from_socket
        return here['Normal'] if name == 'Normal' else socket.default_value
    dark = add('VectorMath', (.5, .5, .5), operation='MULTIPLY')
    color = old('Base Color')
    if hasattr(color, 'links'): tree.links.new(color, dark[0].node.inputs[1])
    else: dark[0].node.inputs[1].default_value = color[:3]
    new = {'Base Color': dark[0], 'Roughness': mix('FLOAT', 2, num('MULTIPLY', old('Roughness'), damp), .02, 0), 'Normal': mix('VECTOR', 4, old('Normal'), here['True Normal'], 1)}
    for name, socket in new.items(): tree.links.new(socket, skin[0].inputs[name])

wet(bpy.context.object.active_material)
```

The long streaks are no extra effect: they are the reflection on a surface that is not quite smooth. From eye height a square lamp was as tall as wide in the puddle, 2.8 times as tall at roughness 0.2 and 3.1 times at 0.35.

**Pass:** Puddles lie in the dips and mirror undisturbed; on a slope they end in a level line. Between them lamps are stretched towards the camera.

**If it fails:** Dry everywhere → `level` is a height in the world; a street at 3 m needs about 3. The puddle ripples like the asphalt → its *Normal* still comes from the ground. All of it is a mirror → lower `level`; on flat ground 1 cm decides between dry and flooded. Nothing is reflected → give the scene lamps or a sky. EEVEE loses the reflection at the edge of the picture → turn on *Raytracing*, add a *Light Probe ▸ Plane*, or use Cycles. For an engine bake color, roughness, normal and the mask *Puddles*.

<a name="water-depth"></a>
## Water with a bottom: color and foam from the real depth

**Action:** In Cycles model the water as a closed body with *Volume Absorption* and a clear surface; the color then follows by itself. *Color* is what one meter leaves over at density 1, roughly: use a turquoise such as `(0.55, 0.9, 0.95)` and set the clarity with *Density*.

A game engine and foam need the depth as a number. This writes it to every vertex of the water:

```python
import bpy
from mathutils.bvhtree import BVHTree

def water_depth(water, ground, open_sea=50):
    """Vertical meters of water below each vertex, 0 on land, open_sea where there is no ground."""
    if len(water.data.vertices) < 100: raise ValueError('subdivide the water: depth is stored per vertex')
    if water.data.users > 1: raise ValueError('this water mesh is shared: make it single-user first')
    graph = bpy.context.evaluated_depsgraph_get()
    if water.mode == 'EDIT' or len(water.evaluated_get(graph).data.vertices) != len(water.data.vertices):
        raise ValueError('leave Edit Mode and apply modifiers that add vertices to the water')
    shape = ground.evaluated_get(graph); mesh = shape.to_mesh()
    tree = BVHTree.FromPolygons([shape.matrix_world @ v.co for v in mesh.vertices], [p.vertices for p in mesh.polygons])
    shape.to_mesh_clear()
    depth = []
    for vertex in water.data.vertices:
        top = water.matrix_world @ vertex.co
        above, up = tree.ray_cast(top, (0, 0, 1))[:2]
        below = tree.ray_cast(top, (0, 0, -1))[0]
        buried = above is not None and up.z > 0
        depth.append(0 if buried else top.z - below.z if below is not None else open_sea)
    old = water.data.attributes.get('depth')
    if old: water.data.attributes.remove(old)
    water.data.attributes.new('depth', 'FLOAT', 'POINT').data.foreach_set('value', depth)
    return depth

water_depth(bpy.data.objects['Water'], bpy.data.objects['Ground'])
```

- **Color without a volume:** `ground color × exp(-(1 - tint) × density × way)` per channel. The light goes down *and* back up: with sun and camera overhead the way is twice the depth. 2 m of water with the tint above and density 0.5 left 41 % of red, 82 % of green and 90 % of blue. At a flat angle the way is longer.
- **Foam:** *Attribute* `depth` → *Map Range* from 0.15 to 0 m, multiplied by a moving noise. On a beach that falls 1 m in 10 m this gives a band 1.5 m wide, on a steep rock only a line, as it should.
- **Far away** the surface shows more sky than ground. That is the Fresnel effect of the surface, not another water color.

**Pass:** At the shore the sand is visible, stones fade with depth and red fades first. Foam follows every rock without being painted.

**If it fails:** One flat blue → the volume is not closed, or the bottom lies right under the surface. Black → too dense, or too few *Transmission* and *Volume* bounces. Foam in steps → the water mesh is coarser than the band. Land counts as deep → the normals of the ground point down. Dry under a pier → it is a single sheet facing up; give it thickness. Boats and piles need foam as well → join copies of them to the ground for this step. An engine can compare the depth buffer with the surface instead; that measures along the view.

<a name="tile-repeat"></a>
## Break the visible repeat of a ground texture

**Action:** First check `texture-real-size`; a bigger picture repeats just the same. Then slow noise fades between shifted copies. All images of the active material get the same shifts, so color, roughness and normals stay together.

```python
import bpy

def shuffle(mat, spots=.6, kinds=8, grid=None):
    """spots: changes per repeat; grid=(4, 8): whole bricks, 4 across and 8 courses."""
    if not mat: raise ValueError('the active slot has no material')
    tree = mat.node_tree
    def hidden(tree): return any(n.type == 'GROUP' and n.node_tree and (hidden(n.node_tree) or any(
        m.type == 'TEX_IMAGE' for m in n.node_tree.nodes)) for n in tree.nodes)
    if hidden(tree): raise ValueError('ungroup the images first, or the maps drift apart')
    pictures = [n for n in tree.nodes if n.type == 'TEX_IMAGE' and n.outputs['Color'].links]
    if any(n.label == 'Shuffled' for n in tree.nodes): raise ValueError('this material is shuffled already')
    if not pictures: raise ValueError('no connected image in this material')
    if any(n.outputs['Alpha'].links for n in pictures): raise ValueError('cutouts would no longer fit their color')
    def add(kind, *values, **settings):
        node = tree.nodes.new('ShaderNode' + kind)
        for key, value in settings.items(): setattr(node, key, value)
        for socket, value in zip(node.inputs, values):
            if hasattr(value, 'links'): tree.links.new(value, socket)
            else: socket.default_value = value
        return node.outputs
    def num(op, *values): return add('Math', *values, operation=op)[0]
    for picture in pictures:
        source = picture.inputs['Vector']
        place = source.links[0].from_socket if source.links else add('TexCoord')['UV']
        noise = add('TexNoise', place)[0].node
        noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = spots, 0
        step = num('MULTIPLY', noise.outputs[0], kinds)
        first, colors = num('FLOOR', step), []
        for index in (first, num('ADD', first, 1)):
            shift = add('TexWhiteNoise', noise_dimensions='1D')
            tree.links.new(index, shift[0].node.inputs['W']); shift = shift['Color']
            if grid:
                size = (*grid, 1)
                shift = add('VectorMath', shift, size, operation='MULTIPLY')[0]
                shift = add('VectorMath', add('VectorMath', shift, operation='FLOOR')[0], size, operation='DIVIDE')[0]
            copy = add('TexImage', add('VectorMath', place, shift, operation='ADD')[0])[0].node
            for name in ('image', 'interpolation', 'projection', 'projection_blend', 'extension'): setattr(copy, name, getattr(picture, name))
            copy.label = 'Shuffled'; colors.append(copy.outputs['Color'])
        fade = add('MapRange', num('FRACT', step), .3, .7, 0, 1, interpolation_type='SMOOTHSTEP')[0]
        mix = tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        for socket, value in zip((mix.inputs[0], mix.inputs[6], mix.inputs[7]), (fade, *colors)): tree.links.new(value, socket)
        for link in list(picture.outputs['Color'].links): tree.links.new(mix.outputs[2], link.to_socket)

shuffle(bpy.context.object.active_material)
```

Turning tiles at random made the jump at their edges 2.7 times as large and lights normal maps from the wrong side. Turn only slabs whose edge *is* a joint.

**Pass:** From above no stain comes back in a row. In a test the similarity one repeat further fell from 1.00 to 0.25, contrast by 6 %.

**If it fails:** Joints cross → set `grid`. Blurred patches → a picture with less contrast. One stone still stands out → remove it from the picture. Too even from afar → vary the brightness with large soft noise.

<a name="window-rooms"></a>
## Rooms behind windows without building them

**Action:** Make the panes one flat object whose outside faces local −Y. The shader follows each view ray into an imagined box behind the glass (*interior mapping*, Joost van Dongen, 2008). No geometry is added; the rooms shift with the camera.

```python
import bpy

def rooms(pane, width=3, height=3, depth=4, lit=.6):
    """Size of one room in local units, counted from the object's origin; lit: share of rooms with light."""
    if pane.type != 'MESH' or pane.mode == 'EDIT' or len(pane.material_slots) > 1:
        raise ValueError('leave Edit Mode; the panes need a mesh of their own with one material slot')
    shape = pane.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    if any(p.normal.y > -.999 for p in shape.polygons): raise ValueError('every pane has to be flat and face local -Y')
    mat = bpy.data.materials.new('Rooms')
    if not mat.node_tree: mat.use_nodes = True
    tree = mat.node_tree; tree.nodes.clear()
    def add(kind, *values, **settings):
        node = tree.nodes.new('ShaderNode' + kind)
        for key, value in settings.items(): setattr(node, key, value)
        for socket, value in zip(node.inputs, values):
            if hasattr(value, 'links'): tree.links.new(value, socket)
            else: socket.default_value = value
        return node.outputs
    def vec(op, *values): return add('VectorMath', *values, operation=op)[0]
    def num(op, *values): return add('Math', *values, operation=op)[0]
    size, half = (width, depth, height), (.5, .5, .5)
    place = vec('MULTIPLY', add('TexCoord')['Object'], (1, 0, 1))
    view = add('VectorTransform', add('NewGeometry')['Incoming'], vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT')[0]
    ray = vec('MULTIPLY_ADD', view, (-1, -1, -1), (1e-6, 1e-6, 1e-6))
    cell = vec('FLOOR', vec('DIVIDE', place, size))
    start = vec('SUBTRACT', place, vec('MULTIPLY', cell, size))
    wall = vec('MULTIPLY', vec('MULTIPLY_ADD', vec('SIGN', ray), half, half), size)
    way = add('SeparateXYZ', vec('DIVIDE', vec('SUBTRACT', wall, start), ray))
    near = num('MINIMUM', num('MINIMUM', way[0], way[1]), way[2])
    hit = vec('DIVIDE', vec('MULTIPLY_ADD', ray, add('CombineXYZ', near, near, near)[0], start), size)
    hit.node.label = 'Room 0-1'
    dice = add('SeparateColor', add('TexWhiteNoise', cell)['Color'])
    side, floor = num('COMPARE', way[0], near, 1e-4), num('LESS_THAN', add('SeparateXYZ', hit)[2], .001)
    bright = num('SUBTRACT', num('MULTIPLY_ADD', add('SeparateXYZ', hit)[2], .5, .4), num('MULTIPLY_ADD', side, .3, num('MULTIPLY', floor, .3)))
    power = num('MULTIPLY', bright, num('MAXIMUM', num('LESS_THAN', dice[0], lit), .03))
    tone = add('CombineColor', 1, num('MULTIPLY_ADD', dice[1], .35, .6), num('MULTIPLY_ADD', dice[2], .6, .3))[0]
    glass = add('MixShader', add('Fresnel', 1.45)[0], add('Emission', tone, power)[0], add('BsdfAnisotropic', (1, 1, 1, 1), .02)[0])
    add('OutputMaterial', glass[0])
    return mat

pane = bpy.context.object
pane.active_material = rooms(pane)
```

*Room 0-1* is the place that was hit: x to the right, y into the depth (1 = back wall), z up. Use it for wallpaper or, where y is 1, for a picture of furniture.

**Pass:** Side walls, floor and back wall differ in brightness; walking past, the side walls open and close. Some are dark. Against built rooms 99 % of the pixels differed by less than 0.002, also on turned and scaled walls.

**If it fails:** Rooms cut by the window frame → move the object's origin to a room corner or fit `width` and `height`. Colored cards instead of rooms → keep `side` and `floor`. glTF drops it: rebuild the same lines in the engine's shader. Furniture stays flat: use it for windows nobody can walk up to.
