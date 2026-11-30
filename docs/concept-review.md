# Concept review: Construct and dream-loop

Question: which parts of [rtmandreyev/construct](https://github.com/rtmandreyev/construct) (Apache-2.0) and [achimala/dream-loop](https://github.com/achimala/dream-loop) (MIT) make sense inside the Blender Workshop, and what does a workshop-shaped variant look like?

**What was read.** 2.2 (2026-11-30) was written from both READMEs only. The 2.3 review then read Construct's provenance page ([docs/PROVENANCE.md](https://github.com/rtmandreyev/construct/blob/main/docs/PROVENANCE.md)) and the full dream-loop skill as adapted by Nous Research for Hermes (upstream achimala/dream-loop, MIT). No code from either project was copied; the workshop implementations are its own.

**Correction.** The 2.2 text described dream-loop as "loop until satisfied without a budget" and claimed the workshop added "explicit stop conditions". Both were wrong: dream-loop already defines exit criteria (a score threshold with a frame-rate check, stall detection after two flat rounds or a gap named three times, a structural-change step, then stop and report), an optional time budget, a gated scoring ladder, a self-check before judging, a fresh-context judge and LANDED / PARTIAL / NOT DONE tracking. 2.2 also invented its own guess scale (`guessed:low|medium|high`) where Construct's evidence-based marks are better. Both were replaced in 2.3.

## Construct → `build-spec` and `workshop.py spec`

**Core idea kept.** One checked description of an asset: named parts at real sizes, how they connect and move, and for each part how its **size** and its **shape** are known, separately. Construct's marks measure *evidence, not error*: verified (cites a source), user-supplied, traced (fitted to a square-on drawing at a verified scale), inferred in four shades (designed, described, seen, seen-and-checked) and decorative. Unknown facts are left out rather than filled with a placeholder; documented reconstructions need evidence on their key parts.

**Already workshop practice.** The courier builder is deterministic (a rebuilt scene gave identical renders and GLB bytes); the dossiers separate documented, reproduced and assessed claims. What was missing was a checkable contract before the first cube.

**Workshop variant.** `references/production.md#build-spec` plus `python3 scripts/workshop.py spec FILE`: the marks as JSON values, a source required for every evidence-bearing mark, placeholder text rejected, a traced part requires an anchored scale, `documented` requires key parts with verified, user or traced sizes, joints need a parent, a parent loop is reported once, booleans are not numbers, duplicate JSON keys and NaN make the file unusable (exit 2). The workshop adds the canonical `spec_sha256` and the build-hash contract: build from the spec alone with a fixed seed, and a rebuild must hash the same.

**Rejected scope.** Photo-to-world generation, the hologram renderer and gallery, kits, NetLogo runs and the single house style (the workshop keeps per-style decisions).

## dream-loop → `critic-loop`

**Adapted.** The gated ladder (shape → light and colour → materials → fine detail; a tier cannot pass while a lower one fails), self-check before judging, a fresh-context judge, directives with element, change and magnitude, directive tracking across rounds and the stall rules (structural change after a plateau, then stop and report).

**Workshop additions.** The target states its provenance (reference frame, accepted pass or generated goal; a generated image is an aspiration, never a measured reference). Every pass adds **one check view the target does not define** (an orbit, the game distance or a second light): a single fixed comparison view can be satisfied by cheats such as lighting painted into albedo or depth flattened toward the camera, so a change that breaks the check view counts as a regression. Exit tiers follow the delivery profile instead of one fixed score.

**Rejected.** A mandatory image generator and a photoreal-only target (the workshop is offline-capable and multi-style).

## Cost and checks

Both live behind retrieval: `find 'die grösse ist nur geraten'` → `build-spec`, `find 'skript fertig aber unbewiesen'` → `critic-loop`. The validator lives inside `workshop.py`, keeping the bundle at 50 files, the limit of the Hermes skill scanner. `tests/test_spec_caps.py` pins every gap found in the review: unsourced claims, booleans as sizes, root joints, repeated loop reports, placeholders, a traced part without scale and documented-without-evidence.
