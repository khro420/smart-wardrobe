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
