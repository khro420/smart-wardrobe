# AI Outfit Review: FYP control and language audit

Checkpoint: `smart-wardrobe-pre-fyp-outfit-review` (committed tree at `4aaf2e6`). This checkpoint does not contain pre-existing uncommitted monitoring changes. The active reviewer at audit time was `outfit-review-request-1.3.0`, with `active-review-request-feedback-1.5.0`.

This is an audit, not an equivalence certification. The controls remain available inside the closed-by-default Advanced settings disclosure. Explicit, separately recorded choices and free text have different source and confirmation semantics; recognizing some words does not prove equivalent assessment behaviour.

| Control / value | Candidate natural language | Observed coverage and limitation |
|---|---|---|
| Intended occasion, blank | No occasion stated | Empty does not assert an occasion; retain unknown semantics. |
| Intended occasion, named | “Is this outfit suitable for shopping?” | Shopping alone resolves; “going shopping” currently fails. Job interview, presentation, wedding guest and volleyball resolved in tested examples. Other contexts need individual verification. |
| Known requirements, blank | No requirement stated | Empty records no stated requirement; it does not prove no external rule exists. |
| Known requirements, explicit | “I must wear black trousers.” | Disposable API assessment found a matching confirmed pair; negated jacket requirement was also assessed. Other types and multi-clause scope need verification. “I must wear a collared shirt” currently raises an exception in descriptor binding. |
| Colour goal: not requested | No colour question | Unspecified is distinct from an explicit colour question. |
| Colour goal: coordination | “Do the colours of this outfit coordinate?” | Recognized as colour coordination in genuine inference. End-to-end equivalence needs verification. |
| Colour goal: ambiguous / out of scope | State the uncertain or unsupported colour question | Not established as equivalent to either explicit control value. Preserve the control. |
| Colour goal: intentional difference | “Are the colours of my outfit intentionally different?” | ?Are the colours of my outfit intentionally different?? was recognized as colour coordination, while ?I want these colours to contrast intentionally? was unresolved in the API. Intentional-difference equivalence is not established. Preserve the control. |
| Saved-style goal: not requested | No style question | No stated style goal is distinct from a continuity request. |
| Saved-style goal: continuity | “Do these clothes match in style?” | Recognized as a style relationship; full equivalence to the explicit saved-style selection is unverified. |
| Saved-style goal: intentional contrast | “I want intentional style contrast.” | Unresolved in actual API assessment. Preserve the control. |
| Saved-style goal: ambiguous / out of scope | State the uncertain or unsupported style question | Equivalence to each explicit state has not been established. Preserve the control. |
| Desired appearance: Unknown | No desired look stated | No target must remain Unknown, not a default dress code. |
| Desired appearance: casual, sporty, smart casual, formal, classic, minimal, streetwear, vintage | “I want to look [style].” | All eight parsed as clothing requirements in genuine inference. In the actual API a vintage appearance wish was incorrectly treated as a mandatory requirement. Preserve the control. |
| Requirements knowledge: none known | No stated requirements | Absence of a stated rule cannot establish that no external rule exists. |
| Requirements knowledge: explicit dress code, casual / smart casual / formal | “The dress code is [style].” | These isolated phrases produced appearance-scope clarification. Their full equivalent assessment is not established. Preserve the control. |
| Requirements knowledge: unclear or conflicting | “I have unclear clothing requirements.” | The tested phrase produced an event-role clarification rather than the same explicit state. Preserve the control. |

The active shared occasion assessment calls its parent, which stops after generating the first eligible category-level suggestion. A presentation or interview outfit with a confirmed casual shirt and casual trousers therefore names only the shirt. A UI qualifier now makes clear it is one possible change, but the generator is corrected by the versioned 1.3.1 reader described below; it addresses eligible confirmed mismatches without inventing ownership or an actual dress code.

Genuine guarded CPU inference and isolated API calls with authentication and local-transport dependencies overridden were used with generated disposable PNGs and confirmed synthetic garment facts; no garment model or GPU inference was performed. These observations are not an accuracy benchmark or a complete presentation-readiness certification. Additional verification remains necessary for all requested cases, actual browser behaviour and regression checks for both consumers. No screenshots, videos or traces were captured.

Additional disposable API probes confirmed that an Unknown trouser style produces a partial interview review and that a shopping-or-wedding question requests clarification. A generic interview stayed in the separate untyped interview context. Explicit colour-coordination and style-matching questions produced assessments, but colour-contrast and style-contrast statements requested clarification. These API probes used dependency overrides for authentication and local transport; they did not exercise the live account or database.

## Versioned multi-garment advice

The additive reviewer selector `outfit-review-request-1.3.1` uses `active-review-request-feedback-1.5.1` and `review-activity-category-appearance-1.0.1`. It retains the 1.3.0 interpretation and shared policies while collecting conditional category suggestions for each relevant, confirmed mismatch. Existing 1.3.0 requests continue to resolve through the 1.5.0 reader. Unknown, matching, protected and out-of-scope pieces must not be proposed for replacement; suggestions are clothing types, not verified wardrobe items.

Activate by setting `SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.3.1` and restarting the owned backend after ensuring all jobs are idle. To roll back only this selector, set it to `outfit-review-request-1.3.0` and restart the owned backend. Retain both readers, all user data, and the immutable `smart-wardrobe-pre-fyp-outfit-review` checkpoint; never reset the tree or restore a database.

The 1.3.1 / 1.5.1 selector was verified with guarded genuine CPU inference through the actual bearer-token and loopback dependencies, using a disposable database and temporary review store. The tested casual interview and presentation each produced separate hypothetical shirt and trouser options; a smart-casual interview produced none. Chrome component tests used intercepted HTTP and therefore do not establish authenticated browser-to-backend integration.

## Shopping and interface refinement

The optional active review controls are grouped under one initially closed **Advanced settings** disclosure. Their values, confirmation requirements and existing API fields remain unchanged; free-text equivalence is still incomplete. The experimental pilot retains its existing layout.

The new reviewer selector `outfit-review-request-1.3.2` / feedback `active-review-request-feedback-1.5.2` uses source-bound shopping interpretation and retains the 1.3.1 multi-garment advice. The Assistant selector `shopping_purpose_v1` uses registered selection `registered-wardrobe-quality-1.6.2`. Both are additive; older readers remain available. The guarded model thresholds and shared occasion policies are unchanged.

To activate, set `SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.3.2` and `SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=shopping_purpose_v1` in the local backend environment and restart the owned backend only after jobs are idle. To roll back this refinement, independently restore reviewer `outfit-review-request-1.3.1` and Assistant `attribute_cleanup_v1`, then restart the owned backend. Preserve the checkpoint `smart-wardrobe-pre-fyp-outfit-review`, historic readers, data, and unrelated changes; never reset Git or restore a database.
