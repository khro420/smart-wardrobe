# Local Outfit Evaluation Pilot (E4A)

Development preview only. Existing `/outfit-review`, Feedback 1.2, Outfit Assistant,
Student 1 processing and production wardrobe storage are unchanged. No model,
automatic garment recognition, GPU worker, fashion score or new recommendation
policy runs here. The pilot is disabled by default.

## E14B interactive occasion review

Uses the same authenticated, localhost-only development pilot. No model runs.
Existing real Quick Preview and Formal E4 confirmations remain mandatory.
No wardrobe data or genuine E13 trial record is changed by the demonstration.

After the updated backend is loaded, sign in and open
`http://localhost:3000/outfit-review-pilot`:

1. Set **Review source → Synthetic occasion demonstration**.
2. The page must say **Synthetic development example — not a real wearer submission.**
3. Choose **A — Relaxed casual café meetup with friends**, then **Review this occasion**.
4. Choose **B — Company networking dinner** and review again. The garment list
   remains unchanged; the previous result clears on switching.
5. Expand **Compare existing E6 feedback** to compare the original explanation.

The stateless demo accepts only scenario A/B, never client-supplied replacements
for fixture facts. It requires the existing verified `CASE_MANIFEST.json` and
`E13_synthetic_human_outfit.png` in
`%USERPROFILE%\Downloads\E13_Synthetic_Human_Outfit_Test`. Missing/tampered assets
refuse; no download occurs. The exact demo image, including lossless re-encoding,
is rejected by the genuine-photo upload path. No demo intake/history is saved.

For your own real photo, choose **My real outfit** and follow normal intake.
In Quick mode, optionally select **Include occasion-aware styling feedback**:

- Confirm the appearance you want separately from the event name.
- With no known requirements, leave Known requirements blank and the code Unknown.
- For **Only an explicit dress code**, enter just the exact code (for example
  `Smart casual`) in Known requirements and choose the matching code.
- Select **Additional, unclear or conflicting requirements** for other wording;
  it remains unassessed. No free-text dress-code inference or hidden condition
  dropping is performed.
- Check the meaning-confirmation box, plus the unchanged real source/inventory/
  goal confirmations. Edits revoke confirmation. Select **Review occasion suitability**.

Results separate appearance guidance, a conditional option and relevant unknowns.
They never guarantee venue acceptance or a successful replacement. Formal mode
does not accept these optional annotations. E12 localization authority is not used.

### Loading the change without restarting the frontend

E14B does not restart services. A backend without reload needs an owner-initiated
restart before the new API is available; the page explains this and retains the
old Quick Preview. Stop only backend 8000 in its owning terminal when convenient,
then use the existing command, or from the main checkout's `backend` directory:

```powershell
$env:SMART_WARDROBE_ENVIRONMENT = 'development'
$env:SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED = 'true'
.\.venv\Scripts\python.exe -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Keep the existing private `.env`, semantic/vision profiles and frontend running.
Do not use the two-service launcher `-Stop` to restart only the backend.
Authenticated pilot capabilities should include
`occasion_feedback_version=interactive-occasion-pilot-e14b-0.1.0`.
The browser gate remains development-only; no normal Outfit Review feature is
activated by this addition. Synthetic output is not completion of genuine E13 or
independent fashion validation.

## E4A changed files

- `backend/app/main.py` (only imports/includes the separate router).
- `backend/app/api/outfit_review_pilot_routes.py`.
- `backend/app/development/outfit_review_pilot/__init__.py`.
- `backend/app/development/outfit_review_pilot/store.py`.
- `backend/app/development/outfit_review_pilot/E2_REVIEWER_FORM.txt` (exact original bytes).
- `backend/tests/test_outfit_review_local_pilot.py`.
- `frontend/app/outfit-review-pilot/page.tsx`.
- `frontend/components/OutfitReviewPilot.tsx`.
- `frontend/lib/outfit-review-pilot.ts`.
- `frontend/playwright.pilot.config.ts` (no webServer).
- `frontend/tests/outfit-review-pilot.spec.ts`.
- `docs/AI_OUTFIT_REVIEW_LOCAL_PILOT.md` (this guide).

## Enable and open

From the existing main checkout in PowerShell, **when the normal ports are free**:

```powershell
$env:SMART_WARDROBE_ENVIRONMENT = 'development'
$env:SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED = 'true'
powershell -ExecutionPolicy Bypass -File .\scripts\Start-Windows.ps1
```

This uses the existing main application on 3000/8000, not a separate environment.
If already running, set these variables in the owning backend terminal and restart
only that backend yourself when convenient. Do not launch a second backend over it.
The normal launcher loads existing configuration without overriding process values.
For persistent local opt-in, you may add the pilot variable to your private
`backend/.env`; never commit that file. No environment file was changed by E4A.

Sign in normally at `http://localhost:3000/auth`, then open:

**http://localhost:3000/outfit-review-pilot**

Next.js must run in development (`next dev`, as the existing launcher does).
Production builds return 404 for this page. Backend routes also require explicit
development, loopback peer/host/origin and a valid signed-in bearer token; the
development identity header is not accepted. The normal same-origin API proxy is
reused. No pilot link or checkbox is added to existing production flows.

## First quick preview

1. Choose a real JPEG/PNG and confirm permission to use it and share with your two
   chosen reviewers. Upload the reference. Nothing is added to My wardrobe.
2. Enter your **complete actual goal**, occasion and exact known requirements.
3. Explicitly annotate a whole-outfit colour coordination or saved-style goal only
   if you actually expressed it. Choose ambiguous/out of scope when appropriate.
   This manual annotation is not NLP. Other requirements remain recorded/unjudged.
4. Add one row per physical garment. Choose its type and manually confirmed colour,
   pattern and saved style. `Observed` means your confirmation, not AI verification.
   Use Unknown or uncertain alternatives where needed. Local g1/g2 IDs are created
   for you; production wardrobe IDs are unnecessary.
5. Add layer order only when actually known, and check each explicit confirmation.
6. Choose Quick, check the three source/inventory/goal confirmations and click
   **Show quick preview**. Input changes revoke inventory/goal confirmation.

The result separates a **D2-style factual projection** (not the original historical
D2 renderer) from E3 experimental interpretations and missing information. Source
IDs and research provenance remain inspectable. Palette coordination often abstains
because no approved harmony rule exists. Saved-style continuity/contrast is an
unvalidated hypothesis, never proof of attractiveness. Context/venue requirements
are not independently compiled by this intake; no verified conflict is invented.
No replacement or procedural suggestion is generated without an existing decision.

Quick Preview is unblinded and earns **zero human-validation credit**. Normalized
photo identity prevents moving an exposed quick image into formal intake, including
re-upload or reuse through another account in this local installation. Changed or
previously exposed photos elsewhere still require truthful operator declarations;
hashes cannot establish consent, identity or visual truth.

## Formal pilot

Use fresh, unexposed examples and choose Formal before requesting any output.

1. Register up to four real examples in REAL-DEV-01 through 04. Confirm no previous
   output exposure. Submitted example facts and goals are immutable.
2. Register two **actual consenting people**, using distinct person pseudonyms and
   real consent/source references. You may be one reviewer; a second alias does not
   make another person. If you participate, check **This reviewer is me, the wearer**;
   the recorded LOCAL_WEARER person reference preserves that relationship. The other
   reviewer must be a genuinely different person. Registration itself is not a review.
3. Select the example, load its original photo/intake and select the actual reviewer.
   Let that person complete Part A independently. The operator may transcribe their
   supplied answers into the blank form. No answer or authorship statement is
   prefilled. Retain their original response separately and reference it accurately.
4. Lock both independent Part As **before** anyone sees system outputs. Keep the
   other person's judgments private. The server refuses early release and Part B.
5. Explicitly release comparison. Each reviewer sees their own X/Y packet with
   counterbalanced ordering. Do not reveal the operator's other packet or mapping.
6. Select Part B, view that reviewer's packet and record their actual comparison
   answers separately. Part A cannot be rewritten after release.

The interface is operator-assisted, not separate authenticated reviewer accounts.
Protocol blinding requires honest procedure; it cannot prove independence or stop
an operator from revealing a packet. Original E2 form and E4 intake/order rules are
reused. Missing example/reviewer/Part A/Part B counts stay visible. Even complete
collection never automatically marks human validation passed. No real examples or
genuine judgments were fabricated during testing.

## Privacy, limits and recovery

Private records are stored at:

`%LOCALAPPDATA%\SmartWardrobe\local-outfit-evaluation-pilot-v1`

Each authenticated account gets a hashed subdirectory with photos, actual wearer
declarations, immutable requests and a **new** formal E4 pilot. A shared photo-hash
index separates preview/formal exposure across accounts. The prior E2/E3/E4
preparation and studies remain untouched. Files are outside Git, static public
media and the live database. Photos require bearer-authenticated retrieval and
are normalized to PNG using the existing bounded CPU decoder (EXIF metadata is not
republished). Raw upload identity and normalized image hashes are retained.

This is private application access, not encryption against the Windows account
owner or administrator. Do not put secrets in source references. Data persists
locally; no automatic deletion of study evidence is performed.

CPU/upload bounds: 10 MiB JPEG/PNG, minimum dimension 128 pixels, maximum 25 million
pixels, 24 garments/layers, 40 uploaded photos and 60 evaluation requests per
account. These are separate input quotas, not AI resource gates. No 8 GiB preload
check or GPU approval is required. Invalid facts, cyclic/unconfirmed layers,
changed media and immutable record conflicts refuse with input preserved.

To disable access, remove/unset the opt-in and restart only the owned backend at
your convenience. Do not remove old study folders to resolve a conflict. Export
records before any deliberate removal of this independently stored pilot.

## E5: goal-relevant Quick Preview explanations

Quick Preview now adds `quick-outfit-relationships-e5-0.1.0`, separately from the
unchanged E3 result. Its four readable sections cover colour, style, occasion and
possible improvements. **Evidence and limitations** retains the factual projection,
Unknowns, exact references, source/code hashes and the original E3 judgment.

Confirmed shared colours can be explained as a possible connection relative to an
explicit coordination goal. Differences are not faults; an optional explicit
colour-difference intention can support a provisional interpretation. Neither
equality nor difference establishes attractiveness, dominance, measured contrast
or harmony. Saved-style continuity or intentional mixing is explained relative to
your selected goal, without inferring fit, construction or materials.

Three optional Quick-only clarifications are available:

- Confirm that your stated colour goal intentionally includes different colours.
- Confirm informal physical activity, if that actually describes your occasion.
  This permits a limited common-use **appearance** interpretation only when the
  clothing roles and sporty labels are established. It is not an activity parser,
  sporting-equipment check or event-compliance decision.
- Explicitly keep footwear outside the review. Otherwise missing footwear can
  trigger a clarification when assessing an occasion. No shoes are invented and
  no claim that feet are off-frame is made.

These are manual declarations, not image-derived attributes. Other occasions stay
conditional/unverified. Any recorded requirements prevent a common-use statement
from being presented as a suitability verdict. Requirements are not compiled from
free text by this pilot. The retained D4/R01 independently computed conflict is a
frozen offline regression control, with exact source bindings; there is no HTTP
parameter for injecting a supposedly verified decision into a real preview.

New E5 results use a separate Quick-only cache namespace. Existing previews are
preserved, and the original formal E4 request hashes, output versions, reviewer
submissions and release rules are unchanged. E5 annotations are refused in Formal
mode. No new human-validation credit, scores, owned alternatives or universal
fashion rules are introduced. No criticism is forced when no change is justified.

After your next **manual** restart of the owned backend, refresh this page while
keeping the existing local pilot opt-in. The frontend checks the advertised E5
version before sending optional annotations. An older running backend continues
receiving its original request shape and displaying its original preview. No
services or environment settings were changed automatically for E5.

E5 changes are limited to `quick_feedback.py` (new) and `store.py` in the pilot
package; the pilot API, client component/helper and focused tests; the exposed
facts-only test fixture; and this guide. The old E2/E3/E4 and D1–D4 implementations
remain untouched. These explanations are experimental, not human-validated fashion
expertise. The next useful step is genuine wearer/reviewer feedback on usefulness,
not another model/prompt or automatic production activation.

## E6: contextual reliability and varied outfit controls

Current Quick Preview identity: `quick-outfit-relationships-e6-0.1.0`. E5 saved
results remain immutable in their original cache namespace and stay readable.
Formal E4 outputs, request hashes and blinding are unchanged.

The generic occasion response now asks only about actual dress/participant-role
requirements. It no longer suggests informal sports for a wedding, interview or
other unrelated occasion. Informal activity confirmation clears whenever occasion
text changes. E6 sends the exact approved text as `occasion_use_source`; the backend
refuses missing/stale bindings rather than carrying an old activity interpretation
to a new event. Any conditional activity statement concerns that explicitly
declared use, **not the whole event**. This is not a semantic classifier: the user
must still declare their actual intended use truthfully.

An explicit continuity goal with no shared confirmed style label, or an explicit
colour/style-difference goal unsupported by the labels, now receives a qualified
goal-tension explanation and a clarification step. It is not a finding that the
outfit looks bad. Deliberate mixing remains unpenalized, uncertain attributes and
unresolved goal modifiers remain unresolved, and independently established
requirement conflicts retain priority. No replacement or score is introduced.

The focused E6 bank contains eight exposed/synthetic/frozen development controls:
sporty, casual, smart-casual, intentional mixing, continuity tension, uncertain
attributes, the retained R01 conflict and an unknown-dress-code wedding. Tests
check source handling and relevant output, **not human fashion accuracy**.

To test a genuine additional outfit, use the same development page and upload your
consented photo, actual full goal, occasion/known requirements and manually
confirmed garments. Keep uncertain colours/styles Unknown. Confirm activity use
only when it accurately describes the part of the occasion being reviewed. You
do not need new accounts, a new database, GPU approval or manual JSON editing.
Every Quick Preview remains exposed development material, not a blind E4 example.

After your next manual owned-backend restart, refresh the existing page. The client
also remains compatible with the earlier E5 backend/result shape. No environment
settings or services were changed automatically. An old open page must be refreshed
before submitting an E6 activity confirmation.

This remains suitable for a clearly labelled local relationship preview. Colour
names and saved style labels cannot establish palette balance, colour area or
placement, pattern scale, actual fit, attractiveness or event compliance. Before
building more aesthetic rules, collect a few genuine photos with real goals and
at least one actual independent visual/usefulness judgment. Keep these separate
from simulated controls, owner approval and the original formal E4 study.

## Focused checks

### E16A: optional automatic garment entry (Quick Preview only)

The pilot now offers **Analyze outfit** after a genuine photo upload. This is
explicit, optional GPU inference; the feedback evaluator itself remains CPU-only.
It reuses `QwenObserverNormalized` with the existing model, projector, runtime,
32-layer vision configuration, 8 GiB preload RAM check, quiet-activity/job checks,
owned-worker cleanup and 2 GiB RAM / 512 MiB VRAM runtime floors. No model assets
or settings are changed. Both existing local opt-ins must already be enabled:
`SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED=true` and
`SMART_WARDROBE_OUTFIT_REVIEW_ENABLED=true`, in the existing development runtime.
This implementation does not edit environment files or restart services.

After a manual restart of the owned backend to load these route changes, refresh
`http://localhost:3000/outfit-review-pilot` and use **My real outfit**, **quick**:

1. Upload a photo you have permission to use. Check **This is my real example**.
2. Close games, leave processing/VTON idle, and give the fresh single-GPU-use
   acknowledgment. Click **Analyze outfit**. Resource admission can still refuse;
   manual entry remains available. No inference runs merely from uploading.
3. Check **AI found these clothes. Please check the details.** Correct categories,
   colours, patterns/styles; remove false items and add missing ones. Jersey and
   socks remain supported categories. Unknown styles are not guessed from category.
4. Review any proposed layers: each starts unchecked. Complex person/garment
   identity ambiguity is retained but not silently resolved; use checked manual
   entry when automatic prefilling cannot be done safely. No box drawing is required.
5. Enter your actual goal/occasion. Opt into the existing occasion view, confirm
   its explicit appearance/requirement choices, then confirm the full inventory and
   goal. The unchanged E14C/E15 presentation receives only these reviewed facts.

For the volleyball development photo, check whether the actual model proposed the
jersey and shorts; add or correct them yourself if needed. The known wearer facts
are a comparison reference, not text injected into the observation prompt. Socks
need separate review; do not add invisible shoes. CPU mocks are not recognition
accuracy evidence, and no real E16A inference has yet been established by them.

One immutable analysis attempt is allowed per uploaded photo. Repeated requests
with its same request ID recover its status/result; different IDs cannot rerun it.
If a network response is lost, **Check analysis status** reads that attempt without
starting inference. Newer manual edits are preserved on recovery. No automatic
retry occurs, including after resource refusal. Use manual entry after failure.
Selecting/replacing the photo clears its proposals and confirmations. Draft
replacement requires explicit consent if the user has already edited clothing;
that initial draft and original AI output remain separately recorded.

AI proposals have source-image, authenticated-owner, photo/request, model/run,
observation and normalization identities. The final manual confirmation records
per-field provenance and added/removed/corrected garment IDs separately; it is not
a claim that model accuracy or garment attributes were independently verified.
No proposal is registered in My Wardrobe. Analysis exposure disqualifies that
photo from blind Formal E4, including re-upload. Formal routes/outputs and
production Feedback 1.2 remain unchanged. An older running backend simply leaves
this action unavailable until its next controlled reload.

### E16B: partial proposals when only the clothing type is uncertain

The display-only `quick-photo-partial-proposals-e16b-0.1.0` view distinguishes
same-person type alternatives from physical garment/person ambiguity. For example,
an AI proposal of jersey with T-shirt as an alternative can populate an editable
entry without claiming the type is verified. The alternatives stay visible, and
the wearer must review the current type for each affected retained garment (or
keep Unknown). Changing the type revokes that review; removing an item removes
its type-review requirement. The backend independently checks this acknowledgment.

Wrong-person items, uncertain person selection, identical-region/physical-identity
questions, unresolved pairs and cross-role or malformed alternatives still refuse
automatic prefilling. Unknown colours, patterns and styles remain Unknown; they
are not a reason to hide otherwise safely reviewable records. No colour/style
value is inferred from the category, wearer comparison reference or occasion.

The original E16A receipt, `usable` decision, raw model response, normalization
and observation digest are unchanged. The optional `proposal_view` is derived
when the saved source is read; the confirmation names its version and records
explicit category resolutions separately. Historical confirmations retain their
original meaning and request hash when this view is not selected.

For an already-open completed attempt, after a controlled manual backend reload,
use **Refresh saved proposals (no inference)**. Refreshing keeps manual edits.
Use **Use saved AI proposals as draft (no inference)** only if you want to import
the updated view; replacing an edited draft requires explicit acknowledgment.
Neither button starts a worker. Do not click Analyze again to test this correction.
The existing pilot form is browser memory, so a full page reload does not itself
restore the photo selection; saved private evidence remains intact.

The retained volleyball response contained Unknown colour/pattern facts and no
raw style fields. Style is supported but optional in the unchanged model schema;
the typed default is Unknown. There was no attribute-label normalization change.
These observations identify the missing coverage, not Qwen's internal reason for
abstaining. No inference or prompt change is needed to test this partial view.

Backend (disposable storage; no running app):

```powershell
cd backend
.\.venv\Scripts\python.exe -B -m pytest tests/test_outfit_review_local_pilot.py tests/test_outfit_review_real_pilot.py -q -p no:cacheprovider
```

Frontend (all HTTP intercepted, **no** application servers started):

```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit --incremental false
.\node_modules\.bin\playwright.cmd test --config playwright.pilot.config.ts
```


## E17B integrated clothes extraction

The existing Quick Preview now offers an explicit **Extract clothes** action
using Student 1 through an owned, guarded CPU worker. The form imports only
user-selected garments; mask overlays and colour swatches remain proposals.
See [Student 1 integration, safeguards and manual steps](AI_OUTFIT_REVIEW_STUDENT1_INTEGRATION.md).
The normal `/outfit-review` page offers a development-only entry to this same workflow, preserving its existing AI review view. Formal E4 remains unchanged.
No model inference or service restart was performed during implementation.
