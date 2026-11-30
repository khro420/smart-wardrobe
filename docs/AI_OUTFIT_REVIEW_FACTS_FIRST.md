# Stage A4: facts-first offline feedback preparation

Inactive CPU-only experiment. Feedback1.2, the production Qwen3VL runner, previous
1.3/hybrid variants, model assets, live data and service configuration are unchanged.

## What the actual R01 failure establishes

StageA3 sent intact garment evidence, typed smart-casual requirement and an explicit
`supported_conflict` record. Its actual1352token prompt fit the4096context and
non-thinking generation completed normally. The model nonetheless claimed complete
compliance and invented seam/cut details. This was a source-grounding failure,
not demonstrated input loss, context overflow or a broken template. One response
cannot identify the relative causes of model capacity, prompt design or sampling.
Asking Qwen to write the occasion decision left an authoritative responsibility
with an unreliable generator. Citations or JSON validity cannot repair that.

The user separately clarified that only VSCode was open and they did not actively
use the laptop. Preserve original A3 evidence; this is a light-workload resource
observation, not proof of ordinary Chrome/VSCode/Windows usability.

## Responsibility and presentation

`backend/scripts/outfit_review_separated_feedback.py` builds the following from the
original confirmed fixture and independently compiled records:

1. **Outfit overview:** exact recorded categories, colours and patterns; source
   provenance and uncertainty remain available. Unknown is never promoted.
2. **Recorded relationships:** exact repeated style/colour/pattern values,
   recorded differences and actual layer order. These facts imply no colour-harmony
   score, aesthetic merit, preferred uniformity or venue rule.
3. **Occasion suitability:** exact original request, typed role/context and every
   independent alignment/conflict/unresolved record, preserving optional status,
   role, quantifier, predicates, source span and reason. No requirement is dropped
   merely because the optional model task does not consume it.
4. **Styling insight / optional improvement:** optional AI content only if a
   reliable admission mechanism exists. The present prototype withholds it.

R01 therefore shows three recorded sporty items and the existing smart-casual
conflict even with no model response. A01 shows navy repeating in trousers/jacket,
recorded classic styles, plain patterns and jacket-over-shirt. Mixed styles are
reported as recorded differences, without a penalty. Uncertain patterns are not
rendered as confirmed stripes/checks. Trouser/footwear sleeve metadata is not
promoted into a prominent useful uncertainty; the original source remains intact.

The facts-first fallback needs **no model or human semantic approval**. It is
garment-specific source information and a limited appearance comparison, not a
complete numerical or aesthetic evaluation. Synthetic fixtures stay labelled.

## Optional model task and honest admission boundary

The new profile is `source_separated_commentary_a4`. Qwen receives only confirmed
visual evidence, relevant unknown details and factual relationships. The original
occasion and requirement decisions remain in the independent presentation/provenance
sidecar, deliberately outside the model's visual-commentary task. The model has no
slot or authority to decide compliance or overwrite application-owned text.

Its small response has only:

```json
{"evidence_ids": ["item2.colours", "layer1"], "insights": [], "suggestion": null}
```

At most two short insight strings and one optional hypothetical suggestion; no
required positive/negative pair, advice, score, statuses, claim IDs or dependency
graph. Target50–90words total. Context stays4096; output cap is256, below384.
Use the same verified2B identity, embedded non-thinking template, text-only/full
GPU candidate, sampler and resource profile. Shorter target words or a smaller cap
do not prove improved grounding or speed; JSON/reference overhead also needs testing.

Deterministic checks enforce bounded size, exact three-field shape, unique known
confirmed visual refs and nonempty text bindings. They reject missing/invented or
unconfirmed references, extra requirement/score fields and malformed responses.
They **cannot prove arbitrary prose entailment**. A sentence can cite navy or a
layer and still invent warmth or event compliance. No banned-phrase classifier,
AI self-grading or fabricated semantic approval is introduced.

Accordingly, all arbitrary natural-language proposals are withheld by default,
including plausible opinions. Their exact raw content and audit state remain in
separate research records, never in the displayable facts-first presentation.
There is no human-approval queue or mechanism for approving prose into the product.
The same source-based fallback works for missing, invalid or withheld commentary.
This prevents unverified text reaching users, but does **not** establish useful
autonomous AI commentary. That deployment limitation remains unresolved.

## Adapter integration and CPU verification

The existing offline adapter has an additive, explicitly selected profile hook.
`prepare` and the default `baseline_a3` workflow retain their existing inputs and
384token budget. The new profile supplies its own small schema, prompt and256token
cap. Runtime approval must name this new profile; an old approval cannot activate
it. Actual template/tokenizer budget verification uses the selected output cap,
with the existing64token margin and no source truncation.

CPU tests cover all six frozen cases, scoped/negative/OR and unsupported material
controls, unknowns, exact layer members, immutable requirement dispositions,
fallback, forbidden model control fields and mocked adapter integration. The
verbatim retained A3 response is a negative protocol control. A verbatim excerpt
wrapped in a **scripted** new-format envelope separately demonstrates withholding;
it is not a fabricated successful historical model result. Existing1.2 scoring
and baseline adapter controls remain applicable. No scores are generated here.

## Proposed single A01 test — separate approval required

One A01 text-only call using the new profile, no image analysis or other fixtures,
no retry/tuning during testing. Confirm games closed; manually keep Chrome and
VSCode open and use them normally if resources permit. Fresh initial8GiBRAM and
3.5GiBfreeVRAM gates remain, with2GiBRAM/commit and512MiBVRAM runtime floors,
quiet GPU and Student1 protections. Refuse a shortfall rather than closing apps
or lowering thresholds. Existing OwnedJob cleanup and telemetry are unchanged.

Capture raw output, source/schema/settings hashes, actual prompt/output tokens,
load/inference time, working set/private commit, physical and commit headroom,
whole-GPU use/utilization, CPU and foreground probes through cleanup. Record the
user's separate observations of typing/navigation/video lag and recovery without
reading private window contents or automating interactions. The brief inference
may provide too little active interaction time; report that limitation honestly.

Independently audit exact phrases for actual layer order, palette relationships,
style reasoning, unsupported physical/context claims, usefulness and repetition.
Prose remains research-only. An accepted protocol is not verified fashion accuracy.

## Resource policy

The A3 sample had about1.70GiB worst system-RAM depletion and recovery to baseline.
Its rough4.75–5.75GiB arithmetic study range is not a validated threshold; file
hashing/cache effects and the light inactive desktop limit interpretation. Keep
8GiB as the temporary initial gate. The existing analysis helper requires further
complete safe runs and explicit human usability observations and cannot apply a
reduction. Different normal desktop workloads, commit/paging behavior, cold/warm
loading and cleanup need additional evidence and separate approval.

This phase performs no model loading, template execution, tokenization, GPU work,
downloads, production activation, service restart, commits or pushes. Ready for a
separately approved offline A01 quality experiment; not production AI publication.

## Stage D1: deterministic offline feedback (23 November 2026)

After the retained C1 failures, `deterministic_feedback(case)` in the existing
separated-feedback script adds a model-free presentation for frozen sources.
It does not change A4/C1 prompts, `factual_view`, `compose`, Feedback 1.2, the
production application or any model/resource policy.

From the backend directory, a CPU-only inspection is:

```powershell
.venv\Scripts\python.exe -B -c "import sys; sys.path.insert(0, 'scripts'); from outfit_review_separated_feedback import deterministic_feedback; print(deterministic_feedback('A01')['text'])"
```

Use `R01` or `U01` for the other required examples. `M01` checks differing
recorded styles and patterns. These are synthetic disposable declarations,
not human fashion ground truth or measured visual accuracy.

The output includes readable inventory, recorded colour/style/pattern groups,
actual layer order, member-specific uncertainty and unchanged independent
requirement explanations. Each statement carries exact garment IDs, evidence
IDs and copied source premises (including state, value and provenance origin).
Context, confirmation and original source hashes accompany the output. Duplicate
category names receive member IDs so two shirts cannot become interchangeable.
Possible blue/grey lower colours remain possibilities; the upper uncertain
pattern never inherits the lower garment's confirmed plain pattern.

This renderer accepts a frozen case identity, never model prose. Source seals
and confirmations are read through the existing loader and independent context
compiler. No NLP/model execution is needed. Existing requirement outcomes,
scope, negation, OR, optionality and reasons remain authoritative; no new
compatibility rules or venue guarantees are introduced. Without an explicit
requirement, it does not claim occasion suitability.

Colour differences or equality and saved style labels do not establish harmony,
attractiveness or physical properties. No subjective judgments, suggestions or
scores are generated. Useful future integration is a transparent recorded-facts
and request-check view, not a replacement fashion-quality assessment. This stage
adds no route, feature flag, UI, publication channel or production activation.
All earlier C1 model prose remains withheld.

Focused verification: `tests/test_outfit_review_deterministic_feedback.py` and
`tests/test_outfit_review_separated_feedback.py`, plus selected existing Feedback
1.2 controls. Exact text assertions cover A01/R01/U01; member/source provenance,
Unknowns, layers, conflicting and optional requirements, source tampering and
determinism are checked without loading models or contacting services.

## Stage D2: concise offline presentation (23 November 2026)

`concise_feedback(case)` extends the same script with a presentation over D1;
it does not qualify evidence, re-evaluate compatibility or accept AI prose.
D1 is retained intact as `grounded_feedback`, including all source identities,
requirement records, statements and uncertainty. Each displayed D2 statement
also carries exact garment IDs, evidence IDs and source premises.

The structured result always has four sections: Outfit overview, Layering,
Requirement check and Missing information. Empty sections have `text=null` and
are omitted from the readable text. An absent layering section means no layer
is established by these records; it does not assert that no physical layers exist.
The overview names confirmed garments and colours, actual repeated colours and
saved style labels. Confirmed patterns remain member-bound; possible patterns
or colours never become garment descriptions. Duplicate categories retain IDs.

Core unknown category, role, colour, style and pattern information stays visible.
Sleeve Unknowns are retained in D1 and `omitted_uncertainties` with a reason when
unused by the displayed review or requirement checks. A sleeve requirement makes
the corresponding gap visible. U01 explicitly explains that uncertain lower
colours prevent a complete comparison of recorded colour relationships, without
claiming to judge colour harmony.

Only simple whole-inventory scalar style alignment/conflict explanations are
shortened. Their independently determined disposition and source record remain
unchanged. Complex roles, OR, negation, optional conditions and unresolved reasons
retain the existing evaluator's complete explanation. No new compatibility rule,
style penalty, suggestion or score is introduced.

CPU-only inspection from the backend directory:

```powershell
.venv\Scripts\python.exe -B -c "import sys; sys.path.insert(0, 'scripts'); from outfit_review_separated_feedback import concise_feedback; print(concise_feedback('U01')['text'])"
```

Use A01/R01 for the other frozen examples. These synthetic examples support a
user-facing factual review, not an autonomous styling assessment. Genuine styling
advice would need relevant confirmed evidence and separately approved, justified
advice/compatibility rules. Equality of labels alone provides neither a fashion
judgment nor a reason to change an outfit. Production Feedback 1.2 and all A4/C1
prompts, previous evidence, services, configuration and live data remain unchanged.
There is no endpoint, activation or inference path in this presentation.

## Stage D3: advice feasibility, CPU-only (23 November 2026)

`advice_feasibility(case)` is a small offline selector over unchanged D2 data.
It records eligible research next steps, their exact triggers, garment/source
premises and policy-file hashes. `production_advice` is always empty. Every
selection rule is explicitly `proposed_requires_approval`: existing catalog text
does not itself approve a new deterministic selector or establish fashion accuracy.
No production publication, endpoints, settings or model work are involved.

### Existing policy basis and its limits

- `requirement_coverage.py` (`outfit-review-requirement-coverage-1.0.0`):
  `comparison`, `validate_decisions` and `explain` establish scoped, three-valued
  comparisons using confirmed recorded attributes. They preserve conjunction,
  OR, negation and optionality. They support explaining a conflict and its cited
  attributes, not deciding what an organizer permits or which replacement works.
- `assessment_v12.py`, `prepare` / `tip`: existing Feedback 1.2 templates ask
  users to compare an explicit dress requirement against actual organizer
  requirements, and confirm missing role/colour/pattern/style information only
  if they can establish it, otherwise leaving it Unknown. These procedural
  templates support narrow next steps. The broader catalog also contains
  subjective styling opportunities; their existence is not automatic approval
  of neutral-base, colour-competition, pattern-competition or style-mixing advice.
- `development/mixed_wardrobe/fashion_policy.py` and `fashion.py`:
  Fashion Compatibility v2 (`fashion-coherence-policy-2.0.0`) uses bounded,
  qualified source factors for ranking. Its own `human_quality_validation` is
  `NOT_EVALUATED`. A low conventional pair value is not proof of an unattractive
  outfit or a reason to replace a garment. Wardrobe qualified facts and reviewed
  photo declarations also have different admission contracts. No score, policy
  threshold or cross-contract bridge is imported into this prototype.

### Minimal candidate catalogue

| Advice type | Exact eligibility | Basis/action | Uncertainty and approval boundary |
| --- | --- | --- | --- |
| Check an explicit dress requirement | Existing nonoptional `supported_conflict`, resolved scope, and a dress-code/formality source pointer | Retain the independent explanation and cited attributes; conditionally check actual requirements before deciding what to change | Existing comparison plus Feedback 1.2 procedural template; deterministic selection still needs approval. No replacement or compliance guarantee. |
| Confirm information that limits the review | D2 displays an Unknown/uncertain role, colour, pattern or style field, bound to its original garment | Ask to establish that exact field, otherwise leave Unknown | Existing clarification template; possible values stay possible. New deterministic selection needs approval. No forced choice among alternatives. |
| Resolve another missing attribute, such as category | A source gap exists but has no matching inspected procedural tip | Withheld; propose a specific review action only after rule approval | Category uncertainty remains visible in D2. It is not guessed from role, name or pattern. |
| Goal-conditioned clothing change | A real explicit goal and independent conflict are present | Withheld; a future rule must justify the action and scope | Needs separate approval. A concrete replacement requires verified availability, attributes and a fresh complete requirement check. A hypothetical category-level option must be labelled hypothetical and must not guarantee venue compliance. |

No action is generated from shared/different colours, styles, patterns or layers
alone. Optional wishes and unresolved comparisons never become mandatory
conflicts. Other hard-condition conflicts retain their original explanation
without an invented remedy. D3 does not perform a wardrobe search or select an
outfit. It does not re-run or alter compatibility/scoring logic.

### Frozen cases and decision

- **A01:** no next steps; no explicit conflict or relevant unresolved field.
  Navy repetition, classic labels and actual layers do not manufacture a problem.
- **R01:** one conditional procedural next step: check actual requirements before
  deciding what to change. The existing record still compares the green upper,
  black shorts and white footwear, each saved as sporty, against the explicit
  smart-casual request. No particular item is declared replaceable and no
  substitute is asserted to exist.
- **U01:** clarification proposals for the shirt's uncertain pattern and the
  lower garment's uncertain colour/Unknown saved style. Blue/grey and
  striped/checked remain possibilities attached to their original members.
  Category resolution is separately withheld pending an approved action rule.
  No layering, replacement or unstated styling goal is invented.

There is enough source evidence for a small procedural clarification/conflict
triage feature, subject to approval of its deterministic selection and normal
authenticated session/source checks before integration. There is not yet a
justified garment-changing styling engine. That would need approved action
mappings, relevant confirmed evidence, and independently verified alternatives
or clearly labelled hypothetical options followed by fresh requirement checks.
Universal harmony, attractiveness, physical fit, materials, comfort, weather,
unstated dress codes and preference inference remain outside scope.

The focused tests are `test_outfit_review_advice_feasibility.py`, the D1/D2
regressions and selected Feedback 1.2 controls. They check source/rule provenance,
case-specific eligibility, Unknowns, no false conflict promotion, absence of
manufactured advice, unchanged factual output and withheld production advice.

## Stage D4: minimal offline advice selection (23 November 2026)

The user approved the two D3 procedural selection rules for offline research and
testing only. `select_grounded_advice(case)` reuses `advice_feasibility`; its full
D3 record, D1/D2 presentation and independent decisions remain unchanged. D3's
historical `proposed_requires_approval` status is not rewritten. D4 records its
separate offline-only approval scope, with `production_advice=[]`, no scores,
publication or activation.

Only these two types can be selected:

1. **Explicit requirement conflict:** D3 must supply a source-bound nonoptional
   `supported_conflict` with resolved scope and its existing dress/formality
   mapping. Name the original scalar requirement, retain its independent
   explanation and exact contributing garment evidence, and ask the user to
   check actual requirements before deciding what to change. Other scoped hard
   conflicts remain in the factual review without an invented action mapping.
2. **Missing-information clarification:** D3 must identify a material, displayed
   Unknown/uncertain role, colour, pattern or style field on its exact garment.
   Ask to establish it only when possible; otherwise keep Unknown. Category and
   other unsupported action rules remain withheld as in D3. Irrelevant sleeve
   gaps do not trigger advice.

Identical candidates are deduplicated by requirement or exact attribute identity;
contradictory duplicate identities/source premises are rejected. Clarifications
are combined into one message, grouped by physical garment ID, with alternatives
still attached to their own attribute. Same-category garments retain IDs when
needed for readable disambiguation. No uncertain value is chosen as fact and no
layer is inferred. These are eligibility/binding checks, not a new free-prose
semantic validator or recommendation engine.

Each selected step contains `eligibility`, `why`, exact garment/evidence IDs,
source premises, procedural policy paths/hashes and uncertainty handling. The
policy sources remain `requirement_coverage.py` and the procedural templates in
`assessment_v12.py`. Existing Feedback 1.2 templates are not presented as prior
approval of the selector. Fashion Compatibility v2 is not used to invent advice.

CPU-only inspection from the backend directory:

```powershell
.venv\Scripts\python.exe -B -c "import sys; sys.path.insert(0, 'scripts'); from outfit_review_separated_feedback import select_grounded_advice; print(select_grounded_advice('U01')['text'])"
```

### Usefulness compared with D2

- A01 stays free of unnecessary advice.
- R01 adds a conditional next step to D2's conflict statement, but does not solve
  the clothing choice or verify venue compliance. Its `why` still identifies
  sporty labels on the green upper, black shorts and white footwear against the
  explicit smart-casual request.
- U01 turns D2's uncertainty descriptions into one request to confirm the exact
  shirt pattern and lower colour/style, without repeating the Unknown instruction
  three times. The same missing facts remain; no new styling insight is created.

This is a source-correct offline comparison, not human usability validation or
measured fashion accuracy. Its value is modest procedural help. Stop expanding
this advice branch into a separate styling engine. A small optional hint beside
the existing correction/requirement view could be useful after separate approval
and user testing, provided it does not duplicate existing controls. It does not
justify a separate feature, scoring system or more rule accumulation.

Focused tests cover exact outputs, source/policy provenance, non-triggering cases,
conflict/Unknown preservation, deduplication, contradictory candidates, physical
member identity and unchanged D1/D2/D3 behavior. No models, production endpoints,
new dependencies, services, private configuration or live data are involved.
