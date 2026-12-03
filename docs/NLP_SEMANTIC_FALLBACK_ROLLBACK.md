# Reversible executable MiniLM context interpretation

## Recognized user command

**ROLLBACK SMART WARDROBE NLP TO PRE-ACTIVE-MINILM V1**

Checkpoint: annotated tag `smart-wardrobe-pre-active-minilm-v1`, commit
`88bef0fefc7d09294e82060de46bb5d97b9b38fe`.
The tag must never be moved or overwritten.

## Preserved stable configuration

The stable consumer path is `registered-wardrobe-quality-1.2.1`, interpreter
`hybrid-semantic-intent-1.4.5`, with:

```dotenv
SMART_WARDROBE_RECOMMENDATION_PROFILE=registered_wardrobe_quality_v1
SMART_WARDROBE_REGISTERED_PRACTICAL_ENABLED=true
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=stable_source_v1
```

The last setting is additive: its absence also selects the stable source path.
Keep every other environment setting intact. Reviewer request 1.2.8 and its
assessment, Student 1, resources, scoring and database must not be rolled back.

## Safe procedure

1. Inspect `git status --short`, current HEAD and `git show --no-patch
   smart-wardrobe-pre-active-minilm-v1`. Verify the peeled tag equals the SHA
   above. Preserve unrelated dirty work before any source restoration.
2. Prefer configuration-only rollback: set only
   `SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=stable_source_v1` in the ignored
   local backend `.env` and any explicitly used startup override. Do not restore
   an entire old `.env` or copy signing secrets. The pre-upgrade value was absent.
3. The original `semantic_general.py`, `semantic_general_source.py`,
   `semantic_structured.py`, `semantic_model.py` and
   the v4 selection/scoring logic remain unchanged. Its source-restoration
   import additionally uses the existing exact historical-resource reader,
   necessary because dispatch source is part of the catalogue fingerprint.
   Keep this narrow compatibility fix and the pinned checkpoint resource entry.
   Inspect diffs against the tag. If later changes genuinely require source rollback, restore only
   the affected reviewed hunks after preserving subsequent legitimate work.
   Keep additive historical readers for any results made with the new version.
4. Keep the new files and version readers inactive where safe. Do not delete
   proof rows, alter signatures, migrate historical records, reset IDs or run
   current NLP to rewrite old outcomes.
5. Inspect the owned-service record and process creation identities. Use
   `scripts/Start-Windows.ps1 -Stop -BackendOnly`, then
   `scripts/Start-Windows.ps1 -BackendOnly` only after verifying the backend is
   owned and processing/VTON jobs are idle. Preserve the frontend and unrelated
   applications. No model inference is needed to inspect capabilities.
6. Verify `/health`, frontend access, authentication and authenticated
   recommendation capabilities. Normal new requests must advertise
   `registered-wardrobe-quality-1.2.1` / `hybrid-semantic-intent-1.4.5`.
7. Run focused model-free regressions for active dispatch, historical signed
   reading, requirements, quality ranking and shared Reviewer isolation.
   Use disposable databases and an isolated environment; older fixture suites
   must not inherit the live activation selectors. Genuine NLP execution still
   requires its unchanged 8 GiB preload / 2 GiB runtime admission.
8. Report checkpoint SHA, selected versions, actual checks, unresolved issues
   and files/configuration changed. Do not push without authorization.

Never use `git reset --hard`, force-push, blanket file restoration, database
replacement or automatic model retries. Rollback means restoring the preserved
consumer behaviour, not erasing subsequent repository history.

## Upgrade boundary

`active_minilm_v1` is a separately versioned, opt-in consumer implementation.
It may be activated only after genuine calibration/held-out evaluation and
integration evidence. Until then the stable profile remains selected.
Private execution evidence is stored outside Git under the local SmartWardrobe
reviews directory. It must not be committed with credentials or private data.

## Additional pre-correction checkpoint

The separate annotated checkpoint
`smart-wardrobe-active-minilm-v1.5.0-pre-correction` preserves commit
`aa6400001e0c653283d0356f0d3a946499b9172e`. Never move or overwrite it.
It retains interpreter 1.5.0 / selection 1.3.0. Select
`SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=active_minilm_v1` to restore that
profile, then use the same owned-service procedure and verify capabilities.
It includes the known manual-test limitations documented in the correction
report; its signed historical records remain readable after correction.

The corrected profile `active_minilm_v2` selects interpreter 1.5.1 / selection
1.3.1. Portable setup preserves all three explicit selections. The original
rollback phrase above continues to mean the **original** stable 1.4.5 profile,
not this newer pre-correction checkpoint. Preserve additive historical readers,
both exact resource manifests and unrelated changes during either rollback.

## Occasion expansion rollback

**ROLLBACK SMART WARDROBE TO PRE-OCCASION-EXPANSION**

The immutable annotated `smart-wardrobe-v1.5.1-pre-occasion-expansion` tag points
to `eb51ee4b0a47667ec96d8c52b055019a63c6fd85` (1.5.1 / selection 1.3.1).
Set only `SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=active_minilm_v2` in the
ignored local backend environment. Keep the pre-existing `context_18_v1`
assistant setting and all Reviewer, Student 1, resource and database settings.
Use the owned backend restart and capability checks above, verifying 1.5.1 /
selection 1.3.1. Retain additive catalogue/schema/historical readers inactive;
do not delete expanded-context history or move any checkpoint. If source
restoration is necessary, review only affected hunks and preserve subsequent
teammate work. Run the existing model-free regression suites; no GPU inference
is needed for rollback. The original rollback phrase still means original
1.4.5, not 1.5.1.

## Shared occasion and optional-role rollback

**ROLLBACK SMART WARDROBE TO PRE-SHARED-OCCASION-POLICY**

The annotated immutable `smart-wardrobe-v1.6.0-pre-shared-occasion-policy` checkpoint
points to `02516b7117c858a484687cdfc7ffa90a61206c3a`. Set only:

```dotenv
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=occasion_expansion_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.8
```

Preserve all other settings. Restart only the owned backend with the documented
Windows launcher, then verify Assistant 1.6.0 / selection 1.4.0 and Reviewer
request 1.2.8 / assessment 1.4.8 through authenticated capabilities. Each selector
is independent. Keep additive source/policy versions and historical readers so
new saved records remain accessible. Do not reinterpret or migrate old records.
If source restoration is necessary, inspect this checkpoint and restore only
reviewed affected hunks, retaining teammate work and all user data. Do not move
tags, reset Git, force push or delete evidence. The earlier two commands keep
their original meanings. No model inference is required for rollback.

## Manual UI correction / retention rollback

**ROLLBACK SMART WARDROBE TO PRE-MANUAL-TEST-CORRECTION**

The immutable annotated `smart-wardrobe-v1.7.0-pre-manual-test-correction` tag
preserves `f8c3708` (Assistant 1.7.0 / selection 1.5.0; Reviewer 1.2.9 / 1.4.9).
Set only the necessary selectors in the ignored backend environment:

```dotenv
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=shared_occasion_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.9
SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=disabled
```

Each can be rolled back independently. Restart only the owned backend using
`scripts/Start-Windows.ps1 -Stop -BackendOnly`, then `-BackendOnly` and verify
authenticated capabilities. Keep the global `context_18_v1` setting, model and
Student 1 configuration unchanged. Preserve the additive archive readers,
retention lineage boundaries, resource manifests and schema so retained records
remain readable. Do not reset Git, move tags or restore the whole checkpoint.

**Application rollback does not restore permanently pruned history.** Read
[the recovery procedure](RECOMMENDATION_HISTORY_RETENTION.md) before any database
recovery. Never overwrite newer data or silently recreate expired records.

## Occasion category preferences rollback

**ROLLBACK SMART WARDROBE TO PRE-CATEGORY-PREFERENCES**

The immutable annotated `smart-wardrobe-v1.7.1-pre-category-preferences` points
to `e8fdbba91ac3e93876d55b9f051908859cdbdbc1`. It preserves Assistant interpreter
1.7.1 / selection 1.5.1 / explanation 1.0.1 and Reviewer 1.2.10 / 1.4.10.

Restore only the necessary ignored backend selectors:

```dotenv
SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=manual_corrections_v1
SMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.10
```

Keep `context_22_v2` feature policies, the global context setting, Student 1,
model/device configuration and `account_completed_100_v1` retention unchanged.
Restart only the owned backend with `scripts/Start-Windows.ps1 -Stop -BackendOnly`
then `scripts/Start-Windows.ps1 -BackendOnly`. Verify the above versions through
authenticated read-only capabilities. This requires no model inference.

The additive versioned consumers and exact historical resource manifests must
remain available so existing and newer signed records retain their readers.
If source restoration is necessary, inspect the tag and restore reviewed hunks
only. Never reset the tree, move a tag, overwrite unrelated work, restore a
database automatically, delete evidence or recreate pruned conversations.
Earlier rollback commands keep their existing meanings.


## Garment attribute cleanup rollback

**ROLLBACK SMART WARDROBE TO PRE-ATTRIBUTE-CLEANUP**

The immutable annotated `smart-wardrobe-v1.8.0-pre-attribute-cleanup` preserves
`2e6bb43f592637dbd86a2f8c51fac4ba6eb6eefa`, including Assistant 1.8.0 / selection
1.6.0 and Reviewer 1.3.0 / assessment 1.5.0.

Set only `SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=activity_category_v1` in the
ignored local backend environment. Keep the Reviewer, shared context/activity,
Student 1, resource, scoring and history-retention settings unchanged. Use
`scripts/Start-Windows.ps1 -Stop -BackendOnly`, then
`scripts/Start-Windows.ps1 -BackendOnly`; verify authenticated capabilities show
Assistant 1.8.0 / selection 1.6.0 and the unchanged Reviewer.

If the interface also needs restoration, review only the affected Add/Edit,
colour-family and contextual-control hunks against this tag. Preserve unrelated
work. Keep the additive selection 1.6.1 reader and exact pre-cleanup resource
manifest so both old and new saved records remain verifiable. Owner colour
confirmations remain stored; the older selector does not apply that new named
colour authority. Do not rewrite snapshots, delete confirmations, restore a
database, move tags, reset Git or force push. No inference is needed. Earlier
rollback commands retain their original meanings.


## Garment edit modal rollback

**ROLLBACK SMART WARDROBE TO PRE-EDIT-MODAL**

The immutable annotated `smart-wardrobe-pre-edit-modal` preserves
`3faeecade3beaf8eb4bd52bedc4bb02c9b6cf601` (Assistant 1.8.0 / selection 1.6.1,
Reviewer request 1.3.0 / assessment 1.5.0). This change needs no selector rollback.
Keep `attribute_cleanup_v1` and every model/resource/history setting unchanged.

Inspect the working tree and tag first. Restore only reviewed modal/wardrobe UI
hunks and, if necessary, the additive atomic appearance/wedding PATCH fields and
helper refactor. Preserve subsequent teammate work and all older checkpoint tags.
If reverting backend code, use the owned backend-only shutdown/start procedure
above, then check health, capabilities and the original separate observation API.
Keep all saved colour, style, appearance and contextual evidence: the existing
standalone readers and source schemas remain compatible. Never reset Git, move
the tag, overwrite a database, delete historical records or force push. No model
inference is required. Earlier rollback commands keep their original meanings.
