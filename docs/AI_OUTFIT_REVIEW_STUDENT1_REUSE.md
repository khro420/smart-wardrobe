# E17: Student 1 extraction reuse — offline only

## Decision

**D: defer live integration until an owned, guarded Student 1 execution boundary
and explicit person/physical-garment review exist.** The useful components to
test at that boundary are the existing segmentation masks and ColorAnalyzer.
Do not use the wardrobe processing job: it writes media/items and can invoke
VTOFF and SigLIP. No new extraction algorithm or inference runner is added here.

The E17 attachment's statement that E16C had not executed is superseded by its
retained execution-01 report: one authorized inference completed, with colours,
patterns and styles still Unknown. Preserve both historical reports. Do not
repeat E16C or incorporate wearer reference answers into extraction.

## Existing components and evidence

| Component | Actual capability / limitation |
| --- | --- |
| `GarmentPipeline.process(path, save_dir=None, include_media=True)` | DeepFashion2 instance segmentation; original tight RGBA crops and full-source binary mask PNGs; canonical 512px working copies for attributes. Constructor loads YOLO; calling it is model execution. |
| `YOLOModel` / `models/cv/best.pt` | 13 categories; `retina_masks=True`, confidence >= .25. Top/outwear/dress subtypes, shorts/trousers/skirt. No socks, shoes, jersey-specific or shirt-specific class. A generic top cannot become a shirt or jersey by inference in this adapter. |
| `MaskProcessor` / `Cropper` | Threshold/morphology and tight mask bounds. A detector box is not a segmentation mask. Crop bounds need not equal the detector box. Neither establishes wearer identity or actual worn layering. |
| `ColorAnalyzer.extract(BGR, mask)` | CPU k-means numeric primary/palette, percentages and colour-temperature diagnostic. Foreground black survives with a mask. Unmasked analysis drops black and includes background; empty masks return a black sentinel. Both unsafe paths are excluded by the offline adapter. |
| `AttributeExtractor` | Category-derived garment type/layering index and masked colour. Manual fit/style/material default to None. No pattern classifier, sporty/formal classifier, or actual over/under observation. |
| `YoloGarmentAdapter.analyse(Path)` | Live wardrobe processing interface returning `DetectedGarment` with crop/mask/model metadata. Production configuration selects it when weights exist. Development fallback is explicitly unclassified, not a real detector. |
| Optional SigLIP + Fashionpedia heads | Separate lazy enrichment of garment crops; optional errors retain crops. Present checkpoint vocabulary includes pattern, neckline, sleeve length and silhouette, not sporty/casual/formal. Pattern labels include plain, stripe, check, letters/numbers etc.; these are not automatically the pilot's graphic/plain vocabulary. No model-head mapping or accuracy qualification is established here. |

Inspection on 2026-11-24: best.pt is 23,835,444 bytes with SHA256
`2d162cc52e69e526e715a883ab67dcabba7470a29cc6d9af51558eeaf8de49c0`.
The 273,225-byte Fashionpedia checkpoint is present; vocabulary was inspected
using ZIP/pickle opcode metadata, without unpickling, loading tensors or running
heads. Local .env enables production AI, embeddings and Fashionpedia. The
configured default SigLIP directory lacks config/processor/weights, so flags
alone do not establish runnable enrichment. No application listener was present
in the preservation snapshot; this phase starts/restarts none.

Dependencies already installed: Ultralytics 8.4.212, Torch 2.11.0+cu128,
Transformers 4.53.2, OpenCV 5.0.0.93, NumPy 2.5.4, Pillow 13.0.0. Only existing
Pillow/OpenCV/NumPy and safe decoding utilities are imported by the prototype.

## What has actually run

Retained Phase 3B records show the unchanged pipeline executing on **CPU**:
on four exposed outfit photos, 7/12 reference instances recovered, five missed,
one extra jacket fragment; median .447s, maximum .528s excluding initial load.
Those reference labels were assistant-authored, not independent human validation.
Missing footwear is consistent with the vocabulary limit; covered classes can
also be missed/fragmented. No current GPU latency or memory requirement is
established for Student 1 by those CPU results.

E17 replays **nine existing masks/crops across six archived inputs**, including
the empty negative, without running detection. Archived photo hashes, mask and
crop hashes pass; crop RGB and alpha exactly match the original pixel grid and
tight full-source mask. CPU colour measurements produce numeric palettes.
This verifies software reuse and coordinate consistency, not segmentation
accuracy, colour naming, mask purity, occlusion handling or complete recall.

The volleyball photo has retained Qwen outputs (jersey/shorts/socks, Unknown
attributes), but no matching Student 1 capture in this inspected archive. No
same-photo recognition or speed comparison is claimed. Original Phase 3B Qwen
and hybrid outcomes remain historical; they are not the current prompt's
accuracy. Neither provider is automatically authoritative when they disagree.

## Minimal offline adapter

`app/development/outfit_review_pilot/student1_evidence.py::inspect_capture`
accepts already captured pipeline output, original mask/crop bytes and an
already oriented RGB PNG. It never constructs a pipeline or selects a model.

- Caller supplies a separately retained capture digest and exact expected owner,
  photo, encoded-image, oriented-pixel and model hashes. These establish replay
  integrity, **not authentication or trusted inference provenance**. An eventual
  authenticated endpoint must derive them from its own capture, not a client.
- Source-space mask dimensions, binary/nonempty pixels, hashes, original tight
  crop RGB and alpha are checked. No resizing/reorientation/bounding-box mask
  substitution is allowed. Archived JPEG replay records its pixel-preserving
  historical OpenCV decode separately.
- Reuses the actual ColorAnalyzer on original source pixels with that mask.
  Stores this measurement separately from the original canonical-512 palette;
  original attributes and source/model/capture provenance remain retained.
- Returns E16B-shaped editable categories/roles and Unknown attribute fields.
  Hex palettes remain supporting evidence. No unrestricted nearest-colour
  mapping, pattern/style promotion, material/fit or colour-harmony claim.
- Duplicate masks reject; overlaps remain separate, flagged evidence requiring
  review. Category-derived layering indices never become worn-over relations.
  Outerwear remains an Unknown category with an outerwear role, rather than
  guessing jacket versus coat. Socks/footwear cannot be invented from this model.
- **`usable=False` always**: garment-only detection supplies no person-selection
  or complete physical-identity proof. Nothing is registered with E16B's
  confirmation protocol, production or Formal E4. Outputs are withheld research
  data, not directly accepted analysis receipts. Existing user edits are never
  passed to or overwritten by this projection. Qwen sources stay separate.

Image/mask hash agreement cannot prove that a same-size segmentation is visually
correct or free of background. Review the original mask overlay. Retain Unknown
for occluded attributes. Repeated/different masks may still describe one garment
or actual layers; this prototype does not resolve them automatically.

## Safety gap and smallest next experiment

Student 1's `gpu_inference_slot` is a blocking **process-local** lock; cached
models persist in the app. YOLO construction and SigLIP loading occur outside
that inference lock; Fashionpedia head evaluation also occurs after its locked
embedding block. There is no cross-process lease, resource admission, continuous
monitoring or owned-worker cleanup for a new Student 1 pilot caller. YOLO device
selection is implicit. CPU detector execution was verified historically;
embedding CUDA failure falls back to unavailable enrichment, not a tested CPU
head result. Qwen's guard does not automatically cover any of these paths.

Next: prepare one owned short-lived **segmentation-only** worker around the
unchanged pipeline, under the existing exclusive evaluation lease, backend/job
identity checks, quiet-GPU checks, 8GiB RAM preload, 2GiB runtime RAM and 512MiB
VRAM floor, continuous monitoring and cleanup. Verify admission again directly
before loading; refuse without retry if any guard is unavailable. Do not call
the wardrobe orchestrator or optional VTOFF/embedding heads. This boundary is
not implemented or approved to execute by E17.

One separately authorized future experiment can then capture the unchanged
pipeline on the existing volleyball PNG once, retain masks/crops and timings,
review target-person and garment identity, and compare jersey/shorts coverage
and numeric palette evidence against the separately retained wearer references.
Socks/footwear remain out of vocabulary. No prompt changes, new model, wardrobe
registration, automatic confirmation or merged Qwen identities. Fresh explicit
games-closed/job-idle permission is required. Only after that evidence should a
development-only confirmation-source adapter/UI overlay be considered.

## Focused verification

Run from backend: `.venv/Scripts/python.exe -m pytest
tests/test_outfit_review_student1_evidence.py -q -p no:cacheprovider`.
Synthetic known-pixel tests establish software correctness only. Existing
E16B correction, ambiguity, owner/source and Formal refusal regressions are
also run selectively. No inference, production/configuration changes,
dependencies, endpoints or frontend changes are needed for this offline stage.

Private replay, preservation and test evidence is kept under the local reviews
directory `phase3kn_student1_reuse_20261124/stage-e17`, outside Git. Real image
bytes, capture paths and owner bindings are not committed as test fixtures.
