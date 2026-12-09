# Selector and historical-data rollback

Wait until processing and try-on work is idle. Stop only owned services with
`./scripts/Start-Windows.ps1 -Stop -BackendOnly`. Preserve the current database,
wearer preferences, uploaded media, configuration, model assets and Git tags.

For the latest formal-testing corrections release, use the
[focused update and rollback runbook](FORMAL_TEST_CORRECTIONS_RELEASE.md).
Leave `formal_corrections_v1` unchanged during a feedback-only rollback;
restoring Assistant `consolidated_v1` is a separate, deliberate language rollback.
The older consolidated release combinations below remain available.

For a feedback-only rollback, set
`SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK=1.7.0`. Keep Reviewer request
`outfit-review-request-1.5.0` and Assistant `consolidated_v1` selected. Restart
with `./scripts/Start-Windows.ps1 -BackendOnly` and check authenticated
capabilities. Keep the additive 1.7.1 reader and frontend bindings so saved
results remain readable.

To roll back the consolidated language consumers, independently set the
Assistant profile to `shopping_purpose_v1`, the Reviewer request to
`outfit-review-request-1.4.0`, and its objective feedback to `1.6.2`. Preserve
all additive historical readers, source authorities, owner confirmations and
signed records. Apply only reviewed UI changes when needed; preserve unrelated
later work and existing drafts. Verify the selected capabilities after restart.

For policy-cache rollback, first preserve the exact current resource identities
for affected registered versions and retain readers for both pre- and
post-optimisation identities. Verify historical reads and exact selection
parity, then reverse only reviewed cache changes. Follow
[the context performance runbook](ASSISTANT_CONTEXT_PERFORMANCE.md) for its
specific procedure. A compression rollback must retain the v2 read path if a
v2 table has ever been written; do not rewrite signed history without a
separately reviewed migration.

Use the annotated stable tag as a comparison or recovery reference. Apply
reviewed inverse changes or a non-destructive revert, never a blanket checkout
or reset. The scoped rollback commands in [AGENTS.md](../AGENTS.md) and their
linked runbooks keep their original meanings. Code rollback does not restore
deleted history, authorize database restoration, lower resource floors, or
authorize new inference.
