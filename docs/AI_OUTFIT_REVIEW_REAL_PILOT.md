# E4 real development pilot (offline only)

`backend/scripts/outfit_review_real_pilot.py` stores four real-development examples
and two declared independent reviewers in a new private folder outside the checkout.
It has no routes, database, model worker, wardrobe registration or scoring changes.
The original E2 materials and E3 simulation entry points are unchanged.

## Supply real examples

Use the prepared pilot's `REAL_OUTFIT_INTAKE.txt` for REAL-DEV-01 through 04. Supply:
a real photo or independently verified information file; permission/consent; wearer
pseudonym; exact full actual goal; actual occasion/known requirements; local garment
IDs and human-confirmed category/role/colours/pattern/style; uncertainties; and any
explicitly worn layer order. Do not infer attributes from names or visual texture.
The wearer must confirm any manual criterion/direction/scope annotation. A colour
coordination goal and style-continuity/intentional-contrast goal are separate.
Preserve unknown requirements, rather than inventing a dress code.

The operator may transcribe actual supplied statements into the blank JSON files
in `templates`. Do not fill answers or confirmations on a person's behalf without
their actual source statement. `actual_goal_text` is the entire original goal;
every criterion annotation retains that exact text. The corresponding quote must
occur in the supplied UTF-8 `wearer_statement_file`.

`source.kind` is `real_photo` or `independently_verified_information`. The latter
needs an actual separate verifier/reference. `source.file` and permission references
must identify actual supplied evidence. No reviewer/source is pre-enrolled. Copy
`templates/garment.json` per actual item. Fact states are `observed` (human-declared),
`uncertain` (possible values) or `unknown` (empty values). These are NOT production
B0/model attestations. Current category/role/colour/style vocabularies apply; retain
unsupported attributes as Unknown rather than silently adding aliases.

## Commands (from backend, PowerShell)

Use `$pilotPath` for the private folder; never point it at E2 or application storage.
The prepared folder is already initialized. For a future new pilot only:

```powershell
$pilotPath = 'C:\path\to\new-private-pilot'
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath init --e2-form 'C:\path\to\original\REVIEWER_FORM_v0.1.0.txt'
```

After real people have supplied declarations and completed example files:

```powershell
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath reviewer 'C:\path\reviewer1.json'
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath reviewer 'C:\path\reviewer2.json'
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath example 'C:\path\REAL-DEV-01.json'
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath form REAL-DEV-01 --reviewer R1 --phase A --save 'C:\path\R1-case01-A.json'
```

Give each person only neutral case information, the copied original E2 form and
their own blank submission. They independently complete Part A before outputs.
E4 additionally records contextual support/tension/unresolved as a reviewer opinion,
not an independent policy result. They may return the filled plain E2 form plus
this context answer; the operator can transcribe it, retaining its source file.

Part A JSON requires `independently_completed=true`, actual authorship statement,
`seen_system_outputs=false` and the answers from the person. Judgment values are
`supports`, `possible_tension`, `unresolved`, `not_requested`; preference is separate
(`like`, `mixed`, `dislike`, `no_opinion`). Change is `no_change_needed`,
`possible_change` or `insufficient_evidence`. Do not force agreement or a change.

```powershell
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath part-a 'C:\path\R1-case01-A.json'
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath part-a 'C:\path\R2-case01-A.json'
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath release REAL-DEV-01
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath form REAL-DEV-01 --reviewer R1 --phase B --save 'C:\path\R1-case01-B.json'
```

Only after both Part As are locked does release run the E3 pure criterion kernel
through an E4 real-declarations adapter. It does not relabel real goals as simulated
or authenticate them as production facts. The source and E3/form versions are pinned.
Share only that reviewer's `reviewer_packets/REAL-DEV-01--R1.txt`; keep operator
records/order mapping and the other person's answers private. X/Y order is random
for the first person and reversed for the second. This is operational blinding,
not a filesystem access-control system.

Part B records support, clarity, specificity, repetition, suggestion justification,
relative usefulness (`X`, `Y`, `tie`, `neither`, `unclear`) and source issues. It
binds exact output/example revisions; human responses are immutable. Submissions
ingested by the CLI retain raw source bytes; if transcribed from a plain form, set
`submission_source_file` to that actual form. Otherwise the input JSON is captured.

```powershell
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath part-b 'C:\path\R1-case01-B.json'
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath part-b 'C:\path\R2-case01-B.json'
.venv\Scripts\python.exe -B scripts\outfit_review_real_pilot.py --pilot $pilotPath status
```

Repeat for the other real examples. Missing examples/reviewers/submissions remain
pending. No release runs automatically. Do not edit an accepted record or hide
prior exposure; preserve errors and use a separately recorded revision/study.

## Interpretation limits

The factual baseline reuses D1 `_label` in an E4 D2-style projection. It is NOT the
historical D2 `concise_feedback` entry point, which accepts frozen fixtures only.
Any future comparison measures this labelled proxy, not a demonstrated improvement
over the exact D2 renderer. An exact real-input D2 adapter would be needed for that
stronger claim. Context remains unverified: known free-text requirements are retained
but not independently compiled. No replacement or scoring is introduced.

Categorical matches are not fashion accuracy. Disagreement and personal taste
remain separate from reported source errors, which need human adjudication.
Even a fully collected pilot never automatically sets `human_validation_passed`.
JSON declarations, distinct pseudonyms and hashes cannot prove real identity,
consent or independence. Actual people, truthful statements and operator checking
remain necessary. Known simulation metadata/assets are rejected, but undisclosed
fabrication cannot be solved by a file parser. All unit-test inputs are temporary
test doubles and earn no real pilot or human-validation credit.
