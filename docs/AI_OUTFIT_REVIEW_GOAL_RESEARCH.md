# E3: offline goal-aware evaluation, research only

`backend/scripts/outfit_review_goal_evaluation.py` is separate from runtime routes.
It reuses the D1/D2 source reader and D4 guidance without changing their output,
compatibility, scoring, prompts, settings, history or data. No model is loaded.

## Input and authority boundary

Only `simulation_only` mode exists. `evaluate_frozen(case, goals=())` reconstructs
the existing synthetic confirmed-declaration fixtures; it does not read a real
wardrobe. With no goal, both criteria return `not_requested`. No goal is inferred
from clothing, an occasion or recommendation history.

`research_goal(criterion, direction, exact_garment_ids, ...)` creates a controlled
hypothetical research selection. Its text must match its typed fields. It is
neither a natural-language parser nor an authenticated user attestation. Meaningful
unresolved modifiers cause abstention; foreign/duplicate scopes are rejected.
The example overlays are newly authored test inputs, not historical user goals.

`evaluate_practice(case)` preserves the four generated-image descriptions and
eight simulated perspectives. Text-only snapshots retain exact source hashes;
optional `image_path` checks the existing PNG hash without inference. Descriptions
never become confirmed attributes. Exercise goals have separate manual research
annotations; ambiguous continuity and an out-of-scope contrast goal are not
silently normalized into palette cohesion. Simulated opinions are retained for
comparison, never used as rule authority. Human-claim tampering is rejected.
No real-user or production intake path, endpoint or activation flag is added.

## Structured contract

Version: `outfit-review-goal-research-0.1.0`.

- `evidence_class`, source/context/confirmation identities and `confirmed_garment_facts`
  distinguish synthetic confirmed declarations from unconfirmed practice text.
- `independent_requirement_outcomes` retain the exact original comparisons.
- `qualified_fashion_interpretations` carry criterion ID/version/card hash,
  candidate-rule version/hash, explicit hypothetical goal, exact garment IDs,
  evidence references/premises, missing information and bounded status.
- `contextual_assessment` preserves existing requirement comparisons only. Otherwise
  it returns `context_unverified`. It never verifies venue suitability. Practice
  situations remain explicitly hypothetical inspiration.
- `conditional_suggestions` retain existing research-only D4 procedural guidance.
  Garment changes stay empty: no approved change mapping or verified alternative.
- Every result has zero human-validation credit, unvalidated criteria, no scores,
  no production advice and `production_activation=false`.

## Conservative candidate rules (unvalidated)

Rule version: `recorded-goal-relationship-candidates-0.1.0`.

Palette: repeated or different colours alone cannot establish harmony. Generic
coordination abstains. If a controlled hypothetical goal explicitly requests a
particular colour repeated across identified garments, complete confirmed facts
can support that relationship or show a possible tension when it is absent.
This is an operational goal check, not a successful general aesthetic evaluator.

Style: identical singleton saved labels plausibly support an explicit recorded-style
continuity goal; disjoint labels plausibly support explicitly intentional recorded-
style contrast. Mixed labels do not automatically become a problem. Ambiguous,
missing, overlapping/multivalued evidence abstains as applicable. No claim of
attractiveness, physical fit, wearer intention or venue compliance follows.

The E2 criterion cards remain draft/unvalidated. E3 does not retrospectively approve
them or treat valid IDs as semantic proof. Candidate interpretations need genuine
human validation before any user-facing use. Existing hard conflicts take priority.

## Actual offline outcome boundaries

With explicitly marked hypothetical overlays:

| Source | Palette | Saved-style goal | Context |
| --- | --- | --- | --- |
| A01 | Unresolved | Plausible continuity from classic labels | Unverified |
| R01 | Unresolved | Plausible continuity from sporty labels | Original smart-casual conflict retained |
| U01 | Unresolved | Unresolved | Unverified |
| M01 | Unresolved | Plausible explicitly intentional label contrast | Unverified |

Without overlays all four have `not_requested` criterion results. For the practice
cases, palette remains unresolved; style is not requested in 01/03/04 and unresolved
in 02. No practice description, accessory, possible colour or simulated endorsement
is admitted as qualified wardrobe evidence. No layer is inferred from a flat-lay.

## Usefulness and next step

There is a modest advance over D2: explicit goals affect the interpretation, and
internal sporty continuity can coexist with a mandatory dress-request conflict.
However, style-label alignment is not validated visible fashion quality. All
generic palette goals abstain, and no clothing improvement is established. Broad,
useful fashion evaluation has therefore **not** been demonstrated by this phase.
Do not use successful protocol tests as fashion accuracy or reviewer agreement.

The smallest justified next step is genuine E2 human judgments on the development
examples and criterion wording, with actual explicit goals and reviewed attributes.
Do not add more colour rules or tune against simulated preferences. The photo-to-
wardrobe identity, footwear scope and specific replacement contracts remain separate
dependencies. No engine integration or new model experiment follows automatically.

Focused checks: `tests/test_outfit_review_goal_evaluation.py`, D1-D4 source/presentation
regressions and selected Feedback 1.2 controls. Source text snapshots are in
`tests/fixtures/outfit_review_e3_sources.v01.json`; no images or model assets are copied.
