# Hardware-aware offline feedback comparison — preparation only

Feedback 1.2, vision, the hybrid prototype, historical readers and production
configuration remain unchanged. No model has been downloaded or loaded for this
comparison. The preparation CLI cannot download or execute a model.

## Measured baseline and hardware

The local machine has an RTX4050 Laptop GPU (6,141MiB reported by NVIDIA), a
Ryzen5 7235HS (4cores/8threads), 20GiB installed RAM and 19.69GiB visible to Windows.
Available resources are time-dependent; recorded preparation readings were about
8.27GiB RAM and 4,184MiB free VRAM. Recheck before every approved inference.

The existing native runtime reports build12359, commit `b1b770d90`, Windows x86_64,
with CUDA0 available. Its exact source revision registers `qwen35` and includes
the model implementation. Its installed help supports embedded Jinja templates,
template kwargs, full layer offload, explicit context and disabled host cache.
This is static compatibility evidence, **not a successful Qwen3.5 GGUF load**.

Retained Qwen3VL4B text runs used 16 GPU layers, no projector, context6144,
batch/ubatch128, four CPU threads and `--cache-ram 0`. The official configuration
has36text layers, so substantial decoder computation remains on CPU. Worker peak
working set was about3.24–3.26GiB and private commit2.65–2.67GiB; these overlap and
must not be added. Aggregate CPU averages were51–61%, including other applications.
No retained foreground interaction test proves which component caused stuttering.

The short Phase3KH prose generated252/247tokens in42.47/40.25s. Phase3KI generated
953/1328tokens in165.65/221.72s. Prefill remained about4s and load1.6–3.2s. Longer
output and partial CPU execution matter far more here than repeated load latency.
The 8GiB preload floor is a conservative admission condition, not measured worker
RAM consumption. It remains unchanged.

At f16, an ordinary full attention KV calculation for the old36layer model at6144
tokens is about864MiB before alignment/other buffers. This is a theoretical cache
estimate, not a separately sampled allocation. Qwen3.5 uses recurrent linear plus
full attention, so that formula must not simply be scaled by its layer count.

## Candidate and compatibility

Authoritative cards/configuration:

- [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B): dense hybrid decoder,
  24layers (18linear/6full attention), vision encoder, Apache2.0.
- [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B): dense hybrid decoder,
  32layers (24linear/8full attention), vision encoder, Apache2.0.
- [Qwen3VL4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct): existing
  36layer decoder and separately loaded vision projector, Apache2.0.
- [Exact native architecture implementation](https://github.com/ggml-org/llama.cpp/blob/b1b770d90/src/models/qwen35.cpp)
  and [server API](https://github.com/ggml-org/llama.cpp/blob/b1b770d90/tools/server/README.md).

Use the primary2B Q4_K_M from the established third-party Unsloth publisher,
not an official Qwen GGUF or an independently certified conversion:

```text
Repository: unsloth/Qwen3.5-2B-GGUF
Revision: f6d5376be1edb4d416d56da11e5397a961aca8ae
File: Qwen3.5-2B-Q4_K_M.gguf
Bytes: 1,280,835,840 (1.28GB; approximately1.193GiB)
SHA256: aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223
```

[Publisher files](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/tree/f6d5376be1edb4d416d56da11e5397a961aca8ae)
and public Hub metadata supply the exact size/hash. Verify downloaded bytes before
loading. Publisher identity/checksum do not establish task accuracy. Text testing
needs no projector. A later image test would require a matching projector; the
listed F16file is668,227,264bytes and is **not** part of this download proposal.

The secondary Unsloth4B Q4_K_M is2,740,937,888bytes, revision
`e87f176479d0855a907a41277aca2f8ee7a09523`, SHA256
`00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4`.
It is larger than the current2,497,281,664byte Qwen3VL GGUF. Do not assume it saves
memory, and do not download it before StageA results and separate approval.

Use the candidate's **embedded original chat template**, never substitute the
Qwen3VL template.2B defaults to non-thinking;4B defaults to thinking. Explicitly
send `chat_template_kwargs: {"enable_thinking": false}` in either test. Hiding
thought tags is not the same as disabling thinking. The installed native API
supports these kwargs. Validate actual rendered prompt, tokenizer and absence of
reasoning content after an approved load. Actual artifact loading remains untested.

The application runner cannot be used unchanged: it pins Qwen3VL paths/hashes,
layer count, context, model provenance and structured response format. Do not
rename a new GGUF into an old filename or mislabel it as Qwen3VL. The smallest
remedy is a separately approved **offline worker adapter** using the existing
Guard/OwnedJob lifecycle and correct artifact/provenance, without changing that
production runner or its dependencies. A runtime upgrade is not presently justified.

## Frozen comparison and resource plan

From `backend`, prepare a new output directory:

```powershell
.\.venv\Scripts\python.exe -B scripts/outfit_review_model_pilot.py "$env:TEMP\outfit-small-model-pilot-new"
.\.venv\Scripts\python.exe -B -m pytest tests/test_outfit_review_model_pilot.py -q
```

All six original disposable proof/occasion sources and hashes are reused. Prompt
construction is model-independent and retains exact known/uncertain/unknown values,
review provenance, layer order, original request, scoped predicates, negation/OR,
optional status and independent requirement comparisons. The large catalog is a
sidecar, not repeated in the model prompt. Actual prompt token counts remain unknown
until the selected model's embedded template is rendered and tokenized.

Output is100–150words under three short headings: overall appearance, occasion
suitability and one optional hypothetical improvement. No scoring, JSON schema,
claim collections, mandatory weaknesses or semantic-approval ledger. Raw output
is always research evidence requiring independent claim/quality inspection.

Propose context4096 and max384output tokens. Refuse if actual prompt tokens plus
384output plus64margin exceed4096; never truncate meaningful evidence or adjust
configuration automatically. This is a bounded task protocol, not the vendor's
general long-reasoning benchmark configuration. Use official2B non-thinking text
sampling (temperature1,top_p1,top_k20,min_p0,presence2,repeat1), seed42. These differ
from retained Qwen3VL sampling/prompt/output budgets; prior outputs are background
comparisons, not a newly matched model superiority experiment.

For2B only, full GPU offload is a plausible first candidate: weights1.193GiB plus
hybrid state/cache, compute buffers and CUDA overhead. **Estimated** worker GPU
allocation2–3GiB, not measured. Require at least3.5GiB free VRAM as additional
planning headroom; this does not lower the original512MiB runtime floor. Stop
on a load/safety failure, with no speculative layer adjustments. Keep context4096,
batch/ubatch128, threads4, one sequence, `--fit off`, `--cache-ram 0`, no projector.
Actual peak system RAM, VRAM and responsiveness cannot be inferred from file size.

Every eventual call needs new games-closed approval, original8GiB preload RAM,
2GiB runtime RAM,512MiB free VRAM, fresh valid quiet GPU telemetry and zero Student1
jobs. The helper `guarded_scope` reuses Guard/OwnedJob and a one-shot marker; it
does not itself execute a worker. The future adapter must attach its owned worker,
preserve continuous physical/commit/resource/job monitoring and retain all logs.

Record load/inference/total times, prompt/output tokens, tokens/s, peak working
set/private commit, available RAM/VRAM, whole-GPU use, aggregate/worker CPU where
measurable, GPU utilization, exact offload and all safety outcomes. Avoid shared-page
double counting. Startup or inference failures remain results, not replacement runs.

`foreground_probe` sends a read-only WM_NULL message with200ms timeout without
reading window titles, focusing windows or sending user input. This is only an
event-loop response proxy; it cannot establish video smoothness, Discord audio or
subjective desktop responsiveness. Capture baseline/during/after and user reports;
defer if responsiveness cannot be established, stop on unacceptable responsiveness.

Apply the same ten source/usefulness criteria and exact raw quote/span audit to
every model. Known refs are checked, never treated as entailment. No AI self-grading,
invented human ratings or score synthesis. Any apparent aesthetic improvement is
preliminary without independent human references and a larger held-out evaluation.

## Approval and architecture decision

StageA needs separate approval for the exact1,280,835,840byte2B file (no projector,
runtime update or dependency installation), followed by at most one R01 and one
A01 text call with fresh games-closed confirmation and resource checks. No retries.
Do not automatically proceed to four more fixtures,4B or vision. Those stages each
need separate approval and a justification from actual preceding results.

Current decision **D: retain Feedback1.2**. Candidate **A: existing vision plus2B
feedback** is the first hypothesis to test. B/4B needs a demonstrated2B quality
shortfall and memory budget; C/single smaller VLM requires separately demonstrated
vision quality. No alternative is deployed or claimed superior from CPU preparation.
