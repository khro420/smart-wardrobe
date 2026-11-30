# Qwen3.5-2B offline adapter — Stage A2 CPU preparation

Stage A7 adds an explicit, inactive 7 GiB offline experimental profile. See
[the model-specific policy guide](AI_OUTFIT_REVIEW_QWEN35_RESOURCE_POLICY.md).
The earlier Stage A2 baseline and default described below remain 8 GiB; none of
these CPU preparations authorizes model loading or inference.

`backend/scripts/outfit_review_qwen35_adapter.py` is separate from production.
Importing it or using its preparation CLI does not run llama.cpp, render Jinja,
tokenize, allocate GPU memory, query GPU monitors or load a model. This phase
authorizes CPU preparation and mocked tests only. Feedback 1.2 remains active.

## Exact candidate configuration

- Existing cached `phase3kj/qwen35-2b/Qwen3.5-2B-Q4_K_M.gguf`, 1,280,835,840 bytes.
- SHA256 `aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223`.
- Unsloth revision `f6d5376be1edb4d416d56da11e5397a961aca8ae`, architecture
  `qwen35`, 24 layers. Stage A1 metadata is bound by the full artifact checksum.
- Existing `phase3b/cuda/llama-server.exe`, build12359/b1b770d90, SHA256
  `38c5affb81c9a8f88f5538c7d11bc445e13bc46a2c6eda05694b8b31a8d45995`.
- Embedded template SHA256
  `7f0e529032c25183bcd66c7f238da2d377f43be754a94e2725a58c4e16d2ed67`.
- Text only, no projector; embedded Jinja, `enable_thinking=false` in command and
  request, native reasoning off. No Qwen3-VL identity, template or projector reused.
- Context4096, output cap384, batch/ubatch128, four CPU threads, one sequence,
  full GPU offload as an **unmeasured test candidate**, flash attention on,
  `--fit off`, `--cache-ram 0`. No automatic fit/offload adjustments or downloads.

The actual candidate path is derived from the existing per-user local model cache;
the file is never moved or overwritten. Raw-byte hashing is allowed CPU work and
does not initialize/decode tensors. The native executable is hashed, not executed,
during preparation. Actual GGUF loading, CUDA kernels and template rendering remain
unverified. The template's tool-argument iteration difference recorded in A1 remains.

## Separate initial resource policy

`ResourceProfile` is immutable and candidate-specific. It does not modify the
production Qwen3-VL runner, Guard globals, model assets or private environment.

For **initial measurements only**, the profile requires 8GiB available RAM before
loading and 3.5GiB free VRAM as additional full-offload planning headroom. It retains
2GiB runtime available RAM, 2GiB independent commit headroom, 512MiB free VRAM and
five valid quiet GPU samples. The 8GiB gate is temporary conservative admission,
not a measured Qwen3.5-2B minimum. No lower profile is accepted by this initial
adapter. A later measured profile requires separate review and approval.

Future execution reuses unchanged `Guard`/`OwnedJob`, backend creation identity,
read-only Student1 job checks and continuous GPU/resource/activity monitoring.
The model worker is attached to both supervisors immediately after spawn. Guards
stop only the owned evaluator; no unrelated process is assigned or terminated.
Thread exclusion, an exclusive cross-process lease and an immutable experiment/
case attempt marker prevent concurrent/repeated tests. Stale leases fail closed;
they are not silently removed. There is no automatic inference retry or respawn.

## Telemetry and laptop usability

The candidate monitor records before loading, immediately after readiness,
through inference, during cleanup and after cleanup:

- Available physical RAM, system committed usage and remaining commit headroom.
- Worker working set/peak working set, private commit/peak private commit.
- Aggregate CPU and worker CPU, plus process fault counts where available.
- Aggregate disk-read counters (not proof of paging or its source).
- Existing guard GPU CSV: whole-GPU used/free memory and utilization.
- Load/inference/total time, actual token usage and native token timings.
- A read-only foreground WM_NULL response probe, without window titles, input,
  focus changes or simulated activity. Three failed responses or unavailable
  monitoring stop the owned test conservatively.

Working set, private commit, physical depletion and GPU shared-memory effects
overlap: never add them as independent consumption. Process page faults include
soft faults, and aggregate disk I/O cannot establish hard paging. The probe does
not establish browser rendering smoothness or Discord audio quality. User desktop
observations remain mandatory for a favorable usability conclusion. Human
responsiveness is never inferred from probe success or filled in automatically.

`threshold_proposal` requires at least two complete safe inference measurements,
before/after cleanup samples and explicit positive human usability observations.
It estimates worst observed system RAM depletion plus the runtime floor and a
**proposed** uncertainty allowance of max(1GiB,25% of depletion), rounded upward to
0.25GiB. It never adds working set/private commit to that depletion, mutates a
profile or changes admission. The allowance is an analysis assumption needing
review, not a validated minimum. Load-only results, mocks, unstable backgrounds,
missing observations or too few runs cannot justify a policy reduction. No numeric
lower threshold is recommended from this CPU-only phase.

## Prepared future lifecycle

The CLI only writes plans for all six unchanged frozen fixtures:

```powershell
# From backend; output must be a new directory outside Git.
.\.venv\Scripts\python.exe -B scripts/outfit_review_qwen35_adapter.py "$env:TEMP\qwen35-adapter-plans-new"
.\.venv\Scripts\python.exe -B -m pytest tests/test_outfit_review_qwen35_adapter.py -q
```

`run_once` has no execution CLI or active application route. It requires a separate
explicit candidate-specific approval for load-only or feedback, games closed,
R01/A01 scope and a bounded experiment ID before any guard/native initialization.
This CPU phase creates no such authorization. The next stage must recheck resources;
an 8GiB shortfall is a refusal, not permission to reduce the threshold.

An approved load-only call starts the worker and measures readiness/cleanup without
rendering a template, tokenizing or generating. An approved feedback call uses the
actual embedded template and tokenizer only after load, verifies the non-thinking
suffix, and requires actual prompt tokens+384output+64margin to fit4096. Sources
are never truncated. A mismatch stops with evidence, not a replacement template.
Exactly one generation POST is permitted. Startup health polling is bounded
readiness observation, not retrying inference.

Raw request/response bytes, source identities, command, candidate/runtime hashes,
exact settings digest, resource profile, logs and incomplete/failure results are
retained outside Git. HTTP responses are bounded at256KiB; an oversized response
prefix is retained and rejected. Cleanup runs even if telemetry or job attachment
fails. Success is recorded only after guard/lifetime exit succeeds. Test-hook
results are explicitly marked `INJECTED_CPU_TEST_HOOKS` and are never real inference
evidence. No scores, automatic factual approval or publication is introduced.

## Remaining uncertainty

Only byte identity, static configuration and mocked lifecycles are verified here.
Real template/tokenizer behavior, full-offload VRAM/RAM peaks, CUDA execution,
candidate reasoning and actual desktop usability need separately approved tests.
Nothing establishes improved memory use, speed or responsiveness yet.
