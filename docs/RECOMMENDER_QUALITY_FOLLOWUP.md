# Registered wardrobe recommendation follow-up

The `registered_wardrobe_quality_v1` opt-in now writes version
`registered-wardrobe-quality-1.1.0` using `hybrid-semantic-intent-1.4.3`.
The unchanged numerical policy remains `wardrobe_quality_scoring_v1`.
Historical 1.0.0 records, idempotent receipts and their alternatives keep the
archived 1.4.2 interpreter and exact original reader. The separate development
mixed-wardrobe profile is unchanged.

## What changed

New recommendations carry a signed, independently recomputed evidence summary:
an exact recorded appearance match, an available recorded-style compromise,
a ranking trade-off, or missing evidence. A higher compatibility/preference
score cannot turn a lower appearance match into a claim of suitability.
Unknown candidate evidence prevents a proven-wardrobe-shortage claim. Context
defaults remain prototype conventions, not dress codes. No arbitrary suitability
cutoff, colour-harmony rule, new weights or human judgments were introduced.

For optional requests, variety may select an alternative only when total and
R/C/P contributions and optional satisfaction are identical. The original
optional promotion bounds and mandatory constraints remain authoritative.
Optional-request automatic continuation remains unavailable. Users can edit a
complete request after a refusal as well as after a selected outfit.

The additive dependency-binding interpreter supports nominal colour/pattern
phrases, scoped `without`, explicit preference discourse, unique garment
references, presenter relative clauses and owned appearance goals. It retains
exact source offsets and fails closed on uncovered conditional requirements,
unknown attributes, other actors and ambiguous OR/reference scopes. No model
weights, taxonomy, protected Reviewer parser or old grammar files changed.

## Evidence and limits

One previously frozen 40-request MiniLM/spaCy CPU batch produced **27/40** correct
outcomes: 19 correct accepts, eight correct refusals, 13 false refusals and no
false accepts under its frozen expectations. Preserve this result. The additive
corrections pass **40/40 retained development replay**, and preserve the previous
36-request meanings; neither replay is a fresh generalization result. The
underlying NLI diagnostic still misclassified the seeing-friends example as
shopping; explicit dependency-bound event evidence supplies the corrected route.

The prepared optional-result checker assumed colour was the first sorted
predicate. Replay now finds the named colour axis. All four corresponding fresh
requests had refused, so this correction changes no original fresh outcome.

Preload admission was 8.44 GiB available RAM. The single CPU batch sampled a
7.43 GiB minimum available RAM and 0.99 GiB peak worker working set. Existing
8 GiB preload and 2 GiB runtime RAM protections were preserved. No subsequent
model execution was used for corrections, route tests or browser tests.

Recommendation controls use labelled development garments. Disposable route
tests use real authentication and ordinary registration/confirmation with mocked
garment processing; they establish ownership/integration behavior, not real
fashion quality. The live registered inventory continues to exclude unregistered
development fixture rows. The relative summaries do not certify that the best
available outfit is genuinely suitable. Wearer judgments on real wardrobe
choices are still needed before calibrating compatibility rules or weights.

NFR-02 and capacity/performance acceptance are deferred, not removed or redefined.
No formal requirement changed. This is an additive interpretation, explanation
and tie-diversity refinement; earlier documented technical defaults are retained
as historical evidence, not presented as validated fashion rules.

## Operation and rollback

Keep the existing environment setting
`SMART_WARDROBE_RECOMMENDATION_PROFILE=registered_wardrobe_quality_v1`.
Only the owned backend needs restarting to load the new dispatch. No model
downloads, database migration or Student 1 setting changes are needed.

For rollback, stop the owned backend, restore only the original registered
dispatch module and changed frontend files from the private follow-up source
snapshot, then start the owned backend. Keep the candidate files and evidence.
New-version saved records require the candidate reader; do not delete records or
restore an old database. A temporary rollback must not reinterpret 1.1.0 records
as 1.0.0. The private report records verification and any authentication limit.
