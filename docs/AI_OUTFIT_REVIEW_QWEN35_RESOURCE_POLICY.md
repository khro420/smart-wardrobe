# Offline Qwen3.5-2B experimental resource policy (Stage A7)

CPU-verified preparation only. No real-model test or routine-use safety claim.
Production Feedback 1.2 and its Qwen3-VL configuration remain unchanged.

## Explicit selection

The adapter defaults to its existing `INITIAL_PROFILE` (8 GiB RAM). The separately
named `EXPERIMENTAL_PROFILE`, `qwen35-2b-experimental-7gib-v1`, requires:

| Admission condition | Experimental value |
|---|---:|
| Available physical RAM | >=7 GiB |
| Available system commit headroom | >=6 GiB |
| Free VRAM | >=3,584 MiB |
| Memory-stability observation | one 10-second window |
| Maximum peak-to-final RAM decrease | 0.5 GiB |
| Runtime physical RAM / commit headroom | >=2 GiB each |
| Runtime free VRAM | >=512 MiB |

These provisional values are review assumptions, not established model minima.
Working set, private commit and physical depletion overlap and must not be added.
Stable readings do not prove absence of paging, browser spikes or desktop lag.

Only the offline adapter accepts the experimental profile. Its immutable values
must exactly match the registered policy, including the unchanged runtime floors.
There is no environment setting, feature flag or production activation route.

The ordinary `Guard(...)` constructor retains the production 8 GiB path and
rejects offline policies. An explicit `Guard.for_offline_qwen35(...)` factory
requires the pinned candidate SHA, a validated policy and matching offline
authorization. The adapter, shared guard, pilot admission, telemetry and final
pre-spawn checks use the same policy. No global guard constant is modified.

CPU-only preparation, from `backend`, is safe without inference approval:

```python
import sys
sys.path.insert(0, 'scripts')
import outfit_review_qwen35_adapter as adapter
plan = adapter.prepare_for_profile(
    'A01', 'source_separated_commentary_a4',
    profile=adapter.EXPERIMENTAL_PROFILE,
)
```

This constructs metadata only; it does not load, hash or tokenize model tensors,
run a template, start a native process, or measure GPU activity.

## Single-window admission and fresh pre-spawn checks

The shared guard first establishes its existing five valid quiet activity
intervals and fresh job/GPU monitoring. The experimental branch then samples
physical RAM and independent commit headroom using Windows memory counters over
one 10-second interval (11 one-second samples). Every reading must be finite,
fresh and above its selected gate; GPU/job monitoring remains active separately.
Missing intervals, inconsistent timestamps, insufficient VRAM/commit, a RAM dip
below 7 GiB, or a peak-to-final drop above 0.5 GiB refuses admission. A failed
window is never restarted automatically.

Admission expires after three seconds. Immediately before spawn, the adapter
checks fresh RAM/commit/VRAM, the original peak-to-current decline, source worker
exclusivity, job state, backend identity and read-only foreground responsiveness.
It then rechecks the resource snapshot after those synchronous checks. Expired or
closed guard admissions cannot authorize a later load; no persisted preflight
file is treated as an authorization. There is no retry-until-pass behavior.

Continuous 2 GiB physical/commit and 512 MiB VRAM floors, existing GPU activity,
Student 1 jobs, backend identity, immutable attempt markers, exclusive lease and
owned-job cleanup remain. Runtime telemetry that is invalid fails closed. Worker
exit must be established before recording cleanup success; cleanup failures are
retained as failures. Only newly owned evaluator processes may be terminated.

The existing GPU activity guard covers relevant backend/child engines and Student
1 job state, not a guarantee that every other desktop application is idle. Fresh
games-closed confirmation and checks for competing GPU work remain required.
Read-only foreground responses do not measure video smoothness or audio quality.

## Stage A8 remains separately authorized

No Stage A7 approval authorizes model loading or generation. Future execution must
select `profile=EXPERIMENTAL_PROFILE` explicitly and supply new, matching approval
with `resource_profile='qwen35-2b-experimental-7gib-v1'`, the A4 feedback profile,
`cases=['A01']`, `maximum_calls=1`, feedback mode and a distinct experiment ID.
Fresh games-closed confirmation is mandatory. Old A3/A5 approvals cannot select
the experimental policy. All approval checks precede real guard/worker startup.

The prepared future test retains the exact cached model/runtime identity, frozen
A01 facts, A4 commentary prompt/sampler, context 4,096, output cap 256, nonthinking,
text only, no projector, full-GPU-offload candidate and `--cache-ram 0`.
Actual native template rendering/tokenization and budget checking occur only
after separate authorization; evidence may not be truncated.

Allow normal YouTube, ChatGPT and VS Code use if fresh admission passes. Retain
raw model output, full resource/process telemetry and cleanup measurements.
Record the user's actual typing/video/lag observations separately, without
automating private applications or inventing usability approval. A supervisor
must stop only the owned evaluation if the user reports unacceptable lag, even
when numeric floors still pass. Do not extend or repeat the short test merely to
create a desktop responsiveness measurement.

At most one A01 call, no new images or other fixtures, automatic retries, tuning,
scores, publication or production activation. Prose remains research-only under
Stage A4's withholding policy. No safe everyday-use claim follows from CPU mocks.
