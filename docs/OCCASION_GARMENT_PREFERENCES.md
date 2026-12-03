# Shared occasion garment preferences and exact garment clarification

## Scope and checkpoint

This is an additive consumer-profile extension. The immutable annotated tag
`smart-wardrobe-v1.7.1-pre-category-preferences` preserves
`e8fdbba91ac3e93876d55b9f051908859cdbdbc1`, including the verified Assistant
1.7.1 / selection 1.5.1 / explanation 1.0.1 and Reviewer 1.2.10 / 1.4.10.
The rollback instruction is **ROLLBACK SMART WARDROBE TO PRE-CATEGORY-PREFERENCES**;
see [the rollback runbook](NLP_SEMANTIC_FALLBACK_ROLLBACK.md).

There are still exactly 22 canonical occasions in `context_22_v2`. An activity
subtype is source evidence within `activity.sports_exercise`, not another
canonical occasion. No model, semantic threshold, garment fact, compatibility
weight, personalisation rule, homepage sampler or history-retention rule changes.

## Why trousers previously won

The read-only live wardrobe trace found only two eligible ranked combinations
for both supplied sports requests. Both had qualified sporty labels, hence R=1.
The trousers combination had slightly higher compatibility. Diversity breaks
total-score ties only, so it did not override that difference.

| Same wardrobe combination | Before R | After volleyball R | C, unchanged | P contribution | Before total | After volleyball total |
|---|---:|---:|---:|---:|---:|---:|
| Sporty short-sleeve top + sporty trousers | 1 | 9/10 | 177/272 | 0 | 993/1360 = 0.730147 | 4557/6800 = 0.670147 |
| Same top + sporty shorts | 1 | 1 | 167/272 | 0 | 983/1360 = 0.722794 | 983/1360 = 0.722794 |

P was Unknown, not a dislike; its numerical contribution was zero. After the
extension, shorts win for this volleyball request. The weights/cardio request
retains the original scores and trousers winner. Mandatory **black** shorts
still returns insufficient evidence in the real wardrobe: the qualified sporty
shorts were recorded grey, while the black shorts lacked qualified style
evidence. Neither record was changed or substituted.

These are source-record and ranking observations, not recognition accuracy,
physical sporting suitability or human fashion validation.

## Complete occasion audit

The existing style targets/ranges below are actual shared policy values, not
new dress-code claims. Ranges and contextual role behavior are preserved. `S`
means the source/role contract is covered by the retained 22-context regression;
`C` means the new category calculation and both consumer paths are exercised.
Full execution results are recorded below separately from these coverage labels.

| Canonical occasion | Existing target; allowed styles | New category/attribute default | Role/activity and justification | Decision / checks |
|---|---|---|---|---|
| ceremony.wedding | smart casual; smart casual | None | Ordinary guest assumption remains disclosed; specialised wedding roles remain refused. No universal shirt/trouser structure. | Retain; S |
| professional.job_interview | smart casual; smart casual | None | Candidate/interviewer optional, same provisional appearance convention. Employer instructions are unverified; one-piece outfits remain valid. | Retain; S |
| social.date | smart casual; casual, smart casual | None | No confirmed personal preference for a particular garment structure. | Retain; S |
| academic.presentation | smart casual; smart casual | None | Unspecified/presenter uses existing default; attendee permits casual and smart casual. Role does not justify compulsory shirt/trousers. | Retain; S |
| social.meal | smart casual; casual, smart casual | None | A meal does not establish venue formality or a clothing category. | Retain; S |
| travel.journey | casual; casual, smart casual | None | No verified weather, comfort, footwear or travel-equipment evidence. | Retain; S |
| everyday.academic_attendance | casual; casual, smart casual | None | Existing appearance range is sufficient; no institutional dress code inferred. | Retain; S |
| everyday.shopping | casual; casual, smart casual | None | Clothing structure is not determined by shopping. | Retain; S |
| everyday.casual_outing | casual; casual, smart casual | None | Broad outing; category prescription would be arbitrary. | Retain; S |
| academic.library_study | casual; casual, smart casual | None | No library-specific garment requirement is established. | Retain; S |
| academic.group_study | casual; casual, smart casual | None | Studying does not establish preferred category or garment length. | Retain; S |
| professional.office_day | smart casual; casual, smart casual | None | No employer-specific instructions; retain alternative garment structures. | Retain; S |
| professional.workplace_meeting | smart casual; casual, smart casual | None | Meeting appearance range retained; no invented organisational requirements. | Retain; S |
| social.birthday_gathering | casual; casual, smart casual | None | Party details and wearer taste do not justify a category default. | Retain; S |
| social.house_gathering | casual; casual, smart casual | None | No host instructions or universal home-gathering clothing rule. | Retain; S |
| leisure.cinema_outing | casual; casual, smart casual | None | No verified temperature/comfort basis for sleeve or layer preferences. | Retain; S |
| social.cafe_meetup | casual; casual, smart casual | None | Cafe setting alone supplies no dress code or category requirement. | Retain; S |
| leisure.city_sightseeing | casual; casual, smart casual | None | No inferred weather, physical endurance or footwear performance. | Retain; S |
| activity.sports_exercise | sporty; sporty | For explicit volleyball, badminton, running/jogging: short-sleeve upper and shorts. Upper may match canonical short_sleeve_top or a qualified short sleeve attribute. | Soft recreational appearance default requested by owner. Gym, weightlifting, general exercise keep shorts/trousers flexibility. Spectating/third-party activity does not establish participation. | Extend; S, C |
| leisure.outdoor_recreation | casual; casual, sporty | None | Picnic/outdoor appearance does not establish weather, protection, length or performance requirements. | Retain; S |
| social.festival_carnival | streetwear; casual, streetwear | None | No festival clothing structure or organiser dress code verified. | Retain; S |
| social.general_party | smart casual; casual, smart casual | None | Event name alone is insufficient for a stronger category preference. | Retain; S |

No other added category preference was justified by the available confirmed
attributes. Saved length/silhouette labels do not establish physical fit,
comfort or safe activity use. There are no gender-based preferences.

## Shared authority and activity evidence

Single pinned policy resource:
`backend/app/application/recommendation/config/occasion_garment_preferences.v1.json`,
version `occasion-garment-preferences-1.0.0`, SHA-256
`e48fbcb39d3b118d3f6a56614f3ad0f1cd6859acfad11cbd2a080a4858465281`.
`occasion_garment_preferences.py` is consumed by both features.

The Assistant's additive `semantic_category.py` retains the complete existing
compiler, MiniLM fallback, ownership and negation checks. Only then are supported
activity tokens outside clothing-condition spans recorded with original offsets.
MiniLM's general exercise classification never invents a particular sport.
Different named subtypes disable a specific default. Style-only/attribute-only
requests acquire neither an occasion nor an activity default.

The targeted genuine run exposed two existing Reviewer framing gaps: bare
`for volleyball/badminton` fell through to the older broad athletic adapter,
and the purpose-anchor test omitted the gerund in `for running`. The new
Reviewer profile accepts an explicit single named activity purpose in an owned
review question using its existing dependency graph. The shared assembler has
one opt-in anchor callback; earlier profiles do not use it. A deterministic
`source-bound-activity-purpose-1.0.0` record explicitly states that no semantic
model inference supplied that direct lexical decision. Complex activities still
use the unchanged guarded semantic path. Quotes, nonasserted purposes, foreign
possessors and spectator wording cannot acquire this direct purpose authority.
All original requirements and comparison scopes remain independently compiled.

## Exact relevance calculation and user precedence

Let S be the original independently qualified base-style relevance. If at least
one applicable, non-overridden upper/lower preference exists:

```
K = confirmed matching applicable members / applicable members
R = (4/5 × S) + (1/5 × K)
Total = (3/5 × R) + (1/5 × C) + (1/5 × P)
```

Unknown optional evidence earns no category match and remains Unknown in the
trace; it never qualifies a garment or causes a new admission filter. No
applicable member/default means R is unchanged. One-piece outfits receive no
structure preference or penalty. Scores stay in [0,1]. The 20% inner bound caps
the category influence at 12 percentage points of total score. With equivalent
preferred uppers, shorts versus trousers changes total by 6 percentage points.
This is a documented bounded design choice, not an empirically calibrated
fashion score. Stronger C/P can still select trousers.

Eligibility, structural validity and all mandatory filters run first. A mandatory
category/sleeve condition suppresses inferred defaults for its affected role,
including negated and combined conditions. An explicit optional request disables
all inferred category defaults conservatively; the existing bounded optional
promotion mechanism remains authoritative. An optional preference is still not
a mandatory guarantee. Other exact conditions, such as black shorts, never
permit a grey or trousers substitute.

The original style-only expandable pool retains its style-only meaning.
Compatibility, exact outfit feedback, personalisation and tie-only diversity
are unchanged. No fourth score component is introduced.

## Consumer feedback and garment-reference diagnosis

When applicable, Assistant explanations disclose the actual category preference,
e.g. “Shorts were preferred for recreational volleyball.” If trousers win, the
explanation permits them and states that the combination ranked higher; it does
not assert that shorts are unavailable without evidence.

Reviewer `review_feedback_v15.py` evaluates only confirmed outfit members. It
adds nonmandatory shared-category observations and a conditional, hypothetical
shorts option for confirmed sporty trousers when no explicit choice/restriction
blocks that advice. It neither ranks a wardrobe nor claims an owned replacement,
numerical fashion score, physical suitability or verified event compliance.
Unknown style/category evidence remains unresolved; casual labels are not
silently made sporty.

`review_reference_v2.py` diagnoses failures after the original exact binder
refuses. It does not silently rebind. It distinguishes category mismatch,
colour mismatch, generic/unknown category, unknown colour, multiple matches and
a missing garment. A unique confirmed plausible alternative may be asked about:

> The outfit contains a confirmed black shirt, but no confirmed black T-shirt.
> Did you mean the shirt?

Shirt, T-shirt and generic Top remain distinct. Existing descriptor matching,
same-item binding, required-count and source/confirmation protections remain.
An unresolved garment reference keeps a partial verdict and clarification ahead
of any whole-outfit occasion alignment; whole-outfit observations are labelled
as such. Conditional alternatives are not automatically accepted.

## Verification and activation evidence

Private evidence directory: `%LOCALAPPDATA%/SmartWardrobe/reviews/occasion_category_preferences_20261203`.
It contains the pre-edit checkpoint/config/database fingerprints, original and
updated read-only candidate traces, complete genuine CPU responses, retained
language, resource samples, corrected replay and exact controlled comparisons.
Private wardrobe IDs, access tokens, source snapshots and browser traces are
not public report attachments.

The frozen genuine check used 20 targeted requests and disposable garment facts:
**14/20**, Assistant **11/12**, Reviewer **3/8**. Preserve this original result.
Five Reviewer checks exposed the purpose-routing gaps above. The remaining
Assistant case correctly found no qualified sporty trousers in the prepared
fixture, so its expected selection was unsupported by that fixture. No model
retry was run. After adding qualified trousers only to the disposable replay
fixture and correcting the adapter, the **retained replay passed 20/20**.
That is a software replay result, not fresh model accuracy.

Genuine CPU admission: 8.356 GiB available RAM; model loading 29.40 s; request
execution 42.30 s; whole test 94.35 s. Minimum sampled available RAM 8.000 GiB;
maximum test-process working set 1.061 GiB. The original 8 GiB preload / 2 GiB
runtime floors and serialization were retained. No recognition/GPU inference ran.

Final verification on 3 December 2026:

| Evidence | Result | Method and limits |
|---|---|---|
| `REGRESSION.xml` / `REGRESSION.log` | 1,011 passed, 4 skipped, 1 failed | 1,016 relevant backend cases. The sole failure was the portable-setup assertion still expecting the deliberately superseded default. Its original failure is retained. Skips are explicit gated execution checks, not passes. |
| `HANDOFF.xml` / `HANDOFF.log` | 22 passed | Complete portable-handoff suite after updating the default assertion and adding independent pre-category rollback/retention preservation. No live configuration writes by these tests. |
| `FOCUSED.xml` / `FOCUSED.log` | 24 passed, 1 skipped | Final category/reference controls, retained CPU replay, 22-context source/role preservation, exact before/after candidate components and source-integrity checks. Browser is separately gated. |
| `FINAL_REPLAY_02/CORRECTED_REPLAY.json` | 20/20 retained replay | Same frozen language expectations; corrected adapter and explicitly completed disposable garment fixture. Not new inference. |
| `FINAL_REPLAY_02/CONTROLLED_RANKING.json` | 8 before/after decisions | Identical confirmed facts and C/P; volleyball, general weights/cardio, mandatory trousers, preferred trousers. Outer 60/20/20 unchanged. |
| `BROWSER_FINAL/BROWSER_RESULT.json` | 1 actual Chrome workflow passed | Owned disposable API and Next server, retained genuine NLP; visible Assistant default explanation; Shirt/Top/T-shirt clarification, editing revokes confirmation, exact correction, sporty trousers guidance and explicit requirement precedence. No extraction/analyse calls, no browser page errors. |
| `BUILD_FINAL.log`, `TSC_FINAL.log` | Production build and `tsc --noEmit` passed | Next 16.4.6; generated verification build-directory additions removed from tracked tsconfig only. |
| `ALL_HISTORY_PRE_ACTIVATION.json`, `ALL_HISTORY_POST_ACTIVATION.json` | 100/100 opened before and after | Read-only live historical readers; model execution explicitly forbidden. |
| `POST_ACTIVATION_PRESERVATION.private.json` | Exact database and all 27 table/schema hashes unchanged | 100 history conversations; integrity OK; zero foreign-key errors. No live recommendation, history deletion, outfit/rating mutation or garment change. |
| `AUTHENTICATED_ACTIVATION_01/RESULT.json` | Verified | Normal user sign-in; memory-only token; two read-only capability requests; generation/extraction blocked. Same 22 occasion IDs and context policy hash, shared category version/hash identical. |

The first browser run was invalidated by source changes during a transaction
(`Source changed during registered write` correctly refused persistence). A
second run exposed that the new explanation was only in collapsed evidence and
the overview copy rejected its new version. Both failures are retained; the
versioned overview now displays the concise category explanation. Final browser
verification ran after source stabilization. These were implementation/test
findings, not model retries or live wardrobe failures.

All previous readers and the history-retention implementation remain unchanged;
the pre-category resource manifest accepts only exact pinned historical resource
objects, with modified-object rejection tested. Student 1 algorithms, weights,
device settings, extraction, homepage sampling and compatibility policy source
have no changes in this work.

## Active local configuration

```dotenv
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=activity_category_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.3.0
SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=account_completed_100_v1
```

Authenticated runtime advertises interpreter `hybrid-semantic-intent-1.8.0`,
selection `registered-wardrobe-quality-1.6.0`, explanation
`recommendation-evidence-assessment-1.1.0`, Reviewer request
`outfit-review-request-1.3.0`, assessment
`active-review-request-feedback-1.5.0`. Shared context bundle remains
`context_22_v2`, category policy `occasion-garment-preferences-1.0.0`.
Only the first two local selectors changed. The global integrated context
selector remains `context_18_v1`; Student 1 admission remains
`monitored_desktop_v1`. The owned backend alone was restarted; the existing
frontend process was preserved. Portable setup has the new defaults but preserves
explicit older rollback selectors. No private environment or credentials are
included in this document.

## Remaining limits

The category preferences are owner-approved recreational appearance defaults,
not independently validated fashion or sports-performance rules. The 80/20
inner relevance split is bounded and explainable but not calibrated against
wearer judgments. No preferred category is guaranteed over sufficiently stronger
compatibility/personalisation. Explicit optional preferences use the existing
bounded mechanism and are not hard requirements.

Complex or uncertain activity wording may still need clarification; only
source-supported subtypes receive defaults. A direct bare-activity review query
uses deterministic purpose authority, not fabricated MiniLM evidence. Other
occasions intentionally retain their existing broader style conventions.
Unknown/unqualified garment facts and the real black-shorts evidence gap remain
Unknown; no record is relabelled to satisfy a test. The genuine initial failures
remain evidence, and no second genuine CPU batch was performed.

## Demonstration requests

These targeted demonstrations use the frozen original text and retained genuine
language after the above corrections; generated outfits use disposable facts.

| Request | Verified behavior |
|---|---|
| I'm going to play volleyball. | Source subtype volleyball; qualified shorts win in the equal-factor control and actual read-only wardrobe trace. |
| I'm going to play badminton. | Source subtype badminton; same soft policy. |
| I'm going running. / I'm going jogging. | Source subtype running; same soft policy. |
| I'm going somewhere to lift weights and do cardio. | General exercise; no strict shorts preference, unchanged ranking. |
| I'm going to play volleyball and I need trousers. | Exact mandatory trousers preserved, lower default suppressed. |
| I'm going to play volleyball and I would prefer trousers. | Explicit preference disables inferred defaults and uses existing optional policy. |
| I'm playing badminton and I need black shorts. | Black shorts only; controlled fixture can satisfy it, real wardrobe evidence gap remains a refusal. |
| I want to look sporty. / I need black trousers. | No invented activity subtype or category default. |
| Is this outfit suitable for volleyball? | Shared appearance/category observations; trousers permitted, hypothetical option conditional. |
| Is this outfit suitable for volleyball? I need trousers. | Required trousers respected; no suggestion to replace them for the category default. |
| Is my black T-shirt suitable for shopping? | Exact category/colour binding; black Shirt prompts category clarification, Top remains unresolved, exact T-shirt binds. |

The previous wedding, interview/presentation roles, inventory questions,
multi-label sporty admission and all historical version readers remain available.
History retention is still `account_completed_100_v1`; no additional live history
deletion or generation is used for this task's verification.
