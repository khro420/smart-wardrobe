# Objective-aware Reviewer feedback

The baseline is `a2ca17f41981192d0d5d3fe6d7aec0854364663a`.
The annotated checkpoint is `smart-wardrobe-pre-objective-feedback-v1`.

## Assessment changes

Request interpretation stays at `outfit-review-request-1.4.0`. Feedback
`active-review-request-feedback-1.6.1` is selected independently through
`SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.1`.
The previous feedback builder remains selectable with value `1.6.0`.

The additive builder consumes the existing typed objective comparisons,
mandatory requirement results and occasion dimensions. It records
`objective_outcomes` with garment IDs, exact references, target and outcome.
The frontend receives those same outcomes as its displayed dimensions.

Identical confirmed colour sets or saved-style sets establish that the requested
difference is absent. Differing sets establish a recorded difference using the
existing comparison, with aesthetic and venue limitations retained. Unknown,
uncertain and multicoloured evidence retains the existing abstention.

The overall verdict gives unmet explicit objectives priority over general
compatibility. A shopping match and an unmet colour contrast both appear in
the explanation. Mandatory failures retain priority. Clarification and other
known outcomes can coexist.

Conditional options are generated for confirmed appearance, contrast,
dress-code and occasion-style mismatches. Suggestions name the same recorded
clothing category and retain confirmed colours for style changes. They are
hypothetical categories to reassess, with no claim of ownership or guaranteed
suitability. Contrast options ask the wearer to choose one piece first.

Every mandatory condition must already be true before any optional change is
offered. A change is withheld for a protected garment or when a mandatory
predicate governs the changed attribute. This conservative gate preserves
same-member conjunctions, alternatives and negation without suggesting a new
unverified value. Other required details must be retained. Contradictory or
unresolved requirements suppress clothing-change options. A known black-trouser
requirement permits a conditional black-trouser style option for an interview.
A required casual style prevents advice to replace that style.

## Representative reproduction

Exact texts of the eight latest manual tests were unavailable in the supplied
request. Eight representative cases were frozen in the focused test file.
These use an authored confirmed black casual shirt and black casual trousers.

| Input | Expected and verified outcome |
|---|---|
| Is this outfit suitable for going shopping? | Existing shopping appearance match |
| I want to look vintage. | Desired appearance unmet, conditional vintage-style options |
| Do my colours match? | Recorded colour relationship |
| I want my colours to contrast. | Colour contrast not achieved, conditional one-piece colour option |
| Do my clothes match in style? | Recorded shared-style relationship |
| I want contrasting styles. | Style contrast not achieved, conditional one-piece style option |
| The dress code is formal. | Stated formal-style mismatch and conditional formal-style options |
| I'm going shopping and I want my colours to contrast. | Shopping match and colour contrast not achieved |

Additional controls cover matching casual appearance, different confirmed
colours/styles, unknown colours, conflicting appearance goals, mandatory black
trousers, a failed white-trouser requirement and mandatory casual styling.

## Verification evidence

Private logs and complete final API input/results are retained under the local
reviews directory `reviewer_objective_20261203`.

- Initial assessment run passed 14 checks and exposed one incorrect assumption
  about the parent occasion state vocabulary. The adapter now maps the typed
  parent states to explicit objective outcomes.
- Focused regression passed 67 checks with 63 explicitly disabled model tests.
- Genuine CPU/API and Assistant regressions passed 102 checks. The accompanying
  browser test exposed that the frontend displayed old dimensions. The corrected
  builder supplies its typed outcomes as the displayed dimensions.
- The subsequent focused API, comparator and authenticated Chrome run passed
  22 checks. It exercised the real disposable backend with bearer authentication,
  existing guarded CPU NLP and generated image fixtures.
- Final affected API/comparator verification passed 21 checks.
- TypeScript and production build passed.
- Two intermediate release invocations failed test collection because an
  encoding edit corrupted the test file's first-line BOM. Corrected collection
  and executions are retained separately.
- The retained warning concerns deprecated httpx TestClient integration.

Pure comparator controls use authored facts. API and browser executions use the
existing NLP models through the resource guard. Garment recognition is not
executed. These development tests provide no new human fashion-validation credit.
Screenshots, video and traces are disabled.

## Activation and rollback

Keep `SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.4.0`.
Set `SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.1` and restart the owned
backend when jobs are idle. Advanced settings remain available. Assistant
`shopping_purpose_v1` and registered selection 1.6.2 remain selected.

Reusable rollback trigger

`ROLLBACK SMART WARDROBE TO PRE-OBJECTIVE-FEEDBACK`

Restore only `SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.0` and restart
the owned backend when jobs are idle. Retain request 1.4.0, the additive readers,
all current data, later work and rollback tags. Do not reset Git or restore a
database snapshot. The baseline assessment source remains in
`review_feedback_v16.py`.

## Limits

The exact latest manual sentences still require provision for exact reproduction.
Advice is conservative where requirements constrain a proposed change.
Different saved labels and colour names support relationship observations, with
visual attractiveness, measured contrast and event compliance remaining unverified.
