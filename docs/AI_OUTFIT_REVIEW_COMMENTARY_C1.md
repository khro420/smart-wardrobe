# C1/C2: revised 2B commentary prompt and guarded offline registration

`backend/scripts/outfit_review_commentary_prompt_c1.py` prepares the distinct,
inactive `source_separated_commentary_c1` candidate. C2 registers it in the existing
offline adapter with explicit, time-bounded authorization. A4's prompt, schema,
readers, fixtures and legacy approval behavior are unchanged. This is not a
production feedback version and has no inference endpoint or execution CLI.

## One change: system guidance

The candidate prioritizes explanation across the complete outfit: upper/lower
colour relationships, distinctive confirmed footwear colour, saved style labels
and actual layer order. It asks why pieces may connect or create a visual tension,
without forcing every dimension, a weakness or advice. It encourages 50-90 useful
words, not padding. It explicitly excludes inferred formality/occasion dress codes
and silhouette/fit/construction/material/comfort/weather claims. References should
point to relevant colour/style/layer evidence rather than a category alone.

No A01/R01 names, colour combinations or expected fashion answers are embedded in
the generic prompt. The user message remains byte-identical to A4. All declared
facts, unknowns, independent requirement outcomes and layer identities stay in
their existing authoritative paths. No new validator or scores are introduced.

The system prompt grows from 1,272 to 1,737 UTF-8 bytes. Serialized message size:

| Case | A4 bytes | C1 bytes | Difference |
|---|---:|---:|---:|
| A01 | 4,131 | 4,602 | +471 (+11.4%) |
| R01 | 3,353 | 3,824 | +471 (+14.0%) |

Bytes are not tokenizer counts. Actual template/tokenization, latency, resource
impact and improved reasoning are unmeasured. The output cap remains 256 and
context remains 4,096. The extra instructions are a tradeoff, not a demonstrated
efficiency or grounding improvement.

## Controlled comparison

A01 expectations concern confirmed navy repetition, white/navy contrast, brown
footwear, four saved classic labels and the jacket-over-shirt relationship. Colour
coordination and aesthetic judgments remain subjective. These are coverage goals,
not a mandatory five-item checklist or approved model conclusions.

R01 retains its independently computed smart-casual conflict; the model receives
only the same visual facts as A4. The new prompt may improve internal colour/style
reasoning but cannot establish occasion-compliance reasoning because that context
is intentionally not supplied. A3's older R01 prose task is not a matched C1
baseline, and no A4 R01 inference result is invented.

The three response fields remain `evidence_ids`, `insights` and nullable
`suggestion`, with existing bounds. Short or empty output remains allowed when
evidence is insufficient. IDs are not proof of entailment: all prose, including
plausible opinions, stays withheld through the unchanged research reader.

## Registered single-case dispatch: separate execution approval still required

`prepare('A01')` returns the same verified 2B identity, sampler, command and
experimental 7 GiB resource settings, with only revised system text and explicit
C1 provenance. It performs no native execution. It does not override A4 globals.

The existing adapter now dispatches C1 explicitly through
`prepare_for_profile('A01', 'source_separated_commentary_c1',
profile=EXPERIMENTAL_PROFILE)`. All execution still uses its original guarded
`run_once` path. No second runner or numerical resource-policy change is introduced.
Stage C4 adds R01 and U01 alongside A01 without changing either prompt. The shared
authorization factory recognizes C1 only for the pinned 2B identity, experimental
profile, feedback mode and exactly `cases=[requested_case], maximum_calls=1`.
Each attempt requires its own matching approval, binding and unused experiment ID.
Initial/production policies, other cases, batches, missing/mismatched records and
unknown-profile fallback are refused. A4's experimental scope remains A01 only;
A4 approvals cannot authorize C1. See
[the frozen cross-outfit protocol](AI_OUTFIT_REVIEW_C1_CROSS_OUTFIT.md).

C1 authorization must carry a distinct alphanumeric experiment ID (1-64 chars),
fresh games-closed confirmation, and finite Unix `issued_at` / `expires_at` values:
`issued_at <= now < expires_at`, with a maximum 15-minute validity window. The
adapter's `execution_binding(plan, experiment_id)` binds C1, A01, experiment ID,
model/runtime SHA256, exact case/messages/source identities, request/schema/sampler,
context/worker settings and the selected resource values. The binding is not an
approval by itself. The entire binding is checked against freshly prepared inputs.
The shared guard independently rechecks scope and expiry; fresh safety admission
is never replaced by this identity record.

Expiry/content checks recur immediately before worker spawn and generation. An
expired approval cannot begin either action; cleanup is unconditional. An experiment
directory already used for any case cannot be reused by C1, and existing immutable
attempt markers/exclusive worker locks remain. No automatic retry is added.

The A4 JSON schema name is retained because the three-field response contract is
unchanged. Executed feedback provenance and the frozen prompt hash identify C1
distinctly; this does not label revised text as an A4 execution. A4 defaults and
legacy approvals do not acquire the new C1-only expiry/binding requirements.

A separately approved test would use one A01 call, fresh games-closed confirmation,
full existing shared-guard admission (7 GiB RAM, 6 GiB commit, 3,584 MiB VRAM,
10-second/0.5 GiB stability veto), all runtime floors, no retries and no scores or
publication. Freeze C1's prompt/settings/source hashes before execution. Compare
raw output with retained A8, audit specific support/usefulness/omissions and record
actual resource and user-usability observations separately. Do not tune or rerun
against that result and call it independent validation.

Feedback 1.2, Qwen3-VL, Student 1, live data, configuration and services remain
unchanged. No 4B work, model loading, tokenization, template execution, GPU tests,
downloads, restarts, commits or pushes are part of C1.
