# Blender Workshop library

Start with the [field cards](field-cards.md), or look up a specific topic in the [production atlas](production-atlas.md). Each route ends with a check you can run on your own work. No Blender projects, rendered exercises, third-party models, videos, or caches are included in this skill.

Use the [offline commands and optional labs](portable-use.md) with your local tools. A historical case study records the original test; it does not imply its scene is supplied. Only the included generators are needed for the reproducible examples described in the lab guide.

## Chapters

**Body and face:** [Human production](figure-workflows.md#human-production) · [Proportions](figure-workflows.md#human-proportions) · [Reference fit](figure-workflows.md#human-reference-fit) · [Anatomy](figure-workflows.md#human-anatomy) · [Variation](figure-workflows.md#human-variation) · [Face realism](figure-workflows.md#human-face-realism) · [Eyes](figure-workflows.md#human-eyes) · [Mouth](figure-workflows.md#human-mouth) · [Skin](figure-workflows.md#human-skin) · [Hands feet](figure-workflows.md#human-hands-feet)

**Hair and headwear:** [Guides](figure-workflows.md#hair-guides) · [Cards](figure-workflows.md#hair-cards) · [Headwear](figure-workflows.md#hair-headwear)

**Clothing:** [Patterns](figure-workflows.md#garment-patterns) · [Seams](figure-workflows.md#garment-seams) · [Drape](figure-workflows.md#garment-drape) · [Layers](figure-workflows.md#garment-layers) · [Materials](figure-workflows.md#garment-materials) · [Details](figure-workflows.md#garment-details)

**Fit and wardrobe:** [Footwear](figure-workflows.md#garment-footwear) · [Accessories](figure-workflows.md#garment-accessories) · [Motion check](figure-workflows.md#garment-motion-check) · [Cache](figure-workflows.md#garment-cache) · [Clothing](figure-workflows.md#historical-clothing)

**Motion and delivery:** [Retarget](figure-workflows.md#human-retarget) · [Speech](figure-workflows.md#human-speech) · [Game export](figure-workflows.md#character-game-export) · [Package](figure-workflows.md#character-package) · [Review](figure-workflows.md#character-review)

**Character turnaround:** [Choose evidence](figure-workflows.md#avatar-sources) · [Camera-only test](figure-workflows.md#avatar-orbit) · [Review the weakest angle](figure-workflows.md#avatar-review) · [Cheek depth](figure-workflows.md#avatar-cheek) · [Hair and face lines](figure-workflows.md#avatar-ink) · [Costume design](figure-workflows.md#avatar-costume)

**Rigged avatar:** [First playable pass](figure-workflows.md#avatar-production) · [Compare landmarks](figure-workflows.md#avatar-fit) · [Eyes](figure-workflows.md#avatar-eye) · [Check facial keys](figure-workflows.md#avatar-keys) · [Costume fit](figure-workflows.md#avatar-tailoring) · [Hair in motion](figure-workflows.md#avatar-springs) · [Build integrity](figure-workflows.md#avatar-revision)

**Checks in motion:** [Read coordinates](figure-workflows.md#avatar-grid) · [Drawn turn angle](figure-workflows.md#drawn-turn-angle) · [Surface breaks and pops](figure-workflows.md#pose-strain) · [Resize a rig](figure-workflows.md#rig-resize) · [Clean a face capture](figure-workflows.md#face-capture) · [Planted feet and walking speed](motion.md#planted-foot) · [IK to FK without a jump](motion.md#ik-fk-switch) · [Rotations that flip](motion.md#rotation-flip)

**Avatars in use:** [Export as VRM](game-assets.md#vrm-export) · [Swinging hair in a VRM](game-assets.md#vrm-spring-chain) · [What a live program wants](game-assets.md#avatar-receivers) · [MToon shading](character-surfaces.md#soft-vrm)

**Bodies and helpers:** [Parametric body](figure-workflows.md#parametric-body) · [Girth like a tape](figure-workflows.md#tape-girth) · [Twist helper bones](figure-workflows.md#twist-bones) · [Blink with expression](figure-workflows.md#blink-mix) · [Two expressions that fold together](figure-workflows.md#combination-key) · [Expressions on a new mesh](figure-workflows.md#carry-expressions) · [Skin under clothes](figure-workflows.md#cover-check)

**Shots:** [Readable timing](motion.md#read-timing) · [Expression switch](motion.md#expression-switch) · [Boiling lines](motion.md#line-boil) · [Beats on markers](motion.md#beat-map) · [Motion across a cut](production.md#cut-match) · [Layered 2.5D](production.md#layered-cutout) · [Control passes for video models](production.md#video-control-pass) · [Interpolate or upscale](production.md#interpolate-upscale)

**Outside models and scans:** [Check before editing](modeling.md#mesh-intake) · [New topology, same look](modeling.md#mesh-rebuild) · [Jagged outline](modeling.md#jagged-outline) · [Part from two outlines](modeling.md#outline-loft) · [Image to 3D](modeling.md#ai-3d-models) · [Scan from photos](modeling.md#photo-scan) · [Painted light and dead channels](materials.md#generated-textures) · [Stray color](materials.md#stray-color) · [Shadow of removed clothes](materials.md#clothes-shadow) · [Real size of a tiling texture](materials.md#texture-real-size) · [Parts without weights](deformation.md#skipped-weights)

**Props and engines:** [Prop from a list of parts](modeling.md#part-kit) · [Names in Godot](game-assets.md#godot-names) · [Limits of Roblox](game-assets.md#roblox-limits) · [Hair curves to cards](game-assets.md#curves-to-cards)

**Rooms, places and backdrops:** [Furnish and walk](spaces.md#room-walk) · [Gaussian splats](spaces.md#splat-scene) · [Real terrain](spaces.md#real-terrain) · [Limits of a panorama](spaces.md#panorama-world) · [Stable random placement](spaces.md#stable-seeds)

**Outdoor scenes and streets:** [Haze, low sun and size](lighting.md#outdoor-air) · [Wet ground](materials.md#wet-ground) · [Water with a bottom](materials.md#water-depth) · [Break a repeating texture](materials.md#tile-repeat) · [Rooms behind windows](materials.md#window-rooms) · [Tracks in snow](living-worlds.md#ground-tracks)

**Camera, web and live work:** [Solved camera](production.md#solved-camera) · [Focus in a mirror](lighting.md#mirror-focus) · [Match a web viewer](game-assets.md#web-viewer) · [The open Blender through MCP](production.md#live-blender)

**Avatar from drawings:** [Fit the skull](figure-workflows.md#avatar-build) · [Check the mouth in profile](figure-workflows.md#avatar-turn) · [Build a lock of hair](figure-workflows.md#avatar-hair) · [Stage a reaction](figure-workflows.md#avatar-acting)

**[Modeling and made objects](modeling.md):** [Choose a modeling tool by the failure it solves](modeling.md#chapter-tool-and-style-decisions) · [Form, topology, UVs and baking](modeling.md#chapter-modeling) · [Build and check a functional mesh](modeling.md#chapter-modeling-checks) · [Manufactured objects, miniatures and soft goods](modeling.md#chapter-made-objects) · [A quality brief you can test](modeling.md#chapter-quality-brief)

**[Architecture and Geometry Nodes](spaces.md):** [Central Switzerland around 1500](spaces.md#central-swiss-1500) · [Village craft](spaces.md#village-craft) · [Plan the shot before finishing the building](spaces.md#chapter-scene-and-architecture) · [Procedural environments that remain art-directable](spaces.md#chapter-environment-generators) · [Geometry Nodes: from one element to a system](spaces.md#chapter-geometry-nodes) · [Curves, instances and space that must stay empty](spaces.md#chapter-spacing-field-study) · [Build the walk before the skyline](spaces.md#chapter-city-and-nextgen)

**[Materials, UVs and optical surfaces](materials.md):** [Materials, light and camera](materials.md#chapter-materials-light) · [Texturing: from a seam to two usable maps](materials.md#chapter-texturing-workflow) · [Materials by optical behavior and physical scale](materials.md#chapter-surface-recipes) · [Relief, surface history, glass and transmitted light](materials.md#chapter-optical-surfaces) · [Worn surfaces, secondary motion and the final composite](materials.md#chapter-wear-and-finishing)

**Wood, floors and cloth:** [Wood species](materials.md#wood-species) · [Floor layouts](materials.md#floor-layouts) · [Felt and fleece](materials.md#felt-fleece) · [Wool knit](materials.md#wool-knit) · [Woven cloth](materials.md#woven-cloth) · [Texture generation](materials.md#material-textures) · [Game tex maps](materials.md#game-texture-maps) · [Normal/specular](materials.md#normal-and-specular-maps) · [Dirt/wear](materials.md#dirt-wear-game-masks) · [Parallax](materials.md#parallax-game-delivery) · [Examples](materials.md#game-texture-examples)

**[Animation, cloth and handoffs](motion.md):** [Animation: block a motion, close the loop, deliver the frames](motion.md#chapter-animation-workflow) · [Motion field study: what stays in contact?](motion.md#chapter-motion-field-study) · [Production transfers: contact, capture and reusable assets](motion.md#chapter-production-transfers) · [Anime follow-through: weight without the jelly tremor](motion.md#chapter-secondary-motion-direction) · [A cloth file that still works on another machine](motion.md#chapter-cloth-cache-handoff)

**[Anatomy, rigging and contact](figure-workflows.md):** [Functional anatomy: build the adult figure from the support up](figure-workflows.md#chapter-human-anatomy) · [Characters: build the person before the costume](figure-workflows.md#chapter-character-contact) · [Adult figure studies: stage contact, then add the effects](figure-workflows.md#chapter-adult-figure-staging) · [Figure studies: blocking, retargeting, condensation and light](figure-workflows.md#chapter-figure-source-map)

**[Character looks, expression and grooming](character-surfaces.md):** [Anime, cel shading and line work](character-surfaces.md#chapter-anime) · [Character materials: choose what follows the light](character-surfaces.md#chapter-character-shaders) · [Expressive heads: make the change of thought readable](character-surfaces.md#chapter-expressions) · [Hair and skin in motion: roots, shine and superficial veins](character-surfaces.md#chapter-hair-and-skin)

**[Morphs, surface motion and research tests](deformation.md):** [MakeHuman: move the ankle without repainting the foot](deformation.md#chapter-makehuman-morphs) · [Three changes of volume: what moves, and what stays put](deformation.md#chapter-volume-deformations) · [Turn a figure reference into a test](deformation.md#chapter-creator-techniques)

**[Lighting, compositing and render diagnostics](lighting.md):** [Choose light, renderer and proof together](lighting.md#chapter-render-choices) · [A light on a surface, a beam in air, or a reflection?](lighting.md#chapter-light-field-study) · [Two bench tests: relight a quay and keep glass in its frame](lighting.md#chapter-tram-light-lab)

**[Game assets and retro looks](game-assets.md):** [Design the game asset from the player camera backwards](game-assets.md#chapter-game-art) · [Retro graphics, reimaginings and machinery that belongs in its world](game-assets.md#chapter-retro-and-machines)

**[Production, cinema and effects](production.md):** [Motion, simulation, compositing and delivery](production.md#chapter-production) · [A shot that earns its cut](production.md#chapter-cinema-and-delivery) · [What it takes to aim at a Square Enix cinematic](production.md#chapter-cinematic-shot) · [Difficult effects: predict one event, then prove it happened](production.md#chapter-difficult-effects)

**[Living worlds and creatures](living-worlds.md):** [Living worlds: from a valley floor to an orbital dawn](living-worlds.md#chapter-living-worlds) · [Creatures and scale: design from the bearing surface outward](living-worlds.md#chapter-creatures-and-scale)

**[Reproducible labs and case studies](lab-notebook.md):** [First labs: reproducible Blender studies](lab-notebook.md#chapter-first-labs) · [Advanced labs: reproduce the evidence](lab-notebook.md#chapter-advanced-labs) · [Five ways to practise combining tools](lab-notebook.md#chapter-combined-exercises) · [Seven source lessons: when the image looks almost right](lab-notebook.md#chapter-surface-performance-decisions) · [What worked with very small models?](lab-notebook.md#chapter-model-checks)

**[Video, course and book studies](learning-notebook.md):** [Course notebook: from a blockout to a rendered shot](learning-notebook.md#chapter-course-notebook) · [Learn from a course without copying its project](learning-notebook.md#chapter-course-paths) · [Environment film studies: from a floor plan to a shot](learning-notebook.md#chapter-environment-film-studies) · [Video observations and production examples](learning-notebook.md#chapter-video-notes) · [Surface and motion: what to borrow from three creators](learning-notebook.md#chapter-surface-motion-sources) · [Modeling lessons from six supplied PDFs](learning-notebook.md#chapter-book-modeling) · [What was actually studied?](learning-notebook.md#chapter-study-coverage)

**[Creator notebook — part 1](library/creator-notes.md#creator-notes-01):** [@ArchonArch — source notes](library/creator-notes.md#chapter-creator-archonarch) · [@AscendStudio-p3l — source notes](library/creator-notes.md#chapter-creator-ascendstudio-p3l) · [@BlenderAcademyTutorials — source notes](library/creator-notes.md#chapter-creator-blenderacademytutorials) · [@blenderguru — source notes](library/creator-notes.md#chapter-creator-blenderguru) · [@BlenderMadeEasy — source notes](library/creator-notes.md#chapter-creator-blendermadeeasy)

**[Creator notebook — part 2](library/creator-notes.md#creator-notes-02):** [@BlenderSecrets — source notes](library/creator-notes.md#chapter-creator-blendersecrets) · [@BlenderTutorialBT — source notes](library/creator-notes.md#chapter-creator-blendertutorialbt) · [@BlenderVitals — source notes](library/creator-notes.md#chapter-creator-blendervitals) · [@BlendTweaks — source notes](library/creator-notes.md#chapter-creator-blendtweaks) · [@CG_Loop — source notes](library/creator-notes.md#chapter-creator-cg-loop)

**[Creator notebook — part 3](library/creator-notes.md#creator-notes-03):** [@cgboost — source notes](library/creator-notes.md#chapter-creator-cgboost) · [@CGI_Secrets — source notes](library/creator-notes.md#chapter-creator-cgi-secrets) · [@christopher3d475 — source notes](library/creator-notes.md#chapter-creator-christopher3d475) · [@CRNTDESIGNERS — source notes](library/creator-notes.md#chapter-creator-crntdesigners) · [@DemNikoArt — source notes](library/creator-notes.md#chapter-creator-demnikoart)

**[Creator notebook — part 4](library/creator-notes.md#creator-notes-04):** [@FreedomArts3D — source notes](library/creator-notes.md#chapter-creator-freedomarts3d) · [@mr.h — source notes](library/creator-notes.md#chapter-creator-mr-h) · [@snehaverma1991 — source notes](library/creator-notes.md#chapter-creator-snehaverma1991) · [@W3-productions — source notes](library/creator-notes.md#chapter-creator-w3-productions) · [@YNG3D — source notes](library/creator-notes.md#chapter-creator-yng3d)

## Research and examples

- [Lumen Quay: lighting, materials and architecture](lab-notebook.md#channel-workshop)
- [20-channel creator register](learning-notebook.md#channel-register)
- [Video study notes, part 1](library/video-studies.md#video-study-notes-01) · [part 2](library/video-studies.md#video-study-notes-02)
- [Source register](sources.md)

<a name="advanced-production-atlas"></a>

## Advanced production atlas

**By Noa3.** Start with the part of the shot that would fail if it were wrong. A horse with a sliding hoof does not need a better hair shader yet; a face that only reads in profile needs another facial pose before it needs pores. This atlas takes you to construction steps, a diagnostic and a correction. Most entries are sourced production recipes, **not** claims that a finished example was rendered. The original studies elsewhere in the workshop retain their own evidence and scope.

| If the brief asks for… | Start here | First thing to judge |
|---|---|---|
| Adult body proportions, landmarks, muscles and joints | [Functional anatomy](figure-workflows.md#chapter-human-anatomy) | Hold stature fixed, vary seated height or reach, and compare the same loaded pose. |
| A full abdomen, lactation-related shape change, or an egg-eating snake | [Deformation by cause](deformation.md#chapter-volume-deformations) | What stays anchored, what moves, what remains after the state/contents have moved on? |
| MakeHuman morph sliders versus skeletal weights | [MakeHuman morphs](deformation.md#chapter-makehuman-morphs) | Identify the sparse XYZ offsets and the target coefficients before touching any bone weights. |
| Scalp attachment, hair cards, skin or veins | [Hair and skin in motion](character-surfaces.md#chapter-hair-and-skin) | Track root and tip relative to a posed scalp; mute vessel relief separately from tint. |
| A figure reference with an unclear rig or shader | [Turn it into a test](deformation.md#chapter-creator-techniques) | Can the unlit, clay and posed views distinguish surface detail from actual displacement? |
| Anime soft tissue or garment secondary motion | [Weight without a jelly tremor](motion.md#chapter-secondary-motion-direction) | Support and broad follow-through, then a genuinely quiet hold; the previous anime test is not the preferred finish. |
| Expressive anime faces, stylized bodies or avatars | [Character construction and facial acting](character-surfaces.md#chapter-expressions) | Can one held drawing communicate the thought without an edit doing all the acting? |
| Koikatsu-family looks, DAZ looks, hyperreal skin, eyes, teeth or bone | [Character material recipes](character-surfaces.md#chapter-character-shaders) | Identify a specific reference material, head angle and light. A product name alone does not specify a shader. |
| Lens, movement, composition, cinematic coverage, audio, music beats, ads or reels | [Cinematography and delivery](production.md#chapter-cinema-and-delivery) | Does the change in the frame or sound direct attention to the feature the brief actually names? |
| Human-scale streets, architectural visualization or “next-gen” rendering | [City construction and advanced rendering decisions](spaces.md#chapter-city-and-nextgen) | Walk a continuous route at eye height; name the render target before promising performance or parity. |
| Landscapes, flora, grass, bonsai, planets, skies, sun or anomalies | [Living worlds and skies](living-worlds.md#chapter-living-worlds) | Scale, habitat and large forms before scattering detail; distinguish a visual invention from physical evidence. |
| Animals, insects, dogs, horses, birds, dragons, scales, eldritch creatures or micro/macro structure | [Creature construction and scale](living-worlds.md#chapter-creatures-and-scale) | Verify attachment, load-bearing anatomy and motion; state scale and imaging method when it matters. |
| Automotive, rail, PC parts, peripherals, product design, stands, dioramas, plush or Fumo | [Made objects and soft goods](modeling.md#chapter-made-objects) | Inspect an actual interface: wheel contact, port clearance, seated footprint, seam, socket or support. |
| Parallax, dirt masks, clear or frosted glass, translucency, paper or posters | [Relief and optical surfaces](materials.md#chapter-optical-surfaces) | Separate texture-space effects, actual geometry, transmitted light and self-emission. |
| PS1, PS2, remakes, vintage or sci-fi art, spacecraft or robot styles | [Retro and machines](game-assets.md#chapter-retro-and-machines) | Test a recognizable silhouette or hardware-specific artifact independently of the grade. |
| A Goldberg machine, fluid mixing, tearing cloth or a digital explosion | [Difficult effects](production.md#chapter-difficult-effects) | Disable the cause, inspect what changes, then reopen the cache at a late frame. |

### Build the character, not only its shader

**Anime head and body:** choose front, profile and low three-quarter drawings that agree about the character's jaw, brow, eye line and silhouette. Resolve apparent contradictions in a three-quarter clay turnaround. Keep the head mass, eye opening, painted iris, lids, eyebrows and hair clumps editable separately. Build loops that permit a closed eye, closed mouth and smiling cheek without pinching the corner; design side/rear hair volumes, not only the front fringe. Block torso, pelvis, joints and hands before outfit thickness. Test a speaking pose, blink-plus-smile, head turn and raised arm. For avatars, identify the receiving runtime and its supported expression controls, make a neutral calibration pose, then test linked eyelids and mouth shapes in combination in that runtime. A Blender-only success is not an avatar import test.

**Naturalistic human:** match a licensed/reference-consented person or invent a coherent adult body from proportion and bony landmarks; don't paste surface detail onto an unsupported mannequin. Compare silhouette, joint centers, width/depth and asymmetry in a level neutral camera. Use a subdivision cage/retopology that supports moving joints, then separate broad deformation from pore-scale shading. Match the face at rest and in a demanding smile, bulging cheek, blink and jaw opening. Check the wet eye/teeth against lips and lids before layering skin detail. Compare a broad daylight rig with a raking specular strip. A beautiful still is not evidence of lip seal, eyelid contact, skin motion or likeness throughout an expression.

### Combine disciplines deliberately

* **An anime character steps off a train:** lock foot/platform contact and eye-height scale in the unlit blockout. Stage the reaction shot in a held facial pose. Add secondary motion last; it should change the silhouette once, not keep vibrating as the expression holds. If the audience misses the eyes, simplify the background motion before adding stronger outlines.
* **A backlit product on a miniature stand:** establish the support and real dimensions. Test the label straight on and at delivery size; sweep a reflection strip across the housing. Toggle the practical light with the material unchanged. If transmission and emission are indistinguishable, run the optical control before grading or adding glare.
* **A creature fleeing a fictional cloud:** mark the gait, ground contacts and one scale cue first. Test the plume silhouette with the creature switched off, then check their foreground/background relationship with both on. Add sound as a separate timing layer. Don't claim a biological or physical reconstruction when the references support only visual plausibility.

### What evidence buys you

- **Original footage or official preview:** names, framing, poses or timing at stated samples. Does not reveal node graphs, exact rigging or the creator's private process.
- **Documentation, artist notes or research:** supports a technique in its stated system/version, not a faithful replica or a measured speedup on your machine.
- **Blender diagnostics:** [smile, squint and one-sided blink](../scripts/probe_expression.py) measures evaluated lid edges; [the two-palette face mask](../scripts/probe_palette.py) checks whether the chosen key direction follows a turning head. [Backlight versus emission](../scripts/probe_backlight.py) and [subsurface thickness](../scripts/probe_skin.py) measure scene-linear pixels. They test specific failures, not a finished character. Version-specific constraints and external alternatives are labeled in their chapters.
- **Your shot:** agree on its evidence beforehand. A turnaround, clay control, moving highlight, sound sync, cold cache seek or target-device capture proves a different property. Aesthetic approval still belongs to the viewer.

To find an individual topic offline, run `python3 scripts/workshop.py subject` from the skill directory. Add `Fumo`, `PS2`, `Koikatsu`, `Städte` or another displayed term for the chapter and its acceptance check. The older `step` and `card` commands remain available. With no shell, use the chapter links above.
