# Selected-consumer capability descriptions

Baseline: `8767f09`, main. This change corrects response metadata only.

`ContextPolicyRegistry.capabilities()` previously described the legacy eight-context
registry as requiring wedding/presentation review and interview construction/condition
prerequisites. The loader already uses provisional saved-style contracts instead.
The expanded bundles had a more general saved-label disclaimer, but did not describe
role requirements and optional observations precisely.

The registry now derives its advertised supported count, roles, required context and
evidence contract from its actual selected bindings. The descriptions distinguish
provisional appearance evidence from dress-code compliance, retain explicit Deny
precedence, and describe construction/dated condition as optional observations that
still need valid evidence when explicitly required. A current needs-attention
observation can still block interview admission; no policy was removed.

The authenticated recommendation capability route describes the registered consumer's
actual bundle: older 18-context selections use `context_18_v1`, the original expanded
selection uses `context_22_v1`, and shared/current selections use `context_22_v2`.
Consequently current interview/presentation roles are optional while older bundles
retain their actual role requirements. The registered consumer also describes its
qualified set-valued styles, appearance-ranking distinction and disclosed interview
default. Soft activity-category guidance is described only when that selected
consumer advertises `occasion_category_preferences`; older profiles do not acquire it.

No NLP, binding, predicate, evidence requirement, scoring/ranking, reader, schema,
resource identity or configuration selector is changed. The 36 older test failures
and their assertions are untouched. Assistant 1.8.0 / selection 1.6.1 and Reviewer
1.3.0 / assessment 1.5.0 remain selected.

Before editing, all 11 registered resource identities and all four registry dataclass
values were captured privately. After editing they compare identically. Thus no
historical hash exceptions, replacement manifests, or new historical readers are
needed. Existing rollback checkpoints remain unchanged.

Verification completed on 3 December 2026:

- 14 capability cases passed across focused runs: four actual registry bundles,
  eight registered selectors, and two older unregistered capability consumers.
  The older consumers use dependency-isolated service fixtures with their actual
  GeneralContextInterpreter; registered tests use authenticated disposable APIs.
  Model loading is explicitly forbidden by the capability tests. Database rows
  are compared before/after registered capability reads.
- Five active-consumer regressions passed: shared role/catalogue preservation,
  explicit-choice precedence over activity defaults, all 22 Reviewer occasions,
  Assistant/Reviewer version binding, and unchanged context selection/scores/history.
  Language is replayed from retained evidence, not new model execution.
- All 11 registered resource identities and all four registry dataclass values
  remain identical to their pre-edit captures (`FINGERPRINT_COMPARISON.json`).
- An initial capability test incorrectly assumed the existing mixed fixture used
  eight contexts; it actually used 18. A second setup attempt conflicted with
  that fixture's P2/context18 dependencies. The two older consumer checks now
  explicitly isolate the capability service dependency. Original failed logs
  are retained; no production configuration was weakened or expected policy
  behaviour changed to make the tests pass.
- Activated by the owned backend-only stop/start mechanism. Existing frontend
  process retained. Live backend/frontend health passed and unauthenticated
  capabilities still return 401. Authenticated capability contents were verified
  in disposable API tests; no live user sign-in or live mutation was performed.
- Live database and ignored environment byte hashes are unchanged. Every rollback
  tag reference is unchanged. Active versions/selectors remain Assistant 1.8.0 /
  registered selection 1.6.1 (`attribute_cleanup_v1`), Reviewer 1.3.0 / 1.5.0.

Private evidence directory:
`%LOCALAPPDATA%/SmartWardrobe/reviews/capability_descriptions_20261203/`.

Evidence files include `CAPABILITIES.xml`, `OLDER_PROFILES_FINAL.xml`,
`ACTIVE_CONSUMERS.xml`, `FINGERPRINT_COMPARISON.json` and `ACTIVATION.json`.
The first capability run contains its superseded fixture-assumption failure;
the final two older-profile cases are recorded separately. The 36 previously
identified historical test failures were neither modified nor rerun here.
