# Recommendation history retention

## Contract and implementation

`account_completed_100_v1` keeps the newest **100 completed recommendation
conversations per authenticated account**, shared across wearer profiles.
`history_retention.LIMIT` is the authoritative, non-user-controlled limit.
The existing completion predicate is shared by queries and retention in
`backend/app/application/chat_history/eligibility.py`: a completed, nonblank chat,
matching owned available/saved Assistant recommendation and garment items.
Failed/incomplete conversations and homepage recommendations do not count.
Alternatives keep the existing representation: each completed alternative is its
own persisted recommendation/chat; retries are not new conversations.

FIFO uses persisted chat `created_at ASC, id ASC`. Views/search never renew age.
The inverse display ordering remains unchanged. Equal timestamps use the stable
ID as a deterministic tie-break. History remains read-only, 12 records/page.
Search sees only retained records; removed links return not-found, and an emptied
next page returns the UI to a fresh first-page query without generation.

`backend/app/infrastructure/persistence/history_retention.py:enforce` runs inside
the completing writer's transaction. Existing `BEGIN IMMEDIATE` serializes
SQLite completions; insertion and pruning commit or roll back together. Writers
for registered, integrated and development recommendations use the same hook.
No automatic inference retry is introduced. Startup `reconcile` is idempotent
and uses the same account-scoped predicate and transaction. Indexed SQL selects
only excess IDs; it does not deserialize every retained full receipt.

## Dependencies and permanent deletion

Pruning removes the chat, request/entities, full recommendation metadata,
historical garment display snapshots and unneeded proof payloads/items.
Retained records, their snapshots and signatures are not regenerated or rewritten.
No garment or image is deleted. Saved outfits and outfit items are independent;
ratings/learned preferences retain their existing independent policy.

The following minimal independent references remain, rather than hidden history:

- A `history_expired` recommendation ID and submission fingerprint preserve
  idempotency and existing visualisation references. Retrying an expired key
  refuses (410) rather than generating an outfit. It cannot restore history.
- Items needed by an existing visualisation are retained as its references.
  If a FIFO candidate is still used by queued/processing visualisation work,
  retention refuses the completing transaction atomically until that work
  finishes. It neither invalidates the job nor excludes the record from the
  limit. There is no automatic retry. Completed visualisation outputs and their
  independent snapshots remain accessible.
- The existing ten-outfit diversity window per wearer is preserved in a bounded,
  authenticated cache; its ranking semantics and scores are unchanged.
- If a retained signed alternative has a pruned parent, that parent's full proof
  is replaced with a minimal authenticated lineage boundary (identity, hashes,
  exclusion/floor state). It has no request text, catalogue, display snapshots or
  complete decision and is not an accessible history record. Readers verify its
  ownership, HMAC, exact child bindings, ordinal and version. Orphan boundaries
  are garbage-collected. Retained child receipts remain byte-for-byte unchanged.

## Activation, impact and evidence

Portable setup supplies:

```dotenv
SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=account_completed_100_v1
```

An explicit existing `disabled` selection is preserved. The code default is
disabled for old unconfigured runtimes. Retention can be disabled independently
of the NLP corrections. Enabling it and starting the owned backend performs the
normal transactional reconciliation; no separate destructive table migration
or manual SQL deletion is required.

Initial read-only inspection on 3 December 2026 found one account with 128
completed records: 28 oldest records would be removed. Private record IDs,
request texts, paths, backup and diagnostic evidence stay outside Git. Final
activation counts and verification results are recorded in the companion
[correction report](MANUAL_UI_TEST_CORRECTIONS.md).

## Backup and recovery

Before enabling against an existing database, inspect exact eligible counts and
dependent proof/visualisation references. Use SQLite's backup API to create a
consistent private backup outside Git, from the configured database (resolve
relative paths from `backend`). Verify the backup with `PRAGMA integrity_check`,
compare table counts/digests with its captured read snapshot, and test opening a
separate recovery copy. Record the private backup's SHA256 and protect its data.
Do not copy a running SQLite main file while ignoring its WAL.

Code/config rollback cannot reverse permanent deletion. Recovery requires a
separately approved database action: stop the owned backend, back up the current
database, compare changes since the pre-retention backup and choose either an
explicit full restore or reviewed selective recovery. A full restore would also
discard later writes; never do it silently. Do not automatically restore deleted
history or overwrite newer ratings, wardrobe records or experiments. Keep
retention disabled during approved recovery to avoid immediate reconciliation.
The existing media files need no rollback because retention never deletes them.

## Verification scope

Disposable SQL controls cover 0/99/100/150 records, users/wearers, excluded failures,
equal timestamps, rollback, concurrent completion, search/pagination/deleted links,
independent saved outfits/preferences, diversity and repeated reconciliation.
Disposable authenticated API tests cover actual signed alternatives, retained
receipt integrity, expired retries and normal completing-writer enforcement.
These are software/storage guarantees, not evidence of fashion accuracy.

| Required scenario | Executable evidence |
|---|---|
| 0, 99 and 100 records before completion | `test_completion_keeps_newest_account_limit` (parameterized) |
| 150 existing records; restart/repeated reconciliation | `test_reconcile_150_existing_records_is_idempotent_across_restart` |
| Multiple users and wearer profiles | `test_account_scope_across_wearers_never_prunes_another_user` |
| Failed or incomplete recommendation | `test_failed_and_incomplete_requests_do_not_count` |
| Idempotent retry and normal completing-writer hook | `test_completion_hook_prunes_inside_normal_api_transaction_and_retry_is_idempotent` |
| Alternative with a deleted parent; retained signed integrity | `test_signed_retained_alternative_survives_parent_pruning_without_rewriting` |
| Concurrent completions | `test_concurrent_completions_are_serialized_inside_sqlite_transaction` |
| Failed insertion / transaction | `test_duplicate_submission_rolls_back_without_extra_pruning`, `test_failure_after_pruning_rolls_back_insertion_and_all_deletions` |
| Equal timestamps | `test_identical_creation_timestamps_use_stable_identifier_order` |
| Search, pagination, deleted links and retained payloads | `test_search_pagination_deleted_links_and_retained_payload_integrity` |
| Saved outfits, feedback/preferences, garments, media and diversity | `test_outfits_feedback_garments_media_and_diversity_survive`, `test_old_wearer_diversity_window_survives_account_pruning`; authenticated API test preserves actual saved vote data |
| Visualisation references and in-flight protection | `test_inflight_visualisation_is_not_invalidated_and_completed_references_survive` |
| Unicode receipt canonicalisation | `test_retention_uses_the_original_signed_receipt_unicode_canonicalization` |
| Actual UI: 100 records, nine pages, search and read-only restoration | `frontend/tests/manual-corrections.spec.ts` normal consumer workflow |
| Stale/emptied older page recovery | Same browser spec, second test; only the emptied-page response is mocked and explicitly labelled |

Backend test files: `backend/tests/test_history_retention.py` and
`backend/tests/test_history_retention_integration.py`. The existing authenticated
history/feedback/ownership regressions are also retained. Failed test runs are
preserved privately; see the companion report for final execution counts.

## Verified local reconciliation, 3 December 2026

Activated through normal owned-backend startup after disposable tests and the
private backup/recovery check. Exactly 28 oldest legacy integrated conversations
were removed: one account changed from 128 to 100. The retained IDs are exactly
the expected newest 100. All retained rows and all 90 signed historical records
are unchanged; all 100 histories open without model execution. All 17 protected
tables and independent submission fingerprints match the backup. SQLite
integrity is OK, with no foreign-key violations. No referenced media was deleted.
No separate destructive migration or manual live DELETE was executed.

SQLite may reuse freed pages without immediately shrinking the database file;
no VACUUM, secure-erasure claim or automatic backup deletion is part of this
policy. The explicitly retained private recovery backup is not an accessible
application history store.
