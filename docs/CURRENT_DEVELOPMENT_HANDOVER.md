# Smart Wardrobe — Current Development Handover

**Inspection date:** 5 December 2026, Asia/Kuala_Lumpur  
**Inspected repository:** `C:\Users\chong\Desktop\Smart Wardrobe\smart-wardrobe-clean`  
**Current source:** `22487c3d279e1776b43ad39d4e1c929bfdfca7da`, `main`  
**Previous confirmed remote baseline:** `056ad7c7f5aaf4794e555a883a7215a0f4d222a3`  
**Scope:** inspection and documentation only; no implementation, configuration, database or garment-evidence changes.

## 1. Executive handover

The implementation is synchronised at source level: local HEAD, cached `origin/main` and GitHub's directly queried main all equal `22487c3d279e1776b43ad39d4e1c929bfdfca7da`. There is one new commit after the previous baseline, labelled **“everything”**.

That commit includes:

- request-local contextual policy reuse and a pinned archive for earlier recommendation resource identities;
- a versioned lossless compressed source-table writer/reader;
- changes to Reviewer monitoring, preparation and guard timing;
- a small garment-card category presentation change;
- performance and teammate verification documents, test source, Student 1 test evidence and substantial temporary/generated files.

The earlier performance document's description of compression and monitoring work as “uncommitted” is now historical. Those changes are **committed and pushed**. This does not establish that every included change has completed its own acceptance verification.

The policy-reuse optimisation has documented before/after decision parity and genuine browser successes. Compression has one focused test function and source-level safeguards, but the available evidence does not establish its complete boundary, historical-reader and mixed-version rollback matrix.

No service was listening on local ports 3000 or 8000 during this inspection, and no matching application Python/Node process was found. Therefore the current report can verify **configured selection**, committed code and retained activation evidence, but cannot claim the optimised backend is currently running on this PC.

Two important outstanding issues are separate:

1. Assistant proof capacity and request phrasing can fail at different stages. The retained `I want to wear smart casual.` request returned a downstream 503, while source also contains a bare-style framing restriction that warrants a narrowly isolated follow-up.
2. Reviewer `Do I look smart casual?` has an actual retained interpretation failure. Existing objective matching covers `Does this outfit look smart casual?` and `I want to look smart casual.` but not the first-person question in its direct objective rule. The exact complete dependency/assembler failure trace is not retained here.

The next work should close the already implemented compression's verification and reconcile operational evidence before another feature expansion. No new implementation is authorised or performed by this handover.

## 2. Inspection method and limits

Inspected:

- current Git commit, status, remote URL, divergence and direct remote refs;
- source changes from the requested baseline;
- selected local environment values, without exporting secrets;
- relevant active Assistant/Reviewer, policy, scoring, history, codec and monitoring source;
- source tests and retained XML/JSON/Markdown verification evidence;
- aggregate live-database metadata using SQLite `mode=ro` only.

Not performed:

- Git fetch/pull, tag creation, commit, push, reset, checkout or worktree operation;
- model loading, tokenisation, NLP inference, recognition, benchmarks or new regression runs;
- authenticated browser/API execution, service startup or restart;
- screenshots, video or traces;
- source/configuration/database correction or historical evidence rewriting.

A direct `git ls-remote` query was used instead of fetch to avoid updating local Git references during this inspection. Source tests establish intended checks; they are not counted as newly executed.

The IDE/environment path `C:\Users\chong\OneDrive\Desktop\Smart Wardrobe` is a different repository location: it reported an unborn `main` with no commits. It is not the implemented checkout. All substantive commands for this task used the explicit repository path above. Future operators must verify their working directory before Git or startup commands.

## 3. Git state and developer synchronisation

### 3.1 Exact state at inspection

| Item | Finding |
|---|---|
| Branch | `main` |
| Local HEAD | `22487c3d279e1776b43ad39d4e1c929bfdfca7da` |
| Cached origin/main | Same commit |
| Direct GitHub main | Same commit, verified with `git ls-remote origin refs/heads/main` |
| Remote | `https://github.com/khro420/smart-wardrobe.git` |
| Ahead / behind | 0 / 0 against cached origin/main, whose hash also matched the direct query |
| Tracked modifications / staged changes | None |
| Pre-existing untracked file | `docs/FINAL_SYSTEM_ARCHITECTURE.md` |
| New output of this task | `docs/CURRENT_DEVELOPMENT_HANDOVER.md` |
| Existing local changes discarded | None |

The earlier architecture report remains untracked and unchanged. Its baseline is 056ad7c and its performance/source-codec statements must not be treated as a current description without this handover.

### 3.2 Commit since the previous baseline

| Commit | Recorded date | Message | Scope |
|---|---|---|---|
| `22487c3d279e1776b43ad39d4e1c929bfdfca7da` | 4 December 2026, 23:44:22 +0800 | `everything` | 868 changed paths; 25,277 insertions, 28 deletions |

Changed-path distribution from the baseline:

| Group | Paths |
|---|---:|
| Root report/handover documents | 4 |
| Backend | 37 |
| Documentation | 57 |
| Frontend | 1 |
| `tmp/` | 769 |
| Total | 868 |

Twenty-four added/changed vendor paths are compiled `__pycache__` files. The temporary tree includes test-generated artefacts and diagnostic scripts; Student 1 documentation includes retained fixtures/media and runtime artefacts. These are already part of the remote commit, not untracked local work.

This is an unusually broad commit for the small implementation delta. Before a future repository-cleanup proposal, classify these files for reproducibility, privacy and historical-evidence needs. This task does not delete or rewrite them and does not claim that credentials were found.

The tracked implementation delta is limited to:

~~~text
backend/app/application/outfit_review/gpu_activity.ps1
backend/app/application/outfit_review/guard.py
backend/app/application/outfit_review/student1_review_execution.py
backend/app/application/recommendation/config/registered_pre_context_performance_resources.v1.json
backend/app/application/recommendation/quality_context.py
backend/app/application/recommendation/registered_archive_resources.py
backend/app/application/recommendation/registered_recommendations.py
backend/app/development/student1_desktop_experiment.py
backend/app/domain/value_objects/request_local_source_codec.py
frontend/app/wardrobe/page.tsx
~~~

Four backend test files were added/changed: contextual cache, source compression, desktop experiment and normal Student 1 review execution tests.

**No NLP interpretation source, occasion mapping, scoring-weight policy, preference formula, historical assessment builder or Student 1 recognition model was changed in this commit.**

### 3.3 What is and is not synchronised

- All committed implementation changes above are present locally and on remote main.
- The architecture report is local-only because it is untracked.
- This handover is also local-only until separately committed.
- Existing private configuration, database, model resources and private execution evidence are machine-local. Matching Git HEAD does not synchronise them.
- The latest December 4 performance document refers to private runtime files that are not available in this checkout. The older December 3 private verification directories are available.
- The teammate's current processes/configuration were not directly inspected. Remote source equality is not proof of cross-machine activation.
- No further uncommitted compression implementation exists in this inspected working tree.

### 3.4 Checkpoints

All 14 existing local Smart Wardrobe tags were also present in the directly queried remote tag list. They are annotated checkpoint objects; peeled target commits are listed in Section 11.

**Discrepancy:** `docs/ASSISTANT_CONTEXT_PERFORMANCE.md` says that `smart-wardrobe-pre-context-performance-v1` exists at 056ad7c. That tag is absent both locally and remotely. The baseline commit itself still exists. Do not assume the named checkpoint was preserved. No tag was created to repair the documentation during this task.

## 4. Current configured implementation

### 4.1 Configured versions versus active process

| Consumer/component | Selected source/configuration |
|---|---|
| Assistant semantic profile | `shopping_purpose_v1` |
| Assistant internal grammar | `hybrid-semantic-intent-1.8.1` |
| Registered recommendation selection | `registered-wardrobe-quality-1.6.2` |
| Recommendation quality profile | `registered_wardrobe_quality_v1` |
| Final score profile | `wardrobe_quality_scoring_v1` |
| Shared occasion bundle | `context_22_v2`, 22 contexts |
| Shared context relevance policy | `context-relevance-policy-2.1.0` |
| Reviewer request | `outfit-review-request-1.4.0` |
| Reviewer feedback | `active-review-request-feedback-1.6.2` |
| Reviewer admission | `monitored_desktop_v1`, development-only activation |
| History retention | `account_completed_100_v1` |
| Source table format | v1 writer for small tables; conditional compressed v2 for oversized physical tables |
| Current live activation on this PC | **Not verified: services not running/listening during inspection** |

The often quoted “Assistant 1.8.0” is an earlier upgrade label. The current source capability's grammar string is 1.8.1. Grammar, selection, model, request and assessment versions must not be conflated.

### 4.2 Relevant environment selectors read from the existing local file

~~~dotenv
SMART_WARDROBE_ENVIRONMENT=development
SMART_WARDROBE_AI_MODE=production
SMART_WARDROBE_DATA_DIR=../storage

SMART_WARDROBE_RECOMMENDATION_PROFILE=registered_wardrobe_quality_v1
SMART_WARDROBE_REGISTERED_PRACTICAL_ENABLED=true
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=shopping_purpose_v1

SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE=context_18_v1
SMART_WARDROBE_ASSISTANT_SCORING_PROFILE=experimental_compatibility_decision_v1
SMART_WARDROBE_WEARER_CATEGORY_PROFILE=gender_category_v1

SMART_WARDROBE_OUTFIT_REVIEW_ENABLED=true
SMART_WARDROBE_OUTFIT_REVIEW_ADMISSION=monitored_desktop_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.4.0
SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.2

SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=account_completed_100_v1
SMART_WARDROBE_RECOMMENDER_CANDIDATE_ENABLED=true
~~~

This is an allowlisted excerpt, not a full configuration export.

The foundational `context_18_v1` setting remains a startup dependency of the older composition root. The selected registered consumer overlays the actual `context_22_v2` implementation. Similarly, the older scoring-selector name remains a composition dependency; the final registered score uses the quality wrapper. Do not “correct” these names by guessing.

The experimental candidate flag does not replace the normal consumer path. Its UI additionally requires Next development mode and the explicit `?development=recommender` entry, with server-side checks retained.

## 5. Functional implementation summary

### 5.1 Homepage

Home uses eligible confirmed garments scoped to authenticated account and selected wearer. It supports upper+lower, upper+lower+outerwear, one-piece, and one-piece+outerwear.

It enumerates valid structural candidates and selects uniformly using reservoir sampling, excluding the immediately previous complete outfit when another eligible combination exists. If there is only one valid combination, repetition is allowed. A new page visit/refresh creates a new flow key; same-key duplicate delivery remains idempotent.

Home does not call NLP or apply Assistant preference/compatibility ranking. Structural validity is not a fashion-quality claim. Sampling scans O(N) candidates and retains O(1) selected candidates beyond wardrobe/generator storage.

No homepage implementation changed since 056ad7c. The December 4 retained teammate report records four different male-wearer API combinations with zero immediate repeats. That is sampled evidence, not exhaustive new verification.

### 5.2 Outfit Assistant interpretation

The active registered facade calls the shared source-bound language path:

1. Validate input, account/wearer and request identity.
2. Normalise bounded conversational forms while retaining original source spans.
3. Parse with existing spaCy.
4. Compile garment values, scope, AND/OR, negation, quantifiers and bounded optional preference.
5. Prefer grounded deterministic context recognition.
6. For an eligible unresolved activity/purpose only, score fixed context hypotheses with local MiniLM.
7. Verify source ownership, role, scope, threshold separation and source/model/policy identity.
8. Build the typed request and execute against confirmed registered sources.

MiniLM is `cross-encoder/nli-MiniLM2-L6-H768`, revision `b95119ce93d3e065de6214e38cd4a97b0f2f2c6d`. It selects occasion meaning; it does not generate garments, attributes or free-form fashion advice. spaCy supplies syntax, dependency attachment and actor/role information.

The source policy retains three logit-margin floors:

~~~text
entailment - neutral       >= 0.8596328496932983
entailment - contradiction >= 2.1221579909324646
best-support separation   >= 1.6028280407190323
support = min(entailment-neutral, entailment-contradiction)
~~~

These are not probabilities. Model execution retains 8 GiB cold-load and 2 GiB runtime available-RAM checks. No models were run to investigate this handover.

### 5.3 Mandatory filtering and evidence

Only owner/wearer-scoped eligible registered garments enter the current consumer source catalogue. The reused engine's development-directory location does not make these synthetic garments.

Conditions preserve exact garment scope and same-member conjunctions. Pass/Fail/Unknown is authoritative:

- confirmed shorts fail a matching mandatory prohibition;
- unknown colour/material/category does not satisfy a mandatory condition;
- OR, negation and quantifiers do not erase unknown evidence;
- a colour from trousers cannot satisfy a top's required colour;
- an exact explicit style request is not discharged by a related-style relevance score.

Source snapshots, confirmed descriptions, current media and provenance are bound into the proof. Suggestions/predictions are not silently converted into owner-confirmed facts.

The source count limit remains **100 captured sources**; compression does not expand the supported wardrobe count.

### 5.4 Relevance, compatibility and preference scoring

The exact final formula remains:

~~~text
T = (3/5)R + (1/5)C + (1/5)P
  = 60% relevance + 20% compatibility + 20% preference
~~~

Weights and component totals use exact fractions. Mandatory filtering occurs before weighted ranking.

**Context relevance:** for each base garment, take its best qualified saved-style relation to the target: exact=1, approved related=3/4, unrelated known=0; then average over base garments, excluding outerwear. An implicit occasion target generally ranks known styles rather than imposing an invented hard style ban. The sporty appearance gate and explicit restrictions retain their own requirements.

For volleyball, badminton and running/jogging only:

~~~text
R = (4/5) R_style + (1/5) A
A = matching applicable soft category defaults / applicable defaults
~~~

Defaults favour short-sleeve upper evidence and shorts. Mandatory category/sleeve conditions suppress the affected default; explicit optional wishes disable category defaults. General gym/weights does not infer a strict shorts rule.

**Compatibility:**

| Factor | Nominal weight | Bounded convention |
|---|---:|---|
| Colour | 35% | Same/neutral=1; adjacent/opposite supported hue=3/4; other supported hue=1/4 |
| Style | 25% | Equal=1; approved adjacent=3/4; other=1/4 |
| Pattern | 20% | One plain=1; both plain=3/4; identical nonplain=1/2; different=1/4 |
| Layering | 15% | Recorded outer sleeve at least as long=1; shorter=1/2 |
| Silhouette | 5% | Recorded fitted+relaxed=1; both fitted=3/4; both relaxed=1/2 |

Structurally NotApplicable factors leave the denominator. Unknown applicable factors retain weight without fabricated earned value. Standalone one-piece compatibility uses an explicit neutral **1/2** no-pair reference.

**Preference:** existing colours/styles/categories/formality groups use weighted utilities:

~~~text
P_stored = sum(importance * supported utility) / sum(positive importance)
~~~

Importance is finite in [0,1]; default missing weight is 1, zero is inactive. Duplicated contextual style semantics are masked under the existing denominator rule. Exact complete-outfit saved Like/Dislike takes precedence, contributing 1/0 respectively. With neither applicable feedback nor usable preference source, the reference is 1/2.

The fixed weights, colour relationships and style adjacency are project conventions, not independently calibrated fashion truth. No scoring policy changed in 22487c3.

### 5.5 Ranking, alternatives and explanations

Baseline ordering is descending T/R/C/P followed by stable identity. Equal maximum-T candidates can use least base exposure, then garment exposure, then R/C/P/identity. Diversity does not broadly replace a better-scoring outfit with a worse one.

The bounded optional-wish mechanism may choose a supported wish within the existing trade-off envelope: no R loss, at most .02 T, .10 C and .10 P loss. It adds no new global score weight.

Alternatives preserve the captured request and mandatory conditions, exclude seen complete combinations and stop at ten total results. Continuation is not available for every optional-request profile.

Explanations distinguish:

- recorded target match;
- best available style compromise;
- a combined-ranking trade-off;
- missing evidence;
- no eligible mandatory match.

The inactive candidate's broader conversational state, negative/multiple preferences and free multi-turn refinement are not all stable consumer capabilities.

### 5.6 Preferences, feedback and history

Preference saving is atomic across the normal groups and scoped to wearer. Exact-outfit ratings start neutral unless saved for that complete identity; shared garment overlap is not a saved Like. Ratings show saving/success/error states.

Separate bounds remain:

| Mechanism | Bound |
|---|---:|
| Recent diversity exposure | 10 outfits |
| Saved exact-outfit feedback entries | 20 per wearer |
| Alternative lineage | 10 results total |
| Recommendation History retained completed interactions | 100 per account |
| Normal history page | 12 records |
| Backend history query | 1–100/page; default 50 |

Recommendation History is read-only: opening it uses versioned snapshot/proof readers, not new inference/generation. Current save/try-on eligibility remains distinct from historical readability. FIFO pruning is transaction-bound and preserves required idempotency/lineage information; it does not remove garment inventory or saved outfits.

December 4 teammate preference storage/isolation passed in a disposable copy. At that earlier capacity-blocked stage, new result rating, alternatives and history were blocked—not proven broken. Later optimisation evidence reopened one historical shopping result. Do not promote that one result into complete fresh verification of all feedback/history actions.

### 5.7 AI Outfit Review

Normal workflow remains:

1. Upload a consented temporary photo.
2. Choose disclosed automatic Student 1 extraction or manual garment entry.
3. Run automatic readiness before the single extraction request.
4. Poll/recover saved extraction status; never duplicate the POST.
5. Correct and explicitly confirm garment facts and recorded layer order.
6. Enter a natural-language question only.
7. Assess typed requirements/objectives with request 1.4.0 and feedback 1.6.2.
8. Display Verdict, Why, What could be better and Things to know.

Advanced manual request controls are removed from the normal UI. Historical API fields/readers remain. Current photo storage has absolute 900-second expiry, 16 cached request results and a 12/minute request rate. Extraction requires user permission and retains one-attempt restrictions.

Reviewer NLP shares model resources and occasion authority with the Assistant but uses its own assessment-intent parser and garment-reference logic. It is not the Assistant generation endpoint. Qualitative assessment has no R/C/P fashion score.

Typed objectives include appearance, colour coordination/contrast, style continuity/contrast, occasion, dress code and mandatory conditions. Equal confirmed colours/styles do not achieve intentional contrast. Combined objectives retain individual outcomes. Feedback 1.6.2 prioritises unresolved/conflicting/unmet requirements and goals; positive reassurance requires the relevant typed conditions to be established.

Conditional suggestions need supported evidence and cannot contradict protected garments or mandatory attributes. They describe hypothetical options, not an invented owned replacement or guaranteed venue compliance.

The normal recognition source remains Student 1, not Qwen. Inactive Qwen research and Formal E4 evaluation stay separate.

## 6. Recent performance, capacity and monitoring work

### 6.1 Proven hotspot and implemented optimisation

The retained performance account profiles a saved 58-source shopping proof containing 2,640 candidate combinations. Under profiling:

- total independent pass: **217.83 seconds**;
- 5,790 shared occasion policy-load calls: **192.93 cumulative seconds**;
- context-registry loading: **156.51 cumulative seconds**.

These cumulative times overlap and must not be added.

`QualityContextEvaluator` now keeps the resolved objective for its immutable request in that evaluator instance. A changed request triggers another resolution. A failed resolution is not marked cached. Each producer/verifier/evaluation pass has its own evaluator. Candidate enumeration, eligibility, arithmetic and score tie-breaking are unchanged.

The exact retained decision reportedly matched before/after, including digest:

~~~text
e6206601f4bd3e4830c6f2bef34000063a7ebb9b8f33e23cb8314b19f9b60c23
~~~

The profiled pass decreased from **217.83 to 24.34 seconds**, approximately 8.95×. This matched proof/profile comparison is the strongest stated parity measurement. It is not a general performance distribution or NFR acceptance.

### 6.2 Recorded before/after measurements

Evidence source: `docs/ASSISTANT_CONTEXT_PERFORMANCE.md`. Scripts are retained under `tmp/`. Their private runtime output directories are not available here, so the following are **retained document-reported measurements**, not freshly reproduced or independently corroborated from raw timing output in this task.

| Request/workload | Earlier live baseline | Later isolated API | Later live browser |
|---|---:|---:|---:|
| General outfit | 18.98 s | 27.72 s | Not recorded |
| Running | 23.66 s | 12.23 s | Not recorded |
| Volleyball | 23.17 s | 11.78 s | Not recorded |
| Shopping | 381.86 s | 22.12 s | 22.69 s |
| Retail therapy | 307.78 s | 22.52 s | 30.01 s |
| Explicit black top | Not recorded | 12.11 s | Not recorded |
| Saved historical shopping read | Not recorded | 7.91 s | Not recorded |

Live-before and isolated-after are different environments, caches, load and history. They are not a controlled paired benchmark, and the general request's isolated sample is slower.

A separate instrumented shopping call took 31.12 seconds: initial selection 4.61 s; two independent selections 4.34/4.42 s; seven captures approximately .84–.97 s each; mirror persistence .03 s. Two presentation calls took 2.48 s each and include nested capture work. The encompassing recommendation operation was 23.59 s. These are nested/overlapping timings, not additive disjoint stages.

The first browser shopping run returned Selected in 32.55 seconds but its assertion counted an unrelated page alert. A later assertion scoped the error check to the recommendation outcome. Retain the initial assertion failure; it is not the same as a failed recommendation.

### 6.3 Committed, pushed and activated?

| Question | Finding |
|---|---|
| Cache code committed? | Yes, in 22487c3 |
| Cache code pushed? | Yes, current GitHub main matches |
| Previous identities archived? | Yes, 12 registered-version resource dictionaries in a fixed-hash resource |
| Genuine success after restart recorded? | Yes, performance document reports backend-only restart and two real Chrome requests |
| Local backend currently running? | No listener/process observed |
| Current authenticated activation verified today? | No |
| Compression included in the same commit? | Yes |
| Compression's complete acceptance established? | No |

Do not label the optimisation “uncommitted” based on the document's at-the-time narrative. Do not label it “currently active on this PC” solely because it was once activated.

### 6.4 Exact source-proof limits

`request_local_source_codec.py` currently declares:

~~~text
MAX_SOURCES        = 100
MAX_SOURCE_BYTES   = 262144       # 256 KiB
MAX_TABLE_BYTES    = 3145728      # 3 MiB encoded physical table
MAX_BLOBS          = 300
MAX_EXPANDED_BYTES = 26214400     # 25 MiB reconstructed source total
~~~

The December 4 initial teammate trial reports capacity-triggered 503 responses for 14 Assistant prompts on its full processed demo wardrobe. That establishes a downstream failure, not fourteen semantic failures.

A later performance inspection measured **3,139,490 bytes**, leaving only **6,238 bytes** below the 3,145,728-byte physical ceiling. These refer to retained states/captures at different stages; the near-limit sample is not itself over the ceiling.

**This PC's read-only database inspection found 60 garment rows, 55 stored registered selection proofs, and 100 nlp_chats rows.** All 55 inspected stored source tables were v1; their maximum canonical encoded size was **837,842 bytes**. Row counts are not current eligibility counts. Stored snapshots are not a newly captured full wardrobe. This does not reproduce or disprove the teammate's large-source failure.

### 6.5 Compression implementation status

Current implementation:

1. Deduplicate exact UTF-8 leaf bytes for description/raw category JSON channels.
2. Produce the existing v1 table if it fits.
3. If v1 exceeds 3 MiB, use a v2 envelope and zlib level-9/base64 leaves.
4. Retain the unchanged 3 MiB physical envelope ceiling.
5. Decode both v1 and v2.
6. Bound each decoded leaf by recorded byte count and the existing 256 KiB maximum.
7. Verify strict base64, zlib EOF/no trailing data/no unconsumed tail, UTF-8, exact byte count, SHA-256, distinct leaves and valid references.
8. Reconstruct canonical descriptions; preserve raw strings exactly.
9. Enforce per-source and expanded-total bounds; reject unused blobs.

This is lossless representation, not evidence deletion or model compression. High-entropy data may remain too large; there is no guarantee every 100-source wardrobe fits.

The legacy codec constant remains v1 while the physical table's own version can be v2. The reader explicitly dispatches on that nested version. A pre-compression reader cannot be assumed to understand newly written v2 tables merely because outer historical selection versions match.

The added focused test has **one test function**: v1 round-trip; forced v2 round-trip with a monkeypatched 12,000-byte table limit; rejected changed digest and decoded byte count. Test existence is verified; its own separate retained execution result was not found in this checkout. The performance document's 113-pass count does not isolate comprehensive compression acceptance.

Still needed before calling capacity work complete:

- exact real 3 MiB boundary and 256 KiB/100-source boundaries;
- incompressible and highly compressible data;
- malformed base64, truncated/trailing/multiple zlib streams, expansion beyond declared length;
- aggregate decode memory bounds and repeated/unused/invalid references;
- actual oversized retained source table, without changing evidence;
- signed write/read, all relevant historical versions and rollback with v2 records;
- larger encode/decode cost measured separately from policy evaluation.

The decoder materialises bounded leaves before checking reconstructed aggregate size. Its peak allocation is not established by the simple round-trip test; include it in targeted capacity verification rather than claiming the 25 MiB reconstructed limit proves an equal transient memory cap.

### 6.6 Historical proof compatibility

The pre-performance resource archive contains exact dictionaries for registered selection 1.0.0 through 1.6.2 (12 entries). Its inspected SHA-256 matches the code-pinned value:

~~~text
ba6b1c54cdd33bdca5c194eff66bcdc4a49593e91abb272c31f8cc7e37a191ae
~~~

The dispatcher adds old shopping and attribute resources to the corresponding historical-reader route. A test accepts the pinned old dictionary and refuses an altered quality implementation fingerprint.

The performance document records reopening one historical shopping proof and exact full-decision parity on the frozen proof. This supports that route, not every historical combination/version or newly compressed proof.

Preserving old readers is not permission to accept arbitrary resource identities. Reversing hashed implementation changes must retain authenticated access to records produced both before and after them.

### 6.7 Additional monitoring changes in the same commit

These changes are separate from recommendation optimisation:

| Area | Actual change |
|---|---|
| GPU counter collection | Replace multiple PowerShell pipelines with one explicit scan retaining validation and observed IDs |
| Jobs | Group-visualisation `draft` is no longer counted as an active GPU job |
| Initial telemetry grace | First-measurement wait increases from 10 to 30 seconds |
| Strict/shared preflight wait | Increases from 20 to 60 seconds; quiet interval count remains five |
| Guard safe check | Recheck safety stop/freshness after an identity scan |
| Review GPU snapshot | At most three complete metadata snapshot attempts, only for NoSuchProcess at the GPU-process-identity preparation stage |
| Runtime model-worker scan | Run expensive enumeration outside the GPU activity-reader lock; verify worker state after reacquiring |
| Engine labels | Empty engine suffix can be represented; positive unknown activity still refuses |

These are not additional model inference retries. However, “no retries” in older broad descriptions needs qualification: the current code retries a narrowly defined **pre-execution metadata snapshot**, not a failed extraction.

The strict 0.1% threshold, runtime freshness limit, RAM/VRAM floors, owner/job checks and one-attempt record remain. Initial grace/preflight timing nevertheless changed in shared guard code; do not describe all monitoring behaviour as byte-identical to 056ad7c.

### 6.8 Remaining performance bottlenecks

Measured evidence still shows:

- full candidate enumeration and independent repeated selections;
- repeated source capture/validation;
- repeated result presentation with nested source work;
- historical verification requiring an independent selection.

The profile does not establish compression as the latency hotspot. Avoid optimising or removing safety checks speculatively. Browser samples around 23–30 seconds leave limited practical margin under variable load; no latency guarantee is established.

NFR-02, broad capacity acceptance and deferred 200-garment expansion have not become passed requirements through this optimisation.

## 7. Known language limitations

No fresh model execution was performed. The following separates retained outcomes from source-based findings.

| Request / class | Retained actual behaviour | Source-based diagnosis | Classification / next evidence |
|---|---|---|---|
| Assistant: `I want to wear smart casual.` | December 4 trial: HTTP 503 PersistenceFailure among the capacity-blocked requests | `semantic_shopping_source.analyze` also contains a no-context formality/style gate requiring `outfit/clothes/clothing` framing. This exact request lacks those words. The style value itself is supported. | Confirmed downstream capacity failure; additional source-visible conversational framing restriction. Do not misreport the 503 as proof of an NLP refusal. After capacity is verified, isolate the existing parser evidence before deciding a small correction. |
| Reviewer: `Do I look smart casual?` | “Some request details need clarification… Which confirmed outfit or appearance relationship…” | Direct objective RULES match `does this/my outfit look` or `I want…look/dress`, not `do I look`. Parent conversational logic is broader but did not resolve this retained example. | Confirmed ordinary appearance-interpretation defect. Missing garment styles should produce evidence clarification after identifying the appearance goal, not ask what objective is wanted. Exact full dependency/assembler trace remains unavailable. |
| Combined shopping + style contrast | Retained question: `Is this suitable for shopping, and do my garments have contrasting styles?`. Shopping understood; occasion and style comparison unresolved because both styles unknown. | Comma/clause splitter and parent relation logic can retain multiple meanings; typed feedback cannot establish contrast from Unknown styles. | Intended evidence restraint for this observed case; not proof of complete matching/mismatch coverage. |
| Other combined occasion/contrast forms | Earlier genuine CPU tests and mocked fixtures cover defined objective forms | Whole-clause patterns, comma boundaries and preserved OR/conditional scopes remain bounded | Unsupported generalisation claims are unverified. Do not extrapolate one successful wording to every combined sentence. |
| General interview in Reviewer | Retained “Is this suitable for an interview? I must wear black trousers.” preserves the mandatory mismatch and explicitly does not infer employment formality | `review_conversation.events` uses `review.interview` when job/employment cues absent; resolves role or asks candidate/interviewer | Intended conservative differentiation. General interview is a Reviewer extension, not a 23rd shared common occasion. |
| Explicit job interview | Retained Reviewer job-interview question recognised; appearance unresolved on unknown styles | Shared professional.job_interview and disclosed smart-casual convention | Recognition supported; actual venue compliance not established |
| General interview in Assistant | No fresh comparison in this task | Deterministic event anchors map `interview` to `professional.job_interview` before a general Reviewer-style branch | Confirmed consumer policy asymmetry, not universal shared handling. Product decision needed before deliberately harmonising it. |
| Misspelled occasions | No held-out spelling matrix retained here | Exact lexical rules plus eligible MiniLM fallback; no generic spell-corrector | Unverified robustness. NLI may recognise a typo but admission/source scope may still refuse; no guarantee. |
| Misspelled styles/attributes | No general typo acceptance demonstrated | Closed lexical aliases/canonical values, strict typed verification, no fuzzy mandatory matching | Intended bounded safety with a usability limitation; valid misspellings are not automatically unknown physical evidence or a matched condition. |

### 7.1 Relevant distinctions

The current normaliser explicitly supports limited corrections, including `troussers → trousers`, `pants/trouser → trousers` and `gray → grey`, plus bounded conversational abbreviations. This is not arbitrary spelling correction.

Appearance support is not absent merely because a sentence fails. The Reviewer supports eight named style goals through declared forms. The documented failing first-person question is a **coverage/binding problem**, not an unsupported style taxonomy value.

The Assistant's context-free style gate is stricter than ordinary wording requires. The source alone identifies the gate, but a new model-free source replay or separately authorised parser execution is needed to record the exact final path once proof capacity no longer masks it.

Changing Assistant general interview to a nonemployment context would change interpretation policy; it should not be bundled silently with a minor wording fix.

Unknown colours/styles must remain Unknown. “Both styles unknown” is not intentional contrast, mismatch or a reason to manufacture replacement garments.

## 8. Current occasion knowledge base

Authority: `backend/app/application/recommendation/config/shared_occasion_policy.v1.json`; bundle `context_22_v2`; SHA-256 `c889d1117d0efc35fe35c388582d690154433405c15a2ac7b865628be0032738`.

The table lists the underlying no-code accepted-style predicate. It is **not** a claim that all other styles are hard-excluded by the active Assistant. Its implicit quality target can rank other qualified known styles as lower-relevance compromises, subject to the independent safety/mandatory gates. Reviewer compares an existing outfit instead of selecting a candidate.

| Context | Primary target | Underlying accepted saved styles | Role / optional category policy |
|---|---|---|---|
| ceremony.wedding | smart casual | smart casual | Guest assumption disclosed; specialised roles outside ordinary policy |
| social.date | smart casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| social.meal | smart casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| professional.job_interview | smart casual | smart casual | Unspecified/candidate/interviewer; no verified employer code |
| academic.presentation | smart casual | smart casual | Presenter/unspecified smart casual; attendee casual or smart casual |
| everyday.academic_attendance | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| everyday.shopping | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| everyday.casual_outing | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| academic.library_study | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| academic.group_study | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| professional.office_day | smart casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| professional.workplace_meeting | smart casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| social.birthday_gathering | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| social.house_gathering | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| leisure.cinema_outing | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| social.cafe_meetup | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| leisure.city_sightseeing | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| travel.journey | casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| activity.sports_exercise | sporty | sporty | Recorded sporty condition; volleyball/badminton/running soft upper/lower defaults |
| leisure.outdoor_recreation | casual | casual, sporty | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| social.festival_carnival | streetwear | casual, streetwear | Ordinary participation; no automatic garment replacement or physical-suitability claim |
| social.general_party | smart casual | casual, smart casual | Ordinary participation; no automatic garment replacement or physical-suitability claim |

Additional rules:

- Wedding guest attendance can be assumed only as a disclosed provisional convention; it is not a wearer-stated fact. Specialised wedding roles do not inherit guest compliance.
- Interview roles are optional in the shared catalogue. The Assistant can use its disclosed smart-casual default without proving an employer code.
- Presentation attendee admits casual/smart casual; unspecified/presenter follows the provisional smart-casual target without inventing a role or university venue.
- Exact required style, category, colour, negation and known restrictions stay mandatory.
- Existing owner-declared explicit denies remain meaningful; they are not removed by soft relevance.
- Newer recreational defaults are soft and activity-specific, not category-level safety claims.
- General interview `review.interview` is Reviewer-specific and adds no new registered common context.

### 8.1 Supporting references and heuristic status

The inspected active occasion resources provide policy identities, basis/authority strings and implementation limits, **not citations to an academic or fashion study validating each target/accepted-style mapping**.

Relevant facts:

- `context_relevance_objectives.v1.json` declares its basis `unvalidated_normative_prototype` and objectives `prototype_convention`.
- `occasion_garment_preferences.v1.json` declares `owner_approved_recreational_appearance_default` and `human_validated=false`.
- `fashion_policy.py` declares human fashion quality `NOT_EVALUATED`.
- The separate `compatibility_references.v1.json` has `references: []` and `activation_approved=false`. It is not an active validated reference database for these rules.

Manually designed conventions without demonstrated external validation include casual shopping/study/travel targets; smart-casual wedding/interview/presentation defaults; streetwear festival target; style adjacency; colour/pattern/silhouette numerical values; the 60/20/20 weights; and recreational short-sleeve/shorts preferences.

Model/paper provenance for MiniLM, spaCy, YOLO or CatVTON does not validate these application-specific fashion mappings. No new web literature search was performed, and no supporting citation is invented.

For the FYP report, describe these as explicit, inspectable project heuristics. If stronger fashion-validity claims are desired, collect a documented external basis and genuine wearer/reviewer judgments separately. Do not tune the rules to simulated reviewer opinions and call that independent validation.

## 9. Verification status and evidence availability

### 9.1 Latest browser/API records

| Evidence and date | Actual result recorded | What it establishes / limits |
|---|---|---|
| `docs/FINAL_TEAMMATE_VERIFICATION.md`, 4 Dec | Home sampled pass; 14 Assistant 503s; preference persistence/isolation pass; Reviewer mixed results | Genuine browser/API account on isolated copy plus one live extraction. Initial capacity-blocked state, not the final post-optimisation state. |
| `docs/ASSISTANT_CONTEXT_PERFORMANCE.md`, 4 Dec | Isolated API successes and real Chrome shopping/retail success after backend restart | Later evidence that those paths completed. Raw private performance files unavailable locally; no full final all-feature acceptance. |
| Same performance record | Historical shopping reopened, 7.91 s | One prior proof/reader route, not all history versions or v2 compressed proofs |
| Teammate Reviewer extraction | Readiness 12.2 GiB RAM / 6255 MiB VRAM / zero jobs / five samples; elapsed 16.312 s; review_needed; exit 0 | One actual monitored extraction; predictions unconfirmed. Browser reload/correction/final confirmation not fully exercised in that trial. |
| `reviews/reviewer_question_only_20261203/BROWSER_FINAL.log` | 72 passed | Earlier latest question-only browser suite using mocked responses; actual log is locally available. |
| `reviews/extraction_retry_20261203_01/VERIFICATION.json` | Real Student 1 extraction; exit 0; lease/worker cleanup verified | Earlier real source example; different machine/session/photo from December 4 evidence; not fresh current-HEAD model validation. |

`reviews/` above abbreviates `%LOCALAPPDATA%/SmartWardrobe/reviews/`. Private evidence must not be copied wholesale into a public handover.

The teammate trial's unknown-style red-shirt/blue-trousers fixture is not genuine independent wearer validation. Its source is documented as a licensed real photograph; manually supplied test facts and model predictions retain their distinct origins.

### 9.2 Regression results

No new tests were run for this report.

| Suite/evidence | Pass / failure / skip/error | Status of evidence |
|---|---|---|
| Context optimisation focused scope | 113 passed | Reported in performance document; individual raw JUnit unavailable here |
| Broader context run | 301 passed, 1 skipped, 4 setup errors | Reported; release fixture expected SuitabilityRequestEvaluator but configured evaluator supplied construct. Four not established as passing. |
| Compression added test | One function covering round-trip/two tamper controls | Source inspected; no complete dedicated execution record identified |
| `student1-baseline.xml` | 26 passed, 22 failed | Raw XML inspected; sandbox permission issues |
| `student1-baseline-workspace-temp.xml` | 26 passed, 22 failed | Raw XML inspected; workspace-temp change alone did not resolve environment |
| `student1-baseline-isolated.xml` | 34 passed, 14 failed | Raw XML inspected; several legacy fixtures lack required wearer policy/details, with downstream missing IDs |
| `student1-legacy-policy.xml` | 29 passed, 19 failed | Raw XML inspected; incompatible selector diagnostic, not valid acceptance setup |
| `current-wearer-regression.xml` | 1 passed | Raw XML inspected; configured wearer/mock detector narrow control |
| Student 1 frontend lint | 84 errors, 23 warnings | Retained defect summary; no completed root-cause/current-impact classification |
| Dec 3 Reviewer final regression | 112 passed, 30 skipped; separate preserved scope 71 passed, 29 skipped; final exact-case 9 passed | Older private XML/logs retained; overlapping totals must not be summed into new coverage |
| Dec 3 garment modal expanded suite | 349 passed, 36 baseline failures, 1 skip | Historical baseline comparison retained; not fixed by this task or automatically invalidated by newer passes |

Student 1 raw XML references are under `docs/fyp_student1_testing/run-20261204-056ad7c/raw/`. The execution manifest explicitly says `incomplete`. Its one configured-wearer control does not establish that all 14 failed isolated tests are harmless.

The new Student 1 package also retains three actual GPU predictions and a fixed **64-image validation subset of 32,153**. Those are recognition-specific model evidence. They are not a complete Assistant/Reviewer acceptance run or full NFR-02 test. Full VTOFF, CatVTON and group GPU evaluations are marked not run in that package.

### 9.3 Known failures and gaps to carry forward

1. Reviewer first-person smart-casual objective fails in actual retained output.
2. Sporty first-person review question receives clarification plus generic reassurance; usefulness/objective handling remains incomplete.
3. Assistant bare-style conversational framing may still refuse an ordinary request after the capacity blocker is removed.
4. Complete compression boundary, invalid-stream, historical v2 and rollback acceptance is unverified.
5. Four broader-release setup errors remain unresolved as test evidence.
6. Fourteen isolated Student 1 baseline failures require valid per-case fixture/current-policy diagnosis.
7. Lint failures remain; a prior TypeScript/build pass does not imply lint is clean.
8. Matched/mixed/unknown style matrices and complete combined objectives were not fully exercised in the latest real-photo trial.
9. December 4 full correction/confirmation and automatic reload recovery were not fully tested in the real browser, although earlier mock suites cover them.
10. No local authenticated runtime/version check was performed today; services were stopped.
11. The documented pre-performance tag is missing.
12. Current source/table/data state differs across machines; Git equality does not reproduce large proof payloads.
13. Existing optional diffusion-resource limitations and deferred performance/NFR acceptance remain; no new model setup was performed.
14. Neither software tests nor generated/author-supplied fixtures constitute human fashion validation.

## 10. Recommended development sequence

This is a recommendation only. No implementation below was started.

| Order | Work | Dependency / rationale | Completion evidence to seek |
|---|---|---|---|
| 1 | Reconcile baseline, missing checkpoint and evidence locations | Establish which committed changes were actually loaded, and preserve both older/new proofs before any rollback | Exact source hashes, reviewed checkpoint decision, raw performance logs transferred privately if available |
| 2 | Finish targeted compression verification | The capacity fix already exists; end-to-end Assistant tests can be masked by proof failure | Real limits, corrupt/high-entropy controls, signed v1/v2 reads, current large wardrobe disposable replay |
| 3 | Isolate ordinary phrasing defects without changing supported scope | Separate capacity from interpretation; preserve known requirements | Retained parse replay for bare-style request; Reviewer first-person appearance trace; minimal correction if demonstrated |
| 4 | Decide general interview semantics across consumers | Current difference is explicit source behaviour; harmonisation is a product-policy change | Defined distinction and expected clarification before edits |
| 5 | Verify focused end-to-end user paths on one correctly configured disposable source | Use successful capacity/interpretation handoff; avoid another broad campaign | One required-style request, one combined assessment, one alternative, exact rating save/clear and historical read |
| 6 | Resolve test setup and lint classification | Do not change policy to satisfy legacy fixtures | Isolated correct-configuration tests and separate baseline/setup defect records |
| 7 | Controlled runtime activation and teammate handover | Only after targeted checks; today's processes are not running | Owned-service startup, authenticated versions, nonmutating live capability checks |
| 8 | Consider later evidence-based performance or typo improvements | Not a prerequisite for closing demonstrated release defects | Bounded agreed workload; retain NFR-02 rather than silently declaring it passed |

Do not expand the occasion catalogue, redesign NLP, change weights, relabel garments, remove model metadata, increase proof limits or waive mandatory Unknown merely to obtain a passing result.

For typo handling, preserve exact mandatory semantics. A proposed correction should be explicit and source-bound when ambiguity exists; an edit-distance guess must not silently change a prohibition or material requirement. This is future design guidance, not implemented behaviour.

The safe order is **proof-read/write compatibility → isolated language diagnosis → minimal corrections → end-to-end checks → activation**, because downstream failures currently obscure upstream interpretation and newly written proofs constrain rollback.

## 11. Rollback and preservation procedures

### 11.1 Existing annotated checkpoints

| Annotated tag | Peeled target commit |
|---|---|
| `smart-wardrobe-active-minilm-v1.5.0-pre-correction` | `aa6400001e0c653283d0356f0d3a946499b9172e` |
| `smart-wardrobe-pre-active-minilm-v1` | `88bef0fefc7d09294e82060de46bb5d97b9b38fe` |
| `smart-wardrobe-pre-assistant-ui-cleanup` | `da9224843a1f2b8f54befa79cc6e5f6983b3fd4d` |
| `smart-wardrobe-pre-edit-modal` | `3faeecade3beaf8eb4bd52bedc4bb02c9b6cf601` |
| `smart-wardrobe-pre-fyp-outfit-review` | `4aaf2e668274be608d67d94de67ce95836c84171` |
| `smart-wardrobe-pre-objective-feedback-v1` | `a2ca17f41981192d0d5d3fe6d7aec0854364663a` |
| `smart-wardrobe-pre-profile-ui-cleanup` | `aa49cb20d07bed6c0025bc1ab07bf8d983589787` |
| `smart-wardrobe-pre-reviewer-final-v1` | `42ecafa751052965a16ba70b7fe6b49bcf9ddacf` |
| `smart-wardrobe-pre-reviewer-intent-v1` | `c55db9614bd8dcb83e656c206df9ba2071f4e2a2` |
| `smart-wardrobe-v1.5.1-pre-occasion-expansion` | `eb51ee4b0a47667ec96d8c52b055019a63c6fd85` |
| `smart-wardrobe-v1.6.0-pre-shared-occasion-policy` | `02516b7117c858a484687cdfc7ffa90a61206c3a` |
| `smart-wardrobe-v1.7.0-pre-manual-test-correction` | `f8c37086547995dff451e98b9cd33e3a73196f87` |
| `smart-wardrobe-v1.7.1-pre-category-preferences` | `e8fdbba91ac3e93876d55b9f051908859cdbdbc1` |
| `smart-wardrobe-v1.8.0-pre-attribute-cleanup` | `2e6bb43f592637dbd86a2f8c51fac4ba6eb6eefa` |

All listed tags were found locally and in the direct remote tag query. The missing `smart-wardrobe-pre-context-performance-v1` is deliberately not included.

### 11.2 Policy-reuse rollback

The existing performance runbook correctly warns that quality implementation/dispatcher identities are part of proof authority.

Before selectively reverting the cache:

1. Preserve current source and newly written recommendation evidence.
2. While the current code is available, capture the exact current resources for affected registered versions into an additional fixed-hash archive.
3. Keep readers/dispatcher acceptance for both pre- and post-optimisation identities.
4. Verify older and optimised records and exact selection parity.
5. Reverse only reviewed request-local cache hunks.
6. Keep unrelated monitoring, compression, account data and later implementation.
7. Restart only the owned backend when jobs are idle and verify advertised/loaded identity.

This is a procedure requiring implementation/testing, not an action performed here. The named checkpoint missing from refs must be resolved explicitly; 056ad7c is available as a source comparison anchor.

### 11.3 Compression rollback

Do not revert to a v1-only reader if any v2 table has been written on either developer's installation. This PC's 55 inspected saved proofs were all v1, but that does not establish the teammate's state.

Preserve a compatible v2 read path even if future writes are disabled or changed. Do not rewrite signed history into a new representation without an independently reviewed migration/authority design.

### 11.4 Other selectors and data

Use the established `AGENTS.md` rollback phrases and corresponding runbooks for Reviewer intent/objective/UI and earlier shared-policy changes. A feedback rollback is not necessarily a request-version rollback.

No blanket reset, database restore, evidence deletion or tag movement is appropriate. Retention rollback cannot restore already expired history. A code checkpoint is not a backup of private environment, database, model cache or untracked documents.

## 12. Source and evidence handover map

Line ranges apply to current commit 22487c3, not the earlier architecture report.

| Mechanism | File | Symbol and current lines |
|---|---|---|
| Selected registered dispatch | `backend/app/application/recommendation/registered_recommendations.py` | active: 19?23; restore_rows: 69?95 |
| Registered source, actions and feedback | `backend/app/application/recommendation/registered_recommendations_v12.py` | RegisteredStore: 94?199; capabilities: 243?251; submit: 253?288; feedback: 290?309 |
| Objective cache / context gate | `backend/app/application/recommendation/quality_context.py` | QualityContextEvaluator: 30?101; QualityAlignmentFacts: 104?125 |
| Historical authority archive | `backend/app/application/recommendation/registered_archive_resources.py` | accepts_resources: 6?47 |
| Lossless v1/v2 proof codec | `backend/app/domain/value_objects/request_local_source_codec.py` | pack_sources: 29?58; unpack_sources: 61?102 |
| Cache/authority test source | `backend/tests/test_context_performance_cache.py` | 1?62 |
| Compression test source | `backend/tests/test_request_local_source_compression.py` | 1?34 |
| NLP source binding and bare-style gate | `backend/app/development/mixed_wardrobe/semantic_shopping_source.py` | analyze: 44?325 |
| Shared semantic scores/threshold decisions | `backend/app/development/mixed_wardrobe/semantic_shopping.py` | decide: 56?63; score: 66?85; resolver: 122?163; document: 195?212 |
| Actual grammar/activity adapter | `backend/app/development/mixed_wardrobe/semantic_category_shopping.py` | document: 27?44 |
| Bounded spelling/normalisation | `backend/app/application/nlp/natural_input_v1.py` | normalize: 7?61 |
| Mandatory three-valued execution | `backend/app/application/recommendation/attribute_condition_evaluator.py` | predicate: 20?49; PreparedAttributeConditions: 53?100 |
| Shared style/role policy | `backend/app/application/recommendation/shared_occasion_policy.py` | registry: 6?16; policy: 18?20; appearance: 22?31 |
| Shared hash authority | `backend/app/shared_contracts/shared_occasion_resources.py` | data: 9?15; bundle: 17?19 |
| Activity soft preferences | `backend/app/application/recommendation/occasion_garment_preferences.py` | suppressed: 50?58; defaults: 61?63; relevance: 74?77 |
| Exact scoring and rating/diversity | `backend/app/application/recommendation/quality_policy.py` | FeedbackPreference: 31?43; QualityFashion: 50?73; QualityRanking: 76?101 |
| Compatibility aggregation | `backend/app/development/mixed_wardrobe/fashion.py` | FashionFacts: 13?110 |
| Compatibility numeric conventions | `backend/app/development/mixed_wardrobe/fashion_policy.py` | pair_value: 35?56 |
| Stored preference calculation | `backend/app/application/recommendation/preference_scorer.py` | PreferenceScorer: 10?128 |
| Compromise explanation | `backend/app/application/recommendation/selection_assessment.py` | assess: 28?96 |
| Home flow and sampling | `backend/app/application/recommendation/homepage_recommendation_service.py` | HomepageRecommendationService: 15?95 |
| Uniform nonprevious reservoir | `backend/app/application/recommendation/reservoir_selector.py` | ReservoirSelector: 18?54 |
| History read-only API | `backend/app/api/chat_history_routes.py` | search: 39?42; get: 46?48 |
| 100-account retention | `backend/app/infrastructure/persistence/history_retention.py` | recent: 59?79; enforce: 131?173 |
| Reviewer request selection | `backend/app/application/outfit_review/review_dispatch.py` | selected: 30?33; resolve: 36?80; capabilities: 83?87 |
| Reviewer direct objective forms | `backend/app/application/outfit_review/review_request_v14.py` | objective: 31?42; ObjectiveDocument: 53?91; _interpret: 94?132 |
| Reviewer scope/general interview | `backend/app/application/outfit_review/review_conversation.py` | plan: 45?147; events: 153?177 |
| Typed objective verdict and safe advice | `backend/app/application/outfit_review/review_feedback_v161.py` | outcomes: 9?37; options: 40?101; _build: 104?152 |
| Current grouped feedback | `backend/app/application/outfit_review/review_feedback_v162.py` | category_clarifications: 9?33; advice_text: 36?60; _build: 63?106 |
| Readiness and request endpoints | `backend/app/api/outfit_review_active_routes.py` | capabilities: 64?73; readiness: 77?82 |
| Metadata retry and runtime scan | `backend/app/application/outfit_review/student1_review_execution.py` | _capture_review_snapshot: 33?47; ReviewRun: 50?218; readiness: 229?252 |
| Shared guard timing and resource checks | `backend/app/application/outfit_review/guard.py` | job_counts: 63?65; Guard: 67?352 |
| GPU inventory / unclassified engines | `backend/app/development/student1_desktop_experiment.py` | graphics_frame: 151?177; capture_snapshot: 193?240 |
| Single-attempt extraction supervision | `backend/app/development/outfit_review_pilot/student1_runtime.py` | Student1Extractor: 113?276 |
| CPU RAM guard | `backend/app/application/nlp/cpu_resource_guard.py` | guarded_cpu: 15?38 |
| Windows GPU counter reader | `backend/app/application/outfit_review/gpu_activity.ps1` | 1?22 |
| Assistant consumer UI | `frontend/components/OutfitAssistant.tsx` | 1?235 |
| Home flow identity | `frontend/lib/recommendation-session.ts` | 1?64 |
| History UI/pagination | `frontend/app/history/page.tsx` | 1?75 |
| Review extraction polling | `frontend/components/PilotClothesExtraction.tsx` | 1?193 |
| Review request confirmation/question-only controls | `frontend/components/PilotOccasionReview.tsx` | 1?74 |
| Current garment card presentation | `frontend/app/wardrobe/page.tsx` | 1?206 |
| Owned startup | `scripts/Start-Windows.ps1` | 1?53 |

### Evidence documents and retained files

- `docs/ASSISTANT_CONTEXT_PERFORMANCE.md` — exact contextual-cache profile, parity, timings, caveats and special rollback.
- `docs/FINAL_TEAMMATE_VERIFICATION.md` — capacity-blocked Assistant trial, real Review outputs, preference isolation and untested cases.
- `docs/fyp_student1_testing/run-20261204-056ad7c/execution_manifest.json` — explicitly incomplete Student 1 run scope.
- Same package `raw/*.xml`, `master_test_results.csv`, `17_DEFECTS_AND_LIMITATIONS.md` and `20_EVIDENCE_INDEX.md` — actual baseline failures and classification.
- `backend/tests/test_context_performance_cache.py` — evaluator-local reuse, failed-resolution and pinned historical-resource controls.
- `backend/tests/test_request_local_source_compression.py` — current narrow source codec test.
- `backend/tests/test_student1_normal_review_execution.py` and `test_student1_desktop_experiment.py` — monitoring ownership, preparation, lock and engine controls.
- `tmp/assistant_context_perf_profile.py`, `tmp/assistant_perf_isolated.py`, `tmp/assistant_perf_browser.cjs` — measurement scripts; scripts alone are not retained successful outputs.
- `docs/FINAL_SYSTEM_ARCHITECTURE.md` — pre-existing local untracked baseline report; retained unchanged.
- `docs/SHARED_OCCASION_POLICY.md`, `docs/REVIEWER_INTENT_UPGRADE.md`, `docs/REVIEWER_OBJECTIVE_FEEDBACK.md` and `docs/REVIEWER_FINAL_REFINEMENT.md` — version history and earlier tests, not substitutes for current runtime verification.

## 13. Final inspection status

Completed: Git/remote comparison, source delta review, selected configuration inspection, proof format and historical-resource inspection, occasion/policy summary, targeted NLP source diagnosis, and retained-evidence reconciliation.

No implementation improvement, test assertion change, configuration update, database mutation, model run, service restart, commit or push occurred.

The handover intentionally leaves the application unchanged. Source-level synchronisation is established; current live activation, complete compression acceptance and the remaining ordinary language defects are not declared complete.

