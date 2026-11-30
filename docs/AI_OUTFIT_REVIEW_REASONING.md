# Outfit Review 1.2 — grounded reasoning and score explanations

This additive assessment path reuses the existing Qwen4B runtime, protected photo,
confirmation and CPU occasion adapter. It does not change Outfit Assistant, CV,
wardrobe evidence or old observation/confirmation/assessment readers.

## Why the old feedback was generic

The 1.1 feedback contract allowed one reason code per dimension and then rendered
boilerplate. `mixed + repeated_colour` needed no actual conflicting explanation.
Generic advice options could be selected without an explicit dress-code need.
The H2 review genuinely lacked styles/patterns; it also lost its known lower-body
position when an exact subtype was left Unknown. Materials were never required
for the ordinary library judgment, and are not inferred now.

## Model reasoning and grounding

The new `outfit-review-judgments-1.2.0` uses a server-built, hashed catalog bound to
the authenticated confirmation and structured occasion. It contains exact facts,
possible relationships, tradeoffs and conditional advice. Examples include a
neutral base with a repeated accent, shared reviewed style, plain/pattern balance,
and confirmed layer structure. These are opportunities for Qwen to assess, not
automatic ratings. Neutral colour here narrowly means black/white/grey; no hidden
fabric, fit, comfort or brightness measurement is introduced.

Qwen selects cited strengths, concerns, an anchor and useful advice. Concrete
sentences are rendered from those source-bound entries rather than accepting
unchecked model prose. This limits expressiveness, but prevents a citation from
being used to smuggle in cotton, brands, body claims or invented garments.
The independent reader reconstructs the catalog, checks its hash, ID scope,
opposite judgments, duplicate selections and complete garment-evidence coverage.

## Anchors remain subjective

The existing weights40/25/20/15 and points90/75/50/25 remain. Strong/coherent need
supported strengths and no selected concern. Mixed requires a strength **and** a
distinct grounded tradeoff; needs-attention needs a concern. Opposite claims about
the same relationship cannot justify a mixed rating. Unknown is not a clothing
flaw. No old result is upgraded or rewritten. A coordinated palette is not penalized
merely for having more than one colour, and a higher score is never manufactured.

Selected rationales must cover each assessed dimension's required evidence for
every item; a blue pair alone cannot rate an otherwise uncited black top. The
model may abstain even when inputs are present. Exact Fraction arithmetic and no
missing-weight redistribution remain; an incomplete review has no overall score.

## Supported scope and abstention

Known coarse wearing positions can replace exact subtypes for style/occasion
assessment when appearance labels are explicitly reviewed. The editor offers an
optional position control only for Unknown types; selecting lower-body does not
decide skirt, shorts or skort. The correction and original prediction stay bound
to the existing owner/image/revision history.

Complete occasion scoring still needs a reviewed one-piece or upper/lower outfit,
known styles, resolved feet, and no unassessed extra requirements. Explicit dress
codes are compared with reviewed canonical appearance labels, not treated as
verified venue compliance. Unsupported/conflicting codes remain unassessable.
Patterns/layers still need actual reviewed pattern and layer facts. Limited
insights about supported pieces can display while a whole dimension abstains.
The UI explains the specific missing evidence instead of asking users to guess.

Advice refers to confirmed pieces. Proposed replacements are explicitly
hypothetical. Generic venue-code advice is unavailable without a supplied code.
No advice is required when no useful, supported change is identified.

## Versions, runtime and limits

Feedback/rubric1.2.0 are separate from unchanged1.1.0 readers. The old CPU summary
is still labelled separately. Qwen assets/runtime, GPU guard, serialization,
`--cache-ram 0`,8GiB preload/2GiB runtime RAM and512MiB free-VRAM floors stay intact.
Input catalogs are bounded; an over-large model input refuses rather than silently
dropping garments. No automatic model retry, permanent history or registration is
added. The existing backend must reload the new assessor before local use.

The eight-case fixture bank tests grounding and abstention, not model accuracy.
Human H2 styling opinion is a subjective reference on an exposed case, not blinded
ground truth. Any actual model disagreement must remain visible. Successful JSON,
user corrections and deterministic scores do not establish general fashion accuracy.

## Initial real check

One exposed H2 case completed real analysis, authenticated corrections and real
reasoned feedback. The user explicitly reviewed casual appearance for each item
and the lower-body position while keeping the lower subtype unresolved. Accepted
ratings were75 occasion,90 colour and75 style; patterns/layering remained Unknown,
so the overall score was withheld. The palette explanation identified the black
neutral base and repeated blue accent. It agreed with one subjective human colour
opinion; that is not a blinded/general accuracy result. New evidence was supplied
since the1.1 baseline, so the increased number of assessed dimensions is not a
controlled before/after experiment. Some repeated wording remains.

## Feedback 1.3: whole-outfit relationships (Phase 3K)

The additive `assessment_v13.py` reader replaces the prewritten1.2 claim menu
for new requests. Qwen chooses relationships between actual confirmed fact
references: cohesion, intentional contrast, competition or purpose tension. It
also chooses why the relationship matters (continuity, visual focus, contrast,
the stated activity or an explicit appearance request) and whether its impact
is defining or supporting. These are general aesthetic operators, not rules
that map a particular garment, style, sport or colour to a rating.
Mechanisms explain how the pieces interact: exact value repetition, confirmed
differences, subjective balance, actual layer order or a purpose comparison.
Repetition, contrast and layers have independent source checks; for example,
blue can only be said to repeat when the cited garments actually record blue.

The model receives the entire confirmed inventory, known facts, unresolved
attributes and typed occasion/requirements. It does not receive a photograph
in this text-only pass. Uncertain candidate values are labelled separately and
cannot become cited facts. Proportions, fit, material, performance, safety and
unseen details remain unassessable. Broad activity classes are not dress codes.
The unchanged occasion adapter retains the actual source activity, modifiers,
role and requirements; new activities still receive appearance-only feedback
and no numerical occasion score.

No unchecked factual prose is accepted. The independently reconstructed catalog
binds the confirmation and occasion. Rendering names only existing pieces and
their confirmed values, while identifying the selected relationship as an AI
styling judgment. This bounded language is less expressive than free-form prose;
it does not independently prove that a subjective fashion judgment is correct.

Every scored relationship connects multiple garments where applicable. Their
union must cover every required item/fact for the dimension. Opposite effects
on the same fact set, invented references, arbitrary rationales, duplicate
fields and ungrounded changes refuse. Contrast needs distinct recorded values;
different colours/styles/patterns alone never force a penalty. An explicit
dress requirement cannot be bypassed with generic occasion praise. A visual
comparison is not certification against organizer rules. User confirmations
remain fallible and distinct from measured initial model accuracy.

The40/25/20/15 weights and90/75/50/25 anchors are unchanged. Strong now explicitly
requires a defining positive relationship; coherent uses supporting positives;
mixed requires distinct strength/concern bases. Unknown retains the1.2 score
eligibility boundaries. Missing weights are never redistributed and incomplete
reviews withhold the overall score. Exact Fraction calculation is unchanged.

Up to two optional tips refer to selected relationships. Retain a working
combination, repeat an existing palette, simplify a judged competition, address
an explicit appearance mismatch or reconsider a confirmed layer arrangement.
Replacements are hypothetical, not claimed to be owned or visible. No advice is
required. The UI retains concise strengths/concerns and reveals detailed rating
explanations on demand rather than repeating entire sections by default.

`QwenRelationalAssessor` is implemented as a candidate runner, but the authenticated
route retains Feedback1.2 pending real-model compatibility verification. Do not
activate the candidate merely because its CPU controls pass. Feedback1.2 and older
readers/runners remain available unchanged, including previously displayed results. No proof conversion or database
migration is required. A backend restart discards temporary in-memory sessions;
finish existing reviews before restarting. Worker parameters,32-layer vision,16-layer text feedback,
context6144,`--cache-ram 0`, serialization and all memory guards stay unchanged.

The12 predeclared diverse fixture controls and adversarial tests validate
grounding, explicit-request handling, abstention and exact arithmetic using
scripted judgments. They are not model accuracy, human fashion agreement or
held-out real-image quality measurements. Existing H2 opinions remain subjective
exposed references; its lower subtype stays unresolved. A single approved real
feedback test can establish runtime compatibility only, not broad fashion accuracy.

### Bounded real test and activation hold

The single approved3K feedback run completed inference but was rejected. It
selected occasion contrast using roles without reviewed styles, rated a blue pair
without the black top, omitted wearing-position citations in the style rationale,
and proposed explicit-request alignment without such a request. No assessment or
score was accepted. Raw output, original schema and source digest remain retained.

A subsequent CPU-only schema correction requires the first scored relationship
to cover the whole dimension, allows a secondary pair highlight, removes source-
impossible contrasts and restricts advice to its dimension/explicit source scope.
The independent verifier was not relaxed. This correction has not had another
model call; the exposed failure is a regression, not held-out evidence. The main
application deliberately remains on Feedback1.2. Broader fashion quality and
human agreement remain unestablished; do not promote1.3 before a new separately
approved real compatibility check and diverse human-reviewed quality evaluation.

### Phase 3K-B: consistent primary judgment and optional tradeoff

Generation profile `outfit-review-relationship-generation-1.1.0` preserves the
existing1.3 output contract and independent reader. The3K-A response illustrates
a schema gap: two independently constrained relationships could choose opposing
effects with identical evidence. Different effects can coexist in principle
under different goals, but that response did not supply the distinct support
required by this contract's mixed anchor. Internal model motivation is unknown.

The revised decoder jointly binds mixed relationships: a beneficial relationship
comes first and a detrimental one second, using different substantive garment
bundles that together cover every required fact. Generic scopes omit one member
or group exact shared source values and complements. These are bounded evidence
views, not fashion rules or scores. Unsupported/unknown values never join them.
Contrasting labels alone cannot generate a competition rationale; a separate
balance or confirmed layer-order judgment is required. Its aesthetic correctness
still needs human evaluation and is not proved by structural validation.

A single coherent primary judgment is preferred. A second insight is optional;
strengths, concerns and advice are never required just to fill a review. Optional
second insights also use a distinct scope. Neutral differences remain factual
observations; no supported evaluative effect means abstention, not a fabricated
flaw. Continuity/focal-balance goals are assessment lenses, not invented user
preferences. No postprocessing drops contradictions or changes model anchors.

The existing reader still rejects identical bases regardless of different effect
labels or reference ordering. It retains exact40/25/20/15 arithmetic, complete
coverage, source/occasion binding, explicit-code priority, advice validation and
overall abstention. Feedback1.2 remains the main application default. No route,
runtime parameter, vision configuration, occasion policy or live-data change is
needed for this inactive generation correction. New controls and any new pilot
are development evidence, not held-out or human fashion-accuracy measurements.

### Phase 3K-D: partial evidence and versioned explanations

The inactive `assessment_v131.py` candidate delegates every raw judgment to the
unchanged1.3 independent reader before rendering. It returns presentation patch
`outfit-review-feedback-1.3.1`; the judgment contract and exact rubric remain1.3.0.
`QwenExplainedAssessor` uses the same worker/guard. The route still selects1.2.
Old1.2/1.3.0 readers and previously stored text are not reinterpreted or upgraded.

Generation profile `outfit-review-relationship-generation-1.2.0` binds partial
Not-Assessable insights to real attribute bundles as well as scored ones. Roles
alone cannot supply style repetition; one known value is not repetition. Contrast
needs distinguishable attributes, purpose needs reviewed style and layers need
the actual confirmed relation. Empty abstention remains allowed. No completed
invalid response is repaired, dropped into acceptance or assigned a replacement
score. The exposed3K-C C04 failure remains rejected.

Five accepted75s from two partial cases do not establish a middle-anchor model
bias. The rejected conflict and absence of real mixed anchors limit inference.
One concrete decoder gap was that strong could generate only supporting insights
although validation requires a defining strength. The new decoder requires a
defining primary relationship if the model chooses strong. It does not choose
that anchor for it. Instructions distinguish aesthetic significance from mere
evidence completeness and keep90/75/50/25,40/25/20/15 and abstention unchanged.

Explanations name the confirmed interacting pieces, mechanism and intended visual
goal, and connect explicit-code comparisons with the actual occasion and role.
Code alignment remains an appearance comparison, not organizer verification;
activity appearance never establishes physical performance or safety. No new
occasion-specific fashion rules or unchecked factual prose are introduced.

After acceptance only, same-effect/mechanism/goal/significance subset statements
with no new substantive attribute values can share one display explanation.
Original relationships, citations and raw judgments remain present, with an
explicit display-group mapping. Opposite effects and genuinely different
mechanisms are not merged; contradiction rejection occurs before presentation.
Detailed dimension explanations and shorter source-specific strengths avoid
repeating entire paragraphs. The minimal frontend change recognizes patch1.3.1.

These improve source constraints and presentation, not established fashion
accuracy. The bounded relationship vocabulary still limits nuanced free-form
reasoning. Fresh disposable conflict/coordinated cases and separate GPU approval
are required for real verification. Keep1.2 active and all resource floors intact.

### Phase 3K-E: inactive requirement-aware Feedback 1.3.2

The exposed F01 output could legally abstain with an empty occasion relationship:
the historical reader checks explicit-code comparisons only when supplied. Its
style75 was internal casual coherence, not proof that the formal request was met.
No missing source facts required that abstention. F02 was grounded but label-heavy.
Those raw results remain unchanged and are development evidence, not fresh tests.

`requirement_coverage.py` projects the **existing typed** occasion requirements;
it does not reimplement semantic NLP or infer dress rules. Each retained scalar,
same-member conjunction/OR group, negation, optional wish or unsupported fragment
has an identity, pointer, original source, scope and exact applicable evidence.
Existing activity-adapter clause spans are preserved. The legacy occasion adapter
does not retain mention-level spans: those entries explicitly use the exact whole
request with `precision=whole_request`, never a guessed mention or rewritten quote.
No assumed workplace, ceremony, religion, venue or sport requirement is added.

The additive `outfit-review-judgments-1.3.2` envelope contains the unchanged1.3.0
judgment plus a source-bound ordered requirement decision for every entry, even
when occasion abstains. Alignment/conflict must agree with independently rebuilt,
representable appearance predicates; unresolved remains available with a reason.
Evidence refs cannot be invented or omitted. Same-member scope, quantifiers and
optional status stay intact. Unsupported material, fit, performance, primary versus
unordered colours and unmapped category taxonomies remain unresolved. Explicit
palette-colour presence, recorded styles, pattern and sleeve length are bounded
comparisons; they are not proof of initial AI accuracy or actual venue compliance.
Conservative vocabulary bridges are visible in the implementation. Multiple style
labels without the requested label do not automatically establish incompatibility.

`assessment_v132.py` first delegates the inner assessment to the unchanged1.3
semantic reader, then adds stricter coverage/contradiction checks. A mandatory
conflict cannot coexist with a positive occasion score; unresolved mandatory
criteria cannot supply an occasion score. Coherent internal style and poor occasion
alignment can coexist. Scores, anchors90/75/50/25, exact40/25/20/15 arithmetic,
mixed-evidence rules and overall abstention remain unchanged. Existing conservative
occasion eligibility is retained: extra scoped requirements and broad activities
still cannot acquire numerical occasion scores merely through this coverage layer.

Abstention reasons distinguish unknown garment/foot/layer information, unsupported
rubric scope, unresolved requirements and an insufficient model judgment despite
available facts. False claims that complete facts are missing are rejected. The
occasion explanation presents the requirement comparisons once; other dimensions
retain their separate aesthetic judgments. The summary cannot reassure the user
that nothing conflicts when a mandatory requirement is unresolved. Raw outer
judgments, canonical inner judgments, citations and provenance are retained.

`QwenRequirementAssessor` is an **inactive** text-only subclass using the existing
worker, parameters,14KB input budget, guards and memory floors. No route/profile
activation was added. Feedback1.2 remains the application default;1.2/1.3/1.3.1
readers are untouched. The frontend only recognizes the additive display version.

CPU contract controls establish verification behavior, not reliable model judgment
or fashion accuracy. Real1.3.2 inference needs separate approval, games-closed
confirmation and all unchanged resource checks. At most two fresh disposable
conflict/alignment calls are proposed, with no prescribed anchors, retries or
activation. No vision inference is required.

### Phase 3K-F: inactive compact Feedback 1.3.3

The two real1.3.2 proposals correctly compared their explicit requirements, but
their separately generated abstention fields contradicted those dispositions or
their scored anchors. Both remain rejected historical results. Do not reinterpret
removing those fields in a new scripted control as a successful old model run.

`assessment_v133.py` introduces a flat `outfit-review-judgments-1.3.3` proposal:
`version`, `input_sha256`, four `dimensions` and optional `advice`. A dimension
contains only its name, anchor and evidence-bound relationships. Qwen still
chooses aesthetic effect, mechanism, significance, strength/concern bases, anchor,
partial insights and practical advice. It can decline any complete aesthetic
judgment. Neither coherence nor a number is forced by complete source facts.

The model no longer generates requirement dispositions, independent abstention
reasons/statuses, an inner assessment envelope, or duplicate whole-dimension
`evidence_refs`. Actual model citations remain exclusively in relationship
`basis`; none are inserted by the adapter. Expected whole-dimension refs are
derived input-scope metadata. The unchanged independent reader rejects a scored
proposal if its actual relationship bases do not cover that full scope.

Adapter `outfit-review-compact-adapter-1.0.0` binds both independently prepared
confirmation/occasion and requirement catalogs into `input_sha256`. It reuses
existing compiled requirements, scopes, source spans and exact recorded-value
comparisons. No NLP, garment classification or activity-specific dress rule is
introduced. Canonical recorded-style matches are appearance-label comparisons,
not physical or venue certification. Unknown/ambiguous style records, unsupported
material/fit/performance criteria, primary colour from an unordered palette and
unmapped category taxonomies remain unresolved. These are not guessed by Qwen.
Legacy coarse source-span limitations remain explicit and unchanged.

Subjective proposals first pass the unchanged1.3 reader. Then statuses are derived
from the verified anchor and actual source/rubric limitations: scored -> assessed;
unknown attributes/foot/layer -> source uncertainty; unresolved mandatory criterion
-> unresolved requirement; broad/additional unsupported scoring scope -> scope
limitation; otherwise Not-Assessable -> model-declined aesthetic judgment. A resolved
conflict does not become an unresolved requirement. A model-declined score stays
absent even when a factual conflict can be displayed separately.

The adapter passes its canonical representation through the unchanged1.3.2 gate,
including strict requirement/score contradiction rejection. It never downgrades
an invalid score to abstention, adds a relationship, adjusts an anchor, invents
advice or repairs a rejected raw proposal. Existing90/75/50/25 anchors, exact
40/25/20/15 weights, mixed-evidence separation and overall abstention remain.

Presentation1.3.0 retains detailed source/citation sections and uses shorter
dimension-specific summaries of actual palette/style/pattern values. Requirement
coverage remains visible in the occasion section; internal style consistency
does not inherit occasion conflict. Ambiguous recorded styles are explicitly
attributed to source uncertainty rather than a fabricated model disposition.
Original compact raw text, canonical inner judgments and the complete derived
canonical assessment/hash remain auditable. Historical readers/text stay intact.

`QwenCompactAssessor` is inactive and reuses all existing text-only runtime
parameters, cached assets and safety guards. The API still selects Feedback1.2;
vision32-layer settings, Occasion1.1, Assistant1.4.1, data and private configuration
are unaffected. No new dependency, profile activation or service restart is needed.

CPU controls separately verify the adapter, historical rejections, diverse
relationships, exact arithmetic, Unknown, authenticated disposable read-back and
display. They establish contract consistency, not model compliance, nuanced
fashion reasoning, score calibration or human accuracy. Actual1.3.3 testing needs
separate approval for at most two guarded text-only calls, with games closed and
unchanged resource/job checks. No automatic inference, retries or activation.

### Phase 3K-G: relationship-attached advice, still inactive Feedback 1.3.3

The retained real1.3.3 R01 proposal named occasion relationship0 even though its
occasion list was empty. Independent rejection was correct. Its generation schema
allowed the reference separately from the list. R02's accepted mixed-colour result
was structurally supported, but its aesthetic concern remained weakly explained;
different recorded colours do not establish actual visual competition by themselves.
Neither historical result is rewritten, discarded or reclassified by this revision.

`assessment_v133g.py` is an additive inactive generation revision, preserving the
original `assessment_v133.py` reader. Its proposal contract is
`outfit-review-linked-advice-judgments-1.0.0`, generation1.5.0, adapter1.0.0 and
presentation1.4.0. Feedback remains in the1.3.3 family, with these explicit contract
identities and the complete raw proposal retained for provenance.

The model emits only version, input identity and four dimensions. Each selected
relationship has an `advice` action, including `none`. There is no independent
advice list, dimension/index reference or tip for an empty relationship list.
Generation branches correlate actions with the actual relationship: preserve a
positive insight; repeat a supported positive colour connection; simplify selected
competition; align an explicit purpose tension; explore an actual confirmed
layer-order judgment. No action is required. The same predicates are checked again
by the new adapter, followed by the unchanged compact and independent readers.

Translation derives the old reference from the action's containing dimension and
position. It preserves every selected action, relationship, significance and
anchor. Invalid actions or more than the existing two-action outfit budget are
rejected, never removed or truncated. The local generation bindings prevent absent
and wrong-kind references; the whole-outfit budget and aesthetic correctness still
need independent checking. No score/status or requirement-decision fields return
to model control. All original score anchors, weights and Unknown behavior remain.

The source-bound requirement comparisons already include exact criteria, scopes,
garment facts and disposition. New guidance asks Qwen to consider their relevance
to the actual activity and role before selecting an occasion relationship, keeping
internal coherence separate. A supported tension may be a partial insight without
a numerical occasion rating. An empty model interpretation still leaves the
independently verified comparison visible; it cannot produce unsupported advice.
The same separation applies to scoped colour, pattern and other supported visual
criteria. There is no invented event rule or automatic negative occasion score.

Aesthetic guidance separates facts, relationship, effect and chosen styling goal.
Neither difference nor intentional contrast is automatically good or bad. Relative
area, dominance, measured attention, material, fit and performance cannot be invented
from unordered names. If a concern lacks a defensible interpretation, the model
should omit it or abstain. No hardcoded colour-pair rule, count penalty or manually
assigned numerical adjustment is added. This guidance is not an accuracy guarantee.

Presentation labels the independent requirement comparison and the AI occasion
interpretation separately, without duplicating the full factual requirement for
an unscored occasion. Other sections explain the selected mechanism/goal and keep
subjective tradeoffs conditional. Partial insights are explicitly marked as limited
and unscored, including in short summaries. Source facts, citations, raw output,
mapped compact proposal and canonical assessment remain auditable. No new subjective
conclusion or factual garment observation is invented to improve the wording.

`QwenLinkedAdviceAssessor` uses the unchanged text-only worker, cache settings,
model assets, resource floors and GPU/job guard. It is not selected by the route;
Feedback1.2 remains active. Occasion1.1, Assistant1.4.1, vision32-layer settings,
Student1 modules, live data and private configuration are untouched.

CPU controls prove binding/translation and historical compatibility, not a model's
fashion expertise or its ability to justify subtle balance judgments. The bounded
relationship vocabulary still limits nuanced free-form explanations. Separate
approval is needed for at most two guarded real-model calls. Preserve unsuccessful
outputs and never repair or retry a failed model result automatically.
