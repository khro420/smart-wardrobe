# Recommender language investigation — inactive candidate

The active recommendation-quality 1.1.0 / Grammar 1.4.3 implementation is
unchanged. No models ran, services restarted, live data changed or candidate
activation occurred during this investigation.

## What the retained evidence establishes

The fresh result remains **27/40 overall, 19/32 supported requests accepted**.
Eight refusal controls passed; 13 supported requests were refused. Corrected
40/40 replay remains exposed development evidence, not fresh accuracy.
The fresh batch ran Grammar 1.4.2 before the current 1.4.3 corrections; it is
not a fresh measurement of the currently active interpreter.

Most failures originated in deterministic source processing: event/participant
coverage (Q03/Q11), presenter binding outside a relative-clause subtree (Q05),
nominal/prepositional modifier binding (Q19/Q24), optional-strength discourse
(Q22/Q23/Q29), appearance complements (Q25), negative pattern binding (Q27),
unique references (Q31), exclusion/replacement discourse (Q32), and the optional
category-family restriction (Q40). These are not evidence that all ordinary
language needs to be refused for safety.

MiniLM is currently **diagnostic rather than authoritative**: `semantic_structured.select`
returns the deterministic analysis context as its prediction and records the
unrestricted model argmax separately. It cannot rescue an event rejected before
classification. Its Q11 shopping prediction was genuinely wrong and remains
retained. Do not describe source-rule corrections as improved model accuracy.

Source coverage protects important meaning but mixes clothing predicates,
operators, event details, grammatical links and request framing. It also derives
event vocabulary by reparsing policy examples. A whole-request refusal gives
little information about which unit is unresolved. The appropriate distinction
is semantic relevance and source scope, not simply ignoring unfamiliar words.

## Prepared reusable changes

`backend/app/development/recommender_language` is a pure, offline candidate.
It accepts one caller-supplied dependency document and optional retained NLI
diagnostic; it has no model loader, endpoint, worker or production dispatch.

- The event/role policy is extracted from the frozen 1.4.3 source assembler.
  Context examples are no longer parsed during candidate interpretation.
- A coverage ledger distinguishes bound meaning, grammatical links, request
  frames, limited discourse and unresolved units. Unresolved operators and
  unsupported clothing properties still prevent acceptance. Clarification
  retains exact unresolved spans instead of silently discarding them.
- One same-garment optional wish can use the existing attribute operators for
  pattern, style and material as well as category/colour. Existing comparators
  preserve Unknown, source qualification and same-member conjunction. No new
  score, weight, preference aggregation or taxonomy is introduced.
- Negative/past preference and mandatory-strength markers are distinguished.
  An authored dependency control proves the older binding could compile a
  negative attribute inside an optional wish as a hard prohibition. The candidate
  refuses this unresolved scope instead; it does not pretend negative optional
  interpretation is complete.
- An immutable turn plan preserves parent hard conditions, separate source
  documents and owner/wearer/catalog binding. The retained ordinary “another
  outfit” parse can be bound to a parent instead of treated as a standalone
  incomplete request. Added conditions cannot silently erase prior ones;
  replacing an optional wish cannot delete a hard requirement.

These lessons reuse the Reviewer's separation of speech acts, references,
requirements and evidence. Reviewer code and its contracts are untouched. The
candidate source extraction is a temporary versioned compatibility boundary,
not another active historical-reader cascade.

## Limits that remain real

The finite context/event lexicon is still a bottleneck. This candidate does not
make MiniLM a new semantic extractor or establish general conversational accuracy.
Unsupported properties cannot be inferred from garment appearance. Distinct
independent wishes still need explicit aggregation/priority rather than arbitrary
weights. Negative optional predicates and ambiguous replacement turns remain
coverage gaps, not automatically genuine user ambiguity.

Optional continuation is explicitly blocked in the live action/store and shared
selection kernel. Removing only the action check would fail or break historical
proofs. A future version must filter complete seen outfits, preserve mandatory
meaning, apply the existing optional bounds to its declared remaining pool,
recompute resolution and independently verify the decision. Offline turn plans
do **not** implement or authorize that selection path. Explicit hard-condition
replacement and ambiguous pronouns are not silently guessed.

## Consolidated validation prepared, not executed

`backend/tests/fixtures/recommender_language_acceptance_pending.json` freezes
**60 new utterances**: 20 occasion/role cases covering all 18 contexts, eight
mandatory-binding cases, eight optional-preference cases, 12 clarification or
capability controls, and 12 parent-bound follow-ups. Parents reuse retained
source evidence and are not counted or rerun as fresh inputs. Wording, expected
outcomes, parent-source hash, candidate-source hashes and protocol are frozen
before inference. These are software-authored expectations, not independent
human judgments or a statistically representative benchmark.

The proposed single CPU batch must use the same genuine parse/NLI evidence for
active and candidate comparisons; the candidate must not influence expectations.
Measure supported acceptance, false refusals/acceptances, context and role,
scope/polarity, mandatory/optional strength, Unknown handling, source coverage,
and stateful hard-condition preservation separately. A safe refusal of a clear
negative optional wish counts as a **coverage failure**, not successful ambiguity
handling. A correctly compiled contradiction yielding no selection is acceptable.

Fresh approval is required. Retain 8 GiB preload and 2 GiB runtime RAM admission,
CPU-only model/device checks and serialization. No automatic retry, extra model,
garment/GPU inference or activation is part of that approval. Preserve every
failure and compare corrected replay separately if subsequent fixes are needed.

No formal project requirement, scoring policy or NFR-02 changed. Performance
acceptance remains deferred. Ordinary-language reliability must be measured
before replacing the live interpreter; software tests alone are insufficient.
