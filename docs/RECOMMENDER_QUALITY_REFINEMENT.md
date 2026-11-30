# Registered wardrobe recommendation quality

This refinement separates the normal authenticated wardrobe from the explicitly
labelled mixed-development catalogue. Enable locally with
`SMART_WARDROBE_RECOMMENDATION_PROFILE=registered_wardrobe_quality_v1`.
The existing Assistant, confirmed-description, wearer/category, attribute and
context18 configurations remain required. No new model assets are used.

## What changed, and why

The versioned `wardrobe_quality_scoring_v1` profile retains exact
`3/5 R + 1/5 C + 1/5 P`. It changes these implementation decisions:

* A standalone one-piece has no garment-pair compatibility observation. The
  existing compatibility decision policy's explicit **1/2 no-pair reference**
  replaces the accidental zero ranking contribution. Raw evidence remains Not
  Applicable. The reference is not an earned dress-quality rating, nor an
  instruction to rank every dress above separates.
* An implicit everyday appearance target ranks qualified known styles instead
  of silently banning other styles. A matching label earns 1, an existing
  Fashion Compatibility v2 adjacency 3/4, and another known style 0 in R.
  Multiple saved labels use their best supported relationship to that target.
  Explicit style/formality conditions, contextual denials, secondary contextual
  restrictions, missing evidence and stale evidence keep their strict checks.
  No style label or external dress code is invented.
* An explicit like/dislike for the **complete outfit** takes precedence over
  inferred attribute preferences in P. Otherwise P retains its original stored
  preference calculation. With neither usable source, an explicit neutral 1/2
  reference applies. No general dislike of a colour, style or constituent
  garment is learned from one outfit vote. Raw preference evidence is retained.
* Diversity breaks ties in the highest **total** score, using recent base and
  garment exposure before component/stable-identity tie breaks. It never
  promotes a lower total for variety. Current alternative lineage counts as
  exposure, never dislike. Feedback and exposure are owner/wearer scoped;
  mixed/synthetic development histories do not become normal personalization.
* Alternatives exclude the complete previously returned combinations rather
  than banning every possible layering of the same base. The old inferred-R
  continuation floor is removed for this profile; actual mandatory conditions
  remain unchanged. The ten-result bound and existing optional-request policy
  remain. Optional text requests still have no automatic continuation.

The prototype colour, pattern, silhouette, sleeve-layering and style-pair rules
and their weights remain unchanged. They encode conventions, not independently
validated taste, fit, event compliance or general fashion accuracy. Lower-bound
scoring of missing active factors can disadvantage sparsely described garments;
it is disclosed rather than turned into fabricated evidence. Pairwise wearer
judgments are needed before changing these numeric weights on quality grounds.

## Genuine wardrobe boundary and reproducibility

The registered profile captures only the normal owned, confirmed, available,
wearer-permitted processing/media/description sources. Caller-supplied facts and
synthetic fixture declarations are not admitted. It reuses the existing shared
structural enumeration, typed constraints, Fashion v2 factors, source capture,
independent locked verification and atomic recommendation/history mirrors. Automatic sole-wearer selection and explicit wearer selection retain their actual distinct origin in the signed scope and continuation. Historical source revalidation still uses the pinned syntax parser (without repeating NLI classification), so the same CPU admission applies to it as well.

Its signed proofs use a distinct `registered_wardrobe_selection` namespace and
`recommendation_selection_proofs` table, created on the first successful normal
write. Existing mixed and fixture receipts keep their original readers and
numeric meanings. Registered feedback is stored separately, inactive for the
legacy preference normalizer. Historic results never rerank after a new vote.
Selected current garments retain normal Save as Outfit and visualization
eligibility checks; no visualization inference is needed for these checks.

Proof signatures are domain separated from authentication but derived from the
existing server token secret. Rotating that secret requires preserving the
corresponding proof key to retain signature verification; key rotation/migration
is not implemented by this local refinement.

“Edit this request” opens an editable new request containing the complete prior
text and captured typed controls. It performs no model call until submission.
There is no hidden multi-turn memory that can silently erase a prior condition.

Capabilities are metadata only for the registered profile; they do not load NLP
models or require a fixture-owner installation. Interpretation uses the frozen
Grammar 1.4.2 MiniLM/spaCy reader. CPU admission retains 8 GiB before first loading
and 2 GiB while using the loaded model, with serialized checks and forward-boundary
refusal. Unknown interpretation has no old-parser fallback. Explicit legacy
typed P2/C2/exclusion controls retain their original registered-wardrobe routes;
they are not silently converted into this quality profile.

## Formal requirements versus technical choices

The FYP 1 report's RN13–RN21 require filtered, structurally valid, eligible
outfits, hard constraints before scoring, documented R/C/P scoring, ranked
selection and one result. RN19–RN20 motivate preserving the highest total and
using diversity only within its ties. The final experimental numeric weights
were not specified as immutable formal requirements in that report. This phase
nevertheless retains the weights because software controls alone cannot justify
a better fashion weighting.

The no-pair reference, interpretation of implicit style objectives, explicit
feedback precedence, tie ordering and complete-outfit alternative identity are
versioned technical deviations from the previous implementation. Their reasons
and limitations above belong in the final FYP implementation report. No agreed
formal requirement is changed here. Homepage uniform random selection is kept.

**NFR-02 is unchanged and deferred**, including the 200-garment capacity and
five-second acceptance campaign. Existing capacity admission is not expanded.
No performance optimization or new NFR acceptance claim is made.

## Evidence and remaining acceptance

The controls use labelled development wardrobes, retained real NLP annotations,
genuine authenticated login on disposable SQLite/media, and the actual browser
components against those disposable routes. Software agreement is not proof of
fashion quality or new recognition accuracy. Live owner-wardrobe acceptance is
distinct from these tests and requires an authenticated user session.

Forty additional development language requests and expected interpretations are
frozen privately before any model execution. A further real MiniLM/spaCy batch
requires separate authorization. The previous fresh 33/36 and corrected retained
36/36 results are preserved; replay and capitalization controls are not fresh
generalization accuracy.

The smallest substantive quality study is a wearer-reviewed pairwise comparison
of plausible registered outfits for explicit goals, recording preference,
reason, missing facts and disagreements before exposing scores. Include dresses,
separates, multilabel styles, mixed styles, sparse facts and repeated/alternative
choices. Such judgments must actually be supplied; neither authored control
labels nor model prose can stand in for them. No validated fashion accuracy is
claimed until that evidence exists.
