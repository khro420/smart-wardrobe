# Shared occasion policy and optional contextual roles

This report preserves the 1.7.0 / 1.5.0 and 1.2.9 / 1.4.9 upgrade evidence.
The subsequent targeted correction versions and current activation status are
documented in [Manual UI test corrections](MANUAL_UI_TEST_CORRECTIONS.md);
the shared 22-context policy itself is unchanged.

Implementation and evidence report, 3 December 2026. This is a local upgrade of
both consumer features, not a new recognition model or fashion-accuracy claim.

## Version boundary and recovery

| Component | Preserved baseline | New explicit activation |
|---|---|---|
| Assistant profile | `occasion_expansion_v1` | `shared_occasion_v1` |
| Assistant interpreter | `hybrid-semantic-intent-1.6.0` | `hybrid-semantic-intent-1.7.0` |
| Registered selection | `registered-wardrobe-quality-1.4.0` | `registered-wardrobe-quality-1.5.0` |
| Reviewer request | `outfit-review-request-1.2.8` | `outfit-review-request-1.2.9` |
| Reviewer assessment | `active-review-request-feedback-1.4.8` | `active-review-request-feedback-1.4.9` |
| Shared occasion bundle | Assistant `context_22_v1`, separate Reviewer rules | `context_22_v2` |
| Appearance policy / objectives | 2.0.0 | 2.1.0 |

The annotated `smart-wardrobe-v1.6.0-pre-shared-occasion-policy` checkpoint remains
`02516b7117c858a484687cdfc7ffa90a61206c3a`. Its configuration and database digest
were captured before editing. The unchanged global `context_18_v1` setting still
supports existing integrated paths; the new registered selector supplies its
own 22-context bundle. Do not replace that global setting with `context_22_v2`.

Activation status: **Activated locally and authenticated live capability verification completed on 3 December 2026. Both consumer APIs, the shared bundle/catalogue and the owned backend runtime selectors match the intended upgrade.**

New installations receive these portable defaults; an existing explicitly selected
profile is preserved by setup, so opting an existing checkout in requires these
two entries in its ignored `backend/.env` and an owned backend-only restart:

```dotenv
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=shared_occasion_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.9
```

The two consumer selectors can be rolled back independently. The unconfigured
Reviewer code default remains 1.2.8 deliberately; portable setup explicitly
selects 1.2.9 and preserves an existing valid rollback selection. A capabilities
`historical_request_override` flag reports a non-default selector; it does not
mean the selected new consumer is a historical-only reader.

All commands retain their original meaning:

- `ROLLBACK SMART WARDROBE NLP TO PRE-ACTIVE-MINILM V1`:
  tag `smart-wardrobe-pre-active-minilm-v1`, commit
  `88bef0fefc7d09294e82060de46bb5d97b9b38fe`, original 1.4.5 profile.
- `ROLLBACK SMART WARDROBE TO PRE-OCCASION-EXPANSION`:
  tag `smart-wardrobe-v1.5.1-pre-occasion-expansion`, commit
  `eb51ee4b0a47667ec96d8c52b055019a63c6fd85`, 1.5.1 / selection 1.3.1.
- `ROLLBACK SMART WARDROBE TO PRE-SHARED-OCCASION-POLICY`:
  checkpoint above, Assistant 1.6.0 / selection 1.4.0 and Reviewer 1.2.8 / 1.4.8.

The additional `smart-wardrobe-active-minilm-v1.5.0-pre-correction` tag remains
`aa6400001e0c653283d0356f0d3a946499b9172e`. Never move tags, reset the tree,
remove additive readers or replace user data. Exact procedures:
[NLP_SEMANTIC_FALLBACK_ROLLBACK.md](NLP_SEMANTIC_FALLBACK_ROLLBACK.md).

## Architecture audit and implementation

The baseline shared spaCy/MiniLM assets, not equivalent interpretation behavior.
Assistant 1.6.0 used source-bound 22-context semantic admission. Reviewer 1.2.8
used its own activity framing and broader classifier, so the same occasion could
become a broad domain, unresolved request or different contextual policy.

The common authority is
`backend/app/application/recommendation/config/shared_occasion_policy.v1.json`,
SHA256 `c889d1117d0efc35fe35c388582d690154433405c15a2ac7b865628be0032738`.
It pins the frozen 22-context baseline and supplies scene/topic hypotheses,
role/default/specialist policies and evidence restrictions.
`shared_occasion_policy.py` constructs the common registry and appearance
conventions from that authority and the pinned baseline. Only interview and
presentation role predicates change; the other twenty bindings remain equal.
`app/shared_contracts/shared_occasion_resources.py` verifies the policy identity
and registers the additive bundle without rewriting older bundles.

The executable flow is:

1. Normalize the original source while retaining source spans.
2. Analyze the actual source with existing spaCy dependencies.
3. Verify wearer ownership, polarity, activity scope and garment conditions.
4. Prefer deterministic occasion recognition when established.
5. For an eligible unresolved activity, score source-bound clauses with the
   actual pretrained MiniLM NLI model and the common hypotheses.
6. Evaluate entailment, contradiction, separation and source coverage; reject
   conflicting contexts, unaccounted requirements and unsupported roles.
7. Apply the common role/appearance policy.
8. Construct a feature-specific typed recommendation or confirmed-outfit request.

`semantic_shared.py`, `semantic_shared_source.py`, `semantic_shared_scope.py`
and `semantic_shared_compiler.py` under `backend/app/development/mixed_wardrobe/`
are versioned consumer dependencies despite their historical directory name.
They preserve earlier implementations for signed historical restoration.
Both current consumers call this same resolver; the Reviewer does not merely
log the MiniLM classification.

Reviewer questions have different syntax from instructions. The adapter reuses
the original parsed source span instead of reparsing a detached fragment that
can change its meaning. It can score the complete **original** question plus
the original purpose substring. Scene hypotheses suit complete activity clauses;
`The topic is ...` hypotheses suit elliptical purpose fragments. No generated
canonical sentence replaces the source. Strong fallback evidence still requires
consistent context/contradiction checks; competing strong interpretations refuse.
Weak fragment evidence cannot veto a well-supported complete source question.

The same cached model is used: `cross-encoder/nli-MiniLM2-L6-H768`, revision
`b95119ce93d3e065de6214e38cd4a97b0f2f2c6d`; spaCy 3.8.18 with
`en_core_web_sm` 3.8.0. Model label mapping and all calibrated numerical thresholds
remain unchanged: entailment-minus-neutral 0.8596328496932983,
entailment-minus-contradiction 2.1221579909324646 and competing-context gap
1.6028280407190323. These are NLI logits/margins, not accuracy probabilities. The added topic-hypothesis
family was checked on the recorded development controls; it has not received an
independent large-scale calibration or accuracy study.

`backend/app/application/nlp/cpu_resource_guard.py` enforces the existing 8 GiB
available-RAM preload floor, 2 GiB runtime floor, CPU device, serialized model
lock and per-forward monitoring. No retry, GPU model, download or extra worker
is introduced. The whole new Reviewer build is guarded, including reused legacy
language work that precedes its current request interpretation.

### Separate engines and source integrity

- `registered_recommendations_v8.py` retains the registered wardrobe acquisition,
  mandatory filtering, candidate compatibility, exact **60/20/20** request,
  compatibility and preference scoring, ranking, feedback, alternatives and
  original history receipts. No score weights or wardrobe eligibility changed.
- `outfit_review/shared_occasion_adapter.py` supplies source-bound occasion DTOs.
  `review_request_v129.py` reuses the existing Reviewer clause/intention compiler,
  exact garment categories, source hashes and correction logic. It checks that
  shared hard conditions have corresponding independently assessed clauses;
  failures remain visible rather than being dropped.
- `review_feedback_v149.py` compares confirmed garment style facts with the
  common allowed range. Unknown styles yield a partial review; different styles
  yield an appearance contrast, not proof of inappropriate clothing. Explicit
  failed/unresolved mandatory requirements retain priority. There is no score,
  ranking or outfit generation in this assessment.
- An inventory question such as ?Does this outfit contain a black shirt suitable
  for shopping?? retains **shirt + black on the same upper garment**. It is
  labeled an inventory question, not a newly invented wearer obligation; no
  coarse Assistant category replaces the exact Reviewer category.
- Previous request/policy readers and resource manifests remain additive.
  `registered_pre_shared_resources.v1.json` freezes pre-upgrade identities so
  module edits do not falsely invalidate genuine old signed receipts.

The active API/frontend dispatch lists recognize both new versions. No endpoint,
production fashion score, recognition algorithm, UI redesign or model is added.

## Complete common catalogue and appearance conventions

Both features support **22 common canonical contexts**. A primary target is a
ranking/appearance convention; an allowed range is not an exact target match,
event acceptance, verified dress code or objective fashion quality.

| Canonical context | Primary target | Allowed saved styles |
|---|---|---|
| `ceremony.wedding` | smart casual | smart casual |
| `professional.job_interview` | smart casual | smart casual |
| `social.date` | smart casual | casual, smart casual |
| `academic.presentation` | smart casual | smart casual |
| `social.meal` | smart casual | casual, smart casual |
| `travel.journey` | casual | casual, smart casual |
| `everyday.academic_attendance` | casual | casual, smart casual |
| `everyday.shopping` | casual | casual, smart casual |
| `everyday.casual_outing` | casual | casual, smart casual |
| `academic.library_study` | casual | casual, smart casual |
| `academic.group_study` | casual | casual, smart casual |
| `professional.office_day` | smart casual | casual, smart casual |
| `professional.workplace_meeting` | smart casual | casual, smart casual |
| `social.birthday_gathering` | casual | casual, smart casual |
| `social.house_gathering` | casual | casual, smart casual |
| `leisure.cinema_outing` | casual | casual, smart casual |
| `social.cafe_meetup` | casual | casual, smart casual |
| `leisure.city_sightseeing` | casual | casual, smart casual |
| `activity.sports_exercise` | sporty | sporty |
| `leisure.outdoor_recreation` | casual | casual, sporty |
| `social.festival_carnival` | streetwear | casual, streetwear |
| `social.general_party` | smart casual | casual, smart casual |

### Contextual roles and justified feature differences

- **Job interview:** candidate/interviewer/unspecified all use smart casual;
  role is optional, an explicit role is retained, and no role is invented.
  This remains an appearance convention, not unsupported formalwear support.
- **Presentation:** unspecified uses the existing presenter smart-casual
  convention without asserting presenter status or a university venue. Explicit
  presenter remains smart casual. Explicit attendee genuinely allows casual or
  smart casual; this difference is preserved rather than erased. Role and venue
  are no longer mandatory prerequisites to understand the presentation.
- **Wedding:** ordinary attendance uses the existing smart-casual guest
  convention. Role remains unspecified unless stated; `role_assumption=guest`
  is disclosed separately and never becomes an explicit user fact. Bride,
  groom, bridesmaid/groomsman, photographer/officiant and specialist attire do
  not silently become guest requests. Unsupported black-tie requirements refuse.
- **Other nineteen contexts:** no new role clarification is imposed. Sports
  participation can be established by the activity itself. Watching/coaching/
  officiating is not sport participation; asking for a sporty appearance alone
  does not acquire an occasion. Third-party sports never establish wearer intent.
- **Reviewer extensions:** the established eight broad activity domains remain:
  athletic, social, academic, professional, ceremonial, creative, travel and
  general. They are broad appearance observations, not eight additional fully
  specified recommendation occasions. Generic `review.interview` remains when
  interview type is unverified and must not acquire a job-interview convention.
  Spectator and swimming observations can remain Reviewer-only without certifying
  equipment, protection or technical suitability. These do not enlarge the
  Assistant's 22-context eligibility catalogue.

No physical comfort, stretch, breathability, sweat management, protection,
weather suitability, footwear performance or safety follows from sporty labels.
No saved style establishes organiser requirements or venue dress-code compliance.

## Diagnosis, measured evidence and intentional changes

All intermediate failures remain retained privately; this report does not
replace them with corrected results.

| Evidence stage | Actual observation | Interpretation |
|---|---|---|
| Preserved occasion-expansion baseline | 390 passed, 3 opt-in skipped | Historical baseline before this change |
| First paired actual CPU comparison, 30 positive pairs + 14 controls | Assistant old 25/30, new 30/30; Reviewer old exact canonical agreement 8/30, initial new 27/30 | Old Reviewer often legitimately returned broader domains; 8/30 is **not** a fashion or general-language accuracy metric |
| Corrected purpose-framing actual CPU run | Both features 30/30 positive canonical matches | Development rerun after framing corrections, not an independent generalization estimate |
| Additional 33-record actual CPU check | 17 positive pairs, 8 refusal controls, 8 extension controls; Assistant 17/17 positives; initial Reviewer 15/17 | Some supplied sentences recur; do not claim all 33 were unseen independent examples |
| Final targeted actual CPU check | Employment F02/F03 and retail F12 resolved; competing-context Q07 and black-tie Q08 refused; swimming E03 preserved; running-a-business R12 no false exercise context | Targeted development correction, not replacement fresh accuracy |
| Genuine normal authenticated HTTP demonstration | 11 Assistant HTTP201 + 11 Reviewer HTTP200; context agreement 11/11; T02/T08 mandatory conditions true; no Reviewer scores | Actual spaCy/MiniLM CPU execution with controlled disposable garment records |
| Final related regression suite | 1,346 passed, 6 skipped in 970.26 s; final focused dispatch/runtime-guard checks 5 passed | Model-free retained evidence, mocks and disposable SQLite/API regressions |
| Authenticated real browser | 1 passed in 125.93 s; Assistant recommendation/rating/alternative/read-only history, spectator refusal, Reviewer upload/manual confirmation/wedding/retail reassessment all verified | Actual Chrome/Next/API with retained genuine NLP evidence, not another NLP inference run |
| TypeScript / production build | TypeScript passed; production build passed; 3 existing explanation regressions passed | Static/frontend compilation, not model validation |

The preserved 118-case earlier occasion dataset is replayed with new-version
expectations: role-free interview/presentation and the classmates presentation
now execute; deliberate historical expectations remain in the original reader
and evidence. Negative controls still protect quotes, hypotheticals, negation,
third-party context, purchases, competing occasions, unsupported technical
requirements and attribute-only/style-only requests.

Demonstrated corrections:

1. Optional-role policy, not a weaker semantic threshold, removes unnecessary
   interview clarification and unsupported presentation venue requirements.
2. Reviewer source-span reuse prevents gerund shopping from becoming a purchase
   command and prevents isolated fragments losing their original dependencies.
3. Source-bound topic hypotheses recover retail-therapy fragments. Original
   full-question corroboration recovers employment-screening questions without
   inventing wording, lowering thresholds or hardcoding evaluation sentences.
4. Explicit black-tie/specialist checks prevent a broad party interpretation
   from silently accepting unsupported formalwear.
5. Exact inventory questions no longer lose a black-shirt condition; missing
   projection is reported rather than replaced by a coarse garment role.
6. Broad legacy athletic classification must agree with source activity scope;
   ?running a business? cannot become physical exercise.
7. The first genuine API harness used `testserver`, correctly rejected by the
   local-only Reviewer guard. Repeating with the proper loopback test host fixed
   the harness without relaxing the guard. This is not a language-model failure.
8. Regression maintenance isolates archival 1.1.0 dispatch assertions, compares
   newly introduced imports rather than global collection order, and restores an
   accidentally re-encoded synthetic-demo label. Original execution logs remain unchanged. Test
   processes explicitly suppress loading the live private `.env`; production
   continues loading it normally. A browser check expands the intentionally
   collapsed long explanation before asserting its complete text.

### Actual performance observations

The 11-pair genuine API run loaded the CPU NLP models in **6.448 s**. Assistant
requests took **2.939?12.966 s**, median **8.221 s**; Reviewer requests took
**0.276?0.843 s**, median **0.371 s**. Cache state and repeated source forms differ,
so these are not a controlled speed comparison. Minimum available RAM was
**8.513 GiB**, peak observed test-process RSS **1.086 GiB**, with no runtime-floor
violation. No Student 1 extraction or real-photo recognition ran.

These are development measurements, not NFR-02 acceptance, stress/capacity tests,
fashion validation or cross-machine runtime certification.

## Verified demonstration pairs for the FYP

These observations come from the normal authenticated routes in a disposable
registered-wardrobe/confirmed-outfit environment, using genuine models. They
were not generated against the live private wardrobe. They demonstrate actual
API behavior; the representative browser workflow separately verifies the UI.
The Reviewer manually confirmed source fixtures use the indicated target style;
that is controlled evidence, not a real wearer judgment or AI recognition claim.

For every row the Assistant selects a registered outfit; the Reviewer evaluates
already confirmed white-shirt/black-trousers facts carrying the row's saved style.
?Appearance aligned? is the observed shared-convention verdict, not full occasion
compliance. Both roles below are recorded roles; a disclosed guest assumption is
separate. T07/T08 controlled sports garment names are their category strings.

| ID | Assistant request / Reviewer request | Observed context; Assistant / Reviewer role; assumption | Target; Assistant / Reviewer path | Actual Assistant garments; HTTP outcomes; Reviewer result |
|---|---|---|---|---|
| T01 | I'm attending a job interview.<br>**Review:** Is this outfit suitable for a job interview? | `professional.job_interview`; unspecified / unspecified; no role assumption | smart casual; deterministic / deterministic | White Shirt, Black Trousers; HTTP 201 / 200; appearance aligned |
| T02 | I'm attending an employment screening and I need black trousers.<br>**Review:** Could this outfit work for an employment screening? I need black trousers. | `professional.job_interview`; unspecified / unspecified; no role assumption | smart casual; semantic_fallback / semantic_fallback | White Shirt, Black Trousers; HTTP 201 / 200; appearance aligned |
| T03 | I have a presentation tomorrow.<br>**Review:** Is this outfit suitable for a presentation? | `academic.presentation`; unspecified / unspecified; no role assumption | smart casual; deterministic / deterministic | White Shirt, Black Trousers; HTTP 201 / 200; appearance aligned |
| T04 | I'm attending a wedding.<br>**Review:** Is this outfit suitable for a wedding? | `ceremony.wedding`; unspecified / unspecified; guest assumed, not user fact | smart casual; deterministic / deterministic | White Shirt, Black Trousers; HTTP 201 / 200; appearance aligned |
| T05 | I'm joining a nuptial ceremony.<br>**Review:** Would this outfit work for a nuptial ceremony? | `ceremony.wedding`; unspecified / unspecified; guest assumed, not user fact | smart casual; semantic_fallback / semantic_fallback | White Shirt, Black Trousers; HTTP 201 / 200; appearance aligned |
| T06 | I'm heading out for some retail therapy.<br>**Review:** Is this outfit suitable for some retail therapy? | `everyday.shopping`; unspecified / unspecified; no role assumption | casual; semantic_fallback / semantic_fallback | Green Sweatshirt, Beige Shorts; HTTP 201 / 200; appearance aligned |
| T07 | I'm going somewhere to lift weights and do cardio.<br>**Review:** Is this outfit suitable for lifting weights and doing cardio? | `activity.sports_exercise`; unspecified / unspecified; no role assumption | sporty; semantic_fallback / semantic_fallback | short_sleeve_top, shorts; HTTP 201 / 200; appearance aligned |
| T08 | I'm playing badminton and I need black shorts.<br>**Review:** I'm playing badminton. I need black shorts. | `activity.sports_exercise`; unspecified / unspecified; no role assumption | sporty; deterministic / deterministic | short_sleeve_top, shorts; HTTP 201 / 200; appearance aligned |
| T09 | I'm going for a picnic.<br>**Review:** Is this outfit suitable for a picnic? | `leisure.outdoor_recreation`; unspecified / unspecified; no role assumption | casual; deterministic / deterministic | Blue T-shirt, Blue Jeans; HTTP 201 / 200; appearance aligned |
| T10 | I'm attending a music festival.<br>**Review:** Is this outfit suitable for a music festival? | `social.festival_carnival`; unspecified / unspecified; no role assumption | streetwear; deterministic / deterministic | Blue T-shirt, Beige Shorts; HTTP 201 / 200; appearance aligned |
| T11 | I'm going to a party.<br>**Review:** Is this outfit suitable for a party? | `social.general_party`; unspecified / unspecified; no role assumption | smart casual; deterministic / deterministic | White Shirt, Black Trousers; HTTP 201 / 200; appearance aligned |

T02 retained mandatory black trousers in both engines. T08 retained mandatory
black shorts. Sports Reviewer input uses a confirmed shirt plus shorts (rather
than trousers), with sporty labels; no technical sporting performance is inferred.

## Source and evidence index

Important additive implementation files:

- `backend/app/application/recommendation/shared_occasion_policy.py` and
  `config/shared_occasion_policy.v1.json`: common policy authority.
- `backend/app/shared_contracts/shared_occasion_resources.py`, `context_bundle.py`,
  context registry/relevance loaders and `general_context_evaluator.py`: pinned
  additive bundle, role predicates and independent historical restoration.
- `backend/app/development/mixed_wardrobe/semantic_shared*.py`: actual shared NLP.
- `backend/app/application/nlp/cpu_resource_guard.py`: unchanged CPU floors/lock.
- `backend/app/application/recommendation/registered_recommendations_v8.py` and
  `registered_recommendations.py`: current consumer dispatch and signed history.
- `backend/app/application/outfit_review/shared_occasion_adapter.py`,
  `review_request_v129.py`, `review_feedback_v149.py`, `review_dispatch.py`:
  source framing, exact requirements and separate assessment.
- Existing API routes and frontend version maps: capability/DTO compatibility.
- `backend/scripts/configure_finalized.py`, `.env.portable`, `.env.example`:
  portable selectors and independently preserved rollback settings.
- `backend/tests/test_shared_occasion_policy.py`,
  `test_shared_occasion_end_to_end.py`,
  `frontend/tests/shared-occasion.spec.ts`: source, role, safety, API and browser
  regressions. Opt-in real tests remain explicitly gated.
- `backend/tests/fixtures/shared_occasion_diagnosis.json`: deduplicated **derived**
  replay index with original evidence-file digests; no real image, authentication,
  live wardrobe or copied private traceback. Genuine complete raw runs stay private.

Private evidence root, not committed:
`%LOCALAPPDATA%/SmartWardrobe/reviews/shared_occasion_policy_20261202/`.
Key files: `CHECKPOINT.json`, `PAIRED_DIAGNOSIS_RESULTS.json`,
`PURPOSE_VALIDATION_RESULTS.json`, `INDEPENDENT_VALIDATION_RESULTS.json`,
`FINAL_CORRECTION_RESULTS.json`, `GENUINE_API_02/` (all 22 request/results,
`FROZEN.json`, `SUMMARY.json`, `RESOURCES.json`), regression JUnit/logs,
`BROWSER_VERIFIED_03/`, final build/type logs and live read-only capability records.
Earlier reports and complete failed runs remain untouched.

The final dispatch audit also verified that a new 1.2.9 submission is rejected
at DTO validation when the Reviewer selector has independently rolled back;
1.2.8 historical submissions remain readable under the new selection.

## Limitations and preservation

The supported range is still bounded. Unclear ownership, unsupported specialist
expectations, contradictory activities and unaccounted garment meaning can require
clarification. Optional roles do not authorize unverified formalwear. The two
engines share interpretation and conventions, not task-specific category or
business logic. Role/default mappings and style conventions are provisional
project policies, not independently human-validated fashion rules. No general
accuracy follows from these development examples.

Student 1 algorithms/models/configuration, scoring and preference weights,
extraction guards, private photos, live wardrobe/database, temporary retention,
Formal E4, homepage sampling and historical evidence are preserved. No new
recognition, GPU inference, download, live recommendation generation or wardrobe
mutation is part of this activation. Only the owned backend may restart.

Final preservation / activation evidence: `PRE_ACTIVATION.json`,
`ACTIVATION_CONFIGURATION.json`, `POST_ACTIVATION.json` and
`ACTIVE_METADATA_CAPABILITIES.json`. The last is a **direct metadata-only
source/configuration check**, not authenticated live HTTP. The observed owned
backend environment selects `shared_occasion_v1` and request 1.2.9; metadata
reports 1.7.0 / selection 1.5.0 and request 1.2.9 / assessment 1.4.9, with 22
common contexts and no models loaded. Backend `/health` and frontend auth,
Assistant and Reviewer pages returned HTTP200. Anonymous protected capability
requests returned HTTP401 as required. Frontend PID stayed unchanged; only the
owned backend and its launch helpers restarted. The live database SHA256 remains
`a1e688897499d1d050a5f693fc7a6af8c250781a90ba30937baba2bbcd32f5d8`.
Exactly two private configuration entries changed; all others match the backup.

### Authenticated live activation closure (3 December 2026)

After the earlier sign-in windows timed out, the owner signed in normally in a
fresh verification browser. Two authenticated **GET** requests through the live
Next.js proxy returned HTTP200:

- `/api/v1/recommendations/capabilities`
- `/api/v1/outfit-reviews/clothes/capabilities`

| Verified property | Actual live result |
|---|---|
| Assistant interpreter | `hybrid-semantic-intent-1.7.0` |
| Registered selection | `registered-wardrobe-quality-1.5.0` |
| Reviewer request | `outfit-review-request-1.2.9` |
| Reviewer assessment | `active-review-request-feedback-1.4.9` |
| Active registered context support and ranking bundle | `context_22_v2` in both Assistant capability fields |
| Common occasions | 22 distinct IDs in each feature, with exact set equality |
| Shared policy | Both features report `c889d1117d0efc35fe35c388582d690154433405c15a2ac7b865628be0032738` |
| Assistant selector | `SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=shared_occasion_v1` |
| Reviewer selector | `SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.9` |

The two selectors were independently checked in the existing owned backend's
process environment, including its process-creation identity. The global
`SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE=context_18_v1` remains intentionally
unchanged for older integrated paths; the active registered shared consumer
advertises and uses its own `context_22_v2` bundle. No configuration correction
was needed.

The database and ignored backend configuration SHA256 digests match the snapshots
taken before this verification. The database also still matches the pre-upgrade
digest recorded above. No source code, application records, wardrobe data,
configuration or model files were changed. No service restart, model inference,
extraction, recommendation generation or new test execution was performed. The
normal authentication token stayed in memory and was not saved; the temporary
verification browser closed after the checks. Generation and mutation requests
were blocked by the verification browser guard, except the owner's normal login.

Complete private responses and preservation evidence are retained under
`AUTHENTICATED_FINAL_20261203_070204/`: `BEFORE.json`,
`recommendations_capabilities.private.json`,
`outfit-reviews_clothes_capabilities.private.json`, `RESULT.json` and `AFTER.json`.
`FINAL_ACTIVATION_VERIFIED.json` records the completed activation verification at
the private evidence root. Earlier timed-out records and `FINAL_DELIVERY.json`
remain unchanged as historical evidence; their pending status is superseded by
this successful authenticated check.

This closes the live-authentication evidence gap. It confirms deployment and
capability consistency, not new NLP accuracy, fashion validation or performance
acceptance. The genuine CPU/model, retained replay and disposable browser results
remain distinct evidence categories.

The six regression skips are explicit model/browser/private-data opt-ins. The
new genuine CPU and browser opt-ins were executed separately as reported above;
older private-wardrobe and private Student 1 archive opt-ins were not rerun.
The completed change is committed locally on main; **no remote push is authorized**.

## Model-free regression reproduction

Legacy fixture suites must not inherit live private activation/database paths.
The recorded regression process disabled only `.env` loading in that **test
process**, while pytest supplied disposable databases and explicit fixture
selectors. Production environment loading was unchanged. A portable equivalent,
from `backend`, is:

```powershell
.\.venv\Scripts\python.exe -B -c "import sys; from app.infrastructure import environment; environment.load_local_environment=lambda *a,**k: None; import pytest; raise SystemExit(pytest.main(sys.argv[1:]))" tests/test_shared_occasion_policy.py tests/test_shared_occasion_end_to_end.py -q
```

Do not enable the real-model or browser opt-ins by default. Actual CPU model
execution still needs its independent authorization and memory admission. Full
recorded suite selection is `FINAL_SUITE_SCOPE.json`; final evidence files are
`VERIFIED_REGRESSIONS_03.xml/.log`, `FINAL_DISPATCH_GUARD.xml/.log`,
`BROWSER_VERIFIED_03.xml/.log`, `PRODUCTION_BUILD_FINAL.log`,
`TYPESCRIPT_FINAL.log` and `FRONTEND_EXPLANATIONS.log` under the private root.

## Complete change inventory

- `AGENTS.md`
- `README.md`
- `backend/.env.example`
- `backend/.env.portable`
- `backend/app/api/outfit_review_active_routes.py`
- `backend/app/api/recommendation_routes.py`
- `backend/app/application/nlp/cpu_resource_guard.py`
- `backend/app/application/outfit_review/review_dispatch.py`
- `backend/app/application/outfit_review/review_feedback.py`
- `backend/app/application/outfit_review/review_feedback_v149.py`
- `backend/app/application/outfit_review/review_request_v129.py`
- `backend/app/application/outfit_review/shared_occasion_adapter.py`
- `backend/app/application/recommendation/config/registered_pre_shared_resources.v1.json`
- `backend/app/application/recommendation/config/shared_occasion_policy.v1.json`
- `backend/app/application/recommendation/context_policy_registry.py`
- `backend/app/application/recommendation/context_relevance_policy.py`
- `backend/app/application/recommendation/general_context_evaluator.py`
- `backend/app/application/recommendation/registered_archive_resources.py`
- `backend/app/application/recommendation/registered_recommendations.py`
- `backend/app/application/recommendation/registered_recommendations_v7.py`
- `backend/app/application/recommendation/registered_recommendations_v8.py`
- `backend/app/application/recommendation/shared_occasion_policy.py`
- `backend/app/development/mixed_wardrobe/semantic_shared.py`
- `backend/app/development/mixed_wardrobe/semantic_shared_compiler.py`
- `backend/app/development/mixed_wardrobe/semantic_shared_scope.py`
- `backend/app/development/mixed_wardrobe/semantic_shared_source.py`
- `backend/app/development/outfit_review_pilot/occasion_view.py`
- `backend/app/domain/value_objects/general_context_request.py`
- `backend/app/shared_contracts/context_bundle.py`
- `backend/app/shared_contracts/shared_occasion_resources.py`
- `backend/scripts/configure_finalized.py`
- `backend/tests/fixtures/shared_occasion_diagnosis.json`
- `backend/tests/test_active_minilm_registered.py`
- `backend/tests/test_finalized_handoff.py`
- `backend/tests/test_outfit_review_local_pilot.py`
- `backend/tests/test_reviewer_comprehensive_language.py`
- `backend/tests/test_reviewer_consolidated.py`
- `backend/tests/test_shared_occasion_end_to_end.py`
- `backend/tests/test_shared_occasion_policy.py`
- `docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md`
- `docs/SHARED_OCCASION_POLICY.md`
- `frontend/components/OutfitAssistant.tsx`
- `frontend/components/OutfitReviewPilot.tsx`
- `frontend/components/PilotOccasionReview.tsx`
- `frontend/lib/occasion-feedback-copy.ts`
- `frontend/lib/recommendation-messages.ts`
- `frontend/playwright.shared-occasion.config.ts`
- `frontend/tests/shared-occasion.spec.ts`
