# Executable MiniLM context fallback

This page retains the original 1.5.0 implementation evidence. The corrected
consumer compiler is **1.5.1**, selection **1.3.1**, explicitly selected with
`active_minilm_v2`. See the [correction report](NLP_MINILM_1_5_1_CORRECTION.md)
for actual manual, original-case rerun and held-out results. Historical numbers
below remain historical; they are not overwritten by corrected results.

## Versions and recovery

The preserved annotated checkpoint is `smart-wardrobe-pre-active-minilm-v1`,
commit `88bef0fefc7d09294e82060de46bb5d97b9b38fe`.
The previous consumer compiler is `hybrid-semantic-intent-1.4.5`, selection
`registered-wardrobe-quality-1.2.1`. The new compiler is
`hybrid-semantic-intent-1.5.0`, selection `registered-wardrobe-quality-1.3.0`.
No pretrained model, context ontology, garment policy or scoring weight changed.

Select the new normal registered-wardrobe consumer path with:

```dotenv
SMART_WARDROBE_RECOMMENDATION_PROFILE=registered_wardrobe_quality_v1
SMART_WARDROBE_REGISTERED_PRACTICAL_ENABLED=true
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=active_minilm_v1
```

`stable_source_v1`, or absence of the last setting, selects the preserved
compiler. Unknown profile names fail closed. Portable setup defaults to the new
profile but preserves an explicitly configured rollback. This is separate from
the gated development candidate recommender. See the
[rollback runbook](NLP_SEMANTIC_FALLBACK_ROLLBACK.md).

## Why the previous model could not resolve unknown contexts

The previous `semantic_general_source.analyze` established the executable
context before NLI selection. `semantic_structured.select` recorded an
unrestricted model prediction, but compilation and independent validation still
required the deterministic source context. A correct model prediction therefore
could not rescue an unfamiliar activity phrase.

The new flow is normalization → spaCy source analysis → deterministic context
when established → eligible activity scope → MiniLM fallback when unresolved →
authenticated semantic evidence → existing typed requirement compiler →
registered-wardrobe selection. Attribute-only/general requests retain no context.

## Responsibility boundaries

* spaCy and source rules bind garments, attributes, negation, hard/optional
  conditions, activities, participant roles and source spans.
* MiniLM selects only among the existing 18 occasion hypotheses. It cannot
  qualify wardrobe evidence, invent attributes, set roles or discard conditions.
* Typed compilation and the existing context policies remain authoritative.
  Interview-role clarification and the supported wedding/presentation limits
  still apply even after confident NLI classification.
* Selection, three-valued mandatory filtering, compatibility, personalization,
  exact-outfit ratings, alternatives, history and **60/20/20** scoring are retained.
  Student 1, Reviewer, homepage sampling and immediate-repeat prevention were
  not redesigned.

## Scope, admission and provenance

`semantic_active.scene` projects an eligible positive first-person activity or
supported outfit-purpose clause from original source spans. It does not replace
the request with canonical English or search a new occasion alias catalogue.
Quoted, negated, hypothetical, past, competing activity scopes and unbound
garment/attribute meanings do not gain model authority. Existing deterministic
contexts retain their original complete coverage checks.

The existing cached CPU `cross-encoder/nli-MiniLM2-L6-H768` revision
`b95119ce93d3e065de6214e38cd4a97b0f2f2c6d` and `en_core_web_sm` 3.8.0
(spaCy 3.8.18) are reused. Actual model configuration supplies the labels:
contradiction 0, entailment 1, neutral 2. Inputs exceeding 256 model tokens are
refused rather than silently truncated.

For each context, let `a = entailment − neutral`, `b = entailment − contradiction`.
Rank by `min(a,b)`. Admission requires all of:

| Raw-logit criterion | Measured calibration threshold |
|---|---:|
| a | ≥ 0.8596328496932983 |
| b | ≥ 2.1221579909324646 |
| Best-versus-second joint support gap | ≥ 2.3011453300714493 |

These are conservative development calibration cutoffs, **not probabilities**.
They were selected on 36 calibration cases before the held-out comparison.
Weak or competing evidence returns a specific clarification. No model result
overrides a known source context. No highest-class-only acceptance is used.

The proposal binds original request hash, source projection, model identity,
compiler and policy hashes, complete score evidence and decision with a
server HMAC. Independent compilation rechecks those bindings and source logic
without running NLI again. Existing signed historical readers remain available.
A pinned exact checkpoint-resource manifest preserves original v4 catalogue
reading despite the additive dispatch change; arbitrary resource changes fail.

New components are `semantic_active.py`, `semantic_active_source.py`,
`semantic_active_actions.py`, `semantic_active_policy.json` under
`backend/app/development/mixed_wardrobe`, and the normal registered consumer
`backend/app/application/recommendation/registered_recommendations_v5.py`.
The source-analysis/action copies are versioned to preserve archived compiler
semantics; they are not another independently exposed research runner.

The registered guard retains serialized CPU execution, 8 GiB available RAM
before initial model loading and 2 GiB runtime checks, including every model
forward boundary. No garment/GPU model was executed in this change.

Optional `SMART_WARDROBE_ASSISTANT_SEMANTIC_DIAGNOSTICS=true` works only in
development and writes private random records under the local SmartWardrobe
reviews directory. It records request, deterministic/fallback provenance,
scores, decisions, conditions and validation outcome. Rejected incomplete
proposals explicitly mark unavailable conditions. It is disabled by default;
normal error messages do not print raw logs, scores or private requests.

## Genuine model evidence and limitations

All original records are retained outside Git in the private
`reviews/active_minilm_20261202` evidence directory. Requests/expectations and
source identities were frozen before each run; no expectation was altered
after observing results. These are prospective developer-authored cases, not
independent human language/fashion validation.

| Evidence | Actual result | Qualification |
|---|---|---|
| Initial software baseline | 110 pass, 4 setup errors | Old fixtures inherited live selectors; retained unchanged |
| Isolated software baseline | 113 pass, 1 skip | Disposable configuration; skip required separate browser opt-in |
| Calibration | 36 genuine CPU model cases | Threshold-development evidence, not held-out accuracy |
| Original paired frozen comparison | Stable 32/42; initial upgrade 38/42 | 24 held-out, 14 accepted regression controls, 4 refusal controls |
| Original improvement | Seven new complete contexts | Wedding, interview roles, group study and shopping |
| Original defect | One unsupported tennis request accepted | Existing friends cue was incorrectly allowed to cover the whole activity |
| Correction | Restore exact deterministic coverage | No unsupported activity exemption or extra alias |
| New post-correction check | 12/12 | Six unsafe/ambiguous refusals, four genuine fallback successes, two preserved requirements |
| Genuine registered API/browser check | Passed | Actual CPU NLP, controlled registered garments and normal authenticated UI; no live wardrobe mutation |
| Final model-free backend regressions | 192 passed, 2 skipped | 194 collected; genuine integration opt-in and historical private-browser opt-in skipped here |
| Frontend verification | Passed | TypeScript, production build, and separately executed genuine Playwright workflow |

The original 38/42 result is **not** relabelled as a corrected fresh 42/42.
Three supported picturehouse/clerical-work paraphrases remained conservatively
unresolved in that original comparison. Unsupported athletics remain outside
the Assistant ontology. The new check is small and does not establish general
NLP accuracy, fashion accuracy or formal performance acceptance.

During the paired comparison: model load 9.960 s; whole run 18.024 s;
candidate per-request median 0.049 s versus baseline 0.0094 s across the mixed
case set. Eligible fallback median was 0.324 s; existing deterministic controls
were 0.0482 s versus 0.0488 s. Minimum available RAM 9.562 GiB; peak process
working set 0.951 GiB; no runtime-floor violation. These measurements use two
CPU threads and are not NFR-02 testing.

The final controlled API/browser run loaded models in 6.457 s; its three HTTP
recommendations took 2.896, 2.350 and 3.316 s including selection/persistence.
Minimum sampled RAM was 7.457 GiB after admission and browser startup; peak
Python working set 1.031 GiB. That runtime value does not change the 8 GiB
preload floor. All models remained on CPU. Earlier integration harness failures
(missing profile selection, wrong response-field assumption and an early UI
assertion) remain retained separately.

## Demonstration requests actually observed

| Exact request | Executable interpretation | Authority |
|---|---|---|
| I'm joining a nuptial ceremony as a guest. | ceremony.wedding; guest | MiniLM context, source role |
| I'm gathering with classmates to finish our coursework together. | academic.group_study | MiniLM context, spaCy activity scope |
| I'm attending an employment screening as a candidate and I need black trousers. | professional.job_interview; candidate; mandatory black trousers | MiniLM context; rules bind role/category/colour |
| I'm heading to the mall for some retail therapy. | everyday.shopping | MiniLM context; source activity scope |
| I need black trousers. | no occasion; mandatory black trousers | Deterministic garment/colour binding; no NLI context guessing |

The first three also reached HTTP recommendation selection. Browser evidence
covers actual fallback selection, neutral-to-Like persistence, alternatives,
read-only history with no new generation, and unchanged Reviewer availability.

## Reproduction and rollback boundary

Model-free regressions are in `test_active_minilm_context.py` and
`test_active_minilm_registered.py`, alongside the preserved quality/history/
Reviewer suites. Genuine model/browser integration is opt-in and requires
explicit authorization, a disposable evidence destination and fresh admission.
Default regression execution does not load pretrained models.

On 2026-12-02, owned local services were started through `Start-Windows.ps1`.
After the owner's normal interactive sign-in, the running backend returned
HTTP 200 for account, recommendation capabilities and Reviewer capabilities.
It advertised **1.5.0 / registered selection 1.3.0** on the normal consumer path;
the authenticated Assistant page was visible. Reviewer remained request 1.2.8 /
assessment 1.4.8. Authenticated live verification did not generate new outfits;
the actual recommendation/model/browser workflow used the disposable registered
wardrobe described above. The real live database SHA256 remained identical to
the checkpoint after activation and sign-in. The four original language source
files remained byte-identical. No extraction, GPU inference or remote push ran.

The two default regression skips are explicit execution gates, not failing
features: the real-NLP/browser integration was separately run and passed; the
older private live-copy browser case was not rerun in that regression command.
An existing Starlette/httpx deprecation warning remains. An initial TypeScript
check found duplicate error-message keys introduced during this change; the
duplicates were removed and the final check/build passed.

Future rollback command:

**ROLLBACK SMART WARDROBE NLP TO PRE-ACTIVE-MINILM V1**

Use the linked runbook, preserve signing secrets/data and retain new historical
readers. Local commits do not imply authorization to push remotely.
