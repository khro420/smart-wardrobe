# Smart Wardrobe — stable FYP release v1

Release date: **7 December 2026 (Asia/Kuala_Lumpur)**. Release checkpoint:
**`smart-wardrobe-fyp-stable-v1`**, an annotated tag on the final release commit.
This release preserves the verified implementation; it introduces no additional
application development, model execution, dependencies or database migration.

## 1. Commit identities and delivery verification

| Identity | Value |
|---|---|
| Repository | `https://github.com/khro420/smart-wardrobe.git` (public) |
| Branch | `main` |
| Starting local and directly queried remote main | `22487c3d279e1776b43ad39d4e1c929bfdfca7da` |
| Reviewed implementation commit | `9e3083b2e507ad4da69937d85317fe875242370c` — Finalize consolidated Assistant and Reviewer FYP implementation |
| Final release/documentation commit | The commit resolved by `smart-wardrobe-fyp-stable-v1^{commit}`; includes this report |
| Earlier consolidated rollback | `smart-wardrobe-pre-consolidated-improvement-v1` → `22487c3d279e1776b43ad39d4e1c929bfdfca7da` |
| Earlier performance rollback | `smart-wardrobe-pre-context-performance-v1` → `056ad7c7f5aaf4794e555a883a7215a0f4d222a3` |

The report cannot embed the SHA of the commit containing its own final bytes.
Resolve that SHA using the annotated checkpoint below; the delivery response
records the exact local and remote hashes after the push. This is not an omitted
implementation dependency or a second mutable release selector.

The pre-commit fetch showed **0 incoming / 0 outgoing commits** at the starting
baseline. The implementation commit left a clean working tree. A second,
documentation-only commit adds this report. Delivery must fast-forward remote
main and publish the release tag plus all 16 existing Smart Wardrobe annotated
checkpoints without moving any existing tag. No force push, reset, branch,
worktree or history rewrite is used. Remote changes or a tag conflict stop
delivery rather than overwrite another developer's work.

Direct final verification commands:

```powershell
git status --short
git rev-parse HEAD
git rev-parse "smart-wardrobe-fyp-stable-v1^{commit}"
git ls-remote origin refs/heads/main refs/tags/smart-wardrobe-fyp-stable-v1 'refs/tags/smart-wardrobe-fyp-stable-v1^{}'
git ls-remote --tags origin 'smart-wardrobe*'
```

The two commit hashes and the remote peeled release-tag hash must agree for the
final release, and `git status --short` must be empty. A successful push alone
does not substitute for these checks. Post-push verification is performed after
this document is committed; it is not fabricated as an earlier observation.

## 2. Included implementation and packaging audit

The implementation commit contains **53 added/modified files** and **260
previously reviewed generated-file index removals**. The appendix lists all 53
files. Required additions include the consolidated NLP source kernel, typed
Reviewer request and feedback builders, shared adapter, registered selection
reader, exact historical resource authority, test fixtures and regression tests.
All pre-existing historical readers and authorities are retained.

All 53 staged file blobs matched the reviewed working-tree bytes exactly before
the implementation commit. The refinement change set and final report matched
the retained completion manifest. No source, numerical fixture, policy,
threshold, model or line-ending rewrite was made during release preparation.
CRLF hash-bound sources retain their bytes. Existing Markdown hard line breaks
and historical formatting warnings were not silently rewritten.

The prior 260 removals are documented individually in
[CONSOLIDATED_CLEANUP_INVENTORY.json](CONSOLIDATED_CLEANUP_INVENTORY.json): compiled
Python caches, reproducible temporary policy copies and pytest pointer entries.
This was index-only cleanup; existing local contents remain. Meaningful FYP
failure reports and test evidence were not removed. Remaining historical pytest
artefacts were inspected: the image fixtures are one-colour authored controls or
deliberate invalid-image controls, not newly uploaded wearer photographs.

### Excluded and preserved privately

- Actual `backend/.env`, frontend private environment files and machine-specific
  settings; no reusable signing secret or access token is included.
- Live SQLite databases, backups, sidecars, account records and personal wardrobe
  storage; existing user data is not transferred or overwritten.
- Private acceptance responses, authentication helpers, resource telemetry,
  signed source/account evidence and recovery snapshots outside the repository.
- New temporary extraction photos, masks/crops and model caches/downloads; no
  new weights or personal media are added by these release commits.
- Unnecessary generated files already covered by the reviewed ignore/index
  changes. Raw logs or private directories are not bulk-staged as evidence.

The complete proposed tree was checked for private-file names and credential
patterns, including UTF-16 text. No live credential/token match was found. The
tracked portable `.env` templates contain public development defaults, not this
PC's secret. Existing project checkpoints and the previously distributed public
demo assets are unchanged; they are not new live database or media exports.
Historical public evidence remains subject to its original scope and is not
promoted into genuine human validation.

## 3. Approved active configuration

| Component | Approved active implementation |
|---|---|
| Assistant grammar | `hybrid-semantic-intent-1.9.0` |
| Registered selection | `registered-wardrobe-quality-1.7.0` |
| Reviewer request | `outfit-review-request-1.5.0` |
| Reviewer feedback | `active-review-request-feedback-1.7.1` |
| Reviewer presentation policy | `review-consolidated-appearance-1.0.1` |
| Shared occasion bundle | `context_22_v2`, all 22 occasions |
| Final scoring weights | Exact relevance/compatibility/preference = `3/5, 1/5, 1/5` (60/20/20) |
| History retention | `account_completed_100_v1` |
| Student 1 extraction admission | `monitored_desktop_v1` |

Required selectors in the existing **private** `backend/.env`:

```dotenv
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=consolidated_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.5.0
SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK=1.7.1
```

Preserve every other existing setting, including activation flags, paths,
authentication secrets and device settings. The historical objective-feedback
selector is independent; it must not be overwritten with the new consolidated
feedback version. Experimental candidate access remains development-only.

Authenticated normal-browser capability checks on **6 December 2026** verified
these versions. The release audit on 7 December found the same backend/frontend
listener PIDs still serving the application, unchanged approved selectors, an
HTTP-healthy backend and unchanged reviewed sources. No fresh authenticated
session or NLP batch is claimed for the packaging audit. An attempted launcher
start refused an already occupied owned port without stopping or duplicating a
service; the existing healthy services were left running.

Existing spaCy/MiniLM resources, semantic thresholds, Student 1 models and device
configuration are unchanged. CPU NLP keeps 8 GiB preload / 2 GiB runtime RAM
admission. Extraction retains its RAM/VRAM, ownership, coordination, monitoring,
timeout and cleanup safeguards. Mandatory conditions, Unknown handling, complete
candidate enumeration, compatibility arithmetic, ranking, personalisation,
diversity and alternative lineage remain as tested.

All 13 registered historical/current resource identities matched in retained
final verification. Earlier signed results and v1/v2 lossless source proofs
retain their readers and authority. The reviewed earlier contextual reuse and
archive dispatch changes are included with their original evidence; **no new
unverified performance optimisation was introduced** during refinement or
release packaging.

## 4. Verification results retained with their actual scope

| Verification | Recorded result | Evidence/report |
|---|---|---|
| Genuine browser essential acceptance plan | **48 Pass / 0 Fail / 0 Blocked** in final scenario-level replay | Final refinement report, section 6 |
| Full affected backend scope | **500 passed / 22 skipped**, zero failures/errors | Retained `CLOSED_BACKEND.xml` and log, final report section 11 |
| Full affected browser regression scope | **113 passed / 11 skipped** | Retained `BROWSER_FINAL.json` and log |
| Additional reader/render checks | **2 passed** | Retained refined-render log |
| TypeScript | Exit 0 | Retained `TYPESCRIPT_FINAL.log` |
| Production frontend build | Exit 0 | Retained `BUILD_FINAL.log` |
| Changed-source lint | 0 errors; 5 pre-existing hook-dependency warnings | Baseline diagnostic comparison |
| Retained typed Reviewer replay | 14 results; request, requirement and objective-state parity | Retained feedback replay |
| Genuine guarded extraction | One request completed; correction, confirmation, NLP assessment and cleanup verified | Final refinement report, section 9 |
| Live data preservation | All 27 tables matched the refinement preservation baseline | Private preservation evidence |

These results were obtained during the completed implementation/refinement,
not rerun or relabelled as new testing during this packaging task. Existing
failed results, setup errors, corrected reruns and explicit skips remain
recorded. The original **43 Pass / 4 Fail / 1 Blocked** acceptance report is
unchanged. Extra controls whose wording expectations exceeded the requested UI
dimension remain marked not demonstrated. Overlapping test totals are not
summed as unique cases.

Authoritative sanitised reports:

- [Consolidated implementation](CONSOLIDATED_IMPROVEMENT_REPORT.md)
- [Original browser acceptance](CONSOLIDATED_MANUAL_ACCEPTANCE_TESTING.md)
- [Final refinement and acceptance](FINAL_REFINEMENT_AND_ACCEPTANCE_REPORT.md)

Raw private evidence is deliberately not published. No new model inference,
browser recording or synthetic validation campaign was performed for release.

## 5. Remaining known limitations

- Bounded English, spelling inventory and supported occasion scope; specialist
  interviews do not receive unrestricted suitability approval. A focused
  clarification does not imply an unimplemented multi-turn completion feature.
- Saved-style conventions and colour statements are project heuristics, not
  independent fashion validation, dress-code approval or physical suitability.
- Unknown evidence can limit a result. Suggestions are conditional categories,
  not claims that a replacement is owned or guaranteed suitable.
- The one extraction needed colour correction and missed footwear. Device
  provenance distinguishes checkpoint/top-level CPU fields from actual
  predictor/backend execution; one image does not establish general accuracy.
- Rating/alternative requests remain relatively slow because verification work
  is repeated. No quality-reducing speed optimisation was adopted.
- SQLite write contention can produce a temporary fail-closed authentication
  503. The demonstrated disposable contention was not silently treated as a
  persistent active-user database defect or repaired by weakening revocation.
- The 36 documented outdated tests were not changed or declared passed. Other
  skips, historical versions not opened, adversarial coverage and direct wearer
  usefulness validation retain the limitations in the final report.
- No 200-garment, five-second or full NFR-02 acceptance is claimed. Performance
  and capacity acceptance remain deferred, not removed or redefined.

## 6. Teammate update: existing verified Windows installation

No dependency reinstallation, model download or database replacement is required
for this release. Do not run the broad download/setup command merely to update
these source changes. Keep your own accounts, garments, preferences, history,
model assets and machine-specific configuration.

### A. Preserve local work, stop owned services and update main

Run from your existing repository root. If there are local modifications or
divergent commits, preserve/reconcile them first; do not reset, force-pull or
overwrite them. The owned stop checks for active jobs and refuses unsafe cleanup.

```powershell
$ErrorActionPreference = 'Stop'
git branch --show-current
git status --short
if ((git branch --show-current) -ne 'main') { throw 'Use your existing main checkout.' }
if (git status --porcelain) { throw 'Preserve and reconcile local changes before updating.' }

.\scripts\Start-Windows.ps1 -Stop
git fetch origin --tags
if ($LASTEXITCODE -ne 0) { throw 'Fetch or checkpoint conflict: inspect it; do not force tags.' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Branches diverged: reconcile without resetting or force pushing.' }
git status --short
git rev-parse HEAD
git rev-parse "smart-wardrobe-fyp-stable-v1^{commit}"
git tag --list 'smart-wardrobe*'
```

At delivery, HEAD and the release commit match. If main has advanced since this
release, inspect those later commits before assuming the same version. Fetching
tags retrieves both required pre-consolidation/performance checkpoints and the
other preserved rollback tags. Do not replace a conflicting local tag blindly.

### B. Change only the three required selectors

This saves a private backup outside Git, updates only those keys, and refuses
duplicate selector definitions. Do not replace the entire environment template
or copy another machine's `.env`.

```powershell
$envFile = (Resolve-Path .\backend\.env).Path
$backupRoot = Join-Path $env:LOCALAPPDATA 'SmartWardrobe\release-backups'
New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
Copy-Item -LiteralPath $envFile -Destination (Join-Path $backupRoot ('backend-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.env.private'))
$content = [IO.File]::ReadAllText($envFile)
$settings = [ordered]@{
  SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE = 'consolidated_v1'
  SMART_WARDROBE_REVIEWER_REQUEST_VERSION = 'outfit-review-request-1.5.0'
  SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK = '1.7.1'
}
foreach ($key in $settings.Keys) {
  $pattern = '(?m)^' + [regex]::Escape($key) + '[ \t]*=[^\r\n]*'
  $matchesForKey = [regex]::Matches($content, $pattern)
  if ($matchesForKey.Count -gt 1) { throw "Duplicate selector: $key. Inspect before saving." }
  $replacement = $key + '=' + $settings[$key]
  if ($matchesForKey.Count -eq 1) {
    $content = [regex]::Replace($content, $pattern, $replacement)
  } else {
    if ($content.Length -gt 0 -and -not $content.EndsWith("`n")) { $content += "`r`n" }
    $content += $replacement + "`r`n"
  }
}
[IO.File]::WriteAllText($envFile, $content, [Text.UTF8Encoding]::new($false))
```

### C. Start and verify

```powershell
.\scripts\Start-Windows.ps1
Invoke-RestMethod http://127.0.0.1:8000/health | Select-Object status
Start-Process http://localhost:3000
```

Sign in normally. Open Outfit Assistant and AI Outfit Review. In the browser's
Network panel inspect the authenticated GET responses (do not copy tokens):

| Endpoint | Required response evidence |
|---|---|
| `/api/v1/recommendations/capabilities` | `registered_wardrobe.grammar_version` = `hybrid-semantic-intent-1.9.0`; selected version `registered-wardrobe-quality-1.7.0`; semantic profile `consolidated_v1`; `context_support.bundle_id` = `context_22_v2`, count 22 |
| `/api/v1/outfit-reviews/clothes/capabilities` | `request_interpretation_version` = `outfit-review-request-1.5.0`; `request_feedback_version` = `active-review-request-feedback-1.7.1`; shared occasion count 22 |

Loading these pages/capabilities needs no extraction or generation. A Git hash
alone is not proof of loaded versions. If dependencies or model resources were
already missing before updating, diagnose that separate installation issue
before considering existing setup; do not downgrade or substitute models.

## 7. Selective rollback

1. Wait for processing/try-on/model work to be idle and stop only the owned
   backend with `.\scripts\Start-Windows.ps1 -Stop -BackendOnly`.
2. For feedback-only rollback, set
   `SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK=1.7.0`; retain request 1.5.0 and
   the consolidated Assistant selector. Start with
   `.\scripts\Start-Windows.ps1 -BackendOnly` and inspect authenticated versions.
3. Keep the additive 1.7.1 reader and frontend bindings so existing results remain
   readable. Do not rewrite signed proofs or historical feedback builders.
4. To return to this complete stable release after later changes, use the
   annotated stable tag as a comparison/recovery reference. Apply reviewed
   inverse changes or a non-destructive revert of later commits; preserve later
   unrelated teammate work. Do not reset main or blanket-checkout old trees.
5. For earlier scoped rollback commands, follow the existing `AGENTS.md` and
   rollback documentation. The pre-consolidated tag represents its old committed
   tree, not the later uncommitted source snapshot. The private pre-refinement
   snapshot retains that distinct intermediate state.
6. Code rollback never restores an old database, deletes user history, lowers
   resource floors or reauthorises an extraction. Keep all existing checkpoints.

## 8. Included file inventory

The following paths are the complete added/modified implementation payload.
The release-report commit additionally includes `docs/STABLE_FYP_RELEASE.md`.
The separate 260 generated-path removals are enumerated in the cleanup inventory.

| File | Release role |
|---|---|
| `.gitignore` | Generated-file exclusion rule |
| `backend/app/api/outfit_review_active_routes.py` | Source/configuration |
| `backend/app/api/recommendation_routes.py` | Source/configuration |
| `backend/app/application/nlp/consolidated_input.py` | Source/configuration |
| `backend/app/application/nlp/own_appearance_request.py` | Source/configuration |
| `backend/app/application/nlp/specialist_clarification.py` | Source/configuration |
| `backend/app/application/outfit_review/review_dispatch.py` | Source/configuration |
| `backend/app/application/outfit_review/review_feedback_v17.py` | Source/configuration |
| `backend/app/application/outfit_review/review_feedback_v171.py` | Source/configuration |
| `backend/app/application/outfit_review/review_request_v15.py` | Source/configuration |
| `backend/app/application/outfit_review/shared_occasion_adapter_consolidated.py` | Source/configuration |
| `backend/app/application/recommendation/config/registered_pre_consolidated_resources.v1.json` | Source/configuration |
| `backend/app/application/recommendation/registered_archive_resources.py` | Source/configuration |
| `backend/app/application/recommendation/registered_recommendations.py` | Source/configuration |
| `backend/app/application/recommendation/registered_recommendations_v13.py` | Source/configuration |
| `backend/app/development/mixed_wardrobe/semantic_category_consolidated.py` | Source/configuration |
| `backend/app/development/mixed_wardrobe/semantic_consolidated.py` | Source/configuration |
| `backend/app/development/mixed_wardrobe/semantic_consolidated_source.py` | Source/configuration |
| `backend/app/development/outfit_review_pilot/occasion_view.py` | Source/configuration |
| `backend/app/domain/value_objects/request_local_source_codec.py` | Source/configuration |
| `backend/tests/conftest.py` | Regression test/fixture |
| `backend/tests/fixtures/consolidated_correction_checks.json` | Regression test/fixture |
| `backend/tests/fixtures/consolidated_language_checks.json` | Regression test/fixture |
| `backend/tests/test_consolidated_actual_cpu.py` | Regression test/fixture |
| `backend/tests/test_consolidated_appearance.py` | Regression test/fixture |
| `backend/tests/test_consolidated_fresh_defects.py` | Regression test/fixture |
| `backend/tests/test_consolidated_handoff.py` | Regression test/fixture |
| `backend/tests/test_consolidated_interview.py` | Regression test/fixture |
| `backend/tests/test_consolidated_objectives.py` | Regression test/fixture |
| `backend/tests/test_consolidated_sports.py` | Regression test/fixture |
| `backend/tests/test_consolidated_typo.py` | Regression test/fixture |
| `backend/tests/test_context_performance_cache.py` | Regression test/fixture |
| `backend/tests/test_final_feedback_refinement.py` | Regression test/fixture |
| `backend/tests/test_registered_confirmation_evidence.py` | Regression test/fixture |
| `backend/tests/test_source_compression_boundaries.py` | Regression test/fixture |
| `backend/tests/test_source_compression_integration.py` | Regression test/fixture |
| `backend/vendor/CatVTON/.gitignore` | Generated-file exclusion rule |
| `docs/CONSOLIDATED_CLEANUP_INVENTORY.json` | Sanitised implementation/testing documentation |
| `docs/CONSOLIDATED_IMPROVEMENT_REPORT.md` | Sanitised implementation/testing documentation |
| `docs/CONSOLIDATED_MANUAL_ACCEPTANCE_TESTING.md` | Sanitised implementation/testing documentation |
| `docs/CURRENT_DEVELOPMENT_HANDOVER.md` | Sanitised implementation/testing documentation |
| `docs/FINAL_REFINEMENT_AND_ACCEPTANCE_REPORT.md` | Sanitised implementation/testing documentation |
| `docs/FINAL_SYSTEM_ARCHITECTURE.md` | Sanitised implementation/testing documentation |
| `frontend/components/OutfitReviewPilot.tsx` | Consumer interface/version binding |
| `frontend/components/PilotClothesExtraction.tsx` | Consumer interface/version binding |
| `frontend/components/PilotOccasionReview.tsx` | Consumer interface/version binding |
| `frontend/components/RecommendationResult.tsx` | Consumer interface/version binding |
| `frontend/lib/occasion-feedback-copy.ts` | Consumer interface/version binding |
| `frontend/lib/recommendation-explanation.ts` | Consumer interface/version binding |
| `frontend/lib/recommendation-messages.ts` | Consumer interface/version binding |
| `frontend/tests/consolidated-review.spec.ts` | Regression test/fixture |
| `frontend/tests/final-refined-review.spec.ts` | Regression test/fixture |
| `frontend/tests/outfit-review-pilot-analysis.spec.ts` | Regression test/fixture |
