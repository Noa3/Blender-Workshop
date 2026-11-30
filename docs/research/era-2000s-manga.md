# Early-2000s digital anime and manga ink rendering

Provenance: `source:` cites a named reference; `reproduced:` ran in this Blender 5.3.0 / Cycles CPU environment with the command shown; `assessed:` judges an actual render at delivery size; `untested:` was not exercised. Commands assume a working copy with these scripts under `evidence/`; the archived scripts and outputs are in [docs/evidence/era-2000s-manga/](../evidence/era-2000s-manga/). Citations use the workshop ledger ([all sources](../evidence/citation-ledger.json)).

<a name="anime-2000s-digital"></a>

## Early-2000s digital anime: keep drawing and photography separate

**Action:** Pick two shots from one production. Keep the [90s card](../../skills/blender-workshop/references/quick/anime-90s.md) checks for pose, silhouette, gaze and clear values. Instead of baking the finished look into one shader, keep the drawing/ink, character fills, painted background and shot effects independently adjustable. Keep the [pose holds](../../skills/blender-workshop/references/motion.md#anime-90s-motion) independent of the camera curve. Make a clean base composite before adding shot lighting or camera effects.

**Pass:** Compare matching frame numbers at delivery size in the base and final composite. The face reads with the effects muted. Play the hold, turn and settle at speed; the eye stays clear, the plate edges stay covered through the move and the effect can be removed without repainting the character.

**If it fails:** Solo the layers. Fix the silhouette or shadow shape before grading. If only the final composite loses the line, inspect alpha and disable glow before increasing thickness. If a line crawls on a held drawing, test first with the camera fixed, then with only the camera moving.

### What transferred from cels—and what moved into software

- **source:** Studio Ghibli first used digital paint on *Princess Mononoke* (1997); the studio diary records a 35 mm test of digital cuts and a smoke-color retake. *My Neighbors the Yamadas* (1999) was Ghibli’s first full-digital feature in its own history: animation drawings and backgrounds could still be made by hand, then finished and photographed digitally. Read the 90s card’s *Mononoke* example as a hybrid production, not a pure-cel control. This is Ghibli’s timeline, not an industry cutoff.[45][54]
- **source:** Michiyo Yasuda chose character colors on cels in the 1997 period and on a monitor for *Spirited Away* (2001). Ghibli Museum describes a limited physical cel-paint palette; Miyazaki still set color against the actual background in the digital production. The change was the paint and revision medium, not permission to replace shot color design with a uniform grade.[46][24][55]

| Decision | Source: concrete production delta | Action in Blender | Pass at delivery size |
|---|---|---|---|
| Line treatment and stability | On *Blood: The Last Vampire* (2000), paper penciling preceded computer inking and coloring. In the later *Blood+* OP 3 example, the photography team deliberately retained rough lines and layered pencil marks onto flat fills; digital did not mean uniformly smooth lines.[53][51] | Keep the ink separate from fill and FX. Choose line weight and color in the actual camera; keep any authored roughness registered to the drawing rather than adding per-frame noise. | Compare consecutive frames in a true hold and through a turn. No unintended pulsing on lids, no matte fringe, and no global linewidth increase to recover a single lost stroke. |
| Palette | Cel paint swatches became screen-selected colors at Ghibli; character colors were still judged against the background.[46][24][55] | Build named local, shadow and highlight swatches for the cut. Set color management first. Check the cool or warm alternate against the plate, not in an isolated material preview. | Keep the face separate from the background in color and grayscale; named swatches agree across matching shots unless an authored cue changes them. |
| Shadow shapes | The *Spirited Away* production notes describe separately revising a painted background shadow in digital, and combining a building’s shade and animated light reflections on water. Those are shot-specific cast-shadow/lighting examples, not evidence that hard facial shadows disappeared.[56][59] | Keep the readable, designed cheek shadow from the 90s recipe. Add a separate cast-shadow or soft light mask only where the shot calls for it; avoid replacing the face band with a global gradient. | With the extra mask off, pose and cheek plane still read. With it on, the shadow boundary or reflection follows its named occluder/surface and does not erase the gaze. |
| Effects layers and glow | For *Spirited Away*’s water, the production account separates a painted plate, CG waves, lighting and reflections. Oshii describes optical blur and exposure tricks on the older *Patlabor* films; software did not invent optical effects.[56][59][57] | Composite the plates with explicit alpha. Feed only a named emissive/effect pass to Glare → Fog Glow, then add the glow contribution, not a second copy of the source. Keep the facial ink outside that feed.[50] | Toggle the effect. Only the intended source and nearby halo change; paper whites and unlit face contours away from it stay put. Check cuts on both sides for abruptly changed exposure. |
| Camera / photography | Katsurayama contrasts moving cels, backgrounds and the overhead camera on an animation stand with software transforms on separate foreground/background layers. Pan/slide and the director’s timing instructions existed before digital; iteration and where the moves were built changed.[52] | Animate registered plate transforms for a flat pan, or separate 3D depth cards for parallax. Pad the art to the start/end framing extremes. Keep drawing exposures and camera interpolation separate. | Review start, end and fastest move at speed. Near/far drift reads as intended, no transparent plate edge enters frame and the camera does not accidentally step with held drawings. |

**untested:** Do not infer thinner or steadier lines, brighter or cooler palettes, softer facial shadows, universal glow, or faster/more frequent camera moves for the decade. The cases above do not measure prevalence or an adoption date across studios. The Blender checks in this section are workshop transfers, not a reproduced period-shot match.

<a name="manga-ink"></a>

## Manga ink: choose one middle tone and preserve the line

**Action:** Lock the page pixels first. Render clean form with transparent film and black Freestyle on its own pass. Alpha Over the form onto opaque white paper, then Alpha Over the ink and connect the result to the compositor’s Group Output. Start the outer contour near 1.65 px on a 480 px page (**reproduced:** archived fixture setting; rescale with page size); reserve fine eye/lash shapes for fills instead of tracing each edge. Choose one middle-tone treatment per comparison. Blender 5.3 documents the Freestyle pass, Alpha Over and Group Output.[58][48][49]

The 5.3 compositor also offers Math nodes; use shader math here to derive the screen directly from Window coordinates.[47]

**Pass:** Compare the no-ink control to the final image at 100% of the output size. Keep clean paper, readable spot blacks and a distinct middle tone. Look for separated dots in broad patches and readable irises and jaw edges. A few clipped dots at a mask boundary are normal; a broad beat pattern, wobbly line or merged dot/ink strip is not.

**If it fails:** First mute ink and tone separately. Fix the base mask or stroke selection before changing pitch. If a screen crawls or beats, enlarge pitch, use a single screen grid per area, and rerender at the actual delivery size rather than resizing a finished dot raster.

### Build three controls from the same form

**reproduced:** the settings in this section are the archived Blender 5.3.0 fixture's own values.

Use the world-space shading normal against a fixed direction; clamp `bias + gain × max(N·L, 0)` to 0–1 and send the mapped value to Emission. This isolates the tone generator from light sampling; it is not a scene-lit cast-shadow shader. Set Standard view, neutral exposure and no dithering. The 480 px square fixture uses a 9 px pitch, 22° grid rotation and a roughly 0.75 px soft transition on the ink-dot edge before sampling. Drive the grid with Window XY, scaled by `480 / 9`; rebuild it for a new raster rather than scaling the PNG. Keep the same camera, lighting-direction vector and renderer settings for all three treatments.

| Variant | Action | Pass |
|---|---|---|
| Three-step B&W | At tone ≤0.21 use black, at tone >0.67 use paper, and in between use 0.34 scene-linear gray. | Three plateau values dominate; intermediate pixels are confined to antialiasing. |
| Halftone | Rotate the screen coordinates, take the fractional XY distance from the cell center, and derive the dot radius as `sqrt((0.68 − 0.72 × tone) / π)` where used. Fade dot opacity to zero in the brightest values; preserve spot black below the dark cut. | Dots change in size across the form, fade to paper at the highlight, and do not spill outside the silhouette. |
| Fixed screentone | Make an original 128×128 Non-Color dot tile with radius 0.33 cell and the same soft edge. Repeat it with linear interpolation at the same screen pitch. Use it only between the two thresholds; keep spot black and paper elsewhere. | Dot size stays constant while the masked shape changes. A cut dot at a boundary does not act like a second contour. |

### Typical mistakes

| Symptom | First correction | Recheck |
|---|---|---|
| Banding or faceted tone | First distinguish the three intended steps from extra narrow stripes or mesh facets. Smooth the relevant form normals or replace an accidental threshold shape with an authored mask. Add a controlled transition only where intended. | Compare no-ink form at the same framing; broad tonal shapes survive without extra contour-like steps. |
| Moiré, jagged partial dots or texture competing with the eye | Use one screen grid at the target size; enlarge pitch, soften dot edges, and keep dense tone off small eye and brow details. If you need smaller derivatives, regenerate the screen for each raster. | Inspect at 1:1, not just fit-to-window; for motion also inspect moving edges at playback speed. |
| Blown highlights | Disable FX and view the untoned masks. Reserve white for planned paper breaks; move the white threshold up or reduce the local tone gain if a whole light plane goes blank. | Light patch retains its intended boundary against the background, and glints do not merge into eyelids or eyeglass edges. |

**reproduced:** Run from the evidence package’s parent directory, with a rebuilt Courier blend from [courier.md](../../examples/production/courier.md) at `../courier/Courier.blend` (or pass its absolute path). No external dot asset is required.

```sh
blender -b -t 4 --factory-startup --disable-autoexec --python-exit-code 1 --python evidence/render_manga.py -- --courier ../courier/Courier.blend --out evidence
python3 evidence/measure_ink.py
```

Blender 5.3.0 / Cycles CPU / 32 fixed samples / 480×480. The fixture uses an original ceramic ring and the supplied Courier head mesh, reframed with selected normals smoothed and duplicate face strokes/hair crest meshes hidden only in memory. The Freestyle pass bypass control darkened at least 16 code values in 3,287 ring pixels and 4,740 Courier pixels when restored. Whole-page mean sRGB darkness (not physical ink use), poster / halftone / fixed: ring **13.17% / 12.19% / 11.60%**; Courier **19.71% / 18.19% / 17.16%**. See `evidence/ink-coverage.json` for the near-black counts as percentages, size and grayscale checks. Courier triggered triangle-correction warnings but all stills rendered; the source mesh was not repaired or saved.

**assessed:** Inspected the six original PNGs at 480 px. On the ring, the posterized stripes read as deliberate value steps; the halftone fades on the lit curves, while the fixed grid cuts abruptly to paper. The clipped fixed dots make small teeth at the hard mask. On the Courier, the poster’s nose highlight and eye whites stay separate from the dark outlines; the cap’s angular white patch and the fringe’s small facets are still visible, not evidence of exposure clipping. The halftone cheek and neck fade more gently than the fixed variant. Both dotted versions crowd the brow/fringe and cut partial dots along the jaw and paper boundaries; the gaze and overall silhouette still read. No broad beating bands were visible at native size in these stills. This is not a no-aliasing guarantee.

**untested:** Moving screen/line crawl, export rescaling, print DPI and CMYK, and output in other Blender engines or versions. The screen is page-locked, not stuck to moving geometry.

### Quick card: `anime-2000s-digital`

**Action:** Keep ink, fill, background and shot effects editable. Set the character swatches against the plate. Glow only the effect source; move the camera independently of held drawings.

**Pass:** At delivery size, compare the base and comp through a hold and a turn. Gaze, cheek shadow and silhouette read in both; the plate stays covered and the effect has an independent toggle.

**If it fails:** Mute shot effects, inspect alpha and sampling, then correct the local line or palette. See [early-2000s digital anime](../../skills/blender-workshop/references/motion.md#anime-2000s-digital).

### Quick card: `manga-ink`

**Action:** Set page pixels, build black/mid/paper, and lay a separate Freestyle pass over the form. Compare gray, variable-dot and fixed-dot middle tones at one pitch.

**Pass:** At 100%, paper stays clean, broad dots stay separate, and silhouette and gaze read with the screen on.

**If it fails:** Bypass the ink and tone separately. Repair the mask first; enlarge pitch or keep eye detail unscreened. See [manga ink](../../skills/blender-workshop/references/production.md#manga-ink).

## Sources

[45] スタジオジブリの歴史 - スタジオジブリ｜STUDIO GHIBLI <https://www.ghibli.jp/history> (accessed 2026-11-30)
[46] 出版部だより <https://www.ghibli.jp/shuppan/old/diary/d_list_10.html> (accessed 2026-11-30)
[47] Math Node - Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/compositing/types/utilities/math.html> (accessed 2026-11-30)
[48] Alpha Over Node - Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/compositing/types/color/mix/alpha_over.html> (accessed 2026-11-30)
[24] Hayao Miyazaki interview <https://www.rogerebert.com/interviews/hayao-miyazaki-interview> (accessed 2026-11-30)
[49] Group Output - Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/compositing/types/output/group_output.html> (accessed 2026-11-30)
[50] Glare Node - Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/compositing/types/filter/glare.html> (accessed 2026-11-30)
[51] Production I.G [WORK LIST[Details]] <https://www.productionig.com/contents/works_sp/20_/s08_/000565.html> (accessed 2026-11-30)
[52] Director of Photography × Assistant Director of Photography (Part 1) <https://www.gundam-the-origin.net/en/special/interview21.html> (accessed 2026-11-30)
[53] Interview: Production I.G. <https://www.animenewsnetwork.com/feature/2000-08-01> (accessed 2026-11-30)
[54] Princess Mononoke production diary: February 1997 <https://www.ghibli.jp/diary_m/972.html> (accessed 2026-11-30)
[55] 三鷹の森ジブリ美術館企画展示『映画を塗る仕事』展 - 三鷹の森ジブリ美術館 <https://www.ghibli-museum.jp/exhibition/012928> (accessed 2026-11-30)
[56] Full text of "The Art Of Spirited Away" <https://archive.org/stream/the-art-of-spirited-away/The%20Art%20of%20Spirited%20Away_djvu.txt> (accessed 2026-11-30)
[57] Production I.G [WORK LIST[Details]] <https://www.productionig.com/contents/works_sp/64_/s08_/001051.html> (accessed 2026-11-30)
[58] Freestyle - Blender 5.3 Manual <https://docs.blender.org/manual/en/5.3/render/freestyle/view_layer/freestyle.html> (accessed 2026-11-30)
[59] The Art of Spirited Away (VIZ edition) <https://www.viz.com/manga-books/art-book/art-of-spirited-away/product/4743/hardcover> (accessed 2026-11-30)
