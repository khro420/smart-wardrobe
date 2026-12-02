# Outfit Assistant 1.5.1 manual-test correction

## Scope and preserved checkpoints

This corrects interpreter 1.5.0 / registered selection 1.3.0 without changing
Student 1, Reviewer, the 18-context ontology, models, wardrobe data, scoring,
compatibility, personalization, alternatives or homepage/history behavior.

| Annotated immutable checkpoint | Commit | Profile |
|---|---|---|
| `smart-wardrobe-pre-active-minilm-v1` | `88bef0fefc7d09294e82060de46bb5d97b9b38fe` | `stable_source_v1`; interpreter 1.4.5 |
| `smart-wardrobe-active-minilm-v1.5.0-pre-correction` | `aa6400001e0c653283d0356f0d3a946499b9172e` | `active_minilm_v1`; interpreter 1.5.0 |

The corrected version is **hybrid-semantic-intent-1.5.1**, selection
**registered-wardrobe-quality-1.3.1**, explicitly selected with
`SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=active_minilm_v2`.
The original kernels remain unchanged and both historical readers remain
available. The v5 reader has only an exact archive-resource compatibility import
change because dispatch source bytes contribute to saved resource identities.
No historical records or signatures are rewritten.

## Proven causes and corrections

| Issue | Observed evidence | Correction / remaining boundary |
|---|---|---|
| Retail-therapy variations | MiniLM ranked shopping first. With friends: entailment−neutral 1.751, entailment−contradiction 5.709, gap 1.526. The cotton clause projection ended in dangling `and`; its gap was 1.999. Both failed the old 2.301 gap. The mall control had stronger separation and passed. | Source-only projections remove a separately bound clothing clause's connector and optionally project an activity without a companion adjunct. Complete activity evidence must support the same context. Original mandatory cotton requirement stays in the typed garment graph. |
| Cinema / big screen | A deterministic `film` cue selected cinema, but `out`, `big`, and `screen` were not covered. The previous resolver never ran NLI for an already-known context. | Only a known activity that fails content coverage can request semantic scope verification. Clothing/operators retain their original refusals. Here NLI still does not provide sufficient entailment; the UI specifically asks whether the venue is a cinema. No cinema venue is invented. |
| Casual outfit without jeans | Both stable 1.4.5 and 1.5.0 refused. The outfit-style parser applied a clause-wide negative-marker check to `without jeans`. | Compose separately source-bound outfit-style and nominal-exclusion groups using the existing typed algebra. `all_selected/all_present(style=casual)` and `lower/none(category=trousers AND material contains denim)` remain distinct. No new style scoring or garment rule. |
| Role-free employment screening | Previous best interview score: entailment−neutral 0.765, below 0.860; gap 2.181, below 2.301. Adding candidate increased both. | A clearer interview hypothesis is calibrated and then independently role-checked. The role-free source now receives candidate/interviewer clarification. Medical screening remains unresolved context, not an invented interview role. |
| Friend's wedding | Both old compilers executed `ceremony.wedding` with the user's black-shirt condition. Event keywords were gathered globally and a third-party host could be covered without proving user participation. | Explicit subject/dependency ownership; only a separate non-clothing third-party clause beside a positive self-owned clothing request can be background. Its original spans remain recorded. The user's context is `none`; black shirt remains mandatory. Other actors, object-controlled activities, quotations, negation and hypotheticals retain refusal/clarification. |

The changes are implemented in `semantic_corrected.py`,
`semantic_corrected_source.py`, `semantic_context_scope.py`,
`semantic_corrected_garments.py`, two versioned hypothesis/policy JSON files,
and `registered_recommendations_v6.py`. The additional version is necessary to
preserve prior signed interpretation semantics, not a second user workflow.

## Model evidence and calibration

No model was downloaded or replaced. CPU MiniLM revision
`b95119ce93d3e065de6214e38cd4a97b0f2f2c6d`, spaCy 3.8.18 and
`en_core_web_sm` 3.8.0 remain unchanged. Actual labels are contradiction 0,
entailment 1, neutral 2. Token length is checked without silent truncation.

Calibration evaluated the retained 36 development cases, six reported
development cases and eight additional refusal controls. A trial shopping
hypothesis performed worse and was discarded; the original shopping hypothesis
was restored. Final cinema and interview hypotheses are:

* `Someone is watching a film at a movie theater.`
* `Someone is attending or conducting a job interview.`

The two original absolute evidence floors remain **0.8596328496932983** for
entailment−neutral and **2.1221579909324646** for entailment−contradiction.
The context-separation cutoff was **recalibrated**, not left unchanged:
**2.3011453300714493 → 1.6028280407190323**. The selection rule fixed the two
absolute floors and chose the largest observed gap retaining the maximum
correct eligible calibration contexts without accepting a wrong context.
Fifteen eligible development contexts met that rule. Calibration used no
held-out outputs; it is not an accuracy estimate or a probability calibration.

Source ownership was separately repaired after calibration exposed a helper's
activity being mistaken for the helper's own participation. Those source
eligibility corrections were checked using genuine retained dependencies, then
tested in the complete final model run. Counterfactual removal of classmates
does not veto an otherwise strong complete group-study statement. For extension
of a known weak cue, such as friends covering unsupported sport, the
participant-free activity must still agree and not contradict the context.

Every executable semantic proposal retains source spans, all score observations,
decision, source/model/compiler/policy identities and HMAC binding. Independent
typed validation rechecks these without repeating NLI. MiniLM does not assign
roles, attributes or clothing evidence. No requirement is satisfied by a model
guess about the wardrobe.

## All supplied request results

The attachment says 19 requests but contains **20 distinct request inputs**,
after deduplicating the repeated candidate control and excluding quoted UI
responses. All 20 were exercised under all three compilers.

`S` = original 1.4.5; `B` = before-correction 1.5.0; `C` = corrected 1.5.1.
`Clarify` includes the existing API's non-executable `UnsupportedRequest`
outcome with a clarification reason. `Selected` below means sufficient-evidence
**disposable controlled garments**, not a promise about the real wardrobe.

| ID / exact input | S | B | C interpretation / controlled HTTP outcome |
|---|---|---|---|
| M01: I'm heading out for some retail therapy with my friends. | Clarify | Clarify | Shopping; Selected |
| M02: I'm heading out for some retail therapy and I want a cotton top. | Clarify | Clarify | Shopping + mandatory cotton upper; Selected |
| M03: I'm heading to the mall for some retail therapy. | Clarify | Shopping | Shopping; Selected |
| M04: I'm heading out to watch a film on the big screen. | Refuse coverage | Refuse coverage | Specific cinema/venue clarification; no recommendation |
| M05: I want a casual outfit without jeans. | Refuse style scope | Refuse style scope | Casual outfit + same-member jeans exclusion; Selected |
| M06: I'm attending an employment screening. | Clarify context | Clarify context | Specific candidate/interviewer clarification; no recommendation |
| M07: I'm attending an employment screening as a candidate. | Clarify | Interview/candidate | Interview/candidate; Selected |
| M08: My friend is attending a wedding, but I need a black shirt. | **Wrong wedding** | **Wrong wedding** | No user occasion; mandatory black shirt; Selected |
| M09: I'm joining a nuptial ceremony as a guest, but I don't want to wear jeans. | Clarify | Wedding/guest + exclusion | Preserved; Selected |
| M10: I'm gathering with classmates to finish our coursework together, and I want a short-sleeved shirt. | Clarify | Group study + short sleeve | Preserved; Selected |
| M11: I want a black cotton shirt and blue trousers. | Attribute-only | Attribute-only | Same upper black AND cotton; separate blue trousers; Selected |
| M12: I'm joining a nuptial ceremony as a guest. | Clarify | Wedding/guest | Preserved; Selected |
| M13: I'm gathering with classmates to finish our coursework together. | Clarify | Group study | Preserved; Selected |
| M14: I'm attending an employment screening as a candidate and I need black trousers. | Clarify | Interview/candidate + black trousers | Preserved; Selected |
| M15: I need black trousers. | Attribute-only | Attribute-only | Preserved; Selected |
| M16: I'm going shopping with my friends. | Shopping | Shopping | Preserved; Selected |
| M17: I'm going to play tennis with my friends. | Refuse | Refuse | Refuse; no executable context |
| M18: Buy me a new black shirt. | Refuse purchase | Refuse purchase | Preserved refusal |
| M19: I'm going somewhere with someone. | Clarify | Clarify | Preserved clarification |
| M20: I want a black top, but it must not be black. | Refuse | Refuse | Preserved contradictory/operator refusal |

Per-case private evidence includes original text, actual dependency annotations,
MiniLM invocation/scores, rule and executable context, role, mandatory groups,
source identities, timing and outcome. Model-free regression fixtures retain
only language/control evidence, not wardrobe data, credentials or signatures.

## Clothing-evidence investigation

A SQLite read-only backup captured the actual configured default wearer's
eligible registered source before correction. Live data was not edited.
It contained **22 eligible garments**: all categories known, **12** usable primary
colours (4 black, 8 grey), **0 qualified material fields**, **0 qualified sleeve
fields**, and 15 known style fields. Other named-colour fields were unrecognized
or stale; no blue family was currently qualified. Raw suggestions or a plausible
hex swatch were not promoted to confirmed evidence.

| Request | Actual source/filter outcome | Interpretation / evidence conclusion |
|---|---|---|
| M09, wedding without jeans | 405 structural candidates: 0 passed, 0 failed, 405 Unknown | Correct `none(trousers AND denim)` exclusion. No qualified material facts to establish non-denim for trousers; contextual style evidence also remains incomplete. Known different categories need no invented denim fact. |
| M10, group study + short-sleeved shirt | 405 candidates: 0 passed, 0 failed, 405 Unknown | Correct category alternatives `long_sleeve_top/short_sleeve_top` AND explicit short sleeve on the same upper. Category alone does not confirm fine sleeve evidence. |
| M11, black cotton shirt + blue trousers | 405 candidates: 365 failed, 40 Unknown, 0 passed | Correct same-shirt colour/material conjunction and separate lower colour. No qualified cotton and no qualified blue lower currently establish the full request. |

`jeans` is the existing **trousers AND denim** language contract, not a newly
added category. `shirt` retains the existing two top categories; an explicit
short-sleeve modifier is a separate supported predicate. Tests prove known
non-trousers pass the jeans exclusion, confirmed denim trousers fail, unknown
trouser material stays Unknown, and facts cannot be borrowed across garments.

The controlled API evaluation supplied category, material, sleeve and colour
facts through authenticated disposable garment edits. It separately supplied
the existing contextual style confirmation (a B0 style value alone is not that
confirmation). All three interpreters used the same controls. Every accepted
interpretation then produced a valid recommendation: 4/20 stable, 11/20 before,
14/20 corrected; the remaining outcomes were non-executable language refusals.
These are functional controls, not human fashion judgments or live inventory.

## Complete model evaluation and qualifications

| Dataset | Stable 1.4.5 | Before 1.5.0 | Corrected 1.5.1 |
|---|---:|---:|---:|
| 20 supplied requests | 8/20 | 15/20 | **19/20** |
| Complete original 42-case rerun | 32/42 | 39/42 | **39/42** |
| 22 new prospectively frozen held-out requests | 11/22 | 14/22 | **21/22** |

Scores assess expected interpretation and safe refusal/clarification, not outfit
availability. Mandatory values and roles were checked separately. No refusal
control became an executable recommendation and no required predicate was
discarded. The new held-out set included first/third-party occasions, helping
another person, medical screening, sports, quotations, hypotheticals, competing
occasions, contradictions, style/exclusion combinations and same-garment logic.
These were agent-authored, not independent human judgments.

The historical original **32/42 and 38/42** remain unchanged. The current 1.5.0
checkpoint already contains the previous tennis safety correction, explaining
its new 39/42 rerun. The three old picturehouse/office paraphrases remain
unresolved in the corrected run. The new held-out failure is an unnecessary
clarification of “I'm spending the afternoon browsing stores with my sister.”
The supplied cinema sentence also remains a conservative clarification, not a
successful automatic cinema interpretation. Explicit movie-theatre wording
passed the new held-out check. Do not present these results as general NLP or
fashion accuracy.

Original interrupted records are retained. Harness corrections covered empty
input preprocessing and a module/counter variable-name collision affecting the
pre-correction comparator. Its failed comparator entries are **infrastructure
errors**, not language errors. The comparator was recovered separately against
the same frozen requests, model identity and dependency evidence. Corrected
development replays, original-case retests and new held-out outcomes are kept
separate. Expectations were never edited to match observed outputs.

## Verification and operational boundary

Evidence is private under `reviews/active_minilm_correction_20261202`:
`DIAGNOSIS_*`, calibration freezes/raw outputs, `RELEASE_VERIFICATION_*`,
`BEFORE_COMPARATOR_*`, `CONSOLIDATED_RESULTS.private.json`, read-only wardrobe
audits, controlled API outputs, regression XML/logs and browser traces.

The complete 63-case release verification (20 manual, 42 original, one medical
screening refusal recheck) had zero source changes during execution. Model
loading took **9.651 s**, total **29.019 s**, corrected per-request median
**0.123 s**, minimum available RAM **9.196 GiB**, peak process working set
**0.970 GiB**, no runtime-floor violations. The same 8 GiB preload / 2 GiB
runtime RAM guards remain active; all pretrained execution was CPU-only.
These are development measurements, not NFR-02 acceptance or responsiveness
measurements. No model extraction, downloads or GPU inference ran.

The original regression failure in the historical mixed-development test was
traced to mismatched fixture database/media configuration, followed by an
obsolete expectation that historical display retained active continuation
metadata. The fixture now binds the same authority on both sides; the assertion
still requires successful reading, identical signed provenance, score and full
decision, correct historical scope and no continuation authority. Production
history code is unchanged. Signatures/ownership checks were not relaxed.

Browser preparation failures are also preserved: missing sufficient fixture
style evidence, a second Next server attempting the consumer's build directory,
an early rating assertion while “Saving” was visible, and a test attempting a
new request without the real New Chat action. These are not model-accuracy
failures. Verification uses an isolated build directory, actual response waits
and the existing New Chat workflow, without changing the consumer UI.

Final verification on 2026-12-02:

| Check | Actual result |
|---|---|
| Full affected backend suite | **261 passed, 2 skipped**, one existing Starlette/httpx deprecation warning; `FINAL_COMPLETE_REGRESSIONS.xml` |
| Guard/setup subset after final setup changes | **96 passed**; overlaps the full suite and is not added to its count |
| All manual requests through identical registered controls | **60 HTTP checks passed**, embedded in three parameterized tests; final full suite also reran them |
| Genuine CPU-NLP + registered API + actual Chrome/Next | **Passed**, `BROWSER_07.xml`; one Playwright test passed with zero global/teardown errors |
| Frontend | Final TypeScript check and production build passed; build used an isolated directory and generated tsconfig changes were removed |
| Authenticated live activation | Owner's normal interactive sign-in; account, recommendation capabilities and Reviewer capabilities HTTP 200; Assistant visible |
| Actual active versions | **1.5.1 / registered selection 1.3.1**, `active_minilm_v2` |
| Live historical records | Eight sampled real saved records restored read-only across selection 1.1.0, 1.2.0, 1.2.1 and 1.3.0; no models or generation |
| Preservation | Database SHA256 unchanged; original language kernels byte-identical; Student 1 unchanged; only the ignored semantic activation setting changed |

The two skips are explicit opt-ins: the genuine model/browser integration was
separately run and passed; the older private live-copy browser case was not
automatically executed. No failing test was skipped to obtain the final result.
The earlier failed runs remain retained, including a setup assertion running
across a configuration edit, a clarification locator matching hidden details,
and a successful functional browser test whose runner subsequently failed on an
in-flight Reviewer route callback. Final browser verification explicitly waits
for that response and drains callbacks; it does not suppress route errors.

The last genuine integration loaded models in **6.969 s**. Chrome functional
checks took **60.645 s**; the enclosing fixture/setup/API/browser test took
**114.63 s**. Minimum sampled available RAM **7.253 GiB**, peak Python working
set **1.130 GiB**, zero runtime-floor violations. The lower runtime availability
occurred after guarded model admission and browser startup; the 8 GiB preload
floor was not lowered. Browser checks included neutral-to-Like persistence,
alternatives, read-only history with no generation, retail therapy plus cotton,
casual style plus jeans exclusion, third-party ownership, the two specific
clarifications and Reviewer capability loading.

Only the owned backend was restarted. The existing frontend process was
preserved, the temporary verification frontend was cleaned up, and live
authenticated verification generated no new recommendation or garment result.
Only read-only capabilities and interface access were checked against the live
account; generated recommendations used disposable registered test data.

## Recovery and demonstration boundary

Use the [rollback runbook](NLP_SEMANTIC_FALLBACK_ROLLBACK.md). Configuration-only
rollback preserves all data and historical readers. Explicit stable or
pre-correction selectors remain preserved by subsequent setup runs.

**ROLLBACK SMART WARDROBE NLP TO PRE-ACTIVE-MINILM V1**

For presentations, the measured language controls include retail therapy with
friends, explicit employment screening as candidate, group coursework with
classmates, casual style without jeans, and a third-party wedding beside the
user's black-shirt request. Show occasion/role and required facts independently
of whether the real wardrobe can satisfy them. Cotton/sleeve/blue requests
must not be advertised as reliable live outfit demos without those genuinely
confirmed facts. The supplied cinema wording is a clarification demo.
