# Reviewer intent interpretation upgrade

The development baseline is `c55db9614bd8dcb83e656c206df9ba2071f4e2a2`.
The annotated checkpoint is `smart-wardrobe-pre-reviewer-intent-v1`.

## Architecture and interpretation

Reviewer request `outfit-review-request-1.4.0` selects feedback
`active-review-request-feedback-1.6.0`. The existing shared shopping, occasion,
garment-reference and mandatory-condition paths remain its foundation.

The new request reader supplies a Reviewer conversation callback to the existing
assembler. Complete explicit objective clauses become typed review objectives
before the clothing-requirement classifier runs. Each objective retains the
original field, offsets and text, together with an implementation fingerprint.
The request identity covers these records. Validation checks source binding and
the versioned parent contract.

A small document adapter splits comma-separated independent objective clauses.
Quoted, conditional and OR scopes retain their existing clause boundaries.
Unknown clauses continue through the parent interpreter. The objective recognizer
uses bounded whole-clause patterns with the established eight style labels.
spaCy supplies the original parse and MiniLM remains available through the
existing shared occasion path and unchanged thresholds.

The feedback adapter reuses the existing three-valued confirmed-style comparator.
Colour/style relationship explanations bind qualified per-garment references.
Explicit dress codes receive their own comparison and do not become inferred
venue policies. Partial objectives remain available alongside clarification.
Mandatory garment conflicts retain precedence over desired appearance.

| Intent | Structured result and assessment |
|---|---|
| General review and specific garments | Existing assembler, reference binding and assessment |
| Occasion suitability | Existing shared 22-context interpreter and appearance policy |
| Casual, sporty, smart casual, formal, classic, minimal, streetwear, vintage appearance | Whole-outfit appearance objective and confirmed-style comparison |
| Colour coordination | Confirmed repetition/difference explanation |
| Intentional colour contrast | Explicit difference goal with confirmed-colour evidence |
| Style continuity | Shared/differing saved labels |
| Intentional style contrast | Explicit mixing goal with saved-label evidence |
| Mandatory garments, prohibition, boolean descriptors | Existing typed compiler and independent comparator |
| Casual, smart casual or formal dress code | Explicit requirement comparison, with uncertainty retained |
| Unknown, conflicting or unsupported dress code | Source-bound clarification |
| No known requirements | Explicit statement preserved separately from absence |
| Negated desired appearance | Avoided appearance retained and a positive target requested |
| Contradictory objectives | Clarification, with other understood objectives retained |

For example, “I want to look vintage” previously entered the garment-condition
path. The candidate records an appearance objective with no garment obligation.
“I must wear a vintage shirt” retains the existing mandatory garment scope.
“I'm going shopping and I want my colours to contrast” retains shopping and adds
an intentional colour-difference objective. The combined wedding, desired look
and mandatory white-shirt case retains all three meanings.

## Control-to-language coverage

| Existing control | Language coverage | Interface decision |
|---|---|---|
| Intended occasion | Existing context interpreter plus combined requests | Retain separate source input pending full control equivalence |
| Known requirements | Existing typed conditions plus explicit dress-code statements | Retain separately recorded source input |
| Desired appearance, eight values | All eight and the supplied vintage grammatical variations verified | Retain explicit annotation fallback |
| Colour coordination | Three supplied questions verified | Retain dropdown including ambiguity/out-of-scope states |
| Intentional colour difference | Three supplied statements/questions verified | Retain manual annotation fallback |
| Style continuity | Three supplied questions verified | Retain dropdown including ambiguity/out-of-scope states |
| Intentional style contrast | Three supplied statements/questions verified | Retain manual annotation fallback |
| Requirements knowledge | Explicit none-known, unknown, conflicting and supported codes recognized | Retain separate confirmation semantics |

Advanced settings remain collapsed. Full control equivalence has not been
certified for every ambiguity/out-of-scope selection and separately confirmed
annotation. Removing the six controls would therefore exceed the verified
equivalence coverage. Source text objectives use `review_request_text`
provenance, never a fabricated separate confirmation.

## Verification and limitations

Private evidence is stored in the local reviews directory
`reviewer_intent_20261203`.

- 39 objective/scope checks passed before genuine execution. Eleven integration
  cases initially received RAM-admission refusals before model loading.
- The first genuine combined regression run passed 86 cases and encountered two
  Assistant fixture setup errors. The private backend environment leaked into
  test composition. The existing isolated environment harness resolved this.
- Authenticated disposable API and actual Chrome integration passed 53 checks.
- The expanded genuine CPU and focused regression run passed 123 checks.
- The final release run passed 88 checks, including all 33 objective examples,
  complete combined assessments, the retail-therapy context, mandatory conflict
  precedence, unknown evidence and the authenticated Chrome workflow.
- TypeScript and the production build passed.
- The single retained warning concerns Starlette's deprecated httpx TestClient.
- Screenshots, videos and traces were disabled.

Tests use generated disposable image fixtures and explicitly authored garment
facts. Authentication and the normal photo/evaluation endpoints are exercised.
The genuine runs use the existing CPU spaCy/MiniLM bundle through the shared RAM
guard. Pure objective matching and comparator controls are model-free.
No recognition accuracy or human fashion validation is established here.

The bounded recognizer does not establish arbitrary paraphrase coverage.
Negative desired appearance requests ask for the target the wearer wants.
Unsupported dress codes stay unresolved. Confirmed colour differences do not
establish measured visual contrast or aesthetic harmony. Optional controls remain
available while broader equivalence is unverified.

## Local activation and rollback

Set `SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.4.0` in
the existing backend environment and restart the owned backend with idle jobs.
The Assistant selector remains `shopping_purpose_v1`, selection 1.6.2.

Reusable trigger phrase

`ROLLBACK SMART WARDROBE TO PRE-REVIEWER-INTENT`

Inspect the current changes and checkpoint before rollback. Restore only
`SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.3.2` and
restart the owned backend when jobs are idle. The existing 1.5.2 builder and
historical readers remain available. Keep the additive candidate files and
frontend readers, all user data and rollback tags. Review any later changes
before reverting individual implementation hunks. Never reset the repository
or restore an older database to roll back interpretation.
