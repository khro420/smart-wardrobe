# E16C: inactive visible-attribute candidate

This is CPU-only preparation for one separately approved offline experiment.
It does not register a pilot/production profile, load a model, launch a worker,
change observation history or clear Quick Preview's one-attempt photo receipt.

`backend/app/development/outfit_review_pilot/attribute_candidate.py` provides:

- `prepare(record, png)`: verifies the retained completed baseline envelope,
  observation/image identities and safe E16B person/garment scope. It prepares
  the exact same oriented full-image bytes with versioned generic instructions.
- `decoding_schema()`: copies the current schema and makes the existing style
  field explicit for each item. Unknown is still valid. All vocabularies and
  other schema requirements remain unchanged.
- `parse_candidate(plan, raw, run)`: binds a future result to the frozen prompt,
  model/projector/runtime and distinct run ID, reuses strict observation parsing
  and exact-label normalization, rejects omitted style, and withholds the result
  as research proposals. It never merges sources or confirms facts.

Versions: `offline-attribute-observation-e16c-0.1.0` and
`visible-attribute-attention-e16c-0.1.0`. The production prompt/schema and E16B
partial proposals are unchanged. No model output improvement has been measured.

## Intended comparison

Exactly one candidate call versus the retained exposed E16A baseline. No baseline
rerun or prompt sweep. Same model, projector/runtime, full pixels, 32 GPU layers,
CPU projector, context 6144, image token bound 1024, output cap 2000 and sampling.
New generic instructions focus on each garment's visible hues/pattern/style
separately. Category uncertainty must not force unknown unrelated attributes, but
unsupported attributes must still abstain. Style is subjective interpretation,
not measured material, fit or athletic function. No wearer answers, occasion,
previous category guesses or expected colours/patterns/styles enter the prompt.

The existing colour array is an **unordered palette**. It can retain smaller
visible accents; it cannot independently establish primary/secondary importance
or area coverage. Do not promote array order into dominance evidence.

The existing image decoder preserves full-image resolution. Model image-token
allocation can still limit detail, but this has not been established as the cause
of abstention. Region crops remain a separate option needing reliable localization;
do not combine a crop change into this single-variable candidate comparison.

## CPU colour support is unavailable for the retained photo

Student 1's existing colour analyzer accepts masks and returns RGB/hex clusters.
Its unmasked path filters pure black and can be dominated by background. The
retained Qwen rectangles are not segmentation masks. This candidate therefore
produces **no** CPU-derived colour label for the real photo. It does not call
YOLO, segmentation or VTON. A future CPU colour adapter would need independently
reliable, image/garment-bound nonempty masks and uncertainty handling first.
The existing pipeline does not provide automatic pattern/style estimates.

## Safety and interpretation

The prepared plan is not authorization. There is no execution entry point here.
A future one-off driver requires separate fresh games-closed/GPU permission and
must use the unchanged guarded Qwen runner/OwnedJob path, fresh asset verification,
8 GiB preload RAM, 2 GiB runtime RAM, 512 MiB free VRAM, quiet activity and Student 1
job checks, serialized ownership, cleanup and no retries. Resource failure stops
the attempt. No re-upload or new Quick Preview analysis request bypasses its slot.

Keep raw/normalized candidate output separate from the baseline. Match physical
garments independently before comparing attributes; equal item IDs are not proof
of identity. Measure coverage, incorrect claims, omissions, Unknown and subjective
style differences separately. User corrections remain authoritative. No numerical
fashion scores, production activation or claims of accuracy from valid JSON.

## Focused CPU checks

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_outfit_review_attribute_candidate.py -q -p no:cacheprovider
```

One optional private test uses `SMART_WARDROBE_E16B_PRIVATE_FIXTURE` pointing to
the protected retained result outside Git. It skips explicitly when unavailable.
Do not commit the real photo, raw response, private plan or wearer reference.

The existing Quick Preview remains usable with manual attributes. Integrating or
publishing this candidate requires real evidence and separate approval; this
preparation does not change the active observer or Feedback 1.2.
