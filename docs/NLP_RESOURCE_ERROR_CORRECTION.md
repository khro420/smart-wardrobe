# Live NLP resource-error diagnosis and correction

Baseline: `bdd7614` on `main`. This is an error-classification correction, not a
new interpreter, occasion policy, scoring profile or model installation.

## Proven failure mechanism

The shared CPU guard raised `semantic_model.ModelUnavailable` when available RAM
was below the existing floor. `mixed_wardrobe.store.Store.recommend` caught every
`ModelUnavailable` and returned `FixtureError('SemanticInterpreterUnavailable',503)`.
The frontend correctly displayed the existing message for that code: models were
unavailable or failed integrity checks. A memory refusal therefore looked like
missing/corrupt models even though no model loading or parsing had begun.

At the initial diagnosis, available RAM was 5.84 GiB. Four real cold-guard calls
all raised:

```text
ModelUnavailable: SemanticResourceUnavailable: free 8 GiB before loading,
or retain 2 GiB while running
```

The model cache remained empty. After the user freed memory, the first recheck
was 7.55 GiB and execution stayed deferred; the next was 8.67 GiB and permitted
the measured run. No application was terminated to obtain admission.

The original owned-backend logs retained two HTTP 503 responses but not their
exception chains or contemporaneous RAM samples. Those original measurements
cannot be reconstructed. The masking defect and current low-RAM refusal were
reproduced directly; static verification and subsequent actual inference found
no missing/corrupt asset or device failure. This distinction matters when
describing the original incident's evidential limits.

`bdd7614` changed frontend/navigation/presentation and tests, not backend NLP.
The shared guard originated in `bb6683e`. Older per-version guards returned a
resource-specific `FixtureError` directly; the shared guard instead used the
broader model exception. A cold process needs 8 GiB admission whereas an already
loaded process uses the 2 GiB runtime floor. That difference can explain earlier
success without any model change; the retained logs do not establish the exact
cache/RAM state of every earlier successful request.

## Correction

- `backend/app/application/nlp/cpu_resource_guard.py`: introduce a typed
  `SemanticResourceUnavailable(ModelUnavailable)` for memory refusals. Retain
  every admission boundary, CPU-device check and owned forward-hook cleanup.
  Log only the refusal stage and available/required bytes, never the request,
  account, credentials, model paths or exception contents.
- `backend/app/development/mixed_wardrobe/store.py`: translate this subtype to
  the existing `SemanticResourceUnavailable` API code at both initial proposal
  and independent locked reconstruction. Other model failures still return
  `SemanticInterpreterUnavailable`, HTTP 503, without fallback.
- `backend/tests/test_nlp_resource_failures.py`: prevent loading below the floor,
  verify safe diagnostics, preserve genuine integrity/version/unknown failures,
  exercise authenticated route propagation and complete rollback at both phases.

The existing frontend already provides the correct memory-specific message for
the resource API code; no frontend change or rebuild is needed. Reviewer callers
still catch the same `ModelUnavailable` base class. No integrity check is bypassed.

## Runtime and asset verification

The owned backend initially ran PID 44832, under the verified Windows launcher
and expected checkout/interpreter. Its process identity matched the ownership
manifest. The active selectors remain `attribute_cleanup_v1`,
`registered_wardrobe_quality_v1` and Reviewer request 1.3.0. The selected consumer
versions remain Assistant 1.8.0, selection 1.6.1 and Reviewer assessment 1.5.0.
The legacy global context selector remains separate from the registered
consumer's `context_22_v2` bundle and 22 supported occasions.

All 33 pinned spaCy/MiniLM files matched their expected sizes and SHA256 values:

| Item | Verified identity |
| --- | --- |
| MiniLM | `cross-encoder/nli-MiniLM2-L6-H768` |
| Revision | `b95119ce93d3e065de6214e38cd4a97b0f2f2c6d` |
| Assets | `backend/models/semantic_nlp/nli` |
| spaCy runtime/model | `spacy 3.8.18`, `en_core_web_sm 3.8.0` |
| Other runtime | `transformers 4.53.2`, `torch 2.11.0+cu128`; observed NLP device CPU |

The `sentence-transformers` package is absent but is not used by this loader: it
loads the pinned cross-encoder directly through Transformers. Nothing was
installed, downloaded, replaced or repinned. All 11 registered historical resource
identities were compared before/after and remain identical.

## Actual model and authenticated API results

First, the four requested language cases ran through the active guarded proposal
and typed-document methods with the actual spaCy/MiniLM models. Next, the normal
authenticated API path was exercised using the same active configuration and a
private disposable account/database. NLP was genuine; observer wrappers retained
the real model objects and all inputs/outputs. Declared synthetic detector and
representation fixtures, followed by the actual correction/confirmation APIs,
populated the disposable garments. No Student 1 recognition model executed.
These records are software controls, not real wearer judgments or model-accuracy
evidence. No production bearer or live user records were used for mutation checks.

| Request | Observed interpretation | Final disposable API |
| --- | --- | --- |
| `I'm going shopping.` | Deterministic `everyday.shopping`; actual dependency parsing; no MiniLM forward | 201 Selected |
| `I want to look smart casual.` | Explicit smart-casual style condition for selected garments; no occasion invented; no MiniLM forward | 201 Selected |
| `I want to look smart` | Existing compiler requires clarification, reason `semantic_clarification_required`; no MiniLM forward | 422 UnsupportedRequest with that clarification reason |
| `I'm heading out for some retail therapy.` | MiniLM fallback resolves `everyday.shopping` under unchanged thresholds | 201 Selected |

The direct four-case run used a terminal full stop for the third request; the
authenticated API used the exact original unpunctuated wording. Both returned
the same clarification reason. They are repeated focused checks, not independent
NLP-accuracy samples. No interpretation was substituted to make the case pass.

The direct run observed one MiniLM forward for retail therapy. The authenticated
API observed two for that case because the existing independent pre-write
reconstruction rechecks the proposal. Known context/style cases use dependency
parsing without a MiniLM classification forward. The shared loader still eagerly
loads the pinned NLP bundle and enforces 8 GiB cold admission even for those cases;
lazy loading or lower thresholds were not introduced.

An initial empty-wardrobe API probe returned `NoEligibleGarments` before parsing
and loaded no models. It is retained separately and is not counted as NLP evidence.

| Measurement | Direct interpreter | Authenticated disposable API |
| --- | --- | --- |
| Available RAM at admission | 8.61 GiB | 8.49 GiB |
| Minimum observed available RAM | 7.06 GiB | 7.58 GiB |
| Peak process working set | 974.7 MiB | 1007.3 MiB |
| Measured model initialization | 29.50 s | 9.41 s |
| Whole measured run | 30.79 s | 19.98 s |
| Device | CPU | CPU |

The second initialization benefited from already-read local files; these are
diagnostic observations, not performance acceptance results. The 2 GiB runtime
floor remained intact. Processes ended after verification; no persistent test
model worker was added.

## Verification, delivery and limits

229 focused backend regressions passed, covering resource boundaries, forward
refusal/hook removal, typed failure propagation, transaction rollback, shared
occasion handling and signed historical readers. No unrelated outdated context
expectations were edited. No screenshot, video or browser trace was captured.

Private evidence is under
`%LOCALAPPDATA%/SmartWardrobe/reviews/live_nlp_failure_20261203/`:
`PROCESS.private.json`, `MODEL_FILES.json`,
`COLD_GUARD_REPRODUCTION.private.json`, `FOUR_REQUEST_PLAN.json`,
`ACTUAL_FOUR_REQUESTS.private.json`, `ACTUAL_AUTHENTICATED_API.private.json`
(the empty-wardrobe probe), `ACTUAL_AUTHENTICATED_API_CONTROLLED.private.json`,
`RESOURCES_BEFORE.json`, `RESOURCE_COMPARISON.json` and `REGRESSION.xml`.
Complete observations and failed/deferred evidence are retained privately.

Only the verified owned backend was restarted after verification, from PID 44832
to PID 45376; the existing frontend and unrelated processes were preserved.
Backend health and the frontend Assistant return 200; unauthenticated capabilities
return 401. The live database and both private environment files remain byte-identical
to the task baseline. Every table and schema digest also matches across the restart,
and all rollback refs are unchanged. These checks are retained in `ACTIVATION.json`.
Cold NLP requests still need 8 GiB free RAM; warm/runtime requests need 2 GiB.
Standalone `smart` remains clarification-required rather than being silently
mapped to smart casual, formal or an occasion. No broad semantic expansion is part
of this correction. Scoring, contextual policies, preferences, history retention,
Student 1 and all model identities remain unchanged. No remote push.

To undo this correction, review only the guard exception/translation hunks against
`bdd7614`, preserve subsequent work and all data/checkpoints, and use the owned
backend launcher if a restart is needed. Never reset Git, restore a database,
replace models or relax resource floors for a rollback.
