# Final Reviewer refinement

Baseline commit `42ecafa751052965a16ba70b7fe6b49bcf9ddacf`.
Annotated checkpoint `smart-wardrobe-pre-reviewer-final-v1`.

## Behaviour and implementation

Feedback `active-review-request-feedback-1.6.2` wraps the existing 1.6.1
assessment. Request interpretation stays at 1.4.0. The new feedback selector is
`SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.2`.

The headline now follows successful typed objective outcomes when all relevant
requirements are established and no clarification remains. Partial, conflicting
and unmet outcomes keep their existing priority.

For unresolved shirt requirements, a confirmed generic Top and confirmed upper
role produce a category-specific clarification. Its confirmed colours remain
attached to the Top. The requirement truth stays unresolved, and the generic Top
is never promoted to Shirt. Both the displayed requirement dimension and
clarification use the corrected explanation.

Conditional advice is grouped by target and changed attribute. Related garment
options share one sentence, with required-details and verification limitations
stated once. Existing 1.6.1 mandatory/protected-attribute gates are retained.
Existing optional activity-category advice is preserved through the original
pure evaluator without another language interpretation. Recreational category
preferences still depend on their existing confirmed sporty-style conditions.

## Extraction and manual entry

The extraction action opens an explicit consent dialog confirming games closed,
processing/try-on idle and permission for that call. In monitored-desktop mode it
also discloses monitored desktop activity. Cancellation sends no readiness or
extraction request. Accepting permits the existing automatic readiness check.
Only a passing check submits the existing permission fields to extraction.

Resource failures retain distinct RAM, VRAM, activity, processing and unavailable
monitoring messages. Preflight refusal consumes no attempt. Saved extraction
failures retain the existing one-attempt rules and recovery messages.

The manual permission checkbox and duplicate resource explanation are removed.
Photo permission and final garment confirmation remain required. The genuine
browser-to-backend test used a mocked RAM-shortage readiness response, cancelled
then accepted the consent dialog, verified zero extraction calls and completed
a manual outfit assessment through the authenticated API.

No GPU extraction was executed in this phase. Successful extraction controls and
saved-status behaviour were exercised with mocked extraction HTTP responses.

## Advanced-control review

| Control | Decision and reason |
|---|---|
| Desired appearance | Removed for request 1.4.0. Eight values and supplied wording variations were established by the prior upgrade and the exact positive case passed here. |
| Intended occasion | Retained as a separate optional source, preserving independently recorded context and conflicting-source handling. |
| Known requirements | Retained for separately recorded requirement source and existing code-only confirmation. |
| Colour goal | Retained because explicit ambiguous/out-of-scope selections have no fully verified language equivalent. |
| Saved-style goal | Retained for the same unresolved-state selection semantics. |
| Requirements knowledge | Retained for the separately confirmed code-only/unclear states and historical API semantics. |

The remaining Advanced settings stay collapsed. Historical/pilot interfaces
retain their appearance annotation selector.

## Exact case results

All seven requests use authored confirmed white smart-casual Top and beige
smart-casual trousers. They are disposable development facts.

| Exact request | Verified result |
|---|---|
| Is this outfit suitable for a job interview? | Positive headline for the existing appearance guideline, with venue limitations retained |
| I want to look smart casual. | Positive headline and desired-appearance Match |
| I want my colours to contrast. | Confirmed white/beige difference and matched recorded objective |
| I want contrasting styles. | Contrast not achieved, concise conditional style-change options |
| I'm playing volleyball. | Sport occasion recognized, existing sporty appearance mismatch, conditional sporty-style options |
| I must wear black trousers. | Mandatory requirement failure for confirmed beige trousers |
| I'm attending a presentation and I must wear a white shirt. | White Top colour acknowledged, specific shirt type unresolved with precise clarification |

Volleyball category-preference advice is intentionally gated by confirmed sporty
styles in the existing policy. The smart-casual fixture does not satisfy that gate.
No new sports policy was introduced.

## Verification

Private evidence is retained under `reviewer_final_20261203`.

- The initial exact-case API run passed eight checks and failed one test
  assumption that category-preference advice applies to smart-casual sportswear.
  Inspection confirmed the existing sporty-style gate. The expectation was
  corrected to preserve that policy.
- The first authenticated browser run failed because its disposable environment
  selected strict admission while the assertion expected desktop consent.
  Explicitly selecting the monitored-desktop fixture resolved the discrepancy.
- Backend/readiness/source-integration and authenticated Chrome run passed
  112 checks, with 30 opt-in model tests skipped.
- Further activity, resource-guard, historical assessment, boolean and shopping
  regressions passed 71 checks, with 29 opt-in model tests skipped.
- Mocked extraction browser suite passed 62 of 64 initially. The two tests tied
  to removed checkbox/helper wording passed after their assertions were updated.
- TypeScript and production build passed.
- Final exact-case verification passed nine checks after the final wording edit.
- Starlette TestClient and Node colour-environment warnings remain diagnostic
  warnings.

The API tests execute the existing guarded CPU language models. Recognition
results and image fixtures are authored controls. Browser resource-refusal and
extraction-result controls use mocked HTTP. Human fashion accuracy and actual GPU
extraction were not evaluated. Screenshots, videos and traces were disabled.

## Activation and rollback

The active request remains `outfit-review-request-1.4.0`.
Select feedback with `SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.2`,
then restart the owned backend with jobs idle. Assistant remains
`shopping_purpose_v1` / registered selection 1.6.2.

Reusable rollback trigger

`ROLLBACK SMART WARDROBE TO PRE-REVIEWER-FINAL`

Restore only `SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.1` and
restart the owned backend with jobs idle. Retain request 1.4.0, historical
readers, current data and all checkpoints. Restore only reviewed extraction
dialog and appearance-control UI hunks if the earlier interface is required.
Avoid Git resets or database restoration.
