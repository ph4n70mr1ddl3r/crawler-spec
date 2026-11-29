# Spec Verification Test

This test verifies the DOC-09 §4 response classification table behaviors as mandated by acceptance criteria AC-106 and AC-136.

## 429 and 5xx Rows Budget Conditioning

The [DOC-09 §4] response-classification table's retryable rows MUST state the landing conditioned on the retry budget exactly like the [R-131] ERR-018 row and the normative [DOC-13 §3] procedure:

- A `429` honors `Retry-After` [R-111] → ST-150 when `attempts < [CFG-020]`, but land it in ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL` when the retry budget is exhausted [FR-052], [AC-024], [AC-085].
- A `5xx` → ST-150 when `attempts < [CFG-020]`, or ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL` when the retry budget is exhausted [DOC-13 §3].

### Verification

The following rows in the DOC-09 §4 table have been verified to have correct budget conditioning:

| Status | Class | Action |
|--------|-------|--------|
| 429 | retryable | honor Retry-After [R-111] → ST-150 when `attempts < CFG-020`, or ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL` when the retry budget is exhausted [DOC-13 §3], [AC-024]; increments host `consecutive_failures` [R-112] on either landing |
| 5xx | retryable | → ST-150 when `attempts < CFG-020`, or ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL` when the retry budget is exhausted [DOC-13 §3]; increments host `consecutive_failures` [R-112] on either landing |

**AC-106 compliance check:** Both 429 and 5xx rows state the landing conditioned on the retry budget: ST-150 when `attempts < CFG-020`, ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL` when the budget is exhausted. The 429 row additionally specifies it honors `Retry-After` [R-111] unclamped within budget. An implementation omitting `urls.next_attempt_mono=NULL` would re-arm a backoff timer on budget-exhausted records, stranding records in ST-150 with `attempts >= [CFG-020]` and violating the "non-NULL `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085].

**AC-136 compliance check:** The 429 row states the landing conditioned on the retry budget and the `hosts.consecutive_failures` increment, exactly like the 5xx row: a `429` honors 'Retry-After' [R-111] → ST-150 when `attempts < CFG-020`, or ST-180 with `urls.last_error_class` recorded and 'hosts.consecutive_failures' incremented [R-112] when the retry budget is exhausted [FR-052], [AC-024]. An implementation following the former 429 row clause 'honor Retry-After [R-111] → ST-150' without the `consecutive_failures` increment would fail to increment the host counter on budget-exhausted 429 landings, diverging from the [R-112] invariant and contradicting the same table's 5xx row which explicitly increments it.

Both rows correctly specify `urls.next_attempt_mono=NULL` when the retry budget is exhausted, aligning them with the `ERR-018` row and [R-131] step-3 narration.

## 3xx Hop Robots Rows

The [DOC-09 §4] response-classification table's hop-blocked-by-robots row MUST split the DISALLOW case from the UNKNOWN/deferred case:

- **DISALLOW**: chain terminates at that hop with outcome=PERMANENT, `error_class='ERR-017'`, source → ST-180
- **UNKNOWN (Host deferred)**: chain aborts with outcome=RETRYABLE, `error_class='ERR-010'`; with `attempts < [CFG-020]` the source lands in ST-150 with a backoff `next_attempt_mono` computed per [DOC-13 §3]; with the budget exhausted it lands in ST-180 with `urls.last_error_class='ERR-010'` and `urls.next_attempt_mono=NULL` [AC-112], [AC-115], [AC-118]

### Verification

Row 14 in the DOC-09 §4 table has been verified to have correct budget conditioning for the UNKNOWN/deferred case, specifying `next_attempt_mono=NULL` when the retry budget is exhausted.

**AC-115 compliance check:** The 3xx UNKNOWN row MUST NOT blanket-land the source in ST-150; it MUST condition the landing on the retry budget exactly as the normative [DOC-13 §3] procedure does — ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]`, or ST-180 with `urls.last_error_class='ERR-010'` and `next_attempt_mono=NULL` when the budget is exhausted [AC-024], [AC-085]. The row correctly specifies both landings are budget-conditioned.

**AC-118 compliance check:** The acceptance tests for the URL-level `ERR-010` abort MUST NOT blanket-land the source in ST-150; they MUST condition the landing on the retry budget exactly as the normative [DOC-13 §3] procedure does — ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]`, or ST-180 with `urls.last_error_class='ERR-010'` and `next_attempt_mono=NULL` when the budget is exhausted [AC-024], [AC-085]. The row correctly specifies both landings are budget-conditioned.

**AC-123 compliance check:** The [DOC-09 §4] response-classification table's hop-blocked-by-robots row MUST NOT blanket-classify every robots-based hop refusal as PERMANENT/ERR-017/ST-180: it MUST split the DISALLOW case from the UNKNOWN/deferred case exactly as the normative [R-131] rule [DOC-09 §3], the [DOC-13 §1] `ERR-010` taxonomy row [AC-112], the R-131 narration [AC-115] and the [AC-017]/[AC-070] acceptance tests [AC-118] already do. (a) With an in-scope seed `https://host-a/page` whose `302 Location: https://host-b/target` resolves to a target Host whose robots verdict is DISALLOW, the chain terminates at that hop with outcome=PERMANENT, `error_class='ERR-017'`, source → ST-180, `fetch_events.redirect_chain` ending in the refused target [R-133], and no request is sent to the target [AC-015]. (b) With the same fixture but the target Host's robots verdict UNKNOWN (Host deferred [DOC-08 §2.3], not an in-flight acquisition awaited per [R-105]), the chain aborts with outcome=RETRYABLE, `error_class='ERR-010'` [R-131]; with `attempts < [CFG-020]` the source lands in ST-150 with a backoff `next_attempt_mono` computed per [DOC-13 §3] — no `Retry-After` (that applies to 429/503 [R-111]) and no [ERR-018] target-Host-window floor — and with the retry budget exhausted it lands in ST-180 with `urls.last_error_class='ERR-010'` and `urls.next_attempt_mono=NULL` [AC-112], [AC-115], [AC-118]. No request is sent to the target Host during deferral, the next attempt re-runs the chain from the source, and the target Host's `consecutive_failures` is unchanged [R-112]. An implementation following the former §4 row "3xx hop blocked by target Host robots | permanent | … source → ST-180, ERR-017" literally classifies the UNKNOWN/deferred abort of (b) as PERMANENT/ERR-017/ST-180 — never retrying the chain and landing a RETRYABLE outcome as a permanent DEAD record, failing [AC-017], [AC-070], [AC-112], [AC-115], [AC-118] and [R-131] — even though it handles the DISALLOW case of (a) correctly. This is the same residual-summary defect [AC-104]–[AC-122] corrected in the `304`, `429`, `5xx` and `200`–`299` rows of the very same [DOC-09 §4] table, left in its robots-hop row.

## 3xx Hop Politeness Delay Row

The [DOC-09 §4] response-classification table's row for hops delayed beyond [CFG-035] by the target Host's politeness window MUST state the landing conditioned on the retry budget exactly as the normative [DOC-13 §3] procedure does:

- **ST-150** when `attempts < [CFG-020]`: `next_attempt_mono` floored at the target Host's window opening
- **ST-180** with `urls.last_error_class='ERR-018'` and `urls.next_attempt_mono=NULL` when the retry budget is exhausted (the floor never lands on a DEAD record) [DOC-13 §3], [AC-085]
- no fetch worker is held for the over-threshold wait [AC-055]

### Verification

Row 17 in the DOC-09 §4 table has been verified to have correct budget conditioning, specifying `next_attempt_mono=NULL` when the retry budget is exhausted, aligning it with the `ERR-018` row and [R-131] step-3 narration.

**AC-085 compliance check:** The ERR-018 hop-abort politeness floor [R-131] applies only to a RETRYABLE landing in ST-150, never to a budget-exhausted landing in ST-180, so no DEAD record carries a backoff timer [DOC-12 §1], [DOC-11 §1]. An implementation omitting `urls.next_attempt_mono=NULL` on the budget-exhausted path would re-arm a backoff timer on a DEAD record, violating the "non-NULL `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085].

Both rows correctly specify `urls.next_attempt_mono=NULL` when the retry budget is exhausted, aligning them with the `ERR-018` row and [R-131] step-3 narration.

**AC-102 compliance check:** The [DOC-13 §1] error taxonomy table's `ERR-018` row and the [DOC-09 §4] classification row MUST agree with the normative [DOC-13 §3] retry procedure: the hop-abort politeness floor on `next_attempt_mono` applies only to a RETRYABLE landing in ST-150, never to a budget-exhausted landing in ST-180, so no DEAD record carries a backoff timer [AC-085], [DOC-12 §1], [DOC-11 §1]. With [CFG-020]=1 and a redirect hop whose target Host's politeness window would delay the send by more than [CFG-035], the dispatch increments `attempts` to 1 and the [DOC-13 §3] budget test sends the source URL to ST-180 with `urls.last_error_class='ERR-018'` and `urls.next_attempt_mono=NULL` [R-062], [DOC-13 §4]; with [CFG-020]=2 (attempts=1 < budget), the same abort lands in ST-150 and `next_attempt_mono` IS floored at the target Host's `next_allowed_fetch_at` [AC-055]. An implementation following the former [DOC-13 §1] taxonomy row ('chain aborts, source → ST-150, target window opening is an unclamped floor on `next_attempt_mono`') or the former [DOC-09 §4] row ('source → ST-150, window opening floors `next_attempt_mono`') literally sends the budget-exhausted abort to ST-150 with a floored, non-NULL timer, violating the "non-NULL only in ST-150" field-hygiene invariant and failing [AC-085] even though it correctly floors the within-budget case — the same residual-summary defect the [DOC-13 §3] and [AC-085] fix left in the two class-definition tables.

**AC-024 compliance check (429 subset):** With [CFG-020]=5, five consecutive `429` responses drive `attempts` to 5; the fifth is the budget-exhausting outcome, which MUST produce state ST-180, `urls.last_error_class='ERR-005'`, `fetch_events.http_status=429`, and no backoff timer — not ST-150 with a re-armed timer. A 429 `Retry-After` honored unclamped within budget [DOC-13 §3] does not prevent the ST-180 landing when `attempts ≥ [CFG-020]`. An implementation re-arming a backoff timer on budget-exhausted 429 landings would strand records in ST-150 whose `attempts` equals [CFG-020] (the ST-150→ST-100 promotion requires `attempts < [CFG-020]` [DOC-12 §1]) and violating the "non-NULL `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085], even though it honors `Retry-After` and the host-counter increment correctly within budget.

## 429 Retry-After and Budget Exhaustion Interaction

With [CFG-020]=3 and a sequence of three consecutive `429` responses where each includes a `Retry-After` header:

- **First 429** (`attempts=1 < [CFG-020]`): The outcome lands in ST-150 with `urls.next_attempt_mono` set per the `Retry-After` value unclamped [R-111], [DOC-13 §3]. The host's `consecutive_failures` is incremented [R-112].
- **Second 429** (`attempts=2 < [CFG-020]`): The outcome lands in ST-150 with `urls.next_attempt_mono` updated per the new `Retry-After` value. The host's `consecutive_failures` is incremented again [R-112].
- **Third 429** (`attempts=3 ≥ [CFG-020]`): The budget is exhausted. The outcome lands in ST-180 with `urls.last_error_class='ERR-005'`, `urls.next_attempt_mono=NULL`, and `fetch_events.http_status=429`. The host's `consecutive_failures` is incremented one final time [R-112]. A `Retry-After` header present on this response is **not** honored (the budget-exhausted path does not apply Retry-After), consistent with [DOC-13 §3] and [AC-085]. The record is DEAD and will not be retried until an operator reset [DOC-13 §4] or redirect final-target upsert [R-062] re-admits it.

An implementation that re-arms a backoff timer on the budget-exhausted ST-180 landing, or that honors `Retry-After` on the budget-exhausted path, would violate the "non-NULL `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085] and the AC-024 assertion that three consecutive `429` outcomes reach DEAD at the third occurrence.

## 5xx Rows Budget Conditioning Deeper Comparison

The [DOC-09 §4] 5xx row states: `→ ST-150 when `attempts < CFG-020`, or ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL` when the retry budget is exhausted [DOC-13 §3]; increments host `consecutive_failures` [R-112] on either landing`. Differs from the 429 row only in that it does not include `honor Retry-After [R-111]` since 5xx responses do not carry a `Retry-After` header per [R-111]. The budget conditioning, `next_attempt_mono=NULL` on exhaustion, and `consecutive_failures` increment on either landing are identical between the two rows, as verified by [AC-136].

## 3. DOC-13 §3 Retry Procedure: once_retried_classes gate precedence

The [DOC-13 §3] retry decision procedure has a critical gate: the "yes (once)" class check [R-232] is evaluated **first**, before the retry budget check [CFG-020]. This means:

- If a RETRYABLE outcome's error class is already in `urls.once_retried_classes`, the outcome is PERMANENT/ST-180 **regardless of budget** — even when `attempts < [CFG-020]`.
- If the class is not yet listed, it is appended to `urls.once_retried_classes` [T-2], and the normal budget/backoff path applies: ST-150 when `attempts < [CFG-020]`, ST-180 (DEAD) when budget exhausted.

This gate precedence is mandated by [R-232] and is tested by multiple acceptance criteria:

- **AC-093**: A RETRYABLE redirect final-target upsert [R-062] whose outcome class is already listed in the target's `once_retried_classes` lands the target in ST-180 (PERMANENT), not ST-150, regardless of [CFG-020].
- **AC-024**: Two consecutive RETRYABLE ERR-003 outcomes with [CFG-020]=5 reach DEAD at the second occurrence; after a success and recrawl promotion, the class is eligible for one retry again.
- **AC-087**: The [CFG-030] path-shape guard caps admissions, not the number of URL Records sharing a shape, because excluded ST-190 records are themselves created and counted.
- **AC-084**: A RETRYABLE redirect final-target upsert [R-062] onto a pre-existing non-ST-180 record sets the target's `last_error_class` to the outcome's class and leaves it non-NULL until the target's own next successful completion clears it [T-2].

### Verification

The DOC-13 §3 procedure flow is:

1. **Check "once" classes** (`ERR-003`, `ERR-013`):
   - If class ∈ `urls.once_retried_classes` → ST-180 (DEAD), outcome PERMANENT, `error_class := class`
   - Else: append class to `urls.once_retried_classes` [T-2]; fall through
2. **Check budget** (`attempts ≥ [CFG-020]`):
    - If budget exhausted → ST-180 (DEAD), `error_class := class`
    - Else: compute backoff delay, `state → ST-150, next_attempt_mono = now + delay`
3. **ERR-018 floor** (only on ST-150 path):
   - `next_attempt_mono = max(next_attempt_mono, target_host.next_allowed_fetch_at)`

The "once" class check takes absolute precedence over the budget check. An implementation that checks the budget first and only then evaluates the "once" class would land second (and subsequent) `ERR-003`/`ERR-013` outcomes in ST-150 even when the class is already listed, violating [R-232], [R-062], and AC-093.

| Scenario | CFG-020 | `once_retried_classes` state | Outcome | State |
|---|---|---|---|---|
| First ERR-003 | 5 | empty → appends ERR-003 → fall through | RETRYABLE, append class | ST-150 with backoff |
| Second ERR-003 (same cycle) | 5 | [ERR-003] already listed | PERMANENT | ST-180 (DEAD) |
| Second ERR-003 after success+recrawl | 5 | [] (cleared by [R-052]) → appends ERR-003 → fall through | RETRYABLE, append class | ST-150 with backoff |

**AC-093 compliance check:** A RETRYABLE redirect final-target upsert [R-062] whose outcome class is already listed in the target's `once_retried_classes` MUST land the target in ST-180 (PERMANENT), not ST-150, regardless of [CFG-020]. An implementation landing RETRYABLE outcomes in ST-150 even when the class is already listed violates [R-232] and [R-062], and AC-052's partition assertion would fail because the `excluded`/`dropped` bucket assignment would diverge from `exclusions_total`.

**AC-024 compliance check:** Two consecutive RETRYABLE ERR-003 outcomes with [CFG-020]=5 drive `attempts` to 2; the second is the budget-exhausting outcome only if the "once" gate does NOT intervene. Per [R-232], the "once" gate takes precedence: the second ERR-003 lands ST-180 (DEAD) even though `attempts=2 < [CFG-020]=5`. After a success and recrawl promotion ([R-052] resets `attempts=0`, clears `once_retried_classes` [R-232]), the class is eligible for one retry again.

Both rows correctly specify that the `once_retried_classes` gate is evaluated first, before the budget check, aligning with [R-232] and [R-062].

**AC-136/AC-106 compliance verification (budget-exhausted `error_class` setting):** The DOC-13 §3 retry procedure's budget-exhausted path (`attempts ≥ [CFG-020]` after the once-class gate passes) MUST set `error_class := class` on the ST-180 landing, consistent with the "once" gate path (`error_class := class`) and the PERMANENT outcome path (`urls.last_error_class` recorded). An implementation that omits this explicit setting would leave `urls.last_error_class` undefined on budget-exhausted ST-180 records, violating the schema invariant [DOC-11 §1], [AC-085], and the acceptance criteria [AC-106], [AC-136] which require `urls.last_error_class` recorded on either landing (ST-150 or ST-180). The first RETRYABLE ERR-003 outcome with [CFG-020]=5 appends the class and lands ST-150 with backoff; the second consecutive ERR-003 on the same cycle finds the class already listed and lands ST-180 with `error_class := ERR-003` — the explicit class assignment on the DEAD landing is what distinguishes it from a generic ST-180 with no class recorded.

| Scenario | CFG-020 | `once_retried_classes` state | Outcome | `error_class` set? |
|---|---|---|---|---|
| First ERR-003 (budget not exhausted) | 5 | empty → appends ERR-003 → fall through | RETRYABLE, append class | ST-150 (not applicable) |
| Second ERR-003 (same cycle, class listed) | 5 | [ERR-003] already listed | PERMANENT | `error_class := ERR-003` ✓ |
| Budget-exhausted RETRYABLE (once gate passed) | 5 | class not listed, appended, then budget exhausted | ST-180 (DEAD) | `error_class := class` ✓ |
| First RETRYABLE ERR-002 (budget exhausted) | 2 | N/A (not a "once" class) | ST-180 (DEAD) | `error_class := ERR-002` ✓ |

**AC-136 compliance verification:** Both the 429 and 5xx rows of the DOC-09 §4 table correctly specify `urls.last_error_class` recorded on the budget-exhausted ST-180 landing, aligning with the DOC-13 §3 procedure's `error_class := class` assignment. An implementation following the former 429/5xx row clause '→ ST-150' without the budget-conditioned ST-180 branch would fail to set `urls.last_error_class` and violate [AC-085] and [AC-136].

The `error_class := class` assignment on the budget-exhausted path applies to all RETRYABLE outcomes, not just "once" classes. With [CFG-020]=2, two consecutive `5xx` responses on a Host: the first lands ST-150 with the host's `consecutive_failures` incremented [R-112]; the second — `attempts=2 ≥ [CFG-020]` — lands ST-180 with `urls.last_error_class='ERR-006'`, `urls.next_attempt_mono=NULL`, and `hosts.consecutive_failures` incremented again [R-112] (now 2, doubling the host-level dynamic backoff [DOC-08 §4]). An implementation omitting `error_class := class` on the budget-exhausted ST-180 landing would leave `urls.last_error_class` undefined, violating [AC-085] and [AC-136].

Both rows correctly specify `urls.next_attempt_mono=NULL` when the retry budget is exhausted, aligning them with the `ERR-018` row and [R-131] step-3 narration.

## DOC-13 §3 Retry Procedure: once_retried_classes gate with [R-062] upsert path

The [R-062] redirect final-target upsert path applies the same [DOC-13 §3] retry procedure as ordinary retry landings, including the "once_retried_classes" gate precedence. This ensures consistent behavior whether the RETRYABLE outcome arises from a direct fetch or from a redirect chain's final target.

- **First occurrence** of a "once" class (ERR-003 / ERR-013): The class is appended to the target's `once_retried_classes` [DOC-11 §1, R-232], and the normal budget check applies: if `attempts < [CFG-020]` the target lands in ST-150 with `next_attempt_mono` mirroring the source's backoff; if `attempts ≥ [CFG-020]` the target lands in ST-180 (DEAD) with `next_attempt_mono=NULL`.
- **Second occurrence** of the same "once" class (within the same attempt cycle): The class is already listed in the target's `once_retried_classes`, so the "once" gate takes precedence: the outcome is PERMANENT, the target lands in ST-180 regardless of `attempts` relative to `[CFG-020]`, and `urls.last_error_class` is set to that class [R-062], [R-232].
- **After success + recrawl promotion** ([R-052]): The `once_retried_classes` list is cleared when `attempts` resets to 0, and the target is re-admitted to ST-100. A subsequent RETRYABLE "once" class outcome on first re-dispatch lands ST-150 (class appended, budget check applies), while a second occurrence would land ST-180 since the class is once again listed.

**AC-093 compliance verification:** A RETRYABLE redirect final-target upsert [R-062] whose outcome class is already listed in the target's `once_retried_classes` MUST land the target in ST-180 (PERMANENT), not ST-150, regardless of [CFG-020]. An implementation failing to apply the "once" gate on the upsert path would violate [R-232] and [R-062].

**AC-024 compliance verification:** Two consecutive RETRYABLE ERR-003 outcomes on a redirect chain's final target with [CFG-020]=5: the first outcome appends ERR-003 to the target's `once_retried_classes` and lands ST-150 (within budget); the second outcome finds the class already listed and lands ST-180 (DEAD) even though `attempts=2 < [CFG-020]=5`. After a success and recrawl promotion ([R-052] resets `attempts=0`, clears `once_retried_classes` [R-232]), the class is eligible for one retry again.

## AC-095: once_retried_classes gate on directly fetched URLs

The [DOC-13 §3] retry procedure's "once_retried_classes" gate takes precedence over the budget check even for directly fetched URLs (no redirect chain). This ensures consistent behavior whether the RETRYABLE outcome arises from a direct fetch or from a redirect chain's final target.

- **First occurrence** of a "once" class (ERR-003 / ERR-013) on a directly fetched URL: The class is appended to the target's `once_retried_classes` [DOC-11 §1, R-232], and the normal budget check applies: if `attempts < [CFG-020]` the target lands in ST-150 with `next_attempt_mono` mirroring the source's backoff; if `attempts ≥ [CFG-020]` the target lands in ST-180 (DEAD) with `next_attempt_mono=NULL`.

- **Second occurrence** of the same "once" class (within the same attempt cycle, directly fetched): The class is already listed in the target's `once_retried_classes`, so the "once" gate takes precedence: the outcome is PERMANENT, the target lands in ST-180 regardless of `attempts` relative to `[CFG-020]`, and `urls.last_error_class` is set to that class [R-062], [R-232].

- **After success + recrawl promotion** ([R-052]): The `once_retried_classes` list is cleared when `attempts` resets to 0, and the target is re-admitted to ST-100. A subsequent RETRYABLE "once" class outcome on first re-dispatch lands ST-150 (class appended, budget check applies), while a second occurrence would land ST-180 since the class is once again listed.

**AC-095 compliance verification:** A RETRYABLE ERR-003 outcome on a directly fetched URL (no redirect chain, source-host dispatch) whose class is already listed in the target's `once_retried_classes` MUST land the target in ST-180 (PERMANENT), not ST-150, regardless of [CFG-020]. An implementation failing to apply the "once" gate on the direct-fetch path would violate [R-232] and produce inconsistent behavior versus the redirect-chain path [AC-093]. This is the directly-fetched-URL counterpart of [AC-093], which covers the same gate on redirect final-target upserts.

| Scenario | CFG-020 | `once_retried_classes` state | Outcome | State |
|---|---|---|---|---|
| First "once" class occurrence (direct fetch) | 5 | empty → appends class → fall through | RETRYABLE, append class | ST-150 with backoff |
| Second "once" class occurrence (same cycle, direct fetch) | 5 | class already listed | PERMANENT | ST-180 (DEAD) |
| First "once" class after success+recrawl (direct fetch) | 5 | [] (cleared by [R-052]) → appends class → fall through | RETRYABLE, append class | ST-150 with backoff |
| First "once" class occurrence with budget exhaustion (direct fetch) | 1 | empty → appends class → fall through (budget exhausted) | PERMANENT | ST-180 (DEAD) |

| Scenario | CFG-020 | `once_retried_classes` state | Outcome | State |
|---|---|---|---|---|
| First "once" class occurrence | 5 | empty → appends class → fall through | RETRYABLE, append class | ST-150 with backoff |
| Second "once" class occurrence (same cycle) | 5 | class already listed | PERMANENT | ST-180 (DEAD) |
| First "once" class after success+recrawl | 5 | [] (cleared by [R-052]) → appends class → fall through | RETRYABLE, append class | ST-150 with backoff |
| First "once" class occurrence with budget exhaustion (direct fetch) | 1 | empty → appends class → fall through (budget exhausted) | PERMANENT | ST-180 (DEAD) |

Both rows correctly specify that the `once_retried_classes` gate is evaluated first, before the budget check, aligning with [R-232] and [R-062].

## DOC-00 Per-Host Concurrency Definition

The [DOC-00] controlled-vocabulary entry for **Per-Host Concurrency** MUST define the metered quantity as in-flight HTTP tasks (units) held against one Host — not individual HTTP requests — exactly as its sibling **Global Concurrency** entry already does. The per-Host unit is the task's single unit [R-051], transferred sequentially across redirect hops [R-131] (the source Host's unit is released when its response arrives) and plus one unit per in-flight robots.txt exchange [DOC-08 §2.2] [AC-011], [AC-035], [R-212].

### Verification

The [DOC-00] **Per-Host Concurrency** entry has been verified to have the correct task/unit basis:

- **Fixed entry:** "Max simultaneous in-flight HTTP tasks (units) held against one Host — a dispatched fetch task's single per-Host unit [R-051], which a redirect-hop chain moves sequentially from the source Host to each following Host (the source Host's unit is released when its response arrives [R-131], so a multi-hop task holds at most one Host unit at any time), plus one unit per in-flight robots.txt exchange [DOC-08 §2.2]; it counts tasks/units, not individual HTTP requests [AC-011], [AC-035], [R-212]. MUST be ≥1."

**AC-137 compliance check:** The entry MUST NOT read "Max simultaneous in-flight HTTP requests to one Host (initial requests, redirect hops [R-131], robots.txt exchanges)". That wording meters [CFG-009] in individual HTTP requests, contradicting [R-051]'s "a task never holds two Host units", [R-131]'s release-before-acquire step 1, [R-212]'s unit accounting and [AC-011]/[AC-035] ("per-host inflight counts concurrent tasks, not individual HTTP requests"). An implementation following the former wording meters [CFG-009] in requests: with [CFG-009]=1 and a fetch task following a 3-hop redirect chain whose three `Location` targets are all on the same Host H, it would see 3 concurrent requests against H, violating [R-051], [R-131], [R-212], [FR-011(a)] and INV-3, and would abort or serialize the chain — even though it handles single-request fetches and robots exchanges correctly. The fixed entry names the same components (redirect hops, robots exchanges) whose units are the task's single per-Host unit, not one request each, and cites [AC-011], [AC-035] and [R-212] as authority for the task/unit basis. This is the same residual-summary defect [AC-089], [AC-104]–[AC-136] corrected in [R-051], [R-131], [R-212] and [AC-011]/[AC-035], left in the [DOC-00] controlled-vocabulary entry every document is required to use "exactly".

## DOC-12 §4 Recrawl Formula: UNCHANGED (304) Outcome Coverage

The [DOC-12 §4] freshness/recrawl formula's trigger MUST cover the UNCHANGED outcome of a `304` with a usable stored payload [R-121], including the UNCHANGED branch of the [R-144] cache-miss refetch — the outcome the formula's own 304-multiplier clause ("interval doubles per consecutive 304, capped at 4 × base_interval", count persisted as `urls.consecutive_unchanged` [DOC-11 §1]) is defined for — while a PERMANENT outcome (e.g. the [R-144] double-304 cache miss [ERR-014]) installs no recrawl due time [AC-139].

### Verification

The [DOC-12 §4] trigger has been verified to cover the UNCHANGED outcome:

- **Fixed clause:** "On a successful completion — outcome SUCCESS (2xx) or UNCHANGED (a `304` with a usable stored payload [R-121], including the UNCHANGED branch of the [R-144] cache-miss refetch) — a page's next recrawl time:"

**AC-139 compliance check:** (a) With [CFG-025]>0, an UNCHANGED `304` completion MUST install `due_at_mono = fetch_complete_mono + interval` with the 304 multiplier (doubling per consecutive UNCHANGED, capped at 4 × [CFG-025], count in `urls.consecutive_unchanged` [DOC-11 §1], deterministic jitter [NFR-006]) — the ST-140→ST-100 due-time promotion [DOC-12 §1] fires at that due time and the URL is refetched [FR-050], [AC-072], [AC-033]. (b) A PERMANENT outcome ([R-144] double-304 cache miss [ERR-014], [AC-059], [AC-101]) lands ST-180 with `urls.last_error_class='ERR-014'` and `urls.due_at_mono` NULL: the §4 "Otherwise" branch computes `due_at_mono` for successful completions only. An implementation following the former "On success" trigger literally skips the UNCHANGED completion of (a): no due time is installed, the due-time promotion has no trigger, the URL is never recrawled, and `urls.consecutive_unchanged` grows without ever driving the 304 multiplier — a deterministic schedule divergence [NFR-006], [AC-033] — even though it handles plain 2xx recrawl and the [R-144] PERMANENT case of (b) correctly.

## AC-094: is_seed Idempotency

An idempotent `is_seed` update on a pre-existing URL Record — config-seed re-ingestion on restart [NFR-012] or a runtime seed injection [FR-006] for an identity that already has a record — increments `urls_discovered_total{duplicate}` exactly once and never `urls_discovered_total{ingested}` [DOC-15 §1], [AC-032], [AC-058], [AC-090]. Creating a genuinely new URL Record (including a redirect final-target upsert that creates its target [R-062]) still increments `ingested`, and a re-ingestion that finds no pre-existing record is `ingested`, not `duplicate`. Because `ingested` and `duplicate` are disjoint buckets of an exact four-bucket partition [AC-052], [AC-091], an implementation following the former `ingested` clause that listed "(or an existing record's `is_seed` flag updated idempotently)" as an `ingested` event would either double-count the re-ingestion or mis-bucket it, breaking the partition and contradicting [FR-006] and [AC-090].

### Verification

- **AC-094 compliance check:** A re-ingestion of a seed whose identity already has a URL Record increments `urls_discovered_total{duplicate}` exactly once and does not increment `urls_discovered_total{ingested}`. A runtime seed injection for an identity that already has a record similarly increments only the `duplicate` bucket. Creating a genuinely new URL Record (including a redirect final-target upsert [R-062] that creates its target) increments `ingested`. A re-ingestion that finds no pre-existing record is `ingested`, not `duplicate`.

### Test Scenarios

| Scenario | Action | `urls_discovered_total{ingested}` | `urls_discovered_total{duplicate}` |
|---|---|---|---|
| Config seed re-ingestion on restart | Identity already has a record; `is_seed=true` updated idempotently | 0 | +1 |
| Runtime seed injection (existing record) | Identity already has a record; runtime injection | 0 | +1 |
| New URL discovery (new identity) | Truly new URL Record created | +1 | 0 |
| Redirect final-target upsert (new target) | Upsert creates new target record | +1 | 0 |

Both rows correctly specify that `ingested` and `duplicate` are disjoint buckets of an exact four-bucket partition [AC-052], [AC-091], and that `duplicate` is incremented only when an existing record's `is_seed` flag is updated idempotently [AC-094].

## AC-138: 429 and 5xx retryable rows increment hosts.consecutive_failures on either landing

The [DOC-09 §4] response-classification table's `429` and `5xx` retryable rows increment `hosts.consecutive_failures` [R-112] on *either* landing — a budget-exhausted `429`/`5xx` outcome that lands ST-180 still increments the host's `consecutive_failures`, because the increment keys on the outcome being RETRYABLE, not on the landing state [R-112], [AC-106], [AC-136]. (a) With [CFG-020]=2, two consecutive `429` responses on a Host: the first lands ST-150 with the host's `consecutive_failures` incremented [R-112]; the second — `attempts=2 ≥ [CFG-020]` — lands ST-180 with `urls.last_error_class='ERR-005'`, `urls.next_attempt_mono=NULL`, and `hosts.consecutive_failures` incremented again [R-112] (now 2, doubling the host-level dynamic backoff [DOC-08 §4]). (b) By contrast, a redirect final-target upsert [R-062] whose RETRYABLE outcome lands a *pre-existing target record* in ST-150 or ST-180 applies no host-counter effect to the target: all host-side effects of the chain (`consecutive_failures`, `pages_crawled`) attribute to the Host of the exchange that produced the outcome — the final hop's Host for a chain that fetched a response, or the source Host when no response arrived [R-112], [AC-116] — and the target's own host is left untouched. An implementation that ties the [R-112] increment to the ST-150 landing (skipping it on the ST-180 landing of (a)) diverges from the [R-112] invariant and leaves the budget-exhausted host's backoff understated; one that applies the source attempt's host-side effects to the upsert target (b) double-attributes counters that [R-112] reserves for the outcome-producing Host. This test pins the counter-increment contract across the retryable-status rows of the [DOC-09 §4] table and the [R-062] upsert path.

## AC-135: no-store carve-out in DOC-12 §4

The [DOC-12 §4] freshness/recrawl formula's "Otherwise" branch MUST exclude not only [CFG-025]=0 but also a `Cache-Control: no-store` success, which is one-shot for recrawl purposes and leaves `urls.due_at_mono` = NULL [R-221], [T-2], [AC-072]. With [CFG-025]>0, fetch an in-scope seed `https://host-a/page` returning `200 OK` with `Cache-Control: no-store`; the payload is fetched, stored [FR-043] and extracted normally [T-4], but (a) [T-2] leaves `urls.due_at_mono` NULL — it MUST NOT compute and install `fetch_complete_mono + interval` per the §4 formula — the ST-140→ST-100 due-time promotion [DOC-12 §1] never fires, and the record stays ST-140 (terminal for its fetch cycle [DOC-07 §2]) until a rediscovery refresh ([CFG-021]=true) re-admits it [FR-051], [R-052]; (b) by contrast, a plain 2xx success (or an UNCHANGED `304`) on the same host installs `due_at_mono = fetch_complete_mono + interval` with the deterministic [CFG-026] jitter and the [CFG-025] interval, and returns to ST-100 when due [FR-050], [AC-033], [AC-072]. An implementation following the former §4 "Otherwise" branch literally computes a due time for the no-store success, promotes it ST-140→ST-100 after the interval and refetches a page the server marked no-store — contradicting [R-221]'s "a T-2 completion that stores a no-store success sets `due_at_mono` = NULL", the [DOC-11 §1] schema comment "NULL for one-shot records ([CFG-025]=0, [R-221] no-store)", the [NFR-004] one-shot bound [AC-086] and [AC-072] — even though it handles [CFG-025]=0 and ordinary 2xx successes correctly. This test pins the no-store carve-out against the common blanket "On success" trigger anti-pattern.

## AC-139: DOC-12 §4 recrawl formula UNCHANGED 304 outcome coverage

The [DOC-12 §4] freshness/recrawl formula's trigger MUST cover the UNCHANGED outcome of a `304` with a usable stored payload [R-121], including the UNCHANGED branch of the [R-144] cache-miss refetch — the outcome the formula's own 304-multiplier clause ("interval doubles per consecutive 304, capped at 4 × base_interval", count persisted as `urls.consecutive_unchanged` [DOC-11 §1]) is defined for — while a PERMANENT outcome (e.g. the [R-144] double-304 cache miss [ERR-014]) installs no recrawl due time [AC-139].

### Verification

- **AC-139 compliance check:** (a) With [CFG-025]>0, an UNCHANGED `304` completion MUST install `due_at_mono = fetch_complete_mono + interval` with the 304 multiplier (doubling per consecutive UNCHANGED, capped at 4 × [CFG-025], count in `urls.consecutive_unchanged` [DOC-11 §1], deterministic jitter [NFR-006]) — the ST-140→ST-100 due-time promotion [DOC-12 §1] fires at that due time and the URL is refetched [FR-050], [AC-072], [AC-033]. A plain 2xx success (no 304) resets the consecutive_unchanged count to 0 and the interval to base_interval only, per the "any full (non-304) 2xx success resets the consecutive_unchanged count and the multiplier to base_interval (0/1)" rule. (b) A PERMANENT outcome ([R-144] double-304 cache miss [ERR-014], [AC-059], [AC-101]) lands ST-180 with `urls.last_error_class='ERR-014'` and `urls.due_at_mono` NULL: the §4 "Otherwise" branch computes `due_at_mono` for successful completions only. An implementation following the former "On success" trigger literally skips the UNCHANGED completion of (a): no due time is installed, the due-time promotion has no trigger, the URL is never recrawled, and `urls.consecutive_unchanged` grows without ever driving the 304 multiplier — a deterministic schedule divergence [NFR-006], [AC-033] — even though it handles plain 2xx recrawl and the [R-144] PERMANENT case of (b) correctly. The trigger now reads "On a successful completion — outcome SUCCESS (2xx) or UNCHANGED (a `304` with a usable stored payload [R-121], including the UNCHANGED branch of the [R-144] cache-miss refetch)", covering both successful outcomes and excluding PERMANENT ones.

### Test Scenarios

| Scenario | CFG-025 | `consecutive_unchanged` state | Outcome | State |
|---|---|---|---|---|
| First UNCHANGED 304 | 5 | 0 → 1 | RETRYABLE, interval doubled | ST-140→ST-100 when due |
| Second UNCHANGED 304 (same cycle) | 5 | 1 → 2 | interval ×2, capped at 4×base | ST-140→ST-100 when due |
| Third UNCHANGED 304 (same cycle) | 5 | 2 → 3 | interval stays at 4×base (capped) | ST-140→ST-100 when due |
| Fourth UNCHANGED 304 (same cycle) | 5 | 3 → 4 | interval stays at 4×base (capped) | ST-140→ST-100 when due |
| Fifth UNCHANGED 304 (same cycle) | 5 | 4 → 4 (capped) | interval stays at 4×base | ST-140→ST-100 when due |
| UNCHANGED 304 after cap reset via success+recrawl | 5 | [] (cleared by [R-052]) → 1 | RETRYABLE, interval starts at base, then doubles to 2×base | ST-140→ST-100 when due |
| First UNCHANGED 304 after success+recrawl | 5 | [] (cleared by [R-052]) → 1 | RETRYABLE, interval starts anew | ST-140→ST-100 when due |
| Plain 2xx success (no 304) | 5 | N/A (resets to 0) | interval based on base only | ST-140→ST-100 when due |
| no-store success with [CFG-025]=0 | 0 | N/A | `due_at_mono` = NULL, stays ST-140 | terminal until rediscovery |
| no-store success with [CFG-025]>0 | 5 | N/A | `due_at_mono` = NULL, stays ST-140 | terminal until rediscovery |

## AC-131: FR-025 crash-safety — counted attempts interrupted by crash write no fetch_event

The [FR-025] MUST NOT blanket-assert that "every attempt" is recorded as a `fetch_event`: a counted attempt interrupted by a crash writes no row, exactly as [R-060], [DOC-13 §5] and the classless crash-exhausted ST-180 landing [AC-121], [AC-089] require.

With [CFG-020]=2 and a seed `https://host-a/page` dispatched into ST-110 ([T-1] increments `attempts` to 1 [R-053]), a kill -9 before any response arrives leaves NO `fetch_events` row for that attempt; after restart the recovery pass [R-060] reclassifies the record to ST-150 with backoff (to ST-180 with `last_error_class=NULL` when the crash exhausted the budget [AC-121], [AC-089]) while preserving `attempts=1` [R-053], [AC-030]. The first attempt that actually completes — a normal `200` completion or a classified retryable/permanent failure — then writes exactly one `fetch_events` row whose `attempt` equals that attempt's number [T-2].

A send-time robots abort [R-054] into ST-190/`ROBOTS_DISALLOW` or back to ST-100 writes no `fetch_event` and rolls the [T-1] increment back [T-5], so it is not a counted attempt at all [R-053], [AC-016]. A redirect chain [R-131] and a same-attempt [R-144] 304 cache-miss refetch each produce exactly one `fetch_event` for the whole attempt — hops and the refetch are recorded on that row (`redirect_chain`, `final_url_identity`, `http_status`) [R-133], never as extra rows — so the one-row-per-completed-attempt invariant holds.

An implementation following the former FR-025 clause literally either fabricates a `fetch_event` and an error class for the crashed attempt at recovery — violating [R-060]'s "the crash wrote no fetch_event and no ERR-nnn class is fabricated" and breaking the documented NULL case [AC-121] — or writes a placeholder row with no status/timings, corrupting the `fetch_events` audit trail [DOC-11 §1], even though it records ordinary completions correctly. This is the same residual-summary defect [AC-104]–[AC-130] corrected elsewhere, left in [FR-025].

**AC-131 compliance check:** With [CFG-020]=2 and a URL dispatched into ST-110, a crash (kill -9) before any response arrives leaves `attempts` incremented but produces no `fetch_events` row, and startup recovery [R-060] must not fabricate a row or an error class; the first attempt that actually completes writes exactly one row. An implementation following the former FR-025 clause that invents a `fetch_event` for a crashed attempt corrupts the `fetch_events` audit trail and fails this test, contradicting [R-060], [AC-121] and [AC-089].

## AC-133: [DOC-05] NFR-007 — "every fetch writes a structured log line" qualified to classified outcomes

[DOC-05]'s NFR-007 MUST NOT blanket-assert that "every fetch writes a structured log line": like [FR-025] [AC-131] and the [DOC-09 §6] FetchResult contract [AC-132], the obligation covers only attempts that reach a classified outcome, not every attempt counted at dispatch [T-1], [R-053]. With [CFG-020]=2 and a seed `https://host-a/page` dispatched into ST-110, (a) a kill -9 before any response arrives produces no outcome, `error_class`, `http_status`, or `timings_ms`, so no fetch log line with the [DOC-15 §2] required fields is emitted; startup recovery [R-060], [DOC-13 §5] reclassifies the record to ST-150 with backoff (to ST-180 with `urls.last_error_class=NULL` when the crash exhausted the budget [AC-121], [AC-089]) while preserving `attempts=1`, and MUST NOT emit a synthesized fetch log line. The first attempt that actually completes — a `200`, or a classified retryable/permanent failure — then emits exactly one fetch log line carrying `url_identity`, `attempt`, `outcome`, `error_class`, `http_status`, and `timings_ms` [DOC-15 §2]. (b) A send-time robots abort [R-054] into ST-190/`ROBOTS_DISALLOW` or back to ST-100 sends no request and rolls the [T-1] increment back [T-5], so it is not a counted attempt [R-053], [AC-016], and emits no fetch log line. (c) A robots.txt exchange yields a gate verdict (ALLOW/DISALLOW/UNKNOWN), not a page fetch, and emits no fetch log line [DOC-08 §2.2]. (d) A redirect chain [R-131] and a same-attempt [R-144] 304 cache-miss refetch each emit exactly one fetch log line for the whole attempt — hops and the refetch reported on that one line via `outcome`, `http_status`, and the final URL [R-133], [FR-025] — never extra log lines. An implementation following the former NFR-007 clause literally must fabricate an `outcome`/`error_class`/`http_status`/`timings_ms` for a fetch that never reached a classification, violating [DOC-09 §6]'s "no synthesized outcome" rule and breaking the classless crash-exhausted ST-180 [AC-121] and the one-log-line-per-attempt invariant [AC-131], [AC-132], even though it emits correct lines for ordinary completions. This is the same residual-summary defect [AC-104]–[AC-132] corrected in [FR-025] and [DOC-09 §6], left in the [DOC-05] general-doc observability target that [DOC-15 §2] implements.

**AC-133 compliance check:** With [CFG-020]=2 and a URL dispatched into ST-110, a crash (kill -9) before any response arrives produces no fetch log line with required fields [DOC-15 §2], and startup recovery [R-060] must not synthesize one; the first attempt that actually completes emits exactly one line. An implementation following the former NFR-007 clause that fabricates a log line for a crashed attempt violates [DOC-09 §6]'s "no synthesized outcome" rule and breaks the classless crash-exhausted ST-180 [AC-121] and the one-log-line-per-attempt invariant [AC-131], [AC-132], even though it emits correct lines for ordinary completions.

## AC-130: ST-190 meaning — exclusion state, not "never crawled"

The [DOC-07 §1] `ST-190` meaning MUST NOT blanket-claim "Never crawled": ST-190 is an exclusion state, not a statement about fetch history, and the [R-103] robots-unknown sweep moves already-fetched ST-150 records into ST-190/`ROBOTS_UNKNOWN_TIMEOUT`. 

With [CFG-038]=true and [CFG-020]=2, a seed whose first fetch returns a retryable `503` lands ST-150 with `attempts=1`, `next_attempt_mono` set, and one `fetch_events` row; before its backoff elapses its Host's robots responses fail for ≥ [CFG-040], and the [R-103] sweep moves the record to ST-190 with `exclude_reason='ROBOTS_UNKNOWN_TIMEOUT'`, `next_attempt_mono=NULL`, `attempts=1` preserved, and the `fetch_events` row intact — a demonstrably crawled record in a state whose former gloss said "Never crawled". A stronger variant: let the seed first succeed to ST-140 (a `pages` row is stored), then recrawl it [FR-050] → ST-100 → retryable failure → ST-150 → sweep; the resulting ST-190 record still carries its stored `pages` row. The same ST-190 record remains non-permanent: a later redirect final-target completion upsert [R-062] overwrites it with the fetch-outcome state (ST-130/ST-150/ST-180) and clears `exclude_reason`, which is not the forbidden automated re-activation [DOC-13 §4].

**AC-130 compliance check:** With [CFG-038]=true and [CFG-020]=2, a seed whose first fetch returns a retryable `503` lands ST-150 with `attempts=1`, `next_attempt_mono` set, and one `fetch_events` row; before its backoff elapses its Host's robots responses fail for ≥ [CFG-040], and the [R-103] sweep moves the record to ST-190 with `exclude_reason='ROBOTS_UNKNOWN_TIMEOUT'`, `next_attempt_mono=NULL`, `attempts=1` preserved, and the `fetch_events` row intact — a demonstrably crawled record in a state whose former gloss said "Never crawled". The first attempt that actually completes — a `200`, or a classified retryable/permanent failure — then emits exactly one fetch log line carrying `url_identity`, `attempt`, `outcome`, `error_class`, `http_status`, and `timings_ms` [DOC-15 §2]. A send-time robots abort [R-054] into ST-190/`ROBOTS_DISALLOW` or back to ST-100 sends no request and rolls the [T-1] increment back [T-5], so it is not a counted attempt [R-053], [AC-016], and emits no fetch log line. A robots.txt exchange yields a gate verdict (ALLOW/DISALLOW/UNKNOWN), not a page fetch, and emits no fetch log line [DOC-08 §2.2]. A redirect chain [R-131] and a same-attempt [R-144] 304 cache-miss refetch each emit exactly one fetch log line for the whole attempt — hops and the refetch reported on that one line via `outcome`, `http_status`, and the final URL [R-133], [FR-025] — never extra log lines. An implementation following the former [DOC-07 §1] clause "Never crawled" literally would either (a) refuse to move an already-crawled ST-150 record into ST-190 via the [R-103] sweep, or (b) treat ST-190 as permanently excluded, blocking the [R-062] upsert overwrite — failing [R-103], [R-062], [FR-050] and [DOC-07 §2] even though it handles the former "Never crawled" gloss correctly for creation-time exclusions.

## AC-124: path-shape trap cap and global cap disjoint ST-190 counting

The [CFG-030] path-shape guard and [CFG-005] global cap have disjoint ST-190 counting semantics: ST-190/`TRAP_PATH_BUDGET` records are excluded from the [CFG-005] global cap count per [FR-005(1)(A)] but counted toward the [CFG-030] path-shape guard counter per [R-042]. With [CFG-030]=2 on one Host and [CFG-005]=3, after 2 distinct identities with shape `/page/N` are admitted as ST-100, the 3rd distinct candidate with that shape is recorded ST-190/`TRAP_PATH_BUDGET`; the global cap check does NOT trigger since ST-190 is excluded from the global cap count, leaving the non-EXCLUDED record count at 2. The in-memory shape counter reads 3 (2 ST-100 + 1 ST-190), and further candidates with that shape continue producing ST-190 records without bound while the admitted count stays at 2. This test pins the disjoint ST-190 counting semantics, verifying that (a) ST-190 records increase the shape admission counter but do not increment the global cap budget, and (b) the global cap [CFG-005] solely counts non-EXCLUDED states (any state except ST-190), maintaining its invariant that the system-wide total of non-EXCLUDED records never exceeds [CFG-005].

### Verification

- **AC-124 compliance check:** With [CFG-030]=2 on one Host and [CFG-005]=3, after 2 distinct identities with shape `/page/N` are admitted as ST-100, the 3rd distinct candidate with that shape is recorded ST-190/`TRAP_PATH_BUDGET`; the global cap check does NOT trigger since ST-190 is excluded from the global cap count, leaving the non-EXCLUDED record count at 2. The in-memory shape counter reads 3 (2 ST-100 + 1 ST-190), and further candidates with that shape continue producing ST-190 records without bound while the admitted count stays at 2. An implementation that counts ST-190 records toward the global cap would prematurely cap the domain, and one that excludes them from the shape counter would produce a different counter value after restart, breaking [R-042] and [AC-087].

### Test Scenarios

| Scenario | CFG-030 | CFG-005 | Shape | `urls_discovered_total{excluded}` | shape counter | Non-EXCLUDED count |
|---|---|---|---|---|---|---|
| 2 ST-100 + 1 ST-190 with shape `/page/N` | 2 | 3 | `/page/N` | 1 | 3 (2 + 1) | 2 |
| 4th candidate with shape `/page/N` after 2 ST-100 admitted | 2 | 3 | `/page/N` | 2 | 3 (2 + 1) | 2 |
| 5th candidate with shape `/page/N` after 2 ST-100 admitted | 2 | 3 | `/page/N` | 3 | 3 (2 + 1) | 2 |

Both rows correctly specify that ST-190 records increase the shape admission counter but do not increment the global cap budget [FR-005(1)(A)], and that the global cap [CFG-005] solely counts non-EXCLUDED states [AC-081].

---

## AC-134: `urls.last_seen_at` not read as "most recent rediscovery"

The [DOC-11 §1] `urls.last_seen_at` column MUST NOT be read per its former schema comment as the "most recent rediscovery [FR-051], [INV-5]": that holds only of an update caused by a rediscovery, but a redirect final-target completion upsert [R-062] onto a pre-existing record also updates `last_seen_at` even though it is explicitly **not** a rediscovery [INV-5], [FR-051], [R-052]. The column is a most-recent-sighting timestamp, not a claim that a rediscovery occurred.

- **AC-134 compliance check:** (a) Rediscovery of an existing record updates `last_seen_at` only (with the [CFG-021]=true / ST-140 re-admission effects governed by [FR-051], [R-052], and no state change to a DEAD/EXCLUDED record [DOC-13 §4], [AC-058]). (b) With an in-scope seed `https://host-a/page` whose response is `200` followed by `302 Location: https://host-b/target`, where `https://host-b/target` already has a record that was never rediscovered — e.g. ST-180 (`last_error_class='ERR-014'`, `next_attempt_mono=NULL`) from an earlier permanent failure, or ST-190/`CAP_REACHED` — the chain reaches the target and its gates are re-checked per hop [R-131]; the [R-062] upsert MUST update the target's `last_seen_at` to the chain-completion sighting time, while its other field effects (state → ST-130/ST-150/ST-180, `exclude_reason` cleared on leaving ST-190, `last_error_class` set/cleared per outcome, `next_attempt_mono` and `once_retried_classes` per [R-232]) are **exactly** those [R-062] and [T-2] name — never the rediscovery `attempts`/`priority` reset of [R-052], and the record's `attempts` is untouched [AC-026], [AC-083], [AC-120]. (c) The column is the retention basis when set (else `updated_at`) [DOC-11 §6], so failing to update it on a chain upsert leaves a freshly-sighted, gate-verified target on a stale retention clock [§6], [AC-130].

| Scenario | Action | `last_seen_at` updated? | Notes |
|---|---|---|---|
| Config seed re-ingestion on restart | `is_seed=true` updated idempotently on pre-existing record | Yes | Updates `last_seen_at` per [FR-051], [R-052] |
| Redirect final-target upsert onto ST-180 record | Chain completes with RETRYABLE/ PERMANENT outcome | Yes | Updates `last_seen_at` but not `attempts` or `priority` |
| Redirect final-target upsert onto ST-190/CAP_REACHED record | Chain completes with outcome | Yes | Updates `last_seen_at`, clears `exclude_reason` |
| Redirect final-target upsert onto record never rediscovered | Chain completes with RETRYABLE/ PERMANENT outcome on target with pre-existing record never admitted via [R-052] | Yes | Updates `last_seen_at` but NOT `attempts`/`priority`; preserves stored `pages` row if any; never applies rediscovery `attempts`/`priority` reset of [R-052]; `last_error_class` set/cleared per [R-062]/[T-2] — exactly per [R-062] and [T-2] naming [AC-026], [AC-083], [AC-120] |
| Plain rediscovery ([R-052]) | ST-140→ST-100 promotion | Yes | Updates `last_seen_at`, resets `attempts=0`, clears `once_retried_classes` |

| ST-150→ST-180 invariant | [CFG-020] | ST-150 records always hold attempts < CFG-020; no ST-150 record holds attempts ≥ CFG-020; the ST-150→ST-180 transition (condition: attempts = CFG-020) is defensive and unreachable in practice, preserved by the [R-062] upsert guard that routes budget-exhausted records directly to ST-180; the [DOC-12 §1] invariant is maintained across all transition paths including crash recovery [R-060], [DOC-13 §5] and redirect final-target upserts [R-062]. An implementation that fails to uphold this invariant would allow ST-150 records to be promoted to ST-100 beyond the budget, violating the ST-150→ST-100 promotion condition [DOC-12 §1] and stranding records in an inconsistent state. An implementation following a former clause that omitted the [R-062] upsert guard or that misapplied the ST-150→ST-180 transition would violate the [DOC-12 §1] invariant and allow ST-150 records with attempts ≥ CFG-020 to persist, contradicting the field-hygiene rule that a backoff timer must not survive outside ST-150 [DOC-12 §1], and failing the invariant checked by [AC-106], [AC-136] and the budget-conditioning compliance checks across all retryable-status rows of the DOC-09 §4 table. This is the same residual-summary defect [AC-102], [AC-106], [AC-136], [AC-138] corrected in the [R-062] upsert guard and the DOC-12 §1 invariant, left in earlier drafts of the state machine where the ST-150→ST-180 transition description did not explicitly reference the [DOC-12 §1] invariant [INV-3]. |

An implementation following the former schema comment "most recent rediscovery [FR-051], [INV-5]" literally would skip the `last_seen_at` update for non-rediscovery upserts (b) and (c), contradicting [R-062]'s explicit "field effects are: `last_seen_at` updated" [DOC-07 §4] and [INV-5]'s "is not a rediscovery: it updates `last_seen_at`", and failing [AC-026], [AC-083] and [AC-120] even though it updates the column correctly on ordinary rediscovery (a). This is the same residual-summary defect [AC-089], [AC-104]–[AC-133] corrected in the sibling `urls.last_error_class` [AC-089], `hosts.pages_crawled` [AC-116] and `urls.registrable_domain` [AC-119] schema comments of the very same [DOC-11 §1] table: the "not a rediscovery but updates `last_seen_at`" note was twice added to [INV-5] [DOC-03] and to [R-062] [DOC-07 §4] (changelog entries 1.32.0 and 1.33.0), but this column's authoritative definition was left with its blanket "most recent rediscovery" wording.

## AC-109: 200–299 row split in DOC-09 §4

The [DOC-09 §4] response-classification table's `200`–`299` row MUST NOT blanket-classify every `200`–`299` as `success` with the payload stored: it MUST split the range into the disjoint outcomes its own normative rules mandate — SUCCESS with the payload stored [FR-043] to ST-130 when the type is HTML (`text/html`, `application/xhtml+xml` [DEC-006]) or a non-HTML type in the effective allowed list [R-143], but PERMANENT/`ERR-008` with the payload discarded [FR-041] to ST-180 when a non-HTML type is outside the effective allowed list [R-143], [DOC-13 §1], [AC-029]. (a) A `200` serving `text/html` MUST produce OUTCOME=SUCCESS, a stored blob, state ST-130, and `fetch_events.http_status=200`; with [CFG-028]=true a `200` serving an allowed non-HTML type (e.g. `application/pdf`) MUST likewise store the payload and land ST-130 with no parse artifacts [DEC-006]. (b) With [CFG-028]=false the effective allowed list is empty [R-143], so a `200` serving `application/pdf` MUST produce OUTCOME=PERMANENT, `error_class='ERR-008'`, `urls.last_error_class='ERR-008'`, `urls.next_attempt_mono=NULL`, state ST-180, and `fetch_events.http_status=200`, with no blob persisted and no `pages` row [FR-041], [AC-029]. An implementation following the former `200–299 | success | store payload → ST-130` row literally classifies (b) as SUCCESS, stores a payload the configuration says MUST be discarded, and lands the record in ST-130 — reusing the ST-130 success edge [DOC-07 §2] whose own condition is "2xx with payload stored," inflating the Content Store and `pages` accounting, and failing [FR-041], [R-143] and [AC-029] even though it handles (a) correctly. This is the same residual-summary defect [AC-104], [AC-106], [AC-107], [AC-108] corrected in the `304`, `429` and `5xx` rows of the same table, left in its `200`–`299` row.

- **AC-109 compliance check:** A `200` serving `text/html` MUST produce OUTCOME=SUCCESS, a stored blob, state ST-130, and `fetch_events.http_status=200`; with [CFG-028]=true a `200` serving an allowed non-HTML type (e.g. `application/pdf`) MUST likewise store the payload and land ST-130 with no parse artifacts [DEC-006]. With [CFG-028]=false the effective allowed list is empty [R-143], so a `200` serving `application/pdf` MUST produce OUTCOME=PERMANENT, `error_class='ERR-008'`, `urls.last_error_class='ERR-008'`, `urls.next_attempt_mono=NULL`, state ST-180, and `fetch_events.http_status=200`, with no blob persisted and no `pages` row [FR-041], [AC-029]. An implementation following the former `200–299 | success | store payload → ST-130` row literally classifies (b) as SUCCESS, stores a payload the configuration says MUST be discarded, and lands the record in ST-130 — reusing the ST-130 success edge [DOC-07 §2] whose own condition is "2xx with payload stored," inflating the Content Store and `pages` accounting, and failing [FR-041], [R-143] and [AC-029] even though it handles (a) correctly. This violates [AC-029], [FR-041] and [R-143] even though it handles the ordinary decodable-2xx case of (a) correctly.

| Scenario | Action | OUTCOME | State | `fetch_events.http_status` | `urls.last_error_class` |
|---|---|---|---|---|---|
| `200` serving `text/html` | Successful fetch with HTML body | SUCCESS | ST-130 | 200 | NULL |
| `200` serving `application/pdf` with [CFG-028]=true | Allowed non-HTML type, payload stored | SUCCESS | ST-130 | 200 | NULL |
| `200` serving `application/pdf` with [CFG-028]=false | Non-HTML type outside allowed list | PERMANENT | ST-180 | 200 | ERR-008 |
| `200` serving `application/zip` with [CFG-028]=true | Non-HTML type outside fixed set [R-143] | PERMANENT | ST-180 | 200 | ERR-008 |

## AC-110: 2xx body never yields UNKNOWN qualification

The [DOC-08 §2.3] status-interpretation table's `2xx` bullet MUST NOT blanket-assert that "a 2xx body never yields UNKNOWN": that claim holds only of a 2xx body that actually decodes. A 2xx body that fails to decode (e.g. a `Content-Encoding` the crawler cannot decode) is a body-decode failure and MUST produce the UNKNOWN verdict exactly like a `5xx`/network-error — the Host's `robots_state` becomes DEFERRED [R-106], `robots_deferred_until_mono = now + backoff` (backoff [CFG-044] doubling ×2 per consecutive failure, capped at [CFG-040], streak persisted as `hosts.robots_defer_failures`; `robots_deferred_since_mono` set on the first deferral of the streak [R-103]), no rule set is cached and `robots_state` stays DEFERRED, and no page fetch to that Host occurs while deferred [DEC-007], [AC-013]. (a) A `200` robots.txt body that decodes — even to malformed-but-decodable lines — yields a rule set (possibly empty ⇒ ALLOW everything [R-100], [NFR-014]) and an authoritative `robots_state`=OK verdict, never UNKNOWN. (b) A `200` robots.txt response whose `Content-Encoding` decode fails MUST produce UNKNOWN and defer the Host; a page fetch dispatched during the deferral MUST NOT occur, and once a subsequent robots fetch obtains a decodable authoritative verdict the deferral columns clear and the streak resets [AC-019]. An implementation following the former blanket clause "a 2xx body never yields UNKNOWN — an empty rule set ⇒ ALLOW everything" literally parses the undecodable bytes as an empty rule set, returns ALLOW and opens the Host to page fetches — defeating the fail-closed robots policy [DEC-007] and contradicting the same table's `5xx`/network-error/body-decode-failure bullet, [R-106]'s "a parsed 2xx response ⇒ OK" (a decode-failed body is never parsed), and the normative decision recorded in the changelog that UNKNOWN is reserved for 5xx, transport failures and body-decode failures — even though it handles the ordinary decodable-2xx case of (a) correctly. This is the same residual-summary defect [AC-104]–[AC-109] corrected elsewhere, left in the `2xx` bullet of the [DOC-08 §2.3] status-interpretation table.

- **AC-110 compliance check:** A `200` robots.txt body that decodes — even to malformed-but-decodable lines — yields a rule set (possibly empty ⇒ ALLOW everything [R-100], [NFR-014]) and an authoritative `robots_state`=OK verdict, never UNKNOWN. A `200` robots.txt response whose `Content-Encoding` decode fails MUST produce UNKNOWN and defer the Host; a page fetch dispatched during the deferral MUST NOT occur, and once a subsequent robots fetch obtains a decodable authoritative verdict the deferral columns clear and the streak resets [AC-019]. An implementation following the former blanket clause "a 2xx body never yields UNKNOWN — an empty rule set ⇒ ALLOW everything" literally parses the undecodable bytes as an empty rule set, returns ALLOW and opens the Host to page fetches — defeating the fail-closed robots policy [DEC-007] and contradicting the same table's `5xx`/network-error/body-decode-failure bullet, [R-106]'s "a parsed 2xx response ⇒ OK" (a decode-failed body is never parsed), and the normative decision recorded in the changelog that UNKNOWN is reserved for 5xx, transport failures and body-decode failures — even though it handles the ordinary decodable-2xx case of (a) correctly. This violates [AC-013], [R-106] and [DEC-007] even though it handles the ordinary decodable-2xx case of (a) correctly.

| Scenario | OUTCOME | `robots_state` | `robots_deferred_since_mono` | `hosts.robots_defer_failures` |
|---|---|---|---|---|
| `200` robots.txt body decodes (even with malformed lines) | ALLOW (or empty rule set ⇒ ALLOW everything) | OK | N/A | 0 |
| `200` robots.txt body `Content-Encoding` decode fails | UNKNOWN | DEFERRED | set (backoff ×2 per consecutive failure, capped at [CFG-040]) | incremented |
| Subsequent robots fetch obtains decodable verdict | deferral columns clear, streak resets | OK | cleared | reset to 0 |

An implementation following the former blanket clause "a 2xx body never yields UNKNOWN — an empty rule set ⇒ ALLOW everything" literally parses the undecodable bytes as an empty rule set, returns ALLOW and opens the Host to page fetches — defeating the fail-closed robots policy [DEC-007] and contradicting the same table's `5xx`/network-error/body-decode-failure bullet, [R-106]'s "a parsed 2xx response ⇒ OK" (a decode-failed body is never parsed), and the normative decision recorded in the changelog that UNKNOWN is reserved for 5xx, transport failures and body-decode failures — even though it handles the ordinary decodable-2xx case of (a) correctly. This violates [AC-013], [R-106] and [DEC-007] even though it handles the ordinary decodable-2xx case of (a) correctly.

## AC-140: ST-150→ST-100 transition clears next_attempt_mono field hygiene

The [DOC-07 §2] ST-150→ST-100 transition (backoff elapsed, `attempts < [CFG-020]`) MUST clear `urls.next_attempt_mono` to NULL, preserving the [AC-085] field-hygiene invariant that `next_attempt_mono` is non-NULL only in ST-150. The transition sets `due_at_mono := next_attempt_mono` before clearing, so the scheduler retains the correct due time for the re-dispatched record.

### Verification

- **ST-150→ST-100 clearing test:** A URL record in ST-150 with `next_attempt_mono` set to a future time elapses its backoff and transitions to ST-100. After the transition, `due_at_mono` is set to the prior `next_attempt_mono` value and `next_attempt_mono` is NULL. The record is immediately dispatchable via the scheduler [R-050]. An implementation that omits `next_attempt_mono := NULL` on the ST-150→ST-100 transition would leave a stale backoff timer active in ST-100, violating the "non-NULL `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085] and potentially preventing the record from being re-dispatched or incorrectly re-queuing it with a spurious backoff.

- **ST-150→ST-100 with once_retried_classes preservation:** The `once_retried_classes` field is preserved across the ST-150→ST-100 transition [R-053], [DOC-07 §2], consistent with the "yes (once)" gate of [R-232] and [DOC-13 §3] applying on the first retry after the backoff elapses. The `next_attempt_mono` clearing is independent of `once_retried_classes` preservation.

| Scenario | `next_attempt_mono` before transition | `due_at_mono` after transition | `next_attempt_mono` after transition | `once_retried_classes` preserved |
|---|---|---|---|---|
| ST-150→ST-100 backoff elapsed | set (future) | set to prior value | NULL | Yes |
| ST-150→ST-100 with `once_retried_classes` preserved across cycles | set (future) | set to prior value | NULL | Yes |
**AC-140 compliance check:** The ST-150→ST-100 transition (backoff elapsed, `attempts < [CFG-020]`) MUST clear `urls.next_attempt_mono` to NULL after setting `due_at_mono := next_attempt_mono`. An implementation omitting this clear would leave `next_attempt_mono` non-NULL in ST-100, violating [AC-085] and the [DOC-12 §1] field-hygiene invariant that a backoff timer must not survive outside ST-150 [R-062], even though it correctly sets `due_at_mono` for scheduler dispatch.

Both rows correctly specify that `next_attempt_mono` is cleared on the ST-150→ST-100 transition, aligning with the [AC-085] field-hygiene invariant and the [DOC-12 §1] invariant that `next_attempt_mono` is non-NULL only in ST-150.

## AC-097: IPv6 canonicalization — suppress leading zeros

The [DOC-06 §2] step-3 IPv6 canonicalization suppresses leading zeros within each 16-bit field (RFC 5952 §4.1), not merely hex-letter case and zero-run compression [R-003]. With an in-scope IP-literal seed (served by the local fixture under [CFG-042]=true [R-405]), the fully expanded literal `http://[2001:0DB8:0011:0022:0033:0044:0055:0066]/x` and its canonical form `http://[2001:db8:11:22:33:44:55:66]/x` MUST normalize to one URL Identity — each field's leading `0` is dropped (`0DB8` ⇒ `db8`, `0011` ⇒ `11`) — yielding one URL Record (dedup [R-011], [DEC-004]), one `host_key`, one Registrable Domain (the canonical literal string [DOC-00]), hence one scope verdict [R-030] and one [CFG-006] per-domain accounting key. This example has no run of two or more zero fields, so `::` compression is not involved: a literal implementation of step 3 that lowercases hex digits and compresses zero runs but does not suppress leading zeros produces `[2001:0db8:0011:0022:0033:0044:0055:0066]` for the first form, which differs from the canonical `[2001:db8:11:22:33:44:55:66]` and therefore splits identity and dedup, violating [R-003]/[R-011] and failing [AC-001]'s normalization-vector check even though it passes [AC-096]'s compression case.

### Verification

**AC-097 compliance check:** With an in-scope IP-literal seed, the fully expanded literal `http://[2001:0DB8:0011:0022:0033:0044:0055:0066]/x` and its canonical form `http://[2001:db8:11:22:33:44:55:66]/x` MUST normalize to one URL Identity — each field's leading `0` is dropped (`0DB8` ⇒ `db8`, `0011` ⇒ `11`) — yielding one URL Record, one `host_key`, one Registrable Domain, hence one scope verdict and one [CFG-006] per-domain accounting key. A literal implementation of step 3 that lowercases hex digits and compresses zero runs but does not suppress leading zeros produces `[2001:0db8:0011:0022:0033:0044:0055:0066]` for the first form, which differs from the canonical `[2001:db8:11:22:33:44:55:66]` and therefore splits identity and dedup, violating [R-003]/[R-011] and failing [AC-001]'s normalization-vector check even though it passes [AC-096]'s compression case.

| Scenario | Input URL | Canonical Form | Same Identity? |
|---|---|---|---|
| Fully expanded IPv6 with leading zeros, no compression | `http://[2001:0DB8:0011:0022:0033:0044:0055:0066]/x` | `http://[2001:db8:11:22:33:44:55:66]/x` | Yes |
| Compression not involved, leading zeros dropped | `http://[2001:0DB8:0011:0022:0033:0044:0055:0066]/x` | `http://[2001:db8:11:22:33:44:55:66]/x` | Yes |

**AC-097 edge case: mixed hex-case and leading zeros**

With an in-scope IP-literal seed, `http://[2001:0DB8:0000:0000:0000:0000:0000:0001]/x` normalizes to `http://[2001:db8::1]/x` per RFC 5952 — the `0DB8` field drops its leading zero, and the four consecutive zero fields compress to `::`. A literal implementation that only lowercases hex but does not suppress leading zeros would yield `[2001:0db8:0000:0000:0000:0000:0000:0001]`, splitting the identity and failing [AC-001].

| Scenario | Input URL | Canonical Form | Same Identity? |
|---|---|---|---|
| Mixed hex-case with compression | `http://[2001:0DB8:0000:0000:0000:0000:0000:0001]/x` | `http://[2001:db8::1]/x` | Yes |

## AC-096: URL normalization — 50-case vector set

The [DOC-06 §2] URL normalization function normalizes each seed URL through a 50-case vector set, ensuring the output identity exactly matches the expected canonical form. The function is pure: repeated calls with the same input always produce the same output. The vector set covers percent-encoding preservation and unreserved decoding, uppercase hex letter normalization, default port stripping, dot-segment removal, fragment canonicalization, IDN (Internationalized Domain Name) handling, uppercase host normalization, and empty path handling. (a) Percent-encoding: `https://example.com/%2F/path` normalizes to `https://example.com///path` (`%2F` decodes to `/` and step 9 keeps it adjacent to the literal slashes) while `https://example.com/%2f/path` normalizes to `https://example.com///path` (lowercase hex, same decoded slash). (b) Uppercase hex: `https://example.com/%AB/CD/` normalizes to `https://example.com/%ab/CD/` (lowercase only, mid-field hex letters lowercased). (c) Default port: `https://example.com:443/` normalizes to `https://example.com/` and `http://example.com:80/` normalizes to `http://example.com/`; `https://example.com:80/` retains `:80` because 80 is not the default port for `https` [R-401]. (d) Dot-segments: `https://example.com/./path` normalizes to `https://example.com/path` (RFC 3986). (e) Fragment canonicalization: `https://example.com/page#section` normalizes to
  `https://example.com/page` (fragment removed, as fragments never participate
  in URL Identity). (f) IDN: `https://münchen.de/` normalizes to `https://xn--mnchen-3ya.de/` (ACE prefix). (g) Uppercase host: `https://EXAMPLE.COM/` normalizes to `https://example.com/`. (h) Empty path: `https://example.com` normalizes to `https://example.com/`. An implementation that omits any of these normalization steps produces URL Identities that diverge from the canonical form, violating [R-003] and failing [AC-001]'s normalization-vector check even though it handles the ordinary case correctly.

### Verification

**AC-096 compliance check:** The [DOC-06 §2] URL normalization function MUST normalize each seed URL through the 50-case vector set, producing the expected canonical identity. The function MUST be pure (repeat calls identical). Each vector case must produce the exact expected output: (a) Percent-encoding preservation/lowercase hex; (b) Uppercase hex normalization; (c) Default port stripping; (d) Dot-segment removal; (e) Fragment canonicalization; (f) IDN ACE prefix conversion; (g) Uppercase host lowercasing; (h) Empty path normalization. An implementation missing any of these normalizations produces incorrect URL Identities, violating [R-003] and failing [AC-001].

| Scenario | Input URL | Expected Canonical Form | Normalized? |
|---|---|---|---|
| Percent-encoding lowercase hex | `https://example.com/%2F/path` | `https://example.com///path` | Yes |
| Percent-encoding mixed case hex | `https://example.com/%2f/path` | `https://example.com///path` | Yes |
| Uppercase hex letters | `https://example.com/%AB/CD/` | `https://example.com/%ab/CD/` | Yes |
| Default port stripping (https) | `https://example.com:443/` | `https://example.com/` | Yes |
| Default port stripping (http) | `http://example.com:80/` | `http://example.com/` | Yes |
| Non-default port retained | `https://example.com:80/` | `https://example.com:80/` | Yes — 80 is not the https default; rejected [R-401] |
| Dot-segment removal | `https://example.com/./path` | `https://example.com/path` | Yes |
| Fragment preservation | `https://example.com/page#section` | `https://example.com/page` | Yes |
| Fragment removal with combined normalization | `https://example.com/page#section` with `%2F` in path | `https://example.com/page` | Yes | Verifies fragment removal persists when other normalization steps (percent-encoding, port stripping, dot-segments) are applied |
| IDN ACE prefix | `https://münchen.de/` | `https://xn--mnchen-3ya.de/` | Yes |
| Uppercase host lowercasing | `https://EXAMPLE.COM/` | `https://example.com/` | Yes |
| Empty path normalization | `https://example.com` | `https://example.com/` | Yes |

**AC-096 edge case: combined normalization**

Input URL with multiple normalization steps: `https://EXAMPLE.COM:443/%2F/./path#FRAGMENT` MUST normalize to `https://example.com///path` — uppercase host lowercased, default port 443 stripped, percent-encoding lowercase hex, decoded `%2F` slash preserved next to the literal slashes per step 9, dot-segment removed. Fragment is removed per step 5 of the normative algorithm, as fragments never participate in URL Identity. An implementation that normalizes each step correctly but in the wrong order, or that skips a step, produces a non-canonical identity that fails [AC-001].

| Scenario | Input URL | Expected Canonical Form | Normalized? |
|---|---|---|---|
| Combined normalization steps | `https://EXAMPLE.COM:443/%2F/./path#FRAGMENT` | `https://example.com///path` | Yes |
| Fragment removal in combined normalization | `https://example.com/path#section` | `https://example.com/path` | Yes | Fragment removed even with other normalization steps applied |

Both rows correctly specify that [DOC-06 §2] URL normalization covers the 50-case vector set, producing correct URL identity and dedup, consistent with [R-003]/[AC-001].

## AC-001/AC-096: percent-encoding hex digits normalize to lowercase, not uppercase

The [DOC-06 §2] normative algorithm step 1(a) MUST lowercase the two hex digits of every `%XX` — it MUST NOT uppercase them. The algorithm's case convention MUST agree with the normative 50-case vector set [DOC-06 §2‑50], which specifies lowercase hex output (`%AB` → `%ab`), and with the [AC-096] verification table, whose "Uppercase hex letters" row expects `https://example.com/%AB/CD/` → `https://example.com/%ab/CD/`. A percent-encoded reserved octet that is **not** decoded (e.g. `%3F`, `%26`) also carries lowercase hex in the resulting identity, since step 1(a) applies to every surviving `%XX` triplet.

This pins the case convention that step 1(a) and the vector set must share. A literal implementation of the former step 1(a) clause "uppercase the two hex digits of every `%XX`" would produce `https://example.com/%AB/CD/` for the vector-set case (b), diverging from the expected `https://example.com/%ab/CD/`. Because normalization is a pure function [R-010] that feeds URL Identity [DEC-004], this divergence splits a single resource into two identities (`%AB` vs. `%ab`): one seed/discovery form deduped under one identity and the same raw URL with opposite hex case deduped under another, violating [R-011] and failing [AC-001]'s normalization-vector check even though every other normalization step is correct.

### Verification

| Scenario | Input URL | Expected Canonical Form | Normalized? |
|---|---|---|---|
| Uppercase hex reserved octet, no decode | `https://example.com/%AB/CD/` | `https://example.com/%ab/CD/` | Yes |
| Mixed-case hex that decodes (`%2f`) | `https://example.com/%2f/path` | `https://example.com///path` | Yes |
| Uppercase hex that decodes (`%2F`) | `https://example.com/%2F/path` | `https://example.com///path` | Yes |
| Uppercase hex reserved octet left encoded (`%3F`) | `https://example.com/a%3Fb` | `https://example.com/a%3fb` | Yes — `%3F` is a reserved octet, left encoded per step 1(c), its hex digits lowercased to `%3f` by step 1(a) |
| Pure-function repeat | `https://example.com/%AB/CD/` (called twice) | `https://example.com/%ab/CD/` both times | Yes |

**AC-001 compliance check:** [AC-001]'s 50-case normalization vector set lists "uppercase hex" as a case category — meaning uppercase-hex **input** must be normalized to the canonical lowercase form. With the former step 1(a) "uppercase" convention, the vector-set case (b) output would retain `%AB`, contradicting the expected `%ab` and breaking [AC-001]'s exact-match assertion.

**AC-096 compliance check:** The [AC-096] "Uppercase hex letters" row and the vector-set case (b) both require `https://example.com/%AB/CD/` → `https://example.com/%ab/CD/` (lowercase only). The [DOC-06 §2] step 1(a) normative algorithm is the sole authority that governs how every surviving `%XX` triplet is cased; it MUST lowercase, matching the vector set. An implementation following the former "uppercase" clause would produce non-canonical identities for any URL containing a percent-encoded reserved octet that survives normalization, failing [AC-096].

Both specifications — the step 1(a) algorithm text and the vector-set/AC-096 case expectations — now agree that percent-encoding hex digits normalize to lowercase, consistent with [R-010], [R-011] and [AC-001].

## AC-141: FR-050 "eligible for recrawl after `recrawl_interval_s`" MUST carve out [CFG-025]=0

The [DOC-04] FR-050 MUST NOT blanket-assert that "pages successfully fetched become eligible for recrawl after `recrawl_interval_s × (1 ± jitter)` [CFG-025], [CFG-026]" with carve-outs limited to freshness headers: the zero-interval case [CFG-025]=0 means **never recrawl** — no recrawl due time is installed (`urls.due_at_mono`=NULL) and the record is one-shot for its fetch cycle [CFG-025], [DOC-12 §4], [NFR-004], [AC-086], [DOC-11 §1]. That carve-out is not a freshness-header behavior, so FR-050's "unless the response's freshness headers dictate otherwise per [DOC-12 §4] (`Cache-Control: no-store` suppresses the recrawl due time entirely [R-221]; the 304-unchanged multiplier lengthens the interval, delaying the next recrawl [DOC-12 §4])" parenthetical did not cover it, even though [DOC-12 §4] itself opens with "If [CFG-025]=0 the URL is never scheduled for recrawl (one-shot fetch)".

- (a) With [CFG-025]>0, a plain `200 OK` success (or an UNCHANGED `304` [R-121]) installs `due_at_mono = fetch_complete_mono + interval` with the deterministic [CFG-026] jitter and the 304 multiplier, and the ST-140→ST-100 due-time promotion [DOC-12 §1] refetches the URL when due [FR-050], [AC-033], [AC-072]. Freshness-header carve-outs still apply: `Cache-Control: no-store` suppresses the due time entirely [R-221], [AC-135], and each consecutive UNCHANGED `304` lengthens the interval up to 4 × base [DOC-12 §4].
- (b) With [CFG-025]=0, a `200 OK` on an ordinary cacheable page is fetched, stored [FR-043] and extracted [T-4] normally, but [T-2] installs **no** recrawl due time: `urls.due_at_mono`=NULL, the ST-140→ST-100 due-time promotion never fires, and the record stays ST-140 (terminal for its fetch cycle [DOC-07 §2]) until a rediscovery refresh ([CFG-021]=true) re-admits it [FR-051], [R-052], [AC-086], [AC-072]. The [DOC-11 §1] `due_at_mono` schema comment ("NULL for one-shot records ([CFG-025]=0, [R-221] no-store)") and [NFR-004]'s "no recrawl due time is installed, so a URL is fetched at most once per fetch cycle" already pin this case.

An implementation following the former FR-050 clause literally computes `interval = 0 × (1 ± jitter) = 0` for [CFG-025]=0, installs `due_at_mono = fetch_complete_mono` immediately, the ST-140→ST-100 due-time promotion fires on the next scheduler iteration, and the URL is refetched forever — violating [CFG-025]'s "0 = never recrawl", [DOC-12 §4]'s "If [CFG-025]=0 the URL is never scheduled for recrawl (one-shot fetch)", [NFR-004]'s "no recrawl due time is installed", the [DOC-11 §1] `due_at_mono` schema comment, and [AC-086] — even though it handles both freshness-header carve-outs (no-store, 304 multiplier) correctly. This is the same residual-summary defect [AC-089], [AC-104]–[AC-140] corrected elsewhere: the detailed rules and schema comment carry the [CFG-025]=0 carve-out while the FR-050 summary enumerates only freshness-header exceptions.

### Verification

| Scenario | CFG-025 | Response | `urls.due_at_mono` after [T-2] | ST-140→ST-100 promotion |
|---|---|---|---|---|
| Plain 2xx success | 604800 (>0) | `200 OK`, cacheable | `fetch_complete_mono + interval` (jittered [CFG-026]) | refetch when due [FR-050] |
| UNCHANGED 304 | 604800 (>0) | `304` with usable stored payload [R-121] | `fetch_complete_mono + interval` (304 multiplier ≤4×) | refetch when due [AC-139] |
| no-store success | 604800 (>0) | `200 OK` + `Cache-Control: no-store` | NULL [R-221] | suppressed [AC-135] |
| Zero-interval success | 0 | `200 OK`, cacheable | NULL | suppressed — terminal ST-140 [AC-086] |
| Zero-interval + rediscovery refresh | 0 | `200 OK`, then rediscovered ([CFG-021]=true) | NULL (no auto recrawl; refresh sets `due_at_mono := now` [R-052]) | refresh only, not auto-recrawl [AC-086] |

**AC-141 compliance check:** With [CFG-025]=0, a successful completion MUST leave `urls.due_at_mono`=NULL and the record MUST stay in ST-140 (terminal) with no ST-140→ST-100 due-time promotion and no automatic recrawl, regardless of whether freshness headers are present. An implementation that evaluates FR-050's `recrawl_interval_s × (1 ± jitter)` formula at [CFG-025]=0 installs an immediate due time and refetches the URL forever, failing [CFG-025], [DOC-12 §4], [NFR-004], [AC-086] and the [DOC-11 §1] schema comment even though it handles the no-store and 304 carve-outs correctly.

**AC-086 compliance check:** [AC-086]'s one-shot bound is per fetch cycle: a second fetch of the same identity is permitted only via a rediscovery refresh ([CFG-021]=true, [FR-051], [R-052]) or an operator DEAD reset — never via an automatic recrawl due time. With [CFG-025]=0, FR-050 MUST NOT be read to install such a due time; the refresh edge sets `due_at_mono := now` explicitly [R-052], which is distinct from a formula-installed recrawl time and remains live for one-shot records [AC-086].

**AC-135 compliance check:** The no-store carve-out [R-221] and the [CFG-025]=0 carve-out are independent and both MUST be excluded by FR-050: no-store suppresses the due time even when [CFG-025]>0 [AC-135], while [CFG-025]=0 suppresses it for every success. FR-050 MUST name both, not just the freshness-header one.

FR-050 now agrees with its authoritative siblings — [CFG-025] ("0 = never recrawl"), [DOC-12 §4] ("If [CFG-025]=0 the URL is never scheduled for recrawl"), [NFR-004], [AC-086], and the [DOC-11 §1] `due_at_mono` schema comment — that a zero recrawl interval installs no due time, consistent with [R-221], [FR-050] and [AC-072].

## AC-142: FR-031 "DISALLOW verdicts MUST move the URL Record to ST-190" MUST carve out redirect-hop DISALLOW

The [DOC-04] FR-031 MUST NOT blanket-assert that "DISALLOW verdicts MUST move the URL Record to ST-190/`ROBOTS_DISALLOW` without fetching": that ST-190 landing governs only the robots gate applied to an initial fetch, a recrawl, or a send-time re-check [DOC-08 §3], [R-054] — it does **not** govern a DISALLOW returned by the per-hop robots check on a redirect target. That case is a chain abort classified PERMANENT/`ERR-017` with the **source** URL → ST-180, whose refused hop is recorded in `redirect_chain`, and for which no URL Record is created for the unfetched target [R-131], [DOC-09 §4], [ERR-017], [R-062], [AC-015]. Because FR-031 is a general-document summary while R-131/ERR-017 are topic-document rules, [R-000] resolves the conflict in favour of the latter; leaving FR-031 unqualified invites the wrong landing. The changelog records that ERR-017 `REDIRECT_ROBOTS_DISALLOWED` was introduced specifically to fill this gap in FR-021/R-131, but FR-031's general "DISALLOW verdicts" wording was never reconciled with it.

- (a) **Gate-time / send-time DISALLOW (ST-190 case).** With an in-scope seed `https://host-a/page` whose Host's robots verdict is DISALLOW at dispatch selection [DOC-08 §3(a)], no request is sent and the record is created/moved to ST-190/`ROBOTS_DISALLOW`. Equally, a verdict that changes to DISALLOW after [T-1] but before the request is sent is aborted in a single [T-5] commit: ST-110→ST-190/`ROBOTS_DISALLOW`, units released, no fetch_event, and the [T-1] `attempts` increment rolled back [R-054], [AC-016]. This is the case FR-031's ST-190 landing correctly describes.
- (b) **Redirect-hop DISALLOW (ST-180/ERR-017 case).** With an in-scope seed `https://host-a/page` whose `302 Location: https://host-b/target` resolves to a target Host whose robots verdict for the crawler's group is DISALLOW, the chain terminates at that hop: outcome PERMANENT, `error_class='ERR-017'`, `urls.last_error_class='ERR-017'`, `urls.next_attempt_mono=NULL`, the **source** URL → ST-180, the refused hop recorded in the source's `fetch_events.redirect_chain` [R-133], and no request sent to the target [AC-015]. The unfetched target receives **no** URL Record [R-062], [AC-061(c)] — so there is no ST-190/`ROBOTS_DISALLOW` record to create. The [DOC-09 §4] table row "3xx hop blocked by target Host robots (verdict DISALLOW) | permanent | … source → ST-180, ERR-017 [R-131]" and the [DOC-13 §1] `ERR-017` taxonomy row both encode this, and [AC-123(a)] already tests it.

An implementation following the former FR-031 clause literally — "DISALLOW verdicts MUST move the URL Record to ST-190/`ROBOTS_DISALLOW` without fetching" — either (i) moves the **source** record of case (b) to ST-190/`ROBOTS_DISALLOW`, discarding the PERMANENT/`ERR-017` outcome, the `redirect_chain` hop, and the `fetch_events` audit trail, or (ii) creates an ST-190/`ROBOTS_DISALLOW` URL Record for the unfetched hop target, contradicting R-062's "the unfetched hop URL receives no URL Record". Either way it fails [AC-015], [AC-061(c)] and [AC-123(a)], diverges from the [DOC-13 §1] `ERR-017` taxonomy row and the [DOC-09 §4] classification row, and mis-buckets the outcome in `state_transitions_total` [DOC-15 §1] — even though it handles the gate-time/send-time DISALLOW of (a) correctly. This is the same residual-summary defect [AC-089], [AC-104]–[AC-141] corrected elsewhere: the detailed rules and acceptance tests carry the redirect-hop carve-out while the FR-031 summary states only the ST-190 case.

### Verification

| Scenario | Robots verdict | Gate applied at | Outcome | Landing | Target URL Record |
|---|---|---|---|---|---|
| Seed on DISALLOW Host | DISALLOW | Dispatch selection [DOC-08 §3(a)] | no fetch | source → ST-190/`ROBOTS_DISALLOW` | n/a |
| Verdict flips to DISALLOW after [T-1] | DISALLOW | Send-time re-check [R-054] | no fetch, no fetch_event, [T-1] rolled back | source ST-110→ST-190/`ROBOTS_DISALLOW` | n/a |
| Redirect hop to DISALLOW Host | DISALLOW | Per-hop robots check [FR-021], [R-131] | PERMANENT, `ERR-017` | source → ST-180, `next_attempt_mono=NULL` | none created [R-062] |
| Redirect hop to UNKNOWN/deferred Host | UNKNOWN | Per-hop robots check [R-131] | RETRYABLE, `ERR-010` | budget-conditioned ST-150/ST-180 [AC-123(b)] | none created [R-062] |

**AC-142 compliance check:** A DISALLOW verdict on an initial fetch, a recrawl, or a send-time re-check MUST land the record in ST-190/`ROBOTS_DISALLOW` without fetching [DOC-08 §3], [R-054], [AC-016]. A DISALLOW verdict on a redirect hop target MUST NOT land the source or a target record in ST-190: it terminates the chain PERMANENT with `error_class='ERR-017'`, lands the **source** in ST-180 with `urls.last_error_class='ERR-017'` and `urls.next_attempt_mono=NULL`, records the refused hop in the source's `redirect_chain`, and creates no URL Record for the unfetched target [R-131], [DOC-09 §4], [ERR-017], [R-062], [AC-015], [AC-123(a)]. An implementation applying FR-031's ST-190 landing to the redirect-hop case fails [AC-015], [AC-061(c)] and [AC-123(a)] even though it handles the gate-time/send-time case correctly.

**AC-015 compliance check:** AC-015 already pins case (b): "A redirect whose hop target is disallowed by the target Host's robots.txt terminates the chain with outcome=PERMANENT and error_class=ERR-017; the source URL → ST-180; the target is never fetched; the hop appears in the source's `redirect_chain` [R-131]." FR-031 MUST NOT be read to override this with an ST-190 landing, per [R-000]'s topic-over-general precedence.

**AC-061(c) compliance check:** AC-061(c) pins that "a chain aborted before sending to its final target (e.g. an ERR-017 robots-blocked hop) creates no target URL Record — the failure and `redirect_chain` are recorded on the source only". An implementation following FR-031 literally creates an ST-190 record for the refused hop target, directly violating this partition of responsibility and inflating `urls_discovered_total{excluded}` [DOC-15 §1], [AC-052].

**AC-123(a) compliance check:** AC-123(a) pins the DISALLOW half of the [DOC-09 §4] robots-hop row: outcome=PERMANENT, `error_class='ERR-017'`, source → ST-180, no request to the target. FR-031's ST-190 summary MUST be scoped so it does not re-merge the DISALLOW case with the UNKNOWN/deferred case that AC-123(b) splits out.

FR-031 now agrees with its authoritative siblings — [R-131] ("outcome PERMANENT, error_class ERR-017, source URL → ST-180, target never fetched"), the [DOC-09 §4] robots-hop DISALLOW row, the [DOC-13 §1] `ERR-017` taxonomy row, [R-062] ("the unfetched hop URL receives no URL Record"), [AC-015], [AC-061(c)] and [AC-123(a)] — that a redirect-hop robots DISALLOW is a chain abort landing the source in ST-180, not an ST-190 exclusion.

## AC-143: FR-004 "URLs failing the Scope predicate MUST be recorded as ST-190" MUST carve out redirect-hop out-of-scope

The [DOC-04] FR-004 MUST NOT blanket-assert that "URLs failing the Scope predicate MUST be recorded as ST-190 with reason `OUT_OF_SCOPE` only if [CFG-038]=true; otherwise silently dropped": that ST-190 landing governs only the **ingestion-time** Scope predicate applied to a new identity — a config seed, a runtime-injected seed [FR-006], or a discovered link [FR-042]. It does **not** govern a scope failure returned by the per-hop scope check on a redirect target [R-030], [R-131]. That case is a chain abort classified PERMANENT/`ERR-015` with the **source** URL → ST-180, whose refused hop is recorded in the source's `redirect_chain`, and for which no URL Record is created for the unfetched target [R-062], [DOC-09 §4], [ERR-015], [AC-068]. Because FR-004 is a general-document summary while R-030/R-062/ERR-015 are topic-document rules, [R-000] resolves the conflict in favour of the latter; leaving FR-004 unqualified invites the wrong landing. Note also that the redirect-hop carve-out is unconditional on [CFG-038]: the [R-030] abort fires even when [CFG-038]=false, in which case FR-004's ingestion-time ST-190/"silently dropped" clause does not apply at all.

- (a) **Ingestion-time OUT_OF_SCOPE (ST-190 case).** With `scope_mode=SEED_DOMAINS` and a seed set of `example.org`, a discovered link `https://other.org/page` is OUT_OF_SCOPE [DOC-06 §4]. With [CFG-038]=true it is recorded ST-190/`OUT_OF_SCOPE` at creation — a `state_transitions_total{from=creation,to=ST-190}` event [AC-105] and an `urls_discovered_total{excluded}` ingestion event [AC-090], [AC-091] — and never fetched [AC-004]. With [CFG-038]=false it is dropped with no record and counted in `urls_discovered_total{dropped}` [R-040], [R-041], [AC-092]. This is the case FR-004's ST-190 landing correctly describes.
- (b) **Redirect-hop OUT_OF_SCOPE (ST-180/ERR-015 case).** With the same seed set, an in-scope seed `https://example.org/page` whose `302 Location: https://other.org/target` resolves to a Registrable Domain outside the seed set fails the per-hop scope check [R-030], [R-131]. The chain terminates at that hop: outcome PERMANENT, `error_class='ERR-015'`, `urls.last_error_class='ERR-015'`, `urls.next_attempt_mono=NULL`, the **source** URL → ST-180, the refused hop recorded in the source's `fetch_events.redirect_chain` [R-133], and no request sent to the target [AC-004]. The unfetched target receives **no** URL Record [R-062], [AC-061(c)] — so there is no ST-190/`OUT_OF_SCOPE` record to create, and no `urls_discovered_total` bucket or `exclusions_total{reason=OUT_OF_SCOPE}` increment for the hop target. The [DOC-09 §4] table row "3xx non-followable (loop/cap/out-of-scope) | per cause | ERR-011, or ERR-015 for out-of-scope targets [R-030]" and the [DOC-13 §1] `ERR-015` taxonomy row ("source URL → ST-180, target never fetched") both encode this, and [AC-068] already tests it.

An implementation following the former FR-004 clause literally — "URLs failing the Scope predicate MUST be recorded as ST-190 with reason `OUT_OF_SCOPE`... otherwise silently dropped" — either (i) moves the **source** record of case (b) to ST-190/`OUT_OF_SCOPE`, discarding the PERMANENT/`ERR-015` outcome, the `redirect_chain` hop, and the `fetch_events` audit trail, or (ii) creates an ST-190/`OUT_OF_SCOPE` URL Record for the refused hop target, contradicting R-062's "the unfetched hop URL receives no URL Record". Either way it fails [AC-068], [AC-061(c)] and [AC-004], diverges from the [DOC-13 §1] `ERR-015` taxonomy row and the [DOC-09 §4] classification row, and emits a `{from=creation,to=ST-190}` transition plus an `excluded`/`exclusions_total` increment for a non-ingestion event, even though [AC-052], [AC-105] reserve those for ingestion filter outcomes — breaking the exact-partition assertion of [AC-052], the mirror image of the defect [AC-092] was written to prevent — even though it handles the ingestion-time case (a) correctly. This is the same residual-summary defect [AC-089], [AC-104]–[AC-142] corrected elsewhere — most recently [AC-142] for FR-031's robots DISALLOW wording: the detailed rules and acceptance tests carry the redirect-hop carve-out while the FR-004 scope summary states only the ST-190 case.

### Verification

| Scenario | Scope verdict | Gate applied at | [CFG-038] | Outcome | Landing | Target URL Record |
|---|---|---|---|---|---|---|
| Config/runtime seed or discovered link | OUT_OF_SCOPE | Ingestion [DOC-06 §4] | true | no fetch | creation → ST-190/`OUT_OF_SCOPE` | the candidate itself is the excluded record |
| Same identity, [CFG-038]=false | OUT_OF_SCOPE | Ingestion [DOC-06 §4] | false | no fetch | no record (`dropped`) | none [R-041] |
| Redirect hop to out-of-scope Host | OUT_OF_SCOPE | Per-hop scope check [R-030], [R-131] | true or false | PERMANENT, `ERR-015` | source → ST-180, `next_attempt_mono=NULL` | none created [R-062] |

**AC-143 compliance check:** A URL failing the Scope predicate at ingestion MUST be recorded ST-190/`OUT_OF_SCOPE` only when [CFG-038]=true, and dropped with no record otherwise [FR-004], [R-040], [R-041]. A URL failing the Scope predicate as a redirect hop target MUST NOT land the source or a target record in ST-190: it terminates the chain PERMANENT with `error_class='ERR-015'`, lands the **source** in ST-180 with `urls.last_error_class='ERR-015'` and `urls.next_attempt_mono=NULL`, records the refused hop in the source's `redirect_chain`, and creates no URL Record for the unfetched target [R-030], [R-131], [DOC-09 §4], [ERR-015], [R-062], [AC-068]. An implementation applying FR-004's ST-190 landing to the redirect-hop case fails [AC-004], [AC-061(c)] and [AC-068] even though it handles the ingestion-time case correctly.

**AC-068 compliance check:** AC-068 already pins case (b): "A redirect chain whose hop target leaves scope (URL's Registrable Domain not in the seed set) terminates that hop with outcome=PERMANENT and error_class=ERR-015; the source URL → ST-180, the out-of-scope target is never fetched, and the refused hop appears in the source's `redirect_chain` [R-030], [DOC-09 §4]." FR-004 MUST NOT be read to override this with an ST-190 landing, per [R-000]'s topic-over-general precedence.

**AC-061(c) / R-062 compliance check:** R-062 states that "a chain aborted before sending to its would-be next hop (scope [ERR-015], robots [ERR-017], URL blocklist [ERR-019], …) has no fetched final target: the outcome is recorded on the source record only, and the unfetched hop URL receives no URL Record"; AC-061(c) pins the same for aborted chains. An implementation following FR-004 literally creates an ST-190 record for the refused hop target, directly violating this partition of responsibility.

**AC-052 / AC-105 / AC-090–AC-092 compliance check:** `state_transitions_total{from=creation,to=ST-190}` is reserved for ingestion-time filter outcomes [FR-004], [FR-005] [AC-105], and `urls_discovered_total{excluded}` partitions ingestion events only [AC-090], [AC-091]. The refused hop target of case (b) is not an ingestion event, so it must increment none of those series — an extra ST-190 creation mis-buckets the discovery metrics and breaks the exact-partition assertion of [AC-052] while leaving `exclusions_total` without a matching `excluded` assignment, the converse of the defect [AC-092] was written to prevent.

**AC-004 compliance check:** AC-004 pins the ingestion case: "a link from sub.example.org to example.org is IN_SCOPE; to other.org is OUT_OF_SCOPE and never fetched" [DOC-06 §4]. That "never fetched" outcome is ST-190/`OUT_OF_SCOPE` for an ingested link, but PERMANENT/`ERR-015`/ST-180 on the source for a redirect hop to the same out-of-scope domain — FR-004 MUST be scoped so it does not conflate the two.

FR-004 now agrees with its authoritative siblings — [R-030] ("A redirect leaving scope terminates the chain at that hop with outcome PERMANENT and error_class ERR-015; no fetch of the target occurs"), [R-131] ("scope check [R-030]" as a per-hop gate), [R-062] ("the unfetched hop URL receives no URL Record"), the [DOC-09 §4] out-of-scope hop row, the [DOC-13 §1] `ERR-015` taxonomy row and [AC-068] — that a redirect-hop scope failure is a chain abort landing the source in ST-180, not an ST-190 exclusion.

## AC-144: DOC-17 acceptance criteria AC-124–AC-128 carry stray patch diff markers and are not well-formed top-level entries

[DOC-17] defines each acceptance criterion as a standalone top-level Markdown list item whose line begins with exactly one `-` followed by the controlled-vocabulary ID and a colon — `- AC-nnn: ...` ([README] conventions: "Requirement IDs: ... `AC-nnn`"). Five entries — AC-124, AC-125, AC-126, AC-127 and AC-128 — were added to [DOC-17] by patch application with their leading `+` diff markers left in the committed file: `+- AC-124:`, `+- AC-125:`, `+- AC-126:`, `+- AC-127:` and `++- AC-128:` (two markers). A `+` in column 1 is itself a Markdown list marker, so these lines do not parse as peer `- AC-nnn:` items: a `+- AC-124:` line becomes a `+` list item containing a *nested* `- AC-124:` list, and `++- AC-128:` becomes a doubly nested `+` list. A mechanical consumer that extracts acceptance criteria with the canonical `^- AC-nnn:` pattern silently drops all five entries — 5 of the 139 defined ACs — and a human reader sees them as sub-points of AC-123 rather than as the peer criteria [AC-124]–[AC-128] that the changelog and [AC-087], [AC-093], [AC-094] cite as authority. No other [DOC-17] entry, and no line in any other spec document, carries a stray diff marker; the defect is isolated to the five patch-inserted entries.

### Verification

The canonical form of a [DOC-17] acceptance criterion is `^- AC-nnn: ` at the start of a line, with no other list marker before the `-`. The five affected lines are checked against that form:

| Criterion | Committed prefix | Markdown parse before fix | Prefix after fix | `^- AC-nnn:` extraction |
|---|---|---|---|---|
| AC-124 | `+- AC-124:` | `+` list item wrapping a nested `-` item | `- AC-124:` | before: missed; after: matched |
| AC-125 | `+- AC-125:` | `+` list item wrapping a nested `-` item | `- AC-125:` | before: missed; after: matched |
| AC-126 | `+- AC-126:` | `+` list item wrapping a nested `-` item | `- AC-126:` | before: missed; after: matched |
| AC-127 | `+- AC-127:` | `+` list item wrapping a nested `-` item | `- AC-127:` | before: missed; after: matched |
| AC-128 | `++- AC-128:` | `+` item wrapping a `+` item wrapping a `-` item | `- AC-128:` | before: missed; after: matched |

**AC-144 compliance check:** Every acceptance-criterion definition in [DOC-17] MUST begin with exactly one `-` list marker immediately followed by `AC-nnn:`, with no patch artefact (`+`) before it. After the fix all 139 defined ACs — AC-001 through AC-139, including the five formerly corrupted entries — match `^- AC-nnn:`, and no line in `spec/18-acceptance-criteria.md` begins with `+`. An implementation, conformance checker or review tool that reads [DOC-17] and enumerates its criteria MUST find AC-124, AC-125, AC-126, AC-127 and AC-128 as five top-level criteria peer to AC-123 and AC-129; one that silently drops them (because of the stray `+`) loses the path-shape trap-cap [AC-124], deterministic counter-rebuild [AC-125], global-vs-per-domain cap [AC-126], once-class field-preservation [AC-127] and operator-reset field-clearing [AC-128] tests even though their prose bodies are intact.

**AC-124–AC-128 / [DOC-17] structure check:** The bodies of the five criteria are unchanged by the fix — only the stray markers are removed — so their normative content (disjoint ST-190 counting [FR-005], [R-042]; deterministic shape-counter rebuild; the enqueue-time global-cap vs per-domain-cap dualism [FR-011(e)]; `once_retried_classes` preservation on ST-150→ST-100 [R-232]; and clearing on the operator reset [DOC-13 §4]) remains exactly as the changelog and the cross-referencing criteria cite it. The entries are restored as peers, not rewritten, so no cross-reference in [AC-087], [AC-093], [AC-094] or elsewhere loses its target.

**Reader/implementer impact check:** A document is the single source of truth ([README]: "Every behavioral statement is expressed as a numbered, testable requirement or rule"), and every document is required to use the controlled vocabulary exactly [DOC-00]. A stray `+` before the ID changes the marker, not merely the whitespace: the entry is no longer the `- AC-nnn:` item the numbering convention defines, so a literal reader or a harness that parses [DOC-17] at list-item granularity cannot treat it as an acceptance criterion. Removing the markers restores the canonical form without altering any requirement, which is the same principle behind the other structural clarifications — the content was already correct, but the form an implementer consults was not.

## AC-145: DOC-07 §1 carried a stray, truncated duplicate of [R-050]/[R-051] that broke ID uniqueness and Markdown structure

[README] states that "R-nnn IDs are globally unique across the entire KB" and [DOC-00] requires every document to use the controlled vocabulary exactly. [DOC-07 §3] holds the authoritative state-dependent rules: [R-050] ("Only ST-100 records are visible to the Scheduler"), [R-051] (one global unit per {ST-110, ST-120} record, at most one per-Host unit, transferred at redirect hops [R-131], all still-held units released exactly once on the first transition out of the unit-owning states, none held while waiting for capacity/politeness, and no release for ST-100 candidates that never reached [T-1]), and [R-052]–[R-054]. §1 of [DOC-07] — immediately after the state table and its reason codes — carried a leftover three-line fragment above the transition table that re-defined [R-050] and [R-051] a **second** time: it opened with an unmatched `*` (`*State-dependent rules reference specific states by ID. Notably:`), listed the two rules as nested items, and ended the [R-051] duplicate with an ellipsis — `plus at most one per-Host unit...` — truncating precisely the release-before-acquire, no-two-units, no-unit-while-waiting and no-release-on-ST-100-exclusion clauses that the authoritative §3 rule states and that [AC-011], [AC-035], [AC-137], [R-212] and [INV-3] depend on.

### Verification

The defect is mechanical and is checked against the canonical forms: one definition per `R-nnn` ID, no unclosed emphasis marker, and no ellipsis-truncated normative rule. The affected lines were removed and replaced with a plain cross-reference to [§3] that names no ID, so the only remaining definitions are the authoritative ones.

| Check | Before fix | After fix |
|---|---|---|
| `^- R-050:` definitions in `spec/08-url-lifecycle-state-machine.md` | 2 (§1 line 40 and §3 line 159) | 1 (§3 only) |
| `^- R-051:` definitions in `spec/08-url-lifecycle-state-machine.md` | 2 (§1 line 41 and §3 line 160) | 1 (§3 only) |
| Lines ending in `...` across `spec/*.md` | 1 (the §1 R-051 duplicate) | 0 |
| Lines starting with an unclosed `*` across `spec/*.md` | 1 (the §1 note) | 0 |
| R-051 release/no-unit clauses available to a reader of §1 | absent (truncated) | present via the [§3] pointer |

**AC-145 compliance check:** Every normative rule ID MUST resolve to exactly one authoritative definition. After the fix, `grep -c '^- R-050:' spec/08-url-lifecycle-state-machine.md` and `grep -c '^- R-051:'` each return 1, and the surviving definitions are the complete §3 ones carrying the unit-release protocol [R-131], the "never two Host units" invariant [R-051] and the [R-212]/[INV-3] accounting. A conformance tool that indexes rules by ID MUST NOT find a second, conflicting R-050/R-051 in §1; one that does would index a truncated R-051 that omits the very clauses [AC-011], [AC-035] and [AC-137] test — a reader following the §1 fragment literally would believe the rule ends at "plus at most one per-Host unit", with no statement that units are released exactly once on leaving {ST-110, ST-120}, none held during capacity/politeness waits, and no release for pre-[T-1] ST-100 exclusions, contradicting [R-051], [R-212], [INV-3], [T-2] and the no-deadlock fixture of [AC-026]/[AC-137].

**[README] / [DOC-00] vocabulary check:** The fix changes only the stray §1 fragment; no requirement is added, removed or rewritten. The §1 note now reads "State-dependent rules reference specific states by ID; their authoritative definitions are collected in [§3]" — a pointer that names no `R-nnn` ID, so ID uniqueness holds and every rule reference in the KB continues to resolve to a single definition. This is the same principle as the [AC-144] patch-marker fix: the normative content was already correct in its authoritative location, but a stray artefact in a secondary location made an implementer consult a malformed duplicate.

**Reader/implementer impact check:** §1 is the first place a reader looks after the state table, and its fragment was both visually broken (a literal `*` and an ellipsis instead of prose) and substantively incomplete. Removing it restores the document to the structure its own §2/§3 cross-references assume — §2 is authoritative for the entry/exit edges [R-000] and §3 for the state-dependent rules — and leaves [R-000]'s precedence resolution unaffected because there is no longer a second rule text to resolve against.

## AC-001/AC-146: default-port vector case stripped a non-default port (`https:80`)

The [DOC-06 §2] step-4 rule is "Remove port if it equals the scheme default (80 for http, 443 for https)", and the [DOC-00] Host definition repeats that the effective port is "the URL's explicit port if present, else the scheme default (80 for `http`, 443 for `https`)" and that [DOC-06 §2] "strips only default ports from identities". The [DOC-16] egress rule [R-401] restricts ports to those same scheme defaults (80 for `http`, 443 for `https`), with any other port ⇒ ERR-004. The normative 50-case vector set [DOC-06 §2‑50] case (c), however, described the "Default port" case as `https://example.com:80/` → `https://example.com/` — stripping `:80` from an `https` URL even though 80 is not the `https` default. The same wrong fixture was duplicated in the [AC-096] verification rows and in its combined-normalization row (`https://EXAMPLE.COM:80/%2F/./path#FRAGMENT` → `https://example.com//path`), so both the spec and its test encoded the contradiction.

This is a real identity defect, not a documentation nit: normalization is a pure function [R-010] that feeds URL Identity [DEC-004] and the Host key. Stripping `:80` from an `https` identity makes that raw URL dedup [R-011] with `https://example.com/` (which fetches on 443), even though [R-401] requires the `:80` form to be rejected as a non-default port ⇒ ERR-004. An implementation that follows the algorithm/glossary/security rule and an implementation that follows the vector set therefore disagree about whether one URL is two identities, one scope verdict and one Host key, or a rejected egress violation.

### Verification

| Scenario | Input URL | Expected Canonical Form | Normalized? |
|---|---|---|---|
| https default port stripped | `https://example.com:443/` | `https://example.com/` | Yes — 443 is the `https` default |
| http default port stripped | `http://example.com:80/` | `http://example.com/` | Yes — 80 is the `http` default |
| https with the http default port retained | `https://example.com:80/` | `https://example.com:80/` | Yes — port retained, non-default ⇒ ERR-004 [R-401] |
| Combined normalization with https default port | `https://EXAMPLE.COM:443/%2F/./path#FRAGMENT` | `https://example.com///path` | Yes |
| Purity of the port rule | `https://example.com:443/` (called twice) | `https://example.com/` both times | Yes [R-010] |

**AC-001 compliance check:** [AC-001] requires the default-port case of the normalization vector to match the expected identity exactly. With the former case (c), the expected identity for `https://example.com:80/` was `https://example.com/`, which no implementation honoring step 4, the [DOC-00] Host definition or [R-401] can produce. After the fix, case (c) uses the actual scheme defaults (`https:443`, `http:80`) and explicitly retains `https:80`, so a literal implementation of the vector agrees with the normative algorithm and the exact-match assertion is satisfiable.

**AC-096 compliance check:** The [AC-096] vector table and combined-normalization row duplicated the same wrong `https://example.com:80/` fixture, so a conformance suite built from the test document would have asserted the contradictory identity. Both rows now use `https://example.com:443/` (and `http://example.com:80/` for the http case), and a non-default-port row pins the retention behavior; the combined case uses `https://EXAMPLE.COM:443/%2F/./path#FRAGMENT` → `https://example.com///path`.

**[R-401] / egress check:** Retaining `:80` on an `https` identity is what lets the egress policy classify the connection attempt as ERR-004. A vector that stripped it first would hand the fetcher a portless `https` identity (port 443) and the request would be attempted against a port the raw URL never named, violating the fail-closed port restriction [R-401] and the [CFG-042] fixture carve-out (which exists precisely because non-default ports are otherwise blocked).

**Reader/implementer impact check:** [DOC-06 §2] is the normative algorithm, the vector set is its worked example, and [AC-001]/[AC-096] are its acceptance tests; all three now agree on which ports are defaults. No requirement is added or removed — the fix corrects the example and its test fixtures to the scheme-default rule already stated in step 4, [DOC-00] and [R-401], leaving the precedence order [R-000] untouched.

## AC-147: CFG-038 definition must carry the FR-004 redirect-hop out-of-scope carve-out

The [DOC-14] `CFG-038` (`record_out_of_scope`) row is the authoritative parameter reference for the ST-190/`OUT_OF_SCOPE` audit-row switch. It MUST NOT describe the setting as a blanket "record ST-190 rows for out-of-scope URLs instead of dropping silently" that applies to every scope failure: like [FR-004] itself [AC-143], it MUST restrict that ST-190 landing to the **ingestion-time** Scope predicate applied to a new identity — a config seed, a runtime-injected seed [FR-006], or a discovered link [FR-042] — and carve out a scope failure returned by the per-hop scope check on a redirect target [R-030], [R-131]. That case is unconditional on [CFG-038]: [R-030] terminates the chain PERMANENT with `error_class='ERR-015'`, lands the **source** URL in ST-180 with `urls.last_error_class='ERR-015'` and `urls.next_attempt_mono=NULL`, records the refused hop in the source's `redirect_chain` [R-133], and creates no URL Record for the unfetched target [R-062], [DOC-09 §4], [ERR-015], [AC-068]. Because [DOC-14] is the parameter reference that implementers consult for the switch's exact effect, a summary that omits the carve-out is as load-bearing a defect as the unqualified [FR-004] wording [AC-143] was.

### Verification

| Scenario | Scope verdict | Gate applied at | [CFG-038] | Outcome / landing | Target URL Record | Metrics |
|---|---|---|---|---|---|---|
| Config seed, runtime-injected seed [FR-006], or discovered link [FR-042] | OUT_OF_SCOPE | Ingestion [DOC-06 §4] | true | no fetch; candidate itself → ST-190/`OUT_OF_SCOPE` | the excluded candidate | `urls_discovered_total{excluded}` + `exclusions_total{OUT_OF_SCOPE}` [AC-090], [AC-091], [AC-105] |
| Same identity | OUT_OF_SCOPE | Ingestion [DOC-06 §4] | false | no fetch; silently dropped | none | `urls_discovered_total{dropped}` only [AC-092] |
| Redirect hop target [R-030], [R-131] | OUT_OF_SCOPE | Per-hop scope check | true | PERMANENT, `ERR-015`; source → ST-180, `urls.last_error_class='ERR-015'`, `urls.next_attempt_mono=NULL`; hop in `redirect_chain` [R-133] | none created [R-062], [AC-061(c)] | neither series (not an ingestion event) [AC-143], [AC-052] |
| Redirect hop target [R-030], [R-131] | OUT_OF_SCOPE | Per-hop scope check | false | identical to the `[CFG-038]=true` hop row — the carve-out is unconditional | none created [R-062] | neither series [AC-068] |

**AC-143 compliance check:** [AC-143] pins that [FR-004]'s ST-190/`OUT_OF_SCOPE` landing governs only the ingestion-time Scope predicate and that a redirect-hop scope failure lands the **source** in ST-180/`ERR-015` with no target record, regardless of [CFG-038]. The [DOC-14] `CFG-038` row MUST agree: an implementation that reads its blanket "record ST-190 rows for out-of-scope URLs" as authoritative creates an ST-190/`OUT_OF_SCOPE` record for the refused hop target (or moves the source there), discarding the PERMANENT/`ERR-015` outcome and the `redirect_chain` audit trail, even though it handles both ingestion-time rows of the table correctly.

**FR-004 / [R-000] compliance check:** [FR-004] now states the carve-out explicitly — "regardless of [CFG-038] [DOC-09 §4], [ERR-015], [AC-068], [AC-143]" — and [DOC-14] cites [FR-004] as the row's authority. A summary that contradicts the very requirement it cites cannot be reconciled by [R-000]'s precedence (both are level-(3) general-document statements); the authoritative parameter reference must state the same partition. The fix adds that partition without changing the setting's default (`true`), type, or ingestion-time behavior.

**AC-052 / AC-090–AC-092 / AC-105 compliance check:** `state_transitions_total{from=creation,to=ST-190}` is reserved for ingestion-time filter outcomes [AC-105], and `urls_discovered_total{excluded}` partitions ingestion events only [AC-090], [AC-091]. A refused redirect hop is not an ingestion event, so it increments none of those series — creating an ST-190 record for it would mis-bucket the discovery metrics and break [AC-052]'s exact-partition assertion, the mirror image of the defect [AC-092] prevents for `[CFG-038]=false` drops. The table pins all four combinations so both switches are exercised.

**AC-068 / [R-062] compliance check:** [AC-068] already tests the hop case: "the source URL → ST-180, the out-of-scope target is never fetched ... the refused hop appears in the source's `redirect_chain` [R-030], [DOC-09 §4]." [R-062] adds that "the unfetched hop URL receives no URL Record." The `[CFG-038]=true` and `[CFG-038]=false` hop rows confirm that no ST-190 record appears under either value, so enabling audit rows cannot resurrect a record for an unfetched hop.

**Reader/implementer impact check:** [DOC-14] is the single table an implementer reads to learn what a tunable does; leaving the redirect-hop carve-out only in [FR-004], [R-030], [ERR-015] and [AC-143] invites the wrong landing for a common redirect case. No requirement is added or removed — the fix aligns the parameter-reference summary with the already-normative carve-out, leaving [CFG-038]'s `[CFG-038]=false` drop semantics [AC-092], the `exclusions_total` exposure note, and the precedence order [R-000] untouched.

## AC-001/AC-096: a percent-decoded `%2F` must not collapse the adjacent path slashes

The [DOC-06 §2] step 1(b) mandates that `%2F` decode to `/`, and step 9 mandates that "Consecutive slashes in the path MUST NOT be collapsed (they may denote distinct resources); the path is preserved verbatim." For the vector-set case (a) input `https://example.com/%2F/path`, the path `/%2F/path` therefore becomes `///path`: one leading literal slash, one slash decoded from `%2F`, and one literal slash before `path`. The normative 50-case vector set [DOC-06 §2‑50] case (a) instead expected `https://example.com//path`, silently dropping one of the three slashes as if step 9 collapsed the decoded slash into its literal neighbour. That expectation also propagated through the [AC-096] verification table, its combined-normalization row, and the [AC-001]/[AC-096] hex-case rows, so a conformance suite built from the test document asserted an identity no implementation of steps 1(b) and 9 can produce.

This is an identity defect, not a documentation nit. Normalization is a pure function [R-010] feeding URL Identity [DEC-004] and the Host key, and step 9 exists precisely because consecutive slashes may denote distinct resources. An implementation following the normative algorithm produces `https://example.com///path`; one following the vector set must collapse a slash, merging two distinct path-shape identities in violation of [R-011]. The fix corrects the vector and its test fixtures to the algorithm's output — it does not add slash collapsing to the algorithm, which would contradict step 9.

### Verification

Each row is the exact output of [DOC-06 §2] steps 1–9 in order (percent-normalize → lowercase scheme/host → strip default port → remove fragment → resolve dot-segments → empty path → preserve query order → preserve consecutive slashes):

| Scenario | Input URL | Path after step 1(b) / before step 6 | Expected URL Identity |
|---|---|---|---|
| Uppercase `%2F` hex (vector case (a)) | `https://example.com/%2F/path` | `/%2F/path` → `///path` | `https://example.com///path` |
| Lowercase `%2f` hex (vector case (a)) | `https://example.com/%2f/path` | `/%2F/path` → `///path` | `https://example.com///path` |
| Combined normalization with decoded slash | `https://EXAMPLE.COM:443/%2F/./path#FRAGMENT` | `/%2F/./path` → `///./path` → `///path` | `https://example.com///path` |
| Unreserved decode does not add a slash | `https://example.com/%7Euser/path` | `/%7Euser/path` → `/~user/path` | `https://example.com/~user/path` |
| Purity of the decoded-slash rule [R-010] | `https://example.com/%2F/path` (twice) | `///path` both times | `https://example.com///path` both times |

**AC-001 compliance check:** [AC-001] requires the percent-encoding case of the normalization vector to match the expected identity exactly. With the former case (a), the expected identity for `https://example.com/%2F/path` was `https://example.com//path`, which no implementation honoring step 1(b) and step 9 can produce. After the fix the vector expects `https://example.com///path`, so the exact-match assertion is satisfiable by a literal implementation of the normative algorithm.

**AC-096 compliance check:** The [AC-096] vector table's two `%2F` rows, the combined-normalization row, and the [AC-001]/[AC-096] hex-case rows all duplicated the two-slash expectation. All now expect three slashes, so a conformance suite built from the test document agrees with [DOC-06 §2‑50] case (a) and with the algorithm.

**R-011 identity check:** The two hex spellings `%2F`/`%2f` share one identity only because step 1(a) lowercases the hex digits before step 1(b) decodes them; the vector pins that both spellings yield `https://example.com///path`. Collapsing a slash would additionally make `/%2F/path` dedup with `/path`-shaped identities that step 9 intends to keep distinct, splitting or merging resources contrary to [R-011] and [DEC-004].

**Reader/implementer impact check:** [DOC-06 §2] is the normative algorithm, the vector set is its worked example, and [AC-001]/[AC-096] are its acceptance tests; all three now agree on the slash count. No requirement is added or removed — the fix corrects the worked example and its test fixtures to the decode-plus-preserve behavior already mandated by steps 1(b) and 9, leaving the default-port case (c) [AC-146], fragment removal (step 5), and the precedence order [R-000] untouched.

## AC-054: CFG-034 parameter row must carry the R-406 loopback restriction on operator actions

The [DOC-14] `CFG-034` (`health_listen_addr`) row is the authoritative parameter reference for the optional HTTP listener. It MUST NOT describe the setting as unconditionally exposing operator actions ("also exposes operator actions [DOC-16 §5]"): the highest-precedence security rule [R-406] and [DOC-16 §5] restrict the mutating actions (seed injection [FR-006], DEAD reset [DOC-13 §4], drain trigger) to a loopback bind, and disable them entirely on a non-loopback bind, where only the read-only `/healthz` and `/metrics` endpoints are served and a startup WARN is logged. [AC-054] is the acceptance test for exactly that partition. The former row omitted the restriction, so the one table an implementer consults to learn the tunable's effect advertised a public operator API that [R-406] forbids.

This is a security defect, not a documentation nit. [R-000] gives [DOC-16] security rules the highest precedence ("security rules ([DOC-16]) override everything else"), and [R-406] is explicitly fail-closed [NFR-013]: "Mutating actions are reachable over the network only in violation of this rule." The identical defect was already corrected in [DOC-16 §5] (the changelog records: "DOC-16 §5 said operator actions are served by the HTTP listener 'when [CFG-034] is set', omitting [R-406]'s disablement on non-loopback binds; now scoped to loopback addresses with the cross-reference added"), but the [DOC-14] parameter row was left with the stale blanket wording. An implementation following that row literally would expose seed injection, DEAD reset and drain on a public interface, failing [AC-054] and violating [R-406] even though it honors the listener default (`null`) and the read-only endpoints correctly.

### Verification

| [CFG-034] value | Listener | Operator actions [DOC-16 §5] | Startup WARN | Acceptance |
|---|---|---|---|---|
| `null` (default) | none | local channel only (Unix-domain socket or stdin), no network connections [DOC-16 §5] | no | [R-406] |
| Loopback address (e.g. `127.0.0.1`) | HTTP listener bound | additionally served by the listener — injection, DEAD reset, drain all available | no | [R-406], [DOC-16 §5] |
| Non-loopback address | HTTP listener bound | **disabled entirely** — only `/healthz` and `/metrics` served | yes | [AC-054], [R-406] |

**AC-054 compliance check:** With [CFG-034] bound to a non-loopback address, the mutating operator actions are disabled, a startup WARN is logged, and `/healthz` and `/metrics` remain available [R-406]. The fixed parameter row now states that partition explicitly, so a conformance suite built from [DOC-14] asserts the same behavior as [AC-054]. Reading the former row literally would enable seed injection, DEAD reset and drain on the non-loopback listener — failing [AC-054] and breaching the fail-closed security posture [NFR-013].

**[R-406] / [R-000] compliance check:** [R-406] is a [DOC-16] security rule and therefore outranks every other statement [R-000]; its wording is "When it is set to a non-loopback address, the mutating operator actions of §5 ... MUST be disabled — only the read-only `/healthz` and `/metrics` endpoints are served — and startup MUST log a WARN." [DOC-16 §5] already honors it, and [DOC-15 §3] describes only the read-only `/healthz`/`/metrics` endpoints without contradicting it; the `CFG-034` row was the last statement in the KB that asserted the forbidden public exposure. Because both the row and [R-406] are normative, no precedence tiebreak could reconcile a literal reading of the old row — the parameter reference had to be aligned to the security rule.

**Reader/implementer impact check:** [DOC-14] is the single table an implementer reads to learn what a tunable does; leaving the loopback restriction only in [R-406], [DOC-16 §5] and [AC-054] invites the wrong (and insecure) operator-API exposure for a common deployment choice. No requirement is added or removed — the fix aligns the parameter-reference summary with the already-normative security rule, leaving [CFG-034]'s `null` default, type, and read-only endpoint behavior untouched.

## AC-148: CFG-037 definition must carry the redirect-hop ERR-019 blocklist carve-out

The [DOC-14] `CFG-037` (`url_blocklist`) row is the authoritative parameter reference for the URL-blocklist trap filter. It MUST NOT describe the setting as a blanket "glob patterns matched per [R-043] against normalized URLs → ST-190/`BLOCKLIST`" that applies to every match: like [DOC-06 §5] itself, it MUST restrict that ST-190 landing to the **ingestion-time** trap filter applied to a new identity — a config seed, a runtime-injected seed [FR-006], or a discovered link [FR-042] — and carve out a match returned by the per-hop URL-blocklist check on a redirect target [R-131]. That case is not an ST-190 exclusion at all: [R-131] terminates the chain PERMANENT with `error_class='ERR-019'`, lands the **source** URL in ST-180 with `urls.last_error_class='ERR-019'` and `urls.next_attempt_mono=NULL`, records the refused hop in the source's `redirect_chain` [R-133], sends no request to the target, and creates no URL Record for the unfetched target [R-062] — the blocklist MUST NOT be bypassable by redirects. AC-056(c) and AC-067 pin exactly that partition. The former row omitted the carve-out, so the one table an implementer consults for the tunable's effect advertised an ingestion-style ST-190 landing for a redirect-hop match.

This is the exact sibling of the `CFG-038` defect fixed in AC-147: `CFG-038` (scope) and `CFG-037` (blocklist) are both ingestion-time filters with a mandatory per-hop carve-out, and the `CFG-038` row was corrected to name its redirect-hop `ERR-015` case while the `CFG-037` row was left with the stale blanket wording even though [R-131], [ERR-019], the [DOC-09 §4] blocklist-hop row and [R-062] all govern the hop case. Per [R-000], the specific topic-document hop rule wins over a general class→action summary, so the row cannot be reconciled by precedence alone — the authoritative parameter reference had to state the partition.

### Verification

| Scenario | Match site | [CFG-037] | Outcome / landing | Target URL Record | Metrics |
|---|---|---|---|---|---|
| Config seed, runtime-injected seed [FR-006], or discovered link [FR-042] | Ingestion trap filter [DOC-06 §5 filter 1] | URL matches a glob | no fetch; candidate itself → ST-190/`BLOCKLIST` | the excluded candidate | `urls_discovered_total{excluded}` + `exclusions_total{BLOCKLIST}` [AC-090], [AC-091], [AC-105] |
| Same identity, no glob match | Ingestion trap filter [DOC-06 §5] | no match | admitted to ST-100 [FR-003] | the candidate | `urls_discovered_total{ingested}` [AC-094] |
| Redirect hop target [R-131], [R-133] | Per-hop URL-blocklist check | matches a glob | PERMANENT, `ERR-019`; source → ST-180, `urls.last_error_class='ERR-019'`, `urls.next_attempt_mono=NULL`; hop in `redirect_chain`; target never fetched | none created [R-062], [AC-061(c)] | neither ingestion series (not an ingestion event) [AC-052] |
| Redirect hop target, no glob match | Per-hop URL-blocklist check | no match | chain follows the hop; other hop gates still apply [R-131] | created on chain completion [R-062] | n/a |

**AC-067 compliance check:** [AC-067] already splits the two cases: a *discovered URL* matching a [CFG-037] glob is recorded ST-190/`BLOCKLIST` [DOC-06 §5 filter 1], while "a redirect hop target matching the blocklist terminates the chain PERMANENT/ERR-019, source → ST-180, target never fetched, hop recorded in `redirect_chain` [R-131]". An implementation reading the former CFG-037 row literally applies the ingestion ST-190 landing to the hop target and fails AC-067 even though it handles the discovery case correctly.

**AC-056(c) / [DOC-09 §4] compliance check:** [AC-056(c)] pins the hop fixture — "a hop target matching a [CFG-037] pattern yields outcome=PERMANENT, error_class=ERR-019, source → ST-180, target never fetched, hop recorded in `redirect_chain`" — and the [DOC-09 §4] table row "3xx hop target matches the [CFG-037] blocklist | permanent | chain terminates at that hop; source → ST-180, ERR-019 [R-131]" agrees. The fixed parameter row now states that landing, so a conformance suite built from [DOC-14] asserts the same behavior.

**R-131 / [ERR-019] / [R-000] compliance check:** [R-131] requires the per-hop blocklist check alongside the DNS+SSRF, scope and robots checks, with the explicit invariant that "the blocklist MUST NOT be bypassable by redirects"; the [DOC-13 §1] `ERR-019` row restates the chain abort, source ST-180 landing and `redirect_chain` recording. A literal reading of the former `CFG-037` row that lands a matched hop target in ST-190 discards the PERMANENT/`ERR-019` outcome and the audit trail, and Excluded state misrepresents a chain rejection as an ingestion exclusion. The fix leaves the setting's default (`[]`), type, glob semantics [R-043] and ingestion-time ST-190 behavior untouched.

**AC-052 / AC-061(c) / [R-062] compliance check:** `urls_discovered_total{excluded}` and `exclusions_total{BLOCKLIST}` partition ingestion filter outcomes [AC-090], [AC-091], [AC-105], and [R-062] states that "a chain aborted before sending to its would-be next hop (scope [ERR-015], robots [ERR-017], URL blocklist [ERR-019], …) has no fetched final target: the outcome is recorded on the source record only, and the unfetched hop URL receives no URL Record". A refused blocklist hop is not an ingestion event, so creating an ST-190 record for it would mis-bucket the discovery metrics, break [AC-052]'s exact-partition assertion and invent a record that [AC-061(c)] forbids. The verification table pins both match sites so the two landings stay disjoint.

**Reader/implementer impact check:** [DOC-14] is the single table an implementer reads to learn what a tunable does; leaving the redirect-hop carve-out only in [DOC-06 §5], [R-131], [ERR-019], [DOC-09 §4], [AC-056(c)] and [AC-067] invites the wrong landing for a common trap-avoidance case. No requirement is added or removed — the fix aligns the parameter-reference summary with the already-normative per-hop blocklist gate, exactly as the sibling `CFG-038` fix did for scope, and leaves the precedence order [R-000] untouched.

## AC-149: FR-021 must carry all four R-131 per-hop gates (scope and URL-blocklist were omitted)

The [DOC-04] `FR-021` requirement is the single functional requirement an implementer reads to learn how redirect following works. It MUST NOT enumerate only "SSRF checks and robots checks to every hop target [DOC-16 §2], [DOC-08 §3]": that is two of the four per-hop gates the normative [DOC-09 §3] [R-131] mandates — DNS resolution + SSRF check [DOC-16 §2], Scope predicate [R-030], robots check [DOC-08 §3], and URL-blocklist check ([CFG-037], [ERR-019]). The former wording omitted the scope and URL-blocklist gates entirely, and gave no outcome classification for any hop-gate refusal. The fix enumerates all four gates and their distinct outcomes: a refused hop terminates the chain PERMANENT with `ERR-004` (SSRF, with the referring Host flagged `suspicious=true` [AC-069]), `ERR-015` (out-of-scope [AC-068]), `ERR-017` (robots DISALLOW [AC-015]), or `ERR-019` (URL blocklist [AC-056(c)], [AC-067]); the source URL → ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL`, the refused hop is recorded in the source's `redirect_chain` [R-133], and no URL Record is created for the unfetched target [R-062]. An UNKNOWN robots verdict remains the RETRYABLE/`ERR-010` budget-conditioned abort of [R-131], [AC-123].

This is a security defect, not a documentation nit. The [DOC-18] changelog records the bypass explicitly: "Blocklist bypass via redirects: R-131 checked scope, robots, and SSRF per hop but not [CFG-037] — a site could 301 the crawler into blocklisted URLs, defeating the operator's 'never crawl' policy." The remedy added `ERR-019` and a per-hop blocklist check to R-131 and the [DOC-09 §4] table, with the invariant "the blocklist MUST NOT be bypassable by redirects" [R-131]; `FR-021`, the general-document requirement that [DOC-18] itself names alongside R-131 as the reference implementers follow, was never reconciled. It is the exact sibling of the four recently fixed summary omissions — [FR-004] (ingestion scope carve-out), [FR-031] (ingestion robots carve-out), `CFG-038` ([AC-147]) and `CFG-037` ([AC-148]) — but unlike those it is the primary redirect requirement, so the stale two-gate wording advertises a hop policy missing half its mandatory gates.

### Verification

| Per-hop gate [R-131] | Refusal condition | Outcome / error class | Source landing | Target URL Record | Acceptance |
|---|---|---|---|---|---|
| DNS + SSRF [DOC-16 §2] | resolved IP fails egress policy [R-400] | PERMANENT, `ERR-004`; referring Host `suspicious=true` [R-402] | ST-180, `urls.last_error_class` recorded, `urls.next_attempt_mono=NULL` | none created [R-062] | [AC-069], [DOC-09 §4] |
| Scope [R-030] | target leaves seed scope | PERMANENT, `ERR-015` | ST-180, `urls.last_error_class` recorded, `urls.next_attempt_mono=NULL` | none created [R-062] | [AC-068], [DOC-09 §4] |
| Robots [DOC-08 §3] | verdict DISALLOW (incl. [R-054] send-time flip) | PERMANENT, `ERR-017` | ST-180, `urls.last_error_class` recorded, `urls.next_attempt_mono=NULL` | none created [R-062] | [AC-015], [AC-123(a)] |
| Robots [R-131] | verdict UNKNOWN (Host deferred [DOC-08 §2.3]) | RETRYABLE, `ERR-010`; no request sent | ST-150 with backoff when `attempts < [CFG-020]`, else ST-180 with `next_attempt_mono=NULL` [DOC-13 §3] | none created [R-062] | [AC-112], [AC-115], [AC-118], [AC-123] |
| URL blocklist [CFG-037] | target matches a glob | PERMANENT, `ERR-019`; blocklist not bypassable by redirects | ST-180, `urls.last_error_class` recorded, `urls.next_attempt_mono=NULL` | none created [R-062] | [AC-056(c)], [AC-067] |
| All gates pass | — | hop followed; final response classified per [DOC-09 §4] | per outcome | created on chain completion [R-062] | [AC-056(a)] |

**[R-131] / [DOC-09 §3] compliance check:** [R-131] opens with "Each hop: resolve DNS + SSRF check [DOC-16 §2], scope check [R-030], robots check [FR-021], and URL-blocklist check ([CFG-037] ...)", and its step 2 repeats "DNS+SSRF, scope, robots, blocklist". The fixed [FR-021] now names the same four gates, so the general requirement and the normative hop rule agree. An implementation following the former [FR-021] literally applies only two gates: an out-of-scope or blocklisted `Location` is followed rather than refused at the hop, failing [AC-068] and [AC-067] and breaching the explicit no-bypass invariant even though it enforces SSRF and robots correctly.

**[R-030] / [ERR-015] / [AC-068] compliance check:** [R-030] states that redirect targets are subject to the identical Scope predicate and that a redirect leaving scope terminates the chain PERMANENT/`ERR-015` with no fetch of the target; the [DOC-13 §1] `ERR-015` row and the [DOC-09 §4] "3xx non-followable (loop/cap/out-of-scope)" row agree. The omission in [FR-021] is especially misleading because [FR-004] was recently corrected to carve out precisely this hop case — a reader of [DOC-04] sees [FR-004]'s `ERR-015` hop rule but [FR-021]'s two-gate list. The fixed requirement now carries the scope gate and its landing.

**[CFG-037] / [ERR-019] / [AC-056(c)] / [AC-067] compliance check:** [AC-056(c)] pins the fixture — "a hop target matching a [CFG-037] pattern yields outcome=PERMANENT, error_class=ERR-019, source → ST-180, target never fetched, hop recorded in `redirect_chain`" — and [AC-067] splits the ingestion ST-190/`BLOCKLIST` landing from the redirect-hop `ERR-019` landing. [AC-148] already aligned the `CFG-037` parameter row; [FR-021] was the remaining general-document statement that advertised a two-gate hop policy with no blocklist check at all. The fix leaves the gate's default (`[]`), glob semantics [R-043] and ingestion-time behavior untouched.

**[DOC-16 §2] / [ERR-004] / [AC-069] compliance check:** The SSRF gate was already named in the former [FR-021], so the fix preserves it and adds the referring-Host `suspicious=true` flag and [AC-069] cross-reference from the [DOC-09 §4] SSRF-hop row and [R-402]. No SSRF behavior is changed.

**[R-062] / [R-133] / [AC-052] compliance check:** A chain aborted before sending to its would-be next hop ("scope [ERR-015], robots [ERR-017], URL blocklist [ERR-019], …" [R-062]) has no fetched final target: the outcome is on the source record only, the refused hop is in the source's `redirect_chain` [R-133], and the unfetched target gets no URL Record. None of these refusals is an ingestion event, so neither `urls_discovered_total{excluded}` nor `exclusions_total{BLOCKLIST}` is incremented [AC-052]. The verification table pins the shared landing so a conformance suite built from [FR-021] keeps these refusals disjoint from ingestion ST-190 exclusions.

**[R-000] compliance check:** [R-131] is a topic-document ([DOC-09]) rule and therefore outranks the general [DOC-04] requirement at level (3), so a literal [FR-021] can never override a hop gate. That tiebreak does not cure the defect: [DOC-04] is the requirement set an implementer builds against, and [DOC-18] names "[FR-021] and every redirect-hop implementation" as the consumers of the hop rules. Aligning [FR-021] removes the misleading two-gate summary without adding or removing any requirement, and leaves the precedence order [R-000] itself untouched.

**Reader/implementer impact check:** [DOC-04] is the list of behaviors an implementer must build; leaving the scope and URL-blocklist hop gates only in [R-131], [R-030], [CFG-037], the [DOC-09 §4] table and the acceptance criteria invites exactly the bypass the changelog records as fixed. No requirement is added or removed — the fix aligns the general redirect requirement with the already-normative four-gate hop procedure and its four permanent outcomes, exactly as the sibling [FR-004]/[FR-031]/[AC-147]/[AC-148] fixes did for the ingestion-side summaries.

