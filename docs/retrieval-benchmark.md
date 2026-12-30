# Retrieval benchmark and migration

## What was measured

The baseline is the released public skill at `f37fd49b62a58ae2f4eff4807e38cf30fffe0eff` (1.1.0), not the similarly named private installation. The candidate is the 2.0.0 folder in this checkout. The six paths use identical prompts between versions; the outline check is a follow-up in the anime/Godot task, not a new task.

`tools/benchmark_retrieval.py` stages both snapshots in separate empty Hermes homes. It calls the **installed Hermes `skill_view` implementation** and counts its complete serialized result, including `linked_files`, paths, readiness fields and other metadata. For shell hops it executes the real CLI and counts stdout, excluding the terminal wrapper. Routing choices are a **deterministic replay**, not a live model conversation. Counts use `tiktoken==0.12.0`, `o200k_base`, not the live provider's tokenizer. Prompt text is stored in the report but excluded from loaded-text totals. Absolute staging paths can change the count by a few tokens.

No model/provider context, cumulative billed inputs or cache hits were sampled. Provider cache: **not measured**, not zero. The follow-up reuses text already loaded by the task without counting it again; that is task reuse, not a provider cache hit. This comparison measures the documented old full-volume path. A model with a known line range and a range-read tool could use fewer tokens than this baseline.

## Results

See the [machine-readable replay](evidence/retrieval.json) for every command, `skill_view` file, raw count and prompt. The `SKILL.md` body fell from **1,238 to 667** tokens. The actual first `skill_view` reply, including metadata, fell from **1,943 to 1,241** tokens (**−36.1%**). The package contains 50 files; 40 appear in the measured first reply, versus 48 on the baseline. The `linked_files` JSON alone accounts for 372 → 299 tokens.

| Replay | Extra loaded tokens, before → after | Total loaded, before → after | Calls, before → after | Saved |
|---|---:|---:|---:|---:|
| Mirror | 7,960 → 240 | 9,903 → 1,481 | 3 → 2 | 85.0% |
| Graphic face shadow | 9,861 → 245 | 11,804 → 1,486 | 3 → 2 | 87.4% |
| 90s anime + Godot | 12,806 → 993 | 14,749 → 2,234 | 5 → 4 | 84.9% |
| Face line follow-up, increment | 0 → 241 | 0 → 241 | 0 → 1 | Additional diagnosis |
| Mirror, Markdown only | 9,699 → 597 | 11,642 → 1,838 | 3 → 3 | 84.2% |
| Face shadow, Markdown only | 11,676 → 595 | 13,619 → 1,836 | 3 → 3 | 86.5% |

The combined task including its follow-up loads 14,749 → 2,475 tokens (83.2% less). The after path adds a specific camera-and-pose comparison for the follow-up rather than treating zero additional retrieval as proof of adequate guidance.

### 2.1 re-run (2026-11-30)

Version 2.1 adds five research dossiers, three style facets (`anime-2000s`, `arcsys`, `manga-ink`) and six catalog entries, on top of the delivery-profile entry added earlier in the same cycle; the catalog went from 25 to 32 entries. The replay was re-run today with the same tool and tokenizer; raw payloads are in [evidence/retrieval-2.1.json](evidence/retrieval-2.1.json). Each side replays its own era's routing strategy: the full-volume reading path against the shipped 2.0 tree, the scoped path against the 2.1 tree.

| Replay | Total loaded, full-volume → scoped | Calls, before → after | Saved |
|---|---:|---:|---:|
| Mirror | 9,564 → 1,478 | 3 → 2 | 84.5% |
| Graphic face shadow | 12,251 → 1,483 | 3 → 2 | 87.9% |
| 90s anime + Godot incl. follow-up | 15,763 → 2,472 | 5 → 5 | 84.3% |
| Mirror, Markdown only | 11,303 → 1,835 | 3 → 3 | 83.8% |
| Face shadow, Markdown only | 12,541 → 1,833 | 3 → 3 | 85.4% |

Measured against the 2.0 report itself, the entry reply is flat: 1,241 → 1,238 tokens (body 667 → 663; the `linked_files` JSON is 299 tokens on both sides), and the scoped totals differ by at most five tokens across all cases — added research costs nothing until `find` or `section` actually fetches it. New deep paths stay inside the soft budget when needed: `find --style arcsys 'guilty gear 2d in 3d normals'` 382 tokens, `find 'die haut wirkt wie wachs'` 396 tokens, `find --target unity 'material pink in engine'` 309 tokens, `find 'shadow tint'` 227 tokens, `style screentone` 111 tokens. The four legacy output hashes in `tests/test_profiles.py` still pin the old CLI shapes byte for byte.

### 2.3 re-run (2026-11-30)

2.3 adds the `caps` and `spec` subcommands, the `version-compat` section and a corrected `critic-loop`; `SKILL.md` gained one clause pointing to `caps` before Blender scripts run. Raw replay: [evidence/retrieval-2.3.json](evidence/retrieval-2.3.json), same tool, tokenizer and full-volume baseline as above.

| Replay | Total loaded, full-volume → 2.3 | Calls | Saved |
|---|---:|---:|---:|
| Entry (`skill_view` result) | 1,238 → 1,257 | 1 → 1 | +1.5% (the `caps` clause) |
| Mirror | 9,562 → 1,497 | 3 → 2 | 84.3% |
| Graphic face shadow | 12,249 → 1,502 | 3 → 2 | 87.7% |
| 90s anime + Godot incl. follow-up | 15,761 → 2,491 | 5 → 5 | 84.2% |
| Mirror, Markdown only | 11,301 → 1,854 | 3 → 3 | 83.6% |
| Face shadow, Markdown only | 12,539 → 1,852 | 3 → 3 | 85.2% |

New paths, measured stdout: `caps` 226 tokens, `spec` on a two-part spec 176, `find -- enum BLENDER_EEVEE_NEXT not found` → `version-compat` 657, `find 'die grösse ist nur geraten'` → `build-spec` 506, `find 'skript fertig aber unbewiesen'` → `critic-loop` 449. The bundle stays at 50 files because both tools are subcommands of `workshop.py`.

### Decisive information

| Case | Baseline decision path and missing information | Candidate acceptance |
|---|---|---|
| Mirror seam | `card model` suggests widening a cutter for a visible gap. Only the full modeling volume contains the topology test. | `find` returns evaluated geometry or a disposable applied copy, boundary selection and linked selection crossing the seam. Explicitly rejects coincident open halves with zero gap. The native [control](evidence/mirror-5.3.json) distinguishes 1 island / 0 boundaries from 2 / 8. |
| Graphic face shadow | Literal brief does not match the legacy all-keyword subject index; after choosing `Koikatsu`, the full character volume explains a head-local threshold and previous chart proof. The generic anime route does not make that diagnosis. | `find` reaches the head-local mask from the German and English brief/symptom. The answer specifies an independent head/light sweep, eyes and hair, and the optional exact controls ID. |
| 90s anime character for Godot | Two generic cards and two full volumes cover useful modeling/shader ideas and glTF. There is no one-camera repeatable cross-domain case in that payload. | `anime-90s` → `godot-export` + `anime-90s-motion`: authored pose, fixed vs dynamic material transfer, active game camera, and matched-frame close/far checks. |
| Face line disappears while zooming | Reuses the previous two volumes; final-size ink and LOD are mentioned, but no isolated same-far-camera comparison separates lost stroke geometry from mip filtering. No additional read in this baseline replay; no claim of equal results. | Fetches `outline-distance` once, without reopening the style or GLB material guide. Test thin vs wider mark at the same far pose; isolate visibility/mesh LOD, alpha or texture mips. |
| Mirror and face without a shell | Old Markdown navigation leads to complete volumes. The recipes exist but are expensive to obtain with `skill_view`. | Open `references/production-atlas.md`, then one short card. The no-shell pages are the same action/check text supplied by the CLI. |

## Repeat it

From this checkout, set `HERMES_PY` to the installed Hermes virtualenv's Python and `HERMES_SOURCE` to its Python workspace (the folder containing `tools/skills_tool.py`). Use a new working directory and an isolated Python with `tiktoken==0.12.0`:

```sh
WORK=$(mktemp -d)
mkdir "$WORK/baseline"
git archive f37fd49b62a58ae2f4eff4807e38cf30fffe0eff | tar -x -C "$WORK/baseline"
uv venv "$WORK/bench"
uv pip install --python "$WORK/bench/bin/python" tiktoken==0.12.0
"$WORK/bench/bin/python" -B tools/benchmark_retrieval.py \
  --before "$WORK/baseline" --after "$PWD" --hermes-python "$HERMES_PY" \
  --hermes-source "$HERMES_SOURCE" --output "$WORK/replay"
PYTHONPATH="$HERMES_SOURCE" "$HERMES_PY" -B tools/verify_skill_install.py \
  skills/blender-workshop "$WORK/install-check"
python3 -B -m unittest discover -s tests -v
```

The install check replaces only GitHub tree/blob transport with bytes from the worktree. The installed Hermes code assembles, quarantines, scans and installs the bundle in a fresh home, then reads it back; the resulting ZIP is checked against those bytes. The link-only starter is separately exercised. This is **local snapshot verification**, not a GitHub/Skills Hub update or a new remote install.

## Compatibility and maintenance

- An exact-output differential replay covered 147 invocations: route and subject lists, all 10 `step` routes, each route's text/JSON for three modes, 74 subject IDs and the stock `check` template. All matched the old CLI. The previous 74 explicit `chapter-…` anchors remain addressable. All old lab script paths are intact.
- Eight older document paths were consolidated to stay within the installed Hermes scanner's 50-file threshold. Their content and chapter IDs remain: `creator-notes-01.md`…`04.md` → [creator notebook](../skills/blender-workshop/references/library/creator-notes.md) with `#creator-notes-0N`; `video-study-notes-01.md`/`02.md` → [video studies](../skills/blender-workshop/references/library/video-studies.md) with `#video-study-notes-0N`; `channel-register.md` → [creator register](../skills/blender-workshop/references/learning-notebook.md#channel-register); `channel-workshop.md` → [Lumen Quay](../skills/blender-workshop/references/lab-notebook.md#channel-workshop). Bookmarks to old *file URLs* need the new path or the pinned 1.1.0 snapshot; internal links were migrated. The original advanced atlas moved under [the workshop index](../skills/blender-workshop/references/workshop-index.md#advanced-production-atlas) so its old entry becomes a small no-shell picker.
- Add an authored ID to `references/quick/catalog.json` and keep the action and its acceptance together. An existing chapter can host a short block with `<a name="stable-id"></a>` immediately above a heading; use `"anchor": "stable-id"` in the index. Give a symptom its own alias only if it points to that diagnosis. Keep new source reading and evidence outside the main entry. Do not change explicit IDs when polishing prose; when renaming a generated legacy subheading ID that is used externally, pin the old ID as an explicit anchor.
- Read the `find` output first; run a real check separately. Pass relevant facets along to `section`. Use `--seen` for shared guidance, including aliases of older subjects. Long chapter indexes page whole IDs without repeating the lead; `section --budget 300 video-study-notes-01` preserves all 122 continuations across its printed cursors. A link-only install returns the available checks and does not recommend an uninstalled continuation. Run both install paths and the link/anchor tests after packaging changes. Do not weaken the file limit or put the full inventory back in `SKILL.md`.

## 2.4.0 — avatar entries

`docs/evidence/retrieval-2.4.0.json` compares the 1.1.0 legacy route to the local 2.4.0 scoped route. Full entry 1938 → 1254 tokens; face task including entry 11799 → 1499. Separate CLI stdout only (`o200k_base`): `find -- 'Avatar erstellen'` 393 tokens; `find -- 'Mund verschwindet im Profil'` 312. Neither query requires the whole figure chapter.

## 2.5.0 — material entries

The 2.5.0 pass added no files (the bundle remains at 50) and added six catalog entries with section anchors in `references/materials.md`. The full replay is `docs/evidence/retrieval-2.5.0.json`; entry body is 684 tokens and the full `skill_view` entry 1,257 tokens (path-dependent by a few tokens; prior file 1,254). Measured CLI stdout (`o200k_base`): `find -- 'Welche Holzarten gibt es?'` 681 tokens, `'Holz Boden Dielen'` 632, `'Filz Material'` 489, `'Wolltextur Pullover stricken'` 456, `'Stoffarten Leinen und Denim'` 460, `'Prozedurale Textur in Blender generieren'` 577. `section wood-species` is 711 tokens and `section felt-fleece` 496. Those counts are deterministic stdout, not model billing or cache data.

## 2.7.0 — avatar diagnostics

`tests/test_avatar_workflow.py` contains 22 focused German and English queries plus five cases contrasting broad briefs with specific symptoms. Replay the focused queries with `find --profile production --target godot -- QUERY`. On `8473a44` (2.6.0), 20 had no focused answer and two went to existing sections. On 2.7.0 all 22 select the requested topic and include action, pass condition and recovery. This is a regression set chosen for known gaps, **not** a random sample or a cross-model result. See [the review exercise](avatar-review.md) for comparing actual deliveries.

## 2.6.0 — game texture map entries

Five catalog entries point to new anchors in `references/materials.md`; no skill files were added (still 50 files / 50 catalog entries). Full replay: `docs/evidence/retrieval-2.6.0.json` (entry 684 body / 1,255 full tokens, path-dependent by a few tokens). Deterministic CLI stdout (`o200k_base`): `find -- 'Welche Textur Maps nutzt ein Spiel?'` 751, `'PBR Maps und Channel Packing'` 751, `'Normal Map backen'` 696, `'Specular Map aus Roughness'` 696, `'Dirt Map erzeugen'` 703, `'Kantenabnutzung an bemaltem Metall'` 703, `'Parallax Shader im Spiel'` 616, `'Beispiel PBR Textur'` 577. `section` outputs are 611–785 tokens. Not model billing or cache data.

## 3.3.0 — bodies, twist helpers and blinking

Measured with `python3 tools/replay_lookup.py --base 87a1b6a` (3.2.0). All 1,810 phrases of 3.2 open the same topic as before.

| Questions | 3.2.0 | 3.3.0 |
|---|---|---|
| 29 typed by the author before the topics existed: accepted topic first / among three | 12 / 14 | 27 / 28 |
| the same 29: opened a wrong section | 2 | 0 |
| 24 of the reviewer, half of them German, written before seeing the index: first / among three | 1 / 1 | 11 / 13 unseen, 21 / 23 after adding phrases |
| the same 24: opened a wrong section | 10 | 9 unseen, 1 after |
| 551 older ones, 298 answerable: first / among three | 236 / 263 | 235 / 262 |
| the same 551: opened a wrong section | 29 | 29 |

Only the unseen score of the reviewer's 24 says something about unknown wording: the right topic came first for fewer than half, and nine questions opened a wrong section. All the others were used to write the phrases. Among the older questions, one about a turn around a character for a preview video lost its topic from the suggestions, and one about skin weights at the shoulders now gets `twist-bones` before `pose-strain`. Both are in German.

Replies, counted with `o200k_base` over the whole output: `twist-bones` 1083 tokens, `blink-mix` 706, `tape-girth` 704, `parametric-body` 590. The first is long because it prints a complete script. Asking again with `--seen` costs 27–37. Entry content stays at 500 tokens without the frontmatter.

## 3.2.0 — outside models, places and web viewers

Measured with `python3 tools/replay_lookup.py --base 4000e55` (3.1.0) and 551 questions. Nobody who wrote a question had seen the index, except for the author's own groups and the ones marked *aimed*.

| Questions | 3.1.0 | 3.2.0 |
|---|---|---|
| 46 on topics that 3.0 had: accepted topic first / among three | 27 / 31 | 25 / 31 |
| 17 on the topics of 3.1: first / among three | 9 / 10 | 8 / 10 |
| 75 everyday ones by a reviewer of 3.1, 38 answerable: first / among three | 25 / 29 | 25 / 29 |
| 50 aimed at the phrases of 3.1, 23 answerable: first / among three | 22 / 22 | 21 / 22 |
| 40 everyday ones by an agent, 10 answerable: first / among three | 6 / 7 | 6 / 9 |
| 64 on the topics of 3.2, by the same agent: first / among three | 0 / 0 | 58 / 64 |
| 60 by a reviewer of 3.2, 29 answerable: first / among three | 6 / 6 | 24 / 29 |
| 80 by a second agent, 56 answerable: first / among three | 2 / 2 | 53 / 54 |
| 30 aimed at the phrases of 3.2: opened a wrong section | 4 | 13 |
| the other 521, with 73 general and 16 unrelated ones: opened a wrong section | 26 | 16 |

**Unknown wording scores lower than the table.** Every group was used to improve the phrases once it had been measured. At first sight the 64 questions gave 46 / 55. The 80 came last: of their 48 on the new topics 39 had the right topic first and 41 among three, and five opened another section. The 32 on neighboring subjects opened none of the new topics.

The reviewer's 30 aimed questions first opened 25 wrong sections. Phrases such as *camera matrix* or *mountains too flat* are hints now and only suggest. *Photogrammetry* or *Meshroom* still open their section, because a search with such a word nearly always means that topic; a question about Meshroom in the text of a logo gets the wrong answer. All 1,528 phrases of 3.1 open the same topic as before.

The 32 queries in [the scan tests](../tests/test_scan_workflow.py) return 300–703 tokens (median 451), counted over the whole reply. Entry content 547 → 566 tokens. A list of suggestions costs 36–82 tokens (median 59, 384 replies).

## 3.1.0 — shots, and wording the index does not know

Counts use `o200k_base` with tiktoken 0.12.0 against `b636d5d` (3.0.0). Entry content 504 → 547 tokens, full `skill_view` reply 1,073 → 1,117 (the install path shifts this by a few tokens). The older route cases kept their size; every count is in the [replay](evidence/retrieval-3.1.0.json). The 26 queries in [the shot tests](../tests/test_shot_workflow.py) return 312–522 tokens (median 385).

The lookup is scored with [277 questions](evidence/lookup-questions.json) and `python3 tools/replay_lookup.py`:

| Questions | 3.0.0 | 3.1 draft | 3.1.0 |
|---|---|---|---|
| 46 on topics that 3.0 had: accepted topic first / among three | 11 / 11 | 26 / 31 | 27 / 31 |
| 17 on new topics: first / among three | 0 / 0 | 9 / 9 | 9 / 10 |
| 73 generally worded: opened a section that does not answer | 2 | 32 | 2 |
| 73 generally worded: received suggestions | 0 | 35 | 55 |
| 16 unrelated: received suggestions | 0 | 5 | 4 |
| 75 everyday ones by a reviewer, 38 answerable: first / among three | 4 / 4 | 23 / 27 | 25 / 29 |
| 75 everyday ones by a reviewer: opened a wrong section | 9 | 10 | 5 |
| 50 aimed at the new phrases, 23 answerable: first / among three | 3 / 3 | 19 / 19 | 22 / 22 |
| 50 aimed at the new phrases: opened a wrong section | 2 | 27 | 1 |

The draft failed because its new phrases were too general; a listed phrase opens a section without asking. Narrowing the phrases that the first review named was not enough: the second review wrote the last two groups and still found 28 wrong sections among the 50. Wording that needs context is now a `hint` in the catalog, which feeds suggestions and opens nothing. The author judged which topics answer the reviewer's questions, and a few phrases on webcams and resizing avatars were added after reading them. 23 of the 73 general questions were chosen to provoke the draft's phrases. The other 50 are common Blender questions, some of them picked because a phrase looked ambiguous, so 32 is not a rate to expect in daily use. All 1,188 phrases of 3.0 open the same topic as before.

Suggestions use BM25 over names, listed phrases and section text. A score floor of 5 kept every correct suggestion. Requiring half of the words lost correct answers, and a German–English glossary found two topics fewer over 102 questions; neither was kept. Requiring one shared word with the topic's name or phrases removed five of 60 suggestions on general questions and one of five on unrelated ones. It also put one more accepted topic first and one more among three. No question comes from a user. This is not a user study.

A list of suggestions costs 36–85 tokens (median 55, 100 replies). A lookup took 0.17 s with suggestions and 0.11 s with a listed phrase.

## 3.9.0 — props from parts, checks for Godot and Roblox

20 questions typed by the author into the lookup of 3.8 before the topics were written (`before_3_9`). 3.8 put a fitting topic first for 5, 3.9 does so for 19, with the phrases written afterwards: a regression guard, not a hit rate. "contact sheet render of my model" still finds reference sheets. No phrase listed on `main` before opens another topic.

The new topics pushed two older answers from the first place, "metal looks grey environment map" and a German question about *Clip End*. Both topics got that wording and lead again.

## 3.8.0 — outdoor scenes and streets

40 questions, two per card of the source, typed by the author into the lookup of 3.6 before the topics were written (`before_3_8`). 30 have an answer here. 3.6 put a fitting topic first for 6; 3.8 does so for 24, with the phrases written afterwards, so this is a regression guard and not a hit rate. "boden mit gras fuellen" still opens `floor-layouts`. Of 2,397 phrases listed on `main` before, 2,394 open the same topic. Three were moved on purpose: "interior mapping" from `parallax-game-delivery` to `window-rooms`, "texture tiles visibly" and "textur kachelt sichtbar" from `material-textures` to `tile-repeat`.

A reviewer who had not read the topics then wrote 24 questions in whole sentences and 6 everyday ones (`review_3_8`). First score: 13 opened the right section, 9 named it first among the suggestions, 2 found nothing fitting, both about making a tower look gigantic. No wrong section opened. Four of the everyday questions have no section here and get suggestions only, now led by a new topic, for example `outdoor-air` for a camera's *Clip End*. Wording for "gigantic" was added afterwards, so these questions only guard against regressions from now on. The questions of 3.7 caught one phrase that took floorboards away from `floor-layouts`; it only suggests now.

## 3.7.0 — planted feet, IK and FK, flipped rotations

19 questions typed into the lookup of 3.6 while the topics were selected (`before_3_7`): the right topic comes first for all 19 now, no wrong section opens. Three phrases about sliding feet moved from `human-retarget` to `planted-foot` on purpose; all other phrases listed on `main` before still open the same topic.

A reviewer wrote 24 more before reading the index (`review_3_7`); 23 have an answer here. The draft put the right topic first for 16 and opened a wrong section for 3, all with feet on the *Boden*; questions about reference sheets found nothing. After their wording was added it is 23 and 0, and this set is spent. A second reviewer then wrote 16 unseen ones (`fresh_3_7`), 15 with an answer: 14 right first, no wrong section. The miss was the bare word *retarget*, listed now.

## 3.6.0 — VRM and live programs

24 questions on `vrm-export`, `avatar-receivers`, toon shading and neighbors, written by a reviewer before reading them (`review_3_6`). 23 have an answer here; the draft put the right topic first for 20 and opened a wrong section for 3. After adding phrases: 22 and 1, measured on known questions. The one left asks for MToon on a "vrm avatar", a phrase that belongs to `avatar-production` since 2.7. All phrases listed on `main` before still open the same topic.

## 3.5.0 — repair, expressions and layers

28 questions on the seven new topics and 8 on neighbors, written by a reviewer before reading them (`review_3_5`). The draft put the right topic first for 12 and opened a wrong section for 7; the wrong ones were older topics that also opened before. After adding the missing phrases: 27 and 0, measured on known questions. 14 fresh ones by the same reviewer (`fresh_3_5`) then gave 4 and 5; that is the honest figure for new wordings. They are covered now as well. All phrases listed on `main` before still open the same topic.
