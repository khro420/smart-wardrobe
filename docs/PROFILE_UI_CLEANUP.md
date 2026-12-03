# Profile interface cleanup

Baseline: `aa49cb20d07bed6c0025bc1ab07bf8d983589787` on `main`.
Immutable annotated checkpoint: `smart-wardrobe-pre-profile-ui-cleanup`.
Registered instruction: `ROLLBACK SMART WARDROBE TO PRE-PROFILE-UI-CLEANUP`.

## Delivered interface

Three AURA-styled sections: Account information, Wearer management and information,
and Clothing preferences. The current wearer is named explicitly. Wearer creation,
archival and archived-record links remain under Manage wearers. Email remains
read-only; gender selection and category policy are unchanged.

The four ordinary preference groups share one editor: all 14 named colour swatches,
all nine style choices, all 13 specific categories and four broader groups, and
Casual/Smart casual. Category identifiers remain unchanged in requests; technical
prefixes are hidden in labels. Selections are optional and multiple. Earlier style
notes remain readable in a disclosure and are never overwritten by this editor.

Advanced preference importance (optional) starts closed. Number controls use
`step="any"`, bounds 0–1, without rounding to hundredths. Existing float precision,
zero and null/default weights survive unrelated edits. Null still means the
existing default importance of 1; it is not rewritten unless explicitly edited.
Preferences never supersede mandatory requirements. The disabled advanced
attribute-preference profile is not activated or rewritten.

Save changes and Cancel are disabled when unchanged. Clear all stages empty
selections; saving deactivates those groups using the existing clear semantics.
Cancel asks before discarding and restores saved settings. Page links, browser
unload/reload and wearer switching warn about pending edits; switching during a
save is blocked. Creating a second wearer retains the currently edited wearer
instead of silently unmounting its draft. Closing a browser can still discard an
unsaved draft if the user approves the browser's warning; drafts are not persisted
as saved preferences.

## Persistence and conflicts

Existing `/account/preferences` and `/account/preferences/{type}` APIs remain.
Additive authenticated GET/PUT `/account/clothing-preferences` binds the four-group
snapshot and revision to the authenticated owner and selected active wearer.
The complete draft is validated with the existing validators before any writes.
`BEGIN IMMEDIATE` then checks ownership, active wearer and snapshot revision,
writes every group, and projects the response under the same lock. A failed group
rolls the entire transaction back. Stale revisions return 409 without writing.
Single-group legacy API writes also invalidate the combined editor revision.

Conflicts reveal Reload latest information. Reload obtains a new revision while
retaining the pending draft, so the user must review and explicitly save again.
No automatic retry or conflict overwrite occurs. Wearer information continues
using its separate original revision contract. Exact-outfit feedback and legacy
style notes are outside the four-group write set. There are no schema changes.

## Changed files

- `frontend/app/profile/page.tsx`: sections, unchanged controls, conflict recovery,
  draft guards and wearer lifecycle presentation.
- `frontend/components/ClothingPreferencesEditor.tsx`: consolidated ordinary editor.
- `frontend/components/Layout.tsx`: cancelable notification before wearer switching.
- `frontend/lib/api.ts`: additive combined-preference types and calls.
- `backend/app/api/account_routes.py`: authenticated combined request contract.
- `backend/app/application/account/account_service.py`: shared existing write helper,
  revision projection and atomic four-group transaction.
- `backend/tests/test_profile_ui_cleanup.py`,
  `frontend/tests/profile-cleanup.spec.ts`,
  `frontend/playwright.profile-cleanup.config.ts`: disposable authenticated checks.
- `AGENTS.md` and this document: checkpoint and delivery/rollback instructions.

## Verification and preservation

| Check | Recorded result |
| --- | --- |
| Relevant backend regressions | 80 passed, 1 gated browser skip; preference normalization/scoring, account API, wearer details/archival and selected capability descriptions |
| Final changed-service tests | 12 passed, 1 gated browser skip; combined save, supported precision, invalid drafts, transaction rollback, stale revisions, ownership/isolation, original APIs, untouched feedback/legacy note and identical normalized evidence and preference score |
| Separate actual Chrome workflows | 3 passed; desktop/mobile, keyboard, complete choice inventory, precision/reload, staged clear/cancel, controlled 503, real 409 recovery, account/wearer saves and independent wearer switching |
| TypeScript / production build | Passed; temporary Next-generated TypeScript include changes removed |
| Activation | Only the owned backend restarted; existing frontend retained. Backend health, frontend Profile and OpenAPI returned 200; unauthenticated combined preferences returned 401 |
| Record integrity across restart | Every table's row digest/count and schema digest matched the read-only pre-restart snapshot |

Initial browser evidence is retained separately: a label mismatch and ambiguous
test locator were corrected; a subsequent browser run exposed the second-wearer
draft-loss issue, which was fixed and verified. No screenshots, videos or traces
were captured. Tests use disposable registered accounts and SQLite databases;
they are functional checks, not human preference or fashion validation.

Private evidence: `%LOCALAPPDATA%/SmartWardrobe/reviews/profile_ui_cleanup_20261203/`.
It includes `REGRESSION.xml`, `API_FINAL.xml`, `BROWSER_FINAL.xml`,
`browser_final/BROWSER_RESULT.json`, `BUILD_FINAL.log`, `TYPESCRIPT.log`, and
`ACTIVATION.json`. Private configuration hashes and all checkpoint refs match the
original baseline. A new homepage recommendation for an existing account was
recorded during the session; therefore the initial database byte hash does **not**
match. That record was retained. No disposable Profile account exists in the live
database; existing garment/preference modification timestamps predate this task.
The logical pre/post restart comparison proves activation preserved the current
records; it does not assert a byte-identical database over the entire session.

Assistant 1.8.0 / registered selection 1.6.1, Reviewer request 1.3.0 / assessment
1.5.0, `attribute_cleanup_v1`, shared 22-context/activity policies, exact 60/20/20,
normalization, mandatory conditions, homepage selection, 100-record retention,
Student 1 and historical readers are unchanged. The 36 unrelated outdated context
tests were not edited. No model inference or downloads occurred. No remote push.

## Rollback

1. Inspect the current tree, checkpoint and intervening changes. Preserve all tags.
2. Compare the checkpoint's Profile page, API client and Layout hunks with current
   files. Restore only reviewed UI changes without overwriting subsequent work.
   The unused consolidated component can remain; do not remove shared code blindly.
3. The additive combined endpoint can safely remain. If reverting it is required,
   review callers first and restore only its routes/service hunks; keep existing
   single-group APIs and their original transaction semantics.
4. Run relevant model-free Profile/API/browser checks and the frontend build. Use
   the owned launcher if a backend restart is necessary and processing is idle.
5. Never restore a database backup, reset preference rows, clear ratings or reset
   the repository. Existing saved selections need no migration for the earlier UI.
