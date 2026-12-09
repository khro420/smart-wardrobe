# AURA - Smart Wardrobe: finalized Windows handoff

The finalized application is one FastAPI backend, one Next.js frontend and a
local SQLite database. The public repository includes application code, exact
dependency locks, trained project checkpoints and a complete portable settings
template. It does **not** include a live database, private outfit photos, real
access tokens, passwords from the source PC or third-party service credentials.

## Update an existing checkout

For the formal-testing corrections release, existing working installations can
use the [focused update instructions](docs/FORMAL_TEST_CORRECTIONS_RELEASE.md).
No dependency reinstallation, model download or database migration is needed
for that update. New installations still use the setup procedure below.

Stop this checkout's services before replacing dependencies. Back up your own
storage privately and preserve any uncommitted work. Do not reset or force-pull.

```powershell
.\scripts\Start-Windows.ps1 -Stop
git status --short
git pull --ff-only origin main
powershell -ExecutionPolicy Bypass -File .\scripts\Setup-Windows.ps1 -Mode GPU -DownloadModels
powershell -ExecutionPolicy Bypass -File .\scripts\Start-Windows.ps1
```

If Git reports local changes or divergent history, reconcile them first. Setup
preserves existing data and passwords, backs up existing environment files, and
backs up an existing SQLite database before its additive schema initialization.
It installs the finalized selectors without erasing unrelated settings. It does
not migrate temporary Reviewer sessions or restart services automatically.

## First installation

Install **Git**, **Python 3.12 x64** (tested 3.12.10, including the `py` launcher),
**Node.js 24 LTS** (tested 24.19.0) and a compatible NVIDIA driver. The exact full
profile uses **PyTorch 2.11.0+cu128 / torchvision 0.26.0+cu128**. CUDA is supplied
by the pinned wheels; ordinary desktop use still has to pass resource admission.
Allow at least **35 GiB free disk space** for dependencies, models and setup
work. The listed model files total approximately **8.07 GiB**.

```powershell
git clone https://github.com/khro420/smart-wardrobe.git
cd smart-wardrobe
powershell -ExecutionPolicy Bypass -File .\scripts\Setup-Windows.ps1 -Mode GPU -DownloadModels
powershell -ExecutionPolicy Bypass -File .\scripts\Start-Windows.ps1
```

Open **http://localhost:3000**. Backend health: **http://127.0.0.1:8000/health**.
Only a **new empty installation** receives this deliberately public disposable
account:

- Email: `demo@smartwardrobe.local`
- Password: `Wardrobe-Local-Demo-2026!`

Use this account only for local development, or register your own account in the
normal interface. Existing installations keep their existing accounts; setup
never resets their passwords. Signing secrets are generated locally and are
never copied from the source PC. Keep the services on loopback.

Select your intended wearer, complete that person's normal Profile information,
and add your own clothes. A clean installation deliberately has no personal
wardrobe or fabricated confirmed garment facts. Existing registered garments
remain usable without importing historical synthetic fixtures.

If `py` is unavailable, add `-PythonExe "C:\path\to\Python312\python.exe"`.
Use `-DataDir "D:\WardrobeData"` only when intentionally choosing a different
storage location. Setup fails rather than replacing an unverified model file.
An interrupted download is retained as `.download-part` for inspection; setup
does not silently retry or select another model.

For a core-only machine, `-Mode CPU` is available. It disables the GPU-dependent
features explicitly and **is not equivalent to the complete finalized profile**.
`-SkipSemanticModel` exists for isolated software verification only. Normal use
requires the pinned local NLP assets. `-WithTests` is retained for command
compatibility; the exact environment lock already includes the tested tools.

## Active functionality and configuration

The application provides a digital wardrobe, wearer profiles and preferences,
Outfit Assistant, AI Outfit Review, recommendation history, garment extraction,
and virtual try-on. Recommendations use confirmed wardrobe information and
retain historical readers for saved results.

The finalized configuration selects Assistant grammar
`hybrid-semantic-intent-1.9.1` and selection `registered-wardrobe-quality-1.7.1`,
Reviewer request `outfit-review-request-1.5.0` and feedback
`active-review-request-feedback-1.7.1`, and 22 shared occasions. The relevant
selectors are `SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=formal_corrections_v1`,
`SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.5.0`, and
`SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK=1.7.1`. The foundational
`SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE=context_18_v1` setting is intentional:
the registered consumer supplies the 22-context bundle.

Setup preserves explicit existing selectors, including rollback profiles.
Therefore, pulling this update alone does not change an existing
`consolidated_v1` selection: use the focused update instructions to deliberately
select `formal_corrections_v1`. Fresh setup uses the updated public template.
Changes to environment settings require restarting the owned backend. Inspect
authenticated capabilities to confirm the versions actually loaded. Outfit
review and recommendations are provisional guidance, not verified dress-code,
fit, comfort or safety assessments. Model-intensive features remain subject to
the configured resource admission and monitoring safeguards. See the
[selector and historical-data rollback runbook](docs/SELECTOR_ROLLBACK.md).

## Reproducible dependencies and resources

- `backend/requirements-finalized-windows.lock.txt`: every installed Python
  distribution pinned to the verified Windows environment, including CUDA,
  spaCy, transformers, ultralytics and setup dependencies.
- `backend/requirements-finalized-cpu.lock.txt`: separately selected CPU wheels.
- `frontend/package-lock.json`: exact frontend dependency tree, installed by
  `npm ci`. Do not replace the lock with an unconstrained install.
- `backend/models/finalized.manifest.json`: exact paths, byte sizes, SHA256
  values, source revisions and pinned URLs for **36 resource files**.
- Trained `backend/models/cv/*.pt` checkpoints and
  `backend/runs/fashionpedia_attribute_heads/step2000.pt` are tracked already.
- NLP: existing **cross-encoder/nli-MiniLM2-L6-H768**, revision
  `b95119ce93d3e065de6214e38cd4a97b0f2f2c6d`, spaCy **3.8.18** and
  `en_core_web_sm` **3.8.0**. Both weights and syntax package files are verified.
- SigLIP: `google/siglip-base-patch16-512`, revision
  `753a949581523b60257d93e18391e8c27f72eb22`.
- TryOffDiff: `rizavelioglu/tryoffdiff`, revision
  `89228bb8768c3bb5d27826dad72d384df8b5fc18`.
- CatVTON source: `7818397f25613beedb3d861a34769f607cfcf3b1`; model revision
  `2969fcf85fe62f2036605716f0b56f0b81d01d79`.
- SD inpainting base: revision `8a4288a76071f7280aedbdb3253bdb9e9d5d84bb`;
  VAE: revision `31f26fdeee1355a5c34592e401dd41e45d25a493`.

`-DownloadModels` downloads only these pinned missing files and verifies each
size/hash. It does not load tensors, run tokenization, warm models or execute
inference. Large third-party weights remain excluded from Git. If an upstream
requires license acceptance, use your own local Hugging Face authentication;
never publish that token. Retain the upstream noncommercial and other license
notices in `backend/models/*/README.md` and vendored code.

### Complete offline model transfer

On any installation with the full pinned model set:

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\finalized_resources.py --scope full --export-bundle D:\Transfer\wardrobe-models.zip
```

Transfer the archive and its printed SHA256 over an approved file-transfer or
USB channel. It is approximately 8 GiB, supports ZIP64, contains only allowlisted
model files, and should not be committed to Git. It excludes credentials, media,
databases and personal data. On the teammate's PC:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Setup-Windows.ps1 -Mode GPU -DownloadModels -ModelBundle D:\Transfer\wardrobe-models.zip
```

The importer binds the bundle to the exact checked-in resource manifest,
rejects unexpected/duplicate/traversing entries and changed files, and verifies
every size/hash. Existing mismatched files are never overwritten. A `--scope
core` bundle covers YOLO, Fashionpedia, SigLIP and NLP only; use it without
`-DownloadModels` if deliberately omitting full TryOffDiff/CatVTON assets.

Old Qwen experiments are retained for evidence/history but **Qwen is not the
active recognition or feedback model**. Their separately documented assets and
execution permissions are not required for the normal finalized workflow.

## Database, privacy and older development evidence

The runnable application uses SQLite. Normal startup calls
`initialise_database()` in
`backend/app/infrastructure/persistence/postgresql_repository.py`; its additive
initialization supplies the current base schema and migrations. Feature-owned
proof/feedback tables initialize through their existing normal paths. No
PostgreSQL service or pgvector installation is needed for this Windows profile.
PostgreSQL deployment migrations remain under `backend/migrations/` unchanged.

New storage defaults to **storage/finalized-development/**. An existing `.env`
storage/database selection is preserved. SQLite backups and config backups
remain private. Never copy a live DB while jobs are writing; use SQLite backup
or stop the owned services first.

The older `assets/development/` export and its original immutable authorities
remain historical, opt-in development evidence. They are **not installed by the
new default setup** and must not be promoted to genuine confirmed garments or
human validation. Their original installer is retained for historical replay.
Private retained research records are not required by application runtime;
archive-specific tests require their original authorized evidence transfer via
`SMART_WARDROBE_VERIFICATION_ROOT`. A missing archive is not a test pass.

## Start, stop and verify

```powershell
.\scripts\Start-Windows.ps1
.\scripts\Start-Windows.ps1 -Stop
# Backend-only reload when needed:
.\scripts\Start-Windows.ps1 -Stop -BackendOnly
.\scripts\Start-Windows.ps1 -BackendOnly
# Static resource integrity, no inference:
.\backend\.venv\Scripts\python.exe backend\scripts\finalized_resources.py --scope full
# Frontend production build:
npm.cmd --prefix frontend run build
```

The launcher uses hidden Windows processes, verifies listener/process creation
identities before stopping, refuses foreign workers or active processing/VTON,
and records owned identities under `storage/launcher/`. It never kills unrelated
applications. Use `Start-Windows.ps1` again after reopening VS Code; reinstalling
is unnecessary. Live/backend configuration uses `development` to preserve the
verified Reviewer admission profile; that is distinct from building the
consumer frontend with `next build`/`next start`.

Model-intensive operations still require the existing admission and user
confirmation. RAM, VRAM, worker ownership, exclusive locks/leases, monitoring,
timeouts and cleanup are unchanged. This handoff does not authorize new
inference or establish general fashion accuracy. Performance/NFR-02 acceptance
remains deferred. No live source-machine account or wardrobe is part of setup.

For a Reviewer deployment mismatch, compare the authenticated
`/api/v1/outfit-reviews/clothes/capabilities` response between machines: request
and feedback versions, historical override, implementation fingerprint, pinned
NLI revision and installed syntax versions. The resource metadata there checks
presence/size only; run `backend/scripts/setup_semantic_nlp.py --metadata-only`
from the backend virtual environment for the full file/hash check without
loading models. Missing language tools are an installation problem, rather
than an unsupported wedding or other occasion question. Setup writes the
current Reviewer selector; an explicit older process/environment override still
selects its historical reader. Stop the owned backend and restart after setup.

A new wearer needs their own garments and profile information; setup does not
manufacture wardrobe evidence.
