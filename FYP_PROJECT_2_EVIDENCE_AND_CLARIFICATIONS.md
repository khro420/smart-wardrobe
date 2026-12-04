# Project 2 evidence and clarifications — Smart Wardrobe / AURA

Inspected 30 November 2026 (Asia/Kuala Lumpur). This supplements, and does not change, `FYP_PROJECT_2_DOCUMENTATION_HANDOVER.md`. The current source, recorded artifacts and documents have distinct evidentiary value. **CONFIRMED FROM CURRENT CODE** means the implementation is present, not that it was run successfully. **CONFIRMED FROM AN EXISTING RECORDED RESULT** means the artifact reports the specified run and outcome, not that it was reproduced now. **CONFIRMED FROM DOCUMENTATION ONLY** refers to an unindependently verified statement. **INDICATED BUT NOT CONFIRMED** is a plausible interpretation needing confirmation. **NOT FOUND / CANNOT VERIFY** means the evidence examined does not settle the matter. These labels apply to each table row or paragraph they prefix.

## 1. Executive summary: findings and corrections

1. **CONFIRMED FROM CURRENT CODE:** the first handover's claim that current VTON rejects both outerwear classes is wrong. `backend/app/domain/value_objects/visualisation_plan.py:5` maps all 13 classes including both outwear classes, and `:69` and `:93` order layers and combine a base top and outerwear. Older `docs/VTON_HANDOFF.md` describes an earlier 11-class contract. Current behaviour is code evidence, not proof of real-model quality.
2. **CONFIRMED FROM AN EXISTING RECORDED RESULT:** `backend/runs/o1/browser-workflow.json` records a browser workflow on 10 October 2026 with real YOLO upload, three candidates, review, save and wardrobe actions. The first handover discussed only the CPU browser check and should have included this narrower real-model journey. It is not evidence of current end-to-end GPU try-on.
3. **CONFIRMED FROM AN EXISTING RECORDED RESULT:** CatVTON attention-only fine-tuning reached an experimental checkpoint recording 1,000 steps; its evaluation and original model each have 30 DressCode paired cases. The experiment is not the active runtime and does not establish ownership or physical fit.
4. **CONFIRMED FROM AN EXISTING RECORDED RESULT:** completed TryOffDiff VITON-HD and DressCode paired evaluations and Fashionpedia head evaluations exist. Their small samples, exact splits and failures are below.
5. **CONFIRMED FROM CURRENT CODE:** local persistence wiring imports the module named `postgresql_repository`, but that module uses `sqlite3`; PostgreSQL SQL files are a separate schema. Vectors are persisted, while the traced recommendation and wardrobe-search paths do not call a vector similarity engine.
6. **NOT FOUND / CANNOT VERIFY:** final demonstration configuration, individual authorship, YOLO checkpoint origin, independently conducted UAT and supervisor approval of design changes remain unresolved. These are not inferred from paths or commit names.

## 2. Current configuration and feature-status table

| Component | Current implementation and status | Dependencies / evidence / uncertainty |
|---|---|---|
| Frontend | **CONFIRMED FROM CURRENT CODE:** Next.js/React application, same-origin API proxy and pages in `frontend/app/` | `frontend/package.json`, `next.config.ts`, `lib/api.ts`; final browser/device not established. |
| Backend | **CONFIRMED FROM CURRENT CODE:** FastAPI modular monolith, routes mounted by `backend/app/main.py:45` | `backend/requirements*.txt`; locally launched by `scripts/Start-Windows.ps1`. |
| Database | **CONFIRMED FROM CURRENT CODE:** `main.py:15` initialises `postgresql_repository.py`; `workflow_runtime.py:25` binds its `connection`; `postgresql_repository.py` calls `sqlite3.connect(DATABASE_PATH)`. | `SMART_WARDROBE_DATABASE`, `SMART_WARDROBE_DATA_DIR`; no runtime PostgreSQL switch established. `backend/migrations/` and `backend/deployment/` are separate PostgreSQL/pgvector artifacts. |
| Files | **CONFIRMED FROM CURRENT CODE:** local protected media, opaque IDs and owner check | `protected_media_store.py:31,61,80`, configurable data directory. File existence and actual installed media not checked. |
| Segmentation | **CONFIRMED FROM CURRENT CODE:** `YoloGarmentAdapter` loads `models/cv/best.pt` in production when present; development mode or missing file selects a single unclassified fallback | `garment_segmentation_adapter.py:13,31,66`; Ultralytics/segmentation checkpoint. Existence does not prove successful inference now. |
| Attributes / vectors | **CONFIRMED FROM CURRENT CODE:** OpenCV colour and rule-based class/role; optional local frozen SigLIP and Fashionpedia heads | `cv/extraction/attributes.py`, `attribute_embedding_adapter.py:33,74,110,184`. Development or disabled/missing model and unavailable configured CUDA can return unavailable embeddings. Heads depend on encoder, selector and file. |
| Try-off | **CONFIRMED FROM CURRENT CODE:** TryOffDiff v2 local generation is optional; crop retained as default and fallback | `vtoff_adapter.py:20`, `tryoffdiff_runtime.py:26`; manifest, dependencies and configured device required; category and confidence gate. |
| Try-on | **CONFIRMED FROM CURRENT CODE:** original local CatVTON mix runtime; development adapter copies fitted person image and labels output development; production auto with missing manifest returns unavailable | `vton_adapter.py:15,48`, `catvton_runtime.py:16,119`, `config.py`; compatible CUDA/BF16/native libraries and pinned assets needed. |
| Group try-on | **CONFIRMED FROM CURRENT CODE:** YOLOv8s-seg person detection and one/two assignments, compositing with CatVTON | `group_person_detection.py:22,33`, `group_vton_pipeline.py:36`; development-copy adapter cannot provide required real group generation. |
| NLP / recommendation | **CONFIRMED FROM CURRENT CODE:** backend service builds bounded requests, policies, eligibility, scoring and history; local semantic component is optional/configured | `workflow_runtime.py:43,113,117`, `app/development/mixed_wardrobe/semantic_model.py`; README describes enabled portable setup. The default factories can disable assistant/homepage; final settings were not read. |

**CONFIRMED FROM CURRENT CODE:** `scripts/Setup-Windows.ps1` defaults to CPU and chooses CPU requirements; GPU mode uses `backend/requirements.txt`; model downloads require explicit `-DownloadModels`. `backend/scripts/configure_portable_development.py:30` writes generated settings and, for GPU mode, sets `SMART_WARDROBE_AI_MODE`, `SMART_WARDROBE_VTOFF_ENABLED`, `SMART_WARDROBE_VTON_ENABLED`, `SMART_WARDROBE_EMBEDDING_ENABLED` and `SMART_WARDROBE_FASHIONPEDIA_ATTRIBUTES_ENABLED`. Device/model selectors include `SMART_WARDROBE_VTOFF_DEVICE`, `SMART_WARDROBE_VTON_DEVICE`, `SMART_WARDROBE_EMBEDDING_DEVICE`, and corresponding `*_MODEL_DIR` names (`config.py`). CPU versus GPU package selection is not by itself proof of the mode in an existing installation: the configurator merges prior settings. No private `.env` values were read. README provides CPU handover and an optional actual-GPU path; **NOT FOUND / CANNOT VERIFY:** which is the intended assessed configuration.

**CONFIRMED FROM CURRENT CODE:** model downloaders in `backend/scripts/setup_vtoff.py`, `setup_vton.py`, `setup_semantic_nlp.py` access external model repositories during setup; inference code uses local assets. No paid external API dependency was found in the traced core garment/try-on paths. This is not an audit of every optional dependency.

**CONFIRMED FROM CURRENT CODE:** `garment_processing_orchestrator.py:147` stores an embedding with each processing item, and `wardrobe_service.py:99` materialises garment representation. `vector_repository.py` validates and formats vectors but the search of `application/recommendation/`, `api/wardrobe_routes.py` and persistence usages found no vector similarity call in active recommendation or wardrobe text-search paths. Attribute suggestions derived from the same encoder can feed review; this is distinct from using vector nearest-neighbour retrieval. Experimental retrieval uses `scripts/evaluate_visual_embeddings.py`.

## 3. Individual/shared responsibility evidence

User-provided responsibilities are authoritative as stated context, not proof of the author of each file. Git author indicates a recorded change, not exclusive intellectual ownership; renamed and broad commits, merges, ignored artifacts and possible AI-assisted work complicate attribution. Dates below are Git commit dates.

| Area / produced work | Evidence and attribution | Confirmation needed |
|---|---|---|
| DeepFashion2 conversion and YOLO | **INDICATED BUT NOT CONFIRMED:** `git log --follow` attributes current conversion script to `9f733ff` (2026-09-06, `khorh`) and `e8fae20` (2026-06-20, `khorh`, subject “yolov8 done”). Conversion code and run files exist. | Did Khor prepare the actual data and run training? Who chose checkpoint? |
| Segmentation, post-processing, colour | **INDICATED BUT NOT CONFIRMED:** pipeline history includes `973036c` (2026-06-21), `6cdeffc` (2026-06-25), `9f733ff` (2026-09-06), all `khorh`, and `c9a9cfa` (2026-11-11, `weiping1201`). | Who authored algorithms, refinements, tests and shared integration? |
| SigLIP and Fashionpedia | **INDICATED BUT NOT CONFIRMED:** training script history includes `e717f5f` (2026-10-11, `khorh`); ignored run artifacts identify no operator. | Who prepared labels, trained/evaluated heads and integrated encoder? |
| TryOffDiff / CatVTON | **INDICATED BUT NOT CONFIRMED:** source and GPU results exist; broad `9f733ff` and `e717f5f` commits by `khorh` include subsystem work. | Who designed, integrated and ran each evaluation? |
| CatVTON fine-tuning | **INDICATED BUT NOT CONFIRMED:** training script introduced in `e717f5f` by `khorh`; experimental local run records no human operator. | Who performed the run, selected data and reviewed outputs? |
| Group try-on | **INDICATED BUT NOT CONFIRMED:** `64a7b29` (2026-11-14, `khorh`) adds group feature; `90e6114` (2026-11-18, `weiping1201`) includes integration. | Which parts and testing were shared? |
| Wardrobe, profiles, screens | **INDICATED BUT NOT CONFIRMED:** `a69d95b` (2026-10-30, `khorh`) mentions profiles; `fda4f43` (2026-11-19, `khorh`) review/isolation; broad UI integration across both authors. | Which pages, UX and implementation did each create? |
| NLP and recommendations | **INDICATED BUT NOT CONFIRMED:** `c9a9cfa` (2026-11-11) and `55f9367` (2026-11-19) by `weiping1201` describe assistant/semantic work; user assigns workstream to Chong Wei Ping. | Detailed authorship and any shared code? |
| Auth, DB, media, deployment, tests, screenshots, docs | **INDICATED BUT NOT CONFIRMED:** shared infrastructure and history from both authors; `90e6114` includes portable handover; `64a7b29` group/demo. Local generated evidence is not Git-attributed. | Who designed, implemented, ran and documented each check? Was outside assistance used? |

## 4. Model training and dataset evidence

### DeepFashion2 / YOLO

**CONFIRMED FROM CURRENT CODE:** `backend/scripts/convert_deepfashion2_to_yolo.py:14` maps source categories 1–13 to YOLO classes 0–12. In order: short sleeve top, long sleeve top, short sleeve outwear, long sleeve outwear, vest, sling, shorts, trousers, skirt, short sleeve dress, long sleeve dress, vest dress, sling dress. It reads train and validation images/annotations, selects the polygon with the largest coordinate-list length, filters polygons with fewer than three points, more than 400 coordinates, area over 75% of image or out-of-range normalised coordinates, then emits normalised labels. The largest by number of points is not necessarily largest by area. No test conversion is executed by this script.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `backend/runs/held_out_segmentation/metrics/results.json` records DeepFashion2 validation conversion: 32,153 images/annotations/label files, 49,523 emitted instances and 1,812 empty labels. Class counts sum to the reported instance count. Source dataset is named DeepFashion2; original upstream version, actual training count and untouched test evaluation are **NOT FOUND / CANNOT VERIFY** from these records.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `backend/runs/train-8/args.yaml` records task=segment, model=`yolov8s-seg.pt`, pretrained=true, epochs=50, batch=16, imgsz=640, optimizer=auto, seed=0, validation enabled and device=null (not an actual hardware identity). `results.csv` contains rows 1–50; final `time` is 168898, consistent with a cumulative seconds field under normal Ultralytics conventions but its unit/version was not independently established here. Training parameters are recorded, not a recovered exact invocation or independent proof of hardware. `backend/runs/archive/train` through `train-7` and `runs/segment/train/args.yaml` show multiple configurations/artifacts, not necessarily completed comparable runs. Best checkpoint selection is **NOT FOUND / CANNOT VERIFY**. Training validation can affect model selection; do not call it an untouched unseen test.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** the evaluation manifest identifies `models/cv/best.pt`; the prior review independently calculated the file SHA-256 and matched it to this manifest. Run-8 checkpoint weights were not found in its run directory during this follow-up, so **NOT FOUND / CANNOT VERIFY:** `best.pt` is the best output of that run. The validation evaluation uses the matched current checkpoint; the training CSV does not prove which checkpoint now ships.

| Metric | Value | Dataset/split, sample | Model/checkpoint and artifact | Limitations |
|---|---:|---|---|---|
| Box precision / recall / mAP50 / mAP50–95 | 0.69808 / 0.76992 / 0.75311 / 0.64548 | DeepFashion2 validation, 32,153 images, 49,523 instances | Current `best.pt` identified by hash; `backend/runs/held_out_segmentation/metrics/results.json` | Recorded, not rerun; not independent test. |
| Mask precision / recall / mAP50 / mAP50–95 | 0.67847 / 0.76169 / 0.73242 / 0.55956 | Same | Same | As above. Short-sleeve outerwear mask mAP50 0.18036, 132 instances; long-sleeve outerwear 0.42665, 1,904 instances. |
| Box / mask mAP50 | 0.74877 / 0.72824 | Epoch 50 recorded validation; sample count not established by CSV | `backend/runs/train-8/results.csv` | Run checkpoint lineage not established; not an independent test. |

### SigLIP and Fashionpedia

**CONFIRMED FROM CURRENT CODE:** `attribute_embedding_adapter.py:25` pins `google/siglip-base-patch16-512`; alpha is composited on white, aspect-padded to 512 with bicubic resizing, features L2-normalised to 768 finite values and optionally stored. The optional head checkpoint defaults to `backend/runs/fashionpedia_attribute_heads/step2000.pt` (`config.py`), not the separate coarse-head experiment. It is loaded only if the SigLIP adapter is active, the feature selector is not disabled, and the file is present. Heads are LayerNorm plus linear classifiers; argmax and softmax probability are reported without an acceptance threshold in this adapter (`attribute_embedding_adapter.py:110–153`). Pattern and silhouette feed review suggestions; neckline/sleeve become tags; no guarantee of accuracy or automatic owner confirmation.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `backend/runs/embeddings/results.json` reports 104 ground-truth polygon crops from DeepFashion2 validation, fixed seed and eight per 13 classes; leave-one-out same-category retrieval: top-1 0.4711538462, macro F1 0.4659154194, precision@5 0.2634615385 and first-match reciprocal rank 0.6011273225. Precision@5 measures same-class fraction among five results; reciprocal rank is inverse rank of first same-class result. RTX 5060 Laptop GPU/CUDA 12.8; mean encoder latency 0.030079 s, peak 251,142,656 bytes. Small development retrieval, not recommendation-quality evidence.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `storage/verification/fashionpedia_attributes/fashionpedia_training_manifest.json` records official train annotation source with 45,623 images, 333,401 instances, 294 attributes and 131,320 field-labelled rows: pattern 68,503, sleeve length 41,347, silhouette 15,781, neckline 5,689. Vocabulary counts 24/4/25/25 respectively. Rows may reuse instances, so do not call them unique garments. It reports validation excluded. `backend/runs/fashionpedia_attribute_heads/training_results.json` records 2,000 steps and frozen encoder. `train_fashionpedia_attribute_heads.py:29–55` defaults batch 8, learning rate 0.001, AdamW weight decay 0.0001, seed 20261010, field-balanced weighted sampling with replacement and cross-entropy. Defaults are not proof that every value was used in that run; run-level parameters beyond steps were not recorded in the summary.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `backend/runs/fashionpedia_attributes/results.json` records 120 field observations, 30 per field on official Fashionpedia validation, using the fine-grained `step2000.pt` heads: pattern accuracy 0.20 / macro F1 0.11061; neckline 0.43333 / 0.31601; sleeve length 0.50 / 0.30853; silhouette 0.26667 / 0.08098. The audit records 1,158 validation images and 8,781 instances; the evaluation is a small selected sample, not all instances. `backend/runs/fashionpedia_coarse_attributes/results.json` separately records 30 per field for coarse neckline 0.86667, pattern 0.56667 and sleeve 0.70 accuracy; this uses a different checkpoint and must not be presented as the active fine-head result. Ownership is unknown.
## 5. Try-off and try-on evidence

### TryOffDiff virtual try-off

**CONFIRMED FROM CURRENT CODE:** `tryoffdiff_runtime.py:26–40` pins pretrained `rizavelioglu/tryoffdiff`, revision `89228bb8768c3bb5d27826dad72d384df8b5fc18`, file `tryoffdiffv2_multi.pth`, class TryOffDiffv2. The 13 categories map to three labels: upper including outwear, lower and dress. The adapter uses the original source image as conditioning (not the segmentation crop), pads to square with edge pixels and resizes to 512 (`tryoffdiff_runtime.py:76`; `vtoff_adapter.py:62`). `vtoff_adapter.py:17–98` requires category support and segmentation confidence at least 0.50, and falls back to the observed crop when disabled, manifest unavailable, category/threshold unsupported or inference fails. It stores generated output separately with model/settings metadata and warns it may invent hidden details; the crop stays selected until explicit review. Defaults are 50 steps, guidance 2.5, seed 42 (`config.py`). Local assets, SigLIP, VAE, scheduler and suitable configured device/dependencies are needed. No custom TryOffDiff training by a student was found.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `backend/runs/vtoff/paired_evaluation/results.json` reports complete, no errors, 30 fixed-seed VITON-HD cleaned paired **test** upper-body examples selected from 1,990; 42 duplicate filenames excluded in dataset audit. TryOffDiff v2 pinned model, CUDA, 20 steps/guidance 2.0/seed 42: mean SSIM **0.819222**, LPIPS **0.299661**, DISTS **0.255651**; mean latency **9.05347 s** on RTX 5060 Laptop GPU. Segmentation baseline available for only 29/30: its means SSIM 0.747473, LPIPS 0.422095, DISTS 0.255556; paired generated wins 27/29 SSIM, 26/29 LPIPS, 16/29 DISTS. Twelve manually labelled failures report changed details including patterns and text. The comparisons are bounded; differing denominators must be stated. SSIM is structural image similarity (higher typically better); LPIPS and DISTS are perceptual distances (lower typically better), not physical identity or fidelity guarantees.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `backend/runs/vtoff/dresscode_paired_evaluation/results.json` reports complete/no errors on officially licensed DressCode paired test manifests, 30 selected from 5,400, 10 each upper/lower/dress, seed 20260906, model above, 50 steps/guidance 2.5/seed 42. Means: generated SSIM **0.855103**, LPIPS **0.171461**, DISTS **0.187958**; 30-case segmentation baseline 0.783538 / 0.308839 / 0.247560. Twelve failure labels completed; garment shape, detail and colour can change. Mean latency 28.2355 s, peak 2,267,453,440 bytes on RTX 5060 Laptop GPU. FID/KID were calculated on only 30 and the result itself warns they are unstable: do not present as a full-test benchmark. These paired audits are useful if dataset permission and experimental provenance are confirmed; neither establishes general real-world accuracy.

### CatVTON, experiments and group try-on

**CONFIRMED FROM CURRENT CODE:** `catvton_runtime.py:16,74,119` loads pinned original `CatVTON-mix@2969fcf85fe6` through manifest-validated assets; the production runtime does not select the separate experimental attention checkpoint. The service freezes source/person/garment references, rechecks ownership and current membership, then builds render steps (`outfit_visualisation_service.py:115–175`). `visualisation_plan.py:69–115` orders base upper/dress before lower before outerwear, preserving saved item order within rank; base top plus outerwear is composited into a single upper conditioning image using `vton_preprocessing.py:72`. Remaining render steps run sequentially. Thus neither “saved order always” nor “one pass per original garment” is accurate. All 13 mapped categories include outerwear; combinations still face validation and model limitations.

Person photos are EXIF-normalised and prepared to 768×1024; garment alpha is composited on white and fitted, with DensePose/SCHP automatic masks. Default 50 steps, guidance 2.5, seed 42, BF16; outputs are validated PNGs, media is owner-protected, queue default eight and cancellation is conditional (`config.py`, `vton_preprocessing.py`, `outfit_visualisation_service.py:40,102,203`). Interrupted queued/processing work is failed on restart; cancellation does not pre-empt a GPU call already running. Development mode returns a marked fitted copy, not a generated try-on (`vton_adapter.py:15`).

**CONFIRMED FROM CURRENT CODE:** group detection uses local `models/cv/yolov8s-seg.pt`, 0.35 confidence and source-space masks (`group_person_detection.py:22–65`). People are ordered left-to-right, overlapping-person and foreground-object pixels protected; one or two distinct people may be assigned outfits (`group_visualisation_service.py:46`, `group_vton_pipeline.py:36`). Ambiguous overlap remaining in masks can fail; crop padding and inward feathering reduce seams but do not guarantee natural results. Group use requires a real CatVTON adapter. Avoid interpreting screenshot filenames as formal tests.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `storage/verification/vton/smoke/results.json` records completion 2026-09-06, one VITON-HD paired upper example, CatVTON mix, 768×1024 BF16, 50 steps/guidance 2.5/seed 42 on RTX 5060 Laptop GPU/CUDA 12.8; inference **66.527592 s**, total wall **101.597917 s**, peak allocated **5,271,428,096 bytes**. This is a model smoke test, not a complete browser journey or timing guarantee.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `storage/verification/vton/dresscode_paired_evaluation/results.json`, completed 2026-10-11, status complete/errors empty, records original mix checkpoint, no experimental attention checkpoint, 30 DressCode paired test samples, 10 per group, 768×1024 BF16, 50 steps/guidance 2.5/seed 42. Mean SSIM **0.911984**, LPIPS **0.071607**, DISTS **0.076459**; mean SSIM upper 0.919024, lower 0.923104, dresses 0.893825. Twelve failure labels are complete, including changed drape, garment structure and print. Its 11.822-second `runtime.wall_time_seconds` is the evaluator wall field and should not be reported as mean generation latency without verifying cached-output behaviour. The older `docs/VTON_HANDOFF.md` was written when the evaluation was blocked; this later artifact records a completed small run. Neither metric quality nor one-image smoke establishes sizing or fit.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `storage/verification/finetuning/dresscode_split_manifest.json` records 47,624 training, 768 validation and 5,400 official paired-test records, zero train/validation ID overlap and no paired-test examples used for training. `backend/runs/catvton_dresscode_attention/step1000/results.json` records a feasible resumed 1,000-step attention-only experiment, 384×512, LR 1e-5, seed 20261010, 49,574,080 trainable parameters; checkpoint `step1000/attention_experiment.pt` exists. `chunk_runner_results.json` records the final six 100-step chunks from step 400 to 1,000 completed on 2026-10-10. The script uses AdamW and random training records, `train_catvton_attention_dresscode.py:50–58,88–152`; the result describes feasibility, not a completed production training programme.

**CONFIRMED FROM AN EXISTING RECORDED RESULT:** `storage/verification/finetuning/vton_step1000/results.json` evaluates the experimental attention checkpoint on 30 DressCode paired test cases: SSIM **0.912669**, LPIPS **0.072792**, DISTS **0.078157**, with 12 labelled failures. Original run above reports 0.911984 / 0.071607 / 0.076459. Similar scope and settings do not alone prove identical sample IDs or statistical improvement; experimental LPIPS/DISTS are numerically worse while SSIM is slightly higher. Run-to-run comparisons, selection and reviewer independence require verification. **NOT FOUND / CANNOT VERIFY:** who trained or evaluated it, and whether it was approved for final reporting. Active application still loads original mix.

## 6. Tests and evaluation matrix

No test was executed in this inspection. Test artifact existence and documentation are separately classified below; actual expected values and statuses not present in an artifact are **UNKNOWN**, not filled in by inference.

| Test / requirement | Approach, environment and count | Expected → recorded outcome | Status, evidence and limit |
|---|---|---|---|
| O1 browser workflow | Real YOLO, browser on localhost; 9 check descriptions, three candidates; completed 2026-10-10 | Registration, upload/review, save one, wardrobe/outfit operations, archive safety, invalid upload → artifact lists completed checks, zero page errors/image warnings | **CONFIRMED FROM AN EXISTING RECORDED RESULT**, `backend/runs/o1/browser-workflow.json`. This records a specific prior workflow, no proof all models or all users work. |
| O1 backend | Audit reports 50 tests, 0 failures/errors/skips | Pass expected → 50/50 reported | **CONFIRMED FROM AN EXISTING RECORDED RESULT**, `backend/runs/o1/requirements-audit.json`; individual test IDs/environment should be recovered from original test report before a full test-case table. |
| O1 capacity | Isolated synthetic database: 500 garments, 1,000 outfits, 2,000 associations, 10 timings per API query | Correct collection counts → audit says passed, SQLite integrity ok | **CONFIRMED FROM AN EXISTING RECORDED RESULT**, `backend/runs/o1/capacity.json`; not production concurrent-load or actual private wardrobe evidence. |
| Portable clean handover | Windows clean CPU setup; selected browser and APIs | 53 passed and 3 setup errors, then corrected fixture isolation and 3 targeted passes; 56 unique cases satisfy the combined report | **CONFIRMED FROM DOCUMENTATION ONLY**, `docs/HANDOVER_VERIFICATION.md`. It is not one uninterrupted 56/56 run. Uses development substitutes, no model-accuracy claim. |
| Auth / cross-owner / logout | Tests and acceptance cases refer to owner-bound APIs, forged/stale refs and session revocation | Correct refusal and isolation expected; specific individual counts **UNKNOWN** | **CONFIRMED FROM DOCUMENTATION ONLY**, `docs/FINAL_SHARED_ACCEPTANCE_REQUIREMENT_MATRIX.md`, `docs/DURABLE_LOGOUT_IMPLEMENTATION_VERIFICATION.md`; verify underlying dated artifacts before reproducing a pass table. |
| Processing / visualisation lifecycle | `backend/tests/test_workflow.py`, `test_vton_contracts.py`, group unit tests | Job state, validation and cancel handling; individual recorded outcomes **UNKNOWN** | **CONFIRMED FROM CURRENT CODE** (tests exist). Group documentation explicitly says CPU compositing tests mock generator. |
| NLP / recommendation / frontend | `frontend/tests/phase5f/`, backend NLP fixtures and acceptance matrix | Bounded requests, rejection, ranking, history and browser rendering; exact per-test results **UNKNOWN** | **CONFIRMED FROM CURRENT CODE**; `docs/HANDOVER_VERIFICATION.md` records selected API/browser examples but not every case or independent quality. |
| Segmentation and attributes | DeepFashion2 validation, current checkpoint, 32,153 images / 49,523 converted instances; 39 manually labelled colour crops | Results in section 4 and `backend/runs/attributes/results.json` | **CONFIRMED FROM AN EXISTING RECORDED RESULT**. Colour reviewer is one implementation auditor, predictions hidden; no independent UAT. |
| Embeddings/Fashionpedia/VTOFF/VTON | Recorded experiments in sections 4–5 | Exact values and sample counts above | **CONFIRMED FROM AN EXISTING RECORDED RESULT**; small paired/validation samples, not physical fit or user satisfaction. |
| NFR-02 recommendation latency | 7 principal cells × 5 browser observations = 35, plus 7 HTTP comparisons; separate 2 diagnostic cells × 5 browser plus 2 HTTP. Windows 11, local SQLite, Chromium headless, synthetic 256px images, one interaction at a time | Correct response within 5 s → 35/35 principal browser observations, max 3.471 s; diagnostics separate | **CONFIRMED FROM DOCUMENTATION ONLY**, `docs/FINAL_NFR_PERFORMANCE_ACCEPTANCE.md:35–55,118–120,178–200,346–365`. Formal acceptance remains open because deployment baseline, workload and supervisor acceptance were not approved; diagnostic policy-unavailable/insufficient responses do not prove unavailable functionality. No concurrency/real photo/cold-storage guarantee. |
| Accessibility / UAT / security | Code includes labels and focus, and documentation describes partial checks | Universal accessibility, user satisfaction and penetration-test outcomes **UNKNOWN** | **NOT FOUND / CANNOT VERIFY:** no independent participant counts, completed questionnaires, consented study or formal fashion-quality ratings identified in examined materials. `docs/COMPATIBILITY_EVIDENCE_READINESS.md` has an empty collection; it is not a study. A single reviewer colour audit and owner UAT readiness notes are not independent participant UAT. |

Concrete tabular report cases can use the nine described O1 checks in `backend/runs/o1/browser-workflow.json` and seven NFR-02 cells in `docs/FINAL_NFR_PERFORMANCE_ACCEPTANCE.md:185–197`. Record step-level expected/actual, user, browser build and exact timestamp as **UNKNOWN** when the artifact does not provide them. `docs/FINAL_RECOMMENDATION_VALIDITY_EVALUATION.md` and the requirement matrix supply further scoped review pointers, not a substitute for original logs.
## 7. Requirements and Project 1 design changes

The original report and official Project 2 template were not found in this review; `docs/FYP_CONTEXT.md` and requirements matrices quote or paraphrase it and are secondary evidence. Numbering from different workstreams must not be combined uncritically. No supervisor sign-off for specific changes was found. **NOT FOUND / CANNOT VERIFY:** whether the following apparent changes were formally approved or accurately reflect every original requirement.

| Requirement / design item | Earlier recorded intention | Current implementation and status | Evidence / approval needed |
|---|---|---|---|
| O1 FR-01–05, FR-10–24, FR-37–39, AIR-01–02 | Garment understanding and wardrobe | **CONFIRMED FROM CURRENT CODE:** upload, segmentation, review, inventory and lifecycle exist. **CONFIRMED FROM AN EXISTING RECORDED RESULT:** O1 audit reports 25/25 mapped groups, 50 backend tests and a browser workflow, scoped to the run. | `docs/GARMENT_WORKFLOW_HANDOFF.md`, `backend/runs/o1/requirements-audit.json`. Check original wording, cases and approval. |
| VTOFF AIR-03–05 / embeddings | Image standardisation, attributes and representation | **CONFIRMED FROM CURRENT CODE:** optional real models and fallbacks; **CONFIRMED FROM AN EXISTING RECORDED RESULT:** small evaluations in sections 4–5. | `backend/runs/o2/requirements-audit.json` and result JSON. Model quality and acceptance thresholds need supervisor review. |
| Visualisation FR-25–39 / AIR-06–07 | Try-on and lifecycle | **CONFIRMED FROM CURRENT CODE:** current 13-category render planner, local CatVTON, queue and review. **CONFIRMED FROM AN EXISTING RECORDED RESULT:** single smoke and small paired results; no physical-fit claim. | `visualisation_plan.py`, `backend/runs/o3/requirements-audit.json`. Old VTON handoff's 11-class restriction is outdated; approval unknown. |
| Recommendation FR-HR / FR-OA / history | Confirmed garments, bounded requests and persisted responses | **CONFIRMED FROM CURRENT CODE:** policies and contracts exist; enabled bundle affects behaviour. | `docs/FINAL_SHARED_ACCEPTANCE_REQUIREMENT_MATRIX.md`, `workflow_runtime.py`. Trace each ID before claiming universal compliance. |
| Database and service boundary | `docs/FYP_CONTEXT.md` records PostgreSQL/pgvector and three-tier design | **CONFIRMED FROM CURRENT CODE:** local SQLite modular monolith; separate PostgreSQL migrations and historical `ai-services` references. | `main.py`, `workflow_runtime.py`, `postgresql_repository.py`, `backend/migrations/`. Obtain actual earlier report and sign-off. |
| Conversation and scope | Earlier context describes single request, one result and no follow-up clarification | **CONFIRMED FROM CURRENT CODE:** bounded assistant plus optional continuation and contextual profiles; exact active mode depends on configuration. | README, `recommendation_routes.py`, `workflow_runtime.py`; confirm which extension and scope supervisor approved. |
| NFR-01/02/03 | Logged deadlines under approved baseline | **CONFIRMED FROM DOCUMENTATION ONLY:** bounded local observations meet numerical bounds but formal acceptance is open; particularly NFR-02 lacks approved deployment baseline. | `docs/FINAL_NFR_PERFORMANCE_ACCEPTANCE.md`; obtain official test plan and approval. |
| Accessibility / compatibility NFR-16–19 | Responsive, keyboard, zoom, browser targets in `docs/REPORT_TRACEABILITY.md` | **CONFIRMED FROM DOCUMENTATION ONLY:** document marks comprehensive retained evidence unverified; individual UI controls exist. | Supply formal accessibility and browser test evidence before claiming completion. |

## 8. Current database, architecture and draft diagrams

### Data and access design

**CONFIRMED FROM CURRENT CODE:** `backend/app/infrastructure/persistence/postgresql_repository.py:18–115` defines SQLite `users`, `wardrobe_profiles`, `media_assets`, `processing_jobs`, `processing_items`, `garments`, `outfits`, `outfit_items`, `user_preferences`, `nlp_chats`, `recommendations`, `recommendation_items`, `person_images`, `visualisations`, `visualisation_items` and `group_visualisations`; additive fields/migrations follow. IDs are text primary keys; join tables have composite keys. Rows contain status, created/updated times, owner/profile identifiers and JSON fields; processing items carry category/confidence, box and crop/mask/VTOFF references, garments carry selected media and optional vector, visualisations reference source and person/output plus ordered snapshots.

SQLite enables `PRAGMA foreign_keys=ON` on each repository connection, but only declared foreign keys are enforced. Examples: `wardrobe_profiles.user_id → users.id`, `processing_items.job_id → processing_jobs.id`, `outfit_items` → outfits and garments; many schema columns such as `processing_jobs.user_id`, garment owner/media and recommendation links are text without declared SQLite FK in base schema. Services additionally enforce ownership, status and references (`outfit_identifier_validator.py`, `protected_media_store.py:80`). PostgreSQL migrations have different declared relationships and table names; do not copy their ERD as the actual SQLite design. Verify all relations against additive migration source before presenting as a complete physical ERD.

**CONFIRMED FROM CURRENT CODE:** `security.py:26–83` implements salted scrypt password verification and signed, expiring bearer tokens; `current_user_id` checks revocation, and `session_revocation_store.py` persists logout revocation. Protected media is resolved using user ID/status and a stored opaque key. These mechanisms do not establish HTTPS deployment, full security review or zero vulnerabilities. Do not include secrets or password hashes in a report.

**CONFIRMED FROM CURRENT CODE:** processing status is `queued → processing → review_required → completed` after confirmation, with `failed` on errors/restart and `cancelled` from queued/processing/review_required (`processing_job_service.py:29,74,82`, `garment_processing_orchestrator.py`, `wardrobe_service.py:232`). Review decisions are item state separate from job state. Visualisation uses queued/processing/completed/failed/cancelled; group adds draft (`outfit_visualisation_service.py:40–68,102–225`, `group_visualisation_service.py:46–65`). Exact behaviour for every racing transition remains unverified.

### Draft diagrams — source-backed, for human review

**CONFIRMED FROM CURRENT CODE:** architecture below abstracts optional and configured paths; no deployment/network topology beyond local launcher is verified.

```mermaid
flowchart LR
 B[Browser Next.js] -->|same-origin API proxy| F[FastAPI]
 F --> P[Garment workflow]
 F --> W[Wardrobe]
 F --> R[Bounded NLP and recommendation]
 F --> V[Visualisation]
 P --> Y[YOLO or fallback]
 P --> S[SigLIP / TryOffDiff optional]
 V --> C[CatVTON or unavailable / development copy]
 R -->|confirmed garment query| W
 R -->|source reference| V
 P --> D[(SQLite)]
 W --> D
 R --> D
 V --> D
 P --> M[Owner-checked local media]
 V --> M
```

**CONFIRMED FROM CURRENT CODE:** garment workflow; the automatic admission path is configuration and policy dependent.

```mermaid
flowchart TD
 A[Upload JPEG or PNG] --> B[Validate bytes, dimensions, decode, orientation]
 B --> C[Protected source and queued job]
 C --> D[YOLO or development adapter]
 D -->|no detections / failure| E[Failed]
 D --> F[Mask cleanup and crop]
 F --> G[Colour / optional embeddings and attributes]
 F --> H[Optional TryOffDiff alternative]
 G --> I[Candidates awaiting review]
 H --> I
 I --> J[Accept, edit, reject, select image]
 J --> K[Confirm owner wardrobe garments]
```

**CONFIRMED FROM CURRENT CODE:** VTON flow; group flow has its own detected-person masks and one/two assignments.

```mermaid
flowchart TD
 A[Outfit or recommendation reference] --> B[Resolve ownership and garment media]
 B --> C[Select owner person image]
 C --> D[Snapshot and queue]
 D --> E[Revalidate source and image]
 E --> F[Order and compose render steps]
 F --> G[Local CatVTON passes or labelled fallback / unavailable]
 G --> H[Validate output and store protected media]
 H --> I[Result and history]
```

**CONFIRMED FROM CURRENT CODE:** core conceptual ERD; arrows show logical relations, not an assertion that every link is an enforced SQLite foreign key.

```mermaid
erDiagram
 USER ||--o{ PROFILE : owns
 USER ||--o{ MEDIA : owns
 USER ||--o{ JOB : submits
 JOB ||--o{ PROCESSING_ITEM : contains
 PROCESSING_ITEM o|--o| GARMENT : confirms
 USER ||--o{ GARMENT : owns
 USER ||--o{ OUTFIT : owns
 OUTFIT ||--o{ OUTFIT_ITEM : contains
 GARMENT ||--o{ OUTFIT_ITEM : included
 USER ||--o{ CHAT : owns
 CHAT o|--o{ RECOMMENDATION : generates
 RECOMMENDATION ||--o{ RECOMMENDATION_ITEM : contains
 USER ||--o{ PERSON_IMAGE : owns
 PERSON_IMAGE ||--o{ VISUALISATION : supplies
 VISUALISATION ||--o{ VISUALISATION_ITEM : snapshots
```

**CONFIRMED FROM CURRENT CODE:** processing state sketch; cancellation and restart paths require conditional transitions and item decisions are omitted for clarity.

```mermaid
stateDiagram-v2
 [*] --> queued
 queued --> processing
 processing --> review_required
 review_required --> completed: confirm
 queued --> cancelled
 processing --> cancelled
 review_required --> cancelled
 queued --> failed: interrupted
 processing --> failed: error or interrupted
```

## 9. Implementation evidence for Chapter 5

Use brief excerpts after confirming the report's permitted snippet length and actual individual ownership. **CONFIRMED FROM CURRENT CODE:** the following starting points demonstrate project engineering around pretrained models, not training by the student.

| Suggested section / snippet location | What the snippet demonstrates |
|---|---|
| Input validation: `backend/app/infrastructure/media/protected_media_store.py:31` | MIME and signature checks, decoding, size limits, EXIF handling and normalisation before storage. |
| Segmentation: `backend/app/infrastructure/ai/cv/canonicalization/yolo_model.py:10`, `cv/pipeline.py:60` | Segmentation task, threshold, mask/box validation and observed crop production. |
| Mask and crop: `cv/canonicalization/mask_processor.py:5`, `cropper.py:5` | Source-space threshold, morphology and tight bounds; not learned enhancement. |
| Colour: `cv/extraction/color_analyzer.py:24` | Masked k-means palette and deterministic approximation; discuss limitations. |
| Optional embeddings: `attribute_embedding_adapter.py:33,127` | White padding, finite normalised 768-D vector and optional review suggestions. |
| Try-off review safety: `vtoff_adapter.py:20,54,84` | Confidence gate, fallback, synthetic reconstruction warning and observed crop default. |
| Job lifecycle: `application/garment_processing/garment_processing_orchestrator.py:27,128` | Conditional state changes, candidate records and failure handling. |
| Confirmation/access: `application/wardrobe/wardrobe_service.py:191,236`; `protected_media_store.py:80` | Persistent linkage and owner-scoped media validation. |
| Try-on orchestration: `domain/value_objects/visualisation_plan.py:69,93`; `application/visualisation/outfit_visualisation_service.py:115` | Deliberate ordering, layered upper condition and snapshot revalidation. |
| Group protection: `infrastructure/ai/group_person_detection.py:33`; `group_vton_pipeline.py:36` | Segmentation, overlap/object protection and constrained compositing. |

Use synthetic or authorised screenshots of login, source upload, detection review and crop versus reconstructed alternative, wardrobe/search, outfit builder, try-on source and progress, result/history and group assignment. Capture actual environment and model status separately. Windows-specific setup and optional explicit GPU downloads are documented in `README.md`, `scripts/Setup-Windows.ps1`, and model README files. Non-secret limits and defaults are in `config.py`; do not copy `.env` values. A genuine contribution beyond a pretrained model may be integration, preprocessing, guarded review, provenance, ownership, orchestration, evaluation or failure handling **only once the student's role in that work is confirmed**.

## 10. Evidence for abstract, keywords, poster and source submission

**CONFIRMED FROM CURRENT CODE:** the project addresses digitising owned garments, supporting selection from a wardrobe and visualising outfits through a browser application. Candidate abstract methods: segmentation, colour/optional visual representations, reviewable wardrobe records, bounded recommendation/NLP and optional local generative preview. Outcomes can cite selected recorded metrics from sections 4–6 with split, sample and limitations; do not claim that users saved time or were satisfied without evidence. Project title, final configuration, precise ownership and institutional abstract format remain missing.

Candidate five keywords, subject to the final title: **digital wardrobe; garment segmentation; outfit recommendation; natural language processing; virtual try-on**. Poster: state problem and objectives as approved by the students; show architecture and current screenshot with model/fallback label; use recorded validation and 30-sample paired results only with context; separate Student 1 CV/wardrobe/visualisation and Student 2 recommendation/NLP workstreams, marking shared integration pending confirmation. Do not use private or licensed images without permission.

**CONFIRMED FROM CURRENT CODE:** source submission candidates include `backend/app`, `frontend/app`, components and libraries, dependency manifests/lockfiles, relevant migrations, scripts, tests and README. Runtime YOLO expects `backend/models/cv/best.pt`; group detection expects `yolov8s-seg.pt`; optional heads and large third-party model assets depend on selectors. Model downloaders, pinned revisions and model READMEs describe preparation, but asset presence/licensing must be checked on the submission machine. `README.md` identifies TryOffDiff and CatVTON restrictions; include applicable upstream notices, review licences and institutional rules. Exclude private `.env` files, secrets, user databases, media, private logs, generated caches and unlicensed datasets from any package. No package, deletion or transfer was performed.

## 11. Corrections to the first handover

| Original claim | Correction / supporting evidence | Confidence |
|---|---|---|
| “Eleven top/bottom/dress classes … both outerwear classes are rejected” and “ordered layers … each output as the next input.” | Current `visualisation_plan.py:5,69–115` includes 13 classes including outerwear; rendering sorts by category/role rank, and a base upper plus outerwear is composed into one condition (`vton_preprocessing.py:72`; `outfit_visualisation_service.py:157`). Older `docs/VTON_HANDOFF.md` reflects an earlier contract. | **CONFIRMED FROM CURRENT CODE**; real-world accuracy and full end-to-end behaviour not verified. |
| Real YOLO end-to-end evidence was not identified; only CPU handover mentioned. | `backend/runs/o1/browser-workflow.json` explicitly records a 2026-10-10 browser upload/review/save using real YOLO and three candidates. It does not prove current configuration or GPU CatVTON end to end. | **CONFIRMED FROM AN EXISTING RECORDED RESULT.** |
| CatVTON experiment completion, output and evaluation unclear. | The 1,000-step experimental checkpoint, result and 30-case paired evaluation exist. It is an attention feasibility experiment and not the active runtime; ownership remains unclear. | **CONFIRMED FROM AN EXISTING RECORDED RESULT**, section 5. |
| Fashionpedia counts, splits and held-out performance needed full artifacts. | Local training manifest and validation result provide counts and 120 field observations; provenance and authorship still require confirmation. | **CONFIRMED FROM AN EXISTING RECORDED RESULT**, section 4. |
| Later DressCode metrics and status not examined. | Actual VTOFF and VTON results say complete and provide 30-sample paired measurements; dated prior blocker is superseded as a local recorded run, not proof of broad quality. | **CONFIRMED FROM AN EXISTING RECORDED RESULT**, section 5. |
| Colour metrics only cited through a handover. | `backend/runs/attributes/results.json` confirms the reported values, 39-sample split and single-reviewer protocol. | **CONFIRMED FROM AN EXISTING RECORDED RESULT.** |
| Embedding usage required further trace. | Current recommendation and wardrobe search code examined has no vector similarity call; vectors are persisted and encoder-derived attributes can be reviewed. This conclusion is scoped to traced code. | **CONFIRMED FROM CURRENT CODE.** |

## 12. Questions only the students or supervisor can answer

1. What is the exact approved title and AURA meaning, student IDs, programme, course code, supervisor, academic year, submission date and format?
2. Did Khor prepare DeepFashion2, train/select YOLO and run each evaluation? Is the current `best.pt` the output of `train-8`? Who trained the Fashionpedia heads and CatVTON attention experiment?
3. Who implemented and tested TryOffDiff, CatVTON, group try-on, wardrobe/profiles, each frontend, authentication, persistence, deployment and integration? Which work was joint or AI-assisted?
4. Which CPU/GPU configuration and assets are intended for final demonstration and source submission? Did a real end-to-end current-configuration GPU run occur?
5. Did independent UAT, usability, fashion judgement, consented questionnaires or security/accessibility testing occur outside these artifacts? Provide participants, instruments, raw/aggregated outcomes and approvals.
6. Were SQLite, model/category/flow changes, group try-on and recommendation scope approved by the supervisor? What is the accepted test baseline and performance criterion?
7. May the recorded datasets, figures, model weights and generated examples be used and redistributed under their licences and consent conditions?

## 13. Missing files or evidence to provide

- Project 1 report, approved Project 2 template, original requirement wording and supervisor feedback/sign-offs.
- YOLO full training command, framework/hardware logs, split counts, validation/checkpoint-selection records, `train-8` checkpoint provenance and any truly independent test results.
- Fashionpedia training invocation, label methodology and independently reviewed results; documentation identifying operators and contributions.
- Audited DressCode/VITON-HD data licence and evaluation selection, original/experimental model comparison on identical pairs, and external observations or user study evidence.
- Formal UAT, usability/accessibility, security, browser and load reports; final deployment configuration and actual GPU demonstration logs; approved screenshots and submission rules.

## 14. Inspection manifest

- Branch `main`, commit `822a0c682fa81936e049125c85c18812e76df9dc`, 30 November 2026. At start the existing handover and multiple temporary files were untracked; no tracked changes were shown. Two temporary directories denied enumeration. The requested new Markdown is the only file created in this follow-up; no prior handover was changed.
- Inspected prior handover, README, setup/configuration source, backend wiring and routes, SQLite schema and migration references, adapters and planners, training/evaluation scripts, selected local JSON/CSV/YAML artifacts in `backend/runs/` and `storage/verification/`, O1 browser/audit, Fashionpedia manifests, fine-tuning split/results, selected requirement/performance/security documents and Git history. A broad file-name search for report PDFs/DOCX did not identify a project report within the examined scope. Private image contents, database records, sensitive environment values and full licensed datasets were not read.
- Read-only commands actually run: PowerShell `Get-Content`, `Get-ChildItem`, `rg`, `git status/branch/rev-parse/log`, Python JSON summarisation. One PowerShell command using shell brace expansion failed with a parser error; an equivalent targeted search succeeded. No tests, model loading/inference, application startup, package installation, network access, database queries or external calls were performed. Previous-turn `Get-FileHash` checked the current YOLO checkpoint against the recorded evaluation identity; it was not repeated here.
- Limitations: not every historical file, test log, model file, optional recommendation profile or local dataset was inspected. Recorded result JSON was read, but no independent rerun or image-level audit occurred. Historical docs can be stale; results and timestamps are local records, not automatically supervisor acceptance.
