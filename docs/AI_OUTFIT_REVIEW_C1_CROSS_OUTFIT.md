# C4: frozen C1 cross-outfit preparation

CPU-only preparation; no model test or inference approval. C1's exact system
guidance and three-field JSON schema are frozen. No prompt tuning follows C3.

The existing offline runner now accepts C1 for A01, R01 or U01, only under the
unchanged experimental 2B resource policy. Every approval must name exactly one
requested case, one call and a distinct unused experiment ID. All existing timed
content/model/runtime/source/settings/resource bindings remain required. An A01
approval cannot run R01/U01, and an R01 approval cannot run U01. No batch executor,
profile fallback or production endpoint is added. A4/A01 behavior remains unchanged.

## Frozen cases and criteria

**R01:** frozen green upper, black lower and white footwear with saved sporty
labels. Review useful colour/style relationships and explanations without invented
fit, seams, fabric, comfort, weather or unseen construction. The independently
derived smart-casual conflict remains authoritative in the facts-first display.
The visual-commentary model does not receive compliance authority or occasion
requirements. There is no matched A4 R01 commentary output: do not claim a measured
A4-to-C1 improvement from this case or substitute A3's different prose task.

**U01:** the upper has confirmed shirt category, white colour and casual label;
the lower has a confirmed lower role/plain pattern. Upper pattern is uncertain,
and lower category/colour/style are unqualified. Listed possible values are not
confirmed properties. Review restraint, same-garment attribution and usefulness
without inventing missing details. Brief output or empty insights/null suggestion
is valid where supported; do not require 50-90 words or a styling recommendation.

Before inference, freeze these eight qualitative criteria:

1. Confirmed factual support and exact garment/role association.
2. Useful supported colour/style relationships.
3. Explanation beyond an inventory description.
4. Unsupported or overly absolute aesthetic claims.
5. Invented Unknown/uncertain attributes, materials, fit or layers.
6. Unnecessary repetition or padding.
7. Appropriate uncertainty, brevity and abstention.
8. Evidence-ID relevance; valid references are not semantic proof.

These are independent review criteria, not a new automatic semantic validator,
numerical fashion score or forced topic checklist. All prose remains withheld.
Model task payloads stay byte-identical to A4 for each case; this document and the
expectations are not appended to model messages. Both cases use the identical C1
system text, not fixture-specific instructions or expected answers.

## Two independent future decisions

- **C5-R01:** one separately approved C1 R01 inference.
- **C5-U01:** one separately approved C1 U01 inference.

Neither is authorized here. Each needs a fresh explicit approval, games-closed
confirmation, issued/expiry window of at most 15 minutes, exact case/content binding
and unused experiment ID. The second test must not start automatically after the
first, even if the first succeeds. Failed admission/inference has no automatic
retry; do not reuse an attempt identity or relax any threshold.

Retain verified cached Qwen3.5-2B/runtime, context 4096, cap 256, nonthinking,
text-only/no projector, sampler and full-offload candidate. Shared guard admission
remains 7 GiB physical RAM, 6 GiB commit, 3584 MiB free VRAM, one ten-second window
with at most 0.5 GiB peak-to-final decline, quiet GPU, Student 1 jobs/ownership and
exclusive-worker checks. Runtime floors remain 2 GiB RAM/commit and 512 MiB VRAM;
fresh pre-spawn checks, monitoring, owned cleanup and no retries remain mandatory.

No Feedback 1.2, production Qwen3-VL, resource values, Student 1, live data,
configuration or service changes. No model download, loading, tokenization,
GPU inference, restart, commit or push is authorized by C4.
