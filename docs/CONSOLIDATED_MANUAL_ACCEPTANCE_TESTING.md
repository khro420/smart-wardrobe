# Consolidated Smart Wardrobe: genuine browser acceptance testing

Date: **6 December 2026 (Asia/Kuala_Lumpur)**. Testing and documentation only. No application fixes, activation changes, commits or pushes were made. This report records browser-driven acceptance against the locally activated working-tree implementation; it does not claim that the changes are already on GitHub.

## 1. Outcome and scope

**48 acceptance cases: 43 Pass, 4 Fail (feedback precision), 1 Blocked (fresh extraction).** These are case-level acceptance judgments, not independent NLP generalisation accuracy or human fashion validation. A Pass means the essential scenario succeeded; secondary wording concerns are explicitly retained. The four failures share one root cause: unspecified interviews are labelled “job interview” in Reviewer feedback.

All 14 Assistant requests and all 14 controlled Reviewer submissions reached the actual application through Chromium. The original five disposable-storage setup failures, a premature navigation observation and a test-proxy interruption remain separately recorded below. They are not silently counted as product passes or erased. Actual returned recommendations, mandatory conditions and visible feedback were inspected; HTTP success alone was not the criterion.

Fresh extraction was **not executed**: the one disclosed extraction click performed readiness only, which refused the isolated backend ownership state. There were **zero extraction POSTs, zero extraction workers and no Student 1 model loading**. No automatic extraction retry occurred.

## 2. Tested implementation and method

- Source checkout: `main`, HEAD `22487c3d279e1776b43ad39d4e1c929bfdfca7da`. The consolidated implementation remains the pre-existing uncommitted working tree. Its prior staged deletions, modifications, untracked source and historical evidence were preserved.

| Consumer | Authenticated browser capability observed |
|---|---|
| Assistant | `hybrid-semantic-intent-1.9.0` / `registered-wardrobe-quality-1.7.0`; semantic selector `consolidated_v1` |
| Reviewer | `outfit-review-request-1.5.0` / `active-review-request-feedback-1.7.0` |
| Shared contexts | 22 occasions; `context_22_v2` |
| Extraction | `monitored_desktop_v1`; Student 1 only |

A SQLite online backup and copy of the existing media were used outside Git. A generated password/email was set only in the disposable account copy, followed by the normal Login form; authentication was not bypassed. Original owner/profile identities, qualified garment evidence and signed historical records remained available in the copy. No real wearer preference or garment evidence was changed.

The real running Next.js frontend was accessed through a transparent local HTTP transport on port 3017, forwarding API requests to the unchanged FastAPI application on port 8017 and other traffic to the existing frontend on port 3000. There were no Playwright response mocks, semantic test doubles or fabricated API results. UI actions submitted requests, confirmed garments, changed ratings/preferences and opened history. Retained HTTP bodies and read-only database/source checks supplement those browser observations; they do not replace them.

The normal backend on port 8000 and frontend on port 3000 were not restarted. The disposable backend inherited the active selectors/models/guards, with only its data locations and private review storage redirected. Test-only passive model-call logging recorded function names/timestamps, not model arguments or authentication tokens. No screenshots, videos, HAR recordings or browser traces were captured.

Registered recommendation evidence is **qualified application evidence**, not a new human verification of each physical garment. In particular, Known colour families may come from the existing bounded palette projection, while style qualification can come from prior owner selections. Raw material, fit, pattern or silhouette predictions were not promoted to confirmed facts. Exact source IDs, qualification sources and complete signed responses are retained privately in `INDEPENDENT_FACT_AUDIT.private.json` and the raw response files.

## 3. Outfit Assistant: requested cases

Preconditions: authenticated disposable account; deliberately selected first registered wearer; actual registered wardrobe copy; fresh New Chat for each independent request; actual local spaCy/MiniLM as required by the active interpreter. Each step was: enter the exact request → click Suggest an outfit → await the actual response → inspect the visible card, images, typed interpretation and source-bound selected garments.

| ID | Exact input | Expected behaviour | Observed result | Status | Browser response time |
|---|---|---|---|---|---|
| A01 | Recommend any outfit. | General valid eligible outfit; no invented occasion. | Selected complete owned upper/lower outfit without inventing an occasion. | Pass | 50.453 s |
| A02 | I want to wear smart casual. | Smart casual appearance retained. | Both selected base members have qualified smart-casual style evidence. | Pass | 19.907 s |
| A03 | I want to dress smart casual. | Same smart casual target. | Same supported style target as A02; both selected base members qualify. | Pass | 25.456 s |
| A04 | I want to look formal. | Formal target or honest wardrobe/evidence limitation. | Both selected base members have qualified formal labels. This is label alignment, not independently judged formality. | Pass | 22.891 s |
| A05 | I am going for an interview. | General interview provisional convention, no invented job or role. | Ordinary interview provisional convention retained in context evidence; no compulsory candidate/interviewer role. The normal explanation is less specific than the stored interpretation. | Pass | 24.712 s |
| A06 | I am attending a job interview. | Job interview convention, no false dress-code guarantee. | Explicit job-interview context accepted; selected qualified smart-casual base members. | Pass | 26.335 s |
| A07 | I am going shoping. | Bounded correction to shopping retained with original input. | shoping corrected to shopping with original text retained; casual/smart-casual convention used. | Pass | 22.368 s |
| A08 | I want to wear a blak top. | Bounded correction black; mandatory upper colour black if selected. | blak corrected to black; selected upper has Known black colour-family evidence. | Pass | 24.132 s |
| A09 | I must not wear shorts. | Mandatory prohibition excludes shorts. | Typed lower/category=shorts condition has quantifier none. Selected outfit contains no shorts. | Pass | 23.408 s |
| A10 | I am going to play volleyball. | Existing sporty/activity policy; no performance claims. | Both selected base pieces carry qualified sporty labels; shorts preference explained. Shared casual labels are also real, not a contradiction of their additional sporty labels. | Pass | 25.452 s |
| A11 | I am going running. | Existing running/sporty policy. | Both selected base pieces carry qualified sporty labels; running shorts preference and activity limitations shown. | Pass | 25.423 s |
| A12 | I am heading out for some retail therapy. | Shopping semantic interpretation or specific justified clarification. | Actual MiniLM fallback accepted everyday.shopping; retained logits, source spans and model identity substantiate this. | Pass | 29.386 s |
| A13 | I am attending an interview and I must wear black trousers. | Interview context AND mandatory black trousers, no dropped condition. | Interview context plus a same-garment mandatory black-trousers condition retained; selected lower is qualified black trousers. | Pass | 27.509 s |
| A14 | I am attending a visa interview. | Specialist interview clarification, no generic job approval. | Correct safe specialist-situation refusal; no ordinary/job interview substituted. The generic visible question is a usability weakness, not evidence that visa instructions were assessed. | Pass | 5.693 s |

The source-bound audit independently checked smart-casual members in A02/A03, formal members in A04, black upper in A08, absence of shorts in A09, sporty base members in A10/A11 and black trousers in A13. Every one of those checks was true. This verifies consistency with recorded evidence, not physical suitability or fashion accuracy. All selected Assistant garment images observed in the captured result cards had loaded successfully.

### Selected evidence and exact visible responses

#### A01: Recommend any outfit.

Qualified selected evidence: Black Striped T [long_sleeve_top; upper]: black; smart casual; trousers [trousers; lower]: black; casual, smart casual

Stored context: `none`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

Black Striped T

upper · long sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Selected from your wardrobe

Chosen from your available wardrobe using the clothing details and preferences you’ve saved.

Colours: Black Striped T: black; trousers: black.
Black Striped T and trousers share the smart casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.
```

#### A02: I want to wear smart casual.

Qualified selected evidence: Black Striped T [long_sleeve_top; upper]: black; smart casual; trousers [trousers; lower]: black; casual, smart casual

Stored context: `none`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

Black Striped T

upper · long sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches your requirements

These pieces meet the clothing requirements in your request.

Colours: Black Striped T: black; trousers: black.
Black Striped T and trousers share the smart casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.
```

#### A03: I want to dress smart casual.

Qualified selected evidence: Black Striped T [long_sleeve_top; upper]: black; smart casual; trousers [trousers; lower]: black; casual, smart casual

Stored context: `none`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

Black Striped T

upper · long sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches your requirements

These pieces meet the clothing requirements in your request.

Colours: Black Striped T: black; trousers: black.
Black Striped T and trousers share the smart casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.
```

#### A04: I want to look formal.

Qualified selected evidence: long sleeve top [long_sleeve_top; upper]: grey; formal, smart casual; trousers [trousers; lower]: grey; formal, smart casual

Stored context: `none`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

long sleeve top

upper · long sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches your requirements

These pieces meet the clothing requirements in your request.

Colours: long sleeve top: grey; trousers: grey.
long sleeve top and trousers share the formal style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.
```

#### A05: I am going for an interview.

Qualified selected evidence: Black Striped T [long_sleeve_top; upper]: black; smart casual; trousers [trousers; lower]: black; casual, smart casual

Stored context: `professional.job_interview`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

Black Striped T

upper · long sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches the suggested style

The main pieces have saved style labels matching the smart casual look.

Colours: Black Striped T: black; trousers: black.
Black Striped T and trousers share the smart casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.

This style target is a general starting point. Check any dress code for your event.

Other combinations could not be fully checked because some clothing information is missing.
```

#### A06: I am attending a job interview.

Qualified selected evidence: Black Striped T [long_sleeve_top; upper]: black; smart casual; trousers [trousers; lower]: black; casual, smart casual

Stored context: `professional.job_interview`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

Black Striped T

upper · long sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches the suggested style

The main pieces have saved style labels matching the smart casual look.

Colours: Black Striped T: black; trousers: black.
Black Striped T and trousers share the smart casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.

This style target is a general starting point. Check any dress code for your event.

Other combinations could not be fully checked because some clothing information is missing.
```

#### A07: I am going shoping.

Qualified selected evidence: short sleeve top [short_sleeve_top; upper]: grey; casual, sporty; trousers [trousers; lower]: black; casual, smart casual

Stored context: `everyday.shopping`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

short sleeve top

upper · short sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches the suggested style

The main pieces have saved style labels matching the casual look.

Colours: short sleeve top: grey; trousers: black.
short sleeve top and trousers share the casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.

This style target is a general starting point. Check any dress code for your event.

Other combinations could not be fully checked because some clothing information is missing.
```

#### A08: I want to wear a blak top.

Qualified selected evidence: Black Striped T [long_sleeve_top; upper]: black; smart casual; trousers [trousers; lower]: black; casual, smart casual

Stored context: `none`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

Black Striped T

upper · long sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches your requirements

These pieces meet the clothing requirements in your request.

Colours: Black Striped T: black; trousers: black.
Black Striped T and trousers share the smart casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.
```

#### A09: I must not wear shorts.

Qualified selected evidence: short sleeve top [short_sleeve_top; upper]: grey; casual, sporty; trousers [trousers; lower]: black; sporty

Stored context: `none`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

short sleeve top

upper · short sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches your requirements

These pieces meet the clothing requirements in your request.

Colours: short sleeve top: grey; trousers: black.
short sleeve top and trousers share the sporty style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.
```

#### A10: I am going to play volleyball.

Qualified selected evidence: short sleeve top [short_sleeve_top; upper]: grey; casual, sporty; shorts [shorts; lower]: grey; casual, sporty

Stored context: `activity.sports_exercise`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

short sleeve top

upper · short sleeve top

shorts

lower · shorts

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches the suggested style

The main pieces have saved style labels matching the sporty look.

Shorts were preferred for recreational volleyball.

Colours: short sleeve top: grey; shorts: grey.
short sleeve top and shorts share the casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.

This style target is a general starting point. Check any dress code for your event.

Other combinations could not be fully checked because some clothing information is missing.

Appearance-based suggestion only. Activity safety, comfort and performance remain unverified.
```

#### A11: I am going running.

Qualified selected evidence: short sleeve top [short_sleeve_top; upper]: grey; casual, sporty; shorts [shorts; lower]: grey; casual, sporty

Stored context: `activity.sports_exercise`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

short sleeve top

upper · short sleeve top

shorts

lower · shorts

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches the suggested style

The main pieces have saved style labels matching the sporty look.

Shorts were preferred for recreational running.

Colours: short sleeve top: grey; shorts: grey.
short sleeve top and shorts share the casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.

This style target is a general starting point. Check any dress code for your event.

Other combinations could not be fully checked because some clothing information is missing.

Appearance-based suggestion only. Activity safety, comfort and performance remain unverified.
```

#### A12: I am heading out for some retail therapy.

Qualified selected evidence: short sleeve top [short_sleeve_top; upper]: grey; casual, sporty; trousers [trousers; lower]: black; casual, smart casual

Stored context: `everyday.shopping`. MiniLM fallback invoked: `True`.

```text
Your outfit recommendation

short sleeve top

upper · short sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches the suggested style

The main pieces have saved style labels matching the casual look.

Colours: short sleeve top: grey; trousers: black.
short sleeve top and trousers share the casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.

This style target is a general starting point. Check any dress code for your event.

Other combinations could not be fully checked because some clothing information is missing.
```

#### A13: I am attending an interview and I must wear black trousers.

Qualified selected evidence: Black Striped T [long_sleeve_top; upper]: black; smart casual; trousers [trousers; lower]: black; casual, smart casual

Stored context: `professional.job_interview`. MiniLM fallback invoked: `False`.

```text
Your outfit recommendation

Black Striped T

upper · long sleeve top

trousers

lower · trousers

Save as outfit
Visualise outfit
Suggest another outfit
Edit this request
Matches the suggested style

The main pieces have saved style labels matching the smart casual look.

Colours: Black Striped T: black; trousers: black.
Black Striped T and trousers share the smart casual style label in your wardrobe.

Some garment details are missing; compatibility could not be fully assessed.

This style target is a general starting point. Check any dress code for your event.

Other combinations could not be fully checked because some clothing information is missing.
```

#### A14: I am attending a visa interview.

Qualified selected evidence: No outfit selected; the registered wardrobe was available.

```text
Request not supported

Which occasion or activity do you mean?

More about this request
Open wardrobe
```

A12 is genuine semantic fallback evidence: `cross-encoder/nli-MiniLM2-L6-H768`, pinned revision `b95119ce93d3e065de6214e38cd4a97b0f2f2c6d`, CPU evaluation. Its retained result selects `everyday.shopping` with strong separated entailment. The actual spaCy identity is `en_core_web_sm-3.8.0`, runtime `spacy-3.8.18`. Passive calls also observed actual spaCy and Transformers RoBERTa execution. This does not imply every deterministic request invoked MiniLM.

## 4. AI Outfit Review: controlled garment tests

These are explicitly authored disposable assessment controls, **not** extracted attributes or new genuine wearer/human submissions. A retained genuine photograph was used solely to exercise normal upload/confirmation transport; the following hypothetical confirmed inventory is the assessment input, not a claim about what that photograph depicts.

- First 11 cases: `g1` shirt/upper, black, smart_casual; `g2` trousers/lower, black, smart_casual. Pattern/sleeve details remain Unknown; no layering is invented.
- R12: g1 smart_casual; g2 sporty.
- R13: g1 smart_casual; g2 style Unknown.
- R14: both sporty. Both colours remain black in R12–R14.

Steps for each: upload through the normal UI; set/edit the two garment cards; enter the exact question; explicitly confirm the retained garment values and known requirements; click Review my outfit; inspect Outfit assessment, About your outfit/For your occasion, What you could try and the expanded Things to keep in mind. Every submission returned HTTP 200; four still fail feedback precision.

| ID | Exact request | Expected | Actual assessment | Status | Time |
|---|---|---|---|---|---|
| R01 | Is this outfit suitable for an interview? | Provisional general-interview alignment, actual instructions unverified. | FAIL: the normal occasion paragraph calls the unspecified interview a job interview. Provisional style reasoning and the later type-unspecified disclosure are present, but do not remove that misleading wording. | Fail | 4.982 s |
| R02 | Is this outfit suitable for a job interview? | Accepted saved-style appearance; no dress-code guarantee. | PASS: supplied job-interview context is retained; accepted style convention is explicitly distinguished from organiser dress-code compliance. Wording concerns below still apply. | Pass | 2.659 s |
| R03 | Do I look smart casual? | Appearance goal achieved from both confirmed labels. | PASS: smart-casual appearance objective matches both confirmed styles. | Pass | 1.525 s |
| R04 | Do I look sporty? | Sporty goal unmet, no false reassurance. | PASS: sporty appearance is explicitly not achieved; advice is conditional and does not invent a wardrobe alternative. | Pass | 1.467 s |
| R05 | Am I dressed smart casual? | Same confirmed smart casual appearance result. | PASS: dressed-smart-casual wording yields the matching appearance result. | Pass | 1.572 s |
| R06 | Is this suitable for shopping, and do my garments have contrasting styles? | Shopping aligned AND intentional style contrast not achieved. | PASS: shopping matches and intentional style contrast is separately not achieved; the overall verdict acknowledges both. | Pass | 2.376 s |
| R07 | Is this suitable for shopping? I want my garments to have contrasting styles. | Same two distinct objective outcomes. | PASS: the two-sentence request preserves the same two outcomes as R06. | Pass | 2.437 s |
| R08 | Is this outfit suitable for an interveiw? | Bounded typo correction; provisional general interview assessment. | FAIL: interveiw is correctly interpreted, but the unspecified interview is still displayed as a job interview. | Fail | 2.681 s |
| R09 | Is this suitable for an interview? I must wear black trousers. | Confirmed black trousers satisfy mandatory condition. | FAIL: mandatory black trousers correctly pass, but the otherwise unspecified interview is displayed as a job interview. | Fail | 3.081 s |
| R10 | Is this suitable for an interview? I must wear white trousers. | Mandatory white-trousers failure takes priority over style match. | FAIL (feedback precision): the mandatory white-trousers failure correctly overrides the positive style assessment, but the unspecified interview is displayed as a job interview. The hypothetical white pair is not presented as an owned item. | Fail | 3.272 s |
| R11 | Is this suitable for a visa interview? | Specialist situation unresolved; specific clarification, no generic approval. | PASS: specialist interview remains unresolved. The improvement paragraph asks for actual clothing instructions. Its generic occasion/role clarification is redundant and should be more specific. | Pass | 2.311 s |
| R12 | Do I look smart casual? | Saved-style tension; acknowledge sporty lower. | PASS: confirmed sporty lower conflicts with the requested smart-casual appearance. | Pass | 2.066 s |
| R13 | Do I look smart casual? | Partial/unresolved because lower style unknown. | PASS: Unknown lower style produces an unresolved outcome, not assumed alignment. Asking about colours as well as styles is unnecessarily broad because both colours are already confirmed. | Pass | 2.360 s |
| R14 | Do I look smart casual? | Smart casual goal unmet from two sporty labels. | PASS: two sporty labels do not satisfy the smart-casual objective. | Pass | 2.215 s |

### Exact visible Reviewer feedback

The following is the actual visible assessment copy, including the expanded limitations. It preserves failed and questionable wording rather than repairing it for this report.

#### R01: Is this outfit suitable for an interview?

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Fail**.

```text
Outfit assessment

Your confirmed outfit matches the assessed goals.
For your occasion

Occasion suitability: Match. The confirmed styles align with the suggested smart casual style for this job interview. No organiser dress code or event compliance has been verified.

Colours

Black form a simple neutral base. Repeated black links the pieces at the colour level.

Style

Your shirt is smart casual and your trousers are smart casual. They share a consistent style.

What you could try

No clothing change is needed for the goals supported by these confirmed details.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
Colour or style coordination does not settle the unanswered occasion-suitability question. No event dress code or required replacement has been inferred.
This is a provisional appearance suggestion, not proof of dress-code compliance, professional suitability, current physical condition, wearer fit, shoes or accessories.
The interview type and actual dress code are unspecified. Smart casual is a provisional convention for an ordinary interview, not a verified employer or organiser requirement.
```

#### R02: Is this outfit suitable for a job interview?

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Pass**.

```text
Outfit assessment

Your confirmed outfit matches the assessed goals.
For your occasion

Occasion suitability: Match. The confirmed styles align with the suggested smart casual style for this job interview. No organiser dress code or event compliance has been verified.

Colours

Black form a simple neutral base. Repeated black links the pieces at the colour level.

Style

Your shirt is smart casual and your trousers are smart casual. They share a consistent style.

What you could try

No clothing change is needed for the goals supported by these confirmed details.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
Colour or style coordination does not settle the unanswered occasion-suitability question. No event dress code or required replacement has been inferred.
This is a provisional appearance suggestion, not proof of dress-code compliance, professional suitability, current physical condition, wearer fit, shoes or accessories.
```

#### R03: Do I look smart casual?

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Pass**.

```text
Outfit assessment

Your confirmed outfit matches the assessed goals.
About your outfit

Desired appearance: Match. The confirmed styles match your smart casual desired look.

What you could try

No clothing change is needed for the goals supported by these confirmed details.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
```

#### R04: Do I look sporty?

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Pass**.

```text
Outfit assessment

Some requested goals are not achieved.
About your outfit

Desired appearance: Not achieved. Some confirmed garment styles differ from your sporty desired look.

What you could try

For the sporty look, consider black shirt and black trousers with that styling. Keep your required details. These are possible clothing options to reassess, with no verified alternatives or guaranteed suitability.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
```

#### R05: Am I dressed smart casual?

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Pass**.

```text
Outfit assessment

Your confirmed outfit matches the assessed goals.
About your outfit

Desired appearance: Match. The confirmed styles match your smart casual desired look.

What you could try

No clothing change is needed for the goals supported by these confirmed details.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
```

#### R06: Is this suitable for shopping, and do my garments have contrasting styles?

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Pass**.

```text
Outfit assessment

Some requested goals are not achieved. Other assessed goals match.
About your outfit

Intentional style contrast: Not achieved. The shared style labels do not show the contrast you wanted.

For your occasion

Occasion suitability: Match. The confirmed styles fall within the suggested casual and smart casual style range. They do not establish an exact casual style match. No organiser dress code or event compliance has been verified.

Colours

Black form a simple neutral base. Repeated black links the pieces at the colour level.

What you could try

To create the style difference you want, try a different style for one piece, such as your black shirt or black trousers, keeping the other pieces as your reference. Keep your required details. These are possible clothing options to reassess, with no verified alternatives or guaranteed suitability.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
Colour or style coordination does not settle the unanswered occasion-suitability question. No event dress code or required replacement has been inferred.
This is a provisional appearance suggestion using saved labels, which may be unreviewed. It does not establish dress-code compliance, lab, PE, uniform, specialised activity, weather protection, comfort, shoes or accessories.
```

#### R07: Is this suitable for shopping? I want my garments to have contrasting styles.

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Pass**.

```text
Outfit assessment

Some requested goals are not achieved. Other assessed goals match.
About your outfit

Intentional style contrast: Not achieved. The shared style labels do not show the contrast you wanted.

For your occasion

Occasion suitability: Match. The confirmed styles fall within the suggested casual and smart casual style range. They do not establish an exact casual style match. No organiser dress code or event compliance has been verified.

Colours

Black form a simple neutral base. Repeated black links the pieces at the colour level.

What you could try

To create the style difference you want, try a different style for one piece, such as your black shirt or black trousers, keeping the other pieces as your reference. Keep your required details. These are possible clothing options to reassess, with no verified alternatives or guaranteed suitability.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
Colour or style coordination does not settle the unanswered occasion-suitability question. No event dress code or required replacement has been inferred.
This is a provisional appearance suggestion using saved labels, which may be unreviewed. It does not establish dress-code compliance, lab, PE, uniform, specialised activity, weather protection, comfort, shoes or accessories.
```

#### R08: Is this outfit suitable for an interveiw?

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Fail**.

```text
Outfit assessment

Your confirmed outfit matches the assessed goals.
For your occasion

Occasion suitability: Match. The confirmed styles align with the suggested smart casual style for this job interview. No organiser dress code or event compliance has been verified.

Colours

Black form a simple neutral base. Repeated black links the pieces at the colour level.

Style

Your shirt is smart casual and your trousers are smart casual. They share a consistent style.

What you could try

No clothing change is needed for the goals supported by these confirmed details.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
Colour or style coordination does not settle the unanswered occasion-suitability question. No event dress code or required replacement has been inferred.
This is a provisional appearance suggestion, not proof of dress-code compliance, professional suitability, current physical condition, wearer fit, shoes or accessories.
The interview type and actual dress code are unspecified. Smart casual is a provisional convention for an ordinary interview, not a verified employer or organiser requirement.
```

#### R09: Is this suitable for an interview? I must wear black trousers.

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Fail**.

```text
Outfit assessment

Your confirmed outfit matches the assessed goals.
For your occasion

Occasion suitability: Match. The confirmed styles align with the suggested smart casual style for this job interview. No organiser dress code or event compliance has been verified.

Colours

Black form a simple neutral base. Repeated black links the pieces at the colour level.

Your requirements

This meets your requirement: the trousers include black.

Style

Your shirt is smart casual and your trousers are smart casual. They share a consistent style.

What you could try

No clothing change is needed for the goals supported by these confirmed details.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
Colour or style coordination does not settle the unanswered occasion-suitability question. No event dress code or required replacement has been inferred.
This is a provisional appearance suggestion, not proof of dress-code compliance, professional suitability, current physical condition, wearer fit, shoes or accessories.
The interview type and actual dress code are unspecified. Smart casual is a provisional convention for an ordinary interview, not a verified employer or organiser requirement.
```

#### R10: Is this suitable for an interview? I must wear white trousers.

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Fail**.

```text
Outfit assessment

A mandatory clothing requirement is not met.
For your occasion

Occasion suitability: Match. The confirmed styles align with the suggested smart casual style for this job interview. No organiser dress code or event compliance has been verified.

Colours

Black form a simple neutral base. Repeated black links the pieces at the colour level.

Your requirements

Your trousers are black, but you need to wear white trousers.

Style

Your shirt is smart casual and your trousers are smart casual. They share a consistent style.

What you could try

Consider a white pair instead. The colour and clothing type match this stated condition; a replacement still needs your confirmation.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
Suggested alternatives are possibilities to consider, not confirmed wardrobe items.
This is a provisional appearance suggestion, not proof of dress-code compliance, professional suitability, current physical condition, wearer fit, shoes or accessories.
The interview type and actual dress code are unspecified. Smart casual is a provisional convention for an ordinary interview, not a verified employer or organiser requirement.
```

#### R11: Is this suitable for a visa interview?

Evidence: g1 black shirt / smart_casual; g2 black trousers / smart_casual. Status: **Pass**.

```text
Outfit assessment

Some request details need clarification.
Please clarify

What is the occasion, and will you be taking part, presenting, attending or interviewing?

What you could try

Which specialist interview and actual clothing instructions apply? The ordinary interview convention has not been substituted. Which confirmed outfit or appearance relationship would you like assessed? The supported meaning is not yet clear.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
```

#### R12: Do I look smart casual?

Evidence: g1 black shirt / smart_casual; g2 black trousers / sporty. Status: **Pass**.

```text
Outfit assessment

Some requested goals are not achieved.
About your outfit

Desired appearance: Not achieved. Some confirmed garment styles differ from your smart casual desired look.

What you could try

For the smart casual look, consider black trousers with that styling. Keep your required details. These are possible clothing options to reassess, with no verified alternatives or guaranteed suitability.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
```

#### R13: Do I look smart casual?

Evidence: g1 black shirt / smart_casual; g2 black trousers / Unknown. Status: **Pass**.

```text
Outfit assessment

Some requested goals remain unresolved.
About your outfit

Desired appearance: Unresolved. There is insufficient confirmed style information to assess your smart casual desired look.

What you could try

Confirm the missing garment colours or styles for the unresolved goal if you can; otherwise keep them Unknown.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
Some styles are Unknown, so the style comparison covers only the pieces you checked.
```

#### R14: Do I look smart casual?

Evidence: g1 black shirt / sporty; g2 black trousers / sporty. Status: **Pass**.

```text
Outfit assessment

Some requested goals are not achieved.
About your outfit

Desired appearance: Not achieved. Some confirmed garment styles differ from your smart casual desired look.

What you could try

For the smart casual look, consider black shirt and black trousers with that styling. Keep your required details. These are possible clothing options to reassess, with no verified alternatives or guaranteed suitability.

Things to keep in mind
This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.
```

## 5. Additional browser workflows

| ID | Input / precondition and action | Expected | Actual | Status |
|---|---|---|---|---|
| W01 | New current request: interview plus mandatory black trousers | A current actionable result | HTTP 201 in 18.722 s; current recommendation and rating controls displayed | Pass |
| W02 | Click Like this outfit on that exact outfit | Save requested rating and show success | HTTP 200; saved verdict `like`; Like pressed `true`, Dislike pressed `false`; 21.476 s | Pass |
| W03 | Click Dislike this outfit on that exact outfit | Save requested rating and show success | HTTP 200; saved verdict `dislike`; Like pressed `false`, Dislike pressed `true`; 11.549 s | Pass |
| W04 | Click Clear feedback on that exact outfit | Save requested rating and show success | HTTP 200; saved verdict `None`; Like pressed `false`, Dislike pressed `false`; 11.024 s | Pass |
| W05 | Click Suggest another outfit for the interview/black-trousers request | Different eligible combination; retain mandatory requirements | HTTP 201 in 34.028 s; distinct garment set `True`; exact hard-intent equality `True`; black trousers retained | Pass |
| W06 | Select second wearer, open New Chat and submit Recommend any outfit; return to first wearer | Correct wearer/result binding; separate conversation state | HTTP 201 in 43.776 s; response/intent/receipt bind the selected second wearer. Returning restores first wearer's interview-plus-black-trousers saved request | Pass |
| H01 | Visit Home | Fresh valid owned combination, avoiding immediate repeat where possible | HTTP 201 in 3.634 s; new receipt and distinct garment set from preceding Home result | Pass |
| H02 | Refresh Home | Fresh valid owned combination, avoiding immediate repeat where possible | HTTP 201 in 3.686 s; new receipt and distinct garment set from preceding Home result | Pass |
| H03 | Revisit after visibly loading Profile first | Fresh valid owned combination, avoiding immediate repeat where possible | HTTP 201 in 2.187 s; new receipt and distinct garment set from preceding Home result | Pass |
| P01 | Toggle Black in first wearer's Clothing preferences; Save changes | Visible save success; atomic persistence | HTTP 200; Clothing preferences saved. Preference changed only in disposable data | Pass |
| P02 | Reload Profile | Restore the saved Black state | Actual `false`, expected `false` | Pass |
| P03 | Select second wearer in Profile | Fetch that wearer's preference state, without carrying pending first-wearer edits | Wearer-bound preference GETs returned the second profile; no mutation submitted for it | Pass |
| P04 | Switch back to first wearer | Retain its saved preference | Black state `false`, matching P02 | Pass |
| L01 | Open Recommendation history | 12 clickable records on first page | 12 cards; garment previews present; existing 100-conversation retention disclosure retained; no observed model calls | Pass |
| L02 | Click Next | Different next 12 records | 12 cards, different record hrefs, Page 2 indicator | Pass |
| L03 | Click Previous | Restore original page | Exact first-page href equality `True` | Pass |
| L04 | Click newest recommendation card | Open unchanged read-only result without inference/generation | Result rendered in 4.671 s; generation POSTs 0; observed model-call log growth 0 bytes; no rating/generation controls | Pass |
| L05 | Search the retained older request through UI | Find corresponding historical entry | HTTP 200; matching older cards present | Pass |
| L06 | Click retained `registered-wardrobe-quality-1.1.0` result | Verify old signed record read-only under current defaults | Rendered in 1.575 s; generation POSTs 0; model-call log growth 0 bytes | Pass |

Wearer isolation here means correct same-account profile, eligibility, preference and conversation binding. Shared account garments can legitimately be eligible for both wearers; identical eligible pieces are not by themselves leakage. This task did not perform an adversarial cross-account penetration test or prove all archived versions readable.

### Exact rating success feedback

**W02**

```text
Would you wear this?

Your rating helps shape future suggestions.

Liked
Dislike
Clear

Liked outfit saved.

Ratings apply to this exact outfit and influence future new requests. Viewing or saving an outfit does not rate it.
```

**W03**

```text
Would you wear this?

Your rating helps shape future suggestions.

Like
Disliked
Clear

Disliked outfit saved.

Ratings apply to this exact outfit and influence future new requests. Viewing or saving an outfit does not rate it.
```

**W04**

```text
Would you wear this?

Your rating helps shape future suggestions.

Like
Dislike

Outfit rating cleared.

Ratings apply to this exact outfit and influence future new requests. Viewing or saving an outfit does not rate it.
```

Reloading an Assistant result intentionally turns it into a saved read-only recommendation. That behaviour was observed; absence of rating/alternative controls on that historical view is not a failed current-rating action. No inference or mutation was triggered merely by opening the two tested historical results.

## 6. Fresh Student 1 extraction: blocked, not failed inference

| ID | Preconditions / input / action | Expected | Actual | Status |
|---|---|---|---|---|
| E01 | Fresh user games-closed/jobs-idle/monitored-desktop permission; retained genuine source on a fresh disposable upload; one Extract clothes click | Readiness followed by one extraction only when every check admits | Readiness HTTP 200, status `unable_to_verify`, ready false; `0` extraction POSTs; no attempt consumed | Blocked |

An independent metadata snapshot immediately before the click measured **9.089 GiB available RAM**. Original processing, visualisation and group-visualisation job tables had no queued/processing jobs. The UI's seven review-required processing entries were not seven active inference jobs. This snapshot is not a passed admission: the readiness response left RAM, VRAM, job, coordination and quietness checks unverified/null.

Exact visible response:

```text
Extract clothes

By clicking Extract clothes, you confirm games are closed and processing/try-on are idle, and permit this extraction with monitored desktop activity. Safety checks run automatically. You can also enter clothes manually.

Extraction unavailable

The system could not verify that extraction is safe. Check the backend and try again. No extraction attempt was used.

Extract clothes
```

The disposable backend ran on 8017. `student1_review_execution.readiness` calls `_capture_review_snapshot`, then `student1_desktop_experiment.capture_snapshot`; its first operation is `backend_listener`. That guard requires the current process to be the unique backend listener on **8000**. The real backend remained on 8000 with a different verified PID. The isolated process therefore cannot meet this ownership condition. The exact guard exception is `PermissionError("Research execution requires one verified backend8000 worker")`; the readiness wrapper catches it and returns the generic unverified status. This first-condition diagnosis follows the unchanged code and observed listener identities; the HTTP response itself does not expose an exception traceback.

This establishes a test-environment ownership blocker, **not** evidence of insufficient RAM, GPU exhaustion, missing weights or a failed garment model. No GPU sampling window, loading permit, extraction worker, YOLO/SigLIP/Fashionpedia execution, segmentation, palettes or fresh garment attributes were reached. Accordingly fresh mask/crop usability, real garment correction/confirmation and subsequent assessment using freshly extracted facts remain unverified. The controlled Reviewer tests above must not be substituted for them.

The guard was not bypassed or repointed. No extraction retry, lease reset or failed-attempt deletion occurred. Completing this remaining workflow requires the proper owned normal backend and normal authentication (or a separately approved test deployment consistent with that ownership contract), fresh current permission/admission, and one new disposable upload. This task schedules no such attempt.

## 7. Confirmed findings, concerns and legitimate limitations

| Finding | Evidence | Assessment / relevant source |
|---|---|---|
| Unspecified interviews displayed as job interviews | R01/R08/R09/R10 say “for this job interview” and later say the interview type is unspecified | Confirmed feedback precision defect. The provisional ordinary-interview convention is retained upstream, but downstream occasion display uses the job-interview convention label. Shared adapter: `backend/app/application/outfit_review/shared_occasion_adapter_consolidated.py:68–74`; final presentation: `review_feedback_v17.py:16–92`. No claim that the parser invented a candidate role. |
| Singular colour grammar | R01/R02/R06–R10: “Black form a simple neutral base.” | Confirmed copy defect. Neutral-base template in `backend/app/application/outfit_review/review_colour.py:96`, inherited shortening in `review_feedback_v146.py:22–23` retains plural agreement for a single colour name. |
| Stale uncertainty footer after an assessed match | The matched occasion results retain “Colour or style coordination does not settle the unanswered occasion-suitability question.” | Questionable/inconsistent user-facing copy. `review_feedback_v148.py:78` appends the inherited limitation; `review_feedback_v17.refine` later replaces objective outcomes/overall text but retains inherited limitations. Dress-code uncertainty is legitimate; its wording should distinguish that from the already assessed saved-style goal. |
| Specialist clarification not focused on the actual missing input | A14 asks “Which occasion or activity do you mean?” despite visa interview; R11 asks a broad occasion/role question before the more specific clothing-instructions reason | Confirmed usability weakness, with safe refusal preserved. Generic context/role copy is visible in `frontend/lib/recommendation-messages.ts:105–107` and `backend/app/application/outfit_review/review_feedback_v142.py:130`. Supported ordinary-interview fallback was correctly not substituted. |
| Generic Unknown advice | R13 asks to confirm missing colours or styles even though both colours are black and only lower style is Unknown | Minor specificity weakness in `review_feedback_v17.py:60–61`; Unknown is correctly retained. |
| Verbose hypothetical advice / saved-label caveats | R04/R06/R07/R12/R14 include generic “Keep your required details” and no-guarantee boilerplate; R06/R07 retain “which may be unreviewed” after explicit confirmation | Usability concern, not invented garments. Conditional style-change suggestions have a traceable mismatch; wording can be more concise and evidence-specific without weakening requirements. |

No selected garment violated the inspected mandatory black-top, no-shorts or black-trousers conditions. No wardrobe insufficiency occurred in those cases: suitable qualified records existed in this data copy. Unknown pattern/construction evidence legitimately limited compatibility; the system disclosed it. Saved style alignment, repeated colours and project occasion heuristics do not establish attractiveness, dress-code approval, comfort, physical fit or sports performance.

The safest next review scope is narrow presentation correction for the confirmed wording defects, plus completion of the separately guarded fresh-extraction acceptance. No new NLP architecture, scoring change or fashion rule is justified by these results alone. No fixes are implemented in this task.

## 8. Test-environment interruptions retained separately

1. **Five initial Assistant saves (A02–A06) returned HTTP 503/PersistenceFailure.** The data copy lacked `storage/phase2nd/runtime.private.json`, required when the existing retention mechanism verifies an old mixed-development lineage boundary. Trace locations include `saved_history.stored_receipt_signature:23`, `history_retention.make_boundary:94`, and `history_retention.enforce:157`. The original authority was copied privately, preserving its catalogue/signing identity and changing only the disposable database/media bindings. No proof was forged/re-signed and no original configuration was edited. The five affected UI cases were then executed successfully with the same expectations. Original results remain in `ASSISTANT_RESULTS.private.json`; successful reruns are in `ASSISTANT_SETUP_CORRECTED.private.json`. This is test-storage correction, not a repaired application defect or fresh independent language batch.

2. **First revisit observation timed out after an immediate Profile→Home click sequence.** No committed Profile view was established and no new Home POST was observed. The retained result remains in `RESULT_home_preferences.private.json`. A genuine visible Profile load followed by Home navigation produced H03 successfully. The original rapid-navigation result is not sufficient evidence of a production revisit defect; rapid transition behaviour was not exhaustively characterised.

3. **Test transport reset before W06.** The private Node proxy exited on an unhandled disconnected development websocket (`ECONNRESET`); no W06 recommendation POST had been made. Only the private helper socket error handling was corrected. The isolated test host was restarted, the existing session reused, and W06 completed. Normal application processes and source remained unchanged. The transport fault is not attributed to Student 1, NLP or production ownership monitoring.

4. **Transient authentication-storage diagnostics were retained.** The isolated backend logged five `authentication_storage_failure` events during the run, including after the disposable setup was corrected. They did not prevent final capability/history/profile checks. They are not model-classification errors, but their exact storage cause was not established by the retained `StorageUnavailable` log. Possible concurrent-storage contention remains a hypothesis, not a proven defect or a passed resilience test. The raw log and diagnostic IDs remain private.

These interruptions mean this was not a completely uninterrupted clean-room run. They have not been converted into silent application passes or used to claim end-to-end performance acceptance.

## 9. Timing, resource observations and cleanup

- Successful/expected-outcome Assistant UI cases: 5.693–50.453 s (median 25.067 s). A01 includes initial model loading; A14 is a refusal, so the range mixes unlike workloads.
- Reviewer submissions: 1.467–4.982 s (median 2.368 s). Timed from the submission click through response and a short rendering wait.
- Alternative: 34.028 s. Rating actions: 21.476 s, 11.549 s, 11.024 s.

- Partial-window, one-second process/resource sampling: minimum available RAM **7.903 GiB**, maximum sampled disposable-backend RSS **1040.8 MiB**, maximum sampled process CPU **335.9%** across logical cores. This sampler began after the first cold load and restarted after the transport interruption: it is not whole-run peak or cold-load memory evidence.

- Fresh metadata available RAM before the second disposable cold load was **9.296 GiB**. Existing 8 GiB preload and 2 GiB runtime NLP guards were retained. The below-8-GiB minimum above occurred with models already loaded and remained above the runtime floor; it does not authorise a below-floor cold load.

- These are actual instrumented development-browser timings with a transparent proxy and passive call logging, not controlled before/after benchmarks. Browser rendering waits and instrumentation overhead are included. No NFR-02, five-second, large-wardrobe or desktop smoothness acceptance is claimed; no new direct wearer usability observations were collected.

- Chromium closed normally. Only verified disposable backend processes were terminated after requests completed; the proxy was closed. Ports 8017/3017 are no longer listening. The original backend/frontend listeners remained at their original PIDs. Available RAM measured **9.057 → 9.906 GiB** around final backend cleanup. Disposable SQLite `integrity_check`: `ok`. Global extraction lease present after cleanup: `False`. No extraction worker had existed to clean up.

## 10. Evidence, preservation and outstanding verification

Private evidence root: `%LOCALAPPDATA%/SmartWardrobe/reviews/manual_acceptance_20261206_01/`. It contains private source/account/photo and signed-provenance data; do not add the directory to Git. Only this sanitised Markdown report belongs in repository documentation.

| Evidence | Contents |
|---|---|
| `SOURCE_BASELINE.private.json`, `PRESERVATION.private.json` | HEAD, source/environment identities and unchanged live-table checks |
| `ASSISTANT_PLAN.json`, `ASSISTANT_RESULTS.private.json`, `ASSISTANT_SETUP_CORRECTED.private.json` | Exact requests/expectations, original setup failures and successful real browser results |
| `INDEPENDENT_FACT_AUDIT.private.json` | Exact selected identities, qualified facts, mandatory-condition checks and interpretation |
| `REVIEWER_PLAN.json`, `REVIEWER_RESULTS.private.json` | Authored confirmed controls, actual typed results, full visible feedback and response times |
| `ACTIONS_RESULTS.private.json`, `HOME_PREFERENCES*.private.json` | Actual ratings, alternative, Home, preference saving and state recovery |
| `HISTORY_TARGETS.private.json`, `HISTORY_BROWSER.private.json` | Old signed version selection, pagination, browser rendering and zero-inference observations |
| `WEARER_ISOLATION.private.json`, `WEARER_RETURN_CONFIRMED.private.json` | Profile-bound recommendation and separate returned conversation |
| `EXTRACTION_BEFORE.private.json`, `EXTRACTION_PROGRESS.private.json`, `EXTRACTION_BROWSER.private.json` | Single click, refusal, zero extraction POSTs, unchanged attempt allowance |
| `HTTP_*.private.json`, `BROWSER_CAPABILITIES.private.json` | Actual authenticated backend responses observed by Chromium; Login token responses excluded |
| `MODEL_CALLS.private.jsonl`, `RESOURCE_SAMPLES.private.jsonl`, backend logs | Actual model-function evidence, partial resource samples and nonpassing diagnostics |
| `RESULT_*.private.json`, `CLEANUP.private.json` | Harness interruptions, final outcomes and cleanup verification |

Preservation check: all **2971** existing snapshotted files matched their starting SHA-256 values; `backend/.env` matched; all **27 live tables** matched their read-only preservation baseline, including records/counts; HEAD remained `22487c3d279e1776b43ad39d4e1c929bfdfca7da`. These comparisons cover the original live database, not the intentionally mutated disposable copy. The table baseline was recorded after isolated testing had started; no test traffic was routed to the original database. Pre-existing source changes, index-only cleanup, rollback refs, historical readers and failed extraction evidence were not modified. Only this report is added to the working tree by this task.

Outstanding: fresh guarded Student 1 extraction and subsequent fresh-fact review; physical recognition accuracy; direct wearer judgments of advice usefulness; other historical versions not opened here; adversarial cross-account testing; sustained desktop responsiveness; full resource peaks/cold-load profiling; large-wardrobe and NFR acceptance. None is declared passed from the focused browser checks, inherited old test totals or successful HTTP responses. No additional automated regression suite was run as a substitute for this acceptance task.

The requested browser testing is complete with the documented extraction block and feedback failures. The implementation has intentionally been left unchanged for review.
