# E17B — Student 1 clothes extraction in Outfit Review

> Historical E17B scope. The current active workflow is documented in [E18 direct integration](AI_OUTFIT_REVIEW_STUDENT1_DIRECT.md); the original E17B description below is retained.

## Integrated scope

Student 1 extraction is wired into the normal **`/outfit-review`** page through
the development-only **Extract clothes and review occasion** option. It embeds
the existing authenticated, localhost-only Quick Preview and E14C/E15 feedback;
the existing **`/outfit-review-pilot`** URL remains available directly. No second
page or application environment was created. The original AI review stays
mounted when views switch, preserving its inputs and valid session. Production
builds/backend production mode do not expose this option. Feedback 1.2, Outfit
Assistant and wardrobe registration are unchanged. E17's deferral is superseded.

The direct call is the original `GarmentPipeline.process(path, save_dir=None,
include_media=True)`: existing YOLOModel, MaskProcessor, Cropper,
AttributeExtractor and ColorAnalyzer. The wardrobe orchestrator, VTOFF,
SigLIP/Fashionpedia and Qwen are **not** invoked by this action.

## Use on the existing application

No service is started or restarted by this change. The saved `.env` currently
selects production mode and has no pilot opt-in; it has been left untouched.
When ready, stop only backend 8000 through its owning terminal if it is running,
then use the existing local pilot launch settings in that backend terminal:

```powershell
Set-Location 'C:\Users\chong\Desktop\Smart Wardrobe\smart-wardrobe-clean\backend'
$env:SMART_WARDROBE_ENVIRONMENT = 'development'
$env:SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED = 'true'
.\.venv\Scripts\python.exe -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

These process-only overrides do not edit `.env`, replace storage or create a
different database. Starting in backend preserves the configured `../storage`
resolution. Keep the existing frontend on 3000; its development server loads the
new component. Do not run another backend on the same port. The existing normal
startup initializes its database as usual; no startup was executed for this task.

1. Sign in and open `http://localhost:3000/outfit-review` in development. Select
   **Extract clothes and review occasion**. The direct pilot URL also works.
2. Choose **My real outfit**, upload a permitted photo, and check the real-source
   declaration. Do not use Formal E4 for an already exposed photo.
3. Close games, leave garment processing/try-on idle, and explicitly permit
   **Extract clothes**. No extraction runs on upload, page load or polling.
4. Inspect each full-photo mask highlight and colour swatches. Choose **Keep**
   only for distinct garments belonging to the intended person. Reject another
   person's clothes, false detections and duplicate fragments.
5. Select **Use checked clothes**. Existing edits need explicit replacement
   permission. Correct categories/colours, remove items and add missed clothes.
   Nothing is automatically confirmed. Named colours, pattern and style may
   remain Unknown; swatches do not establish their names or accuracy.
6. Enter the actual goal and occasion. Select the existing occasion-aware
   choices, confirm the inventory/goal, and choose **Review occasion suitability**.
   The unchanged presentation provides Verdict, Why, What could be better, and
   Things to know. It does not create fashion scores or venue guarantees.

Only one attempt is retained per uploaded photo, matching the conservative
existing analysis workflow. No automatic retry or fallback model. Resource
refusal preserves the form and permits manual feedback. **Check extraction
status** recovers the saved request without inference, including a lost response.
A separately permitted new upload is needed for another extraction attempt;
old attempts and exposure records are never cleared. This is a usability limit.

## Guarded worker

The new child is short-lived and **CPU-only**, with CUDA disabled in its own
environment and model explicitly moved to CPU. This does not change Student 1's
normal application device or alter its model code. Two Torch/OpenCV threads bound
CPU parallelism. Historical CPU execution establishes component feasibility;
this new worker has not yet executed a real model under the current desktop load.
The child's Ultralytics offline mode is enabled and auto-install is disabled.

- Shares in-app `LOCAL_LOCK`, Student 1 `_GPU_LOCK`, analysis admission lock and
  the existing exclusive offline-evaluation lease. Existing leases are never
  removed or reused. Known external model workers block admission.
- Reuses Guard's backend/process identity, read-only Student 1 job checks,
  five quiet GPU intervals and continuous telemetry. Unknown external compute
  contexts or unreadable identity/inventory fail closed. Idle backend context
  membership alone is not classified as active inference.
- Requires **8GiB available RAM**, with **2GiB runtime RAM** and **512MiB free
  VRAM** floors unchanged, even though the new worker uses CPU. Fresh admission
  runs before spawn and again before model imports. There is no 7GiB policy,
  alternative model/device configuration or automatic retry in this route.
- Child initially imports stdlib only and waits for a random parent permit.
  Parent must attach it to Windows OwnedJob and Guard before sending the permit.
  Parent exit kills owned children. Timeout is 180 seconds; terminate/wait/kill
  cleanup touches only the owned child and monitoring helpers.
- Private temporary files: <=24 detections, <=1MiB capture JSON, <=20MiB per
  mask/crop, <=64MiB combined media and an 80MiB monitored directory ceiling.
  Successful source media is retained under the existing private pilot photo,
  outside wardrobe storage. Temporary worker files are removed after cleanup.
- No llama.cpp worker or projector is used, so prompt-cache settings do not
  apply. Existing Qwen configuration, including `--cache-ram 0`, is unchanged.

## Evidence and explicit review

Server derives owner/photo/pixel bindings from the protected immutable upload.
Worker checks the pinned best.pt SHA256 and source-file manifest before loading,
and checks source stability afterward. Parent independently checks run/device/
model/source identity and reconstructs the E17 mask/crop/colour projection.
Read-back independently repeats those image/media checks before confirmation.

The original canonical-512 pipeline palette and attributes remain retained;
source-pixel masked palette measurements are separate supporting proposals.
RGB and crop alpha must exactly match the original image's tight segmentation
mask. Black is retained, empty/invalid masks refuse, and boxes are never masks.
Hash agreement is not proof of a visually correct mask or person identity.

Generic tops remain **Top**, bottoms map to their actual supported categories,
dresses to **Dress**. Outwear retains an outerwear role with Unknown type rather
than guessing jacket/coat. Jersey, socks and footwear have no dedicated detector
class: users can correct a top to Jersey or add visible socks/footwear manually.
No automatic pattern, style, material, fit, comfort or performance claims.

E17's strict offline projection remains the default. An explicit E17B review
projection retains duplicate masks as unresolved proposals rather than throwing
away the whole inventory. They are never silently merged; UI and server reject
confirming the identical mask as two separate garments. Distinct overlapping
masks require the wearer's explicit separate-garment assertion.

Confirmation records every keep/rejection decision, original proposals,
corrections, manual additions, full source/capture hashes and field provenance.
Person association and distinctness are **authenticated user assertions**, not
detector verification or independent human fashion validation. Attribute edits
revoke the existing inventory/goal confirmations. Unknown/uncertain values stay
non-authoritative. Exact replay is idempotent and does not rerun extraction.

Qwen remains a separate optional observer. Its original E16A/E16B receipts and
confirmation path are preserved. The draft selects one source at a time;
switching requires explicit replacement of edited details. No automatic
cross-model matching or combined identity claims. Both-source submissions refuse.
Private mask/crop/overlay endpoints require the same authenticated owner and
loopback/development gates; no bearer token is placed in an image URL.

## Routes and remaining boundary

- `POST /api/v1/outfit-review-pilot/photos/{id}/extract`
- `GET .../photos/{id}/extraction` (saved request recovery)
- `GET .../photos/{id}/extraction/{request_id}`
- `GET .../photos/{id}/extraction/{request_id}/items/{item}/crop|overlay`
- Existing `POST .../photos/{id}/evaluate` accepts the additive Quick-only
  `student1_source` confirmation. Formal E4 rejects it and extraction marks the
  photograph exposed. Production routes accept no new source type.

Actual real-photo worker loading, performance and recognition quality remain
unverified in E17B; coding/tests execute no model. The next controlled manual
test should inspect garment recall and mask/colour quality without demanding
that YOLO outperform Qwen. Production-default activation needs an approved
production session/media-lifetime/source contract for Student 1. The development
pilot receipt must not be disguised as a Qwen observation. That promotion and
actual inference are not activated here; the normal page's new option is gated
by development mode and the authenticated backend capability.

Focused verification uses synthetic pixels, mocked worker lifetimes, existing
E16B regressions and a private replay of six Phase 3B inputs/nine masks through
the authenticated routes. No wearer confirmations or fashion judgments are
fabricated for those retained photos. Browser tests intercept all HTTP and start
no backend/frontend service. No model weights, real photos or credentials enter Git.

## Files

New: `backend/app/development/outfit_review_pilot/student1_worker.py`,
`student1_runtime.py`, `student1_analysis.py`;
`backend/tests/test_outfit_review_student1_integration.py`;
`frontend/components/PilotClothesExtraction.tsx`; this guide.

Modified: `backend/app/api/outfit_review_pilot_routes.py`;
`backend/app/development/outfit_review_pilot/store.py`, `student1_evidence.py`;
`frontend/components/OutfitReviewPilot.tsx`;
`frontend/components/OutfitReview.tsx` (development entry, preserved mounted view);
`frontend/lib/outfit-review-pilot.ts`;
`frontend/tests/outfit-review-pilot-analysis.spec.ts`;
`docs/AI_OUTFIT_REVIEW_LOCAL_PILOT.md` (guide link only).
