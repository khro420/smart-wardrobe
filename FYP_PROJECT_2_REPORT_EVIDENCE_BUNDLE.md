# Project 2 report evidence bundle

Inspection date: **30 November 2026**, Asia/Kuala Lumpur. Repository branch `main`, commit `822a0c682fa81936e049125c85c18812e76df9dc`. This document supplements the two earlier FYP handovers. It includes no database rows, personal images, credentials or secret configuration values. Statements distinguish **recorded result**, **current source**, **direct comparison** and **unknown**. Tests and inference were not rerun.

## 1. `train-8` configuration and checkpoint lineage

**Recorded configuration:** `backend/runs/train-8/args.yaml` is copied completely, with the historical absolute path shortened, in Appendix A. It records segmentation using `yolov8s-seg.pt`, 50 epochs, batch 16, 640-pixel input, pretrained weights, `optimizer: auto`, 8 workers, seed 0, deterministic mode and validation. `device: null` is an unspecified selection, not an actual hardware identity; `optimizer: auto` does not establish which optimizer was chosen. The 50 recorded rows in `results.csv` end at epoch 50 with `time=168898`; the unit is not independently recorded in the CSV. The exact training command, training hardware and training image/instance counts are not established. The checkpoint pickle contains a version field `8.4.70` and date `2026-06-20T09:23:40.494604` (timezone not stored); this is checkpoint metadata, not independently measured run environment.

**Direct safe metadata comparison:** inspected ZIP/pickle opcodes using `zipfile` and `pickletools`, without unpickling, importing model code or loading weights. Both `backend/models/cv/best.pt` and `last.pt` embed `name=train-8`, the historical `ai-services/runs/segment/train-8` save directory, `yolov8s-seg.pt`, 50 epochs, batch 16, image size 640 and the DeepFashion2 YOLO segmentation data path. Each embeds a 28-column × 50-row `train_results` table: **1,400/1,400 numeric cells match** the corresponding `backend/runs/train-8/results.csv` within 1e-6. This is strong evidence the shipped checkpoints and CSV share the recorded training history. The metadata also says `epoch=-1`, `best_fitness=None`; do not use it to identify the best epoch. The original run-directory checkpoint is not present, so there is **no direct checkpoint-to-checkpoint hash comparison or independently authenticated chain of custody**. Shared embedded metadata can be copied or altered; exact file origin is strongly indicated, not conclusively proved. Ask for the original `train-8/weights/best.pt`, training log and provenance to close the gap.

**Recorded evaluation:** `backend/runs/held_out_segmentation/metrics/results.json` names `backend/models/cv/best.pt`; the first review's SHA-256 check matched the current file. DeepFashion2 validation: 32,153 images, 49,523 converted instances; box mAP50 0.75311 and mask mAP50 0.73242. This validation split is not an independent unseen final test. `results.csv` epoch 50 has box mAP50 0.74877 and mask mAP50 0.72824; do not treat these as the separate evaluation's result or identify the best epoch from them.

## 2. Recorded O1 browser and backend tests

### Browser checks

**Recorded result:** `backend/runs/o1/browser-workflow.json` records completion `2026-10-10T09:58:54` without timezone, three YOLO candidates, no page errors and no image warnings. `backend/scripts/verify_browser_workflow.py` currently launches headless Microsoft Edge through Playwright, with 1440×1000 desktop and 390×844 mobile viewports. The script uses a DeepFashion2 validation image and a temporary test account; the result does not retain browser/Playwright version, OS, GPU, model hash or a per-step timestamp. Current script assertions are evidence of intended test logic, not independently preserved proof of the exact script revision executed. The JSON records nine checks rather than separate assertion transcripts.

| Recorded check | Expected from script / check description | Recorded actual |
|---|---|---|
| Register and receive authenticated browser session | Registration reaches homepage | Check recorded as completed; individual request/status not retained. |
| Real YOLO upload reaches review | At least two visible candidates | Three candidates recorded; individual detection correctness not established. |
| Accept one edited candidate | First accepted; another remains pending | Check recorded as completed. |
| Save only accepted candidate | One garment visible and edits survive reload | Check recorded as completed; exact values not independently recorded in JSON. |
| Garment management | Search/filter/sort, favourites and permitted edits work | Check recorded as completed; individual outcomes not enumerated. |
| Manual outfits | Create/edit/search/source filter and membership work | Check recorded as completed. |
| Archive safety | Dependency warning, blocked unsafe removal and confirmations | Check recorded as completed. |
| Save as outfit | Accepted candidates form outfit; repeat save prevented | Check recorded as completed. |
| Malformed upload | Invalid image returns HTTP 422 | Check recorded as completed; JSON does not separately capture the status. |

**50 backend test cases:** Appendix B lists all test names, source locations, expected behaviour as inferred from names/current test code, recorded JUnit result and duration. `backend/runs/o1/pytest.xml` reports **50 tests, zero failures/errors/skips**, 8.316 seconds, suite timestamp `2026-10-10T10:01:33.873035+08:00`. There are no individual timestamps, assertion values, test-output transcripts or environment properties in that JUnit file. It reports outcomes for that run, not a current pass. `backend/tests/test_workflow.py` sets temporary storage, development AI and development identity; `test_garment_workflow.py:1–65` uses synthetic detector and VTOFF stubs. Not every test has the same mocks. For each line, “pass” means no failure/error/skip element in JUnit; it does not record returned values. Current source may have changed since the run: notably `test_supported_category_contract_and_single_garment_boundary` no longer exists under that name. Do not substitute current assertions for verified historical assertions.

## 3. Original versus experimental CatVTON DressCode comparison

**Direct comparison of result records:** `storage/verification/vton/dresscode_paired_evaluation/results.json` and `storage/verification/finetuning/vton_step1000/results.json` each contain 30 unique records, identically ordered IDs, identical group assignments (10 upper, 10 lower, 10 dresses), identical recorded person/garment input hashes for all 30, identical sample seed 20260906 and identical generation configuration: 768×1024, 50 steps, guidance 2.5, generation seed 42, BF16 and preprocessing `catvton-crop-pad-automask-v1`. The recorded base model-manifest hashes match; the experiment additionally names its 1,000-step attention checkpoint. All 30 output hashes differ between arms. These checks compare recorded identifiers and hashes, not visual or statistical equivalence.

| Recorded evaluation | Completion | Mean SSIM ↑ | Mean LPIPS ↓ | Mean DISTS ↓ | Final evaluator wall field |
|---|---|---:|---:|---:|---:|
| Original mix | 2026-10-11 09:49:37 UTC | 0.91198435 | 0.07160656 | 0.07645930 | 11.822 s |
| Experimental attention step 1000 | 2026-10-10 04:09:08 UTC | 0.91266901 | 0.07279175 | 0.07815730 | 8.933 s |

Both results report complete and 12 reviewed failure labels. They are small paired-image reconstruction experiments, not a physical-fit or fashion-quality study. Similarity metrics do not establish statistical significance. The original application's runtime uses the original mix weights, not this experimental attention file (`backend/app/infrastructure/ai/catvton_runtime.py`).

**Cache provenance:** current `backend/scripts/evaluate_vton_paired.py:81–140` can reuse existing images when prior JSON has matching generation configuration and sample seed and the input/output file hashes match; it copies existing records including their original latency. It does **not** check the previous model version, model-manifest hash or attention-checkpoint hash before reuse. Reusing one output directory across models would therefore risk mislabelling cached results. These two results use separate output directories, but separate directories alone do not prove the earlier generation provenance.

All 30 currently present generated PNG files in each directory match their respective recorded output hashes. Their filesystem modification times are all earlier than the corresponding final result timestamp by at least 169 seconds for the experimental arm and 186,784 seconds for the original arm; the final wall fields are 8.933 and 11.822 seconds. The recorded individual generation latencies sum to approximately 1,948 s and 2,385 s respectively. Together with the current reuse code, this **strongly indicates that both final result-writing passes reused existing generated outputs**. It cannot prove the execution path for each record: there is no explicit cache-hit flag, and file timestamps and scripts can change. Treat per-image recorded latency as an earlier generation measurement, not the final-pass elapsed time. Before using the model comparison as authoritative, obtain the original generation logs and prior results and confirm each output directory was never reused across models.

## 4. Current non-secret configuration and availability

**Observed local configuration, not final-demo approval:** read only a strict allowlist of non-secret selectors from `backend/.env` on 30 November 2026. It sets `SMART_WARDROBE_AI_MODE=production`; `SMART_WARDROBE_VTOFF_ENABLED`, `SMART_WARDROBE_VTON_ENABLED`, `SMART_WARDROBE_EMBEDDING_ENABLED` and `SMART_WARDROBE_FASHIONPEDIA_ATTRIBUTES_ENABLED` are `auto`. Homepage and assistant are enabled; language profile is `conversational_language_v1`, context profile `general_context_v1`, bundle `context_18_v1` and context ranking `context_relevance_decision_v1`. No values for these five AI selectors were present in this inspection shell's process environment; a launched process can inherit different overrides. `backend/app/infrastructure/environment.py:12–28` loads `.env` using `os.environ.setdefault`, so real process environment takes precedence. The inspected `.env` does not establish a running process's actual settings or the supervisor-approved final demo.

**Defaults and fallbacks:** `backend/.env.example` documents CPU development with `SMART_WARDROBE_AI_MODE=development` and optional model features disabled; `Setup-Windows.ps1` defaults to CPU and GPU mode explicitly sets production/auto selectors. Production YOLO loads `backend/models/cv/best.pt` if present, else unclassified fallback; development selects fallback. Optional embedding returns unavailable if disabled/missing assets or configured CUDA unavailable. TryOffDiff retains the observed segmentation crop on disabled/unavailable/unsupported/low-confidence/failure and also keeps that crop selected after successful generation. Production CatVTON with absent manifest or disabled selector is unavailable; development mode returns a labelled copy, not inference. Group try-on needs real CatVTON. `config.py`, `garment_segmentation_adapter.py`, `attribute_embedding_adapter.py`, `vtoff_adapter.py`, `vton_adapter.py`.

**Read-only availability checks:** files present: YOLO `backend/models/cv/best.pt`, person detector `yolov8s-seg.pt`, `backend/runs/fashionpedia_attribute_heads/step2000.pt`, SigLIP weights and VTOFF/VTON manifests, plus semantic model config. All seven VTOFF and 15 VTON manifest-listed files exist and match their recorded byte sizes. This is **not** a content-hash verification, full model load or inference test. `nvidia-smi` reports NVIDIA GeForce RTX 5060 Laptop GPU, driver 596.21, 8151 MiB and compute capability 12.0. Driver detection does not prove the installed PyTorch can use CUDA/BF16, native extensions are compatible, the source-tree integrity check passes, or the application is running. README describes actual GPU inference as optional and CPU substitutes as development; ask the students which configuration is intended for final assessment.

## 5. Requirement mapping and source limitation

**The actual Project 1 reports were not found or inspected.** `docs/GARMENT_WORKFLOW_HANDOFF.md:111` refers to `RSW_KhorHuaSheng_Project 1.pdf`; `docs/FINAL_FYP_READINESS_AUDIT.md:22` refers to a separate Chong Wei Ping Project I report on another machine and a 155-row catalog. The repository contains secondary matrices and earlier documentation; those are not a direct requirement-by-requirement mapping against the original reports. Appendix C provides the **25 O1 IDs and audit acceptance statements** as an explicitly provisional secondary-source mapping. `docs/FINAL_SHARED_ACCEPTANCE_REQUIREMENT_MATRIX.md` and `docs/FINAL_FYP_READINESS_AUDIT.md` contain a separate recommendation/shared 155-item inventory; do not combine that numbering with Khor's O1 IDs or claim this bundle checked those original sentences. Provide both actual Project 1 reports and the applicable template to complete the requested authoritative mapping. Until then every original-report alignment and supervisor approval remains **unverified**.

O1 audit statuses are its historical scoped claims, not blanket current end-to-end certification. `FR-07–09` and `FR-06` are discussed in `docs/GARMENT_WORKFLOW_HANDOFF.md:118–121` but are not among the 25 O1 audit entries; embedding and generative paths are conditional, and current implementation differs from older documentation. `NFR-02` formal acceptance remains open per `docs/FINAL_NFR_PERFORMANCE_ACCEPTANCE.md`; complete accessibility and browser coverage are unverified. Do not label absent IDs as passed.

## 6. Concise code excerpts for the implementation chapter

The following are short excerpts of current source; select only those relevant to the student's confirmed contribution. Paths/line numbers are starting points, not a claim of who wrote them.

| Subject | Current location | Concise excerpt and purpose |
|---|---|---|
| Image validation | `backend/app/infrastructure/media/protected_media_store.py:31–46` | `if upload.content_type not in ALLOWED_CONTENT_TYPES:` and `payload = await upload.read(MAX_IMAGE_BYTES + 1)` enforce MIME and byte-bound input before decode. |
| Segmentation | `backend/app/infrastructure/ai/cv/canonicalization/yolo_model.py:14–17` | `return self.model(image_path, retina_masks=True, conf=0.25, verbose=False)` invokes the segmentation model with source-space masks and a threshold. |
| Review lifecycle | `backend/app/application/garment_processing/garment_processing_orchestrator.py:136–149` | Conditional update to `status='review_required'` precedes insertion of pending candidates; cancellation may win while inference is running. |
| Review decisions | `backend/app/application/garment_processing/review_service.py:74–84,155` | Owner/profile/job state are checked before candidate edits and review status updates. |
| Wardrobe persistence | `backend/app/application/wardrobe/wardrobe_service.py:191–236` | Candidate materialisation and job completion occur through the controlled confirmation path. Explain its transaction boundaries from source rather than pasting the entire SQL block. |
| Try-on planning | `backend/app/domain/value_objects/visualisation_plan.py:69–115` | `sorted(self.garments, key=lambda garment: (layer_rank(garment), garment.item_order))` orders layers; render steps can compose upper layers. |
| Try-on orchestration | `backend/app/application/visualisation/outfit_visualisation_service.py:135–175` | Source snapshots are revalidated, layered images composed, and adapter receives the resulting render steps. |

## 7. Original artifacts, screenshots and sharing restrictions

| Evidence | Original location | Sharing decision / limitation |
|---|---|---|
| YOLO run configuration, CSV, plots | `backend/runs/train-8/args.yaml`, `results.csv`, metric curves | Numeric plots may be redrawn from metrics with attribution and dataset split. Training/validation batch images and `labels.jpg` contain dataset imagery: **do not share without dataset and subject rights**. |
| Segmentation evaluation | `backend/runs/held_out_segmentation/metrics/results.json`, `storage/verification/segmentation/held_out_evaluation/` | Share aggregate metrics and provenance; failure sheets contain dataset imagery and require permission. Validation is not independent test. |
| O1 browser / backend | `backend/runs/o1/browser-workflow.json`, `pytest.xml`, `requirements-audit.json` | Redact generated account identifiers, absolute paths and local machine names if sharing; inspect logs before release. Screenshots in `storage/verification/o1/browser/` use a DeepFashion2 image per test script, so permission is **not established**. |
| VTOFF paired evaluations | `backend/runs/vtoff/paired_evaluation/results.json`, `backend/runs/vtoff/dresscode_paired_evaluation/results.json` | Numeric summaries can be cited with scope; input/generated/failure images may reveal dataset images and require dataset licence and image rights. |
| CatVTON original / experiment | two `storage/verification/.../results.json` paths in section 3 | Share summarised metrics only after provenance review; raw JSON contains local paths and image IDs. Failure sheets and generated images require DressCode permission and may include identifiable people. |
| Embeddings and attributes | `backend/runs/embeddings/results.json`, `backend/runs/attributes/results.json`, `backend/runs/fashionpedia_attributes/results.json` | Aggregate data and methods are usable after verification; check sample images, local paths and Fashionpedia terms before sharing raw files. |

**No screenshot is confirmed cleared for publication by this inspection.** Prefer newly captured synthetic or otherwise authorised demo images; check the whole screen for account details, filenames and private content. `backend/models/vtoff/README.md` describes TryOffDiff SSPL/research restrictions; `backend/models/vton/README.md` identifies CatVTON CC BY-NC-SA 4.0, Stable Diffusion OpenRAIL-M and VAE MIT. Check actual current upstream licences, DeepFashion2/Fashionpedia/VITON-HD/DressCode dataset agreements, Ultralytics AGPL terms and institutional distribution rules before copying weights, assets or images. This is a licensing checklist, not a legal clearance. No evidence is packaged or exported by this review.

## 8. Inspection manifest and remaining inputs

Read-only checks: Git status/branch/hash; `rg`, PowerShell file enumeration/content reads, `nvidia-smi` device query; Python standard-library parsing of XML/JSON/CSV/ZIP and `pickletools` disassembly (no pickle execution), comparison of embedded 1,400 cells, ID/config/hash comparison and hashing of 60 existing generated files. No tests, model inference, app startup, downloads, external APIs, model training, database reads or writes were performed. Git status noted untracked prior handovers and temporary files, with access denied in two temporary directories. The full Project 1 reports, original YOLO run checkpoint, exact O1 test environment and detailed generation/cache logs remain unavailable. The new report-evidence bundle is the only file created for this task.

## Appendix A. Full recorded train-8 configuration

The exact YAML content is reproduced except that the original absolute workspace prefix is replaced by a placeholder. Values marked `null` remain unspecified. Source: `backend/runs/train-8/args.yaml`.

```yaml
task: segment
mode: train
model: yolov8s-seg.pt
data: ../datasets/deepfashion2_yolo_seg/data.yaml
epochs: 50
time: null
patience: 100
batch: 16
imgsz: 640
save: true
save_period: -1
cache: false
device: null
workers: 8
project: null
name: train-8
exist_ok: false
pretrained: true
optimizer: auto
verbose: true
seed: 0
deterministic: true
single_cls: false
rect: false
cos_lr: false
close_mosaic: 10
resume: false
amp: true
fraction: 1.0
profile: false
freeze: null
multi_scale: 0.0
compile: false
overlap_mask: true
mask_ratio: 4
dropout: 0.0
val: true
split: val
save_json: false
conf: null
iou: 0.7
max_det: 300
half: false
dnn: false
plots: true
end2end: null
source: null
vid_stride: 1
stream_buffer: false
visualize: false
augment: false
agnostic_nms: false
classes: null
retina_masks: false
embed: null
show: false
save_frames: false
save_txt: false
save_conf: false
save_crop: false
show_labels: true
show_conf: true
show_boxes: true
line_width: null
format: torchscript
keras: false
optimize: false
int8: false
dynamic: false
simplify: true
opset: null
workspace: null
nms: false
lr0: 0.01
lrf: 0.01
momentum: 0.937
weight_decay: 0.0005
warmup_epochs: 3.0
warmup_momentum: 0.8
warmup_bias_lr: 0.1
box: 7.5
cls: 0.5
cls_pw: 0.0
dfl: 1.5
pose: 12.0
kobj: 1.0
rle: 1.0
angle: 1.0
nbs: 64
hsv_h: 0.015
hsv_s: 0.7
hsv_v: 0.4
degrees: 0.0
translate: 0.1
scale: 0.5
shear: 0.0
perspective: 0.0
flipud: 0.0
fliplr: 0.5
bgr: 0.0
mosaic: 1.0
mixup: 0.0
cutmix: 0.0
copy_paste: 0.0
copy_paste_mode: flip
auto_augment: randaugment
erasing: 0.4
cfg: null
tracker: botsort.yaml
save_dir: <historical workspace>/ai-services/runs/segment/train-8
```

## Appendix B. All 50 JUnit test cases

The expected-behaviour column is an interpretation of the recorded test name and available current source, not a recovered historical assertion transcript. The common actual outcome for each case is **PASS recorded in JUnit**, with no individual observed values retained. Suite timestamp 2026-10-10T10:01:33.873035+08:00; individual dates and environment UNKNOWN. Duration is from the same XML. Source lines refer to the current working tree, which may differ from the run.

| Recorded test | Expected behaviour (name/current-code inference) | Recorded actual | Duration s | Current source |
|---|---|---|---:|---|
| `test_bearer_ownership_without_development_identity` | bearer ownership without development identity | PASS; assertion values not retained | 0.268 | `backend/tests/test_garment_workflow.py:318` |
| `test_cancel_during_inference_and_repeated_run` | cancel during inference and repeated run | PASS; assertion values not retained | 0.081 | `backend/tests/test_garment_workflow.py:221` |
| `test_concurrent_confirm_creates_only_one_copy` | concurrent confirm creates only one copy | PASS; assertion values not retained | 0.148 | `backend/tests/test_garment_workflow.py:245` |
| `test_failed_outfit_transaction_rolls_back_and_can_retry` | failed outfit transaction rolls back and can retry | PASS; assertion values not retained | 0.146 | `backend/tests/test_garment_workflow.py:254` |
| `test_foreign_jobs_candidates_and_media_are_rejected` | foreign jobs candidates and media are rejected | PASS; assertion values not retained | 0.169 | `backend/tests/test_garment_workflow.py:176` |
| `test_invalid_embedding_rejected` | invalid embedding rejected | PASS; assertion values not retained | 0.007 | `backend/tests/test_garment_workflow.py:269` |
| `test_invalid_review_and_confirmation` | invalid review and confirmation | PASS; assertion values not retained | 0.091 | `backend/tests/test_garment_workflow.py:190` |
| `test_invalid_uploads_never_create_jobs` | invalid uploads never create jobs | PASS; assertion values not retained | 0.029 | `backend/tests/test_garment_workflow.py:204` |
| `test_no_detection_and_internal_errors_are_controlled` | no detection and internal errors are controlled | PASS; assertion values not retained | 0.048 | `backend/tests/test_garment_workflow.py:236` |
| `test_original_and_standardised_media_can_both_be_selected_and_saved` | original and standardised media can both be selected and saved | PASS; assertion values not retained | 0.101 | `backend/tests/test_garment_workflow.py:135` |
| `test_orphan_cleanup_keeps_referenced_media_and_archives_only_aged_orphans` | orphan cleanup keeps referenced media and archives only aged orphans | PASS; assertion values not retained | 0.023 | `backend/tests/test_garment_workflow.py:302` |
| `test_rejection_and_atomic_outfit_preserve_selection_order` | rejection and atomic outfit preserve selection order | PASS; assertion values not retained | 0.111 | `backend/tests/test_garment_workflow.py:164` |
| `test_restart_recovers_interrupted_jobs_but_preserves_review` | restart recovers interrupted jobs but preserves review | PASS; assertion values not retained | 0.169 | `backend/tests/test_garment_workflow.py:276` |
| `test_restart_recovers_interrupted_visualisations` | restart recovers interrupted visualisations | PASS; assertion values not retained | 0.019 | `backend/tests/test_garment_workflow.py:287` |
| `test_separate_protected_evidence_and_explicit_review` | separate protected evidence and explicit review | PASS; assertion values not retained | 0.243 | `backend/tests/test_garment_workflow.py:88` |
| `test_dependency_preview_archive_policy_and_owner_isolation` | dependency preview archive policy and owner isolation | PASS; assertion values not retained | 0.139 | `backend/tests/test_o1_wardrobe.py:169` |
| `test_garment_search_filter_sort_complete_edit_and_owner_isolation` | garment search filter sort complete edit and owner isolation | PASS; assertion values not retained | 0.140 | `backend/tests/test_o1_wardrobe.py:51` |
| `test_outfit_browse_search_filter_sort_and_atomic_membership_edit` | outfit browse search filter sort and atomic membership edit | PASS; assertion values not retained | 0.282 | `backend/tests/test_o1_wardrobe.py:109` |
| `test_category_sampler_requires_and_returns_each_group` | category sampler requires and returns each group | PASS; assertion values not retained | 0.002 | `backend/tests/test_o2_evaluation_scripts.py:46` |
| `test_dresscode_audit_reads_only_three_paired_test_groups` | dresscode audit reads only three paired test groups | PASS; assertion values not retained | 0.038 | `backend/tests/test_o2_evaluation_scripts.py:33` |
| `test_dresscode_audit_requires_license_confirmation` | dresscode audit requires license confirmation | PASS; assertion values not retained | 0.009 | `backend/tests/test_o2_evaluation_scripts.py:24` |
| `test_boundary_returns_only_callers_available_confirmed_ids` | boundary returns only callers available confirmed ids | PASS; assertion values not retained | 0.105 | `backend/tests/test_o2_recommendation_boundary.py:41` |
| `test_tampered_or_archived_recommendation_items_are_not_exposed_or_saved` | tampered or archived recommendation items are not exposed or saved | PASS; assertion values not retained | 0.137 | `backend/tests/test_o2_recommendation_boundary.py:52` |
| `test_figure_4_8_backend_packages_exist` | figure 4 8 backend packages exist | PASS; assertion values not retained | 0.001 | `backend/tests/test_report_architecture.py:34` |
| `test_garment_workflow_depends_on_ports_and_domain_not_concrete_adapters` | garment workflow depends on ports and domain not concrete adapters | PASS; assertion values not retained | 0.017 | `backend/tests/test_report_architecture.py:13` |
| `test_postgresql_migration_covers_report_entities` | postgresql migration covers report entities | PASS; assertion values not retained | 0.001 | `backend/tests/test_report_architecture.py:59` |
| `test_report_integration_entities_have_executable_boundaries` | report integration entities have executable boundaries | PASS; assertion values not retained | 0.001 | `backend/tests/test_report_architecture.py:49` |
| `test_report_state_vocabulary_is_constrained_in_the_data_tier` | report state vocabulary is constrained in the data tier | PASS; assertion values not retained | 0.001 | `backend/tests/test_report_architecture.py:70` |
| `test_single_backend_and_canonical_ml_locations` | single backend and canonical ml locations | PASS; assertion values not retained | 0.001 | `backend/tests/test_report_architecture.py:25` |
| `test_black_garments_and_neutral_temperature_are_retained` | black garments and neutral temperature are retained | PASS; assertion values not retained | 0.051 | `backend/tests/test_segmentation_geometry.py:69` |
| `test_crop_keeps_last_row_column_and_single_pixel` | crop keeps last row column and single pixel | PASS; assertion values not retained | 0.001 | `backend/tests/test_segmentation_geometry.py:26` |
| `test_each_mask_produces_its_own_transparent_crop` | each mask produces its own transparent crop | PASS; assertion values not retained | 0.037 | `backend/tests/test_segmentation_geometry.py:38` |
| `test_preprocessing_composites_alpha_on_white_and_pads_to_square` | preprocessing composites alpha on white and pads to square | PASS; assertion values not retained | 0.011 | `backend/tests/test_visual_embedding.py:18` |
| `test_vector_repository_rejects_wrong_width_boolean_and_non_finite` | vector repository rejects wrong width boolean and non finite | PASS; assertion values not retained | 0.001 | `backend/tests/test_visual_embedding.py:30` |
| `test_conditioning_image_is_edge_padded_to_square` | conditioning image is edge padded to square | PASS; assertion values not retained | 0.003 | `backend/tests/test_vtoff_adapter.py:20` |
| `test_disabled_model_retains_crop_without_claiming_generation` | disabled model retains crop without claiming generation | PASS; assertion values not retained | 0.002 | `backend/tests/test_vtoff_adapter.py:26` |
| `test_every_deepfashion_category_has_a_multi_garment_label` | every deepfashion category has a multi garment label | PASS; assertion values not retained | 0.001 | `backend/tests/test_vtoff_adapter.py:16` |
| `test_generated_asset_keeps_crop_default_and_records_evidence` | generated asset keeps crop default and records evidence | PASS; assertion values not retained | 0.002 | `backend/tests/test_vtoff_adapter.py:37` |
| `test_low_confidence_category_withholds_generation` | low confidence category withholds generation | PASS; assertion values not retained | 0.001 | `backend/tests/test_vtoff_adapter.py:59` |
| `test_alpha_mask_is_cropped_scaled_and_centred_without_changing_source` | alpha mask is cropped scaled and centred without changing source | PASS; assertion values not retained | 0.011 | `backend/tests/test_vtoff_standardisation.py:21` |
| `test_missing_or_empty_alpha_mask_is_rejected` | missing or empty alpha mask is rejected | PASS; assertion values not retained | 0.002 | `backend/tests/test_vtoff_standardisation.py:40` |
| `test_supported_category_contract_and_single_garment_boundary` | supported category contract and single garment boundary | PASS; assertion values not retained | 0.001 | `backend/tests/test_vton_contracts.py (test renamed/removed or unavailable)` |
| `test_preprocessing_and_generated_output_fail_closed` | preprocessing and generated output fail closed | PASS; assertion values not retained | 0.047 | `backend/tests/test_vton_contracts.py:111` |
| `test_preflight_freezes_provenance_and_returns_safe_metadata` | preflight freezes provenance and returns safe metadata | PASS; assertion values not retained | 0.145 | `backend/tests/test_vton_contracts.py:130` |
| `test_invalid_generated_output_finishes_failed_without_media` | invalid generated output finishes failed without media | PASS; assertion values not retained | 0.104 | `backend/tests/test_vton_contracts.py:159` |
| `test_cancel_is_owner_scoped_and_terminal` | cancel is owner scoped and terminal | PASS; assertion values not retained | 0.009 | `backend/tests/test_vton_contracts.py:202` |
| `test_attribute_embedding_port` | attribute embedding port | PASS; assertion values not retained | 0.001 | `backend/tests/test_workflow.py:30` |
| `test_registration_and_bearer_token` | registration and bearer token | PASS; assertion values not retained | 0.126 | `backend/tests/test_workflow.py:66` |
| `test_report_route_surface_and_job_cancellation` | report route surface and job cancellation | PASS; assertion values not retained | 0.099 | `backend/tests/test_workflow.py:35` |
| `test_upload_review_confirm_and_owner_isolation` | upload review confirm and owner isolation | PASS; assertion values not retained | 0.258 | `backend/tests/test_workflow.py:84` |

## Appendix C. Provisional O1 requirement-by-requirement map

These 25 IDs and acceptance descriptions are transcribed from the secondary `backend/runs/o1/requirements-audit.json` matrix, not verified against the missing actual Project 1 report. The last column is the audit?s cited evidence, not a new execution. For each row the **original wording, approval and current full-flow status remain unverified**, even when this historical audit reports passed. Historical references to generic test files do not prove a specific test was executed unless it appears in Appendix B or another actual result.

| ID | Secondary-source acceptance / implementation claim | Audit status | Audit evidence | Current reporting label |
|---|---|---|---|---|
| FR-01 | Shared Add from image entry reaches the garment-processing flow. | passed | backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-02 | Authenticated JPEG/PNG upload creates an owner-scoped processing job. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-03 | Decoded format, MIME, byte size, resolution and ownership validation reject invalid input before job creation. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-04 | Existing YOLO weights segment supported garment instances without retraining. | passed | storage/verification/segmentation/held_out_evaluation/results.json | Historic scoped pass; report alignment unverified |
| FR-05 | Each valid detection carries category, source box, mask and confidence. | passed | backend/tests/test_segmentation_geometry.py; held-out evaluation results | Historic scoped pass; report alignment unverified |
| FR-10 | Candidate media, attributes and choices are displayed before persistence. | passed | backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-11 | Name, category, colour, pattern, fit, style, material and tags can be corrected within permitted fields. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml; backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-12 | User can choose reviewed VTOFF, retain the segmentation crop, or reject each candidate. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-13 | Accepted candidates can be saved as individual garments. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-14 | Accepted candidates can be saved collectively as one image-upload outfit. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-15 | Collective outfit save creates every accepted constituent garment and membership. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-16 | Garment/outfit confirmation is transactional, rollback-safe and duplicate-resistant. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-17 | Manual outfits can be created from confirmed owned garments in selected order. | passed | backend/tests/test_o1_wardrobe.py; backend/runs/o1/pytest.xml; backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-18 | Persisted recommendations are revalidated and can be saved as outfits. | passed | backend/tests/test_workflow.py | Historic scoped pass; report alignment unverified |
| FR-19 | Garments and outfits are maintained as separate active collections. | passed | backend/tests/test_o1_wardrobe.py; backend/runs/o1/pytest.xml; backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-20 | Both collections support owner-scoped browse, search, sort and supported-field filters. | passed | backend/tests/test_o1_wardrobe.py; backend/runs/o1/pytest.xml; backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-21 | Read, update, dependency and archive operations return only owner records. | passed | backend/tests/test_o1_wardrobe.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-22 | Permitted garment fields, outfit fields/membership and favourites are editable. | passed | backend/tests/test_o1_wardrobe.py; backend/runs/o1/pytest.xml; backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-23 | Owner archive uses an explicit UI confirmation and removes records from active collections. | passed | backend/tests/test_o1_wardrobe.py; backend/runs/o1/pytest.xml; backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-24 | Active outfit and unfinished-visualisation dependencies are identified before archive; unsafe removal is blocked. | passed | backend/tests/test_o1_wardrobe.py; backend/runs/o1/pytest.xml; backend/scripts/verify_browser_workflow.py; storage/verification/o1/browser/browser-workflow.json | Historic scoped pass; report alignment unverified |
| FR-37 | Invalid inputs and injected failures preserve database/media integrity with controlled errors. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-38 | Jobs retain constrained states, timestamps, controlled errors and protected provenance media references. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| FR-39 | Queued/processing jobs support cancellation and interrupted jobs/visualisations recover safely. | passed | backend/tests/test_garment_workflow.py; backend/runs/o1/pytest.xml | Historic scoped pass; report alignment unverified |
| AIR-01 | All 32,153 validation annotations/images/labels and 49,523 instances reconcile across 13 categories. | passed | storage/verification/segmentation/held_out_evaluation/conversion-audit.json | Historic scoped pass; report alignment unverified |
| AIR-02 | Held-out precision, recall, box/mask mAP, 13 per-category records and 20 labelled failures are present. | passed | storage/verification/segmentation/held_out_evaluation/results.json | Historic scoped pass; report alignment unverified |
