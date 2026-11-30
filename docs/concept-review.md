# Concept review: Construct and dream-loop (2026-11-30)

Question: which parts of [rtmandreyev/construct](https://github.com/rtmandreyev/construct) (Apache-2.0) and [achimala/dream-loop](https://github.com/achimala/dream-loop) (MIT) make sense inside the Blender Workshop, and how does a workshop-shaped variant look? Both were reviewed from their public repositories on 2026-11-30; nothing was copied — the workshop already had adjacent practice (deterministic builders, provenance labels, separate reviewer verdicts), and both ideas formalize it.

## Construct → `build-spec`

**Core idea worth keeping.** One machine-checked description of an asset — named parts, real sizes, joints, and per-dimension knowledge (`measured`/`published`/`derived`/`guessed` with confidence). The same description always builds the same result, and every derivative follows one edit.

**Already workshop practice.** The courier builder is deterministic (rebuilt scene → identical renders, GLB bytes); the dossiers separate documented, reproduced and assessed claims; "head imported a hundred times too large" is a named failure in `skin-plastic`. What was missing was a *checkable contract before the first cube*.

**Workshop variant (integrated).** `references/production.md#build-spec` plus `scripts/buildspec.py`, a stdlib-only validator: unique part ids, resolvable parent tree without cycles, positive metre dimensions, joint types and axes, provenance tag on every dimension, source required for measured/published facts. One line per problem with a fix hint; deterministic output; exit 0/1/2. The added contract beyond Construct's idea: the builder must take the spec as its sole input with a fixed seed, and a rebuild must hash the same.

**Rejected as out of scope.** Photo-to-world generation, HTML galleries, model kits, NetLogo runs, the fixed house style (the workshop deliberately keeps per-style decisions and honest multi-style profiles).

## dream-loop → `critic-loop`

**Core idea worth keeping.** Close the visual-quality loop: fix a target image first, build with it in view, let a *separate* critic compare the real render against the target, loop until satisfied.

**Already workshop practice.** Section-level review culture: "a successful export isn't an engine check", blind-A/B stop for maximum quality, the independent-reviewer pattern used for this repo's own passes. What was missing was a named, budgeted loop recipe for single assets.

**Workshop variant (integrated).** `references/production.md#critic-loop`: state the target's *provenance* (approved reference / earlier accepted pass / generated goal — the last only when an image generator is available and authorized, never presented as measured), one locked camera at delivery size, one lever per pass, JSONL ledger per pass, verdicts by a second reader, and three explicit stop conditions (critic pass, budget spent, plateau) with honest reporting of remaining defects.

**Rejected.** Making an external image generator mandatory (the workshop stays offline-capable and dependency-light); "loop until satisfied" without a budget (that is how render farms die).

## Cost

Both live behind retrieval: the `skill_view` entry is unchanged; `find 'die grösse ist nur geraten'` → `build-spec` and `find 'skript fertig aber unbewiesen'` → `critic-loop` return in roughly the same budget as other focused entries (measured below in the commit notes). Routing and validator behaviour are pinned by `tests/test_buildspec.py`.
