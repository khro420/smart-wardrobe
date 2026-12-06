# Smart Wardrobe: Final Technical Architecture and Implementation

**Inspection date:** 3 December 2026 (Asia/Kuala_Lumpur)  
**Source baseline:** `056ad7c7f5aaf4794e555a883a7215a0f4d222a3`, branch `main`  
**Purpose:** FYP presentation, examiner questions, technical handover, and revision of the implementation and discussion chapters.

## 1. Scope and evidential status

This report describes the implementation selected by the local configuration at the baseline above. Source code was inspected directly. The checkout was clean at the start. The only intended output of this task is this document.

No models, extraction jobs, browser recording, new test suites, database writes, service restarts or activation changes were performed for this report. Recorded test results below are **retained execution evidence**, not tests newly executed against this document's baseline. Static policy inspection is not model inference.

Three distinctions are essential:

1. A garment prediction, an owner-confirmed description and a physically verified property are different evidence types.
2. A supported combination or a high score is not an independently validated judgment of attractiveness, physical fit or event compliance.
3. A configured feature, an installed model and a demonstrated successful model execution are different implementation states.

Both local services were listening during inspection: FastAPI on port 8000 and Next.js on port 3000. The safe configuration values listed in Section 14 were read from the existing local environment. This inspection did not renew authentication or perform a new authenticated capability transaction. Earlier authenticated checks and actual extraction evidence are identified separately in Section 15.

## 2. Architecture and responsibility boundaries

### 2.1 Architectural pattern

Smart Wardrobe is a **modular monolith with a separate web frontend**, not a collection of independently deployed AI microservices.

- **Presentation:** Next.js App Router, React and TypeScript.
- **HTTP application boundary:** FastAPI routers, Pydantic validation and authenticated dependencies.
- **Application services:** wardrobe processing, recommendation, completed history, outfit assessment and visualisation.
- **Domain contracts:** immutable garment snapshots, typed conditions, candidate structures, exact score evidence and visualisation plans.
- **Infrastructure:** local SQLite, private filesystem media, model adapters, Windows monitoring, owned subprocesses and environment loading.
- **Composition root:** `backend/app/main.py` and `backend/app/infrastructure/workflow_runtime.py` bind concrete adapters to application ports.

The path `postgresql_repository.py` is misleading if read without its implementation: the active local implementation imports **sqlite3** and creates SQLite tables. PostgreSQL/pgvector deployment SQL exists under `backend/migrations` but is not the currently selected local database backend.

~~~mermaid
flowchart TB
  U[Authenticated user and selected wearer]
  UI[Next.js AURA interface]
  API[FastAPI authenticated API]
  W[Digital Wardrobe and confirmed evidence]
  A[Outfit Assistant]
  R[AI Outfit Review]
  H[Homepage and completed history]
  V[Visualisation]
  NLP[Shared spaCy and MiniLM resources]
  CV[Student 1 model adapters]
  DB[(SQLite)]
  FS[Protected media and private temporary storage]
  G[Locks, leases, resource guards and owned workers]

  U --> UI --> API
  API --> W
  API --> A
  API --> R
  API --> H
  API --> V
  W --> CV
  R --> CV
  A --> NLP
  R --> NLP
  A --> W
  H --> W
  V --> CV
  W --> DB
  A --> DB
  H --> DB
  V --> DB
  R --> FS
  W --> FS
  V --> FS
  CV --> G
  NLP --> G
~~~

### 2.2 Student responsibilities

| Responsibility | Implementation boundary |
|---|---|
| Student 1 recognition technology | Existing YOLO segmentation, masks/crops, colour extraction, SigLIP visual features, Fashionpedia attribute heads, and existing visualisation models. Their trained weights and recognition algorithms are reused. |
| Student 2 interpretation | Source-bound natural-language understanding, typed garment conditions, occasion/role interpretation, semantic admission, ambiguity/refusal handling and request binding. |
| Student 2 recommendation | Confirmed wardrobe retrieval, structural enumeration, mandatory filtering, appearance relevance, compatibility policy, preference contribution, exact weighted ranking, alternatives and explanations. |
| Student 2 review | Recognition-to-review integration, editable proposals, evidence qualification, request objectives, qualitative assessment, controlled suggestions and temporary privacy lifecycle. |
| Student 2 system integration | Authentication-aware UI/API integration, wearer scoping, preferences/ratings, Home, Recommendation History, persistence contracts, operational guards and failure presentation. |
| Shared product workflow | Upload, review/correct, confirm, recommend/review, save and visualise. Integration code does not constitute a new recognition model. |

This is a responsibility map of the implemented system, not proof of sole authorship of every line. Student 1's model internals should not be presented as Student 2's algorithmic contribution.

### 2.3 Account and wearer separation

An account owns media, garments, recommendations and sessions. A selected **wardrobe profile/wearer** additionally scopes garments, preferences, eligibility, recommendation history and exact-outfit feedback.

The wearer is not accepted merely because the client submits an ID. Owner checks validate the selected active profile. An omitted wearer can be resolved when there is one unambiguous active choice; multiple active choices require an explicit selection. Archived profiles retain their historical association.

The male/female eligibility policy is a selected application convention, not an inference about a person's identity. Different wearer profiles have separate preferences and feedback. A garment eligible for one selected wearer is not silently borrowed for another.

### 2.4 Stack and important versions

| Layer | Source-pinned technology |
|---|---|
| Web | Next.js 16.4.6; React/React DOM 19.2.4; TypeScript; Tailwind CSS 4; Lucide icons |
| API | Python 3.12 environment; FastAPI 0.162.7; Pydantic; Uvicorn |
| Language | spaCy 3.8.18; en_core_web_sm 3.8.0; Transformers 4.53.2; local MiniLM NLI cross-encoder |
| Recognition | Ultralytics 8.4.212; PyTorch 2.11.0+cu128; OpenCV 5.0.0.93; Pillow; NumPy |
| Optional generation | Diffusers 0.35.1; existing TryOffDiff and CatVTON adapters |
| Persistence | SQLite and filesystem media; JSON evidence and immutable signed receipts |
| Verification | pytest, Starlette/FastAPI TestClient, Playwright, TypeScript checking, Next.js production build |
| Operations | PowerShell Windows setup/start scripts, psutil, Windows OwnedJob and GPU telemetry |

Exact Python resolutions are recorded in `backend/requirements-finalized-windows.lock.txt` and the CPU lock. Exact frontend transitive resolutions are in `frontend/package-lock.json`. Runtime availability depends on installing the associated assets; package presence alone does not establish model functionality.

## 3. Persistence, API and frontend integration

### 3.1 Storage design

The local setting `SMART_WARDROBE_DATA_DIR=../storage` is resolved from the backend working directory by the normal startup script. The default database is `storage/smart_wardrobe.db` and normal media is under `storage/media`. Starting from an arbitrary directory can resolve a relative setting incorrectly; the owned launcher explicitly starts Uvicorn in `backend`.

| Main entity/table group | Purpose |
|---|---|
| `users` | Account identity, password hash and account status |
| `wardrobe_profiles`, `wardrobe_profile_details_v1` | Wearer ownership, archive state and selected wearer details |
| `media_assets` | Owner, storage key, content type, size and availability |
| `processing_jobs`, `processing_items` | Upload processing state, detections, raw attributes and review status |
| `garments` | Registered garment category, colour, pattern, attributes, preferred image and status |
| `outfits`, `outfit_items` | User-saved outfits and ordered garment roles |
| `user_preferences` | Wearer-scoped preference groups; separately typed signed rating storage |
| `nlp_chats` | Original request, interpreted entities and completed interaction state |
| `recommendations`, `recommendation_items` | Selected combination, scores, origin and ordered item references |
| Recommendation metadata/snapshots/proofs/submissions | Exact historical inputs, policy identities, idempotency and independent receipt verification |
| `person_images`, `visualisations`, `visualisation_items` | Person photo, generation job, selected source garments, output and runtime metadata |
| `group_visualisations` | Existing multi-person detection, assignment and compositing workflow |
| Session revocation and retention support | Logout invalidation, signed recent-exposure records and retained lineage boundaries |

These are the actual plural SQLite names. The singular names in the older PostgreSQL deployment schema should not be substituted when describing the local database.

SQLite real-valued score columns support ordinary persistence, while the signed score envelope retains exact rational numerators/denominators and versions. A historical reconstruction does not depend solely on rounded display scores.

Review photos and assessment working data use a separate owner-scoped private temporary store outside the repository. They are not automatically registered as wardrobe garments.

### 3.2 Principal HTTP boundaries

All paths below use the `/api/v1` prefix unless stated otherwise.

| API | Responsibility |
|---|---|
| `/account/register`, `/account/login`, `/account/logout` | Normal authentication and revocation |
| `/account/profile`, `/account/wardrobe-profiles` | Account and wearer selection |
| `/account/clothing-preferences` | Read and atomically save preference groups |
| Garment-processing routes | Upload, processing status and candidate review |
| Wardrobe routes | Garment/outfit retrieval, corrections, confirmation and saving |
| `/recommendations/capabilities` | Advertise selected consumer implementation and dependencies without model loading |
| `POST /recommendations` | Assistant recommendation; owner/wearer and submission binding |
| `POST /recommendations/homepage` | Independent random structural recommendation |
| Recommendation feedback/action routes | Exact saved rating, alternative and save-as-outfit |
| `GET /chats`, `GET /chats/{chat_id}` | Completed read-only Recommendation History |
| `/outfit-reviews/clothes/capabilities` | Current review versions, recognition source, privacy and admission profile |
| `GET /outfit-reviews/clothes/readiness` | Read-only admission information; no photo/attempt required |
| `POST /outfit-reviews/clothes/photos` | Consented temporary review upload |
| Photo `/extract` and `/extraction` routes | Single extraction request and automatic status recovery |
| Photo `/evaluate` | Assess user-confirmed temporary outfit facts |
| Visualisation/media routes | Owner-protected source/output access, generation status and saved results |

The authoritative complete endpoint inventory is in the router files and FastAPI OpenAPI schema; this table groups the report-relevant workflows rather than inventing new endpoints.

### 3.3 Frontend contract

The browser normally calls the Next.js same-origin `/api/v1` proxy. The proxy forwards to the configured backend. The client attaches the bearer token and selected wardrobe profile. The token is held in browser **sessionStorage**, not embedded in a garment URL or report.

A shared layout checks authentication: unauthenticated entry leads to Login; authenticated entry shows Home. Expired/revoked sessions clear the corresponding client session. Data from an earlier account/wearer request is not displayed as a later account's result.

The AURA Assistant is outfit-first: prominent garment images, concise explanation, Save, Visualise, Suggest another and Edit request. Detailed interpretation and scores are expandable. Like/Dislike has neutral, saving, saved and error states. Recommendation History uses the same visual conventions. Review shows Verdict, Why, What could be better and Things to know, without numeric fashion scoring.

## 4. Recognition and Digital Wardrobe

### 4.1 Model inventory and current availability

| Component | Identity and responsibility | Current interpretation |
|---|---|---|
| Garment segmentation | `backend/models/cv/best.pt`; SHA-256 `2d162cc52e69e526e715a883ab67dcabba7470a29cc6d9af51558eeaf8de49c0` | Existing Ultralytics segmentation checkpoint, not Qwen |
| Colour extraction | `ColorAnalyzer`, masked OpenCV K-means | Deterministic image analysis; no language-model colour generation |
| Visual encoder | `google/siglip-base-patch16-512`, revision `753a949581523b60257d93e18391e8c27f72eb22` | 768-dimensional visual representation; configured CUDA |
| Attribute head | `backend/runs/fashionpedia_attribute_heads/step2000.pt` | LayerNorm + linear heads over raw SigLIP features, with stored vocabulary |
| Language parser | `en_core_web_sm` 3.8.0 | POS, lemma, dependency and sentence information |
| Language semantics | `cross-encoder/nli-MiniLM2-L6-H768`, revision `b95119ce93d3e065de6214e38cd4a97b0f2f2c6d` | CPU-only source-bound occasion NLI; not an outfit generator |
| Try-off reconstruction | `rizavelioglu/tryoffdiff`, revision `89228bb8768c3bb5d27826dad72d384df8b5fc18`, `tryoffdiffv2_multi.pth` | Optional generated product representation; observed crop remains the default |
| Group person segmentation | `backend/models/cv/yolov8s-seg.pt`; existing COCO person-mask adapter | Used only by the existing group try-on preparation; not garment classification |
| Try-on | CatVTON mix revision `2969fcf85fe62f2036605716f0b56f0b81d01d79` | Optional diffusion visualisation using DensePose/SCHP masks and pinned base/VAE |
| Qwen experiments | Earlier research assets/readers | Not the active Assistant or Review recognition source |

**Availability limitation on this PC:** metadata inspection of `backend/models/finalized.manifest.json` found 36 listed asset files, with **18 missing**. Missing assets are the TryOffDiff VAE/checkpoint and CatVTON base, VAE, attention, DensePose and SCHP resources. The environment enables these features, but enabling a flag does not supply the files. Core segmentation/SigLIP/Fashionpedia/NLP evidence must not be extended into a claim that full diffusion try-on currently runs on this installation.

This was a file-presence inspection, not a new full hash verification or model load. Existing full-integrity loading checks remain authoritative.

### 4.2 Upload-to-registration sequence

~~~mermaid
flowchart LR
  A[Upload and validate image] --> B[Owner-scoped processing job]
  B --> C[YOLO segmentation]
  C --> D[Refined original-space masks]
  D --> E[Transparent tight crops]
  E --> F[Masked colour analysis]
  E --> G[SigLIP and optional attribute heads]
  E --> H[Optional try-off or mirrored alternative]
  F --> I[Editable garment candidates]
  G --> I
  H --> I
  I --> J[Owner review and explicit confirmation]
  J --> K[Registered garment and qualified evidence]
~~~

Actual execution details:

1. Validate size, supported image decoding, dimensions and ownership; normal configured image cap is 10 MiB and minimum dimension is 128 pixels.
2. Create a queued processing job. Claim it atomically so duplicate workers cannot process the same queued job.
3. Invoke the existing segmentation adapter. `YOLOModel` requires a segmentation checkpoint and calls the model with `retina_masks=True` and confidence 0.25.
4. Refine each mask in original image coordinates; reject empty/invalid detections and unsupported class identities.
5. Preserve an original-space mask and a tightly cropped transparent RGBA garment. A separate 512-square canonical image/mask supports analysis. Canonical padding is not a new physical garment property.
6. Compute masked colours and the detector's structural category/layering index.
7. In the ordinary wardrobe orchestrator, offer optional standardisation, then obtain SigLIP attributes from the observed crop. Optional model failure preserves the useful crop.
8. Validate the finite 768-D embedding and bind suggestions to the processing candidate.
9. Present editable candidates. User corrections, removal and final confirmation control registration.
10. Persist garment, media references, evidence provenance and wearer scope transactionally.

The temporary Reviewer runner reuses recognition capabilities but captures them into a separate review result; it does not call the wardrobe writer or automatically create registered garments.

### 4.3 Colour extraction

`ColorAnalyzer` uses at most 4,096 evenly selected masked pixels. It runs OpenCV K-means with up to five clusters, a fixed RNG seed of 42, ten attempts, and a 20-iteration/0.2 termination criterion. Cluster proportions produce an ordered RGB/hex palette; the largest cluster is primary. Palette noise at or below 5% is omitted from the extractor's cleaned palette. A primary cluster over 60% sets its dominance observation.

Lab analysis computes mean `a+b` after removing OpenCV's 128 offset; above 10 is warm, below -10 cool, otherwise neutral. These are image measurements, not physical fabric or aesthetic judgments.

An empty sample can produce a fallback value in raw extraction. The evidence policies prevent a fallback or unreviewed prediction from being treated as owner-certified black.

Owner-confirmed colour family is separate from the exact hex/palette. A user can explicitly choose black, grey or another supported family without altering extracted RGB. The confirmation binds owner, garment/candidate, media, category, palette and revision. Changed source data can make it stale. Existing garments are not automatically relabelled.

### 4.4 Attributes and confirmation

SigLIP produces a finite L2-normalised 768-D vector. The Fashionpedia heads use the raw feature vector and softmax/argmax per attribute vocabulary to return a value and confidence. The system can expose pattern, neckline, sleeve length and silhouette suggestions where supplied by the checkpoint. It does **not** obtain reliable material, comfort or style facts merely by having an embedding.

Raw model predictions are retained separately from confirmed descriptions. Neckline and sleeve predictions on shorts/trousers/skirts are inapplicable to the review presentation and are filtered there; Student 1's raw results are not rewritten into a different prediction.

Normal saving can establish explicit single- or multi-label style evidence, including casual + sporty. It must represent an actual user review action, not the silent acceptance of every AI suggestion. Unknown and withdrawal remain representable.

Digital Wardrobe uses a modal correction workflow with staged changes and revision checks. Colour family, style and supported description actions can be saved atomically. Legacy suitability restrictions and optional observations remain available where meaningful. A malformed/stale confirmation is not repaired by simply relabelling it confirmed.

### 4.5 Eligible wardrobe evidence

Recommendation input is not every database row. It is an owner- and wearer-scoped, available, structurally supported, confirmed garment snapshot with usable source media and policy-qualified attributes.

The system distinguishes:

- garment existence/category confirmation;
- qualified attributes needed by a particular request;
- Unknown, stale, malformed, conflicting or inapplicable attributes.

A confirmed garment with unknown material may be eligible for a general outfit but cannot satisfy “must be cotton.” Missing evidence for one attribute does not automatically erase all confirmed facts.

## 5. Outfit Assistant language interpretation

### 5.1 Actual selected pipeline

The active consumer selector is `shopping_purpose_v1`. The internal grammar selected by the current registered path is `hybrid-semantic-intent-1.8.1`, extending the earlier 1.8.0 consumer upgrade. Profile, grammar, proposal and selection versions are distinct identifiers; they should not be reported as model versions. Registered selection is `registered-wardrobe-quality-1.6.2`.

Execution order:

1. Validate request shape, selected wearer, submission key and supported API profile.
2. Normalise conversational text with an original-to-normalised source map.
3. Obtain spaCy syntax under the CPU memory guard.
4. Identify request framing, garment phrases, supported values, operators, scope, optional wishes, event evidence and roles.
5. Compile mandatory conditions into typed groups. Preserve source spans and same-garment conjunctions.
6. Resolve a known context deterministically when grounded evidence already establishes it.
7. For an eligible unconsumed activity/purpose, invoke MiniLM occasion NLI; do not send arbitrary unsupported clothing logic to NLI for invention.
8. Validate semantic evidence, actor/negation scope, hashes and selected context. Reject unresolved collisions.
9. Reconstruct a structured request and separate optional preference. Interpret activity subtype only from explicit lexical source evidence.
10. Capture confirmed registered wardrobe and preference evidence, then perform filtering/ranking.

Code under `app/development/mixed_wardrobe` includes reused engine/language utilities called by the registered consumer. Its folder name does **not** mean the live consumer is recommending synthetic garments. The active registered catalogue has genuine owner-confirmed sources; synthetic/mixed gateways are separately gated.

### 5.2 Division of responsibilities

| Mechanism | Actual responsibility | Does not establish |
|---|---|---|
| Normalisation/lexical rules | Supported vocabulary, contractions, bounded conversational frames, named values and source spans | Arbitrary world knowledge |
| spaCy | POS, lemmas, dependencies, actor/role/attachment, sentence/clause boundaries | Clothing truth or event compliance |
| Typed compiler | Conditions, AND/OR, negation, quantifier and garment scope | Missing attribute values |
| MiniLM | Occasion meaning from approved source projections and fixed hypotheses | Garment attributes, role invention, new dress codes or generated prose |
| Shared context policy | Disclosed appearance conventions and restrictions | Independent fashion accuracy |
| Feature interpreter | Assistant selection intent versus Reviewer assessment objectives | Unlimited conversational intelligence |

The architecture is a bounded hybrid, not a generative chatbot, embedding-nearest-neighbour outfit recommender or end-to-end LLM fashion judge.

### 5.3 MiniLM scoring and exact acceptance

The local model is a three-label NLI cross-encoder. The selected pipeline reads its label mapping rather than assuming a fixed logit index. For each of 22 hypotheses it obtains entailment `e`, neutral `n` and contradiction `c` logits.

Define:

~~~text
support(context) = min(e - n, e - c)
best = context with largest support
separation = support(best) - support(second-best)
~~~

All three conditions must pass:

| Check | Exact minimum |
|---|---:|
| Entailment minus neutral | 0.8596328496932983 |
| Entailment minus contradiction | 2.1221579909324646 |
| Separation from second context | 1.6028280407190323 |

These are logit margins, **not probabilities or percentages**. Thresholds are pinned in `semantic_occasions_policy.json` and retain their calibrated values. Current tokenisation uses no silent truncation; an encoded sequence over 256 tokens is refused.

The full activity projection has priority when accepted. Removing companions must not manufacture a different activity. Conflicting accepted views, unsupported actors, negation, special-purpose ambiguity or insufficient separation cause clarification/refusal. Semantic evidence is source/model/compiler/policy-bound and signed; replay verifies the same decision rather than trusting a client-supplied context.

The actual 22 scene hypotheses and their policy targets are included in Section 6. Reviewer purpose fragments can use a second fixed topic-hypothesis set from the same JSON, for example “The topic is shopping.” It does not rewrite a fragment into a fabricated first-person activity.

### 5.4 Conditions, preferences and supported limits

Mandatory conditions use three-valued evidence: **Pass, Fail, Unknown**. Unknown is not converted into Pass by a negation. A prohibition of shorts must fail when the scoped confirmed garment is shorts; uncertain category evidence remains unresolved.

Groups retain role and quantifier. “A black long-sleeved top” requires the colour and sleeve evidence on the **same** scoped garment. It cannot borrow black from trousers and sleeves from another garment. Alternatives and exclusions are represented in the typed contract rather than flattened to an unscoped keyword list.

The shared execution contract includes category, named/exact colour channels, style, pattern, silhouette, neckline, sleeve length, material and other supported recorded attributes. Execution support does not imply every possible natural-language phrasing is accepted. Unknown/unmapped values and unsupported requests remain visible.

The registered normal path retains bounded optional-wish handling. It is not the experimental candidate's general multi-preference, negative-preference or arbitrary multi-turn architecture. A wish cannot override mandatory conditions.

**Illustrative semantic representation, not a new model result:**

~~~json
{
  "source_text": "Suggest an outfit for shopping; it must include black trousers.",
  "context": "everyday.shopping",
  "mandatory_meaning": {
    "role": "lower",
    "quantifier": "exists",
    "same_member": [
      {"attribute": "category", "operator": "in", "values": ["trousers"]},
      {"attribute": "primary_colour", "operator": "in", "values": ["black"]}
    ]
  },
  "optional": null
}
~~~

This is a readable semantic summary, not a literal POST payload. The actual wire format includes versioned source spans, hashes, interpretation metadata and IDs.

### 5.5 Clarification and conversation

The stable Assistant supports request editing and bounded alternatives. Alternatives preserve the frozen request and mandatory conditions. The normal registered submit path accepts initial requests and explicitly bound alternative actions; it does not expose unrestricted candidate conversation messages as stable capability.

A clear but unsupported meaning should be reported as an implementation limit rather than described as the user's ambiguity. Insufficient wardrobe evidence is separately distinguishable from an unknown language request and from unavailable models/resources.

Examples for a demonstration are shopping, sporty appearance, black trousers, a job interview, a presentation role, and a genuinely unsupported requirement. They are demonstration suggestions, not newly measured NLP accuracy.

## 6. Shared 22-context policy

The selected shared bundle is `context_22_v2` with fingerprint `c889d1117d0efc35fe35c388582d690154433405c15a2ac7b865628be0032738`.

The table's “accepted labels” are the underlying no-code appearance predicate. **For the active Assistant quality profile, this is not a universal hard ban:** qualified known unrelated styles can survive an implicit occasion target and receive lower relevance. Sports retains its recorded-sporty evidence requirement. Explicit prohibitions, mandatory garment/style conditions and actual supplied dress-code conditions remain separate constraints.

For the Reviewer, the same policy supplies a bounded comparison target/accepted styles; an existing outfit is assessed, not filtered out and replaced.

| Context | Primary target | Accepted labels in underlying predicate | Role / special condition | Optional activity term | Actual scene hypothesis |
|---|---|---|---|---|---|
| ceremony.wedding | smart casual | smart casual | Ordinary guest assumption disclosed; specialised roles unresolved | None | Someone is getting married or attending a wedding. |
| social.date | smart casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is going on a romantic date. |
| social.meal | smart casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is having dinner or eating a meal. |
| professional.job_interview | smart casual | smart casual | Unspecified / candidate / interviewer; no invented employer code | None | Someone is attending or conducting a job interview. |
| academic.presentation | smart casual | smart casual | Presenter / unspecified: smart casual; attendee: casual or smart casual | None | Someone is presenting or attending a presentation at university. |
| everyday.academic_attendance | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is going to uni, university classes or lectures. |
| everyday.shopping | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is going shopping or going to buy some things. |
| everyday.casual_outing | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is hanging out casually with friends. |
| academic.library_study | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is studying or revising in a library. |
| academic.group_study | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | People are studying together with classmates. |
| professional.office_day | smart casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is spending an ordinary day working at the office. |
| professional.workplace_meeting | smart casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is attending a business meeting with colleagues. |
| social.birthday_gathering | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is attending a birthday party. |
| social.house_gathering | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is visiting a friend's home. |
| leisure.cinema_outing | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is watching a film at a movie theater. |
| social.cafe_meetup | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | People are meeting at a cafe for coffee. |
| leisure.city_sightseeing | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is sightseeing and exploring the city. |
| travel.journey | casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is travelling on a bus, train or flight. |
| activity.sports_exercise | sporty | sporty | Qualified sporty appearance required; no performance guarantee | Volleyball, badminton, running: soft upper/lower defaults; suppress under explicit conditions | Someone is exercising. |
| leisure.outdoor_recreation | casual | casual, sporty | Unspecified ordinary participation; no inferred dress code | None | Someone is spending leisure time in a park. |
| social.festival_carnival | streetwear | casual, streetwear | Unspecified ordinary participation; no inferred dress code | None | Someone is attending a music festival. |
| social.general_party | smart casual | casual, smart casual | Unspecified ordinary participation; no inferred dress code | None | Someone is attending a party. |

### 6.1 Roles, explicit codes and policy qualifications

- **Wedding:** ordinary guest attendance can be assumed, but the assumption is disclosed and never recorded as a user-stated fact. Bride/groom/other specialised roles do not inherit guest compliance.
- **Job interview:** candidate and interviewer roles are supported. An unspecified role is permitted. The disclosed smart-casual default is a prototype appearance convention, not an employer's verified dress code.
- **University presentation:** presenter/unspecified uses smart casual; attendee can use casual or smart casual. Explicit casual/smart-casual codes have their own predicate. Unknown role is not invented.
- **Ordinary contexts:** casual/smart-casual saved labels are a provisional appearance proxy. Venue, material, shoes, safety and weather are not inferred.
- **Sports:** recorded sporty style supports recreational appearance only. It does not certify safety, mobility, protection, equipment or technical performance.
- **Explicit formal requests:** formal is a supported style/Reviewer dress-code objective, but an explicit contextual formal code still requires a supported policy binding. The system does not equate related classic/smart-casual labels with an exact mandatory formal condition.

Optional construction/condition observations are not a universal prerequisite for the current saved-style-based context catalogue. Existing explicit restrictions remain authoritative. Older profiles/readers preserve their own historical contracts.

### 6.2 Activity-specific soft preferences

Only source-stated volleyball, badminton and running/jogging activate the current recreational category defaults:

| Role | Soft matching condition |
|---|---|
| Upper | Confirmed short-sleeve-top category **or** a supported confirmed short sleeve value |
| Lower | Confirmed shorts |

General gym, weights/cardio or unspecified exercise does not acquire the strict shorts default. Multiple different named activities disable a specific default.

A mandatory category/sleeve condition suppresses the affected default. An explicit optional preference disables these category defaults. One-piece outfits are not penalised by a fabricated upper/lower requirement.

The category term adjusts relevance only; it does not exclude another eligible garment or prove physical performance.

## 7. Recommendation engine

### 7.1 Generation and mandatory filtering

1. Resolve owner/wearer and capture eligible registered snapshots.
2. Restore qualified description, subtype, style, colour and preference evidence.
3. Group supported categories into structural slots.
4. Enumerate a lazy Cartesian product of each approved structure.
5. Verify structural validity and candidate identity.
6. Evaluate legacy/context constraints and typed mandatory conditions.
7. Reject known failures. Keep Unknown counts distinct; do not score an Unknown mandatory condition as satisfied.
8. Score fully eligible candidates and retain coverage information.
9. Apply the active ranking and optional-wish selection policy.
10. Independently verify selection from the captured source scope before durable mirroring/presentation.

Approved structures are:

~~~text
upper + lower
upper + lower + outerwear
one_piece
one_piece + outerwear
~~~

There is one garment per structural role. Shoes/accessories are not additional generated slots in this policy.

The strict engine limits its captured scope to 100 garments and reports a capacity refusal beyond the supported bound. The proposed 200-garment expansion and NFR-02 performance acceptance are deferred.

For U upper, L lower, D one-piece and O outerwear garments, the pre-filter structural count is:

~~~text
N = U*L + U*L*O + D + D*O
  = (U*L + D)*(1 + O)
~~~

Generation is lazy, but complete ranking and independent verification can still examine a combinatorial number of outfits. The implementation is not a claim of sublinear exhaustive ranking.

### 7.2 Exact final formula

The active quality profile uses:

~~~text
T = (3/5)*R + (1/5)*C + (1/5)*P
  = 0.60 R + 0.20 C + 0.20 P
~~~

Scores use Python `Fraction`. A `RecommendationScore` checks that the weights sum to one and that the reported total exactly equals its components.

Mandatory satisfaction is an admission condition **before** this weighted formula. A high compatibility or preference score cannot compensate for prohibited shorts, an unmet required colour or an unverified mandatory material.

### 7.3 Request relevance R

For a resolved implicit occasion appearance target t:

~~~text
relation(label, t) = 1       if equal
                   = 3/4    if an approved adjacent style pair
                   = 0      otherwise

garment_alignment(g) = max relation(s, t), over qualified saved styles s of g
R_style = mean garment_alignment over base members, excluding outerwear
~~~

Approved adjacent style pairs are:

~~~text
casual <-> smart casual
classic <-> smart casual
classic <-> formal
minimal <-> classic
minimal <-> smart casual
casual <-> streetwear
casual <-> sporty
~~~

A multi-label casual + sporty garment can therefore have exact sporty alignment. An unknown/inconsistent style does not become a known zero; coverage remains Unknown.

For an applicable recreational category default:

~~~text
A = number of matching applicable role defaults / number of role defaults
R = (4/5)*R_style + (1/5)*A
~~~

Otherwise `R=R_style` in this contextual branch.

For non-context requests, the existing verified request scorer averages applicable supported request dimensions. Required category/colour/occasion/formality fields contribute their satisfied value after filtering; style uses the base-member match ratio. With no applicable request dimension, raw R is NotApplicable, whose ordinary numerical contribution is zero. A neutral general request can still select a valid outfit using compatibility/preferences; the system does not invent an occasion score.

An explicit style condition follows its typed scope. Exact mandatory smart casual/formal requires the qualified requested label; the adjacent 3/4 relevance convention cannot satisfy it.

### 7.4 Compatibility C

The active quality profile wraps `FashionFacts`, not merely the older two-factor Dice/achromatic comparator.

| Factor | Nominal weight | Actual bounded rule |
|---|---:|---|
| Colour | 7/20 = 35% | Same colour or either in neutral set: 1. Adjacent/opposite supported hue: 3/4. Other supported hue relation: 1/4. |
| Style | 1/4 = 25% | Same label: 1; approved adjacent pair: 3/4; other label pair: 1/4. Mean over cross-label pairs. |
| Pattern | 1/5 = 20% | Both plain: 3/4; one plain: 1; identical non-plain: 1/2; different non-plain: 1/4. |
| Layering | 3/20 = 15% | Recorded inner/outer sleeve ordering: outer at least as long: 1; outer shorter: 1/2. Applicable only when outerwear exists. |
| Silhouette | 1/20 = 5% | Recorded fitted + relaxed: 1; both fitted: 3/4; both relaxed: 1/2. Applicable upper/lower pair only. |

Neutral colour set: black, white, grey, navy, brown, beige, cream. Hue ring: red, orange, yellow, green, blue, purple. Unsupported hue labels cannot be inserted into this ring by guesswork.

The fitted group is tight, regular, straight, pencil; relaxed is loose, oversized, baggy, wide leg. These saved labels are not measurements of physical wearer fit.

For each factor, pair values are averaged over all structurally applicable comparisons. Missing comparisons remain in that factor's possible-count denominator:

~~~text
factor_k = sum(known pair values) / number of applicable pair comparisons
C = sum(w_k * factor_k for observed active factors)
    / sum(w_k for all structurally active factors)
~~~

- **NotApplicable:** no structural comparison; remove that factor's weight from the denominator.
- **Unknown:** a comparison exists but evidence is missing; retain weight and earn no invented contribution.
- **Partial:** some applicable comparisons known; report coverage and conservative contribution.
- **Standalone one-piece:** no pair; use the explicit neutral ranking reference `C=1/2`, not 0 and not “perfect compatibility.”

Ordinary contextual targets are scored in R rather than duplicated in C. A retained fallback branch can share an existing context alignment within the style factor when no separate R target exists. The active explanation records which channel applies.

These are project conventions, not universal colour-harmony laws or human-validated fashion scores.

### 7.5 Preference P and importance

Profile preference groups are colours, styles, garment categories and formality. Positive active importance weights are finite in [0,1]; absent weight defaults to 1, and zero-weight groups are inactive.

~~~text
P_stored = sum(importance_j * utility_j) / sum(positive importance_j)
~~~

- Colour preference: any qualified selected garment matching an accepted preferred colour can satisfy the colour group.
- Style preference: fraction of base garments matching the preferred style set; outerwear is excluded.
- Category preference: whether an accepted requested category/group occurs.
- Formality: uses the existing qualified policy evidence, not image-inferred business formality.

Unknown contributes no earned value while remaining explicitly Unknown/Partial. A style preference duplicating the exact contextual R target is masked to avoid double counting; the original positive-weight denominator is preserved.

An exact **complete-outfit** saved rating overrides the stored-preference contribution:

~~~text
P = 1          if this exact outfit has a saved Like
  = 0          if this exact outfit has a saved Dislike
  = P_stored   if supported active preferences exist and no exact rating
  = 1/2        if neither usable preference source applies
~~~

A Like is not inherited merely because an outfit shares one garment or its base with another. Adding/removing outerwear changes the complete identity.

### 7.6 Ranking, optional wishes and alternatives

Baseline order is descending T, R, C and P, then stable complete-outfit identity.

Among equal **maximum T** candidates, quality diversity chooses:

1. Lowest base-outfit exposure in recent history plus current lineage.
2. Lowest summed garment exposure.
3. Descending R, C and P.
4. Stable identity.

It does not select a lower-T outfit merely to look diverse.

A bounded optional wish has a separate safe trade-off envelope. A supported wish candidate must retain at least the baseline R, lose at most 0.02 T, at most 0.10 C and at most 0.10 P. It introduces no new fourth scoring weight. Equivalent optional-state ties can use diversity.

“Suggest another” excludes previously returned complete combinations while preserving mandatory conditions and captured sources. Maximum lineage is **10 results total**; ordinal 9 cannot start another. The active registered path does not offer this continuation when its bounded optional request policy disallows it.

The evidence assessment distinguishes exact target match, best available compromise, ranking trade-off, unresolved coverage and no required match. It does not present the best of unsuitable available choices as independently suitable.

### 7.7 Worked calculations

These are calculations derived from the source rules, **not recorded model tests or human fashion ratings**.

**Example A: known two-piece outfit with no outerwear**

- Target smart casual; both base garments have confirmed casual style: `R=3/4`.
- Black + white: colour 1.
- Casual + casual: style 1.
- Plain + plain: pattern 3/4.
- Regular + loose: silhouette 1.
- Layering structurally absent.

~~~text
active weight = .35 + .25 + .20 + .05 = .85
C = (.35*1 + .25*1 + .20*.75 + .05*1)/.85
  = 16/17 = .941176...

No preferences/rating: P = 1/2
T = .60*.75 + .20*(16/17) + .20*.5
  = 251/340 = .738235...
~~~

If silhouette is Unknown, its .05 weight remains active but earns zero:

~~~text
C = (.35 + .25 + .15)/.85 = 15/17 = .882353...
~~~

If this exact outfit is genuinely liked, P becomes 1 and T increases by .10. This is explicit feedback precedence, not evidence that style suitability improved.

**Example B: standalone dress**

With exact contextual style alignment and no preference/rating:

~~~text
R=1; C=1/2 (NoPairReference); P=1/2
T=.60+.10+.10=.80
~~~

The one-piece outfit is not penalised for lacking a second garment.

**Example C: activity term**

A sporty upper/lower outfit matches both volleyball defaults:

~~~text
R_style=1; A=2/2=1; R=.8*1+.2*1=1
~~~

If neither category default matches but the garments remain eligible sporty clothing:

~~~text
A=0; R=.8
~~~

This is a soft preference, not a statement that other categories are unsafe.

**Example D: preference importance**

For colour importance .8 with utility 1 and style importance .2 with utility .5:

~~~text
P_stored=(.8*1+.2*.5)/(.8+.2)=.9
~~~

A saved exact Dislike instead sets contribution P to 0; the preference details remain evidence, not deleted user settings.

## 8. Homepage recommendations

Home is a separate random structural recommendation flow. It does **not** run NLP, the Assistant scoring formula, profile preference ranking or occasion assessment.

On a fresh page visit/refresh, the frontend creates a new flow submission key. Single-flight coordination protects duplicate mounts; replay of the same key returns the same durable draw. Backend idempotency and non-repetition are different responsibilities.

The candidate stream uses confirmed wardrobe eligibility and the same four approved structures. Reservoir sampling scans the complete eligible stream:

~~~text
k = 0
for candidate in complete structural stream:
    if candidate == previous_outfit:
        remember as fallback
        continue
    k += 1
    replace sample with probability 1/k

return sampled alternative, or previous fallback if no alternative exists
~~~

The random source is `secrets.randbelow`. Uniformity is over eligible nonprevious candidates, not over styles, garment categories or human taste. The previous outfit is scoped by account and wearer.

Complexity is O(N) enumeration and O(1) retained sample space, apart from garment/group storage and generator state. It must complete the stream; interruption or cleanup failure invalidates a provisional sample.

A complete candidate's current snapshots are revalidated before transaction commit. If no alternative exists, repeating the only eligible outfit is intentional. This is structural validity, not a claim of compatibility scoring.

## 9. Preferences, feedback, completed history and saved outfits

### 9.1 User experience and persistence

The Profile page edits preference groups and importance sliders. One atomic save avoids partial multi-group updates. Selecting a different wearer changes the preference namespace.

Like/Dislike on an Assistant result:

1. Starts neutral unless an exact saved rating exists.
2. Shows saving and success/error status.
3. Persists a signed owner/wearer/complete-outfit entry.
4. Restores only a genuine exact identity match.
5. Applies to future P contribution without changing mandatory admission.

The current explicit feedback store is bounded to **20 entries per wearer**. Recent diversity uses **10 recommendations**. These are separate from the total visible history retention.

### 9.2 Recommendation History

- Normal page: two-column clickable cards, up to three garment previews, request text and date.
- **12 records per frontend page**, with cursor-based backend pagination.
- Backend query accepts limits 1–100; default API limit is 50. This is a page limit, not the account retention count.
- Search is owner/wearer scoped.
- Completed interactions open read-only. No generation or model inference is part of a history read.
- Historical versioned readers validate original proof/resource identities rather than forcing an old record through today's interpreter.
- Garment snapshots preserve what was selected then. Current save/try-on eligibility is checked separately and may be unavailable after a garment changes.

The active retention profile is `account_completed_100_v1`: **100 completed recommendation conversations per authenticated account**, FIFO by creation time/ID. Earlier requests for unlimited retention were superseded by this explicitly selected current implementation.

Pruning occurs within the completing write transaction. It preserves minimal idempotency tombstones, authenticated direct-parent lineage capsules where required, and the ten-outfit exposure window. It does not delete wardrobe garments, photos, saved outfits or profile preferences. Opening a record does not renew its age. Retention can defer a completing transaction when a visualisation would otherwise lose its active source.

### 9.3 Saved outfits versus history versus review

Saved outfits are explicit user assets for later reuse/visualisation. Recommendation History is an immutable completed interaction view. Temporary Outfit Review is immediate assessment and has **no normal user-facing review-history panel**. Historical review readers and research evidence remain internally available without recreating a consumer history feature.

## 10. AI Outfit Review

### 10.1 Current normal workflow

~~~mermaid
flowchart TD
  A[Consent and upload temporary photo] --> B{Automatic extraction or manual entry}
  B --> C[Disclosed Extract clothes action]
  C --> D[Read-only resource readiness]
  D -->|Allowed| E[One supervised Student 1 extraction]
  D -->|Refused| M[Clear failure and manual entry]
  E --> F[Automatic saved-status polling]
  F --> G[Editable garment proposals]
  B --> M
  M --> G
  G --> H[Correct garments, attributes and explicit layer order]
  H --> I[Final user confirmation]
  I --> J[Natural-language outfit question]
  J --> K[Reviewer request 1.4.0]
  K --> L[Typed evidence assessment and feedback 1.6.2]
  L --> N[Verdict, Why, What could be better, Things to know]
~~~

The final active frontend removes the entire Advanced settings section. Intended occasion, known requirements, colour goal, saved-style goal and requirements-knowledge controls are not separate normal inputs. The natural-language question is the sole assessment request input.

The backend retains its API contract and historical annotations. Current question-only submissions initialise unspecified/Unknown/not-requested defaults; stale Advanced draft values cannot silently alter the question. A default “none known” state is not proof that an external venue has no dress code.

### 10.2 Extraction and failure lifecycle

The Extract clothes button has no native browser confirmation dialog, no separate consent checkbox and no manual Check status button. The action visibly discloses the required games-closed/jobs-idle assertion and, for monitored desktop mode, monitoring permission. Backend boolean permission checks remain mandatory.

Readiness is metadata-only: no worker, model load, photo attempt consumption or resource reservation. Actual extraction repeats admission.

A passing check submits one extraction request. Pending guards, request IDs and saved one-attempt records prevent duplicate calls. Status GETs run serially while appropriate, approximately every 1.5 seconds, and stop at completion or terminal failure. Reload retrieves saved status; transient status retrieval does not trigger a second POST.

States include checking resources, extracting, completed/review needed, insufficient resources and failed. Distinct saved causes include memory/GPU admission, conflict, context inventory, monitoring, worker/timeout, source conflict and expiry. Unknown failures stay unknown.

A failed submitted extraction can consume the photo's one attempt even if it stops before inference. The user can continue with manual garment entry; another real extraction requires a fresh permitted photo workflow. Readiness failure alone does not consume the attempt.

### 10.3 Temporary privacy and source binding

The current normal store is `TemporaryStore`, a separate namespace from the older pilot. It has absolute **900-second photo expiry**; asking another question does not extend it. It caches at most **16** request results and rate-limits to **12 requests/minute**.

Cleanup considers only registered, hash-matching files within the owner-scoped store. Modified or unrelated files are not indiscriminately deleted. Expired sessions return 410 and preserve visible browser edits for manual recovery; they do not silently reconstruct a new photo or reset an attempt.

Photo/model/runtime/source hashes, owner identity and receipt bindings must match through extraction, status recovery, proposals and confirmation. Legacy Qwen records are not automatically rewritten as Student 1 records.

### 10.4 Request 1.4.0 and shared NLP

The Reviewer reuses spaCy, MiniLM resources, the source-bound occasion adapter and typed mandatory-attribute semantics. It has its **own assessment-intent interpreter**, `review_request_v14.py`, rather than calling the Assistant's generation route.

It recognises bounded whole-clause expressions for:

- occasion suitability and role;
- appearance: casual, sporty, smart casual, formal, classic, minimal, streetwear, vintage;
- colour coordination or intentional contrast;
- style continuity or intentional contrast;
- supported explicit dress codes;
- improvement requests and requirement-knowledge statements;
- mandatory garment conditions and specific garment references.

Independent comma clauses can be separated, while quotes, conditionals and OR scopes remain intact. Every objective retains field/start/end/text source identity and interpretation fingerprints.

A request can have multiple objectives. Unsupported codes, contradictory goals, unresolved references or exclusion-only appearance goals produce specific unresolved items instead of a fabricated positive verdict.

### 10.5 Typed assessment and verdict

The assessment compares user-confirmed inventory to typed request objectives. Evidence IDs are references, not proof by themselves.

| Dimension | Assessment behaviour |
|---|---|
| Occasion | Shared appearance convention, explicit role/code and available saved-style evidence; no invented venue rule |
| Desired appearance | Match/tension/Unknown against confirmed supported style labels |
| Colour coordination | Describe supported colour relationships; no universal attractiveness claim |
| Intentional colour contrast | Equal confirmed sets do not achieve the requested difference |
| Style continuity | Compare saved label relationships |
| Intentional style contrast | Same confirmed styles do not achieve requested contrast |
| Explicit dress code | Compare supported code objective, separate from a verified external requirement |
| Mandatory requirements | Preserve true/false/unresolved typed outcome and garment scope |
| Specific garment references | Bind to confirmed category/identity; generic Top is not promoted to Shirt |
| Layering | Explain explicitly recorded order only; upper/lower presence alone does not prove layering |

Feedback 1.6.1 introduced explicit per-objective outcomes and conditional options. Feedback **1.6.2** wraps that logic and adds:

- a positive headline only when relevant objectives align/record relationships, all hard requirements are true and no clarification remains;
- category-specific clarification for an unresolved Shirt requirement when only a generic confirmed Top exists;
- grouped conditional advice, avoiding repeated limitations;
- preservation of original optional sports-category advice through the pure evaluator, without another language interpretation.

Conflicts, unmet objectives and unresolved requirements retain priority over a generic compatibility observation. A successful shopping assessment cannot conceal unachieved intentional contrast.

**Illustrative black casual shirt + black casual trousers outcomes:**

- Requested colour difference: not achieved on confirmed same-colour evidence.
- Requested style difference: not achieved on confirmed shared casual labels.
- Shopping plus contrast: communicate the occasion outcome separately from contrast.
- Unknown colour: unresolved contrast, not a fabricated difference.
- Contradictory requested goals: clarification; no automatic objective deletion.

These illustrate deterministic logic; they are not new live model results collected for this report.

### 10.6 Suggestions and mandatory preservation

Suggestions use typed tension/requirement outcomes, not display-string matching.

The engine can offer hypothetical same-category options for a supported appearance, contrast or code mismatch. It needs confirmed category and relevant attribute evidence. It retains known colours in style-change suggestions and states that no suitable owned replacement has been established.

Important safeguards:

- no objective advice when mandatory truth is false/Unknown or request clarification remains;
- no changes to protected garment bindings;
- no change to an attribute governed by a mandatory predicate;
- preserve same-member conjunctions, OR and negation conservatively;
- no guarantee of attractiveness, venue compliance, comfort, material or physical fit;
- no forced suggestion when none is justified.

Thus a mandatory black-trousers condition is not discarded to suggest unspecified trousers. Conservative suppression may withhold a potentially useful suggestion rather than risk violating a complex requirement.

### 10.7 Recommendation versus assessment

| Assistant | Reviewer |
|---|---|
| Selects from registered wardrobe | Assesses a temporary existing outfit |
| Generates approved structural candidates | Uses confirmed inventory and recorded layers |
| Mandatory filter followed by R/C/P ranking | Three-valued requirements and qualitative objective dimensions |
| Exact 60/20/20 score | No numeric fashion score |
| Stored preferences/ratings can influence selection | Confirmed facts and stated review objectives govern commentary |
| Saves completed recommendation history | Normal UI is immediate feedback with temporary photo privacy |
| Alternatives select another verified combination | Suggestions are conditional options, not generated wardrobe items |

Neither is unrestricted model-generated fashion prose.

## 11. Virtual try-on and try-off

### 11.1 Existing implemented pipeline

The configured VTON adapter is CatVTON. Its runtime validates manifests, file sizes/hashes and vendor-source fingerprint before lazy CUDA loading. It pins:

- CatVTON source `7818397f25613beedb3d861a34769f607cfcf3b1`;
- CatVTON mix weights `2969fcf85fe62f2036605716f0b56f0b81d01d79`;
- base revision `8a4288a76071f7280aedbdb3253bdb9e9d5d84bb`;
- VAE revision `31f26fdeee1355a5c34592e401dd41e45d25a493`.

It uses local-only resources, SCHP human parsing, DensePose and CatVTON attention/base components. Normal model configuration is 768×1024, BF16, 50 steps, guidance 2.5, seed 42. CUDA is required by this runtime; there is no transparent CPU fallback.

Supported category mapping:

| Mask mode | Categories |
|---|---|
| Upper | Short/long-sleeve tops, vest, sling, short/long-sleeve outerwear |
| Lower | Shorts, trousers, skirt |
| Overall | Short/long-sleeve dress, vest dress, sling dress |

Workflow:

1. Choose an owned saved outfit or eligible recommendation and an owned person photo.
2. Capture immutable garment/media/configuration inputs; revalidate current source eligibility.
3. Decode/EXIF-orient person image; reject inadequate dimensions or over 25 million pixels; fit to output size.
4. Prepare garments with white alpha background and aspect-preserving padding.
5. Build ordered render steps. Where a base top and outerwear coexist, compose one transparent layered-upper reference to prevent a later jacket mask erasing the shirt.
6. Generate the corresponding mask on the current person result.
7. Run the local diffusion pipeline per render step with deterministic seed offset.
8. Validate output PNG, dimensions and nondegenerate/nonidentical generated content.
9. Persist protected output, model/configuration/source provenance, latency and peak CUDA allocation.
10. Present job progress and Try-on History.

The queue limit is 8. GPU inference is coordinated through the existing slot; this is not evidence that every VTON operation uses the Reviewer's 8 GiB/desktop admission contract. Do not transfer one subsystem's measured minimum to another.

Group try-on additionally records person detections/assignments and composites only within each allowed region. It is an existing integration path, not a new achievement verified in this documentation task.

### 11.2 Try-off and limitations

TryOffDiff v2 can create a generated product-like garment image from a source garment. It is optional. Unsupported categories, low segmentation confidence or runtime failure preserve the original segmentation crop. The observed crop remains selected by default; generated hidden details must not be treated as evidence.

A deterministic mirrored alternative for a low-confidence one-sided garment is also explicitly marked generated/requiring review.

On this PC, missing diffusion assets prevent claiming present full VTON/VTOFF readiness. The report establishes implementation and resource prerequisites, not a new successful demonstration. Virtual output does not establish exact size, physical fit, hidden construction, brand identity or real-world appearance.

## 12. Security, admission and cleanup

### 12.1 Authentication and data integrity

- Salted scrypt password hashing.
- HMAC-SHA256 signed bearer tokens with expiry; current tokens include a nonce.
- Logout revocation checked on protected routes; revocation unavailability fails closed.
- Owner and wearer checks at application/repository boundaries, not only hidden UI controls.
- Parameterised SQL for user-bound values and validated fixed table/field choices.
- Protected media lookup verifies owner and storage containment.
- Revision-bound atomic edits refuse stale updates rather than overwrite another change.
- Signed selection receipts bind source garments, interpretation, policies, wearer and parent lineage.
- Idempotent submission keys prevent duplicate recommendation writes.
- Current save/try-on eligibility is distinct from historical snapshot readability.

This is a local academic prototype. Loopback restrictions and development safeguards should not be presented as a completed internet-facing security audit.

### 12.2 CPU NLP resources

`guarded_cpu` serialises the shared NLP resources:

- **8 GiB available RAM before initial model loading**.
- **2 GiB** for warm admission, immediately after loading, before model forward and after the operation.
- Enforce CPU model placement.
- Verify local model/package fingerprints; no request-time replacement/download.
- Release the forward hook in a finally block.

Insufficient memory is a resource refusal, distinct from missing/corrupt semantic models. A message about unavailable NLP is not evidence that the sentence is unsupported.

### 12.3 Reviewer extraction resources

The original strict guard retains 0.1% monitored activity, two sustained intervals, five quiet intervals, telemetry freshness, 8 GiB preload RAM, 2 GiB runtime RAM and 512 MiB free VRAM floors.

The **currently selected development Review path** is `monitored_desktop_v1`. It reuses the guard but supplies a separate source-bound desktop activity policy:

- capture trustworthy process/context/engine inventory;
- permit only classified, recorded desktop engine activity within that sealed scope;
- reject positive external Compute/CUDA activity;
- reject positive unclassified engines, stale/malformed samples, unowned new GPU processes and unexpected engine inventories;
- distinguish the supervised worker using exact process birth, ancestry and Windows job membership;
- keep RAM/VRAM floors, job coordination, exclusive execution, source integrity, timeout and cleanup.

This is **not** a Chrome/VS Code/DWM executable allowlist or a global increase of 0.1%. Strict/Qwen paths are not silently switched to this exception.

The desktop policy still cannot prove that every 3D workload is non-AI. A context/process exiting or a new inventory entry can also cause a conservative stop. Those are documented operational limitations.

### 12.4 Worker lifecycle

The Student 1 review extractor acquires the existing coordination locks and exclusive lease, verifies model/source identities, creates a supervised worker, attaches Windows OwnedJob, repeats pre-permit checks and only then sends model-loading permission.

The timeout is 180 seconds. Result capture is independently reconstructed and media-validated. An accepted result is acknowledged before worker shutdown. Failure retains private stage/exception/telemetry evidence. Cleanup waits for or terminates only owned processes, closes monitoring and releases the lease/locks.

The model permit, worker start, actual inference start and published result are distinct stages. A failed receipt cannot be diagnosed from “failed” alone.

### 12.5 User-facing failure handling

Normal UI errors distinguish resources, competing processing, monitoring/context failure, timeout/termination, expired photo, source conflict, network/backend failure and unknown causes. Ordinary users do not need private PIDs, raw traces or filesystem paths.

Manual entry remains available after extraction refusal. Status recovery must not automatically retry extraction. Integrity/Unknown conditions are not softened merely to show a result.

## 13. Active, optional and historical functionality

| Functionality | Current status |
|---|---|
| Registered wardrobe Assistant | Active; genuine owner/wearer garment scope |
| Shared 22-context policy | Active in registered Assistant and current Reviewer |
| Reviewer request 1.4.0 / feedback 1.6.2 | Active |
| Student 1 extraction | Active recognition source; guarded, confirmation required |
| Question-only Reviewer UI | Active; Advanced controls removed from normal request input |
| Home nonrepeating structural reservoir | Active |
| Profile importance and exact outfit ratings | Active |
| Recommendation History | Active; 12/page, selected 100-account retention |
| Existing Digital Wardrobe and saved outfits | Active |
| VTON/VTOFF | Implemented/configured; full assets unavailable on this PC |
| General conversational candidate | Development-gated; not normal consumer Assistant |
| Synthetic/mixed wardrobe tools | Gated development paths; not the registered consumer source |
| Earlier Qwen scoring/prose/claim experiments | Historical research, inactive recognition/feedback architecture |
| Formal E4 evaluation | Separate original evaluation workflow; not normal quick-review exposure |
| Historical assessment/selection readers | Retained for version-correct access/regression, not fresh generation |

A development flag being true does not make its feature a normal consumer entry point. Conversely, source code in a development folder can be actively reused by a qualified registered consumer. Activation must be determined from routing/selectors, not folder names alone.

## 14. Runtime and deployment configuration

### 14.1 Verified local selectors

~~~dotenv
SMART_WARDROBE_ENVIRONMENT=development
SMART_WARDROBE_AI_MODE=production
SMART_WARDROBE_DATA_DIR=../storage

SMART_WARDROBE_HOMEPAGE_ENABLED=true
SMART_WARDROBE_ASSISTANT_ENABLED=true
SMART_WARDROBE_RECOMMENDATION_PROFILE=registered_wardrobe_quality_v1
SMART_WARDROBE_REGISTERED_PRACTICAL_ENABLED=true
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=shopping_purpose_v1

SMART_WARDROBE_ASSISTANT_CONTEXT_PROFILE=general_context_v1
SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE=context_18_v1
SMART_WARDROBE_ASSISTANT_CONTEXT_RANKING_PROFILE=context_relevance_decision_v1
SMART_WARDROBE_ASSISTANT_SCORING_PROFILE=experimental_compatibility_decision_v1

SMART_WARDROBE_DESCRIPTION_PROFILE=description_evidence_v1
SMART_WARDROBE_ASSISTANT_ATTRIBUTE_PROFILE=attribute_requests_v1
SMART_WARDROBE_ASSISTANT_LANGUAGE_PROFILE=conversational_language_v1
SMART_WARDROBE_WEARER_CATEGORY_PROFILE=gender_category_v1
SMART_WARDROBE_ASSISTANT_LOCAL_PREFERENCE_PROFILE=request_local_bounded_preference_v1
SMART_WARDROBE_ASSISTANT_COMPOSITION_PROFILE=bounded_compositional_input_v1
SMART_WARDROBE_ASSISTANT_NORMALIZATION_PROFILE=disabled

SMART_WARDROBE_OUTFIT_REVIEW_ENABLED=true
SMART_WARDROBE_OUTFIT_REVIEW_ADMISSION=monitored_desktop_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.4.0
SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK=1.6.2

SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=account_completed_100_v1
~~~

The underlying legacy Assistant composition still requires `context_18_v1`. The registered consumer dispatch overlays the actual selected shared **context_22_v2** resources. Blindly replacing the foundation setting with context_22_v2 would violate the current startup dependency validation.

Likewise, `experimental_compatibility_decision_v1` is a retained composition dependency; the registered consumer's final score profile is `wardrobe_quality_scoring_v1` with the active quality compatibility wrapper.

The normal Assistant page exposes the candidate client only in Next development mode with the explicit `?development=recommender` query. Development candidate access remains gated by `SMART_WARDROBE_RECOMMENDER_CANDIDATE_ENABLED=true` and other server/account/route checks. It should not be described as the stable consumer interpreter.

The listed selectors are a safe configuration excerpt, not a full .env export. Authentication secrets, private paths and owner IDs are deliberately excluded.

### 14.2 Reproducible startup

The existing process is:

~~~powershell
# From the repository root, when setup is actually needed:
.\scripts\Setup-Windows.ps1

# Normal owned local services:
.\scripts\Start-Windows.ps1

# Deliberate owned shutdown, with jobs idle:
.\scripts\Start-Windows.ps1 -Stop
~~~

Setup scripts and manifests define core versus optional full model installation/transfer requirements. The exact package locks, model revisions and manifests should accompany the final FYP artefact. Missing diffusion assets require the documented setup/transfer process; they must not be downloaded or substituted implicitly during a presentation.

The launcher refuses occupied ports instead of killing arbitrary processes, starts hidden owned services in the correct directories, records process creation identity and checks health. The frontend is started as Next development/webpack by this launcher; a successful production build is a separate verification result, not proof that this local process uses `next start`.

## 15. Actual verification evidence and gaps

### 15.1 Evidence rules

- **Genuine model execution:** actual saved spaCy/MiniLM or Student 1 runtime traces.
- **Retained replay:** deterministic correction/validation using already saved model evidence.
- **Mocked tests:** authored garment fixtures or intercepted HTTP responses.
- **Manual feedback:** actual wearer/reviewer response only when retained as such.
- Passing software tests does not establish human fashion accuracy.

No cumulative “all tests passed” total is asserted across overlapping historical runs.

### 15.2 Selected retained results

Private references below are relative to `%LOCALAPPDATA%/SmartWardrobe/reviews/`. These are evidence locators, not files to publish with personal photographs or credentials.

| Evidence | Recorded result | Scope and qualification |
|---|---|---|
| `reviewer_question_only_20261203/BROWSER_FINAL.log` | 72 passed, approximately 1.2 minutes | Latest question-only UI; mocked HTTP. Ordinary/combined/ambiguous/mandatory requests, stale annotation isolation, status polling/recovery, current-result binding. |
| Same directory `TSC.log`, `BUILD.log` | Successful recorded checks | TypeScript and production build. No model execution in this UI phase. |
| `extraction_workflow_20261203/BACKEND.xml` | 236 passed, 2 skipped | Resource/source/status/error regressions at preceding extraction-workflow change. |
| Same directory browser logs | Recorded 67-check pass plus focused process-failure check | Mocked extraction/status conditions; not 68 genuine extractions. |
| `reviewer_final_20261203/REGRESSION.xml` | 112 passed, 30 skipped | Relevant backend/readiness/source and authenticated browser integration; opt-in tests remain skipped. |
| `reviewer_final_20261203/PRESERVED.xml` | 71 passed, 29 skipped | Activity/resource/historical/Boolean/shopping regression scope. |
| `reviewer_final_20261203/FINAL.xml` | 9 passed | Final exact-case verification. Genuine guarded CPU/API checks use authored garment facts. |
| `edit_modal_20261203/REGRESSION.xml` and baseline comparison | 349 passed, 36 failed, 1 skipped in expanded run | The same 36 case identities reproduced against baseline modules; do not call the historical suite green. Distinct latest modal totals are documented separately. |
| `edit_modal_20261203/ALL_HISTORY.json` | 100/100 retained completed records opened read-only | Historical access with model loading forbidden; evidence predates later Reviewer-only changes. |
| `extraction_retry_20261203_01/VERIFICATION.json` | Real extraction reached `review_needed`; worker exit 0; cleanup verified | Actual Student 1 run at `95444e2`, before final question-only UI commit; not a new inference at 056ad7c. |

The modal's 36 baseline failures include historical professional/academic explanation-version expectations, older suitability policies and three general-context truth-table expectations. Their existence is retained; this documentation task does not change assertions or reclassify the entire suite as passing.

The final-refinement initial XML retained 8 passes and 1 failure; its first INTEGRATION.xml retained 9 passes and 1 failure. Later REGRESSION/FINAL results above are separate corrected evidence, not replacements for those records.

Earlier fresh NLP batch results and corrected retained replay results remain separate historical evidence. A repaired replay is not an independent new accuracy estimate of the current interpreter.

### 15.3 Latest genuine extraction measurements

The retained `extraction_retry_20261203_01` run recorded:

| Measurement | Actual retained value |
|---|---:|
| End state | `review_needed` |
| Overall elapsed | 30.001 seconds |
| Worker execution | Approximately 15.36 seconds |
| Model loading | Approximately 2.85 seconds |
| Segmentation inference | Approximately 2.84 seconds |
| Initial extraction preflight RAM | 10.056766510009766 GiB |
| Initial extraction preflight free VRAM | 4,502 MiB |
| Monitored desktop admission | 5 valid intervals; original strict quiet counter was 0 |
| Minimum available RAM | 7.743419647216797 GiB |
| Minimum free VRAM | 3,869 MiB |
| Peak observed CPU utilisation | Approximately 62.7% |
| Worker exit code | 0 |
| Worker/interpreter ended | true |
| Backend children after cleanup | none |
| Exclusive lease released | true |
| Source/config unchanged | true |

The retained photo produced two garment proposals with masks/crops: an upper and trousers. SigLIP/Fashionpedia ran; the effective predictor and embedding execution were CUDA even though a checkpoint/default device field could report CPU. Actual runtime provenance takes precedence over a checkpoint string.

Attributes were not uniformly correct. Style remained Unknown; colour-family suggestions on the lower garment did not establish wearer-confirmed physical colour. Raw inapplicable lower-garment neckline/sleeve predictions were retained but filtered in presentation. The result required user review; `review_needed` is a successful proposal handoff, not automatic garment confirmation or fashion validation.

These timings are one controlled example, not throughput, general accuracy, smooth desktop usability or NFR acceptance.

### 15.4 Demonstrated defects and corrections

| Problem encountered | Implemented response |
|---|---|
| Stale semantic/source metadata and version mismatch | Selected capability descriptions and version-aware resource/readers, rather than forced migration |
| Ordinary desktop rendering blocked by strict quietness | Explicit development monitored-desktop policy with captured scope; strict policy retained |
| Windows GPU identifier spelling and worker identity mismatch | Narrow case-normalised identifier spelling and native process-birth/job verification; numeric identities preserved |
| Worker output/acknowledgement race | Captured-result validation and explicit acknowledgement/owned cleanup |
| Raw failure shown as unknown | Preserve private execution/preparation diagnostics and map known saved causes |
| Same-colour/style contrast incorrectly reassured | Typed objective outcomes override generic compatibility headline |
| Successful occasion hid another unmet objective | Per-objective outcome presentation and combined headline priority |
| Generic Top treated as insufficiently specific Shirt | Clarification preserves known Top colour/category without category promotion |
| Advanced UI annotations could complicate ordinary requests | Question-only active frontend, specified defaults, historical API unchanged |
| Newly displayed outfit appeared liked | Exact complete-outfit rating retrieval and neutral default; no score-to-like inference |
| History failed after implementation changes | Original version/resource proof readers and read-only snapshot reconstruction |
| Garment attributes qualified inconsistently | Shared execution/evidence contract, explicit owner confirmation and atomic corrections |

Not every historical fix has been freshly exercised on every machine at the final commit.

### 15.5 Remaining evidence gaps

- No independent human validation of fashion harmony or ranking weights is established.
- One retained successful extraction does not establish general garment/attribute accuracy.
- Full CatVTON/TryOffDiff cannot be claimed functional on this PC with the 18 missing assets.
- No new authenticated live request was made for this documentation inspection.
- The latest 72 UI checks use mocked backend responses; they are not a full real-model assessment campaign.
- Some historical suites retain baseline failures/skips.
- NFR-02 acceptance and extensive performance/200-garment expansion remain deferred.
- Teammate manual feedback and synchronised commits demonstrate deployment experience, not a controlled cross-machine accuracy benchmark.
- Automated foreground probes, where retained, do not prove smooth video playback/typing. Direct usability observations are a separate evidence class.

## 16. Presentation and examiner reference

### 16.1 Feature-by-feature demonstration map

| Feature / user experience | Behind the scenes and Student 2 contribution | Suitable demonstration |
|---|---|---|
| Login and selected wearer | Signed authentication, revocation, owner/profile scoping | Open root signed out; sign in; switch wearer without mixing garments |
| Add/Edit garment | Student 1 proposals plus explicit evidence/revision handling | Correct a category/colour family and casual + sporty style; save once |
| Home | Complete structural stream, nonprevious reservoir and idempotency | Revisit Home with at least two eligible combinations |
| Assistant | Hybrid interpretation, hard filter, exact R/C/P and guarded selection | Shopping; black trousers; sporty; interview |
| Explanations | Evidence-derived exact match/compromise/trade-off | Compare a target-rich wardrobe with one lacking that style |
| Profile/ratings | Atomic importance, exact saved feedback, wearer independence | Save weights; Like/clear one exact combination; inspect persisted state |
| Alternatives | Frozen mandatory request and bounded unseen complete outfits | Suggest another without dropping black-trousers condition |
| History | Version-aware read-only snapshots and cursor pagination | Open an older record; move across 12-record pages |
| Review extraction | Disclosed consent, readiness, one supervised worker, polling/recovery | Use retained results for presentation unless a fresh model run is separately authorised |
| Review assessment | Question-only objective interpretation and typed qualitative comparison | Same black casual pieces; request deliberate contrast and shopping |
| Review clarification | Partial facts retained while uncertain requirement stays unresolved | Generic confirmed Top versus a Shirt requirement |
| Visualisation | Immutable source plan, protected media, layered condition and diffusion output validation | Explain code/retained evidence; do not promise a live run without assets/resources |

The source map in Section 18 identifies the report-worthy implementation locations for each row.

### 16.2 Likely examiner questions

**Is MiniLM generating the outfits or feedback?**  
No. It supplies bounded occasion NLI evidence. Candidates, scoring, requirements and prose presentation are deterministic application logic. Reviewer-specific objectives use its own source-bound interpreter.

**Why use spaCy and MiniLM together?**  
spaCy provides syntax/attachment/actor information and the typed compiler preserves clothing conditions. MiniLM generalises occasion meaning beyond exact event phrases. Model scores cannot invent clothing evidence or erase mandatory conditions.

**Why are some supported occasions not a hard dress-code filter?**  
An occasion alone does not establish an external dress code. The current quality policy ranks known styles toward a disclosed target and distinguishes an available compromise. Explicit requirements still filter.

**Are your compatibility weights scientifically validated?**  
No. They are versioned project conventions with inspectable formulas and software tests. Human fashion usefulness and weight calibration remain evaluation work.

**Why 60/20/20?**  
It is the selected implementation policy: request relevance dominates, with compatibility and personal preference each contributing 20%. It is not presented as a learned optimum.

**Can a liked outfit violate a mandatory request?**  
No. Mandatory admission occurs before scoring. A Like changes P only among eligible candidates.

**Does Unknown count as a mismatch?**  
The evidence remains Unknown. Mandatory Unknown cannot pass. Active compatibility Unknown earns no fabricated contribution and retains applicable weight; structurally absent comparisons are NotApplicable.

**How do you avoid disadvantaging dresses?**  
Standalone one-piece compatibility uses an explicit neutral 1/2 reference when no pair exists. It is not assigned perfect compatibility or zero for a missing second piece.

**Why do Home and Assistant show different outfits?**  
Home samples structural combinations uniformly while avoiding the immediately previous combination. Assistant interprets a request and ranks with R/C/P and preferences.

**Why does review need confirmation after recognition?**  
Predictions can be incomplete, wrong or inapplicable. Confirmation binds usable evidence to the correct garment and prevents uncertain image output from becoming a mandatory fact.

**How is contrast handled?**  
The Reviewer checks the requested objective explicitly. Equal confirmed colour/style sets do not achieve intentional difference, even if the combination is otherwise compatible.

**Why not suggest a replacement every time?**  
The system may lack a verified alternative or a safe change consistent with mandatory conditions. Conditional category-level options are explicitly hypothetical; withholding unsupported advice is intentional.

**Is VTON an accurate fitting simulation?**  
No. It is diffusion visualisation. Generated appearance does not certify size, hidden details, physical fit or fabric behaviour.

**Is this production-ready or human-validated?**  
It is a guarded local undergraduate prototype with implemented workflows and retained technical tests. General fashion accuracy, exhaustive cross-machine performance and production security have not been established.

## 17. Limitations and significant design evolution

### 17.1 Current limitations

1. Natural-language support is bounded, not unrestricted conversation. Clear unsupported meanings must be reported honestly.
2. Multi-turn candidate capabilities are not interchangeable with stable Assistant alternatives/editing.
3. Recommendations depend on confirmed wardrobe coverage; incomplete descriptions reduce admissible/assessable choices.
4. Compatibility/occasion labels are conventions and cannot verify physical suitability, venue compliance or attractiveness.
5. Optional advice is conservative around mandatory attribute changes and may omit a potentially helpful option.
6. Complete enumeration can grow combinatorially within the 100-garment scope; performance remains deferred.
7. GPU context/process changes can cause conservative stops even when a human perceives the desktop as idle.
8. Review photos expire after 15 minutes; one extraction attempt is not reset by failure/reload.
9. Rating storage, recent exposure and visible history have different bounded limits.
10. Full optional diffusion resources are absent locally; model/version identity must be preserved during installation.

### 17.2 Changes from earlier design/prototypes

- Local SQLite is implemented instead of treating the earlier PostgreSQL/pgvector deployment proposal as the current runtime.
- Registered owner-confirmed wardrobe selection replaces reliance on mixed-development garments in the normal consumer route.
- MiniLM became an executable, source-bound occasion contributor rather than only a diagnostic classifier.
- Exact 60/20/20 ranking and richer explicit compatibility conventions replace descriptions of the older two-factor-only comparator as the final engine.
- Implicit style targets rank known alternatives; explicit restrictions remain hard.
- Owner style sets/colour-family confirmations qualify evidence without rewriting extracted RGB or silently confirming predictions.
- Qwen-based unrestricted fashion prose/scoring research is inactive; Student 1 recognition plus deterministic typed assessment is the consumer Reviewer.
- Reviewer objective-aware feedback supersedes generic reassurance when a requested goal is unmet.
- Normal Review is question-only and temporary, with no consumer history feature.
- Recommendation History has explicit account-100 retention, versioned snapshots and 12-record pagination.
- Active extraction is a supervised Student 1 integration with clear failures and automatic status recovery.

These changes belong in the final report's implemented-method discussion. They should not be hidden merely to reproduce an earlier proposed architecture.

## 18. Source code reference map

Paths and line ranges below were obtained from the baseline source. They are suitable starting points for code excerpts; a class range may contain several smaller report-worthy methods. Line numbers apply to commit 056ad7c.

| Mechanism | Exact source | Important symbol and baseline line range |
|---|---|---|
| Application composition | `backend/app/main.py` | lifespan: 27-33 |
| Concrete workflow binding | `backend/app/infrastructure/workflow_runtime.py` | configure_local_workflow: 35-191 |
| Local configuration | `backend/app/infrastructure/config.py` | Configuration/implementation: 1-39 |
| SQLite schema and connection | `backend/app/infrastructure/persistence/postgresql_repository.py` | connection: 243-255; initialise_database: 118-229 |
| Authentication and revocation boundary | `backend/app/infrastructure/security.py` | hash_password: 26-29; verified_bearer: 58-85; current_user_id: 102-118 |
| Protected media | `backend/app/infrastructure/media/protected_media_store.py` | Configuration/implementation: 1-150 |
| Processing lifecycle | `backend/app/application/garment_processing/garment_processing_orchestrator.py` | run_job: 24-156 |
| Garment review | `backend/app/application/garment_processing/review_service.py` | review_job: 71-164 |
| Wardrobe writer | `backend/app/application/wardrobe/wardrobe_service.py` | WardrobeWriter: 74-80 |
| Colour confirmation | `backend/app/application/wardrobe/owner_colour_family.py` | read: 17-36; apply: 39-48; transfer: 51-55 |
| Style confirmation | `backend/app/application/wardrobe/owner_style_confirmation.py` | Configuration/implementation: 1-122 |
| Description qualification | `backend/app/application/wardrobe/description_projector.py` | Configuration/implementation: 1-460 |
| Recognition integration | `backend/app/infrastructure/ai/garment_segmentation_adapter.py` | YoloGarmentAdapter: 35-59 |
| Student 1 pipeline boundary | `backend/app/infrastructure/ai/cv/pipeline.py` | GarmentPipeline: 27-178 |
| Colour mechanism | `backend/app/infrastructure/ai/cv/extraction/color_analyzer.py` | ColorAnalyzer: 7-129 |
| Visual attributes | `backend/app/infrastructure/ai/attribute_embedding_adapter.py` | SiglipEmbeddingAdapter: 64-179 |
| Consumer dispatch / historical routing | `backend/app/application/recommendation/registered_recommendations.py` | active: 19-23; _reader: 43-56 |
| Active registered consumer | `backend/app/application/recommendation/registered_recommendations_v12.py` | guarded_propose: 25-34; guarded_document: 36-44; RegisteredStore: 94-199; submit: 253-288; feedback: 290-309 |
| CPU model/resource guard | `backend/app/application/nlp/cpu_resource_guard.py` | guarded_cpu: 15-38 |
| NLP integrity and loading | `backend/app/development/mixed_wardrobe/semantic_model.py` | identity: 75-81; load: 84-103; ready: 105-109 |
| Active semantic occasion inference | `backend/app/development/mixed_wardrobe/semantic_shopping.py` | decide: 56-63; score: 66-85; choose: 92-119; resolver: 122-163; propose: 166-179; checked_analysis: 182-192; document: 195-212 |
| Active grammar and activity attachment | `backend/app/development/mixed_wardrobe/semantic_category_shopping.py` | propose: 20-21; document: 27-44 |
| Source/actor projections | `backend/app/development/mixed_wardrobe/semantic_context_scope.py` | activity_actor: 12-22; context_actor: 25-31; views: 65-106 |
| Reviewer source-purpose scope | `backend/app/development/mixed_wardrobe/semantic_shared_scope.py` | views: 5-29 |
| Conversational typed attributes | `backend/app/application/nlp/conversational_attribute_interpreter.py` | ConversationalAttributeInterpreter: 8-309 |
| Condition contract | `backend/app/domain/value_objects/attribute_conditions.py` | AttributeConditions: 166-185 |
| Mandatory evidence execution | `backend/app/application/recommendation/attribute_condition_evaluator.py` | predicate: 20-49; PreparedAttributeConditions: 53-100 |
| Evidence qualification policy | `backend/app/application/recommendation/attribute_evidence_policy.py` | AttributeEvidencePolicy: 80-193 |
| Shared attribute support | `backend/app/application/recommendation/attribute_support.py` | capabilities: 31-34; validate: 36-51 |
| Confirmed source capture | `backend/app/application/recommendation/request_local_soft_workflow.py` | InternalLocalPreferenceWorkflow: 20-125 |
| Structural generation | `backend/app/application/recommendation/candidate_generator.py` | CandidateGenerator: 7-32 |
| Structural rules | `backend/app/application/recommendation/structural_policy.py` | StructuralPolicy: 9-29 |
| Shared context roles and appearance | `backend/app/application/recommendation/shared_occasion_policy.py` | registry: 6-16; policy: 18-20; appearance: 22-31 |
| Occasion baseline extension | `backend/app/application/recommendation/occasion_catalogue.py` | registry: 9-19; policy: 21-30 |
| Context admission and relevance | `backend/app/application/recommendation/quality_context.py` | QualityContextEvaluator: 30-91; QualityAlignmentFacts: 94-115 |
| Compatibility factors | `backend/app/development/mixed_wardrobe/fashion.py` | FashionFacts: 13-110 |
| Compatibility score rules | `backend/app/development/mixed_wardrobe/fashion_policy.py` | pair_value: 35-56 |
| Exact quality ranking and rating precedence | `backend/app/application/recommendation/quality_policy.py` | FeedbackPreference: 31-43; QualityFashion: 50-73; QualityRanking: 76-101; score_from_data: 104-131 |
| Context selection and optional envelope | `backend/app/development/mixed_wardrobe/context_selection.py` | select: 28-196 |
| General selection and optional envelope | `backend/app/development/mixed_wardrobe/core.py` | select: 154-234 |
| Base request relevance | `backend/app/application/recommendation/request_match_scorer.py` | RequestMatchScorer: 7-62 |
| Stored preference scoring | `backend/app/application/recommendation/preference_scorer.py` | PreferenceScorer: 10-128 |
| Preference normalisation | `backend/app/application/recommendation/preference_normalizer.py` | precise_weight: 16-25; PreferenceNormalizer: 28-96 |
| Activity source and relevance | `backend/app/application/recommendation/occasion_garment_preferences.py` | activity: 17-47; suppressed: 50-58; defaults: 61-63; relevance: 74-77 |
| Activity assessment wrapper | `backend/app/application/recommendation/category_assessment.py` | AssessmentRanking: 8-33; assess: 36-55 |
| Compromise versus genuine target match | `backend/app/application/recommendation/selection_assessment.py` | assess: 28-96 |
| Home orchestration | `backend/app/application/recommendation/homepage_recommendation_service.py` | HomepageRecommendationService: 15-95 |
| Home reservoir sampling | `backend/app/application/recommendation/reservoir_selector.py` | ReservoirSelector: 18-54 |
| Atomic profile preference save | `backend/app/application/account/account_service.py` | Configuration/implementation: 1-217 |
| Read-only history API | `backend/app/api/chat_history_routes.py` | search: 39-42; get: 46-48 |
| History service | `backend/app/application/chat_history/chat_history_service.py` | ChatHistoryService: 5-21 |
| History retention | `backend/app/infrastructure/persistence/history_retention.py` | recent: 59-79; make_boundary: 91-109; verify_boundary: 117-128; enforce: 131-173 |
| Reviewer active HTTP boundary | `backend/app/api/outfit_review_active_routes.py` | capabilities: 64-73; readiness: 77-82; upload: 86-88; extract: 97-98; evaluate: 124-126 |
| Reviewer temporary lifecycle | `backend/app/application/outfit_review/temporary_store.py` | TemporaryStore: 17-114 |
| Reviewer original active contract | `backend/app/application/outfit_review/active_store.py` | ActiveStore: 20-161 |
| Single attempt / source / capture binding | `backend/app/development/outfit_review_pilot/student1_analysis.py` | status: 48-72; extract: 116-183; confirmation: 212-249 |
| Student 1 owned worker supervision | `backend/app/development/outfit_review_pilot/student1_runtime.py` | verified_owned: 45-49; Student1Extractor: 113-276 |
| Worker pipeline entry | `backend/app/development/outfit_review_pilot/student1_worker.py` | Configuration/implementation: 1-101 |
| Desktop review execution | `backend/app/application/outfit_review/student1_review_execution.py` | ReviewRun: 32-191; readiness: 202-226 |
| Windows GPU and resource guard | `backend/app/application/outfit_review/guard.py` | measured_activity: 16-33; Policy: 42-56; Guard: 67-348 |
| Native worker job ownership | `backend/app/application/outfit_review/windows_job.py` | Configuration/implementation: 1-217 |
| Desktop engine inventory policy | `backend/app/development/student1_desktop_experiment.py` | graphics_frame: 151-177; capture_snapshot: 193-240 |
| Reviewer version selection | `backend/app/application/outfit_review/review_dispatch.py` | selected: 30-33; resolve: 36-80; capabilities: 83-87 |
| Reviewer 1.4.0 interpretation | `backend/app/application/outfit_review/review_request_v14.py` | objective: 31-42; ObjectiveDocument: 53-91; _interpret: 94-132; interpret: 151-153 |
| Reviewer objective comparison | `backend/app/application/outfit_review/review_feedback_v16.py` | compare: 8-48; _build: 51-102 |
| Reviewer objective advice | `backend/app/application/outfit_review/review_feedback_v161.py` | outcomes: 9-37; options: 40-101; _build: 104-152 |
| Reviewer current 1.6.2 | `backend/app/application/outfit_review/review_feedback_v162.py` | category_clarifications: 9-33; advice_text: 36-60; _build: 63-106 |
| Review applicability | `backend/app/application/outfit_review/attribute_applicability.py` | applicable: 6-9; presentation: 12-17 |
| Try-on immutable ordered plan | `backend/app/domain/value_objects/visualisation_plan.py` | VisualisationPlan: 60-145 |
| Local CatVTON and asset validation | `backend/app/infrastructure/ai/catvton_runtime.py` | CatVTONRuntime: 34-224 |
| Try-on image preparation and composition | `backend/app/infrastructure/ai/vton_preprocessing.py` | prepare_person: 21-25; compose_layered_upper_garments: 72-102; validate_generated_output: 111-136 |
| Try-off optional integration | `backend/app/infrastructure/ai/vtoff_adapter.py` | Configuration/implementation: 1-114 |
| Try-off actual runtime | `backend/app/infrastructure/ai/tryoffdiff_runtime.py` | TryOffDiffRuntime: 86-215 |
| Group person recognition | `backend/app/infrastructure/ai/group_person_detection.py` | _model: 21-30; detect_people: 33-70 |
| Group compositing | `backend/app/infrastructure/ai/group_vton_pipeline.py` | render_group: 36-90 |
| Home fresh request | `frontend/components/HomepageRecommendation.tsx` | Component/workflow: 1-36 |
| Home submission identity | `frontend/lib/recommendation-session.ts` | Component/workflow: 1-64 |
| Assistant consumer workflow | `frontend/components/OutfitAssistant.tsx` | Component/workflow: 1-235 |
| Outfit/result ratings and actions | `frontend/components/RecommendationResult.tsx` | Component/workflow: 1-102 |
| Review consumer workflow | `frontend/components/OutfitReview.tsx` | Component/workflow: 1-18 |
| Review intake and binding | `frontend/components/OutfitReviewPilot.tsx` | Component/workflow: 1-278 |
| Readiness, one POST and polling | `frontend/components/PilotClothesExtraction.tsx` | Component/workflow: 1-193 |
| Reviewer presentation copy/versions | `frontend/lib/occasion-feedback-copy.ts` | Component/workflow: 1-154 |
| Question-only request binding | `frontend/components/PilotOccasionReview.tsx` | Component/workflow: 1-74 |
| History list/page controls | `frontend/app/history/page.tsx` | Component/workflow: 1-75 |
| History read-only detail | `frontend/app/history/[chat_id]/page.tsx` | Component/workflow: 1-36 |
| Authentication and proxy client | `frontend/lib/api.ts` | Component/workflow: 1-369 |
| Protected layout | `frontend/components/Layout.tsx` | Component/workflow: 1-168 |
| Garment edit page | `frontend/app/wardrobe/page.tsx` | Component/workflow: 1-206 |
| Profile preferences | `frontend/app/profile/page.tsx` | Component/workflow: 1-152 |
| Windows owned startup | `scripts/Start-Windows.ps1` | Component/workflow: 1-53 |
| Portable setup | `scripts/Setup-Windows.ps1` | Component/workflow: 1-65 |

| Shared catalogue, roles and both hypothesis sets | `backend/app/application/recommendation/config/shared_occasion_policy.v1.json` | Data: 1-104 |
| Semantic margin thresholds | `backend/app/development/mixed_wardrobe/semantic_occasions_policy.json` | Data: 1-17 |
| Activity defaults and 4/5 + 1/5 weights | `backend/app/application/recommendation/config/occasion_garment_preferences.v1.json` | Data: 1-87 |
| Pinned semantic model manifest | `backend/app/development/mixed_wardrobe/semantic_model_manifest.json` | Data: 1-147 |

## 19. Rollback checkpoints and preservation

The inspected repository contains these Smart Wardrobe checkpoint tags:

- `smart-wardrobe-active-minilm-v1.5.0-pre-correction`
- `smart-wardrobe-pre-active-minilm-v1`
- `smart-wardrobe-pre-assistant-ui-cleanup`
- `smart-wardrobe-pre-edit-modal`
- `smart-wardrobe-pre-fyp-outfit-review`
- `smart-wardrobe-pre-objective-feedback-v1`
- `smart-wardrobe-pre-profile-ui-cleanup`
- `smart-wardrobe-pre-reviewer-final-v1`
- `smart-wardrobe-pre-reviewer-intent-v1`
- `smart-wardrobe-v1.5.1-pre-occasion-expansion`
- `smart-wardrobe-v1.6.0-pre-shared-occasion-policy`
- `smart-wardrobe-v1.7.0-pre-manual-test-correction`
- `smart-wardrobe-v1.7.1-pre-category-preferences`
- `smart-wardrobe-v1.8.0-pre-attribute-cleanup`

They are historical immutable references, not instructions to reset the current working tree.

The registered reusable rollback procedures are in `AGENTS.md` and the relevant rollback documents. For the most recent objective feedback, `ROLLBACK SMART WARDROBE TO PRE-REVIEWER-FINAL` selects the documented preceding feedback policy while preserving request interpretation, current data, historical readers and unrelated work.

Do not use a blanket Git reset or database restoration to roll back UI/selector changes. Retention rollback does not restore already expired history. This report did not alter tags, selectors, accounts, media or records.

## 20. Evidence and documentation index

- `README.txt` — project/setup overview.
- `scripts/Setup-Windows.ps1` and `scripts/Start-Windows.ps1` — actual Windows installation and owned startup.
- `backend/models/finalized.manifest.json` — installed-resource expectations and identities.
- `backend/requirements-finalized-windows.lock.txt`, `backend/requirements-finalized-cpu.lock.txt`, `frontend/package-lock.json` — dependency resolutions.
- `docs/SHARED_OCCASION_POLICY.md` — shared occasion decisions and versioning.
- `docs/NLP_ACTIVE_MINILM.md`, `docs/NLP_MINILM_1_5_1_CORRECTION.md` — semantic implementation history.
- `docs/RECOMMENDATION_HISTORY_RETENTION.md` — selected retention and signed boundaries.
- `docs/GARMENT_EDIT_MODAL.md` — atomic correction workflow and retained baseline failures.
- `docs/PROFILE_UI_CLEANUP.md` — atomic preferences and importance presentation.
- `docs/REVIEWER_INTENT_UPGRADE.md` — request 1.4.0.
- `docs/REVIEWER_OBJECTIVE_FEEDBACK.md` — typed objective priority and protected suggestions.
- `docs/REVIEWER_FINAL_REFINEMENT.md` — feedback 1.6.2 and its historical verification.
- `backend/tests` and `frontend/tests` — actual test source; existence is not execution evidence.
- Private review directories in Section 15 — actual retained execution logs, excluded from public artefacts.

For a final FYP claim, cite the current implementation location and the appropriate evidence type together. A software assertion, a real model trace and an actual wearer judgment answer different evaluation questions.

