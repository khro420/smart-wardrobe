# Manual UI corrections and bounded recommendation history

3 December 2026. Targeted correction of the reported live requests, not a new
occasion catalogue, recognition system or fashion-accuracy claim.

## Version boundary

| Component | Preserved baseline | Corrected profile |
|---|---|---|
| Assistant selector | `shared_occasion_v1` | `manual_corrections_v1` |
| Interpreter | 1.7.0 | 1.7.1 |
| Registered selection | 1.5.0 | 1.5.1 |
| Recommendation explanation | 1.0.0 | 1.0.1 |
| Reviewer request | 1.2.9 | 1.2.10 |
| Reviewer assessment | 1.4.9 | 1.4.10 |
| Shared bundle | `context_22_v2` | unchanged |
| History retention | no total cap | `account_completed_100_v1` |

The annotated `smart-wardrobe-v1.7.0-pre-manual-test-correction` checkpoint
preserves `f8c3708`. Earlier checkpoints and selectors remain available. The
global integrated `context_18_v1` setting is intentionally unchanged. No model,
threshold, style target, compatibility formula or exact 60/20/20 weight changed.

## Proven causes and corrections

| Issue | Evidence and cause | Targeted correction |
|---|---|---|
| Volleyball and lifting/cardio refused | Actual read-only eligible wardrobe has a qualified casual+sporty top. The sports branch bypassed existing set-valued style handling and fell back to a singleton-only resolver. | New explicitly versioned mapper permits a current qualified style set containing the existing sporty target. Explicit denies, unknown/stale/malformed evidence and mandatory conditions remain authoritative. No technical sports properties are required or inferred. |
| Black shorts | Sporty casual+sporty shorts have qualified **grey**, not black, colour evidence. Another black pair has missing qualified style evidence. | No relabelling or confirmation. Mandatory black shorts remains an honest missing-evidence outcome on this wardrobe. |
| Presentation and wedding generic explanation | Actual selected contextual member conditions passed with confirmed smart-casual styles. These role-default paths have no relative-ranking objective, so the explanation dispatcher emitted `context_requirements_only`. | Independently explain an exact confirmed shared-policy match when every selected base member supports it. Ranking/objectives/scores are unchanged. |
| Invisible wedding assumption | Guest assumption existed in structured interpretation, absent from the main explanation. | Carry the assumption into explanation metadata and visible copy. Explicit role remains unspecified unless stated. |
| Getting married gave interview/presentation role prompt | The wedding-specific self-marriage branch emitted the generic role-clarification refusal code. | Versioned source branch emits `semantic_specialised_wedding_role`; ordinary guest policy is not applied to bride/groom/bridesmaid attire. |
| Inventory question treated as obligation | The existing clause carried inventory-question metadata, but downstream natural wording still presented it as a clothing requirement. A broad determiner-to-garment prefix scan also captured `outfit contain a black`. | Use dependency noun-phrase boundaries, compile inventory objects with the existing typed comparator, and give presence questions whole-inventory scope. Present inventory truth separately from nonoptional requirements. |
| Generic mismatch advice | Confirmed style contrasts were available but advice only repeated the target. | Narrow deterministic hypothetical garment-type suggestion for an established smart-casual contrast, with exact garment/evidence/policy binding. It does not claim an owned replacement or guaranteed event compliance. |

The new source/compiler and Reviewer wrappers retain the frozen previous readers.
Exact pre-change registered resource identities are pinned in
`registered_pre_manual_resources.v1.json`; this is not blanket acceptance of
changed or foreign historical sources.

## Actual read-only wardrobe replay

These results use the actual unchanged registered wardrobe and retained genuine
dependency/NLI evidence. They are corrected software replays, not fresh NLP
accuracy or human fashion judgments.

| Request | Before | Corrected |
|---|---|---|
| I'm going to play volleyball. | Insufficient evidence | Selected; recorded sporty match |
| I'm going somewhere to lift weights and do cardio. | Insufficient evidence | Selected; recorded sporty match |
| I'm playing badminton and I need black shorts. | Insufficient evidence | Insufficient evidence; legitimate black/style evidence gap |
| I need black trousers. | Selected | Selected; requirements satisfied |
| I have a presentation tomorrow. | Selected; generic explanation | Selected; recorded smart-casual match |
| I'm attending a wedding. | Selected; guest assumption not prominent | Selected; smart-casual match and visible guest assumption |
| I'm joining a nuptial ceremony. | Selected; generic explanation | Same corrected guest convention disclosure |

Visible wedding disclosure: **"Ordinary guest attendance is assumed; you did not
state a guest role."** Special-attire refusal: **"Specialised wedding attire is
outside the supported guest policy. State any actual clothing instructions; no
guest role has been assumed."** Style matching establishes a recorded appearance
convention, not organiser dress-code compliance, comfort or safety.

## Inventory semantics and prioritisation

Shirt and T-shirt are distinct confirmed categories. Generic Top establishes
neither. Broad top queries use the existing upper-garment scope; a detected short
sleeve top is not silently confirmed as Shirt. Category and colour must match the
same item. Unknown material remains unresolved.

For the black-shirt/shopping question:

- Confirmed black Shirt: answer yes.
- Confirmed black T-shirt: answer no; explain the different confirmed category.
- Confirmed black Top: say the exact Shirt/T-shirt identity cannot be established.
- White Shirt plus black trousers: does not establish a black Shirt.

An absent inventory item does not request a clothing change. A genuine "I need
to wear a black shirt" remains a mandatory condition, with conflict/unresolved
priority over an otherwise positive occasion observation. Unresolved real
modifiers and unsupported requirements are not removed. No scores are generated.

## Retention and data preservation

See [the retention contract, dependencies and recovery procedure](RECOMMENDATION_HISTORY_RETENTION.md).
Initial private read-only impact: one account, 128 completed records, 28 excess.
A consistent private SQLite backup and separate recovery copy passed integrity
checks. All 90 signed historical records restored without model execution before
activation. No live cleanup was used as a test. Private source facts, credentials,
history text and backups are not committed.

## Verification and activation evidence

Evidence is retained privately under the dated `manual_ui_corrections_20261203`
research directory. The first focused correction run recorded four fixture errors
(missing confirmation digest and conflicting snapshots under the same garment
ID); after fixing only those fixtures, 10/10 passed. The initial retention SQL
run passed 15/15. Additional transaction, API, visualisation-reference, real NLP,
browser and final regression results must be read with their method labels.
Historical failed runs remain retained; corrected replays are not fresh accuracy.

Final verification and activation results are recorded below.

## Configuration and rollback

After successful verification, the corrected local selectors are:

```dotenv
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=manual_corrections_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.10
SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=account_completed_100_v1
```

Portable setup supplies these for new installations and preserves explicit older
selectors. Restart only the owned backend, then verify authenticated capability
versions and the unchanged 22-context catalogue. No frontend redesign is needed.
`ROLLBACK SMART WARDROBE TO PRE-MANUAL-TEST-CORRECTION` is registered in `AGENTS.md`
and the [existing rollback runbook](NLP_SEMANTIC_FALLBACK_ROLLBACK.md). Selectors
can roll back independently; retain additive signed-history readers and schema.
Application rollback does not restore permanently deleted history.

## Limitations

This is bounded saved-attribute reasoning, not verified fashion expertise or
sporting performance. Missing black-short style evidence cannot be filled by
visual assumption. Special wedding attire still needs actual clothing
instructions. Generic categories cannot prove finer garment identity. Hypothetical
suggestions are not wardrobe availability checks. Tests with authored fixtures
establish software behaviour, not human fashion approval or general accuracy.

## Targeted genuine CPU result and corrected replay

One frozen batch ran with the existing spaCy and MiniLM models on CPU.
Preload admission was 8.2514 GiB; model load took 6.637 s and the 39-request
execution took 129.510 s. Continuous available RAM never fell below 7.797 GiB;
peak validation-process RSS was 1.092 GiB. No runtime-floor violation, GPU
recognition or live data mutation occurred. These are targeted development
checks, not independent generalization or fashion-accuracy measurements.

Original genuine outcome: **37/39** (Assistant 22/22, Reviewer 15/17).
The two failures remain preserved. After source corrections, the **same retained
traces and unchanged expectations replayed 39/39**; no second model batch ran.

| ID | Input | Genuine result | Corrected replay |
|---|---|---|---|
| A01 | I'm going to play volleyball. | Pass | Pass |
| A02 | I'm going somewhere to lift weights and do cardio. | Pass | Pass |
| A03 | I'm playing badminton and I need black shorts. | Pass | Pass |
| A04 | I have a presentation tomorrow. | Pass | Pass |
| A05 | I'm attending a wedding. | Pass | Pass |
| A06 | I'm joining a nuptial ceremony. | Pass | Pass |
| A07 | I'm getting married tomorrow. | Pass | Pass |
| A08 | I'm the groom at my wedding. | Pass | Pass |
| A09 | I'm attending a wedding as a bridesmaid. | Pass | Pass |
| A10 | I'm attending a wedding as a guest. | Pass | Pass |
| A11 | I'm attending a job interview. | Pass | Pass |
| A12 | I'm attending an employment screening and I need black trousers. | Pass | Pass |
| A13 | I'm going for a picnic. | Pass | Pass |
| A14 | I'm attending a music festival. | Pass | Pass |
| A15 | I'm going to a party. | Pass | Pass |
| A16 | I'm heading out for some retail therapy. | Pass | Pass |
| A17 | I want a casual outfit without jeans. | Pass | Pass |
| A18 | I need black trousers. | Pass | Pass |
| A19 | My friend is attending a wedding, but I need a black shirt. | Pass | Pass |
| A20 | I'm going to watch a football match. | Pass | Pass |
| A21 | I want a black top, but it must not be black. | Pass | Pass |
| A22 | Buy me a new shirt. | Pass | Pass |
| R01 | Is this outfit suitable for a job interview? | Pass | Pass |
| R02 | Could this outfit work for an employment screening? I need black trousers. | Pass | Pass |
| R03 | Is this outfit suitable for a presentation? | Pass | Pass |
| R04 | Would this outfit work for a nuptial ceremony? | Pass | Pass |
| R05 | Is this outfit suitable for some retail therapy? | Pass | Pass |
| R06 | Is this outfit suitable for lifting weights and doing cardio? | Pass | Pass |
| R07 | Is this outfit suitable for a picnic? | Pass | Pass |
| R08 | Is this outfit suitable for a music festival? | Pass | Pass |
| R09 | Does this outfit contain a black shirt suitable for shopping? | Pass | Pass |
| R10 | Does this outfit contain a black T-shirt? | Pass | Pass |
| R11 | Am I wearing a black top? | Pass | Pass |
| R12 | Does this outfit include black trousers? | Fail | Pass |
| R13 | I need to wear a black shirt. | Pass | Pass |
| R14 | Is my black T-shirt suitable for shopping? | Fail | Pass |
| R15 | Does this outfit contain a white shirt? | Pass | Pass |
| R16 | Does this outfit contain a black shirt suitable for shopping? | Pass | Pass |
| R17 | Does this outfit contain a black shirt suitable for shopping? | Pass | Pass |

R12 (`include black trousers`) exposed a singular-lemma check bypassing the
existing taxonomy span matcher. The correction reuses that matcher, preserving
category meanings and same-item attribute binding. R14 (`my black T-shirt ...
shopping`) exposed occasion framing limited to whole-outfit subjects. The
correction permits a directly owned garment subject, preserving foreign-owner,
negation, unsupported-requirement and source-span checks. Neither is a
sentence-specific substitution.

## Final verification and local activation

**Activated locally and authenticated live verification completed on 3 December
2026.** Assistant `hybrid-semantic-intent-1.7.1` / selection
`registered-wardrobe-quality-1.5.1`; Reviewer request
`outfit-review-request-1.2.10` / assessment
`active-review-request-feedback-1.4.10`. Both expose the same 22 occasion IDs,
`context_22_v2` and policy SHA256
`c889d1117d0efc35fe35c388582d690154433405c15a2ac7b865628be0032738`.
The normal sign-in token was held in memory, never written to evidence. The two
live capability checks were GET requests; no live generation/extraction ran.

| Verification | Recorded result | Method / qualification |
|---|---|---|
| Genuine targeted CPU batch | 37/39; Assistant 22/22, Reviewer 15/17 | Existing real spaCy/MiniLM; original failures preserved, no automatic retry |
| Corrected complete request-to-assessment replay | 39/39 | Same genuine traces and unchanged frozen expectations; **not new model accuracy** |
| Broad related backend run | 1,475 passed, 10 gated skips, 3 stale legacy-test assertions failed; 0 errors (2,314.63 s) | Retained language, mocks and disposable SQL/API; original result retained |
| Three stale historical contract assertions | 3/3 passed after correcting assertions (194.12 s) | Runtime behavior unchanged; see explanation below |
| Full affected Reviewer/transport/retention rerun | 812 passed, 4 gated skips, 0 failures/errors (308.50 s) | Includes final inventory clarification wording; overlaps the broad suite, do not add counts as distinct tests |
| Actual browser release | 2 passed, no retries (53.34 s browser execution) | Chrome/Next and authenticated disposable API; retained NLP; one explicitly mocked emptied-page response |
| TypeScript / production build | Passed | Release duplicate-message-key error was corrected; original failed log retained |
| Existing live history, pre-activation | 128/128 opened; all 90 signed histories verified | Read-only, model execution forbidden |
| Existing live history, post-activation | 100/100 opened | Read-only, model execution forbidden |
| Database preservation | 17 protected tables unchanged; retained history rows/receipts and idempotency submissions unchanged | Compared with consistent private backup; integrity OK, zero FK violations |
| Live activation | Health/frontend 200; protected unauthenticated APIs 401; authenticated capabilities match | Only owned backend restarted; existing frontend process preserved |

The broad run captured the source before the final inventory clarification text
fix; that one Reviewer file was the only runtime source difference, and its
entire affected scope was rerun afterward. Do not represent the broad run as a
single all-green execution of the final tree. The ten broad skips are explicit
model/browser/private-source opt-ins; the separately authorized targeted real
NLP and browser evidence above must not be confused with those skipped tests.

The three additional old development tests expected executable development
history display shapes and a 409 on recovering a completed fixture receipt via
the integrated route. The **pre-change checkpoint `f8c3708` already** used the
read-only `historical_development` envelope and route-independent completed
fixture recovery. Only their stale assertions were aligned with that existing
contract. The rerun additionally verifies original saved decisions/provenance,
read-only restoration and absence of executable history continuations. Changed
request/ownership conflicts and rollback checks remain. No frozen NLP expected
outcomes, source garment fixtures or historical results were changed to pass.

Screenshot inspection also caught an inherited inventory clarification calling
the query a requirement and blaming colour when the exact category was unknown.
The final version omits that duplicate requirement clarification while retaining
the accurate inventory dimension/verdict, unknown category, evidence references
and any genuine occasion-style clarification. The release browser explicitly
checks the misleading requirement text is absent.

### Actual history impact

Normal owned-backend startup activated the approved FIFO policy: **128 -> 100**,
removing exactly the 28 oldest completed conversations across the account.
Those 28 were legacy integrated records, with no visualisation references.
All 90 signed historical records were in the retained set. The retained rows,
provenance, signatures and snapshots are unchanged. Pruned links are unavailable;
no garments, images, saved outfits, ratings/preferences, users, wearer profiles
or experimental evidence files were removed. Minimal independent idempotency and
diversity information remains as documented, not full hidden history.

The private pre-retention SQLite backup and separately opened recovery copy both
passed integrity checks; backup/configuration hashes and per-table comparisons
are retained outside Git. Only the three listed local selectors changed. The
global context bundle, token secret, Student 1 settings, models, resource floors,
60/20/20 weights, compatibility, homepage sampling and preference policies were
preserved. Recovery requires the documented separate review; rollback does not
restore deleted history automatically.
