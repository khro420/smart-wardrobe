# Final Assistant interface and Profile slider cleanup

Baseline: `da9224843a1f2b8f54befa79cc6e5f6983b3fd4d` on `main`.
Immutable annotated checkpoint: `smart-wardrobe-pre-assistant-ui-cleanup`.
Registered command: `ROLLBACK SMART WARDROBE TO PRE-ASSISTANT-UI-CLEANUP`.

## Navigation and requests

Assistant and History are real route links within the Outfit Assistant module.
The separate Recommendation history sidebar item is removed; Assistant highlights
for `/assistant`, `/history` and historical detail routes. Existing history URLs,
search, twelve-record pagination, wearer scopes, authentication, read-only detail
opening and account-level 100-completed-record retention remain unchanged.
There is one shared navigation component and no duplicate history implementation.
Direct historical links and their scoped Back to history link still work.

Unfinished questions retain the existing session/wearer-scoped draft and submission
key. Tabs do not change the wearer or post recommendations. A completed request
restores its saved server record. An unresolved submitted draft requires an
explicit Retry same request action; opening a tab no longer automatically posts
it. That action keeps the original submission key, conditions and profile choices.
A successful response arriving after the Assistant unmounts records its chat ID
only if the same authenticated wearer and draft key remain current. It cannot
overwrite a newer request. Server idempotency and original single-flight handling
remain authoritative. Historical opening does not start or continue generation.

Preferences & clothing details and its manual requirement/scoping/value controls,
exclusion editor and apply actions are removed from the normal Assistant. Their
obsolete local state/handlers/imports are removed. Backend typed contracts and
readers, saved pending typed conditions, exclusions and previous profile choices
remain. Existing conditions are shown read-only, including garment scope and
same-member grouping. Starting a new request deliberately leaves old conditions
behind. Category restrictions and relevant refusal guidance remain enforced.
Four short request examples populate the textbox without submitting. NLP support
has not been expanded.

## Complete assessment presentation catalogue

These labels apply to the supplied server assessment, not newly computed rules.
The three existing assessment versions 1.0.0, 1.0.1 and 1.1.0 remain supported.

| Recorded kind | Consumer title |
| --- | --- |
| `request_facts_satisfied` | Matches your requirements |
| `ranked_combination` | Selected from your wardrobe |
| `context_requirements_only` | Request conditions checked |
| `appearance_unknown` | Style match uncertain |
| `recorded_target_match` | Matches your requested style; Matches the suggested style when the target is a convention |
| `ranking_tradeoff` | Better overall combination |
| `available_style_compromise` | Closest available style |
| `required_evidence_missing` | Some clothing details need checking |
| `no_required_match` | No matching outfit found |
| `unavailable` or unrecognised kind | Assessment unavailable |

Explanations preserve differences between a style-label match, an available
compromise and verified occasion suitability. Activity category explanations,
source-bound colour/style observations, optional preference outcomes and explicit
rating influence remain conditional on recorded evidence. Unresolved alternatives,
missing compatibility information and conventional occasion targets retain visible
limitations. Sports appearance is explicitly separated from unverified safety,
comfort and performance. No automatic praise, new dress codes, fit or attractiveness
claims are added. Clarification and unsupported requests receive distinct headings;
they never render successful outfit cards.

## Selection details

One closed-by-default View selection details disclosure replaces technical score,
context, evidence and policy disclosures in the result card. It shows request
relevance, outfit compatibility, user preference, overall ranking and supported
compatibility factors where the saved data permits. Read-only saved garment
conditions remain available there. Factor labels cover colour, style, pattern,
layering and garment shape; older colour/style factor names remain readable.

Exact supplied ratios are formatted using bounded BigInt arithmetic with one
decimal place and half-up rounding: 1/3 → 33.3%, 2/3 → 66.7%, 1/16 → 6.3%.
This is display conversion only. Component percentages precede weighting and are
distinct from the supplied overall score. No new weighted terms are calculated.
Unknown, Unavailable, Not applicable and an observed zero remain distinct.
Neutral preference is not dislike; explicit saved likes/dislikes are identified
separately. A single-piece outfit can have Not applicable pair evidence while its
saved ranking uses a neutral reference. Mandatory requirements are checked before
ranking even when no separate relevance goal was scored.

Projection reads known server-provided score metadata or supported historical
scoring-display contracts 1–4. Unknown formats, missing raw measurements or absent
breakdowns are labelled unavailable/not recorded. SQL floating-point columns and
explanation text are never used to guess missing scores. Original historical
scores are not recalculated with current policies. Internal versions, rational
fractions, evidence counters and comparison weights are not rendered in normal
selection details. A concise ranking-rules disclaimer remains.

## Profile importance

The existing collapsed advanced section now contains four labelled native sliders,
range 0–1, step 0.1, with Ignored and Most important endpoints. It has no visible
numbers, percentages, tick labels or value tooltips. Keyboard input and qualitative
accessible value text are supported. Reset to default stages all four weights at 1;
it does not save. Atomic save, Cancel, revision handling and wearer guards are reused.

The original draft weights are not quantised when sliders mount. A browser may
position the thumb on its step grid, but an unrelated selection/save retains the
original precise number or null/default. Only deliberate slider input changes that
weight to a tenth; Reset explicitly sets all four weights to 1. Null still means
the existing default. No preference calculation or backend persistence change.

## Files and verification evidence

Production changes are frontend-only: Assistant/History route wrappers; shared
`AssistantNavigation`; `OutfitAssistant`; `Layout`; `RecommendationResult`,
`RecommendationOverview`, `RecommendationEvidence`, `PersonalizationControls`,
`AttributeRequirements`, `SelectionDetails`; presentation helpers
`recommendation-presentation.ts` and `selection-details.ts`; and
`ClothingPreferencesEditor`. Unused technical presentation components and the
manual editor implementation remain available to their other existing callers;
the normal Assistant no longer imports or mounts the editor.

Exact production file inventory:

- `frontend/app/assistant/page.tsx`
- `frontend/app/history/page.tsx`
- `frontend/app/history/[chat_id]/page.tsx`
- `frontend/components/AssistantNavigation.tsx`
- `frontend/components/Layout.tsx`
- `frontend/components/OutfitAssistant.tsx`
- `frontend/components/RecommendationResult.tsx`
- `frontend/components/RecommendationOverview.tsx`
- `frontend/components/RecommendationEvidence.tsx`
- `frontend/components/PersonalizationControls.tsx`
- `frontend/components/AttributeRequirements.tsx`
- `frontend/components/SelectionDetails.tsx`
- `frontend/components/ClothingPreferencesEditor.tsx`
- `frontend/lib/recommendation-presentation.ts`
- `frontend/lib/selection-details.ts`

Focused tests: `backend/tests/test_assistant_ui_cleanup.py`,
`frontend/tests/assistant-cleanup.spec.ts`, `selection-details.spec.ts`, revised
`profile-cleanup.spec.ts`, and `playwright.assistant-cleanup.config.ts`.
The Profile test changes reflect the requested slider contract and use a starting-
gender-independent conflict fixture. No unrelated context assertions are changed.

Private evidence is outside Git under
`%LOCALAPPDATA%/SmartWardrobe/reviews/assistant_ui_cleanup_20261203/`.
It retains the initial browser failures separately. These were a malformed typed
test-condition ID, an assertion before the alternative response completed, and a
conflict fixture assuming an initially unspecified gender. The corrected checks
retain the same functional expectations. No screenshots, videos or browser traces
are enabled. Retained NLP and controlled disposable garment facts are explicitly
distinct from fresh model execution or human fashion evaluation.

| Final check | Result |
| --- | --- |
| Backend regression suite | 112 passed, 2 gated browser skips; signed historical readers, retention, preference validation/persistence, exact scoring and shared activity/category rules |
| Combined isolated browser/presentation run | 17 passed, zero failures/retries: 9 actual authenticated Chrome workflows and 8 presentation checks |
| Final presentation checks | 9 passed; overlaps those 8 and adds direct rendering of all three optional preference states without changing the recorded style-compromise assessment |
| Historical record invariance | All 14 pre-created registered recommendations retained identical score metadata and provenance after browser actions |
| TypeScript and production build | Passed; temporary generated include additions removed |
| Live delivery | Existing frontend serves the updated Assistant bundle; Assistant, History, Profile and backend health return 200; unauthenticated history returns 401 |
| Preservation | Live database and both private environment files remain byte-identical to baseline; every rollback ref preserved; no backend production-source changes or service restarts |

The second browser run retained one transient Next.js development JSON-parse
failure before the test reached the page, while production build and development
verification were running concurrently. It did not recur in the final serialized
run with frozen source. The record is retained; it is not counted as a functional
pass. Authenticated DOM checks used the disposable instance. Live checks verified
served frontend code, health and authentication refusal without requesting a live
bearer or changing live records.

Evidence: `BACKEND.xml`, `BROWSER_VERIFIED.xml`,
`browser_verified/BROWSER_RESULT.json`, `PRESENTATION_FINAL.utf8.json`,
`BUILD_FINAL.log`, `TYPESCRIPT_FINAL.log`, `PRESERVATION_PRECOMMIT.json` and
`ACTIVATION.json`. Earlier failed runs remain under `browser_initial` and
`browser_final`. Distinct final coverage is 9 browser workflows plus 9 presentation
checks; overlapping reruns are not added together.

Remaining limits: UI tests use controlled garments and retained NLP, not new model
execution or independent fashion validation. Old records without supported score
metadata still cannot show a fabricated breakdown. Incomplete saved requests may
need explicit resumption after navigation. Native slider thumbs use the 0.1 step
grid even while an untouched higher-precision value is preserved internally.
Only focused suites were run; this is not a claim that every historical/manual-
editor UI test or the 36 known outdated context expectations passes.

## Preservation and rollback

No backend production source, schema, runtime selector, NLP model, recognition
component, ranking/compatibility policy or history reader changes. Assistant 1.8.0,
selection 1.6.1, Reviewer request 1.3.0 / assessment 1.5.0,
`attribute_cleanup_v1`, shared 22-context and activity category policies, exact
60/20/20, feedback, diversity, homepage sampling and history retention remain.
The 36 unrelated outdated context tests are untouched. No model inference,
downloads or production data edits are required. The experimental candidate stays
behind its existing development-only gate. No remote push is part of delivery.

For rollback, inspect the checkpoint and intervening changes, then restore only
reviewed UI/navigation/presentation hunks. Preserve later unrelated work and all
tags. The earlier Profile atomic API remains compatible with either presentation;
current saved weights require no migration. Re-run the relevant model-free UI
checks and build. Refresh the existing frontend using the owned startup mechanism
only if needed. Never reset Git, restore a database backup, delete history or drop
pending conditions to roll back the interface.
