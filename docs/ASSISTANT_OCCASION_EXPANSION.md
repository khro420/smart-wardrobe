# Outfit Assistant occasion expansion

This is a versioned consumer expansion of the verified 1.5.1 source-bound NLP path,
not a new model or an experimental recommender. Student 1 and the Reviewer are
unchanged. Development outfit controls are authored test garments, not human
fashion judgments or measurements of real wardrobe recognition accuracy.

## Versions and activation

- Preserved checkpoint: annotated `smart-wardrobe-v1.5.1-pre-occasion-expansion`,
  commit `eb51ee4b0a47667ec96d8c52b055019a63c6fd85`.
- Previous interpreter: `hybrid-semantic-intent-1.5.1`, selection
  `registered-wardrobe-quality-1.3.1`, profile `active_minilm_v2`.
- Expanded interpreter: `hybrid-semantic-intent-1.6.0`, selection
  `registered-wardrobe-quality-1.4.0`, profile `occasion_expansion_v1`.
- New request bundle: `context_22_v1`, `general-context-1.2.0`.
- Existing service-level `SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE=context_18_v1`
  remains unchanged for historical/shared service paths. The registered consumer
  dispatch explicitly compiles the new bundle; authenticated capabilities report
  its 22 contexts. The Reviewer's separate occasion logic is not replaced.
- Portable setup defaults to the expanded profile, while an existing explicit
  rollback setting remains preserved by setup. To opt an existing installation in,
  set only `SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=occasion_expansion_v1` in its
  private backend environment, then restart only the owned backend using
  `scripts/Start-Windows.ps1 -Stop -BackendOnly` and
  `scripts/Start-Windows.ps1 -BackendOnly`.
- Both original rollback tags remain immutable. The runbook contains the new
  configuration-only rollback and the original rollback phrase.

## Supported catalogue: 22 occasions

Existing 18 bindings remain unchanged. Four additions use existing saved styles.
The table lists relative ranking targets, rather than external dress-code rules.

| Canonical ID | Occasion | Appearance ranking target |
|---|---|---|
| `ceremony.wedding` | Wedding | Existing role/code policy; interview smart-casual default remains |
| `professional.job_interview` | Job interview | Existing role/code policy; interview smart-casual default remains |
| `social.date` | Date | smart casual |
| `academic.presentation` | University presentation | Existing role/code policy; interview smart-casual default remains |
| `social.meal` | Dinner | smart casual |
| `travel.journey` | Travel | casual |
| `everyday.academic_attendance` | Ordinary academic attendance | casual |
| `everyday.shopping` | Ordinary shopping | casual |
| `everyday.casual_outing` | Ordinary casual outing | casual |
| `academic.library_study` | Library study | casual |
| `academic.group_study` | Group study | casual |
| `professional.office_day` | Office day | smart casual |
| `professional.workplace_meeting` | Workplace meeting | smart casual |
| `social.birthday_gathering` | Birthday gathering | casual |
| `social.house_gathering` | House gathering | casual |
| `leisure.cinema_outing` | Cinema outing | casual |
| `social.cafe_meetup` | Cafe meetup | casual |
| `leisure.city_sightseeing` | City sightseeing | casual |
| `activity.sports_exercise` | Recreational sports and exercise | sporty |
| `leisure.outdoor_recreation` | Picnics and park leisure | casual |
| `social.festival_carnival` | Music festivals and carnivals | streetwear |
| `social.general_party` | General social parties | smart casual |

The four added initial saved-style predicates are:

| Added occasion | Existing saved-style values | Primary ranking target |
|---|---|---|
| Recreational sports/exercise | sporty | sporty |
| Picnic/park leisure | casual, sporty | casual |
| Music festivals/carnivals | casual, streetwear | streetwear |
| General social parties | casual, smart casual | smart casual |

Sports/exercise requires usable recorded sporty evidence. Other known styles do
not silently become sportswear. Without it the existing no-result path is used.
The other additions retain the existing disclosed-compromise policy: a fully
checked available outfit can still be a style compromise, not a verified match.
Repeated colours or saved styles do not prove attractiveness or physical utility.

### Aliases, overlap and rejected expansion

Volleyball, badminton, tennis, basketball, football, gym attendance, workouts,
jogging, running and exercise share one participant context. Sporty appearance
without an occasion stays an independent clothing/style condition. Spectating is
not participation; a match without a player role is clarified. Third-party,
negated, conditional and quoted activities retain source/ownership restrictions.

Birthday parties and visits to friends' houses retain their existing contexts.
They are not relabelled as general parties. Generic parties fill the remaining
non-specific social celebration gap. Picnics/park leisure are distinguished from
city sightseeing and ordinary shopping; music entertainment events do not imply
religious/ceremonial dress codes.

No additional context was added merely for bohemian, classic, formal, vintage or
minimal labels. They remain independent appearance preferences where supported.
Formal galas/black tie, specialist/protective sports, swimwear and religious
ceremonial requirements are not introduced. The ordinary appearance evidence
cannot establish their requirements. No new general formalwear support exists.

## Interpretation and evidence contracts

`semantic_occasions.py` preserves deterministic-first parsing, source-only clause
projection, pretrained MiniLM NLI fallback, source HMAC binding and independent
recompilation. `semantic_occasions_source.py` adds bounded activity recognition;
`semantic_sports_scope.py` checks participant scope and rejects demonstrated
non-exercise uses of running and ambiguous match attendance. A temporal reference
such as after class does not itself mean the user is attending class as the outfit
occasion. No model output supplies garment attributes or a contextual role.

`semantic_occasions_compiler.py` produces typed 22-context frames. Existing
requirements/exclusions retain their original evidence spans, garment scope,
quantifiers and mandatory/optional meanings. In the badminton example, category
shorts and primary colour black must be satisfied by the same lower garment.

`occasion_catalogue.py` extends existing registry/ranking objects; the pinned
`occasion_catalogue.v1.json` records the source catalogue and its baseline digest.
The final weighting is still exactly `3/5 R + 1/5 C + 1/5 P`. Structural generation,
compatibility factors, personal preference, alternative and exact-outfit feedback
policies are unchanged. Source ownership and qualifying garment evidence remain
mandatory. The normal source contains no installed development synthetic rows.

History dispatch retains the previous readers and an exact pinned pre-expansion
resource manifest. It does not reinterpret saved requests or load models when a
saved recommendation is opened. Current and historical bundle identity checks
remain explicit; unrelated hashes are not admitted.

### Exact MiniLM hypotheses

The existing 18 hypotheses are preserved from 1.5.1. The four new hypotheses use
one representative proposition each; deterministic aliases cover their other
supported forms. An unfamiliar description can still require clarification.

| Context | Actual hypothesis |
|---|---|
| `ceremony.wedding` | Someone is getting married or attending a wedding. |
| `social.meal` | Someone is having dinner or eating a meal. |
| `social.date` | Someone is going on a romantic date. |
| `professional.job_interview` | Someone is attending or conducting a job interview. |
| `academic.presentation` | Someone is presenting or attending a presentation at university. |
| `everyday.academic_attendance` | Someone is going to uni, university classes or lectures. |
| `academic.library_study` | Someone is studying or revising in a library. |
| `academic.group_study` | People are studying together with classmates. |
| `everyday.shopping` | Someone is going shopping or going to buy some things. |
| `professional.office_day` | Someone is spending an ordinary day working at the office. |
| `professional.workplace_meeting` | Someone is attending a business meeting with colleagues. |
| `everyday.casual_outing` | Someone is hanging out casually with friends. |
| `social.birthday_gathering` | Someone is attending a birthday party. |
| `social.house_gathering` | Someone is visiting a friend's home. |
| `leisure.cinema_outing` | Someone is watching a film at a movie theater. |
| `social.cafe_meetup` | People are meeting at a cafe for coffee. |
| `leisure.city_sightseeing` | Someone is sightseeing and exploring the city. |
| `travel.journey` | Someone is travelling on a bus, train or flight. |
| `activity.sports_exercise` | Someone is exercising. |
| `leisure.outdoor_recreation` | Someone is spending leisure time in a park. |
| `social.festival_carnival` | Someone is attending a music festival. |
| `social.general_party` | Someone is attending a party. |

### Semantic policy

The model and label mapping are unchanged. Policy version is
`minilm-context-admission-2.0.0`. All three numeric admission requirements remain:

- Entailment minus neutral >= `0.8596328496932983`.
- Entailment minus contradiction >= `2.1221579909324646`.
- Best/second joint-support separation >= `1.6028280407190323`.

Actual CPU probes demonstrated that a longer disjunctive sports hypothesis
strongly matched unrelated activities. A frozen 13-hypothesis probe over 54 unique
source projections supported narrower hypotheses. No acceptance threshold was
lowered. Even the narrower model can misread running a business; independent
source binding refuses that interpretation. Citations, logits and model confidence
are not treated as proof of garment facts or physical suitability.

## Recorded verification

Private evidence root on the development machine:
`%LOCALAPPDATA%/SmartWardrobe/reviews/occasion_expansion_20261202`.
Private records are not distributed in Git. Public retained syntax/score evidence
is restricted to development language inputs in
`backend/tests/fixtures/occasion_expansion_replay.json`.

| Evidence | Actual result and interpretation |
|---|---|
| Initial calibration | 69 records (33 new controls + 36 retained prior cases); actual CPU scores retained, including failures; not 69 independent fresh successes |
| Narrow-hypothesis probe | 13 candidates, 54 source projections; actual CPU model execution, 54 forwards |
| Full-pipeline diagnosis | All 21 new positive cases accepted, all 12 new negative controls refused; remaining prior limitations retained |
| Frozen held-out/control check | 46/49 fresh outcomes correct: existing 18 contexts 18/18, new paraphrases 14/17, style/garment controls 2/2, refusal controls 12/12 |
| Corrected retained replay | 49/49 after temporal reference, nominal run and game-modifier corrections; **not** a second fresh 49/49 model accuracy result |
| Paired registered API replay | Same authored registered wardrobe: 1.5.1 selected 12/22, expanded version selected 22/22; ten intentional old-catalogue refusals now supported; existing successful cases retained |
| Genuine registered API | 15/15 selected using actual cached CPU spaCy/MiniLM; three prior semantic fallback controls plus twelve new demonstrations below |
| Browser | Actual Chrome/Next/authenticated disposable API; retained genuine NLP evidence; passed ratings, alternatives, read-only history, four added contexts, exercise caveat and unchanged Reviewer availability |

The actual-model integration loaded in 6.71 seconds, completed its software test in
114.39 seconds, recorded minimum available RAM 8.415 GiB and peak process working
set 1.070 GiB. Earlier guarded calibration stages recorded minimum runtime RAM
7.744 GiB. Every real load passed the unchanged 8 GiB preload floor; the continuous
runtime floor remained 2 GiB. A held-out launch at 7.9939 GiB was deferred before
loading, then admitted only after the owner freed memory. No GPU/garment inference,
model downloads or unrelated application termination occurred.

Additional genuine held-out semantic-contribution examples were weights/cardio
(`semantic_fallback`), fitness with physical training, relaxing in a park,
listening to live music at a festival and joining friends for a party. The latter
four used `deterministic_semantically_verified` source coverage: the known cue was
retained, while actual MiniLM evidence verified the extra activity wording. These
are interpretation checks, distinct from the generated-outfit demonstrations.

### Twelve verified new-occasion demonstrations

These are **actual HTTP 201 outfit selections**, not interpretation-only results.
Garment names below belong to an authored disposable registered wardrobe. Only the
weights/cardio example required MiniLM context fallback; direct aliases still use
genuine spaCy parsing. Every request passed the independent selection verification.

| Request | Final occasion | MiniLM fallback | Mandatory clothing | Generated outfit |
|---|---|---|---|---|
| I'm going to play volleyball. | `activity.sports_exercise` | No | None | HTTP 201; short_sleeve_top + shorts |
| I'm going to the gym. | `activity.sports_exercise` | No | None | HTTP 201; short_sleeve_top + shorts |
| I need an outfit for my workout. | `activity.sports_exercise` | No | None | HTTP 201; short_sleeve_top + shorts |
| I'm heading out for an evening jog. | `activity.sports_exercise` | No | None | HTTP 201; short_sleeve_top + shorts |
| I'm meeting my friends to play tennis. | `activity.sports_exercise` | No | None | HTTP 201; short_sleeve_top + shorts |
| I'm going somewhere to lift weights and do cardio. | `activity.sports_exercise` | Yes | None | HTTP 201; short_sleeve_top + shorts |
| I'm playing badminton and I need black shorts. | `activity.sports_exercise` | No | Black lower garment, category shorts, same garment | HTTP 201; short_sleeve_top + shorts |
| I'm going for a picnic. | `leisure.outdoor_recreation` | No | None | HTTP 201; Blue T-shirt + Blue Jeans |
| I'm visiting the park with friends. | `leisure.outdoor_recreation` | No | None | HTTP 201; Blue T-shirt + Beige Shorts |
| I'm attending a music festival. | `social.festival_carnival` | No | None | HTTP 201; Green Sweatshirt + Beige Shorts |
| I'm going to a carnival. | `social.festival_carnival` | No | None | HTTP 201; Green Sweatshirt + Beige Shorts |
| I'm going to a party. | `social.general_party` | No | None | HTTP 201; White Shirt + Black Trousers |

Festival/carnival examples generated available casual garments, disclosed as a
compromise relative to the streetwear ranking target. This is not a claim that
those clothes are independently suitable for an actual venue. Sports garments
carry recorded sporty labels; physical suitability remains unverified.

## Consumer limitations and preservation

- Appearance-only suggestions cannot verify breathability, stretch, moisture
  wicking, comfort, safety, protection, equipment or technical sports performance.
  The exercise result shows this limitation outside collapsed technical details.
- An unfamiliar description or unclear participant/context can require a specific
  clarification. This expansion is not unrestricted real-world occasion support.
- General party and park conventions are provisional saved-style policies, not
  universal fashion rules or human-validated judgments.
- No wearer judgments or recognition accuracy were inferred from controlled tests.
- Reviewer request 1.2.8 / assessment 1.4.8, Student 1, homepage sampling, wardrobe
  ownership, structural composition and scoring were not redesigned.
- Existing runtime configurations, model assets, database rows and all historical
  raw experiment records are preserved. Test-generated records are disposable.

## Rollback

See [NLP_SEMANTIC_FALLBACK_ROLLBACK.md](NLP_SEMANTIC_FALLBACK_ROLLBACK.md).

- `ROLLBACK SMART WARDROBE TO PRE-OCCASION-EXPANSION`
- `ROLLBACK SMART WARDROBE NLP TO PRE-ACTIVE-MINILM V1`

The first switches only the registered semantic activation back to
`active_minilm_v2`; old 18-context behavior remains selectable. Keep the additive
historical readers so records created during expansion remain accessible. Never
use a destructive reset, move an existing tag or delete saved records.

## Final release checks

- Combined current backend regressions: **390 passed, 3 skipped, 0 failures,
  0 errors**, 763.76 seconds (`FINAL_REGRESSIONS.xml` / `.log`). Includes original
  current suites, new catalogue/source/wardrobe controls, all 49 retained held-out
  cases, 36 retained previous-catalogue cases, memory floors and rollback setup.
- The three skips are opt-in genuine NLP, opt-in private-wardrobe browser and
  opt-in controlled browser tests. The genuine NLP and controlled browser tests
  passed separately (`GENUINE_API_BROWSER.xml`, `BROWSER_RETAINED.xml`). The
  private-wardrobe browser test was not rerun or counted as a new pass.
- TypeScript: `npx tsc --noEmit`, exit 0 (`FINAL_TYPESCRIPT.log`).
- Production build: `npm run build`, exit 0 (`PRODUCTION_BUILD.log`). Next's
  temporary verification/build additions to `tsconfig.json` were removed by
  restoring its original bytes; no TypeScript configuration change is committed.
- Actual Chrome browser test: one expected pass, zero unexpected/flaky/skipped
  tests; real Next/API/SQL/authentication with retained genuine NLP evidence.
- Only the owned backend restarted. Existing frontend PID was preserved.
- Normal authenticated runtime: interpreter **1.6.0**, selection **1.4.0**, profile
  **occasion_expansion_v1**, **22 contexts**. Normal recommendation, Reviewer and
  account capability/profile requests returned HTTP 200. Anonymous recommendation
  capability access returned HTTP 401. Read-only live checks did not generate an
  outfit or load NLP models.
- The real account's live wardrobe was not used for a new recommendation. Actual
  generated-outfit verification used the disposable registered controls above.
- Only the private semantic activation key changed. Database SHA256 is unchanged
  from the pre-expansion baseline; no historical rows, protected raw observations,
  model assets or Student 1 implementations were changed.

Preserved annotated checkpoint commit identities:

| Tag | Commit |
|---|---|
| `smart-wardrobe-pre-active-minilm-v1` | `88bef0fefc7d09294e82060de46bb5d97b9b38fe` |
| `smart-wardrobe-active-minilm-v1.5.0-pre-correction` | `aa6400001e0c653283d0356f0d3a946499b9172e` |
| `smart-wardrobe-v1.5.1-pre-occasion-expansion` | `eb51ee4b0a47667ec96d8c52b055019a63c6fd85` |
