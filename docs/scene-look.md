# Outdoor scenes and streets

Version 3.8 adds six topics. They came out of [twenty picture cards on realistic 3D games](https://x.com/cryptowluha/status/2138267182588911958) by @cryptowluha: each names an effect, three steps, a prompt for an AI and a common mistake. The cards are advice without measurements, and their before/after pictures change more than the one thing they name. So the ideas were rebuilt and measured here; no text, prompt or picture was taken over. Run the `workshop.py` commands from `skills/blender-workshop`.

## Where to start

- **A landscape looks small or flat.** `python3 scripts/workshop.py section outdoor-air`: haze in a box, the length of shadows, the speed of giants.
- **A street after rain.** `wet-ground`, then `window-rooms` for the facades.
- **A beach or a lake.** `water-depth` writes the depth to the vertices, for the color and for foam.
- **The same stone everywhere.** `tile-repeat`, after `texture-real-size`.
- **Someone walks through snow.** `ground-tracks`.

## What was measured

Every scene is built by the script, so the right answer is known. It extracts and runs the code printed in the sections and passed on Blender 4.5.18 LTS, 5.2.6 LTS and 5.3.1. The second script breaks that code in 40 places; each fault is noticed. Run them from the root of the repository; `--eevee` needs a graphics card, without it only Cycles runs.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/look_checks.py -- --eevee
python3 docs/evidence/look_faults.py
```

| Question | Observation | Limit |
|---|---|---|
| Can fog go into the World? | No. A lit ground fell from 0.33 to 0.0 in Cycles and EEVEE; in a box it stayed at 0.32 to 0.33. The manual says so for sun and sky. | One plane, a sun of 40° and a dim sky. |
| Does `half` mean half the contrast? | 0.50 after 800 m, 0.25 after 1,600 m. 60 m higher 0.78 and 0.60, as calculated. | A bright card in black surroundings. |
| Does the ground stay as bright in the box? | Not under a low sun. It kept 0.96 of its light at 40° and 0.86 at 10°; with `half=200` 0.82 and 0.55. | Black sky. Cycles in 4.5 needs *Step Rate* 0.2 for the same numbers; with 1 it shows 0.85 and 0.58 for `half=200`. |
| Why was EEVEE in 4.5 different? | *Custom Range* is on there and ends at 100 m: contrast stayed at 0.91 at every distance. The code turns it off. | Factory settings of 4.5.18. |
| How long is a shadow? | 5.67, 3.73 and 1.00 times the height at 10°, 15° and 45°. | Flat ground. |
| Does a puddle stay flat? | Yes, although the ground has a normal map. On a slope of 10% its edge wandered by 0.20 m. | Half of a flat ground was under water at level 0; 1 cm more or less gave all or nothing. |
| Are streaks an extra effect? | No. The reflection of a square lamp was 1.0, 2.8 and 3.1 times as tall as wide at roughness 0.02, 0.2 and 0.35. | One lamp, 20 m away and 3 m high, seen from 1.7 m. |
| How much light do 2 m of water leave? | 41% red, 82% green, 90% blue: the way counts twice, down and up. | Sun and camera overhead, surface without refraction. |
| Turn or shift a repeating texture? | Similarity one repeat further: 1.00 plain, 0.13 turned, 0.25 shifted. The jump at tile edges grew to 2.7 times the usual step when turned and stayed at 0.9 when shifted. A picture twice as big still repeats with 1.00. | One stain picture. |
| Do bricks stay whole? | With `grid` no joint moved, without it 10% of the pixels changed. | A drawn joint pattern. |
| Do the rooms match real ones? | 99% of the pixels within 0.0014 of built rooms, from three places, also turned and scaled. | Position in the room, not its light. |
| How deep is a track? | 8.1 cm for a block 8 cm deep; with a rim of 2.8 cm 5.4 cm. A block dragged out sideways left 709 instead of 552 cm². | A box as sole, no real foot. |

A first draft of `window-rooms` passed the comparison with built rooms and still looked like colored cards, because all surfaces were equally bright. Only the rendered picture showed it; brightness is part of the check now.

An independent review then pasted the code into scenes unlike these and found it going wrong without a word: a roughness texture was dropped, a second box doubled the haze, water behind an *Ocean* modifier got no depth, and images inside node groups were skipped. The code now keeps the texture and stops with a message in the other cases. It changes only the active material slot.

## The twenty cards

| Card | Verdict |
|---|---|
| 1 Wet the ground | New: `wet-ground`. |
| 2 Fill the ground | Already here: scattering in `chapter-geometry-nodes` and the meadow in `chapter-living-worlds`. |
| 3 Give water a bottom | New: `water-depth`. |
| 4 Life in the eyes | Already here: `human-eyes`, `avatar-eye`, `face-eye-hair`. |
| 5 Fade the distance | New: `outdoor-air`. |
| 6 Lower the sun | In `outdoor-air`. |
| 7 Let the light through | Already here: thin sheets in `chapter-optical-surfaces`, ears in `skin-plastic`. |
| 8 Nothing is clean | Already here: `dirt-wear-game-masks`. |
| 9 Give metal a sky | Already here: `metal-plastic`. |
| 10 Let it glow | Already here in one point, in `chapter-optical-surfaces`: glare does not light the neighborhood. Not extended. |
| 11 Show how big it is | In `outdoor-air`. |
| 12 Mix warm and cold | Left out: a matter of taste without a check of its own. |
| 13 Show the sunbeams | Already here, but not found; the entry `light-shafts` opens it now. |
| 14 Darken the corners | Left out: Cycles shades contacts by itself, in EEVEE and in engines it is a setting. |
| 15 Blur the background | Left out: the camera's *Depth of Field*; `mirror-focus` has the difficult case. |
| 16 Leave footprints | New: `ground-tracks`. |
| 17 Break the repeat | New: `tile-repeat`. Its first step, turning every tile, is only right where the edge is a joint. |
| 18 Rooms behind the glass | New: `window-rooms`. |
| 19 Blur the speed | Left out: an engine setting; not measured cleanly here. |
| 20 Round every edge | Already here in `chapter-modeling`. The rule "2 to 3% of the length" was not taken over: it rounds a 10 m wall by 20 to 30 cm. Radius belongs to material and camera distance. |

## Not run

No game engine, no baked wet ground in an engine, no finished scene with all six together, no real foot in the snow. The advice for engines is written from the formulas above.
