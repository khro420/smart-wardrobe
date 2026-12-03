# Digital Wardrobe attribute cleanup

## Baseline, scope and activation

The annotated immutable `smart-wardrobe-v1.8.0-pre-attribute-cleanup` checkpoint
preserves `2e6bb43f592637dbd86a2f8c51fac4ba6eb6eefa`. The registered rollback
instruction is **ROLLBACK SMART WARDROBE TO PRE-ATTRIBUTE-CLEANUP**; see
[NLP_SEMANTIC_FALLBACK_ROLLBACK.md](NLP_SEMANTIC_FALLBACK_ROLLBACK.md).

This is a form/evidence-authority cleanup, not a recognition or recommendation
policy redesign. Assistant interpreter **1.8.0**, Reviewer request **1.3.0** /
assessment **1.5.0**, shared `context_22_v2` (22 contexts), activity category policy
**1.0.0**, 60/20/20 weights, preference policy and 100-record retention remain.
Selection **1.6.1** (`attribute_cleanup_v1`) adds explicit owner colour-family
authority. Selection 1.6.0 and earlier readers retain their original semantics.

## Attribute and control audit

?Active? includes supported explicit requirement/preference comparisons; absence
from a scoring formula does not make a field unused. Saved snapshots also need
historical readers. The current Reviewer confirms its own photo inventory; it
does not silently import registered-garment edits as confirmed review facts.

| Attribute / control | Classification and actual consumers | Interface decision | Reason and backward compatibility |
|---|---|---|---|
| Garment name | Active: wardrobe search/display, saved outfits/history, Assistant explanations | Retain, main form | Readable identity; immutable historical names unchanged. |
| Category / verified subtype | Active: wearer eligibility, candidate roles, mandatory filtering, exact garment references, shared activity defaults, Reviewer integration, homepage and visualisation | Retain, main form; retain subtype review where present | Category is not interchangeable with a guessed style or subtype. Existing taxonomy/proof safeguards unchanged. |
| Style labels | Active: named mandatory/optional conditions, occasion relevance, pair compatibility, sporty admission, wardrobe filtering and saved displays | Consolidate into normal explicit Add/Edit save; support multiple labels | Existing typed owner-selected evidence qualifies casual + sporty. Opening/accepting/renaming alone does not confirm AI suggestions. Existing old style authorities remain readable. |
| Separate contextual style review and extra style checkbox | Redundant active authority UI; old single-label API/readers still used historically | Remove from normal current forms | Explicit style selection/save already records reviewed evidence; no second confirmation or fabricated single-label event. |
| Primary exact colour / extracted RGB | Active: source evidence, colour-family projection, exact-hex requirements, pair colour evidence, display/history | Retain in collapsed details | Never rewritten by the new family selector. Existing extracted observations remain distinct. |
| Owner-confirmed colour family | New active explicit authority: named primary-colour requirements, applicable preferences/colour evidence and wardrobe named-colour filtering | Retain prominently | Owner confirms one of 14 supported families or Unknown without changing RGB/palette. No automatic backfill. |
| Secondary colour | Active: typed explicit attribute conditions/preferences, recorded colour description/history | Retain in optional details | Not independently weighted as a new compatibility rule. Unknown stays Unknown. |
| Palette and coverage | Active: existing automatic family qualification, palette-aware conditions/compatibility paths, source provenance/history | Retain in optional details | Coverage cannot be discarded safely. Family confirmation leaves palette bytes unchanged. |
| Pattern | Active: typed conditions/preferences, pair pattern relationships, wardrobe display, Reviewer confirmed facts | Retain, main form | Same pattern vocabulary and per-garment evidence binding. |
| Material | Active: explicit material requests/preferences; stored extraction and description evidence | Retain in optional details | Confirmed material does not establish comfort or performance; unconfirmed suggestions remain unqualified. |
| Visible silhouette | Active: typed requirements/preferences and existing compatibility evidence | Retain in optional details | No body-shape or physical-fit inference. Existing raw predictions retained. |
| Neckline | Active: exact supported named requirements/preferences | Retain in optional details for applicable categories | Hide for bottoms; retain stored values/history. A separate observed collar is not silently translated into a neckline enum. |
| Sleeve length | Active: exact requirements/preferences, applicable layering/activity-category observations | Retain in optional details for applicable categories | Hide for bottoms without clearing Student 1 raw output. |
| Colour temperature | Active supported typed attribute conditions/preferences; legacy colour paths | Retain in optional details | Not a new current ranking weight or universal harmony rule. |
| One dominant colour | Active supported typed conditions/preferences and colour evidence representation | Retain in optional details | Explicit boolean/Unknown; no default inference from a single hex. |
| Literal descriptive tags | Active literal conditions/preferences, wardrobe metadata; reserved suitability tags require separate handling | Retain in optional details | Editing ordinary tags preserves protected annotations; no arbitrary fashion inference. |
| Owner-declared occasion suitability | Active explicit restrictions in contextual admission/filtering; saved provenance | Retain under collapsed Occasion restrictions | Deny can block. Allow never waives another condition or verifies a dress code. |
| Owner-declared formality suitability | Active contextual declaration/restriction comparisons | Retain with occasion restrictions | Preserve explicit Deny/Unknown and conflicts; not proof of event compliance. |
| Wedding override | Legacy contextual authority with an active explicit-denial consumer | Show only when an existing override is stored; new choices use canonical restriction controls | Existing values remain editable/clearable; no migration or loss of genuine refusals. |
| Collared neckline observation | Active explicit construction requests; bounded contextual evidence and historical readers | Retain under collapsed Additional occasion evidence | Value-bound owner observation; distinct from neckline enum and event certification. |
| Tailored cut observation | Active explicit construction requirements and older bounded context readers | Retain in collapsed additional evidence | Do not substitute silhouette or guessed professional styling. |
| Structured shape observation | Active explicit construction requirements and older bounded context readers | Retain in collapsed additional evidence | No body effect or quality conclusion. |
| Dated condition observation / reviewed date | Active condition requirements, source provenance and legacy contextual evidence | Retain in collapsed additional evidence | Timestamp is an observation date, not a time-expiry policy or guarantee of present condition. |
| Current/withdraw appearance controls | Active owner authority and revocation | Retain alongside optional observations | Removing these would prevent correcting/withdrawing qualified facts. |
| Available/archive/favourite, search/filter/sort | Active retrieval, wardrobe eligibility, display and saved outfit operations | Retain | No eligibility or homepage sampler changes. |
| Candidate accept/reject/remove and final save | Active extraction-to-wardrobe confirmation and ownership | Retain | Merely accepting an item does not qualify untouched predicted style/colour facts. |
| Image selection, segmentation mask/crop, mirror/reconstruction and visualise | Indirectly required by Student 1 media/visualisation integration and garment identity | Retain | No Student 1 recognition/visualisation algorithm, model or device change. |
| Save/cancel and Unknown controls | Active optimistic revision, atomic mutation and uncertainty handling | Retain | No silent changes, reconfirmation loops or automatic source repair. |

No stored garment attribute was proven completely unused across all these
consumers. The removed items are duplicate confirmation controls, new creation
of a legacy override, and inapplicable bottom-garment input controls. Moving
active advanced fields into disclosures avoids sacrificing explicit requests.

### Source map

- UI: `frontend/components/GarmentDescriptionFields.tsx`,
  `ColourFamilyConfirmation.tsx`, `GarmentSuitabilityFields.tsx`,
  `frontend/app/wardrobe/page.tsx`, `frontend/app/extract/results/page.tsx`.
- Typed facts/options/updates: `frontend/lib/api.ts::DESCRIPTION_FIELDS`,
  `backend/app/domain/value_objects/garment_description_evidence.py`,
  `backend/app/application/wardrobe/description_projector.py`,
  `attribute_evidence_review.py`, `contextual_review.py`, `garment_tag_edit.py`.
- Registered consumers: `backend/app/application/recommendation/attribute_support.py`,
  `attribute_evidence_policy.py`, `practical_evidence.py`, `quality_context.py`,
  `quality_policy.py`, `category_assessment.py`,
  `backend/app/development/mixed_wardrobe/core.py` and `fashion.py` (shared active
  production algorithms despite their historical directory names).
- Registered source/history dispatch: `registered_recommendations.py`,
  `registered_recommendations_v11.py`, `registered_archive_resources.py` and
  `config/registered_pre_attribute_resources.v1.json`.
- Integration: `wardrobe_service.py`, `garment_processing/review_service.py`,
  `processing_job_service.py`, existing homepage and visualisation services.

## Final visible controls

Main Add/Edit details: garment name, category, style labels, pattern and a separate
colour-family confirmation. A style selection is confirmed by normal saving;
unchanged suggestions can be explicitly reviewed using ?Confirm these style
labels when I save?. This is optional, not a second compulsory confirmation.

?More garment details (optional)? is closed initially: exact primary/secondary
colours, palette/coverage, material, visible silhouette, applicable neckline and
sleeve length, temperature, dominance and literal tags. Occasion/formality
restrictions and additional owner observations remain collapsed. Candidate image
review and final saving remain in their original workflow.

## Evidence authority and compatibility

The new strict `owner-colour-family-1.0.0` action records owner, exact garment or
candidate identity, event, timestamp, category, preferred media, extracted primary
value and palette digest. It uses the existing atomic transaction and optimistic
revision. Candidate evidence transfers only through trusted final materialisation;
extractor-provided owner annotations are stripped at the integration boundary.
Mirrored registered attributes must match. Unknown, stale or malformed authority
cannot silently fall back to a positive named-colour guess. Exact-hex predicates
continue to inspect their existing source instead.

No schema removal or historical snapshot rewrite is performed. For garments with
no family action, old automatic projection remains unchanged. Explicit family
correction can change colour-derived compatibility evidence and therefore a
numerical result: this reflects a newly supplied fact, not a changed compatibility
formula, weight or colour-harmony policy. RGB and palette remain unchanged.
Registered source capture already binds the raw attributes used by the new
version; shared snapshot formats and old receipt digests were not changed.

## Verification and limitations

Verification completed on 3 December 2026:

| Check | Actual result / evidence |
|---|---|
| Relevant backend regressions | Initial run: 280 passed, 2 skipped, 2 verification-setup failures. The new history test used the wrong route; corrected to the actual authenticated `/chats/{chat_id}` endpoint. The archival test needed the existing private verification root. Neither required an application-policy correction. Original logs retained. |
| Final focused authority/API checks | 20 passed, 1 gated browser skip; strict revisions, binding, Unknown/staleness, candidate transfer, single/multi-style confirmation, unchanged context scoring and new-version history. |
| Archive/setup rerun | 25 passed, including the original hash-pinned archive and preservation of both activation/rollback selectors. No archival evidence rewritten. |
| Distinct latest backend outcomes across these runs | 292 passed, zero unresolved failures, 2 gated browser skips. Do not add overlapping suite totals. |
| Actual browser workflow | 1 passed through the ordinary Next proxy and authenticated disposable API: Add/Edit, explicit multi-style save, owner colour family, Unknown, collapsed optional fields, bottom applicability, persistence, preserved RGB/palette and candidate provenance. No interception or model execution in the final run. |
| TypeScript / production build | Both passed against final source. Generated build-directory tsconfig additions were removed after confirming no other configuration differences. |
| Historical live-data reader | All 100 completed records opened read-only with model loading forbidden. |
| Activation | Owned backend restart only; live authenticated capabilities verified Assistant 1.8.0 / selection 1.6.1, `attribute_cleanup_v1`, owner-colour-family 1.0.0, Reviewer 1.3.0 / 1.5.0 and matching 22-context/activity policies. Existing frontend process retained. |
| Data/configuration preservation | Live database byte hash and all 27 table counts unchanged. Only the intended ignored Assistant selector changed. Existing tags, models and source predictions retained. |

The two backend skips are explicitly gated browser entry points. The new cleanup
workflow was executed separately; the older occasion-category browser suite was
not rerun. Earlier browser-harness failures (fixture name, multipart interception,
and intercepted connection reset) are retained privately; the final normal-proxy
workflow passed. These are not recognition accuracy results.

Private evidence is under
`%LOCALAPPDATA%/SmartWardrobe/reviews/attribute_cleanup_20261203/`, including
`REGRESSION.xml`, `FOCUSED_FINAL.xml`, `RECOVERY.xml`, `VERIFICATION_SUMMARY.json`,
`BROWSER_DIRECT_PROXY/`, `BUILD_FINAL_SOURCE.log`,
`ALL_HISTORY_FINAL_SOURCE.json`, `AUTHENTICATED_ACTIVATION_01/RESULT.json` and
`PRESERVATION_FINAL.json`. Private sign-in tokens were held only in memory;
disposable browser traces also remain private.

The portable template defaults to `attribute_cleanup_v1`. An existing explicitly
selected older/rollback profile remains preserved by setup. To opt into the
cleanup on such an installation, set only
`SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=attribute_cleanup_v1` and restart the
owned backend after preserving local settings; do not change any other selector.

Disposable browser/API cases use retained NLP outputs and authored detector /
reconstruction doubles. They verify integration, not new recognition accuracy.
No NLP, garment or GPU model execution is part of this cleanup. Existing live
garments are never automatically relabelled. Reviewer photo confirmations remain
a separate authority; registered wardrobe editing cannot silently change a
previous Reviewer assessment.


The later [Edit Garment modal refinement](GARMENT_EDIT_MODAL.md) consolidates the
card-level controls described above. This cleanup record and its verification
remain the historical baseline; evidence semantics and active versions persist.
