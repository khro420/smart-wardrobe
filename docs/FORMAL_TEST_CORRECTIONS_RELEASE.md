# Formal testing corrections: Windows update and verification

This release preserves the tested correction implementation over baseline
`54ad79df9e37034903ef0388aeeb586f33bee4de`. It does not change recommendation
scoring, compatibility, personalisation, Homepage sampling, history retention,
Student 1 recognition, or the Reviewer assessment policies.

| Component | Expected authenticated capability |
| --- | --- |
| Outfit Assistant interpreter | `hybrid-semantic-intent-1.9.1` |
| Registered recommendation selection | `registered-wardrobe-quality-1.7.1` |
| Assistant semantic profile | `formal_corrections_v1` |
| Outfit Review request interpreter | `outfit-review-request-1.5.0` |
| Outfit Review feedback | `active-review-request-feedback-1.7.1` |
| Shared occasion bundle | `context_22_v2`, 22 contexts |

The new profile provides targeted vague-appearance clarification, explicit
same-garment requirement-conflict explanations, nominal category exclusions,
and canonical outerwear/dress attribute binding. Historical readers and exact
pre-correction resource authorities remain available. Unknown evidence,
ownership, model integrity, and CPU resource floors remain enforced.

## Existing working installation

Run these commands in PowerShell from your existing repository root. Do not
copy another computer's populated environment, database, signing secret, media,
or model cache. These corrections need no dependency installation, model
download, new extraction, or separate data migration.

First inspect local work. If this prints modifications, preserve and reconcile
them before pulling; do not reset or force-pull.

```powershell
git branch --show-current
git status --short
```

With processing and try-on jobs idle and a clean `main` checkout:

```powershell
.\scripts\Start-Windows.ps1 -Stop -BackendOnly
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Pull failed; resolve the Git issue before continuing.' }
git fetch origin --tags
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint fetch failed.' }
```

Update only the three selectors below. The command creates a private backup
outside Git, retains the remaining environment text, and neither invokes setup
nor writes to the wardrobe database.

```powershell
$wardrobeEnvPath = (Resolve-Path '.\backend\.env').Path
$wardrobeBackupDir = Join-Path $env:LOCALAPPDATA 'SmartWardrobe\backups'
New-Item -ItemType Directory -Force -Path $wardrobeBackupDir | Out-Null
$wardrobeBackupFile = Join-Path $wardrobeBackupDir (
    'pre-formal-corrections-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.env.private'
)
Copy-Item -LiteralPath $wardrobeEnvPath -Destination $wardrobeBackupFile
$wardrobeEnvText = [IO.File]::ReadAllText($wardrobeEnvPath)
$wardrobeSelectors = [ordered]@{
    SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE = 'formal_corrections_v1'
    SMART_WARDROBE_REVIEWER_REQUEST_VERSION = 'outfit-review-request-1.5.0'
    SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK = '1.7.1'
}
foreach ($wardrobeKey in $wardrobeSelectors.Keys) {
    $wardrobePattern = '(?m)^' + [regex]::Escape($wardrobeKey) + '=[^\r\n]*'
    $wardrobeSetting = $wardrobeKey + '=' + $wardrobeSelectors[$wardrobeKey]
    if ([regex]::IsMatch($wardrobeEnvText, $wardrobePattern)) {
        $wardrobeEnvText = [regex]::Replace(
            $wardrobeEnvText, $wardrobePattern, $wardrobeSetting
        )
    } else {
        if (-not $wardrobeEnvText.EndsWith("`n")) {
            $wardrobeEnvText += [Environment]::NewLine
        }
        $wardrobeEnvText += $wardrobeSetting + [Environment]::NewLine
    }
}
[IO.File]::WriteAllText(
    $wardrobeEnvPath, $wardrobeEnvText, (New-Object Text.UTF8Encoding($false))
)
.\scripts\Start-Windows.ps1 -BackendOnly
```

If the frontend is stopped, use `scripts/Start-Windows.ps1` to start both
services instead. The owned launcher refuses occupied ports or unverified
ownership; resolve the reported condition rather than terminating unrelated
processes. An already-running development frontend uses the updated source;
refresh its browser page. A separately managed production frontend should be
rebuilt with `npm run build` and restarted through its owning launcher.

No change to the foundational `SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE` setting
is required: the registered consumer selects the shared 22-context bundle.
Existing data paths, model/device settings, feature gates and signing secrets
must be preserved. The existing setup script recognises the new selector but
deliberately preserves older explicit selectors, including rollback choices.
Fresh installation defaults are in `backend/.env.portable` and `.env.example`.

## Verify the loaded implementation

1. Check `http://127.0.0.1:8000/health` and open `http://localhost:3000`.
2. Sign in normally and select the intended existing wearer.
3. In the browser's Network panel, inspect the authenticated GET responses for
   `/api/v1/recommendations/capabilities` and
   `/api/v1/outfit-reviews/clothes/capabilities`.
4. In the first response, check `registered_wardrobe.grammar_version`,
   `selection_version`, `semantic_context_profile`, `context_count`, and
   `context_ranking.bundle_id`. In the second, check
   `request_interpretation_version`, `request_feedback_version`, and
   `shared_occasion_policy.context_count` against the table above.

Capability reads do not load NLP or garment models. A correct environment file
alone does not prove a process has reloaded it. Do not paste access tokens into
reports or share populated configuration. Actual NLP still requires 8 GiB free
RAM before cold loading and the existing 2 GiB runtime floor.

## Verification evidence and limits

The correction task on 9 December 2026 recorded a new **78/78 revised formal
acceptance result**, separate from the original **73 Pass / 4 Fail / 1 Blocked**.
Only `TC-GR-005-R1` revises a specification: the original wearer-exclusive
expectation contradicted intentional account-wide garment sharing. No sharing
policy was changed. The other 77 specifications retained their expectations.

Additional recorded checks: 35/35 genuine focused CPU NLP controls, 29/29
production-binding tests using retained real dependency documents, 8/8 qualified
mandatory comparisons, real historical reads across 10 stored versions, and
exact/tamper-rejection checks across 13 archived resource versions. TypeScript
and production build passed. Authenticated normal runtime verification confirmed
the versions above. Original results, failed harness observations and private
raw evidence remain retained outside Git, rather than being rewritten or
published with credentials and garment media.

Browser cases used real Chromium and real application responses. Garment facts
were controlled and explicitly qualified. Reviewer cases used manual fixture
facts because the exact specified photo was unavailable; they do not establish
recognition accuracy or human fashion validation. This finite suite is not a
claim of general NLP accuracy, production readiness, or NFR-02 acceptance.

The delivery audit additionally passed 50 model-free release regressions
(29 retained dependency-binding replays and 21 archive, selector and setup
checks), standalone TypeScript validation, and a fresh production build. These
release checks did not rerun the NLP models or replace the 78-case evidence.

## Selective rollback

The annotated checkpoint `smart-wardrobe-pre-formal-test-corrections-v1` resolves
to the original baseline. All earlier checkpoints retain their meanings.

To restore the prior Assistant profile, stop only the verified owned backend
when jobs are idle, set only
`SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=consolidated_v1`, and restart it.
This selects grammar 1.9.0 / selection 1.7.0. Leave Reviewer selectors unchanged.
Keep the additive 1.7.1 reader and resource archive so new saved records remain
readable. Never reset the repository, delete historical evidence, restore an old
database over current user data, or blindly copy an entire environment backup.
