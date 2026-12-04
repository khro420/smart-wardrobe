# FYP Project 2 documentation handover — Smart Wardrobe / AURA

**Inspection:** 30 November 2026 (Asia/Kuala Lumpur). This handover is for an assistant who has not seen the code. The user's stated student names, responsibilities and AURA alias are supplied context, not independently verified institutional records. Current code is the primary source for implementation; historical documentation and results apply to their stated date and configuration. This review did not run the application or model inference.

## Evidence and attribution labels

**IMPLEMENTED AND VERIFIED** means code plus the specifically identified existing recorded result or safe check support the scoped claim; it does not mean this reviewer reproduced the result. **IMPLEMENTED IN CODE** means source was inspected but runtime was not verified in this review. **PARTIAL / PLACEHOLDER** means conditional assets, a fallback, incompleteness or a material limit. **PLANNED / DOCUMENTED ONLY** means an intention without confirmed implementation. **NOT FOUND / UNKNOWN** means available evidence is insufficient. A test or button does not establish an entire end-to-end flow.

Contribution labels are separate: **CONFIRMED** is directly supported by the user's stated responsibility or identifiable Git commit, with the narrow scope stated; **INDICATED** is consistent with evidence but does not prove sole authorship; **UNCLEAR** needs clarification. Git authorship is not the complete division of labour, and uncommitted files have no Git-proven author.

## 1. Project overview

**IMPLEMENTED IN CODE.** Smart Wardrobe is a web prototype for registered users to digitise and organise garments, review extracted information, maintain outfits, request wardrobe-based recommendations and produce image-based previews. `docs/FYP_CONTEXT.md` names the earlier report *Smart Wardrobe: AI-Powered Garment Intelligence and Personalized Outfit Recommendation System* and describes a casualwear and registered-user scope. Confirm the final formal title and AURA expansion. The original Project 1 report and official template were not identified in this review.

The local stack is Next.js/React, FastAPI/Python, SQLite and protected local files, with optional locally installed AI models. See `README.md`, `frontend/package.json`, `backend/app/main.py`, `backend/app/infrastructure/config.py` and `backend/app/infrastructure/persistence/postgresql_repository.py`. Despite its name the latter implements SQLite. `backend/migrations/` contains a separate PostgreSQL/pgvector schema; it is not proof that the Windows app uses PostgreSQL. Runtime model and hardware availability are configuration-dependent.

**PARTIAL / PLACEHOLDER.** The CPU setup documents development substitutes for CV and try-on. GPU inference requires compatible CUDA, dependencies and external model assets. Formal latency acceptance, broader capacity and accessibility, fashion validity and user-study evidence remain limited. README reports 469 pre-existing missing older media references in the portable package; that is a documented package condition, not an inventory independently verified here. Private records and image contents were not inspected.

## 2. Responsibilities and contributions

| Component | Implemented or produced | Student / evidence | Confidence and question |
|---|---|---|---|
| CV and garment processing | YOLO segmentation, extraction, review and optional attributes | Student 1 responsibility **CONFIRMED** by user; `fda4f43` by `khorh` mentions review and model isolation | Contribution **INDICATED**; who trained weights and designed/evaluated each stage is **UNCLEAR**. |
| Wardrobe and profiles | Owner-scoped garments, outfits, profiles, search and editing | Student 1 responsibility **CONFIRMED** by user; `a69d95b` by `khorh` mentions profiles | **INDICATED**, precise shared tasks **UNCLEAR**. |
| Visualisation | TryOffDiff and CatVTON adapters, single/group workflows | Student 1 responsibility **CONFIRMED** by user; `64a7b29` by `khorh` mentions multi-person try-on | **INDICATED**; individual implementation and evaluation roles **UNCLEAR**. |
| Recommendation and NLP | Request interpretation, rules, ranking, persistence and history | Student 2 responsibility **CONFIRMED** by user; `c9a9cfa` and `55f9367` by `weiping1201` mention integration and grammars | **INDICATED**, not exclusive authorship. |
| Shared infrastructure | Account, UI, contracts, setup, integration and tests | Both authors have integration-related commits; `90e6114` by `weiping1201` mentions integration and Windows handover | **UNCLEAR / potentially shared**. Confirm actual contributions. |
| Model training | YOLO and Fashionpedia head artifacts exist | Neither Git identity nor folder name establishes who performed training | **UNCLEAR**; do not assign training or fine-tuning without confirmation. |

Git history has 25 reachable commits in `git shortlog`, including broad commits and merges; commit counts are not an effort measure.

## 3. Complete system architecture

**IMPLEMENTED IN CODE.** Browser pages use `frontend/lib/api.ts` and the same-origin proxy in `frontend/next.config.ts`. `backend/app/main.py` mounts account, media, processing, wardrobe, recommendations, history, visualisation and activity routes. Application services use ports and domain objects; infrastructure supplies SQLite, local files and optional models. Model assets are downloaded by setup scripts, then inference uses local assets; no separately deployed AI service was established.

```mermaid
flowchart LR
 U[Browser / Next.js] -->|HTTP /api/v1| A[FastAPI routes]
 A --> P[Garment processing and review]
 A --> W[Wardrobe and profiles]
 A --> R[NLP and recommendation]
 A --> V[Visualisation jobs]
 P --> CV[YOLO / optional SigLIP / TryOffDiff]
 V --> VT[CatVTON / person detection]
 P --> DB[(SQLite metadata)]
 W --> DB
 R --> DB
 V --> DB
 P --> M[Protected local media]
 V --> M
 R -->|ConfirmedGarmentQuery| W
 R -->|VisualisationGateway reference| V
```

`backend/app/shared_contracts/confirmed_garment_query.py` and `visualisation_gateway.py` are key integration boundaries: recommendation consumes confirmed available wardrobe data, and visualisation resolves references and revalidates access. Earlier `docs/FYP_CONTEXT.md` describes PostgreSQL and an `ai-services/` location; current local code is under `backend/app/infrastructure/ai/`, and no root `ai-services/` directory was found. Training paths mentioning it are historical. `backend/deployment/` and SQL migrations do not prove a running PostgreSQL deployment.

## 4. Functionality and user flows

The following are **IMPLEMENTED IN CODE**, unless otherwise marked; no live end-to-end journey was run during this inspection.

1. **Account:** `frontend/app/auth/page.tsx`, `profile/page.tsx` and `backend/app/api/account_routes.py` expose registration, login, authenticated profile, edits, logout and wardrobe profiles. Logout revocation has persistence code; this does not establish a complete security assessment.
2. **Upload and jobs:** `frontend/app/extract/page.tsx` submits JPEG/PNG to `POST /api/v1/processing/jobs`. `protected_media_store.py` validates image signature, MIME, decode and size, applies EXIF orientation and re-encodes. Defaults are 10 MiB, at least 128 pixels per side and at most 25 megapixels. A queued job can be polled or cancelled; `processing_job_service.py` and `isolated_worker.py` implement lifecycle boundaries.
3. **Detection and review:** `garment_processing_orchestrator.run_job` obtains detections, stores crop/mask, tries standardisation and attribute extraction, saves pending candidates and moves to `review_required`; no detection produces a controlled failure. `frontend/app/extract/results/page.tsx` and `review_service.py` support review, edits, rejection and confirmation. A low-confidence mirrored half-garment is explicitly reviewable, not recovered ground truth. Automatic admission is a separate, policy-dependent path.
4. **Wardrobe:** confirmed candidates become garment metadata and selected protected images. `frontend/app/wardrobe/page.tsx` and `application/wardrobe/wardrobe_service.py` provide browse, search, filtering, editing, archive and outfit management. Specific inventory was not examined.
5. **Recommendation:** `frontend/app/assistant/page.tsx`, `components/OutfitAssistant.tsx`, `api/recommendation_routes.py`, `application/nlp/` and `application/recommendation/` implement bounded request interpretation, eligible wardrobe retrieval, constraints, scoring, a result and history. README describes hybrid semantic interpretation, grammar 1.9, 18 contextual policies, feedback and alternatives in its enabled local configuration; activation depends on configuration. This is not evidence of unrestricted general conversation.
6. **Outfit and try-on:** prepare an eligible saved outfit or recommendation, select an owner image, queue and poll the result. Group flow detects people and assigns saved outfits. `frontend/app/try-on/`, `api/visualisation_routes.py` and `application/visualisation/` implement the boundaries. Group history removal hides entries rather than necessarily deleting underlying media (`docs/group-try-on.md`).
7. **Errors:** invalid input and foreign/missing references can be rejected; jobs can fail, be cancelled or be interrupted on restart. Model absence may result in a labelled fallback or unavailable result depending on the adapter. Cancellation does not necessarily pre-empt an active GPU call.

**IMPLEMENTED AND VERIFIED — historical scoped evidence:** `docs/HANDOVER_VERIFICATION.md` records a separate clean Windows CPU installation, sign-in, selected authenticated image and recommendation paths on 18 November 2026. It records CPU/mock integration checks, not real GPU upload-to-generated-result end-to-end verification. This review did not reproduce it.

## 5. Student 1: computer vision and garment processing

**IMPLEMENTED IN CODE.** `backend/app/infrastructure/ai/garment_segmentation_adapter.py` loads `backend/models/cv/best.pt` via `cv/pipeline.py` and Ultralytics `YOLOModel`, requiring a segmentation task. In development mode, or if the checkpoint is missing, `DevelopmentGarmentAdapter` makes one unclassified, zero-confidence review candidate: this is not model inference. This review computed the current `best.pt` SHA-256 and found it matches the checkpoint identity in `backend/runs/held_out_segmentation/metrics/results.json`; no model was loaded.

The 13 categories in `domain/value_objects/garment_attributes.py` are short/long sleeve top, short/long sleeve outwear, vest, sling, shorts, trousers, skirt, short/long sleeve dress, vest dress and sling dress. Top/outerwear/bottom/dress roles and layering indexes are deterministic mappings, not separate learned predictions.

`cv/canonicalization/yolo_model.py` uses confidence 0.25 and source-space retina masks. `GarmentPipeline.process` rejects unknown classes, invalid confidence and boxes, clips boxes and drops empty masks. `mask_processor.py` resizes to source space, thresholds at 0.5, applies 5×5 closing then opening. `cropper.py` tightly bounds mask pixels. The crop is a transparent PNG plus source-sized mask; an aspect-preserving padded 512×512 working image supports attribute extraction. `segmentation_standardisation.py` separately places observed alpha content within 448 pixels on a transparent 512 canvas: this deterministic baseline is not VTOFF and cannot reconstruct occlusion.

`cv/extraction/color_analyzer.py` uses masked OpenCV k-means, up to five clusters and 4,096 sampled pixels, fixed seed; leading cluster is primary hex, clusters over 5% are retained and leading coverage over 60% indicates dominant. Mean Lab a+b thresholds ±10 produce warm/cool/neutral. These are approximate and sensitive to lighting, texture and segmentation. Base fit, style and material are unset for review. Optional Fashionpedia-trained heads in `attribute_embedding_adapter.py` can suggest pattern, silhouette/fit, neckline and sleeve length; these are suggestions, not authenticated owner declarations. Bottom categories suppress neckline and sleeve suggestions. Material and style are not established as inferred facts.

Optional pretrained `google/siglip-base-patch16-512` uses white alpha compositing, aspect padding and 512-pixel preparation to create finite L2-normalised 768-dimensional embeddings. It checks pinned local assets and returns unavailable if disabled, missing or optional inference fails. Vectors are stored with processing items and garments; storage alone does not prove that the active recommender uses vector similarity. Inspect `infrastructure/persistence/vector_repository.py` and the active recommendation path before claiming that.

**PARTIAL / PLACEHOLDER.** `vtoff_adapter.py` can run local TryOffDiff standardisation with a segmentation fallback. Reconstructed details may be wrong; crop, mask, mirror, VTOFF and preferred-media provenance are kept separately by the orchestrator. See `backend/models/vtoff/README.md`, `setup_vtoff.py` and `docs/GARMENT_WORKFLOW_HANDOFF.md`. Missing assets, occlusion, poor masks, class confidence and unsupported input limit the flow. A CPU fallback is not AI accuracy evidence.

## 6. Student 1: wardrobe management

**IMPLEMENTED IN CODE.** `processing_jobs` reference owner and source media; `processing_items` hold category, confidence, box, crop/mask/preferred media, review state, attributes and optional embedding. Confirmed `garments` have a unique optional processing-item reference, owner, profile association, category, name, selected media, status, favourite and optional embedding. Multiple wardrobe profiles exist. Inventory has account-scoped aspects and profile-scoped workflows; do not claim universal profile isolation. See `postgresql_repository.py`, `review_service.py`, `wardrobe_service.py` and `confirmed_garment_query_adapter.py`.

`wardrobe_routes.py` exposes browsing, editing, archival, dependencies and outfit CRUD; UI provides search, sort, category/favourite and outfit filters. Bytes are in configured protected local storage and metadata in SQLite. `media_path_for_owner` checks user and available status, returning 404 for absent or foreign media. Authentication uses `current_user_id` and profile dependencies. Archival and historic records may remain; physical erasure is not established. Runtime and cross-account isolation were not re-tested here.

## 7. Student 1: outfit visualisation

**IMPLEMENTED IN CODE.** `docs/VTON_HANDOFF.md` and `visualisation_plan.py` describe local CatVTON, Stable Diffusion 1.5 inpainting, VAE and DensePose/SCHP masking. Prepare resolves an owner-validated saved outfit or recommendation; submission snapshots ordered garment and person media. Person and garment images are fitted to 768×1024, with garment alpha composited on white. CatVTON takes one garment per pass; sequential passes use each result as the next input. Eleven top/bottom/dress classes map to upper/lower/overall; both outerwear classes are rejected. Defaults include 50 steps, guidance 2.5, seed 42, queue limit eight (`config.py`). GPU BF16, compatible Torch/CUDA and native dependencies are expected for production inference. Runtime integration does not prove student training.

Jobs have progress, cancellation and error handling. Development copy output is labelled and is not synthesis evidence. Group try-on uses YOLO person masks, selects up to two people, applies outfits sequentially and protects overlap/foreground, per `docs/group-try-on.md` and `group_vton_pipeline.py`; it requires production CatVTON. Occlusion, masks, seams, clipping and unsupported layering limit output. It is a visual preview, not physical fit measurement.

**IMPLEMENTED AND VERIFIED — historic smoke only.** `docs/VTON_HANDOFF.md` reports one real upper-body smoke run, 66.528 s inference and 5,271,428,096 bytes peak allocated VRAM on an RTX 5060 Laptop GPU; `storage/verification/vton/smoke/results.json` exists. This was not rerun and does not verify group quality. That older handoff says DressCode evaluation was blocked; later `docs/GARMENT_WORKFLOW_HANDOFF.md` reports a 30-sample paired run and `storage/verification/vton/dresscode_paired_evaluation/results.json` exists. Inspect its status, metrics, provenance and licence before citation; the two dated records are not interchangeable.
## 8. Datasets and model development

| Dataset / model | Evidence and status | Remaining uncertainty |
|---|---|---|
| DeepFashion2 / YOLOv8s-seg | **IMPLEMENTED AND VERIFIED, bounded:** `backend/scripts/convert_deepfashion2_to_yolo.py` converts train/validation polygons, maps 13 IDs to zero-based classes, chooses longest polygon and filters invalid coordinates and polygons. `backend/runs/train-8/args.yaml` records pretrained `yolov8s-seg.pt`, 640 image size, batch 16 and 50 configured epochs; `results.csv` has 50 epoch rows, final elapsed field 168898. `backend/runs/held_out_segmentation/metrics/results.json` records evaluation of `models/cv/best.pt` on validation, and its hash matches the current file. | Training split count, hardware, initial weight provenance, exact relationship of `train-8` output to current checkpoint and elapsed-field interpretation need confirmation. Validation is not an unseen final test. |
| SigLIP | **IMPLEMENTED IN CODE / recorded evaluation:** pretrained `google/siglip-base-patch16-512`, pinned by `attribute_embedding_adapter.py`, for local 768-D embeddings; `backend/runs/embeddings/results.json` reports 104 validation crops, eight per category. | Dataset independence from model selection; no student training established. |
| Fashionpedia heads | **IMPLEMENTED AND VERIFIED — training record only:** `backend/runs/fashionpedia_attribute_heads/training_results.json` records 2,000 steps, frozen SigLIP encoder and validation not used in training; `step2000.pt` exists. Preparation and training scripts are in `backend/scripts/`. | Training counts, split, parameters, ownership and held-out performance require full artifacts. |
| TryOffDiff / VITON-HD / DressCode | **IMPLEMENTED IN CODE / recorded artifacts:** pretrained TryOffDiff, SigLIP and VAE setup via `setup_vtoff.py`; paired evaluation scripts and results under `storage/verification/vtoff/`. | Verify actual result status, sample count, metrics and licensing. No student training established. |
| CatVTON / DressCode | **IMPLEMENTED IN CODE / historic smoke:** pretrained CatVTON with SD1.5/VAE and DensePose/SCHP; see `setup_vton.py` and `docs/VTON_HANDOFF.md`. `train_catvton_attention_dresscode.py` and `runs/catvton_dresscode_attention/` indicate experiments, not proof those weights are active. | Experiment completion, ownership and evaluation need confirmation. Documented current runtime uses original mix checkpoint. |
| NLP / compatibility fixtures | **PARTIAL / PLACEHOLDER:** `backend/tests/fixtures/nlp_evaluation.v1.json`, `final_recommendation_evaluation.v1.json` and `docs/COMPATIBILITY_EVIDENCE_READINESS.md` describe controlled fixtures and an empty review collection. | Independent raters and representative unseen fashion evaluation not established. |

`backend/datasets/README.md` and `backend/runs/README.md` describe ignored local assets, but this working copy contains local artifacts. Statements about what ships in Git do not imply absence locally. Do not redistribute datasets or private images without appropriate rights.

## 9. Evaluation and testing

**No application tests or GPU inference were executed during this review.** Existing test and script files were inspected; some use fixtures/mocks and some may write data or call dependencies. Their existence is not proof that production passes.

| Result | Dataset, scope and evidence | Interpretation |
|---|---|---|
| Box precision **0.69808**, recall **0.76992**, mAP@0.5 **0.75311**, mAP@0.5:0.95 **0.64548**; mask precision **0.67847**, recall **0.76169**, mAP@0.5 **0.73242**, mAP@0.5:0.95 **0.55956** | Recorded `backend/runs/held_out_segmentation/metrics/results.json`; checkpoint hash matches current file; DeepFashion2 validation, 32,153 images, 49,523 converted instances | **IMPLEMENTED AND VERIFIED — recorded evaluation, not rerun.** AP summarises precision/recall across confidence; mAP averages class AP at stated IoU thresholds. Validation may have informed development, so do not call this an independent unseen test. Short-sleeve outerwear mask mAP@0.5 **0.18036** with 132 instances illustrates imbalance. Recorded inference **4.875 ms/image** is evaluation timing, not end-to-end user latency. |
| Epoch 50 box mAP@0.5 **0.74877**, mask mAP@0.5 **0.72824** | `backend/runs/train-8/results.csv` and `args.yaml`; configured validation | Recorded training-run validation, not final test; checkpoint lineage unproven. |
| Top-1 category retrieval **47.115%**, macro F1 **46.592%**, precision@5 **0.26346**, reciprocal rank **0.60113** | `backend/runs/embeddings/results.json`; 104 stratified ground-truth DeepFashion2 validation crops, leave-one-out SigLIP retrieval | **IMPLEMENTED AND VERIFIED — bounded recorded experiment.** Precision@5 is same-category fraction among five retrieved; reciprocal rank rewards an early first match. It does not measure recommendation fashion quality. Mean encoder latency **0.03008 s**, peak **251,142,656 bytes**, RTX 5060 Laptop GPU; not end-to-end latency. |
| Temperature accuracy **89.74%**, macro F1 **87.48%**; coarse colour accuracy **35.90%**, macro F1 **13.48%**; dominance accuracy **38.46%**, macro F1 **38.10%** | `docs/GARMENT_WORKFLOW_HANDOFF.md` reports 39 prediction-hidden, single-reviewer DeepFashion2 labels | **PARTIAL / PLACEHOLDER — historical report:** independently inspect label protocol and primary results before citing. Colour/dominance are weak. |
| 50-step VTON smoke **66.528 s**, peak **5,271,428,096 bytes** | One upper-body example; `docs/VTON_HANDOFF.md` and `storage/verification/vton/smoke/results.json` | **IMPLEMENTED AND VERIFIED — recorded narrow smoke**; no sample-average or physical-fit claim. |
| Local CPU handover | `docs/HANDOVER_VERIFICATION.md`: browser/API paths, 56 unique focused backend cases after correction of three initial fixture errors, TypeScript and four frontend checks | **IMPLEMENTED AND VERIFIED — historical scoped checks.** CPU adapters are substitutes, not GPU quality certification. |
| Latency acceptance | `docs/FINAL_NFR_PERFORMANCE_ACCEPTANCE.md` reports 35/35 bounded synthetic browser observations under 5 s, maximum 3.471 s | **PARTIAL / PLACEHOLDER:** source explicitly leaves NFR-02 formally open; bounded samples do not establish realistic concurrent production performance. |

Other evidence entry points include `backend/tests/test_workflow.py`, `test_vton_contracts.py`, `test_o2_evaluation_scripts.py`, `frontend/tests/virtual-try-on.spec.ts`, `frontend/tests/phase5f/` and `docs/REPORT_TRACEABILITY.md`. Requirement acceptance in those documents is scoped and dated; reconcile it against the original report and underlying results. Independent user-study respondent counts and final UAT are **NOT FOUND / UNKNOWN** in material examined. Do not equate synthetic fixtures with real-world accuracy or deterministic mask-centering with generative quality.

## 10. Database and data design

**IMPLEMENTED IN CODE.** The local SQLite schema and additive migrations are in `backend/app/infrastructure/persistence/postgresql_repository.py` and `recommendation_migrations.py`; installation migration states can differ. PostgreSQL reference schemas (`backend/migrations/001_initial_schema.sql` etc.) use different singular table names and pgvector support. SQLite stores optional embeddings as JSON text; PostgreSQL/pgvector evidence does not prove that local SQLite uses pgvector.

```mermaid
erDiagram
 USERS ||--o{ WARDROBE_PROFILES : owns
 USERS ||--o{ MEDIA_ASSETS : owns
 USERS ||--o{ PROCESSING_JOBS : submits
 PROCESSING_JOBS ||--o{ PROCESSING_ITEMS : contains
 PROCESSING_ITEMS o|--o| GARMENTS : confirms
 USERS ||--o{ GARMENTS : owns
 USERS ||--o{ OUTFITS : owns
 OUTFITS ||--o{ OUTFIT_ITEMS : contains
 GARMENTS ||--o{ OUTFIT_ITEMS : referenced
 NLP_CHATS o|--o{ RECOMMENDATIONS : produces
 RECOMMENDATIONS ||--o{ RECOMMENDATION_ITEMS : contains
 USERS ||--o{ PERSON_IMAGES : owns
 PERSON_IMAGES ||--o{ VISUALISATIONS : used_for
 VISUALISATIONS ||--o{ VISUALISATION_ITEMS : snapshots
```

`users.id`, job/item/garment/outfit/person/visualisation IDs are text primary keys. `outfit_items` and `visualisation_items` have composite keys. Media IDs connect source, crop, mask, preferred and output files. Recommendation, chat and snapshots preserve provenance; group visualisations store detection and assignment JSON. Some apparent relations are checked in application code rather than declared SQLite foreign keys. Some fields are API or JSON data, not dedicated columns. Check the actual schema before finalising the ERD.

## 11. APIs and interfaces

All paths have `/api/v1` prefix; all are **IMPLEMENTED IN CODE**, runtime unverified in this inspection. Register/login and health are public; the others inject bearer user identity, with profile selection where applicable. Consult route and domain schemas for exact request and response fields.

| Method and endpoint | Purpose / main data | Backend and UI |
|---|---|---|
| POST `/account/register`, `/account/login`; GET/PATCH `/account/profile`; POST `/account/logout` | Credentials/profile → session or profile; logout revokes session | `account_routes.py`; `app/auth/`, `app/profile/` |
| GET/POST `/account/wardrobe-profiles` | List/create wearer profiles | `account_routes.py`; profile UI |
| POST `/processing/jobs`; GET `/processing/jobs/{job_id}` | Multipart image → queued job; poll status/candidates | `garment_processing_routes.py`; `app/extract/` |
| POST `/processing/jobs/{job_id}/review`, `/confirm`, `/cancel` | Review decisions, confirm garments, cancel | Same route; `app/extract/results/` |
| GET `/wardrobe/garments`; PATCH/DELETE `/wardrobe/garments/{garment_id}` | Search/list; edit/archive; dependency preview route available | `wardrobe_routes.py`; `app/wardrobe/`. Item GET was not found in the route listing. |
| GET/POST `/wardrobe/outfits`; PATCH/DELETE `/wardrobe/outfits/{outfit_id}` | List/create/edit/archive outfits | `wardrobe_routes.py`; wardrobe UI |
| POST `/recommendations`, `/recommendations/homepage`; GET `/recommendations` | Bounded request/homepage → recommendation or refusal | `recommendation_routes.py`; assistant/homepage components |
| POST `/recommendations/{recommendation_id}/save-as-outfit` | Eligible recommendation → saved outfit | `recommendation_routes.py`; restrictions apply to mixed mode |
| GET `/chats`, `/chats/{chat_id}` | Search/list/read history | `chat_history_routes.py`; `app/history/` |
| POST `/media/person-images`; GET `/media/{media_id}` | Owner image upload and protected retrieval | `media_routes.py`; try-on UI |
| POST `/visualisations/prepare`, POST `/visualisations`, GET `/visualisations/{visualisation_id}` | Resolve source, queue with person, poll result | `visualisation_routes.py`; `app/try-on/` |
| POST `/visualisations/groups/detect`, POST/GET `/visualisations/groups/{identifier}` | Detect people, submit assignments, poll | Same route; `app/try-on/group/` |
| GET `/visualisations/history`, DELETE `/visualisations/history/{kind}/{identifier}`; GET `/activity` | History/hide; ongoing and recent work | `visualisation_routes.py`, `activity_routes.py`; activity and try-on history |

## 12. Project structure and traceability

```text
README.md                           current local Windows setup and limits
docs/                               contracts, handovers, audits and historic decisions
frontend/app/                       authentication, wardrobe, extraction, assistant, history, try-on
frontend/components/; lib/api.ts    reusable UI and API client
frontend/tests/                     Playwright and focused frontend checks
backend/app/api/                    FastAPI routers
backend/app/application/            processing, NLP, recommendations, wardrobe, visualisation
backend/app/domain/                 entities, policies and value objects
backend/app/infrastructure/         SQLite, protected media, AI adapters, configuration
backend/app/shared_contracts/       subsystem query and visualisation boundaries
backend/models/                     tracked CV weights and model setup locations
backend/scripts/                    conversion, setup, training, evaluation, audit scripts
backend/tests/                      backend tests and fixture data
backend/migrations/                 PostgreSQL/pgvector reference migrations
backend/runs/                       locally present experiment artifacts; generally ignored
storage/verification/               locally present evidence, potentially private
scripts/                            Windows setup and launcher
assets/development/                 portable snapshot and media, not inspected as personal records
```

Traceability: upload/review = `app/extract/` → `garment_processing_routes.py` → `garment_processing_orchestrator.py` → YOLO/SigLIP adapters → `processing_jobs/items`, with `test_workflow.py`; wardrobe = `app/wardrobe/` → `wardrobe_routes.py`/`wardrobe_service.py` → garments/outfits; recommendation = `OutfitAssistant.tsx` → `recommendation_routes.py` → `application/nlp` and `application/recommendation` → confirmed garment query and recommendation tables; try-on = `app/try-on/` → `visualisation_routes.py` → visualisation services → CatVTON → visualisation/media tables, with `test_vton_contracts.py`. These tests are trace links, not newly confirmed passes.

`docs/FYP_CONTEXT.md` is earlier specification, not a final implementation report. `docs/VTON_HANDOFF.md` contains an older DressCode blocker; later material reports paired evidence. The `ai-services` training output path is historical. `docs/REPORT_TRACEABILITY.md` and `docs/FINAL_SHARED_ACCEPTANCE_REQUIREMENT_MATRIX.md` are starting points for requirement-to-test mapping, subject to reconciliation with the original report. Numerous phase documents are historical decisions, not automatically current policy. Compare `README.txt` and older handovers before classifying them as obsolete.

## 13. Report-writing material

A provisional software-engineering structure, subject to the official institutional template:

1. Introduction: problem, audience, scope and objectives; confirm formal title and Project 1 baseline.
2. Background: independently source and cite DeepFashion2, YOLO, SigLIP, TryOffDiff, CatVTON, metrics and prior work; repository names are not complete academic citations.
3. Requirements and methodology: reconcile functional/non-functional IDs, decisions, iteration, privacy and roles with the original report. `docs/FYP_CONTEXT.md`, `REPORT_TRACEABILITY.md` and audits are secondary evidence.
4. Design: current architecture, SQLite schema, state transitions and shared contracts; present PostgreSQL as a separate reference/deployment path.
5. Implementation: emphasise Student 1's confirmed work on upload, segmentation, attributes, review, wardrobe and visualisation; identify shared account/UI/storage and Student 2 integration without assuming authorship.
6. Testing and evaluation: show data sources, exact splits, selection, metrics, environment, recorded results and failures. Distinguish validation from test, synthetic from real and model quality from functional tests. Reconcile requirement matrices with primary evidence.
7. Discussion: imbalance, weak colour suggestions, model/hardware dependencies, missing media, image quality versus fit, scope and independent validation. Suggest future work only where grounded in actual gaps.
8. Conclusion: summarise evidenced deliverables and limitations, without unsupported user satisfaction or success claims.

Potential figures: verified architecture/ER diagrams, job state diagram, annotated segmentation/crop/review, wardrobe/search, recommendation boundary, try-on flow and labelled examples, class-wise validation chart and test traceability. Use consented or synthetic material and check dataset/model licences. Obtain the official template and Project 1 report separately; neither was identified here.

## 14. Data for other Project 2 deliverables

**IMPLEMENTED IN CODE:** an abstract or poster can describe a web wardrobe prototype, image-based garment extraction and review, inventory, bounded recommendations and optional local virtual try-on. Candidate keywords: digital wardrobe, garment segmentation, YOLO, computer vision, outfit recommendation, natural language processing, virtual try-on, human-in-the-loop review. Include quantitative claims only with dataset, split and scope; verify attribution. A user-study outcome is not established. Source submission should follow institutional rules, include dependency manifests and licences, and exclude credentials, private media/databases and unlicensed datasets; confirm redistribution rights for weights and vendor code. No final abstract or poster is drafted with unverified claims.

## 15. Questions for the students

1. What are the exact approved title, AURA expansion, student IDs, programme/course, supervisor and submission date? Can you supply the Project 1 report, official template and supervisor feedback?
2. Which CV training, conversion, head training, VTOFF/VTON, wardrobe, profile, UI, integration and testing tasks did each student perform individually or jointly? Who authored the current checkpoint and each evaluation?
3. Is current `best.pt` the selected `train-8` output? What were actual train/validation/test counts, hardware, selection criteria and any untouched test set? Are original logs and dataset licences available?
4. What were Fashionpedia head splits, counts, parameters, evaluation and ownership? Were CatVTON fine-tuning experiments completed, and which weights were approved for final use?
5. Which VITON-HD/DressCode and other local results are final, authorised and publishable? Supply audited metrics, sample counts, failure annotations and licences; clarify closure of the earlier DressCode blocker.
6. Was independent UAT, usability or fashion-quality evaluation performed? Provide participants, consent, instrument, protocol, results and approved criteria.
7. Which configuration and machine represent the final submission: CPU substitutes or real GPU inference? Were end-to-end, load, cross-browser and accessibility tests performed beyond existing records?
8. Are missing historic media references relevant to the demonstration? Which screenshots and example images may be used with permission?
9. Which changes from Project 1 were approved, particularly SQLite versus PostgreSQL, architecture, auto-admission, bounded conversation, group try-on and supported categories?

## 16. Review manifest

- Inspection: 30 November 2026 in user timezone. Branch `main`, commit `822a0c682fa81936e049125c85c18812e76df9dc`.
- Before this handover, the working tree contained untracked files under `tmp/` and a vendored `__pycache__/`; no tracked modifications were shown. Git reported access denied for two temporary directories, so enumeration is incomplete. Those files were not attributed or changed.
- Inspected root README, selected historical and current handovers, FastAPI route inventory, SQLite and PostgreSQL schema sources, processing pipeline, mask/crop/colour/embedding/model adapters, media validation, CV conversion, selected training/evaluation artifacts, frontend paths, test inventory and recent Git history. Large vendored trees, every test, every phase document, every result and private media/database records were not exhaustively read; follow cited evidence for deeper report work.
- Read-only commands: `Get-Content`, `Get-ChildItem`, `rg --files`, targeted `rg`, `git status`, `git branch`, `git rev-parse`, `git log`, `git shortlog`, `Get-FileHash` and a Python JSON reader. An attempted Python JSON summary failed with a syntax error and made no changes. No installation, download, application startup, database query, test or inference was performed.
- Limitations: two temporary directories denied enumeration; secret environment values and private image contents were not read. External services, GPU readiness, current database contents and all model assets were not tested. Some evidence is local-only or excluded from submission.
- Key uncertainties: historic PostgreSQL/`ai-services` design versus current SQLite/backend layout; older DressCode blocker versus later paired run; Git-excluded artifacts versus local ignored results; fallback versus genuine inference; formal NFR-02 still open despite bounded passing observations; training lineage and individual ownership unresolved; validation is not an unseen final test.
