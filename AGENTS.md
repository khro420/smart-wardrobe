# Smart Wardrobe repository instructions

## Stable NLP rollback command

If the user issues this exact instruction:

`ROLLBACK SMART WARDROBE NLP TO PRE-ACTIVE-MINILM V1`

follow [docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md](docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md).
The immutable annotated checkpoint is `smart-wardrobe-pre-active-minilm-v1`.
Inspect the tree and checkpoint first. Prefer the documented stable activation
profile; preserve unrelated work, user data, historical records and teammate
changes. Never use a destructive reset, force push or blanket checkout.

Do not run garment/GPU inference for an NLP rollback. Preserve the existing CPU
model admission floors. A rollback does not authorize unrelated changes.

## Occasion expansion rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-OCCASION-EXPANSION`, follow
[docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md](docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md).
The annotated checkpoint `smart-wardrobe-v1.5.1-pre-occasion-expansion` is immutable.
Restore only the documented 1.5.1 activation setting and affected reviewed hunks;
preserve historical readers, unrelated work, user data and both earlier tags.

## Shared occasion policy rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-SHARED-OCCASION-POLICY`,
follow [docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md](docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md).
The immutable annotated checkpoint is `smart-wardrobe-v1.6.0-pre-shared-occasion-policy`.
Restore the documented Assistant and Reviewer selectors independently; retain
additive historical readers, unrelated work and user data. Never reset the tree.

## Manual-test correction and retention rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-MANUAL-TEST-CORRECTION`,
follow [docs/RECOMMENDATION_HISTORY_RETENTION.md](docs/RECOMMENDATION_HISTORY_RETENTION.md)
and [docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md](docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md).
Preserve the immutable `smart-wardrobe-v1.7.0-pre-manual-test-correction` tag.
The Assistant, Reviewer and retention selectors can be restored independently.
Keep additive signed-history/capsule readers and schema. Code rollback does not
restore deleted history. Never overwrite subsequent user data with a backup or
silently reset records. Earlier rollback commands retain their original meaning.

## Occasion category preference rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-CATEGORY-PREFERENCES`, follow
[docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md](docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md).
Preserve the immutable annotated `smart-wardrobe-v1.7.1-pre-category-preferences`
checkpoint. Restore only Assistant `manual_corrections_v1` and Reviewer
`outfit-review-request-1.2.10` selectors as needed. Keep additive readers and
unrelated changes. History retention remains `account_completed_100_v1`;
rollback never restores deleted history or overwrites current user data.


## Garment attribute cleanup rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-ATTRIBUTE-CLEANUP`, follow
[docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md](docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md).
Preserve the immutable annotated `smart-wardrobe-v1.8.0-pre-attribute-cleanup`
checkpoint at `2e6bb43f592637dbd86a2f8c51fac4ba6eb6eefa`. Restore only the
Assistant selector `activity_category_v1` and reviewed attribute UI hunks if
needed. Keep new signed-history readers, owner confirmation records, all user
data, other selectors and all earlier checkpoints. Never reset the tree or
restore a database to roll back interface changes.


## Garment edit modal rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-EDIT-MODAL`, follow
[docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md](docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md).
Preserve the immutable annotated `smart-wardrobe-pre-edit-modal` checkpoint at
`3faeecade3beaf8eb4bd52bedc4bb02c9b6cf601`. Restore only reviewed modal/UI and
additive atomic-save changes if needed. Preserve the 1.6.1 colour-family reader,
all current confirmation records, data, selectors and older rollback checkpoints.
Do not reset Git, restore a database or delete evidence to roll back the modal.

## Profile interface rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-PROFILE-UI-CLEANUP`, follow
[docs/PROFILE_UI_CLEANUP.md](docs/PROFILE_UI_CLEANUP.md). Preserve the immutable
annotated `smart-wardrobe-pre-profile-ui-cleanup` checkpoint at
`aa49cb20d07bed6c0025bc1ab07bf8d983589787`. Restore only reviewed Profile UI
hunks; the additive atomic preference API may remain for backward compatibility.
Preserve all preferences, exact-outfit ratings, wearer records, configuration,
historical evidence and earlier checkpoints. Never reset Git, restore a database
or delete records to roll back the interface.

## Assistant interface rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-ASSISTANT-UI-CLEANUP`, follow
[docs/ASSISTANT_UI_CLEANUP.md](docs/ASSISTANT_UI_CLEANUP.md). Preserve the immutable
annotated `smart-wardrobe-pre-assistant-ui-cleanup` checkpoint at
`da9224843a1f2b8f54befa79cc6e5f6983b3fd4d`. Restore only reviewed Assistant,
History navigation, presentation and Profile slider hunks. Preserve all saved
records, wearer preferences, exact weights, pending typed drafts, configuration,
historical readers and earlier checkpoints. Never reset Git, restore a database
or rerun inference to roll back the interface.

## Reviewer intent rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-REVIEWER-INTENT`, follow
[docs/REVIEWER_INTENT_UPGRADE.md](docs/REVIEWER_INTENT_UPGRADE.md).
Preserve annotated checkpoint `smart-wardrobe-pre-reviewer-intent-v1` at
`c55db9614bd8dcb83e656c206df9ba2071f4e2a2`. Restore the documented
Reviewer selector independently. Preserve user data, historical readers,
Assistant settings and later work.

## Objective feedback rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-OBJECTIVE-FEEDBACK`, follow
[docs/REVIEWER_OBJECTIVE_FEEDBACK.md](docs/REVIEWER_OBJECTIVE_FEEDBACK.md).
Preserve annotated checkpoint `smart-wardrobe-pre-objective-feedback-v1` at
`a2ca17f41981192d0d5d3fe6d7aec0854364663a`. Restore only the documented
feedback selector and preserve request interpretation, current user data,
historical readers and later work.

## Final Reviewer refinement rollback

If the user issues `ROLLBACK SMART WARDROBE TO PRE-REVIEWER-FINAL`, follow
[docs/REVIEWER_FINAL_REFINEMENT.md](docs/REVIEWER_FINAL_REFINEMENT.md).
Preserve annotated checkpoint `smart-wardrobe-pre-reviewer-final-v1` at
`42ecafa751052965a16ba70b7fe6b49bcf9ddacf`. Restore the documented feedback
selector independently, preserving interpretation, user data, later work and
all historical checkpoints.
