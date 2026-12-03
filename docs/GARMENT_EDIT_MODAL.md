# Digital Wardrobe: Edit Garment modal

## Baseline and scope

The immutable annotated `smart-wardrobe-pre-edit-modal` checkpoint preserves
`3faeecade3beaf8eb4bd52bedc4bb02c9b6cf601`. Registered rollback instruction:
**ROLLBACK SMART WARDROBE TO PRE-EDIT-MODAL**. Follow
[NLP_SEMANTIC_FALLBACK_ROLLBACK.md](NLP_SEMANTIC_FALLBACK_ROLLBACK.md).

The previous inline editor added `sm:col-span-2 lg:col-span-3` to the edited card,
changed its image container from square to a fixed height, and mounted the whole
form inside the grid. This necessarily reflowed other cards. Those conditions
and inline controls are removed; ordinary cards keep their original dimensions.

No NLP, recognition, recommendation, scoring, resource, database schema or
configuration policy is changed. Active versions remain Assistant 1.8.0 /
selection 1.6.1 and Reviewer 1.3.0 / assessment 1.5.0. The shared 22-context and
activity-category policies, 60/20/20, preferences, homepage sampling, retention100
and signed readers are unchanged.

## Layout and interaction

`frontend/components/GarmentEditModal.tsx` reuses the existing garment editor in a
native modal dialog: maximum width 56rem, viewport margins, maximum height 90dvh,
a scrollable body, fixed-in-layout title/footer, and an aspect-preserving preview
in a 160px container. Other page content is inert while the dialog is open.
Background scrolling is locked with measured scrollbar compensation; closing
restores previous styles, scroll position and the originating Edit button focus.
Escape, backdrop, Close and Cancel share the same unsaved-change warning. Browser
unload also warns about a dirty form. Saving disables dismissal and editing.

The main details retain name, category, optional applicable subtype, colour family,
multiple styles and pattern. More garment details is closed initially and retains
exact colours, palette/coverage, material, visible silhouette, applicable neckline
and sleeves, temperature, dominance, literal tags, and **Construction and
condition (optional)**. Occasion restrictions is also closed initially and keeps
canonical occasion/formality restrictions and any existing wedding override.
There is no Additional occasion evidence or contextual review disclosure on any
ordinary garment card.

Image suggestions, owner confirmations and Unknown remain distinct. Opening or
saving unrelated fields never confirms untouched model suggestions or observations.
An explicit style change uses the existing typed confirmation. An explicit colour
family leaves RGB/palette unchanged. Construction fields changed by the owner are
staged for normal Save; unchanged observations require the explicit confirm action
if the owner wants to record a new review. Withdrawal is staged, not immediately
written. Existing review dates are shown. Specific garment types retain their
existing explicit review/identity controls, but their action is staged for the
same Save rather than closing the editor through a separate write.

## Transaction boundary

`backend/app/domain/value_objects/requests.py` adds strict optional
`appearance_update` and `wedding_update` fields to the existing garment PATCH.
`wardrobe_service.update_garment` keeps its original `BEGIN IMMEDIATE` transaction.
After ordinary changes and mirrors are prepared, it calls the reused observation
and contextual helpers in that same transaction. Each action validates the
original source revision and original mirror integrity; a newly confirmed
observation binds to the final category/media. Any failure rolls everything back,
including a staged subtype event. The original standalone observation/contextual
API remains supported, using the same helpers and original evidence schemas.

There are no sequential independent frontend writes presented as one success.
A failed save keeps the modal and pending values visible. There is no automatic
retry, revision refresh, source repair or evidence migration.

## Changed implementation files

- `frontend/app/wardrobe/page.tsx`: stable grid and modal mounting; standalone
  contextual/appearance controls removed.
- `frontend/components/GarmentEditModal.tsx`: selected-garment form and dialog.
- `frontend/components/GarmentDescriptionFields.tsx`: optional composition slots;
  Add Garment behaviour remains unchanged when slots are absent.
- `frontend/components/VerifiedSubtypeFields.tsx`: optional deferred action mode;
  original callers retain immediate explicit review behaviour.
- `frontend/lib/api.ts`: additive PATCH action types.
- `backend/app/domain/value_objects/requests.py`,
  `backend/app/application/wardrobe/wardrobe_service.py`,
  `backend/app/application/wardrobe/attribute_evidence_review.py`: strict atomic
  composition of existing writes, with authority and mirror validation retained.
- Tests: `backend/tests/test_garment_edit_modal.py`,
  `frontend/tests/garment-modal.spec.ts`,
  `frontend/playwright.garment-modal.config.ts`; existing attribute browser selector
  updated to find the modal form.
- This document, the rollback runbook and `AGENTS.md` register the checkpoint.

## Verification

Verified on 3 December 2026:

| Verification | Actual result |
|---|---|
| Initial focused backend regressions | 65 passed, 1 explicitly gated browser skip. |
| Expanded regression suite | 349 passed, 36 failed, 1 browser skip. All 36 failures reproduced with exact baseline backend modules; see comparison below. |
| Final modal/atomic-save suite | 11 passed, 1 gated browser skip. Includes combined colour/style/observation/wedding actions, stale revision rollback, mirror refusal, untouched evidence, withdrawal, and subtype-event rollback. |
| Distinct latest backend results | 350 passed, 36 baseline failures, 1 gated browser skip; overlapping reruns are not added together. |
| Actual authenticated Chrome workflow | Passed in `BROWSER07`, using ordinary Next API proxy and disposable data. Covers multiple cards; unchanged grid/image dimensions; focus/scroll restoration; discard acceptance/refusal; multi-label styles; family/Unknown/advanced attributes; subtype staging; observations/withdrawal; restrictions/revocation; real 409 and controlled 503; explicit retry; persisted reopening; top/bottom applicability; 390px viewport; keyboard containment and visible title/footer. |
| TypeScript / production build | Passed. Temporary generated tsconfig include paths removed after verifying they were the only configuration changes. |
| History | 100/100 retained completed records opened read-only with model loading forbidden. |
| Activation | Owned backend-only restart; existing frontend PID preserved. Live health, frontend routes, additive OpenAPI PATCH fields and unauthenticated 401 protection verified. No authenticated live mutation was performed; authenticated mutation tests used disposable fixtures. |
| Preservation | Live database and ignored environment byte hashes match baseline. All checkpoint refs preserved. No model execution, Student 1 changes, policy/scoring changes, schema changes or live garment edits. |

Private evidence: `%LOCALAPPDATA%/SmartWardrobe/reviews/edit_modal_20261203/`:
`BACKEND.xml`, `REGRESSION.xml`, `BASELINE_COMPARISON.xml`,
`BASELINE_FAILURE_COMPARISON.json`, `MODAL_FINAL_PASS.xml`, `TEST_SUMMARY.json`,
`BROWSER07/OUTCOME.json`, `TSC_FINAL.log`, `BUILD_FINAL.log`, `ALL_HISTORY.json`
and `ACTIVATION.json`. Earlier failed runs remain retained, including the
scrollbar-shift defect corrected before the final workflow, a removed React import
restored before the final build, and test-only locator/configuration/expected-state
corrections. No failed evidence was overwritten with a pass.

Requested screenshots (synthetic disposable garments) are in `BROWSER07/`:

1. `01-WARDROBE.png`: normal wardrobe grid.
2. `02-EDIT-MODAL.png`: Edit Garment modal.
3. `03-MORE-DETAILS.png`: expanded optional details.
4. `04-CONSTRUCTION-CONDITION.png`: owner observations.
5. `05-OCCASION-RESTRICTIONS.png`: occasion/formality and existing wedding controls.
6. `06-MOBILE.png`: small-screen scrolling with accessible header/footer.

All mutations use authenticated disposable SQLite fixtures. Real Chrome/Next
exercises the normal proxy. No model inference or live garment mutation is used.

The expanded historical context tests returned 36 failures both with this change
and with the three affected backend modules loaded read-only from exact baseline
Git blobs. Failed case identities match exactly. These include the old
professional/academic matrix expecting explanation1.2.0 while the baseline emits
1.4.0, older suitability expectations, and three general-context truth-table
expectations. No expected labels, historical evidence or policies were changed
to hide these pre-existing failures. This modal task does not certify those older
policy matrices as passing.

## Limitations

- Dirty modal dismissal and full browser unload are guarded. Browser-level SPA
  back/forward navigation is not intercepted with a new routing framework.
- Literal descriptive-tag edits and reserved suitability-tag edits retain their
  pre-existing separate-save restriction. The modal refuses the combined request
  before writing anything; it never presents a partial save as complete.
- A revision conflict requires deliberate reload/review. Pending values remain
  visible for inspection; the application never silently overwrites another edit.
- Browser screenshots show labelled synthetic development garments. They establish
  layout/workflow behaviour, not human fashion or recognition accuracy.
