# Smart Wardrobe: consolidated improvement and verification

Date: 6 December 2026, Asia/Kuala_Lumpur. Work is on `main` in
`C:\Users\chong\Desktop\Smart Wardrobe\smart-wardrobe-clean`.

**Status: implemented and activated locally.** Authenticated final capabilities,
470 passing backend checks, focused action checks, browser checks and production
build are recorded below. A fresh recognition run was not executed because its
separate current monitored-desktop confirmation was not received. Historical
failures, deliberate skips and unverified FYP requirements are not declared passed.

## 1. Baseline, preservation and checkpoints

- Baseline local/main and directly queried remote/main:
  `22487c3d279e1776b43ad39d4e1c929bfdfca7da`.
- Created annotated `smart-wardrobe-pre-consolidated-improvement-v1` at that
  commit. All earlier checkpoint refs were preserved.
- Restored the missing `smart-wardrobe-pre-context-performance-v1` at verified
  documented target `056ad7c7f5aaf4794e555a883a7215a0f4d222a3`. The annotation
  explicitly records its restoration today; it does not pretend the tag was
  present during the original optimisation.
- Preserved a SQLite online backup, private environment copy, process ownership
  record, original refs and exact resource identities for all 12 existing
  registered recommendation versions outside Git.
- Normal sign-in and authenticated GETs verified the initial running baseline:
  Assistant grammar 1.8.1 / selection 1.6.2; Reviewer request 1.4.0 / feedback
  1.6.2; 22 shared occasions.
- Read-only hashes later confirmed unchanged garments, preferences, wearer
  information, processing items and recommendation/chat/proof tables. Private
  environment was unchanged at that checkpoint. Authentication itself was real,
  not a fabricated test session.
- One checksum command initially resolved the relative health database path
  from the wrong directory and failed. It did not modify the database. The
  comparison was corrected to resolve from `backend` and passed against the
  original backup. The owned restart had already completed independently.
- The pre-existing untracked architecture and development-handover documents
  have not been discarded or silently included as implementation changes.

Private execution evidence is under
`%LOCALAPPDATA%/SmartWardrobe/reviews/consolidated_20261206/`. Do not publish this
whole directory. Public tests contain authored development controls; private
records retain genuine wardrobe/source and execution evidence.

## 2. Changes and root causes by phase

| Phase | Implementation / finding | Verification and remaining boundary |
|---|---|---|
| 1 | Preserved baseline, identities, database, configuration and tags; authenticated baseline established | Real read-only capability calls; verified owned Windows startup |
| 2 | Enforced cumulative decoded-leaf budget before excessive expansion; malformed leaf objects now refuse cleanly; added exact pre-change authority archive | Actual limits, malformed streams, signed v1/v2 persistence, replay and historical reads tested |
| 3 | Inspected all 22 shared conventions; retained their mappings, roles, explicit restrictions and activity preferences | Existing shared-policy scope passed 206 checks; candidate retained-evidence checks cover the same catalogue |
| 4 | New versioned source kernel permits ordinary general interviews without an invented job type or compulsory role; Reviewer uses the same provisional convention | Six confirmed-style controls; original real general/job/role requests passed; specialist fallback corrected separately |
| 5 | Bounded own-appearance speech acts use the existing exact style domain; first-person Reviewer questions are typed objectives | Full style/source controls; fresh run exposed a multi-token coverage defect, subsequently corrected and genuinely retested |
| 6 | Independent whole-clause boundaries retain compatible objectives, including conjunctions without commas; typed outcomes drive verdicts and safe advice | Confirmed/unknown/mismatched/conflicting matrices, requirement priority and protected-attribute controls |
| 7 | Closed nonword correction inventory, checked against supported vocabulary and a unique one-edit candidate; original span maps retained | Single/multiple typo, valid-word, quote, ambiguous-value and operator controls; actual misspelled requests exercised |
| 8 | Exact immutable archive dispatch avoids fingerprinting unrelated interpreters; selected reader still validates every source | Real retained catalogue profiling and exact restored-row equality; full NFR not established |
| 9 | Index-only removal of 260 generated paths, with local contents preserved | Explicit inventory; important failure records, raw logs, authorities and uncertain artefacts retained |
| 10 | Added current-profile API, sports/appearance truth tables, consumer version binding and question-only browser controls; isolated tests from private deployment flags | Final totals and activation recorded below; fresh GPU work requires its own consent/admission |

The original hybrid division remains: spaCy supplies syntax, MiniLM supplies
eligible occasion evidence, and typed deterministic logic owns clothing
conditions and execution. No recognition model, occasion catalogue, scoring
weight or recommendation compatibility formula was replaced.

New code is additive and versioned so older parser implementations remain
available. This follows the existing versioned-reader arrangement; it is not a
new experimental extraction architecture. The cost is some duplicated frozen
source. Consolidating those versions later would require proof-authority work
and is outside this change.

## 3. Versions and configuration

| Component | Verified starting baseline | Prepared consolidated consumer |
|---|---|---|
| Assistant semantic selector | `shopping_purpose_v1` | `consolidated_v1` |
| Assistant grammar | `hybrid-semantic-intent-1.8.1` | `hybrid-semantic-intent-1.9.0` |
| Registered selection | `registered-wardrobe-quality-1.6.2` | `registered-wardrobe-quality-1.7.0` |
| Reviewer request | `outfit-review-request-1.4.0` | `outfit-review-request-1.5.0` |
| Reviewer feedback | `active-review-request-feedback-1.6.2` | `active-review-request-feedback-1.7.0` |
| New Reviewer presentation policy | Existing 1.0.2 activity appearance policy | `review-consolidated-appearance-1.0.0`, reusing existing underlying conventions |
| Actual shared context bundle | `context_22_v2` | unchanged |
| Final weights | R/C/P = 60/20/20 | unchanged |
| History retention | `account_completed_100_v1` | unchanged |
| Student 1 admission | `monitored_desktop_v1` | unchanged |

The following two existing local selectors were changed after verification:

```dotenv
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=consolidated_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.5.0
```

The old `SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.2` controls the historical
1.4 request family. It is intentionally retained for rollback; request 1.5 has
its own fixed 1.7 builder. Do not change that old setting to 1.7 and then expect
request 1.4 to accept it.

Keep all other machine-specific settings. In particular the composition-root
`SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE=context_18_v1` dependency remains; the
registered consumer still supplies the actual 22-context implementation. No
models, dependencies, quantisation, device settings or thresholds changed.
Experimental recommender access remains separately development-gated.

## 4. Occasion conventions and consumer differences

The following are project heuristics, not externally validated fashion rules.
No external fashion research or new supporting references were manufactured.

| Occasion | Primary style | Accepted saved styles | Roles |
|---|---|---|---|
| ceremony.wedding | smart casual | smart casual | unspecified, guest |
| professional.job_interview | smart casual | smart casual | unspecified, candidate, interviewer |
| social.date | smart casual | casual, smart casual | unspecified |
| academic.presentation | smart casual | smart casual | unspecified, presenter, attendee |
| social.meal | smart casual | casual, smart casual | unspecified |
| travel.journey | casual | casual, smart casual | unspecified |
| everyday.academic_attendance | casual | casual, smart casual | unspecified |
| everyday.shopping | casual | casual, smart casual | unspecified |
| everyday.casual_outing | casual | casual, smart casual | unspecified |
| academic.library_study | casual | casual, smart casual | unspecified |
| academic.group_study | casual | casual, smart casual | unspecified |
| professional.office_day | smart casual | casual, smart casual | unspecified |
| professional.workplace_meeting | smart casual | casual, smart casual | unspecified |
| social.birthday_gathering | casual | casual, smart casual | unspecified |
| social.house_gathering | casual | casual, smart casual | unspecified |
| leisure.cinema_outing | casual | casual, smart casual | unspecified |
| social.cafe_meetup | casual | casual, smart casual | unspecified |
| leisure.city_sightseeing | casual | casual, smart casual | unspecified |
| activity.sports_exercise | sporty | sporty | unspecified |
| leisure.outdoor_recreation | casual | casual, sporty | unspecified |
| social.festival_carnival | streetwear | casual, streetwear | unspecified |
| social.general_party | smart casual | casual, smart casual | unspecified |

Presentation attendees additionally permit casual or smart casual; an
unspecified presentation provisionally uses the presenter convention without
claiming a presenter role. Wedding attendance without a role retains the
explicitly disclosed ordinary-guest assumption. Specialist wedding roles do
not gain guest-policy approval.

- Assistant: an implicit target ranks qualified known styles; it generally does
  not impose an unstated hard style prohibition. It distinguishes a target
  match, best available compromise and a combined-score trade-off.
- Reviewer: compares the confirmed outfit against the accepted appearance
  convention and each explicitly requested objective. A style tension is not
  proof of venue noncompliance.
- Explicit codes, mandatory conditions and negative restrictions retain their
  separate authority. Unknown evidence does not satisfy a mandatory condition.
- Ordinary interviews provisionally use smart casual. Both consumers disclose
  that the interview type and actual dress code are unspecified. Candidate and
  interviewer roles remain meaningful when supplied, but are not compulsory.
- Known specialist interview wording does not take the general-interview
  fallback. It requests the actual relevant clothing instructions instead.
- Volleyball, badminton and running retain existing optional category defaults.
  They do not create new sport-performance, comfort, weather or safety claims.

Sports filtering truth table, using confirmed qualified style controls:

| Upper | Lower | Eligible through sporty appearance gate |
|---|---|---|
| Sporty | Sporty | Yes |
| Sporty | Casual | No |
| Casual | Sporty | No |
| Casual | Casual | No |

Every admitted base member therefore has a supported sporty label and the
style-alignment component S is 1. This is not necessarily the final R value:
where the existing activity preference applies, `R = (4/5)S + (1/5)A` and A can
vary. Outerwear and other structural/applicability rules are unchanged.

## 5. Language, source binding and combined feedback

Assistant own-appearance frames cover the existing style values in bounded
wear/dress/look requests, polite recommendation frames and "feel like wearing"
statements. Their meaning is an outfit style condition, not an occasion and
not an observation about real garments. The full-frame check cannot swallow
additional conditions, alternatives, another actor or negation.

Reviewer additions include first-person appearance questions, dressed-casually
forms, appearance-giving questions and garment colour/style contrast clauses.
Independent compatible clauses retain their own source references and typed
outcomes. AND within a garment condition is not split into separate garments;
quoted, conditional and alternative scopes are not casually divided.

The verdict prioritises mandatory failures, then unresolved requirements and
unmet/unknown goals. Successful shopping suitability cannot hide unmet contrast.
Suggestions use existing confirmed comparisons, remain hypothetical and keep
mandatory attributes/category bindings. No owned alternative or aesthetic
suitability guarantee is fabricated. Unknown comparison evidence produces a
specific information limitation rather than generic reassurance.

The four smart-casual appearance controls produced alignment for two confirmed
smart-casual pieces, tension for smart-casual + sporty, unresolved for
smart-casual + unknown, and tension for two sporty pieces.

A shared-reference projection bug found during software testing was fixed:
when the same source object appeared in several result structures, it could be
mapped twice. The projector now visits an object once. A comma followed by AND
also initially emitted an empty source unit; the splitter now rejects already
consumed boundary positions. Both initial failures remain in execution evidence.

### Spelling restraint

The corrector covers a closed inventory of common nonwords such as `shoping`,
`interveiw`, `casul`, `sportty`, `blak`, `trouesrs`, `sleevless`, `cottn`, `plian`
and `florral`. Each must have exactly one supported one-edit correction. This is
not unrestricted fuzzy matching and it does not change saved garment evidence.

Valid words, operators, quoted text, ambiguous candidates and unsupported values
are not guessed. Multiple edits preserve exact original spans and their
correction provenance. Reviewer retains its own original casing and punctuation;
it does not inherit the Assistant's conversational normalisation pipeline.
Long Reviewer fields retain their original handling; spelling correction is
bounded to fields of at most 500 characters. Unlisted misspellings may still
require clarification. Arbitrary English understanding is not claimed.

## 6. Genuine CPU model evidence and corrections

Original frozen check: **31/36 passed, five discrepancies**. These results and
expectations were not rewritten. The exact pre-correction source was privately
snapshotted with a manifest and baseline commit.

| Original failures | Proven mechanism | Correction |
|---|---|---|
| A01-A03: wear/dress/look smart casual | Coverage existed per token, but the complete multi-token style span was consumed a second time by a legacy appearance gate | Record the complete verified style span alongside token coverage |
| A15: I must not wear shorts | Archived direct-negation code deliberately excluded modal `must`, rejecting the clear prohibition | Source-bound direct own MUST NOT wear frame projects only verified subject/modal speech words; the unchanged typed compiler retains NOT and the complete nominal condition |
| R19: visa interview | Specialist refusal was caught by the broad general-interview fallback, producing an understood but unassessed event | Refuse known specialist interview modifiers before that fallback; retain the source and specific unresolved condition |

The negative-frame correction does not license another person's command,
`should`/`could`, embedded negation or conditional speech. Exact garment scope,
same-member conditions and unknown evidence rules remain authoritative.

Targeted post-correction **actual CPU verification: 8/8 passed**: the five
previously failing requests, an unsupported-function control, ordinary-interview
control, and a black-shorts same-member prohibition. This is targeted repair
verification, not fresh independent 36/36 generalisation accuracy. The original
31/36 result remains the broader fresh result.

Both runs used the existing local CPU models. The first run exercised genuine
MiniLM occasion fallback as well as spaCy. The second primarily verifies syntax
and deterministic requirement/objective execution; loading both models is not
proof that every case invoked MiniLM. The second run retains dependency traces.
No model output was substituted with a semantic test double in these runs.

| Measurement | Original 36 | Targeted 8 |
|---|---:|---:|
| Preload available RAM | 8.016 GiB | 10.721 GiB |
| Model load operation | 59.02 s | 16.55 s |
| Summed warm case processing | 17.51 s | 3.48 s |
| Minimum sampled available RAM | 7.141 GiB | 9.655 GiB |
| Peak sampled process RSS | 0.985 GiB | 0.971 GiB |
| Peak process CPU | 415.6% | 434.5% |
| CPU lease released | Yes | Yes |

Process CPU can exceed 100% across logical cores. These cold loads occurred under
different OS/model-cache conditions and are **not** a before/after performance
improvement claim. Existing 8 GiB preload and 2 GiB runtime guards remained.
Owned services were temporarily stopped for the first safely admitted CPU run;
other applications were not terminated. Services were subsequently restored.

## 7. Compression and historical authority

Unchanged bounds: 3 MiB physical table, 256 KiB per source, 100 sources and 25 MiB
expanded sources. Tests exercise exact boundaries and just-over-limit refusals,
compressible and high-entropy inputs, malformed base64, truncated/trailing/multi
streams, false digests and lengths, invalid/duplicate/unused references and
excessive leaf expansion. A 4 MB synthetic round trip also observes Python
allocation bounds; that is not a claim about total process/inference memory.

All 55 retained genuine saved source proofs reconstructed exactly. The inspected
live-data copy currently captures 23 qualified sources for each of two usable
wearer profiles: 837,842 physical bytes, v1. Capture samples were 0.965-1.097 s.
A third profile correctly refused because its category policy was unconfigured.
No garment was relabelled to make it eligible.

Forcing only the physical switching threshold in a private codec experiment
encoded the same genuine 23-source table as v2 (404,278 bytes), then reconstructed
identical data. Pack/unpack samples were 0.107/0.056 s. This is not evidence of a
current genuine oversized 58-source wardrobe on this PC.

Disposable authenticated integration verifies signed v1 and v2 persistence,
independent selection validation, idempotent replay, exact saved scores/provenance
and read-only history after changing the default profile. The original v1-only
reader refuses v2, as expected. Mixed-version rollback therefore **requires
retaining the v2 reader**; there is no silent backward-conversion migration.

A fixed-hash exact pre-consolidated resource archive retains earlier proof
identities. No wildcard authority, signature bypass or evidence truncation was
introduced. Old parser implementations and their source identities stay intact.

## 8. Performance evidence and limits

The existing contextual evaluator policy-reuse optimisation remains untouched.
Its historical 58-source / 2,640-candidate matched-decision profile is documented
in `ASSISTANT_CONTEXT_PERFORMANCE.md`: 217.83 -> 24.34 s under profiling, with
identical decision SHA. Those are historical results, not newly rerun benchmarks.

New profiling exposed repeated unrelated grammar fingerprints during archived
source dispatch. One retained genuine 22-source catalogue took 3.062 s on its
first profiled restoration and 2.642/2.658 s subsequently. Exact archive dispatch
reduced samples to 1.129 s first and 0.527/0.547 s warm, with identical complete
restored snapshots, descriptions, declarations and policy values. Background
regression load and cache state were not identical; these samples establish a
component bottleneck, not a guaranteed end-to-end speedup. A same-process, unprofiled paired comparison subsequently alternated old/new
order on the exact same retained catalogue. Before: 1.359, 1.114 and 1.132 s;
after: 0.232, 0.247 and 0.232 s. All six restorations had the same full-row hash
`2a207d0f99026dfdd9d46b0b4e782a21ca4313c1d26fc98528614a3932206d37`.
This isolates the source-dispatch improvement. It still does not measure total
request latency, candidate scoring or a five-second NFR.

The optimisation routes an exact immutable resource object to its matching
reader, which still validates the full catalogue and every source. Unknown or
tampered resources retain the fail-closed path. Archive files are rehashed on
each pass; no cross-user or cross-pass source cache is introduced.

A separate profiled independent selection used a retained genuine catalogue,
complete candidate enumeration and the original frozen typed language result:
405 candidates were examined before and after. The independent pass fell from
3.567 to 2.169 seconds and matched the complete saved decision exactly both times
(SHA-256 `bfebade2cf681159a12ddeb8e28e7e56546105cf701dca720cf5be0678b99ace`).
No model was run for that profile. It covers restoration, filtering, scoring and
independent selection, not a new HTTP request, source capture or transaction.
See `PHASE8_INDEPENDENT_SELECTION.json`.

Source capture, repeated independent scoring/verification and model startup
remain costs. No candidate enumeration was narrowed, transaction protection
removed or R/C/P arithmetic changed. This work does not establish the five-second
NFR or the 200-garment target. Current source count remains capped at 100.

## 9. Repository cleanup

See `CONSOLIDATED_CLEANUP_INVENTORY.json` for every index-only removal and a
conservative classification of all 868 paths changed in 22487c3.

| Group | Decision |
|---|---|
| Runtime source, imported development modules, configuration, model manifests and historical authorities | Retained |
| Reproducible test source and important FYP records, including failures | Retained |
| Development documentation and profiling scripts | Retained |
| 24 compiled vendor cache paths | Removed from index, local contents retained |
| 236 generated pytest policy/objective files and current-links | Removed from index, local contents retained |
| Other temporary PLAN/AUTHORIZATION/USE/failure/execution outputs, JSONL/CSV logs, media and uncertain artefacts | Retained pending individual evidence/privacy review |

There were 817 tracked `tmp/` paths at inspection; 769 had been added by the broad
22487c3 commit. Cleanup does not assume all temporary-looking evidence is useless.
Root and nested vendor ignore rules now prevent compiled caches being re-added
through source-directory exceptions. No private local file, model or historical
record was deleted and Git history was not rewritten.

Potential privacy concern: existing temporary experiment metadata can contain
local paths/process identities; existing media/test records may warrant ownership
review before wider distribution. They have not been declared credential-free
merely from filenames. Ordinary index removal would not erase historical Git
copies. No credential values are reproduced here.

## 10. Verification ledger and failures

Raw XML, JSON, stdout and original failed runs are retained privately. Overlapping
suite totals must not be added as unique test coverage.

| Execution | Observed result | Evidence |
|---|---|---|
| Initial limits/existing codec/cache checks | 23 passed | `PHASE2_INITIAL.xml` |
| Initial signed-test setup attempt | 23 passed, 2 setup errors; incorrect imported fixture dependency | `PHASE2_SIGNED.xml` |
| Corrected signed/shared-policy scope | 206 passed | `PHASE2_3_INTEGRATION.xml` |
| Interview control first attempt | 7 failed; one missing disclosure bug plus incorrect test assumptions about existing output fields/states | `PHASE4.xml` |
| Corrected interview controls | 7 passed | `PHASE4_CORRECTED.xml` |
| Ordinary appearance/interview controls | 105 passed | `PHASE4_5.xml` |
| Style/typo/interview controls | 142 passed | `PHASE5_7.xml` |
| Combined objective controls | 15 passed | `PHASE6.xml` |
| New-profile handoff initial | 1 passed, 2 failed: shared source projected twice; fixture lacked eligible sporty evidence | `HANDOFF.xml` |
| Corrected new-profile handoff | 3 passed | `HANDOFF_CORRECTED.xml` |
| New Reviewer API initial | 422: new request version missing from confirmation-reader dispatch | `NEW_REVIEW_API.xml` |
| Corrected authenticated Reviewer API | Passed; original typo source, typed mismatch, no fashion score | `NEW_REVIEW_API_CORRECTED.xml` |
| Candidate catalogue scope initial | 206 passed, 12 failures: retained parser/score adapters did not cover the newly selected module/surface form | `CANDIDATE_CURRENT.xml` |
| Corrected candidate software scope | 222 passed, 1 genuine-model check explicitly skipped | `CANDIDATE_CORRECTED.xml` |
| Post-fresh-defect software controls | 178 passed | `FRESH_DEFECT_CORRECTIONS.xml` |
| Current authenticated homepage with explicit wearer | Passed; no NLP, fresh keys, replay | `HOME_CURRENT.xml` |
| Initial broad regression | 226 passed, 8 failed, 22 skipped | `PHASE10_REGRESSION.xml` |
| Isolated homepage/release configuration scope | 65 passed | `ISOLATION.xml` |
| Initial Chromium scope | 109 passed, 11 skipped | `BROWSER.json` / `BROWSER.log` |
| Candidate actual API-payload browser rendering | 1 passed | `BROWSER_CANDIDATE.json` |
| Updated normal Reviewer browser scope | 113 passed, 11 skipped, including both 1.4 and 1.5 question-only paths | `BROWSER_FINAL.log` |
| TypeScript / production build | Final checks passed, both exit 0 | `TYPESCRIPT_CLOSED.log`, `BUILD_CLOSED.log` |
| Normal Chromium to authenticated disposable API | Three assessment submissions passed; explicit garment corrections and provisional interview disclosure verified; server clean shutdown | `NORMAL_BROWSER_REAL_API_CORRECTED.private.json` |
| Fresh CPU models | 31/36; targeted repair verification 8/8 | `genuine_cpu_v1/`, `genuine_corrections_v2/` |
| Complete final affected backend suite | 470 passed, 22 skipped, zero failures/errors, 690.93 s | `CLOSED_BACKEND.xml`, `CLOSED_BACKEND.log` |
| Confirmation-evidence suite after fixture repair | 29 passed | `CONFIRMATION_ISOLATED.xml` |
| New-profile rating/alternative initial | Rejected a test's null clear command with 422, as the API requires literal `clear`; no product defect | `NEW_PROFILE_ACTIONS.xml` |
| New-profile rating/alternative corrected | Passed; neutral -> like -> dislike -> clear, persistence, distinct alternative and exact mandatory-intent preservation | `NEW_PROFILE_ACTIONS_CORRECTED.xml` |
| Authenticated loaded capabilities after activation | Both endpoints HTTP 200 with the intended selectors/versions; 22 contexts | `FINAL_ACTIVATION_CAPABILITIES.private.json` |
| Post-activation preservation | Consumer table hashes match baseline; only two documented private selectors differ; no active processing/VTON jobs | `FINAL_PRESERVATION.private.json` |

### Harness correction and nonpassing evidence

The test bootstrap claimed isolation but `app.main` implicitly loaded the
machine's private `.env`, introducing unrelated feature selectors. The shared
pytest bootstrap now suppresses only implicit private-environment loading;
explicit temporary environment-parser paths and fixture-selected features still
work. Production environment loading is unchanged. This also prevents private
historical evidence output selectors leaking into ordinary tests.

An initial per-release workaround was superseded by this shared harness fix.
No original release assertions were weakened. The correctly isolated homepage
and release-composition scope subsequently passed all 65 checks.

The initial eight broad failures comprised three homepage configuration/mock
failures, one missing retained dependency phrase after leaked profile selection,
one activity replay HTTP 503 and three tests dependent on an absent private
`B1-attribute-value-coverage.json` artefact. After shared test-environment
isolation, the 492-case run reported 467 passed, 3 failed and 22 skipped: the
homepage, language and activity replay failures no longer occurred. The remaining
three failures imported a simple condition constructor from an entire historical
suite that reads the private file at import time. The integration test now
constructs the identical explicit typed condition locally; no historical finite
labels or assertions were changed. All 29 confirmation-evidence tests then passed.
The complete affected regression was then rerun: **470 passed, 22 skipped,
zero failed and zero setup errors**, in 690.93 seconds. The missing-file
correction changed test construction only; production qualification stayed intact.

Student 1 historical isolated baseline remains **34 passed / 14 failed** in
`docs/fyp_student1_testing/run-20261204-056ad7c/raw/student1-baseline-isolated.xml`:
nine messages explicitly show `WearerCategoryPolicyUnconfigured`, one records
409 without establishing its exact cause, and four show missing `id` fields.
Do not assume the four missing IDs prove a recognition defect or that one
configured-wearer pass proves all cases correct. Those originals remain intact.

The historical full frontend lint result remains 84 errors / 23 warnings, with
no claim of full-repository lint cleanliness. An earlier three-file lint scope passed. The final five-file lint scope retained
10 errors and 2 warnings: one pre-existing state-in-effect error and two effect
dependency warnings in OutfitReviewPilot, plus nine pre-existing explicit-any
errors in the large browser fixture. Baseline comparison confirms the same rule,
severity and first-line diagnostic set; embedded diagnostic source frames and
line numbers changed after edits. The other three changed files had no findings.
This is not a fully clean lint result and the existing warnings were not hidden. No
Student 1 algorithm was rewritten to satisfy a legacy fixture. The 36 separately
documented outdated tests were not edited or deleted.

## 11. Selective rollback

1. Stop only verified owned services after jobs are idle. Preserve current data.
2. Restore the Assistant selector to `shopping_purpose_v1`, Reviewer request to
   `outfit-review-request-1.4.0`, with legacy objective feedback `1.6.2`.
3. Keep additive new readers, exact authority archives, owner confirmations,
   signed records and v2 decoding. Changing the active selector is sufficient
   for ordinary language rollback; do not reset Git or restore an old database.
4. UI bindings keep old version pairs supported. Revert only reviewed UI hunks
   if needed, preserving valid result binding and question-only defaults.
5. For performance rollback, remove only exact archive fast dispatch; retain
   archive acceptance and selected reader verification. The contextual evaluator
   cache is not part of this rollback.
6. Index cleanup can be undone from the checkpoint without deleting local files;
   do not move tags or rewrite remote history. Untracking does not remove old
   Git copies of artefacts.
7. Before changing a versioned interpreter implementation that has written live
   proofs, preserve its exact reader/grammar authority. Do not treat selector
   rollback as permission to alter a frozen historical parser.

## 12. Teammate synchronisation

No remote push is authorised before review of this report. A pull cannot obtain
uncommitted or local-only work. After a separately reviewed commit/push:

```powershell
git status
git fetch origin
git pull --ff-only
```

Preserve local data, private settings and model caches; do not copy this PC's
`.env` over another installation. Change only the two documented consumer
selectors. No dependency/model update or database migration is introduced.
Use the existing Windows setup only if the installation already needs it.

With jobs idle, use the owned launcher:

```powershell
.\scripts\Start-Windows.ps1 -Stop
.\scripts\Start-Windows.ps1
```

Check normal authenticated capabilities, not Git HEAD alone. Preserve all
rollback tags. Source synchronisation does not transfer private databases,
photos, model caches or evidence. Unknown dress codes and saved styles remain
qualified facts, not validated event compliance.

## 13. Final activation, preservation and outstanding checks

- Activated Assistant `consolidated_v1`: grammar 1.9.0, registered selection 1.7.0.
- Activated Reviewer request 1.5.0 / feedback 1.7.0. Both consumers still advertise
  22 shared occasions. Reviewer has no numerical scoring. Existing
  `monitored_desktop_v1` admission is unchanged.
- Used normal user sign-in and read-only authenticated capability calls before
  and after activation. The temporary helper retained the token only in memory,
  blocked generation/extraction and exited after verification. No credentials
  were copied into this report or source.
- Restarted only verified owned backend processes for final activation. Frontend
  remained running. Earlier owned-service pauses/restarts were used for safe CPU
  admission and baseline verification, not unrelated service termination.
- Production build and TypeScript passed. Normal Reviewer browser tests passed
  113 with 11 explicit skips; the separate normal Chromium/real API workflow
  passed all three submissions and shut down its disposable server cleanly.
- The complete final affected backend suite passed 470, with 22 explicit skips:
  14 older genuine-CPU/API checks, seven older genuine-CPU checks and one separately
  configured disposable-browser check. They were not silently promoted to passes;
  the dedicated actual CPU and browser results above remain separate evidence.
- Live consumer table hashes match the original backup. Only the two documented
  configuration selectors changed. Student 1 recognition/visualisation source,
  models and device settings are unchanged; no model files were downloaded.
- Fresh garment recognition was **not** run. The current extraction workflow,
  source validation, monitoring and status paths received CPU/mock/browser
  regression coverage. A new real extraction still needs fresh games/jobs and
  monitored-desktop confirmation plus full admission; no attempt was consumed.
- No screenshot, video or browser trace was captured. No inference was triggered
  merely by opening history or capability pages.
- No claim of independent human fashion validation, broad NLP accuracy, complete
  historical lint repair, 200-garment support or five-second NFR acceptance is made.

### Final Git state

Local/main and directly queried remote/main remain
`22487c3d279e1776b43ad39d4e1c929bfdfca7da`. **The new implementation is the local
working-tree implementation; it has not been committed or pushed.** This is
not a claim that remote main already contains the activated code.

At closeout: 260 index-only deletions, 16 modified tracked files and 27 untracked
files. The latter include this task's additive modules/tests/report and the two
pre-existing untracked architecture/handover documents. Those two documents were
preserved without alteration. This task's private environment/backups, fresh execution evidence, live databases
and model caches were not added to tracking. Existing project model resources
and historical artefacts retain their previous tracking status. Local generated
cleanup files remain on disk.

All 14 original annotated checkpoint objects are unchanged; the two documented
new/restored checkpoint tags are local only. There are no new branches/worktrees,
reset, history rewrite or remote push. Review the implementation/report before
any subsequent commit-and-push handoff. Teammate pull instructions above apply
only after that later reviewed delivery.

## 14. Source map

| Source | Symbols and current line ranges |
|---|---|
| `backend/app/domain/value_objects/request_local_source_codec.py` | _source_shape 25-26; pack_sources 29-58; unpack_sources 61-107 |
| `backend/app/application/nlp/consolidated_input.py` | one_edit 19-25; correct_nonwords 28-48; normalize 51-56; normalize_review 59-65 |
| `backend/app/application/nlp/own_appearance_request.py` | own_style 12-17 |
| `backend/app/development/mixed_wardrobe/semantic_consolidated_source.py` | mandatory_negation_projection 20-44; resources 46-48; context_details 50-73; analyze 75-371 |
| `backend/app/development/mixed_wardrobe/semantic_consolidated.py` | policy 26-30; identity 33-38; model_identity 41-46; _signature 49-52; decide 57-64; score 67-86; score_purpose 89-90; choose 93-120; resolver 123-164; propose 167-180; checked_analysis 183-193; document 196-215 |
| `backend/app/development/mixed_wardrobe/semantic_category_consolidated.py` | identity 14-14; model_identity 15-15; old_proposal 17-18; propose 20-21; checked_analysis 23-25; document 27-44 |
| `backend/app/application/recommendation/registered_recommendations_v13.py` | guarded_propose 25-34; guarded_document 36-44; enabled 46-49; resources 51-59; restore_rows 61-81; _valid_personal 83-92; RegisteredStore 94-199; owns 201-207; record_from_conn 209-214; present_record 216-241; capabilities 243-251; submit 253-288; feedback 290-309 |
| `backend/app/application/recommendation/registered_archive_resources.py` | checkpoint_reader_version 7-22; accepts_resources 24-69 |
| `backend/app/application/recommendation/registered_recommendations.py` | active 20-25; __getattr__ 27-27; guarded_propose 31-31; guarded_document 32-44; _reader 46-60; _version 62-71; restore_rows 73-103; record_from_conn 105-108; present_record 110-111; submit 113-141; feedback 143-149 |
| `backend/app/application/outfit_review/review_request_v15.py` | policy_identity 14-20; objective 45-56; plan 59-64; ObjectiveDocument 67-105; _interpret_core 108-148; validate_core 151-164; interpret 167-169; field_normalization 172-174; project_sources 177-201; _interpret 204-207; validate 210-218 |
| `backend/app/application/outfit_review/shared_occasion_adapter_consolidated.py` | activity_source 9-25; events 27-75; SharedReviewOccasion 81-91 |
| `backend/app/application/outfit_review/review_feedback_v17.py` | refine 16-92; _build 95-96; build 99-101 |
| `backend/tests/conftest.py` | isolated_environment 21-23 |
| `backend/tests/test_registered_confirmation_evidence.py` | row 15-19; field 22-23; test_current_existing_owner_event_is_reused_read_only_and_deterministically 26-33; test_existing_confirmed_canonical_style_retains_legacy_source_bytes 37-43; test_wrong_stale_or_unconfirmed_review_cannot_qualify 47-58; test_garment_edit_event_binds_the_registered_garment_not_processing_item 61-65; test_explicit_typed_unknown_is_not_replaced_by_older_style_confirmation 68-75; test_candidate_acceptance_and_unchanged_prefill_are_not_human_evidence 78-81; test_authenticated_ordinary_edit_persists_only_changed_canonical_fields 84-95; test_unknown_edit_withdraws_previous_qualification_without_qualifying_it 98-104; test_existing_saved_style_confirmation_needs_no_second_confirmation 107-118; test_model_only_saved_values_stay_unqualified 121-123; test_ordinary_tag_edit_still_requires_exact_client_revision 127-138; test_owned_registered_query_reaches_hard_and_optional_comparators_without_reconfirmation 142-166 |
| `frontend/components/OutfitReviewPilot.tsx` | 1-279; version binding/rendering and focused browser controls |
| `frontend/components/PilotOccasionReview.tsx` | 1-74; version binding/rendering and focused browser controls |
| `frontend/lib/occasion-feedback-copy.ts` | 1-159; version binding/rendering and focused browser controls |
| `frontend/tests/consolidated-review.spec.ts` | 1-35; version binding/rendering and focused browser controls |
| `frontend/tests/outfit-review-pilot-analysis.spec.ts` | 1-919; version binding/rendering and focused browser controls |

New test sources include `test_consolidated_handoff.py`,
`test_consolidated_interview.py`, `test_consolidated_appearance.py`,
`test_consolidated_objectives.py`, `test_consolidated_typo.py`,
`test_consolidated_sports.py`, `test_consolidated_fresh_defects.py`,
`test_consolidated_actual_cpu.py`, `test_source_compression_boundaries.py` and
`test_source_compression_integration.py`. The frozen language plans are
`backend/tests/fixtures/consolidated_language_checks.json` and
`consolidated_correction_checks.json`. Actual model results remain private.

## 15. Limitations

Software checks and authored fixtures are not human fashion validation. The
occasion/style mappings, compatibility conventions and fixed weights remain
project heuristics. No fit, body-shape, material, comfort, weather or sports
performance facts were invented. The wardrobe currently available for source
profiling is smaller than the historical 58-source demonstration. Full cold/warm end-to-end profiling, large-wardrobe
and five-second NFR acceptance remain unestablished. Timed source capture, codec,
source restoration and actual model-load/warm language operations are reported
separately; the task did not fabricate unmeasured transaction or scoring timings. Spelling and English
coverage remain bounded; targeted repair success is not general NLP accuracy.
