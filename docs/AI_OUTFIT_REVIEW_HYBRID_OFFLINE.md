# Offline hybrid outfit feedback prototype 0.1

Inactive research code only. Feedback 1.2 remains active; Feedback 1.3.3, its
readers, all scores and production dispatch are unchanged. Nothing imports this
prototype from a route or worker. It has no database, media, model or network I/O.

## Three independent stages

1. `hybrid_offline.compile_context` reparses the confirmed review and typed
   occasion, retaining actual garment IDs/regions, correction provenance and
   known/uncertain/unknown fields. It reuses the unchanged requirement catalog,
   three-valued scoped comparison and source explanation. Exact raw proof and
   occasion identities bind the complete context. The model cannot supply it.
2. The compact generation proposal contains a version/input digest and at most
   twelve atomic claims: ID, kind, natural text, evidence refs, actual garment
   IDs and dependency IDs. There are no dimensions, anchors, scores, mandatory
   strengths/weaknesses or required advice. Dynamic decoding restricts source
   references and garment IDs to the independently compiled catalog. There may
   be no claims, and at most two optional suggestions.
3. The independent CPU validator reconstructs context again, checks exact input
   identity, citations, knownness, garment scope and a bounded dependency DAG.
   It retains every original claim and outcome, never repairing or paraphrasing
   a failed statement. No numerical assessment is created or merged.

## Important semantic-validation boundary

A valid citation is not entailment. The prototype does **not** pretend to prove
arbitrary natural-language meaning with a keyword blacklist, model self-grading,
style labels or a fabricated deterministic fashion rule.

Only an exact canonical source statement can pass automatically. For example,
`Recorded item1.style: ["sporty"].` quotes a declaration; it does not establish
comfort, movement or venue compliance. Canonical uncertainty statements retain
all recorded possibilities. Requirements come from the independently reconstructed
comparison, not model decisions; unresolved requirements never imply compliance.

All other natural text is `needs_review` by default and cannot be displayed.
An optional **separate trusted offline reviewer** may provide a `SemanticDecision`
bound to the exact input, full claim and complete transitive dependency content.
Changing a premise while retaining its ID invalidates dependent reviews. Review must
check the sentence's complete meaning, all explicit/implied factual premises,
declared kind, independent standalone meaning, uncertainty and advice relevance.
Review is a fallible external source-adjudication boundary, not automatic prose
verification, authentication, cryptographic truth or human fashion ground truth.
Scripted decisions in CPU tests are explicitly labelled test controls.

Reviewer records must never originate in Qwen output or an HTTP request. Unknown,
invented, foreign, stale or incomplete source bindings fail even with a positive
review. Negative reviews take precedence. A future live review channel would need
authenticated reviewer storage and audit procedures; **none is installed here**.
There is currently no autonomous path for trusted natural-language publication.

## Partial results and suggestions

An invalid envelope (duplicate keys/IDs, stale binding, missing/cyclic dependency,
oversize data or excess suggestions) withholds the entire qualitative result.
Otherwise each claim is independently accepted, rejected or pending review.
Rejected/pending premises withhold all dependent claims transitively, including
advice. A suggestion requires an accepted concern/interpretation expressing its
finding or goal, exact source scope and its own semantic review. A reviewer must
reject unsupported ownership, physical properties, invented user goals and advice
that promises unverified compliance. No advice is required, including mixed styles.

Only an independently reviewed substantive multi-garment relationship or explicit
requirement explanation makes the surviving commentary displayable. Facts alone
remain available in audit but do not masquerade as a useful qualitative review.
Display always states **limited commentary**, never a complete assessment or
verified fashion accuracy. A partial result is explicitly labelled. Surviving
text is byte-for-byte the proposed text; it is never rewritten. Undeclared semantic
dependencies cannot be proved from a graph: standalone meaning is a required part
of the separate text review. No failed content is displayed.

## Frozen CPU pilot

The six cases in `backend/tests/fixtures/outfit_review_hybrid_sources.v01.json`
retain exact Phase 3K-H UTF-8 proof/occasion bytes and original hashes:
R01 conflict, A01 layering, W01 aligned one-piece, M01 mixed styles, U01 uncertainty
and S01 shopping without dress code. These are synthetic declarations, not photo
accuracy or independently rated fashion examples. R01/A01 original qualitative
outputs are retained unchanged as negative raw-protocol controls, never rewritten
into invented successful hybrid outputs. Scripted sentence controls separately
demonstrate that valid refs cannot certify unsupported meaning.

From `backend`, using the existing environment:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/test_outfit_review_hybrid_offline.py -q
.\.venv\Scripts\python.exe -B scripts/outfit_review_hybrid_pilot.py prepare "$env:TEMP\smart-wardrobe-hybrid-pilot-new"
```

The output directory must not already exist. It contains exact contexts, messages,
decoding schemas, source identities, raw negative audits and a freeze manifest.
The script can audit a separately obtained proposal with its `evaluate` command;
it cannot start GPU inference. CPU tests demonstrate contracts and fail-closed
behavior, not useful real-model reasoning or general factual/fashion accuracy.

## Future guarded model verification — separate approval required

At most one R01 and one A01 call, sequentially, only after explicit games-closed
confirmation. Use the existing cached text-only Qwen4B/native worker, sixteen GPU
layers, no projector, context6144, existing sampling, `--fit off`, `--cache-ram 0`.
Keep 8GiB preload RAM, 2GiB runtime RAM and 512MiB free VRAM floors; existing quiet
GPU/activity and Student1 job checks must run before/during each call. No retries,
repairs, schema tuning, new image analysis or activation. The preparation script
is not a replacement for the actual guarded runner.

Preserve raw model JSON, effective request/schema, actual command, resource traces,
all pending/rejected claims and independent source/quality findings. Assess exact
citations, requirement coverage, layers, palette/style explanation, unsupported
premises, useful optional advice and repetition. No human fashion references exist
yet. These CPU controls alone do not justify activation, an accuracy claim or any
new score. Keep production Feedback 1.2.
