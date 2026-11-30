# AI Outfit Review — confirmation-first prototype

Phase 3G adds the guided garment editor, socks/shoes observation1.1 and conditional
model-anchored scoring. See [the updated workflow and rubric](AI_OUTFIT_REVIEW_SCORING.md).
The descriptive v1/basic-summary behavior documented below remains available as
the explicit CPU-only fallback; it is not labelled as model-generated assessment.

This independent page uses a photograph, not the saved wardrobe. Outfit Assistant,
its grammars/scoring/history, Student 1 extraction/VTON and existing media records
are unchanged. The prototype defaults **off**. No service is started on import.

## Local setup (existing main installation)

Reuse the approved cached **Qwen3-VL-4B-Instruct Q4_K_M**, matching F16 projector,
and **llama.cpp b12359/b1b770d90 CUDA12.4 Windows** bundle. No download, model
conversion or application dependency upgrade is automatic. Model/runtime hashes
are checked before loading. `psutil==7.2.2` is declared for worker supervision;
reuse the installed environment if it already satisfies it. Existing MiniLM and
spaCy assets/setup are reused on CPU, without external APIs or downloads.

The default model directory is
`%LOCALAPPDATA%\SmartWardrobe\model-cache\phase3b`, with the executable at
`cuda\llama-server.exe`. Override only if your approved bundle is elsewhere.

After stopping **only your owned backend**, start the same main backend with an
explicit process-local opt-in (do not start a second server on occupied 8000):

```powershell
cd "C:\Users\chong\Desktop\Smart Wardrobe\smart-wardrobe-clean\backend"
$env:SMART_WARDROBE_OUTFIT_REVIEW_ENABLED="true"
# Optional, only for a different already-approved cache location:
# $env:SMART_WARDROBE_OUTFIT_REVIEW_MODEL_DIR="C:\private\model-cache\phase3b"
# $env:SMART_WARDROBE_OUTFIT_REVIEW_LLAMA_SERVER="C:\private\model-cache\phase3b\cuda\llama-server.exe"
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Keep your existing frontend on `http://localhost:3000`. A development frontend
picks up the new page/navigation. A production frontend needs its ordinary build
and owned restart to include source changes. Do not alter wardrobe storage paths,
replace databases, or start another application environment. Removing the opt-in
from the backend process disables the feature; this task does not edit live `.env`.

## Browser workflow

1. Sign in normally and open **AI Outfit Review** (`/outfit-review`). Use a photo
   you own or have permission to upload. Upload a JPEG/PNG <=10 MiB, >=128px per
   side, <=25 megapixels. The oriented preview strips EXIF metadata.
2. **Close games and other GPU-intensive work**, leave processing/VTON idle, then
   tick the GPU-availability acknowledgement and click **Analyze Outfit**. This
   explicitly starts actual inference; assets-present is not a readiness/accuracy
   guarantee. Status is polled, so long inference does not extend the proxy timeout.
3. Review the actual regions and inventory. Select the intended person. Correct
   category/role, colours, pattern, sleeve extent/rolled state; mark uncertain
   details Unknown. Remove false items; add genuinely visible missed items and
   set their true regions. Numeric coordinates are normalized 0..1000.
4. Resolve duplicate identities, footwear pairs, dangling/cyclic layers and all
   blocking issues. The model's proposals stay visible separately. Do not merge
   genuine layers simply because boxes overlap. If a crowd model improperly
   preselected your desired person, clear the selection and save, then explicitly
   select the person and save; the original contract requires a recorded user
   target-selection change. A clearer single-person photo is often preferable.
5. Save corrections with a reason, explicitly review the full inventory, then
   click **Confirm Outfit Details**. Confirmation means user review, not measured
   AI accuracy. Unknown clothing type is allowed; do not guess skirt/shorts/skort.
6. Enter one supported occasion and role/dress code where relevant, e.g.
   `I'm going to the library to study.` or
   `I have a job interview as a candidate in smart casual.` Click **Review My Outfit**.
7. Read the evidence-linked sections, limitations and suggestions. Editing the
   inventory invalidates confirmation; changing inventory/occasion hides stale
   results. The feature does not silently assume an interview/wedding dress code.

Some occasion phrasings and dress codes remain unsupported by the existing
interpreter. They request clarification, not a neutral fallback. Clothing-only
text is not a substitute for an occasion. Explicit garment/style conditions and
optional wishes are retained, but this prototype does not certify every such
requirement from a photograph. Materials, brands and hidden properties remain
unassessed. No body attractiveness/weight/shape evaluation is performed.

### Review-only activity semantics (Phase 3J-B)

Outfit Review now tries the unchanged legacy interpreter first, preserving its
accepted context/role/requirement meanings. A separate fallback uses the existing
pinned CPU MiniLM NLI model and spaCy dependencies to interpret broader activities,
including sports and exercise. It does not add Assistant contexts or change
Grammar 1.4.1. No new model, dependency or download is required.

The additive `outfit-review-occasion-1.1.0` contract records the exact activity
source span, source-bound role, modifiers, excluded activities, explicit requirement
clauses, model identity and uncalibrated classification logits. Activity names are
extracted from the request; there is no sport-name mapping table. New activities
have no inferred dress code. Purchase commands, unclear roles, contradictory
activities and unrepresentable explicit requirements request clarification.
Broad descriptions are bounded to 500 characters and one activity predicate.
Complete requirement clauses use the existing deterministic compiler. Several
independent requirement clauses and unsupported clothing/performance conditions
remain refusals rather than being dropped. Spectating is distinct from playing.

Feedback receives the actual source activity, not an invented generation policy.
Coarse NLI labels are fallible hints: a classroom talk was labelled social in the
10-case prewritten reserve. Decision agreement was 10/10 (0/6 false rejections,
0/4 incorrect acceptances); exact constrained-field agreement was 8/10, including
a pottery/generic-versus-creative label difference. This is assistant-authored
small-sample evidence, not independent human annotation or general accuracy.
The interpreter was not retuned on this reserve.

Broad activities permit grounded appearance feedback only. Numerical occasion
suitability remains Not Assessable; the exact 40/25/20/15 weights are unchanged,
are not redistributed, and an overall number is withheld. Confirmed garment facts
still govern all clothing claims. No grip, sweat absorption, physical comfort,
injury protection, material or competition-compliance claim follows from a sport.
Legacy occasions retain their existing Feedback 1.2 eligibility rules/readers.
Authenticated capabilities expose `occasion_version` and `occasion_scope`.

## Feedback and scoring limits

Feedback v1 is deterministic and grounded in the confirmed inventory. It reports
specific colours/patterns/layers, identifies missing information, and offers
conditional styling/venue checks. It is **not** a trained aesthetic critic or a
validated fashion-quality measurement. No second VLM feedback call is made.

`outfit-review-experimental-rubric-1.0.0` proposes occasion 40%, colour 25%, style
20%, pattern/layering 15%. Suitability/style measurement methods are not yet
validated; every numeric dimension and final score currently abstains:
**Not enough information to provide a reliable score**. Missing weights are never
redistributed; the Outfit Assistant R/C/P formula is not used.

## Security, temporary data and GPU isolation

- Dedicated `/api/v1/outfit-reviews` routes require a real signed bearer using the
  existing revocation-aware authentication. Development `X-User-Id` is refused.
  Authority comes from the stored owner and image digest, never client JSON.
- Raw photo, oriented preview, model output, corrections and feedback stay in
  bounded process memory: 15-minute idle lease, cleanup every 30 seconds, at most
  two reviews per owner/eight total, <=96 MiB photo bytes overall. No photo/media
  DB rows, garment registrations, review-history tables or migrations are created.
  A restart loses temporary reviews. Delete removes their retrievable state.
  Accepted analysis, corrections, confirmation and feedback renew the photo/review
  lease; operation completion or failure renews it too. Status/photo reads do not.
  Failed feedback retains the server-confirmed inventory for a corrected request
  or basic summary. The browser countdown advances while idle; transient status
  errors retry at most three times, then offer a read-only status check.
  Already-running work is bounded by startup/inference deadlines and cannot
  publish into a deleted/expired review. No permanent-save workflow is added.
- Owner-only photo/JSON responses use `no-store`. Photo preview is oriented PNG;
  the exact original remains private in temporary memory. Browser object URLs are
  revoked on leaving the page. Invalid raw outputs remain unconfirmed, temporarily
  viewable by their owner; technical logs are not exposed.
- One serialized review operation, the existing Student 1 GPU lock, read-only job
  state and actual GPU-engine sampling gate model execution. Idle CUDA presence
  alone is not treated as inference. Missing/stale/invalid readings fail closed.
- Retained floors: 8 GiB available RAM before load, 2 GiB during inference,
  512 MiB free VRAM; five quiet intervals, sustained competing backend activity
  or any active processing/VTON job stops only the owned review worker. This is
  monitored isolation plus user-confirmed availability, not an OS GPU reservation.
- GPU activity protocol 1.1 distinguishes a backend without a CUDA context from
  missing telemetry: zero activity is accepted only from a complete, fresh, valid
  GPU-engine inventory while process identity/job checks remain active. Missing,
  invalid or stale telemetry still refuses execution. Creating a CUDA context or
  running Student 1 inference just to pass this check is unnecessary.
- Current normalized vision settings: 32 GPU layers, CPU projector,
  `--fit off --cache-ram 0`. Historical observers and text feedback retain 16 layers.
  6144 context, 1024 image tokens, one slot, 180s startup and 300s inference bounds.
  Feedback1.2 uses confirmed structured text, so its worker omits the unused
  vision projector; vision analysis keeps the CPU projector and full image tokens.
  Load/inference durations and failure stage/type/status are logged separately
  without logging prompts or photos. Removing the projector is CPU-tested; its
  real feedback memory/latency benefit has not yet been measured.
  There is no automatic retry/offload retuning. A Windows kill-on-close job owns
  the new model subtree; closing the backend also ends that model worker.
  Temporary monitor/native logs are removed after inference; no photo is written
  to those directories. All existing application processes are left alone.

Discord and video playback can continue during coding and CPU checks. They need
not be closed just to use the page. Before a new vision execution, measure current
headroom and competing activity; if the 8 GiB preload gate fails, defer analysis
or deliberately free resources. Do not lower the gate or promise uninterrupted
video playback during GPU inference from a single utilization sample.

### Phase 3J measured deployment choice

One 32-layer analysis of the same exposed H2 photo used a byte-identical model
request to the retained 16-layer baseline (same prompt/schema, 6144 context,
1024 image tokens, 2000 output-token limit and sampler). Inference was 55.61 s
versus 144.09 s; total guarded time 64.72 s versus 154.43 s. Minimum free VRAM was
1102 MiB versus 2300 MiB; minimum available RAM 5.45 GiB versus 4.82 GiB. The 32-layer
run passed the unchanged guard and observation validator. No GPU-projector,
24-layer, smaller-image or shorter-context experiment was run.

This is one earlier-baseline comparison, not a controlled population estimate.
Output length changed from 961 to 843 tokens; decode throughput rose from 8.23 to
26.70 tokens/s. The new output contained the three reviewed coarse garments
without the extra jacket, with black/blue/blue colour predictions. This does not
establish that offloading generally improves visual accuracy. Patterns/styles
remain Unknown; layering still requires review. H2's lower subtype remains
unresolved and is excluded from definitive subtype accuracy. Original predictions
remain unchanged and user confirmation is still required. Masked colour analysis
is not applied to unverified boxes as though they were garment masks.

32 layers leave less VRAM for other applications. Keep games and Student1 GPU
jobs idle, retain continuous monitoring, and stop on a safety refusal. No
automatic layer fallback or retry is introduced. Worker teardown releases the
model after each request; the GPU projector remains untested and disabled.

## Focused verification

```powershell
# backend (existing environment, disposable pytest storage)
.venv\Scripts\python.exe -m pytest tests/test_outfit_review_observation.py tests/test_outfit_review_prototype.py tests/test_outfit_review_occasion.py -q
# frontend
node_modules\.bin\tsc.cmd --noEmit --incremental false
node_modules\.bin\eslint.cmd components/OutfitReview.tsx lib/outfit-review.ts app/outfit-review/page.tsx
node_modules\.bin\playwright.cmd test --config=playwright.outfit-review.config.ts
```

The browser checks reuse the existing frontend and intercept **all** API calls;
their inference/results are fixtures, not recognition evidence. Chromium runs
with `--disable-gpu`. The CPU occasion tests use the installed MiniLM/spaCy assets.
Real vision testing is separate and requires closing games plus explicit GPU
availability confirmation before each new GPU evaluation session. Never claim
user-corrected inventories as initial model accuracy. H2's lower-garment subtype
remains unresolved under the separate reviewer clarification; exclude it from
definitive subtype-accuracy denominators until independently resolved.
