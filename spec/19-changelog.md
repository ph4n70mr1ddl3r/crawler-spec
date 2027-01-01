---
id: DOC-18
title: Changelog
version: 1.59.0
---

# Changelog

> **How to read this file.** Entries from v1.34.0 onward are current normative
> history. The v1.34.0 section (and earlier) preserves superseded text verbatim
> for auditability; where an old entry states a rule that a later entry
> corrected (e.g. "capped at 4 × base_interval"), the later entry governs.
> Only entries cited by [R-000] are normative; the rest is history.

## 1.59.0 — 2027-01-01 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Unambiguity / clarity fixes

- **[DOC-07 §2 / R-060 / AC-127] "yes (once)" gate timing phrasing.** The ST-150→ST-100 transition (DOC-07 §2), crash-recovery rule (R-060), and AC-127 said the once-retried-classes gate "applies on the first retry after the backoff elapses/restart", which could be misread as evaluating at dispatch/retry time rather than at failure-time when a RETRYABLE outcome is classified. The gate is evaluated per [DOC-13 §3] on a RETRYABLE outcome (before the budget check). Wording now states that the gate applies to a subsequent same-class RETRYABLE outcome on the next attempt after the backoff elapses / after restart, matching the existing clarifying sentence and [R-232]. Indentation of the ST-150→ST-100 transition note was also normalized. No landing, gate, transition, attribution, or numeric outcome changed.

### Verification

- Full guard suite passes (212 tests, 66 files) after the edits.

## 1.58.0 — 2027-01-01 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness / completeness fixes

- **[FR-003] initial ST-100 creation omitted `due_at_mono`.** [FR-010] defines dispatch candidacy as ST-100 records with `due_at_mono ≤ now` and the [DOC-11 §1] schema default is NULL; FR-003 stated "create a URL Record in state ST-100" but never set `due_at_mono`, so a literal implementation could create undispatchable ST-100 records (and a NULL `due_at_mono` would also disagree with the `v_frontier` query [DOC-11 §4]). FR-003 now requires `due_at_mono := now` (immediately due; the initial fetch is not suppressed by [CFG-025]=0, which governs recrawl only [DOC-12 §4]) and priority computed per [DOC-12 §2], [R-201]. The [DOC-11 §1] `due_at_mono` schema comment now lists the set points explicitly (creation [FR-003], rediscovery refresh [FR-051], operator DEAD reset [DOC-13 §4], recrawl due time [DOC-12 §4], ST-150→ST-100 promotion [DOC-12 §1]) rather than implying creation.

### Unambiguity / efficiency fixes

- **[DOC-12 §4] `consecutive_unchanged` increment/reset was only implied in comments.** The formula used `k = urls.consecutive_unchanged` with a comment "after this completion's increment" and a trailing comment "any full (non-304) 2xx success resets..." but never stated the increment/reset as normative steps; [T-2] named the field without the rule. The §4 pseudocode now increments `urls.consecutive_unchanged` by 1 on an UNCHANGED outcome (post-increment `k`) and resets it to 0 on a full (non-304) 2xx SUCCESS outcome (multiplier back to base_interval (k=0, multiplier=1)), both committed by [T-2]. [DOC-11 §3] T-2 now states the same increment/reset rule inline.
- **[DOC-12 §3] "gate-passing candidate" was ambiguous relative to gate (e).** The wait condition limits to gates (a)–(d) and the pseudocode checks (e) after selection; the pick line now says "gate-passing (a–d) candidate" to make the (e)-excluded scope explicit.

### Acceptance-criteria / hygiene

- **No new AC IDs.** Existing AC-139/AC-155/AC-072/AC-135 continue to pin the consecutive_unchanged and recrawl behavior; the fixes make the normative text match the behavior those criteria already assert. All twenty `version:` frontmatter fields and SUMMARY.md move to 1.58.0.

### Deliberately not changed

- No landing, gate, transition, attribution, or numeric outcome changed for any previously-defined case: the FR-003 fix supplies the missing initial `due_at_mono` value already implied by [FR-010] candidacy and every existing seed-fetch scenario; the §4/T-2 change states the increment/reset already required by [DOC-11 §1], [AC-139] and [AC-155]; the gate-passing wording change names the existing a–d scope.

## 1.57.0 — 2026-12-31 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[DOC-08 §2.3], [DOC-02] `DEC-007` and [AC-110] stated "No page fetches to that Host while deferred" without the initial `/robots.txt` exemption.** [DOC-08 §3(a)], [FR-011(d)] and [FR-030] implicitly allow an initial fetch whose normalized path is exactly `/robots.txt` even while the Host is INITIAL or DEFERRED, with no applicable [R-054] send-time verdict [AC-212]; a literal reading of §2.3 suppressed the very fetch that can bootstrap the Host's rules, deadlocking recovery from deferral. All three restatements now carry the initial-fetch carve-out and reaffirm that recrawl re-checks ([DOC-08 §3](c)) and redirect hop targets ([DOC-08 §3](b)/[R-131]) remain gated. New [AC-226] pins it.
- **[DOC-08 §2.3]'s `2xx` bullet pointed a `Content-Encoding` decode failure at "the next bullet ⇒ UNKNOWN".** The immediately following bullet is `4xx` (authoritative allow-all), while UNKNOWN/deferral is the later `5xx` / network-error / body-decode-failure bullet; a literal pointer parsed undecodable bytes as an empty allow-all rule set — a fail-open robots violation [DEC-007], [NFR-013]. The bullet now names the later `5xx` bullet and excludes the `4xx` bullet. New [AC-227] pins it.
- **[AC-186]'s opening clause attributed [CFG-024] to host-level dynamic backoff.** [DOC-08 §4] and [AC-186](a) specify `min([CFG-022] × [CFG-023]^(cf−1), [CFG-035])` with **no jitter**; [CFG-024] jitters only the per-URL retry delay of [DOC-13 §3]. The clause now scopes [CFG-022]/[CFG-023]/[CFG-035] (no [CFG-024]) to host-level backoff and [CFG-022]/[CFG-023]/[CFG-024] to per-URL retry backoff. New [AC-228] pins it.
- **[DOC-12 §3]'s normative dispatch-loop pseudocode omitted the due-time promotions, [R-103] sweep and [R-212] global-unit check, and mislabeled gate (b) as per-Host.** An implementer following the pseudocode literally would never run the ST-150→ST-100/ST-140→ST-100 promotions [DOC-12 §1] or the robots-unknown sweep [R-103], and would apply the global cap [CFG-010] per Host. The pseudocode now enumerates all three loop steps and labels (a)/(c) as per-Host, (b) as the global-unit cap, and (d) as the robots gate. New [AC-229] pins it.

### Unambiguity / completeness / efficiency fixes

- **[DOC-11 §1] `urls.last_error_class` narrowed the RETRYABLE-upsert class to "onto a pre-existing record".** [R-062], [DOC-07 §2], [T-2] and [AC-061(a)]/[AC-061(d)] apply "Failure upserts set `last_error_class` to the outcome's class" to newly created ST-150 targets as well. The comment now names both created and pre-existing target records. New [AC-230] pins it.
- **[DOC-16 §3] "URLs per page" caps row contradicted its own `outlinks` cap.** "Every candidate is extracted and recorded" sat beside "recorded outlink list likewise capped [DOC-10 §3]"; the row now states extraction is uncapped while the recorded `outlinks` artifact list is capped at 1000/page and ingestion at 1000 [R-159], setting `truncated=true` [AC-231] on overflow.
- **[DOC-08 §2.3] [R-103] and [AC-027]'s "are excluded by the next evaluation, not only those already gated at the threshold expiry" was ambiguous.** The passive "excluded" could be read as excluded *from* the sweep, or as a one-shot pass at threshold expiry. Both now state the continuous sweep explicitly: every gated ST-100/ST-150 record on the Host — including records entering a gated state after the threshold first passed — moves to ST-190/`ROBOTS_UNKNOWN_TIMEOUT` with both timers cleared [DOC-07 §2]. New [AC-232] pins it.
- **[DOC-15 §1] `robots_queries_total` did not state what it counts.** The row now pins one increment per committed robots.txt acquisition verdict (ALLOW/DISALLOW/UNKNOWN), not per coalesced gate query [R-105] and not per page fetch, giving an unambiguous operator-facing measure of robots-exchange volume [DOC-08 §2.2]. New [AC-233] pins it.
- **Hygiene.** [DOC-08 §2.3]'s `2xx` bullet now cites RFC 9309 §2.2.2 for error-tolerant parsing rather than [NFR-014] (which enumerates the deliberate deviations); the `5xx` bullet's "a final status ... (`1xx`, ...)" now treats an interim-only `1xx` stream separately from final statuses [DOC-09 §4]; [DOC-12 §3]'s prose cites [FR-030]/[R-103]/[R-105] for selection-time UNKNOWN deferral rather than the distinct send-time path [R-054]; [DOC-07 §2]'s ST-150→ST-100 edge capitalisation typo fixed.

### Acceptance-criteria / counts hygiene

- **[AC-226]–[AC-233]** added (224 defined criteria, 222 live; 001–233 minus the nine retired-and-absent numbers); the header numbering note, [AC-144]'s count, README (65 test files, Operations band AC-050–AC-233), all twenty `version:` frontmatter fields and SUMMARY.md move to 1.57.0; the `tests/` guard suite adds `test_v157_review_guards.py` (207 tests total).

### Deliberately not changed

- No landing, gate, transition, attribution, or numeric outcome changed for any previously-defined case: the [AC-226] fixes restate [DOC-08 §3(a)]/[FR-011(d)]/[FR-030]/[AC-212]; [AC-227] corrects a bullet pointer to the unchanged UNKNOWN/deferral verdict; [AC-228] removes [CFG-024] from host-level backoff where [DOC-08 §4] never applied it; [AC-229] makes the [DOC-12 §3] pseudocode enumerate rules already normative in [DOC-12 §1], [R-103] and [R-212]; [AC-230] widens a schema comment to match [R-062]/[T-2]; [AC-231] reconciles the caps row with [DOC-10 §3]; [AC-232] clarifies [R-103]'s continuous sweep; [AC-233] pins the counting unit of an existing metric.

## 1.56.0 — 2026-12-30 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[DOC-12 §3] dispatch-loop prose restated the `/robots.txt` exemption without its initial-fetch scope.** The prose after the pseudocode said a due record whose normalized path is exactly `/robots.txt` is gate-passing at selection regardless of verdict, with no initial-fetch qualifier — contradicting [DOC-08] §3(a)/(c), [FR-011(d)] and [AC-212], under which a recrawl eligibility re-check of that URL is gated and a DISALLOW verdict moves it ST-100→ST-190/`ROBOTS_DISALLOW` [FR-031]. The prose now scopes the exemption to an initial fetch and states the recrawl gate. New [AC-216] pins it.
- **[AC-036] enumeration of unit-releasing exits was a mis-pasted `next_attempt_mono`-clearing list.** It cited the [R-103] robots-unknown sweep (moves only ST-100/ST-150 records), an [R-062] upsert landing on a record outside those states, and an operator DEAD reset (ST-180→ST-100) as transitions out of {ST-110, ST-120} that release `hosts.inflight` units — none touches those states or holds a unit — and called ST-110/ST-120→ST-150 a "promotion" citing [DOC-07 §1] instead of §2. AC-036 now lists the actual exits [R-051]/[DOC-07 §2] defines (to ST-100 via [T-5]'s UNKNOWN compensation, ST-130 on success, ST-150 on retryable failure or crash reclassification, ST-180 on permanent/budget-exhausted or crash-exhausted outcome, and ST-190 on the send-time robots DISALLOW, with the [R-051] robots-acquisition await exception) and states those non-touching transitions release no units. New [AC-217] pins it.
- **[AC-126] fixture sequence described a non-existent second ST-150 promotion.** With 2 ST-100 + 1 ST-150 enqueued, the sole ST-150 retry succeeds and one ST-100 dispatch succeeds (successes(D)=2); the remaining record is an **ST-100** record (no ST-150 remains). The criterion said the remaining record was "first promoted ST-150→ST-100 on backoff elapsed" (copied from [AC-079]'s all-ST-150 fixture) and compressed the first retry as "progressing ST-150→ST-130→ST-140", a path that exists only via an [R-062] upsert. Restated: the ST-150 retry is promoted then dispatched/completed, and the remaining ST-100 record is excluded ST-100→ST-190/`CAP_REACHED` at dispatch selection. New [AC-218] pins it.
- **[DOC-09 §4] transport-failure row claimed `content_type` null on the "FetchResult/fetch_events row".** The [DOC-11 §1] `fetch_events` schema has no `content_type` column. The row now states `http_status` is null on the FetchResult and its `fetch_events` row for pre-response failures, and `content_type` is null on the FetchResult (the `fetch_events` schema carries no `content_type` column). New [AC-219] pins it.
- **[DOC-06 §1] [R-001] accepted scheme ∈ {http, https} regardless of [CFG-003].** [FR-002] rejects a seed whose scheme ∉ allowed schemes and [V-6] permits a non-empty subset, but R-001's literal set accepted a discovered `http://` link even when [CFG-003]=[https] (contradicting [R-130]'s "disallowed scheme" unacceptability). R-001 now references the configured allowed schemes [CFG-003] (default admits both). New [AC-220] pins it.

### Unambiguity / completeness fixes

- **[DOC-14] `CFG-006` row's upsert exemption was unscoped.** The row's bare "a redirect final-target upsert [R-062] is exempt" read as a permanent exemption from the per-domain count, contradicting [FR-005]'s count-on-successful-completion rule. The row now scopes the exemption to the creation-point enqueue/dispatch checks, states it counts toward successes(D) upon successful chain completion, and keeps "may transiently exceed … by chains already in flight". New [AC-221] pins it.
- **[DOC-15 §1] [R-240] counter monotonicity contradicted [DOC-15 §4].** R-240 said "Counters are monotonic" unconditionally while §4 says process-level counters reset on restart. R-240 now scopes monotonicity within a Run and cites the restart reset. New [AC-222] pins it.
- **[DOC-09 §4]/[DOC-13 §1] ERR-010 and ERR-018 hop rows omitted the refused-hop / no-target-record clauses their siblings carry.** The §4 ERR-010 row lacked both `redirect_chain` [R-133] and no-URL-Record [R-062] clauses; the §4 ERR-018 row lacked [R-062]; the taxonomy ERR-010 row lacked both and the taxonomy ERR-018 row lacked [R-062]. All now state the refused hop is recorded (where absent) and no URL Record is created for the unfetched target; [AC-017], [AC-070] and [AC-123(b)] carry the same clauses. New [AC-223] pins it.
- **[DOC-07 §4] [R-062] left two creation defaults implicit.** The newly created target record's `attempts` (= 0, schema default; the upsert never modifies it) and `priority` (= 500, schema default — the [DOC-12 §2] formula runs only at initial ST-100 creation and [R-201] points, and ST-150→ST-100 preserves priority) are now stated; [FR-013]'s "defensive fallback" parenthetical is reworded to name the same fallback case. New [AC-224] pins it.
- **[DOC-11 §1]/[FR-042] `raw_first_seen` had no ingestion writer rule.** The schema comment said only "first raw form observed". It now defines the pre-normalization absolute input — the seed string as supplied, or a discovered link's resolved absolute reference after [R-020]/[R-021] resolution and before normalization [FR-042]; for a [R-062] upsert-created target the final `Location` after §5 resolution; creation-time only. New [AC-225] pins it.
- **Hygiene.** [DOC-01]'s success-criteria line claimed every retired criterion is "retained as tombstones" (only AC-078/AC-165 have tombstone lines; the others are documented in the numbering note); [DOC-06]'s R-004–R-009 parenthetical listed only R-001–R-003, R-010, R-011 as the document's R-0xx rules, omitting R-020–R-021, R-030–R-032 and R-040–R-043; the glossary's Fetch-cycle usage list omitted [T-4] and [AC-141]; the [CFG-015] row's `[DOC-03 §Deployment]` non-numeric section reference (the heading is "Deployment model") and its "no upper bound beyond the range maximum" wording were corrected.

### Acceptance-criteria / counts hygiene

- **[AC-216]–[AC-225]** added (216 defined criteria, 214 live; 001–225 minus the nine retired-and-absent numbers); the header numbering note records them; README 63→64 files and Operations band AC-050–AC-225; all twenty `version:` frontmatter fields and the KB version move to 1.56.0; SUMMARY.md refreshed.

### Deliberately not changed

- No landing, gate, transition, attribution, or numeric outcome changed for any previously-defined case: the [DOC-12 §3] fix restates [DOC-08] §3(a)/(c) scope; AC-036/AC-126 correct erroneous enumeration/fixture text; the [DOC-09 §4] `content_type` fix removes a non-existent column mention ([DOC-11 §1]); [R-001] narrows acceptance to the configured allowed schemes already required by [FR-002]/[V-6]; the CFG-006 and R-240 fixes restate [FR-005] and [DOC-15 §4]; the ERR-010/ERR-018 rows add clauses [R-062]/[R-133] already state; R-062/FR-013 and `raw_first_seen` make existing schema defaults and the [R-062]/[FR-042] notion explicit; the hygiene items are wording/citation corrections.

## 1.55.0 — 2026-12-30 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[DOC-09 §5] [R-141] counted a `304` `Content-Length` as a mismatch.** The rule compared `Content-Length` against the wire body bytes received; a `304 Not Modified` legitimately carries the selected representation's length (RFC 9110 §8.6) while its body is empty, so a literal implementation incremented `content_length_mismatch_total` on every validator-carrying `304`. `304`s are now exempt from the comparison (the header describes the selected representation, not a received body; no metric source), and the [DOC-15 §1] metric row carries the same carve-out. New [AC-205] pins it.
- **[DOC-09 §3] [R-133], [DOC-13 §1] `ERR-011`, [AC-056(b)] stored/logged userinfo from an unacceptable redirect target.** The recorded resolved-URL-string fallback for a non-http(s)/userinfo target was persisted verbatim to `fetch_events.redirect_chain` (and loggable), contradicting [R-002]'s and security-level [R-320]'s "credentials MUST never be logged or stored". The recorded string now has its userinfo component stripped (`https://user:pass@host/x` records as `https://host/x`), with [R-320] naming the fallback site. New [AC-206] pins it.
- **[DOC-06 §2] step 4 split one resource across non-default-port spellings.** Port comparison was numeric only for default-port removal; a retained non-default port kept its raw text, so `https://h:0444/` and `https://h:444/` were two URL Identities (and two Host keys) although the Host/`host_key` effective port is one. A retained non-default port is now rendered in canonical decimal (leading zeros stripped). New [AC-207] pins it.
- **[DOC-06 §2] step 8 left the empty query undefined.** A trailing `?` with no query characters had no normalization rule (RFC 3986 recompositions differ on emitting the delimiter), so equivalent inputs could yield different identities across implementations. An empty query is now removed (`https://example.com/p?` normalizes to `https://example.com/p`), and [R-101]'s "when a query is present" / [§5] filter 2 operate on a non-empty query string. New [AC-208] pins it.
- **[DOC-07 §4] [R-062] and [AC-061(b)] overstated the ST-150 invariant.** "No ST-150 record ever holds `attempts` ≥ [CFG-020] or a NULL timer" contradicted [DOC-12 §1]'s explicit between-Run case: when [CFG-020] is lowered between Runs, an existing ST-150 record holds `attempts` ≥ [CFG-020] until promotion lands it ST-180 via the defensive edge [DOC-07 §2]. Both now scope the invariant to the ST-150 landings [R-062] produces (within a Run), matching [DOC-12 §1]. New [AC-209] pins it.
- **[DOC-16 §2] [R-402] / [DOC-13 §1] `ERR-004` / [DOC-08 §2.2] left a robots-exchange redirect-hop SSRF refusal half-specified.** [R-402] required marking "the source URL Record" ST-180 — impossible for a robots.txt exchange, which [DOC-08 §2.2]–§2.3 abort to UNKNOWN/deferral with no URL Record — and no site stated whether the referring Host is flagged `suspicious=true` when the blocked hop belongs to a robots exchange. The rules now carry the carve-out: the exchange aborts to UNKNOWN/deferral (no ST-180, no FetchResult), the referring Host is flagged `suspicious=true`, and an initial-hop block flags none. New [AC-213] pins it.
- **[DOC-16 §3] resource-caps table omitted the robots-exchange carve-outs.** The payload-size row read "abort mid-stream, discard partial [FR-023]" and the header-size row "reject beyond, ERR-016", while [DOC-08 §2.2]–§2.3 and the ERR-007/ERR-016 rows make an over-cap robots body truncate to `min([CFG-016], 500 KiB)` (never ERR-007) and a robots header-cap failure UNKNOWN/deferral (never a page ERR-016). Both rows now carry their carve-outs. New [AC-214] pins it.

### Unambiguity / completeness fixes

- **[DOC-08 §3](a), [FR-011(d)], [FR-030], [DOC-12 §3] dispatch loop, [AC-192] `/robots.txt` exemption scope drift.** [DOC-08 §3](a) scopes the exemption to the initial fetch ("this exemption applies at (a) only"), so a recrawl re-check ([DOC-08 §3](c)) gates `/robots.txt` — but the [DOC-04] summaries and AC-192 said "a fetch" without the initial-fetch qualifier, and none stated that the [R-054] send-time re-check has no applicable verdict for the exempt fetch (it is dispatched without one, so re-checking it could deadlock the bootstrap). All restatements now carry the initial-fetch scope, the recrawl-gated rule and the no-applicable-verdict clause. New [AC-212] pins it.
- **[DOC-14] `CFG-021` row omitted the general rediscovery-refresh behavior.** [FR-051] re-admits **any** rediscovered ST-140 record when [CFG-021]=true (with `due_at_mono := now`, `attempts := 0`, priority recomputed); the row described only the no-store re-admission, so a literal row reader would apply refresh only to no-store records. The row now states the general rule, including the no-store case and the disabled behavior. New [AC-210] pins it.
- **[DOC-11 §1] `pages` primary-key comment was wrong and incomplete.** It said "a URL is fetched at most once per attempt cycle" (retries are multiple fetches; at most one **pages row** is written, on SUCCESS/UNCHANGED) and named only a rediscovery refresh among same-run upserts — a same-run recrawl-due promotion, operator DEAD reset, or [R-062] upsert onto a same-run target row also replaces the `(url_identity, run_id)` row. The comment now states the row rule and all same-run upsert paths. New [AC-211] pins it.
- **[DOC-14] `CFG-001` seeds row omitted [CFG-029] and mis-cited the trap-filter landing home.** Seed ingestion applies the [CFG-029] param blocklist as well as the listed filters; trap-filter ST-190 reasons are [DOC-06 §5]/[FR-003] (FR-004 for seeds is only the [V-4] startup abort), and the row now says config seeds are never ST-190/`OUT_OF_SCOPE` (runtime [V-4] seeds follow [FR-006]). New [AC-215] pins it.

### Acceptance-criteria / hygiene fixes

- **[AC-125] mis-cited [DOC-06 §2] step 3** for the path-shape counter rebuild — the counter and [R-042] live in [DOC-06 §5] filter 3 (step 3 is IPv6 canonicalization).
- **[SUMMARY.md]** error-taxonomy item said "All 32 error classes (ERR-001→ERR-019)" — ERR-001–ERR-019 is 19 classes.
- **[DOC-07 §2]** ST-150→ST-180 edge parenthetical called itself "defensive" and "live, not defensive" in the same sentence (and left the parenthesis unclosed); restated as unreachable within a Run and live when [CFG-020] is lowered between Runs.
- **Counts:** [AC-205]–[AC-215] added (206 defined criteria, 204 live; 001–215 minus the nine retired-and-absent numbers); the header numbering note records them; README 62→63 files and Operations band AC-050–AC-215; spec/README `last-updated` 2026-12-30; all twenty `version:` frontmatter fields and the KB version move to 1.55.0; SUMMARY.md refreshed.

### Deliberately not changed

- No landing, gate, transition, default, or numeric outcome changed for any previously-defined case: the R-141 fix only stops a spurious metric on a legitimate `304`; the R-133/ERR-011/AC-056(b) fix strips credentials per an already-binding security rule ([R-320]); the step-4/step-8 fixes pin exactly one canonical form for spellings the algorithm left undefined; the R-062/AC-061(b) fix restates [DOC-12 §1]'s own qualified invariant; the CFG-021/CFG-001/pages-comment/DOC-16-table/robots-exemption/R-402 fixes restate contracts their normative homes ([FR-051], [DOC-06 §5], [R-133], [DOC-08 §2.2], [R-402]) already state; the AC-125, SUMMARY and DOC-07 wording fixes are citation/count/wording corrections.

## 1.54.0 — 2026-12-30 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[DOC-13 §1] `ERR-018` row denied a robots-exchange abort that [DOC-08 §2.2] mandates.** The row stated "no ERR-018 arises from a robots exchange", but §2.2 lists "an [ERR-018] hop-wait abort" among a robots fetch's terminal outcomes (the exchange's own redirect hop is a redirect-hop send) and [DOC-09 §4] scope rule (4) lists an "ERR-018-terminated chain" as an UNKNOWN/deferral outcome. The row now qualifies the claim: the exchange's initial/revalidation send never aborts, while its redirect hop's over-[CFG-035] wait aborts the exchange (Host → UNKNOWN/deferral, no FetchResult or URL landing), keeping the page-fetch landing intact. New [AC-198] pins the partition.
- **[DOC-06 §1] [R-003] IDNA processing mislabelled.** The rule called the ß→`ss` mapping "**non-transitional** processing", but under UTS-46 non-transitional processing retains ß (punycode `xn--zca`); the ß→`ss` mapping is the **transitional** deviation-character mapping. The rule now names UTS-46 transitional processing + IDNA2008 label validation, keeping the pinned `ss` mapping. New [AC-199] pins it.
- **[DOC-14] [V-3] ECMAScript number example wrong.** `Number::toString(1e-6)` is `0.000001` — ECMAScript switches to exponential notation only below 10⁻⁶ (`1e-7`) and at/above 10²¹ (`1e+21`), not at 10⁻⁶ as the "`1e-06` not `0.000001` for 10⁻⁶" example claimed. The example is corrected, and the still-unpinned string escaping (literal UTF-8 vs `\uXXXX`) is closed by pinning ECMAScript `JSON.stringify` escaping, so the "one validated value, one byte form" claim holds for strings and numbers alike. New [AC-200] pins both.
- **[DOC-16 §2] [R-400] wrong registry RFC.** "IPv6: RFC 6890/9204" cited RFC 9204, which is QPACK (HTTP/3 field compression); the IANA special-purpose registries are updated by RFC 8190 (both IPv4 and IPv6). Citation corrected. New [AC-201] pins it.
- **[DOC-06 §2] step 3 misquoted RFC 5952 §5.** The parenthetical claimed RFC 5952 §5 recommends against mixed notation; §5 actually permits — and for IPv4-mapped well-known prefixes recommends — mixed notation (its example is `::ffff:192.0.2.1`). The all-hex expansion is now stated as this KB's canonicalization choice, not an RFC 5952 requirement. New [AC-202] pins it.

### Unambiguity fixes

- **[DOC-07 §3] [R-050] and [DOC-03] C2 vs [DOC-12 §1] promotions.** R-050 said "Only ST-100 records are visible to the Scheduler", while [DOC-12 §1]/[R-211] have the scheduling loop read ST-140 and ST-150 due times for promotions and wake targets; C2's candidacy line (`due_at_mono ≤ now`) likewise omitted the ST-100 state and non-NULL qualifiers. R-050 now scopes visibility to dispatch selection and names the promotion reads, and C2 states `state = ST-100` with non-NULL `due_at_mono ≤ now`. New [AC-203] pins both.
- **[DOC-07 §4] [R-062] yes-once budget summary dropped its own dual guard.** The paragraph's closing parenthetical "(budget check: if `attempts` < [CFG-020] → ST-150 with backoff, else ST-180)" omitted the source-side guard its earlier sentence states (ST-150 only when the source itself landed ST-150 with a non-NULL timer to mirror). Restated with the dual guard. New [AC-204] pins it.

### Acceptance-criteria fixes ([DOC-17])

- **[AC-198]–[AC-204]** added (see above); the header numbering note records them.
- **[AC-144] count.** 195 defined criteria (001–204 minus the nine retired-and-absent numbers; the AC-078/AC-165 tombstone lines are defined lines, counted).

### Hygiene

- README test-suite count 61→62 files (new v1.54.0 guard file); Operations band AC-050–AC-204. All twenty `version:` frontmatter fields and the KB version move from 1.53.0 to 1.54.0.
- **[SUMMARY.md]** AC-count parenthetical corrected ("1-197 minus 9 documented retirements: 37-39, 44-49, 78, 165" listed eleven numbers and counted the two tombstone lines as subtracted); summary refreshed for 1.54.0.

### Deliberately not changed

- No landing, gate, transition, attribution, or numeric outcome changed for any previously-defined case: the [R-003] fix corrects the processing label while keeping the pinned ß→`ss` mapping; the [V-3] fix corrects the example to ECMAScript's actual rendering (the named standard is unchanged) and pins string escaping; the [R-400] and RFC 5952 §5 fixes are citation corrections; the ERR-018, R-050/C2 and R-062 fixes restate contracts their own normative homes ([DOC-08 §2.2], [DOC-12 §1], [R-062]'s dual-guard sentence) already state.

## 1.53.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness / unambiguity fixes

- **[DOC-09 §4] `304` row omitted the [R-144] refetch's ERR-018 abort.** The row stated only two refetch outcomes (UNCHANGED-success and double-304 PERMANENT/`ERR-014`), while [R-144] additionally aborts the attempt RETRYABLE/`ERR-018` when the refetch's politeness wait would exceed [CFG-035]. The row now states the abort with its budget-conditioned landing (own-Host window floor within budget, ST-180 at exhaustion), and [DOC-13 §3]'s floor clause defines `target_host` for this producer — the refetched URL's own Host, there being no hop target. New [AC-195] pins the partition. No refetch outcome changed for any previously-defined case: the abort was always governed by [R-144] and [DOC-13 §3]; the classification table now says so at the row that classifies `304`s.
- **[DOC-09 §4] loop/cap row was the only classification row silent on host-counter treatment.** Every sibling row states whether `consecutive_failures` moves; the `3xx non-followable (loop/cap/out-of-scope)` row stated the class, landing and gate precedence but no counter disposition, forcing an implementer to invent it (and an increment-on-refusal reading perturbs the responding Host's dynamic backoff from an outcome [R-112] reserves to its closed retryable set). The row now states the counter is left unchanged (the PERMANENT outcome) [R-112], no URL Record is created for the unfetched target [R-062], and the refused hop is recorded in `redirect_chain` [R-133]. New [AC-196] pins it.
- **`frontier_size` gauge and `v_frontier` view counted all ST-100, not the dispatch-candidate set.** [DOC-15 §1] defined the gauge as "count ST-100" and [DOC-11 §4] the view as "urls where state=ST-100", while [DOC-12 §1] candidacy requires non-NULL `due_at_mono ≤ now` and the glossary's Frontier is the pending-fetch set. Both now count due candidates [FR-010]. The counts coincide today only because every current ST-100 entry path installs `due_at_mono ≤ now`; the definitions are pinned so they cannot silently diverge (e.g. if a future staging state appears). New [AC-197] pins the partition.
- **[DOC-16 §3] URLs-per-page cap mislabelled.** The security caps table called the [R-159] bound "1000 extracted", implying extraction is capped at 1000, while [DOC-10 §2]/[DOC-10 §3] extract and record every candidate and cap only how many proceed to ingestion (overflow dropped unrecorded, `truncated=true`). The row now reads "1000 proceeding to ingestion" and states extraction itself is uncapped. The `outlinks` recorded-list cap (also 1000/page, [DOC-10 §3]) is unchanged and was always stated separately in the same row.

### Acceptance-criteria fixes ([DOC-17])

- **[AC-195]–[AC-197]** added (see above); the header numbering note records them.
- **[AC-144] count.** 188 defined criteria (001–197 minus the nine retired-and-absent numbers; the AC-078/AC-165 tombstone lines are defined lines, counted).

### Hygiene

- README test-suite count 60→61 files (new v1.53.0 guard file); Operations band AC-050–AC-197. All twenty `version:` frontmatter fields and the KB version move from 1.52.0 to 1.53.0.

### Deliberately not changed

- No landing, gate, transition, attribution, or numeric outcome changed for any previously-defined case: each fix restates at its summary site a contract its normative home ([R-144]/[DOC-13 §3], [R-112]/[R-062]/[R-133], [DOC-12 §1] candidacy, [DOC-10 §2] R-159) already stated. Two candidate findings were investigated and rejected on the evidence: the §3 ERR-018 floor clause's silence on the refetch producer is now closed by defining `target_host` there rather than by per-row restatement in [DOC-13 §1] (whose ERR-018 row already states the refetch producer and landing, [AC-182]); and [DOC-16 §3]'s "1000 extracted" is a label defect only — [R-159] and the §3 `outlinks` cap were never in conflict, so no cap value moved.

## 1.52.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness / unambiguity fixes

- **[DOC-08 §4] spliced comment in the EffectiveDelay pseudocode.** The `crawl_delay_s` comment block merged two sentences into one garbled tail: "contributes 0, so the [CFG-007] floor governs / would under-wait (5 ≠ 5000)" — the second clause is a fragment whose subject (comparing raw seconds against ms terms) sat three lines above the splice point. The comment now reads as two complete sentences; no formula changed.
- **[DOC-15 §1] `urls_discovered_total` cell carried a duplicated sentence and a stray `.;`.** The "`excluded` and `dropped` are disjoint buckets…" sentence appeared twice in the cell (once closing bucket (c), once at the cell's end), and the (c)→(d) transition read `[AC-098].;`. The trailing duplicate is removed (the (c) statement stands — disjointness is a property of the bucket partition stated where the buckets are defined) and the punctuation is `[AC-098].`. No bucket semantics changed.
- **[AC-138] item (b) attribution variant diverged from [R-112]/[T-2].** The criterion restated the host-counter attribution rule as "the final hop's Host …, or the **source** Host when no response arrived" — but [R-112], [T-2] and both [DOC-11 §1] schema comments say **the requesting Host** when no response arrived. For a multi-hop chain whose final hop times out, "source Host" (the original identity's Host, whose request completed long before) and "requesting Host" (the final hop's Host) are different hosts, so a literal [AC-138] item (b) implementation increments the wrong counter. (b) now states the requesting-Host rule; new [AC-193] pins the partition. No attribution outcome changed for single-fetch attempts.
- **[NFR-002] "selection already implies due-and-gated" overstatement.** The latency parenthetical claimed selection implies the candidate is already gated, but the [DOC-12 §3] loop evaluates gate (e) (and decides DISALLOW exclusions) *after* selection — that evaluation is part of the decision latency the NFR bounds. The parenthetical now measures the selection-to-commit evaluation including gate (e); no bound changed.
- **[CFG-027] row blob clause.** "Referenced content blobs are retained" read as a blanket retention rule, omitting [DOC-11 §6]'s mandatory same-sweep collection of blobs/artifacts left unreferenced by the `pages` deletions. The row now states the collection contract; new [AC-194] pins it. No retention outcome changed.
- **[DOC-11 §1] `pages` primary-key comment.** "Fetched at most once per recrawl cycle" was unqualified, although a same-run rediscovery refresh ([CFG-021]=true, [FR-051]) refetches and upserts the row — the comment's own next clause says so. Restated per attempt cycle, matching [NFR-004] item (c).

### Acceptance-criteria fixes ([DOC-17])

- **[AC-193]–[AC-194]** added (see above); the header numbering note records them.
- **[AC-144] count.** 185 defined criteria (001–194 minus the eleven retired numbers; AC-165/AC-078 tombstones counted as defined; 183 live).

### Hygiene

- README test-suite count 59→60 files (new v1.52.0 guard file); Operations band AC-050–AC-194. All twenty `version:` frontmatter fields and the KB version move from 1.51.0 to 1.52.0.

### Deliberately not changed

- No landing, gate, transition, attribution (for any previously-defined case), or numeric outcome changed: the [AC-138] item (b) restatement aligns the criterion with the rule [R-112]/[T-2] already stated (single-fetch and same-host timeouts attribute identically under both wordings); the [CFG-027] clause restates [DOC-11 §6]'s already-mandatory collection. Two candidate findings were investigated and rejected on the evidence: an ERR-018 hop abort never reaches the [R-062] upsert path (the hop was never sent, and [R-062] applies only when the final request was actually sent), so no ERR-018 timer mirror exists to pin; and every ST-100 entry path installs `due_at_mono ≤ now`, so `frontier_size`/`v_frontier` ("count ST-100") already equal the candidacy count.

## 1.51.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness / unambiguity fixes

- **[DOC-09 §4] scope-rule numbering was out of order.** The preamble presented its four scope rules as (1), (4), (2), (3) — the robots-exchange rule (4), added in v1.49.0, was spliced between rules (1) and (2) instead of appended after (3). Rule (4) (robots.txt exchanges are not page fetches: every non-status terminal outcome ⇒ UNKNOWN/deferral with no FetchResult and no URL landing) now follows rule (3); no rule text changed. New [AC-191] pins the numeric presentation order.
- **[FR-011(d)] / [FR-030] dropped the `/robots.txt` exemption.** [DOC-08] §3(a) declares a fetch whose normalized path is exactly `/robots.txt` (query disregarded) implicitly allowed, fetched without a robots verdict at dispatch selection — but the [DOC-04] summaries stated the gate and the INITIAL-defer rule unconditionally ("robots gate = ALLOW … [DOC-08 §3]"; "UNKNOWN ⇒ defer, never fetch"), so a literal [DOC-04] implementation excluded or forever-deferred the exempt fetch. Gate (d) and [FR-030] now carry the carve-out, and the exemption is scoped to dispatch selection only (a redirect hop target to `/robots.txt` remains gated [R-131]). The [DOC-12 §3] dispatch-loop pseudocode and its prose carry the same exemption. New [AC-192] pins the partition. This is the same residual-summary defect [AC-142]/[AC-143] corrected in [FR-031]/[FR-004], left in the `[FR-011] gate (d)`/[FR-030] summaries.

### Acceptance-criteria fixes ([DOC-17])

- **[AC-191]–[AC-192]** added (see above); the header numbering note records them.
- **[AC-144] count.** 183 defined criteria (001–192 minus the eleven retired numbers; AC-165/AC-078 tombstones counted as defined; 181 live).

### Hygiene

- README Operations band AC-050–AC-190 → AC-050–AC-192. All twenty `version:` frontmatter fields and the KB version move from 1.50.0 to 1.51.0.

### Deliberately not changed

- No landing, gate, transition, or numeric outcome changed for any previously-defined case: the §4 reorder is presentational (rule (4)'s text is verbatim); the `/robots.txt` carve-outs restate [DOC-08] §3(a)'s already-normative exemption at the summaries that had dropped it.

## 1.50.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[R-111] host window could move backward ([DOC-08 §4]).** The assignment `next_allowed_fetch_at_mono = max(computed, now + 1000 × Retry-After)` anchored `computed` at dispatch time. With [CFG-009] > 1 a later dispatch can advance the window past this request's `computed` before its 429/503 completes; the bare assignment then moved `next_allowed_fetch_at_mono` backward under that later dispatch's start-to-start spacing, violating [R-110]. The formula now carries the current window as an operand: `max(current next_allowed_fetch_at_mono(h), computed, now + 1000 × Retry-After)` — the window is monotonic, and the single-advance semantics the v1.48.0 pass pinned are unchanged.
- **[DOC-12 §1] ST-150 promotion's "which always holds" was false.** It asserted `attempts < [CFG-020]` always holds because §3 evaluates the budget at failure time — but [CFG-020] lowered between Runs leaves an ST-150 record with `attempts ≥ [CFG-020]` ([CFG-020] row), which the promotion condition then stranded forever ([R-211] wakes on its timer indefinitely) while the defensive ST-150→ST-180 edge presupposed a landing. §1 now states the else-branch: such a record lands ST-180 via the defensive edge at promotion time, retaining `last_error_class` and clearing `next_attempt_mono`.
- **[DOC-07 §1] ST-150 gloss `attempts ≥ 1` blanket.** [R-103] sweeps ST-150 records, but a record landed in ST-150 by a redirect final-target upsert [R-062] (which never modifies the target's `attempts`) may hold `attempts=0`. The gloss now qualifies the ordinary case and states the sweep covers upsert-landed ST-150 records identically.
- **[DOC-06 §2] step 3 embedded-IPv4 IPv6 tails.** RFC 3986 literals may end in a dotted-quad tail (`[::ffff:127.0.0.1]`); the field-suppression/compression rules did not decide retain-vs-expand, so two conformant implementations could split one literal's identity. The tail is now expanded to its two 16-bit hex fields before suppression/compression (RFC 5952 §5), so `[::ffff:127.0.0.1]` ≡ `[::ffff:7f00:1]`.

### Unambiguity / determinism fixes

- **Deterministic jitter draw pinned ([DOC-12 §4], [DOC-13 §3], [DOC-07 §4] [R-060], [CFG-024]).** `hash(url_identity, …)` named no function, input encoding, or extraction, while [NFR-006]/[DOC-12 §6]/[V-3] claim cross-implementation reproducibility of the seeded draws. The draw is now normative: SHA-256 over `seed1 || 0x00 || seed2` (UTF-8; `seed2` = decimal attempt or lowercase hex `config_hash`), first 8 bytes big-endian as `v`, `U = 2·(v/2⁶⁴) − 1` ∈ [−1, +1). All four former `hash(…)` mentions now cite the pinned draw.
- **[V-3] number rendering pinned ([DOC-14]).** "Shortest round-trip decimal form" left `1e-06` vs `0.000001` and integer-valued floats (`2.0` vs `2`) implementation-defined, yet `config_hash` seeds recrawl jitter. Rendering is now ECMAScript `Number::toString` — one validated value, one byte form.
- **[DOC-10] extraction determinism.** [R-154] deduplication now keeps the first occurrence in document order (its `anchor_text`/`nofollow` survive); `meta_refresh` (artifact and §2 discovery alike) is the first directive with a parsable `url=`, an unparseable delay counts as no delay, and later refresh directives yield no candidates; the serialization-cap tail-truncation now states its unit (code points; entries for lists), minimal-removal semantics, and whole-token dropping for `meta_robots` — closing the last [R-157] byte-identical gaps.
- **[DOC-09 §6] FetchResult absent values.** `validators` carried no absent rule (per-field `null` when the validator was absent or no response arrived; stored validators on UNCHANGED) and `payload_size`'s "0 when no payload was received" left received-but-discarded bodies (ERR-007/ERR-008) free between wire/decoded/0 — now 0 whenever no payload was stored.
- **[DOC-11 §1] `urls.updated_at` writer.** The column had no assigning rule, yet the [CFG-043] retention basis falls back to it when `last_seen_at` is NULL. Every `urls` write now sets it (creation and every [T-1]/[T-2]/[T-4]/[T-5]/upsert/rediscovery update).

### Acceptance-criteria fixes ([DOC-17])

- **[AC-022] wrong citation.** The wire-size ERR-007 case cited [FR-024] (decode failures, ERR-013); corrected to [FR-023] — and [FR-024] itself, previously cited by no criterion once the wrong citation is removed, is now cited by [AC-023] (the decode-before-hash case it governs).
- **[AC-189]** pins [FR-012] — previously cited by no criterion (only [NFR-012] substring hits masked the gap): atomic dispatch transaction, kill-between-steps, ceil'd fractional advance.
- **[AC-190]** pins [NFR-008]/[NFR-009]/[NFR-010] — likewise uncited and unwaived (the preamble waived only NFR-001/002/003): POSIX-only portability, per-component fake-transport testability, kill-9 durability of committed transactions.
- **[AC-144] count.** 181 defined criteria (001–190 minus the eleven retired numbers; AC-165/AC-078 tombstones counted as defined; 179 live).

### Glossary / README / hygiene fixes

- **README.** "(66 files" was stale from the moment v1.49.0 deleted the `verify_spec_test.md` mirror (57 test files remained; 58 with this pass's guards) and the sentence still named the deleted companion as a live pin. Count corrected; companion reference removed. The AC band now runs AC-050–AC-190.
- **[DOC-15 §1] `suspicious_hosts` gauge.** "Count of hosts with `suspicious=true`" contradicted [R-402]'s "counts every Host ever flagged in this crawl lineage" after an operator manual clear ([R-240] gauges reflect current truth). Now aligned to the ever-flagged reading.
- **Broken tables (again).** The v1.49.0 single-line-row fix repaired [DOC-05] NFR-004 and [DOC-15] `urls_discovered_total` but left the **terminal-success** row ([DOC-00]) and the `state_transitions_total` row ([DOC-15]) unterminated (no closing `|`). Both closed; `test_table_cell_counts` now sweeps every spec table.
- **Test-suite pins updated:** defined/live counts (179→181 defined, 177→179 live, 001–190), README band, [AC-022] citation leg.

### Deliberately not changed

- No default, range, transition, or landing outcome changed for any previously-defined case: [R-111]'s current-window operand binds only the previously-undefined backward case (a never-larger `Retry-After` still leaves the dispatch-installed window, per "overrides … when larger"); the [DOC-12 §1] else-branch lands the record the defensive edge already presupposed; the jitter draw pins the only extraction consistent with the stated [−1, +1] band; the [R-062]/upsert and once-gate semantics are untouched. All twenty `version:` frontmatter fields and the KB version move from 1.49.0 to 1.50.0.

## 1.49.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[DOC-13 §1] ERR-009 classification.** The Retryable cell read `no` — the PERMANENT value — while its own Notes state the fetch outcome remains SUCCESS with no retry/DEAD landing [AC-168]. The cell now reads `n/a — post-fetch; outcome SUCCESS`, mirroring ERR-010's split-cell treatment of its host-level case.
- **Day-valued retention configs mislabelled seconds-valued ([DOC-08 §2.1], [DOC-11 intro]).** Both inventories listed [CFG-027]/[CFG-033]/[CFG-043] among the seconds-valued knobs converted ×1000 — but all three are **days** ([DOC-14], [NFR-004]). A literal ×1000 conversion retains pages for 90 **seconds** instead of 90 days. Both inventories now list only the true seconds-valued knobs ([CFG-008]/[025]/[040]/[044]/[046]) and state the day-valued three are wall-clock days, never monotonic durations.
- **Retention sweep comparisons ([DOC-11 §6]).** The pages step compared a TEXT RFC 3339 `fetch_ts` against a raw day count (`fetch_ts < now − [CFG-027]`); all three steps now state the same wall-clock formula (`< now − [CFG-0xx]×86400s`), resolving the boundary-operator ambiguity between the strict pages `<` and the prose "older than" of the other two steps; [AC-043] restated to match.
- **`0/1` multiplier reset ([DOC-11 §1], [DOC-12 §4], [AC-155]).** "Multiplier back to base_interval, 0/1" could be read as multiplier = 0 (interval 0); the authoritative formula (`min(2^k, 4)`, k after increment) gives k=0 ⇒ multiplier **1**. All three sites now write "(k=0, multiplier=1)".
- **"ST-190 is terminal" ([DOC-12 §3], [AC-009]).** Contradicted [DOC-07 §2]/[R-062] (ST-190 records are overwritten by redirect final-target upserts) and [DOC-13 §4]'s exit list. All three sites now say ST-190 is scheduling-terminal — leaves candidacy, [R-062] excepted — which is all the termination argument ever needed. The §3 ST-190 landings now also state the timer clears ([DOC-07 §2] exception (1)).
- **ERR-012 had no acceptance criterion.** Added [AC-184] pinning its budget-conditioned ST-150/ST-180 landing and `consecutive_failures` increment [DOC-13 §1], [R-112] — every sibling retryable class already had one.
- **AC-006 transient-exceedance contradiction.** "Exactly two page successes" failed a conforming [R-062]-upsert implementation, which [CFG-006], [FR-005] and [DOC-12 §3] expressly sanction (exceedance "only by chains already in flight"). Qualified accordingly.
- **[AC-051] startup bound.** Now states the [NFR-005] parenthetical it omitted: a retention sweep falling due during startup may add at most one [CFG-046] interval beyond the 60 s.
- **[AC-020] hop counting.** "Stops at hop 5" read as a total-request count; now "follows 5 hops and refuses the 6th `Location`" [R-130].
- **[CFG-015] unbounded range ([DOC-14]).** Every other timeout carries an inclusive max; [CFG-015] had none (V-2 only). Range is now [CFG-014]..86400000.
- **Broken tables ([DOC-05] NFR-004, [DOC-15] `urls_discovered_total`).** Both rows continued onto bare `- ` bullet lines with no closing `|`, terminating the Markdown table at the first continuation line. Each is now a single-line row (lettered clauses); no text changed.

### Landing-completeness / precedence fixes

- **Standing `due_at_mono` rule ([DOC-13 §1]).** No taxonomy row or [DOC-09 §4] row mentioned `due_at_mono` clearing, though [DOC-07 §2] exception (2) and [DOC-11 §1] require it on every ST-180 landing. Stated once as a standing rule for §1 and [DOC-09 §4] rather than per row.
- **Robots-exchange carve-outs ([DOC-13 §1], [DOC-09 §4] scope rule (4)).** ERR-004/007/008/011/016/018 rows stated unconditional page-fetch landings; for a robots.txt exchange [DOC-08 §2.2]–§2.3 yield UNKNOWN/deferral with no FetchResult and no URL landing (over-cap truncated, type-exempt, SSRF/header/cert failures catch-all). Each affected row now carries its carve-out, and §4 gained scope rule (4) stating no row classifies a robots exchange.
- **[DOC-09 §4] missing carry fields.** Permanent rows (header/body caps, initial SSRF, ERR-008, 401/403, 404/410, 418/451, other 4xx) now state the `consecutive_failures` disposition (left unchanged, [R-112]) and, where missing, the `http_status` recording; hop rows now state target-never-fetched / no URL Record [R-062] / `redirect_chain` [R-133]; success rows state the [T-2] clearing/reset; both once-gate PERMANENT conversions (ERR-013 decode row, ERR-003 transport row) now state `last_error_class` + `next_attempt_mono=NULL`.
- **[DOC-09 §4] row-order disclaimers.** Rows 142–143 (missing `Location`; 300) sat below the gate/politeness rows with no disclaimer, so a first-match reader classified a doubly-failing 300 ERR-011 where [R-132]/[AC-183] require the gate's class. Both rows now carry the row-136-style caveat. The ERR-011 taxonomy row now states the full four-gate precedence (gates → loop/cap → politeness), not only the ERR-015 carve-out.
- **[R-111] `now` basis ([DOC-08 §4]).** The bare `now` in `max(computed, now + 1000 × Retry-After)` was never defined while `computed` was anchored at dispatch; defined as the response-receipt instant (the same `now` [DOC-13 §3] uses), so the host window and the per-URL timer cannot diverge by a fetch duration.

### Acceptance-criteria fixes ([DOC-17])

- **[AC-078] retired as a duplicate of [AC-008]** (identical [CFG-006]=2/[CFG-005]=20, 5×ST-100 fixture and assertion — the pattern that forced the AC-037 retirement). Tombstone retained; [AC-008]/[AC-100] citations updated.
- **New criteria for previously uncovered requirements:** [AC-184] ERR-012 landing; [AC-185] priority formula + [CFG-031] manual boosts ([FR-013]); [AC-186] [CFG-011]/[CFG-022]–[CFG-024] parameterisation; [AC-187] Effective Delay max formula ([FR-032]); [AC-188] log redaction ([NFR-016]). [FR-030] single-flight INITIAL acquisition folded into [AC-019]; [AC-150] extended with the [CFG-015] upper bound and the [FR-022] timeout-class enumeration ([CFG-012] previously cited by no criterion). Citation-only gaps closed: [FR-001]/[FR-002]→[AC-002], [FR-024]→[AC-022], [FR-040]→[AC-040], [FR-044]/[FR-045]→[AC-041], [FR-043]→[AC-042], [INV-2]/[T-3]→[AC-031], [FR-032]→[AC-014].
- **Explicit waivers ([DOC-17] preamble).** Reference-hardware capacity targets ([NFR-001]/[NFR-002]/[NFR-003]) and operator knobs ([CFG-032]/[CFG-045]/[CFG-046]) carry no criterion by design and now say so; G/NG/P/DEC families are rationale, not criteria.
- **[AC-144] count.** 179 defined criteria (001–188 minus eleven retired numbers; AC-165 and AC-078 tombstones counted as defined). [AC-077]/[AC-079] counting-set restatements collapsed to the [FR-005] formula (drift risk, no semantic change).

### Glossary / README / hygiene fixes

- **Glossary renames ([DOC-00]).** **Robots Group** → **Robots Group (UA group)** (the form the normative text uses); **Suspicious Host (flag)** gains its used form ("a Host with the flag set is a *suspicious host*"). New entry: **terminal-success** (the ST-140 synonym [FR-051]/[R-052] use).
- **README.** DOC-18 described as "KB revision history; normative entries cited by R-000" (was "KB revision history", contradicting R-000); the Operations band now runs AC-050–AC-188; the intro notes the `tests/` suite and `verify_spec_test.md` companion exist.
- **Changelog hygiene.** Superseded-text banner added (the v1.34.0 megablock preserves verbatim bullets that later entries corrected; later entries govern). The 1.0.0 heading's date (2026-02-23) corrected to 2026-08-23 (initial commit `15275d8`). Release tags to be applied for v1.45.0 onward (earlier versions predate tagging).
- **Repo hygiene.** `.commandcode/` (local agent settings, incl. shell-permission rules) untracked and gitignored; `*.log`, `.venv/`, `.DS_Store` ignore rules added preemptively. Test caches were already untracked.

### Test-suite fixes

- **New guards** (`tests/test_v149_review_guards.py`) pin this pass's fixes.
- **`verify_spec_test.md` duplication removed.** The 316 KB mirror (a third copy of DOC-17 + tests, the largest recurring drift class in the log) is deleted; its unique content was mechanical restatement of normative rows, and `tests/` already pins every invariant. Guard tests were repointed at DOC-17/`spec/` (mirror-only assertions dropped: the covered-set detector, row-number pins, dup-block/no-encroachment checks).
- **Stale pins updated:** `test_consistency_guards` (174/173 counts, verify reads), `test_ac_verification` (174→179 defined, 173→177 live), `test_ac_numbering_gaps_documented` (retired set gains 78), `test_v146/147/148` (verify-mirror assertions), `test_ac036`/`test_no_false_50case_claim`/`test_table_cell_counts` (verify legs), and the eight verify-coupled `.sh` scripts (spec legs only; tests whose sole subject was the mirror — AC-151/155/159/165/166 mirror sections — deleted).

### Deliberately not changed

- No default, range (except the newly-stated [CFG-015] maximum, which no conforming config could exceed), transition, landing, or formula outcome changed for any previously-defined case: the seconds/day inventory split, ERR-009 cell, carve-outs, and `due_at_mono` standing rule restate what [DOC-07 §2], [DOC-08 §2.2] and [DOC-13 §1] already required; [AC-078]'s retirement removes a duplicate, not coverage. All twenty `version:` frontmatter fields and the KB version move from 1.48.0 to 1.49.0.

## 1.48.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[R-111] `computed` double-advance ([DOC-08 §4]).** The operand was defined as the [FR-012] advance "recomputed at completion time" — a second advance applied to the already-advanced window, so a *smaller* `Retry-After` (e.g. 1 s against the 5 s default window) doubled the host window instead of leaving it, contradicting "overrides computed backoff **when larger**". `computed` is now the timestamp the dispatch-time advance would have produced with the post-increment `consecutive_failures` in effect at dispatch (`max(window_before_dispatch, dispatch_now) + ceil(EffectiveDelay)`), applied exactly once.
- **INT-millisecond rounding ([DOC-12 §4], [DOC-13 §3]).** `interval_ms = 1000 × interval_s` and `next_attempt_mono = now + delay` both fed fractional values (jittered/multiplied) into INT ms timestamps with no rounding rule — truncating vs rounding vs ceil differ by 1 ms per recrawl/retry, breaking the replay determinism both sections mandate. Both now write `ceil(...)`, mirroring [DOC-08 §4]'s never-round-down rule (the formula the v1.45.0 pass pinned for the [FR-012] advance, here extended to its two sibling timestamps).
- **[CFG-011] zero branch ([DOC-14]).** The row's closed form `min([CFG-022] × [CFG-023]^(cf−1), [CFG-035])` gave `½ × base` at `consecutive_failures = 0` (every healthy Host), contradicting [DOC-08 §4]'s explicit `= 0` branch. The row now states the 0 case.
- **[DOC-12 §1] candidacy.** "Only ST-100 records with `due_at_mono ≤ now` are dispatch candidates" omitted both the NULL boundary (one-shot ST-190/ST-140 records) and the ST-150→ST-100 promotion stated four lines later — a literal §1 implementation strands every retry. Candidacy now reads "non-NULL `due_at_mono ≤ now` … and ST-150 records become candidates only via the promotion below".
- **[DOC-07 §1] ST-140 gloss.** "Parsed, extracted, artifacts stored" blanket-claimed artifacts for every ST-140 landing; a stored non-HTML payload completes ST-130→ST-140 with no artifacts [T-4]. Conditioned, mirroring the ST-150 gloss correction [AC-172].
- **[DOC-13 §1] ERR-003 counter carve-out.** The row's "incremented only for the transient retryable case" partitioned transient-vs-cert, omitting that the second transient occurrence — converted PERMANENT by [R-232] — must NOT increment (its ERR-013 sibling and the [DOC-09 §4] transport row both state it). Now: incremented for the first transient occurrence on either landing, not for the conversion nor for cert failure. [AC-114] item (a) states the same.
- **[DOC-13 §1] ERR-009 landing + ERR-004 enumeration.** ERR-009 was the sole taxonomy row with no landing contract; it now states the SUCCESS outcome, ST-130→ST-140 advance, payload retention, no `page_artifacts` row, and never-`last_error_class` disposition [T-4], [AC-168]. The ERR-004 row (and [AC-173] + its verify mirror, which mandate "the full contract exactly like [DOC-16 §2]") truncated [R-400]'s reject list — 198.18.0.0/15, 240.0.0.0/4, 192.0.0.0/24 were absent — and dropped the address-unwrapping rule (IPv4-mapped/6to4/NAT64 embeddings checked as the embedded address), the precise fail-open holes [AC-170] exists to close. Both now carry the full enumeration and unwrapping sentence.
- **[T-2] dispositions ([DOC-11]).** The ST-180 landing's `due_at_mono := NULL` (required by [AC-139] item (b), covered only by [DOC-07 §2]'s ambiguous "both timers") is now stated in [T-2] and in the `due_at_mono` schema comment (which also gains the retained-on-ST-150 disposition); [T-2]'s charset-detection parenthetical now includes [R-142]'s XML-declaration step (`application/xhtml+xml` only) it had dropped.
- **[DOC-10 §3] absent-element shapes.** `title`/`description`/`canonical_url`/`lang` defined no value when the element/attribute is absent — the common case — while their siblings (`meta_refresh`, `meta_robots`, `anchor_text`) do; byte-identical artifact JSON [R-157] was therefore implementation-defined on every page missing a title. Each row now states "absent when …", mirroring the `meta_refresh` precedent.
- **[DOC-09 §4] row 19 annotation + §6 field.** Row 19 (loop/cap/out-of-scope) sits physically *above* the gate rows while scope rule (2) evaluates loop/cap *after* them — a literal first-match implementer classified a doubly-failing hop ERR-011 where [R-132]/[AC-183] require the gate's class. The row's Action cell now carries the post-gate caveat in-cell (annotation, not relocation: moving the row would break scope's gate-2 precedence). §6's `payload_sha256` comment "null when no payload was stored/discarded" is reworded "(a received-but-discarded body — ERR-007/ERR-008 — included)" so a discarded body's hash is unambiguously null.
- **[DOC-06 §4]/[CFG-039] PREFIX_LIST root entry.** The gloss "an entry whose path is `/` matches only the root path" contradicted its own segment-boundary predicate: `/` + `/` admits every path beginning `//` (legal — §2 step 9 preserves consecutive slashes). Both glosses now state the predicate literally.
- **[DOC-08 §2.1] ms inventory.** The milliseconds inventory omitted [CFG-036] (`dns_timeout_ms`, the one ms timeout classified only by its name); added. **[DOC-08 §3]** the `/robots.txt` fetch exemption now keys on the exact normalized path (query disregarded for the exemption only) and applies at (a) only — a redirect hop to `/robots.txt` is gated.

### Precedence / recognition fixes

- **Trap filters vs enqueue-time caps ([DOC-06 §5]).** A candidate failing both a trap filter and an enqueue cap landed ST-190 either way but with different `exclude_reason`, and no text ordered the checks ([FR-003] merely enumerated them). Caps are now evaluated **after** filters 1–4: the trap filter's reason code wins. Same gap class the v1.47.0 pass closed for [R-132].
- **IPv4-literal recognition ([DOC-06 §2] step 3).** `0177.0.0.1`/`2130706433`/`127.1` ≡ `127.0.0.1` was asserted, but RFC 3986 admits only four decimal octets — the intended WHATWG semantics were never named, and out-of-range numerics (`999.1.1.1`) had no disposition. Recognition now follows WHATWG URL IPv4 parsing (1–4 parts; decimal/octal/hex; last part fills remaining bytes); a numeric-ending host out of range under those rules is a parse failure [R-001], never a reg-name.

### Acceptance-criteria fixes ([DOC-17] + verify mirrors)

- **AC-093 / AC-120(b)** landed a RETRYABLE upsert in ST-150 on the target's budget alone, omitting [R-062]'s second guard (the source must itself have landed ST-150 with a non-NULL timer to mirror) — a conformant implementation landing ST-180 when the source is exhausted failed both. Both now state the double guard ([AC-061(a)] already did).
- **AC-079 / AC-126** moved an ST-150 record directly to ST-190/`CAP_REACHED` at dispatch — no such edge exists ([DOC-07 §2]'s only ST-150→ST-190 edge is the [R-103] sweep; [R-050] admits only ST-100 to dispatch). Both now promote ST-150→ST-100 on backoff elapsed (timer cleared) and *then* exclude ST-100→ST-190 at dispatch selection [FR-011(e)].
- **AC-126(c)** claimed "the global cap decrements when ST-100/ST-150 records complete" — completions stay non-EXCLUDED; the count falls only on ST-190 entry or retention deletion ([CFG-005] row, [FR-005(1)(A)]). A decrementing-counter implementation re-opened enqueue slots on every success, breaching the bound [AC-081]/[AC-124] pin.
- **AC-127 fixture arithmetic.** With [CFG-020]=2 the re-dispatch makes `attempts=2`, so the ERR-002 contrast lands ST-180 by budget, not ST-150 as claimed — unreachable. [CFG-020] is now 3 (ERR-003 → ST-180 by the once gate at `attempts=2 < 3`; ERR-002 → ST-150 by budget).
- **AC-128 fixture reachability.** `attempts=3` "from prior RETRYABLE ERR-003 outcomes" cannot exist: the second ERR-003 is PERMANENT at `attempts=2` [R-232] ([AC-095]). Fixture now `attempts=2` with the two-outcome derivation stated.
- **AC-139** invented "the UNCHANGED sub-case of the [R-144] cache-miss refetch" — [R-144] completes SUCCESS or PERMANENT/ERR-014 by construction, and [DOC-12 §4] says expressly "it has no UNCHANGED branch". Replaced with that statement.
- **AC-165 tombstone rationale** claimed upsert landings "never move" the `urls_discovered_total` partition, contradicting [DOC-15 §1] (creations are `ingested`, overwrites onto pre-existing records are `duplicate` [AC-052], [AC-090]); only later ST-190 *transitions* move no bucket [AC-098]. **AC-122**'s exit chain duplicated ST-130 (`ST-180→ST-130→ST-130→ST-140→ST-100`); corrected.
- **AC-182 + verify mirror** named `target_host.next_allowed_fetch_at` — the pre-1.36.0 column spelling [DOC-13 §1] renamed to `next_allowed_fetch_at_mono` — in both the criterion and the mirror's compliance check. **verify_spec_test.md's AC-144 section** still counted "173 defined criteria (AC-001 through AC-182)" after AC-183 — now 174 through AC-183 (the count invariant's own section carrying the stale count). **304-multiplier phrasings**: the v1.46.0 ban covered "capped at 4 × base" but not "interval stays at 4×base pre-jitter" / "doubles … up to 4 × [CFG-025]" / "lengthens the interval up to 4 × base" (four verify sites) — all now "multiplier capped at 4, before jitter (interval can exceed 4×base)".

### Test-suite fixes

- **New guards** (`tests/test_v148_review_guards.py`, 20 tests) pin all twenty-five fixes.
- **Stale pins updated for the changed text:** `test_consistency_guards.py`'s verify-count assertion (which enshrined "173 defined criteria"), `test_doc12_s4_interval_ms_conversion` (now requires the `ceil` form), `test_doc17_nonhop_landings_carry_fields.py`'s AC-093 segment markers (new [R-062]-conditioned wording), `test_err011_taxonomy_redirect_loop.sh`'s row-19 anchor (extended with the in-cell caveat), and `test_err018_*.sh`'s `_mono` comment. Suite: 109 → 129 tests, all passing.

### Deliberately not changed

- No default, range, transition, landing, or formula outcome changed for any previously-defined case: the `ceil` pins the only rounding consistent with [DOC-08 §4]; the [R-111] anchoring removes a double-advance no conformant reading relied on (a never-larger `Retry-After` now leaves the dispatch-installed window, per "overrides … when larger"); the trap-before-cap order and the `/robots.txt` exact-path/(a)-only scope define previously-undefined cases; every other fix restates an already-normative rule at a summary that had dropped its condition. The `verify_spec_test.md` header's "58 of the 90 defect-family criteria" was verified exact (58 headings ≥ AC-094, AC-165 tombstone included, of the 90 defined AC-094–AC-183) and is unchanged. All twenty `version:` frontmatter fields and the KB version move from 1.47.0 to 1.48.0.

## 1.47.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness / unambiguity fixes

- **Loop/cap vs gate precedence ([R-132], [DOC-09 §4]).** [R-132] placed the redirect-loop check nowhere relative to the four [R-131] hop gates (DNS+SSRF, scope, robots, blocklist): a hop target that both repeated an earlier identity (or exceeded the redirect cap) and failed a gate had no defined class — `ERR-011` vs the gate's `ERR-004`/`ERR-015`/`ERR-017`/`ERR-019`. [R-132] and §4 scope rule (2) now state the full order: gates first, then loop/cap/unacceptable-target (`ERR-011` only when every gate passes), then the step-3 politeness wait, then the step-4 robots re-read (the existing exception). New [AC-183] pins both doubly-failing cases; no landing changed for pure-loop or pure-gate hops.
- **[README] AC band overlap.** The Operations band read "AC-050–AC-182" while AC-062 sits under Extraction & storage, so the stated bands overlapped and ownership of AC-062 was ambiguous. The band now reads "AC-050–AC-183 except AC-062, which sits under Extraction & storage".
- **[R-000] topic-document range.** The precedence rule defined topic documents as [DOC-06]–[DOC-17], excluding [DOC-18] — whose normative entries (e.g. the v1.44.0 canonicalization of AC-173–AC-182) are binding. The range now carves in "[DOC-18]'s normative entries".
- **[DOC-06 §4] PREFIX_LIST entry-host normalization.** The host comparison said "case-insensitively by effective port" without stating that entry hosts are normalized like candidate identities: an entry `https://[2001:0DB8::1]/foo` or on `münchen.de` would miss under a raw-string comparison. Entry hosts are now normalized per §2 step 3 (punycode, RFC 5952 IPv6 with brackets retained) before comparison — never a raw-string comparison.
- **[DOC-04] FR numbering gaps documented.** FR numbers outside the allocated bands (FR-001–006, 010–013, 020–025, 030–032, 040–045, 050–052) were never issued but undocumented — unlike the AC retirements and [R-404]. The DOC-04 intro now states the bands and that out-of-band numbers MUST NOT be reused; no renumbering.

### Test-suite fixes

- **New guards** (`tests/test_v147_review_guards.py`) pin all five fixes: disjoint README bands, the [R-000] [DOC-18] carve-out, [R-132]/§4 loop/cap placement, the FR-band note, the entry-host normalization sentence, and AC-183's presence + verify mirror.
- **Count pins updated for AC-183:** 174 defined (173 live + AC-165 tombstone), 001–183; verify header 58 of 90; the section detector's covered set gains 183 and its new-family threshold moves to >183.
- Suite: 103 → 109 tests, all passing.

### Deliberately not changed

- No default, range, transition, landing, formula, or precedence outcome changed for any previously-defined case: the loop/cap fix defines only the previously-undefined doubly-failing hop; the band/range/normalization fixes restate existing ownership and matching. The AC-144 historical narration ("5 of the 139 defined ACs") is retained as self-marking history, with its live count corrected to 174.

## 1.46.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes (summary-drift residuals)

- **[AC-124] dropped blanket invariant.** The criterion closed by asserting its invariant was "that the system-wide total of non-EXCLUDED records never exceeds [CFG-005]" — the blanket claim [FR-005] dropped in v1.41.0 (and that `tests/test_consistency_guards.py::test_cfg005_upsert_exemption_is_creation_only` forbids in [FR-005]'s own text, whose scope did not extend to the criteria restating it). A redirect final-target upsert [R-062] is exempt from the enqueue check and may transiently push the total above [CFG-005], bounded by in-flight chains; the created record thereafter counts like any other non-EXCLUDED record [FR-005(1)(A)], [AC-076]. [AC-124] (and its `verify_spec_test.md` mirror) now state the enqueue-check formulation: the check admits no new ingestion record while the total is at the cap. No admission behavior changed.
- **304 multiplier cap restatements.** [AC-139], [AC-155] and the `verify_spec_test.md` chains tables restated the recrawl-interval cap as "capped at 4 × base_interval" / "capped at 4 × [CFG-025]" (and "interval stays at 4×base"), but [DOC-12 §4] caps the *multiplier* at 4 **before** the ±jitter factor, so the interval can exceed 4 × base_interval — the same correction v1.45.0 made in the [DOC-11 §1] `consecutive_unchanged` comment ("multiplier capped at 4, before jitter") and pinned in `tests/test_v145_review_guards.py`, which did not extend to the criteria or the verification tables. All live restatements now read "multiplier capped at 4, before jitter" (with the interval-exceeds-4× consequence where the old text implied a hard interval cap). The formula is unchanged.

### Test-suite fixes

- **New guards** (`tests/test_v146_review_guards.py`) pin both corrections across [DOC-17], `verify_spec_test.md` and [DOC-11 §1]: "never exceeds [CFG-005]" appears in neither criterion text while the transient-exceeds formulation does, and no live text caps the interval at "4 × base" — every restatement carries "multiplier capped at 4, before jitter".
- Suite: 101 → 103 tests, all passing.

### Deliberately not changed

- The "(cf. …)" parentheticals in `verify_spec_test.md` that cite superseded [DOC-09 §4] row numbers (Rows 14/16/17/19) are explicitly marked former/superseded citations in a historical narration; the live Row 20 / Row 23 citations match the actual table and are pinned by `tests/test_consistency_guards.py::test_verify_missing_section_detector`'s family. The `§2‑50` anchor name, the AC-146 "50-case" mention (explicitly describing the *former* vector set), and AC-144's count narration (describing its own former defect) are likewise retained — each is self-marking historical text, not live normative content.
- All twenty `version:` frontmatter fields and the KB version move from 1.45.0 to 1.46.0. No default, range, transition, landing, or formula changed in this pass.

## 1.45.0 — 2026-12-14 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[NFR-014] deviation count.** "The two deliberate deviations" omitted [R-101] (percent-encoded patterns matched against the normalized identity, never decoded — [DOC-08 §2.4] calls it a documented deviation from RFC 9309 §2.2.2). The row now enumerates all three deviations ([R-100], [R-101], [R-102]).
- **[FR-020] closed header set.** The closed set omitted conditional validators, which [DOC-09 §1] and [R-121] mandate on refetches (`If-None-Match`/`If-Modified-Since`) — an FR-020-only implementation could never send them. Conditional validators on refetches are now in the closed set.
- **[DEC-007] robots fail-closed summary.** "Unreachable/broken robots.txt ⇒ deferred" omitted the `4xx` authoritative allow-all of [DOC-08 §2.3]/[R-106], misreading a 404 robots.txt as deferral. DEC-007 now carries the exception.
- **[DOC-09 §4] transport row yes-once carve-out.** The transport-failure row lumped `ERR-003` into "incremented on either retry landing" with no once-gate exception, omitting that a second transient-TLS occurrence is PERMANENT/ST-180 even below budget ([DOC-13 §3], [R-232]) and that the once-gate conversion does not increment `consecutive_failures` ([R-112]) — mirroring the decode row's `ERR-013` treatment, which the row now states.
- **[DOC-13 §1] ERR-011 recording.** The row's `redirect_chain` clause said only "a parsable `Location` that yields an identity is recorded", omitting [R-133]'s rule that a non-http(s)/userinfo target (no URL Identity) records the resolved absolute URL *string* in its place.
- **[bytes_downloaded_total] wire/post-decode agreement.** "The two agree for completed bodies" is false under `Content-Encoding` (compressed wire size ≠ decoded size); the row now states the sub-counts are not comparable for encoded bodies and MUST NOT be reconciled.
- **[AC-144] defined count.** The historical-defect sentence still said "the defined count is 162, not 139" although the criterion's own invariant (and 1.44.0's reconciliation) fixed the count at 173 defined. Corrected to 173.
- **[README] last-updated.** 2026-12-11 → 2026-12-14 (the 1.44.0 head date); the version fields were already 1.44.0.

### Unambiguity / completeness fixes

- **[DOC-08 §2.2] robots exchange type gate and processing limit.** §2.3 promised a decoded 2xx body "always yields a rule set" while its catch-all made unsupported content type [ERR-008] a deferral, and no rule said which types a robots 2xx may carry or how [CFG-016] < 500 KiB bounds processing. Robots responses are now explicitly exempt from the [R-143] gate (any final 2xx/4xx is processed per status, body decoded as UTF-8 text with replacement; a robots exchange never yields ERR-008, removed from the catch-all), and the processing limit is `min([CFG-016], 500 KiB)` in both §2.2 and §2.3. The initial (revalidation) robots send's politeness wait is also now bounded explicitly: the over-[CFG-035] ERR-018 abort applies only to redirect-hop sends and [R-144] refetches; an initial robots send waits unit-free for its window.
- **[R-144] refetch gate set and ERR-018 floor host.** "Modeled like a redirect hop" left the refetch's gate set and its ERR-018 window-floor host undefined (a refetch has no redirect target Host). The refetch now states: no hop gates are re-applied (the identity passed them at its initial send; the step-4 re-read does not apply), and the ERR-018 floor is the refetched URL's own Host window, with the hop abort's landing and recording.
- **[DOC-09 §4] scope rule (2) precedence.** The rule ordered hop rows "robots, then blocklist — and only then by the politeness-wait rule", but [R-131] step 3 (ERR-018 abort) precedes the step-4 robots re-read; a verdict flipping during an over-threshold wait therefore classified ERR-017/ERR-010 under the rule as written. The exception is now stated: the step-4 re-read is evaluated after the step-3 politeness check.
- **[R-051] follower release.** The exception released only "its global unit", while [DOC-08 §2.2] says a follower "holds no units of its own" — an initial ST-110 follower would have kept its T-1 Host unit on the very Host needing acquisition. The exception now releases the global unit **and any Host unit still held** (noting a hop task holds none at that wait, its Host unit having been released at [R-131] step 1); [DOC-08 §2.2]'s deadlock argument is unchanged.
- **[FR-012]/[R-111]/[R-131] ceil.** FR-012's advance formula and the [R-111]/[R-131] step-4 restatements wrote `+ EffectiveDelay` with no `ceil`, against the glossary's ceil rule and [DOC-08 §4]'s "never down, so two conformant implementations cannot differ by 1 ms". All three now write `ceil(EffectiveDelay)`.
- **[T-2] counter attribution for pre-send aborts.** "The same Host whose unit is decremented" was undefined for pre-send hop aborts, which decrement none. Attribution is now independent of unit-holding: pre-send aborts attribute to the responding Host (whose redirect carried the refused hop).
- **[T-2] `pages.charset` writer.** `pages.charset` existed and [R-142] said it is populated "only via this rule", but neither T-2's insert (which named only `title`/`noindex`/`parse_ok`/`parse_reason` at defaults) nor T-4 ever assigned it. T-2's insert now writes `charset` from the fetch-time detection [R-142], NULL for non-decoded types.
- **[T-4] non-HTML ST-140 transition.** "For other content types, no page_artifacts write; `urls.state` → ST-140 only if still ST-130" was grammatical-if-ambiguous about whether the transition applies to stored non-HTML records (ST-140 is glossed "artifacts stored"). T-4 now states explicitly: in both branches the transition applies (extraction is a no-op for stored non-HTML payloads, no parse fields written).
- **[R-201] priority at creation.** The schema default (`DEFAULT 500`) read as the creation value; [R-201] listed only recomputation points. The formula is now stated to be evaluated at initial ST-100 creation ([FR-003] — a fresh seed is 600, not 500), the schema default being a fallback only. ([FR-013] already said this; [R-201] now agrees.)
- **[DOC-08 §2.3] deferral backoff closed form.** "Starts at [CFG-044] and doubles per consecutive failure" left the first failure's value ([CFG-044]×2⁰ vs ×2¹) and the streak-increment ordering undefined. `backoff_s = min([CFG-044] × 2^(n−1), [CFG-040])` with n the streak after incrementing `robots_defer_failures`.
- **TTL boundary ([DOC-08 §2.1]/[R-104]).** Cache validity at elapsed exactly = TTL was undefined; validity is now `elapsed < 1000 × [CFG-008]` ms (strictly less), expiry at equality.
- **[EffectiveDelay] NULL crawl-delay term.** `1000 × crawl_delay_s(h)` with `crawl_delay_s` NULL (ALLOW_ALL / no applicable group) contributed an undefined value; it now contributes 0, the [CFG-007] floor governing.
- **[R-103] landing fields.** The robots-unknown sweep named only `next_attempt_mono` cleared; §08's standing exception (1) also requires `due_at_mono := NULL` on entering ST-190. Added.
- **[DOC-09 §4] decode row increment wording.** "Incremented on the RETRYABLE (first-occurrence) landing only" invited a reading where a budget-exhausted first occurrence (ST-180) does not increment; now "either first-occurrence landing (ST-150 within budget, or ST-180 at budget exhaustion)".
- **[DOC-07 §1] ST-150→ST-180 edge note.** The guard is `attempts ≥ [CFG-020]` but the note said a record reaches the edge "with attempts > [CFG-020]" if lowered, omitting the equality case. Now `≥`.
- **[PREFIX_LIST] entry port semantics.** Whether `https://h:443/foo` matches candidate identity `https://h/foo` was undefined ("verbatim" vs "identical host"). Entries now compare hosts as glossary Hosts by effective port, in [DOC-06 §4] and the [CFG-039] row.
- **[DOC-10 §3] artifact field shapes.** `meta_refresh` ("target URL and delay") and `meta_robots` (a "union of directives" listed among tail-truncatable strings) had no defined JSON rendering. `meta_refresh` is now the object `{"target": …, "delay_s": …}` (absent when no directive; delay defaults to 0) and `meta_robots` the comma-joined string of recognized tokens in alphabetical order (empty when none) — the serialization-cap field list is unchanged.
- **[urls_discovered_total] in-flight upsert bucket.** The {ST-110, ST-120} upsert (records only `last_seen_at`/`pages`) had no stated bucket; it is now explicitly `duplicate` (pre-existing record), never `ingested`.
- **[DOC-15 §3] mutating endpoint routes.** Only `/healthz` and `/metrics` were defined while [CFG-034]/[R-406] serve mutating operator actions on loopback; routes are now stated implementation-defined and MUST be documented by the implementation.
- **[T-2] `due_at_mono` on ST-150 landing.** Unstated (retained-by-default left a stale enqueue/recrawl time until promotion); now stated retained until the ST-150→ST-100 promotion overwrites it. [DOC-12 §1] unchanged.
- **[consecutive_unchanged] schema comment.** "Capped at 4 × base_interval" contradicted [DOC-12 §4]'s formula (multiplier capped at 4 **before** jitter, so the interval can exceed 4×). Comment corrected; formula unchanged.
- **[DOC-08 §2.1] seconds-valued config list.** Listed four ([CFG-008]/[025]/[040]/[044]) while [DOC-11 §1] lists eight; §2.1 now carries the full list, so both agree on which configs are converted ×1000 at their use sites (wall-clock uses of [CFG-027]/[CFG-033]/[CFG-043] are unaffected — the list governs conversion, not comparison target).

### Glossary / summary-drift fixes

- **[DOC-00] new terms.** "Referring Host" and the Host `suspicious` flag (used normatively by [FR-021]/[R-402]/[AC-069]) and "page-level nofollow" ([FR-045]/[R-155]) were undefined; all three are now glossary rows. The Host row also now fixes the serialized `host_key` form (`scheme://hostname:port`, effective port in decimal, IPv6 bracketed). The Crawl Session row's "every process start appends a Run" is qualified to starts passing configuration validation ([DEC-011] aborts append none).
- **[C1] ST-190 summary.** The architecture summary stated the scope-filter outcome unconditionally; it now carries the [CFG-038] conditionality of [FR-004] (ST-190/`OUT_OF_SCOPE` only when [CFG-038]=true, else silently dropped).
- **[FR-051] "terminal-success URL".** Undefined term, readable as including ST-130; now "URL Record in ST-140 (DONE — the terminal-success state)".
- **[DOC-01] in-scope HTTP bullet.** Now carries the no-h2c / server-push-disabled contracts of [DOC-09 §1]. **[NG-7]** EXT-SITEMAP's reserved surface is now defined (the ingestion hook point; no API/config/record shape frozen).
- **[DOC-17] intro.** Distinguishes behavioural fixture criteria from spec-text conformance criteria (defect family, AC-094+) and capacity criteria measured on the implementation's documented profile (e.g. AC-051), which the intro's blanket "verifiable against a test fixture suite" claim could not cover.
- **[AC-173]–[AC-182] cf. citations.** The auto-incremented "(cf. [AC-173]–[AC-177])"-style ranges self-cited (AC-173) or degenerated (AC-174's "[AC-173]–[AC-173]"); replaced throughout [DOC-17] and `verify_spec_test.md` with the uniform "(cf. the sibling former-row criteria of this family)" (plus the specific [AC-102]/[AC-152] citations where present).
- **Count terminology.** "173 defined (172 live + AC-165 tombstone)" is now the canonical phrasing in [DOC-17]/[AC-144] and the count test's docstring, replacing the mixed live/defined conventions.

### Test-suite fixes

- **`test_initial_ssrf_no_suspicious_flag` was red on a stale phrase.** The guard asserted `"on a redirect hop the referring Host is flagged"` in [DOC-13], a wording the 1.44.0 reconciliation replaced with the more precise "the Host of the redirecting hop that supplied the offending `Location` … is flagged `suspicious=true`" — the spec was right, the pin stale. The assertion now checks the current fragments.
- **`test_verify_missing_section_detector` stale counts and hole.** Docstring claimed "46 of the 79 defect-family ACs"; the actuals are 57 headings of 89 defined defect-family criteria, and the covered tuple stopped at AC-172 while the assertion checked only the single newest AC — so a deleted AC-173–182 section would escape. The tuple now pins the exact 57, and every defined AC above 182 must carry a heading.
- **`tests/test_ac036_perhost_unit_column.sh` folded into its Python twin.** The only same-stem .py/.sh pair pinned the same invariant in two languages; the .sh's verify-side assertions now run in the .py test and the .sh is deleted (`test_shell_regressions.py` globs `tests/*.sh`, so collection shrinks by one).
- **`tests/test_ac_verification.py` count docstring** now states the "173 defined = 172 live + AC-165 tombstone" arithmetic (assertion unchanged).
- **New guards** (`tests/test_v145_review_guards.py`) pin the textual invariants this pass changed: the three-deviation count, FR-020's validator inclusion, DEC-007's 4xx exception, the transport row's ERR-003 once-gate carve-out, ERR-011's resolved-string recording, `ceil(` in all three advance restatements, the robots `min([CFG-016], 500 KiB)` limit and [R-143] exemption, the closed-form deferral backoff, the strict TTL boundary, R-103's `due_at_mono` clearing, T-2's charset write and counter attribution, the [R-144] floor host, and the glossary additions.

### Deliberately not changed

- **FR-005's triple restatement of the per-domain counting set** (enqueue-time, dispatch-time, [FR-011(e)]) is a drift surface, but collapsing it risks breaking the pins that quote it ([AC-007]/[AC-008]/[AC-075]/[AC-079]); the drift class is instead addressed by fixing the summaries and pinning them. The near-duplicate AC pairs (AC-007/AC-078, AC-075/AC-079) differ in fixture parameters and a dispatch-gate clause and are kept as distinct criteria. `verify_spec_test.md`'s three overlapping AC-001/AC-146 sections are left as-is (each carries distinct vectors; merging is editorial churn against live pins). `verify_spec_test.md` coverage remains partial by design — its intro now says so with exact numbers, and the detector pins the set.
- All twenty `version:` frontmatter fields and the KB version move from 1.44.0 to 1.45.0. No default, range, transition, or landing changed except as stated above ([R-144]'s gate-set/floor clarification and the robots [R-143] exemption are the only behaviour-affecting clarifications; both resolve previously-undefined cases).

## 1.44.0 — 2026-12-14 (review pass: branch reconciliation — merge of `bug-hunt/new-issue` into `main`)

### Correctness / completeness fixes

- **Branch reconciliation.** `main` (v1.33.0, last commit `28fa7d6`) and `bug-hunt/new-issue` (v1.43.0, forked at `057c77d`) had diverged: the branch carried 60 commits (reviews 1.34.0–1.43.0) while `main` carried 15 (the DOC-13 §1 ERR-row landing-contract series, AC-168–AC-182 in `verify_spec_test.md` only). The branch is merged into `main`; both lines' work is preserved.
- **[DOC-13 §1] taxonomy table (merge conflict resolution).** The 19 ERR rows are reconciled: `main`'s fuller producer/citation wording is kept as base, with the branch's additions folded in — ERR-004's initial-fetch `suspicious=true` carve-out (no referring hop ⇒ no Host flagged [DOC-09 §4]), ERR-010's either-Host `consecutive_failures` exclusion with rationale [R-112], and ERR-013's corrupt/truncated-body decode-failure producer [DOC-09 §4]. ERR-018's floor now names `target_host.next_allowed_fetch_at_mono` (the column name [DOC-11 §1] defines).
- **AC numbering collision resolved.** The branch owns AC-168–AC-172 (parse-failure landing, FR-020 headers, R-400 mapped/deny rejection, DOC-09 §4 row order, ST-150 gloss/PERMANENT rows); `main`'s five criteria that reused those numbers are renumbered to AC-173–AC-177, and its remaining criteria keep AC-178–AC-182. The DOC-17 header's numbering note is extended accordingly; **AC-173–AC-182 are now defined in [DOC-17]** (previously AC-173–AC-177 existed only as `verify_spec_test.md` sections, and AC-178–AC-182 had no canonical DOC-17 definitions at all).
- **[AC-144] count.** 162 → **173 defined criteria** (001–182 minus the nine retired numbers AC-037, AC-038, AC-039, AC-044–AC-049; AC-165's tombstone line counts as defined). `spec/README.md`'s Operations band moves AC-050–AC-172 → AC-050–AC-182.
- **[DOC-13 §1] RETRYABLE rows.** ERR-001/002/003/005/006/010/012/013/018 now state the budget-exhausted landing in the adjacent form `` `urls.last_error_class='ERR-nnn'` and `next_attempt_mono=NULL` `` (comma/`urls.`-prefixed variants normalized), pinned by `tests/test_doc13_retryable_rows_carry_landing.py`.
- **Test suite reconciliation.** The 15 `main`-only shell tests (`test_err002/004/005/006/007/008/011/012/013/014/015/016/017/018/019_*.sh`) are kept and their anchors updated to the merged spec text where the branch strengthened the wording (DOC-09 §4 field pairs, §3 `next_attempt_mono = NULL` on the PERMANENT branch, R-405's "only" scoping, the `next_allowed_fetch_at_mono` rename); renumbered AC-168–172 references now cite AC-173–177. All other `main` tests pass unchanged.
- All twenty `version:` frontmatter fields and the KB version move from 1.43.0 to 1.44.0. No default, range, transition, or landing changed in this pass — the renumbering touches criterion IDs only, and every pre-existing citation outside the five renumbered criteria is unchanged.

## 1.43.0 — 2026-12-11 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness / unambiguity fixes

- **[DOC-07 §1] ST-150 gloss ([AC-172]).** The state table's ST-150 meaning read "Retryable failure; backoff timer running" unconditionally. [DOC-13 §3] conditions every RETRYABLE landing on the budget — ST-150 only when `attempts < [CFG-020]`, otherwise ST-180 with `urls.next_attempt_mono=NULL` — so the gloss licensed landing a budget-exhausted record in ST-150 with a timer, exactly the defect [AC-085] pins. The gloss now conditions ST-150 on `attempts < [CFG-020]` and names the timer hygiene (`next_attempt_mono` non-NULL only in ST-150 [DOC-12 §1]).
- **[DOC-13 §1] PERMANENT-class rows ([AC-172]).** ERR-007/011/014/016 named no landing at all, and ERR-008/015/017/019 named ST-180 without the field-level landing (`urls.last_error_class` set, `urls.next_attempt_mono=NULL`) their RETRYABLE siblings (ERR-001/002/003/005/006/010/012/013/018) and every [DOC-09 §4] row state. Each PERMANENT row now states the field-level landing (with `redirect_chain` recording and no-target-record for the hop classes [R-133], [R-062]). No landing changed — the taxonomy summaries now match the classification table they are a summary of.
- **[R-232] [CFG-033] claim ([DOC-13 §3]).** "cannot be affected by [CFG-033] retention" overstated: [CFG-033] deletes `fetch_events` rows only ([DOC-11 §6]), so the gate (which reads `urls.once_retried_classes`, never event history) is indeed unaffected by event retention — but a [CFG-043] URL-record deletion ends the cycle with the record. The sentence now scopes both halves.
- **[DOC-11] monotonic unit.** The schema intro defined all monotonic values merely as "integers"; it now states the millisecond unit on the single counter [DEC-012] [DOC-08 §2.1] and the seconds-valued conversion rule, matching [DOC-08 §2.1]'s definition the storage columns rely on.
- **Grammar.** "a gate-verified fetch record that progress ST-180→…" (AC-122, duplicated into the 1.34.0 changelog entry) reads "that progresses ST-180→ST-130"; the historical changelog occurrence is preserved.

### Completeness / housekeeping

- **[DOC-14] thin rows.** CFG-020 (budget evaluation point, [R-232] precedence, defensive-edge liveness), CFG-024 (jitter band seeded by `hash(url_identity, attempt)`, applied before the [CFG-035] clamp), and CFG-007 (millisecond base term of Effective Delay [DOC-08 §4]) carried bare ranges while every sibling row states its normative rule; each now states it.
- **AC-172** pins the [DOC-07 §1] gloss and [DOC-13 §1] PERMANENT-row landings [AC-085], [AC-106]. [AC-144]'s count moves 161 → 162 defined criteria (001–172 minus the ten retired numbers); `spec/README.md`'s Operations band moves AC-050–AC-171 → AC-050–AC-172; `verify_spec_test.md` gains the missing AC-146 section (defined since 1.35.0 with no mirror) and the AC-172 section, and states the 162 count.
- `tests/test_ac_presence.py` now COMPUTES its criterion set from DOC-17 (every `- AC-nnn:` entry minus the documented retirements) instead of a hardcoded list that silently stopped growing at AC-171 — AC-172 was defined yet never required by the suite. Seven new guards in `tests/test_consistency_guards.py` pin the taxonomy landings, the ST-150 gloss, the CFG-020/024/007 rows, the [DOC-11] ms unit, the [R-232] scoping, consecutive AC numbering, and verify coverage. Suite: 69 → 76 tests.
- All twenty `version:` frontmatter fields and the KB version move from 1.42.0 to 1.43.0. No default, range, transition, or landing changed in this pass.

## 1.42.0 — 2026-12-11 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness / unambiguity fixes

- **[DOC-09 §4] pre-response row order ([AC-171]).** The response-classification table is evaluated top-down, first match wins, but the transport-failure row ("DNS timeout/failure … TLS handshake failure") sat **above** the NXDOMAIN row (`ERR-001` PERMANENT [R-403]) and the TLS certificate-verification row (`ERR-003` PERMANENT, no `once_retried_classes` append [DOC-13 §1]). Both PERMANENT subcases match the transport row's wording, so a literal first-match implementation classified NXDOMAIN and certificate failures as RETRYABLE (ST-150 with backoff, `consecutive_failures` incremented) and the two PERMANENT rows were unreachable dead rows — contradicting [AC-113] and [AC-114], which pin exactly those landings and the no-increment rule [R-112]. The NXDOMAIN and certificate rows now precede the transport row; the transport row's Status cell carries both carve-outs ("other than NXDOMAIN" / "other than certificate verification failure"); a new scope rule (3) states the precedence. Transient DNS/TLS timeouts still classify under the transport row. No class, landing, or counter rule changed — only the matching order that makes the already-normative PERMANENT landings reachable. The certificate row's Class cell "permanent (once-class excepted)" is dropped as opaque (the yes-once retryability of ERR-003 [R-232] applies only to transient handshake failures).
- **[DOC-09 §4] header-cap receipt qualifier ([AC-171], [AC-063]).** Scope rule (1) grouped the header cap with the body-cap/decode rows ("preempt only the `200–299` success rows, never an error-status row"), but the header row itself landed PERMANENT/`ERR-016` unconditionally — for a `503` whose header block exceeded 64 KiB, the scope rule and the row disagreed. The row now states its receipt-stage qualifier: an unreceivable (>64 KiB) header block classifies `ERR-016` regardless of the status it would have carried (the status is unknowable without the block), while a within-cap block carrying an error status keeps its status classification. Scope rule (1) now says the same.
- **[NFR-001] [CFG-007] unit notation.** The throughput row restated the default as "[CFG-007]=5 s". [CFG-007] is millisecond-valued (`politeness_delay_ms`, default 5000 [DOC-14]); a bare "`=5 s`" restatement invites a literal config value of 5 (milliseconds) — the exact 1000× under-wait [DOC-08 §2.1] warns against ("5 ≠ 5000"). The row now reads "[CFG-007]=5000 ms (5 s ×1000 — [CFG-007] is millisecond-valued, [DOC-08 §2.1])". The throughput arithmetic (10/s needs ≥50 hosts at 5 s spacing; 50/s needs ≥250) is unchanged.
- **[DOC-00] fetch-cycle synonym scope.** The **Fetch cycle** entry claimed the synonym is "Used in [FR-050] and [NFR-004]'s one-shot bound" only, but it is also used in the ST-140 gloss [DOC-07 §1] and in [AC-072], [AC-086], [AC-135] — a reader could take the glossary's usage list as exhaustive and treat the other occurrences as a distinct span. Both cycle entries now state that **Attempt cycle is canonical** (the [R-232] gate and [NFR-004] generation bound are stated per attempt cycle) and "fetch cycle" never denotes a different span; the Fetch cycle entry lists all current usages.

### Completeness / housekeeping

- **AC-171** pins the [DOC-09 §4] row-order fix (NXDOMAIN/certificate precedence, `ERR-016` receipt qualifier) [AC-113], [AC-114], [AC-063]. [AC-144]'s count moves 160 → 161 defined criteria (001–171 minus the ten retired numbers); `spec/README.md`'s Operations band moves AC-050–AC-170 → AC-050–AC-171; `verify_spec_test.md` gains the AC-171 section, states the 161 count, and renumbers its two [DOC-09 §4] row citations (Row 14 → 16, Row 17 → 19) for the +2 shift.
- Five new guards in `tests/test_consistency_guards.py` pin the fixes above ([DOC-09 §4] row precedence + carve-outs + dropped class cell, header receipt qualifier, [NFR-001] ms notation, glossary canonical term, [AC-144] count). `tests/test_ac_presence.py` gains AC-171; `tests/test_ac_verification.py`'s live count moves 160 → 161. Suite: 64 → 69 tests.
- All twenty `version:` frontmatter fields and the KB version move from 1.41.0 to 1.42.0. No default, range, transition, or landing changed in this pass.

## 1.41.0 — 2026-12-11 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **[R-405] ports carve-out scope ([DOC-16 §2]).** The rule read "[CFG-042]=true relaxes R-400.2 **only as follows**: loopback and RFC 1918 … Every other R-400.2 rejection **remains blocked** … It also relaxes R-401 (non-default ports permitted …)". The trailing "It also relaxes R-401" fell inside the "only as follows" enumeration, so a literal reader could take the ports permission as part of the R-400.2 list that "remains blocked" — i.e. that [CFG-042]=true permits loopback/RFC 1918 only and still blocks non-default ports, contradicting the [CFG-042] row ("and [R-401] non-default ports [R-405]"). The rule now enumerates the two relaxations explicitly — "(i) R-400.2 permits loopback and RFC 1918 …; (ii) R-401 permits non-default ports" — with every other R-400.2 rejection still blocked, matching the parameter row. The R-404 tombstone also now precedes [R-405] (numeric order, as in every other ID block).
- **Initial-fetch SSRF flags no Host ([DOC-09 §4], [DOC-13 §1] ERR-004, [R-402]).** The §4 row "Initial fetch fails SSRF/egress policy" said "the referring Host is flagged `suspicious=true` [R-402]", but [R-402] defines the flag only for a redirect hop — the Host of the hop that supplied the offending `Location` (the referring hop). An initial fetch has no referring hop, so the row licensed flagging the blocked Host itself (or an undefined Host). The row now states that no Host is flagged on an initial fetch; [R-402] gains the same sentence, and the ERR-004 taxonomy row (which already scoped the flag to redirect hops) now says so explicitly. Hop-block flagging is unchanged [AC-069].
- **[CFG-005] upsert exemption scope ([FR-005], [AC-076], [AC-081]).** [FR-005(1)(A)] blanket-claimed "the system-wide total of non-EXCLUDED records never exceeds [CFG-005], whose count excludes redirect final-target upserts", and [AC-076]/[AC-081] restated the exemption as permanent ("do not count toward [CFG-005] at enqueue time" / "remain exempt from the count"). That contradicted the 1.40.0 [CFG-005] row: the exemption covers only the upsert's own enqueue check, the created record thereafter counts like any other non-EXCLUDED record, and an upsert may transiently push the total above [CFG-005]. [FR-005] now states the transient-excess rule (and drops the "never exceeds" blanket); [AC-076] now asserts the 4th discovery IS capped once 3 upsert-created records bring the total to [CFG-005] (with a further upsert still creating its record transiently above the cap); [AC-081]'s closing sentence is scoped the same way. No admission behavior changed — the acceptance criteria now test the row's stated semantics.
- **AC-161 false scope rationale ([DOC-17], `verify_spec_test.md`).** AC-161 (and its verify section) justified the [CFG-021] no-store row by claiming the refresh path "preserves scope integrity" / that never re-crawling under [CFG-021]=false would "permanently shrink[] the Crawl Scope set". That is false: the Scope set is derived from retained `is_seed=true` records [FR-006], [CFG-021] governs only the refresh re-admission, and seed records are [CFG-043]-exempt from deletion however stale [AC-043] — the record stays ST-140 in place, so scope cannot shrink. The rationale is corrected in both files (including the verify scenario row that read "scope permanently shrunk"); the pinned requirement (the row must state the no-store refresh partition [R-221]/[AC-072]) is unchanged.
- **AC-043 blob wording ([DOC-17]).** "Retention job deletes pages older than CFG-027 **including blobs**" read as if a blob aged out with its referencing row. It now states the [DOC-11 §6]/[R-502] rule: blobs/artifacts are collected in the same sweep only once no remaining `pages` row references them and no fetch attempt is in flight — the unreferenced-only rule the criterion's second clause already asserted.

### Housekeeping (efficiency/effectiveness)

- **[DOC-03] component diagram.** The 1.37.0 diagram patch left a duplicated EXTRACTOR-box tail (`back to INGESTOR path` plus an orphaned box-bottom edge below the "back to INGESTOR" label, and a split `│blob │pre-`/`T-2` label straddling the box border). The diagram is repaired: one "back to INGESTOR" edge, the blob/`pre-T-2` label on a single row inside the box.
- **[DOC-11 §1] `runs` comment.** "finalized (finished_at := crash-detection time)" named a detection event no rule defines; it now matches [DOC-03]'s Deployment model verbatim (finished_at := the finalizing process's startup wall-clock time, no heartbeat specified).
- **`verify_spec_test.md` drift.** The AC-139 section still claimed the [R-144] cache-miss refetch has an "UNCHANGED branch" twice (the 1.39.0 pass removed that phrase from [DOC-12 §4] and DOC-17 but left these two verify occurrences); both now state successor outcomes (SUCCESS / PERMANENT-ERR-014). The AC-166 section quoted [DOC-13 §3]'s pre-1.39.0 unconditional `if Retry-After present` line as current normative text in three places; all three now state the 429/503-scoped form. The AC-166/AC-167 sections are swapped into numeric order (AC-167 preceded AC-166).
- Seven new guards in `tests/test_consistency_guards.py` pin the fixes above ([R-405] enumeration, initial-fetch no-flag, [CFG-005] creation-only exemption, AC-161 rationale absence, AC-043 unreferenced-only collection, verify [R-144]/ordering, [DOC-03] diagram). Suite: 57 → 64 tests.
- All twenty `version:` frontmatter fields and the KB version move from 1.40.0 to 1.41.0. No default, range, or transition changed in this pass.

## 1.40.0 — 2026-12-11 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness / unambiguity fixes

- **Controlled vocabulary ([DOC-00]).** Two normatively used terms had no glossary meaning: **store reset** (used in [DOC-03]'s Deployment model, [DOC-11 §6] and the Crawl Session definition itself) and **fetch cycle** (used in [FR-050]/[NFR-004]'s one-shot bound, glossed in prose alternately as "per fetch cycle" with no definition). Both are now defined: a store reset is the operator deleting/reinitializing the stores (an action outside the process, not a retention step); fetch cycle is a synonym for **Attempt cycle**, and the One-shot record entry now reads "per attempt cycle" with the fetch-cycle synonym noted. This closes [DOC-00]'s own rule that every document MUST use these terms with exactly these meanings — previously an implementer could not tell whether "fetch cycle" meant the attempt cycle or a distinct recrawl generation.
- **Determinism precondition.** [NFR-006] requires identical initial Metadata Store state (persisted `attempts`, `once_retried_classes`, host counters, robots streaks, the `is_seed` set) for replay determinism, but its two summary restatements omitted it: G-5 ("identical config + captured network fixture") and [DOC-12 §6] ("identical config and a recorded network fixture"). Both now carry the identical-initial-store precondition, matching [NFR-006] — a replay from a different store state was previously licensed to diverge by the goal/topic statements that cite [NFR-006] as authority.
- **[DOC-13 §3] Retry-After HTTP-date.** The pseudocode comment read "HTTP-date (minus response time)", naming no anchor; [R-111] anchors the conversion on the response's own `Date` header when present, else the local receive wall-clock. §3 now states that anchor explicitly (minus the response's Date header, else local receive time, per [R-111]), so the two statements of the same conversion agree word-for-word in substance.
- **Fetch log fields ([DOC-15 §2], [NFR-007], AC-133).** The one-line-per-attempt fetch log folds redirect hops in via `final_url_identity` ([DOC-09 §6] FetchResult, [R-133]), but [DOC-15 §2]'s required fetch fields and [NFR-007]'s enumeration omitted the field, while AC-133(d) named it only in prose ("and the final URL"). `final_url_identity` is now in both field lists and in AC-133's first-completion list and (d) clause; `verify_spec_test.md`'s AC-133 section carries the same correction. No field was removed; the log line now names every FetchResult field it folds hops through.
- **[CFG-005] row.** The authoritative parameter row advertised an unconditional "system-wide cap on all non-EXCLUDED URL Records" with no mention of [FR-005(1)(A)]'s redirect-upsert exemption, so the one table an implementer consults for the tunable contradicted the enqueue-time rule it cites. The row now scopes the exemption to the enqueue check (a [R-062] upsert may transiently exceed the total; the created record counts toward subsequent enqueue checks), matching [FR-005] and [AC-076]/[AC-081].

### Housekeeping (efficiency/effectiveness)

- Five new guards in `tests/test_consistency_guards.py` pin the fixes above (glossary definitions, determinism preconditions, §3 HTTP-date anchor, `final_url_identity` log field in [DOC-15]/[NFR-007]/[DOC-17]/verify, [CFG-005] exemption scope). Suite: 52 → 57 tests.
- All twenty `version:` frontmatter fields and the KB version move from 1.39.0 to 1.40.0.

## 1.39.0 — 2026-12-11 (review pass: consistency, unambiguity, correctness, completeness, efficiency, effectiveness)

### Correctness fixes

- **Units (1000× schedule bugs).** [DOC-12 §4]'s recrawl formula added the seconds-valued [CFG-025] raw to the millisecond `fetch_complete_mono` — the default (7 d) scheduled recrawl after ~10 minutes. The formula now computes `interval_ms = 1000 × interval_s` (multiplier doubling capped at 4× **before** jitter, jitter applied last, uniform draw pinned), and [CFG-025] joins the seconds-valued list at [DOC-08 §2.1]. [R-211]'s wake target `robots_deferred_since_mono + [CFG-040]` gains the ×1000 conversion.
- **[DOC-13 §3] Retry-After.** `if Retry-After present: delay = max(delay, Retry-After as a delta)` honored the header on **every** RETRYABLE outcome, with no unit conversion and no parse rule. Restricted to `429` and `503` (ERR-006 with status 503) per [R-111], delta-seconds ×1000 or HTTP-date minus response time, unparseable values ignored — matching [DOC-09 §4]'s 5xx row, which already said only 429/503 carry the honoring.
- **[DOC-17] AC-055** blanket-landed ERR-018 aborts in ST-150 (`next_attempt_mono` floored) with no budget guard — contradicting [DOC-13 §3]/[AC-085] and stranding budget-exhausted records in ST-150 with a floored timer. Now budget-conditioned (ST-150+floor within budget; ST-180 with `last_error_class='ERR-018'`, timer NULL, at exhaustion). **AC-061(a)** lacked [R-062]'s dual guard (ST-150 only when the target's `attempts` < [CFG-020] **and** the source landed ST-150 with a timer to mirror); added. **AC-093** dangling `,.` removed.
- **[DOC-09 §4] gaps.** Added the missing classification rows — transport failures before any final status (ERR-001/002/003/012, budget-conditioned, counter-incremented), NXDOMAIN PERMANENT (ERR-001, [R-403]), TLS certificate verification failure PERMANENT (ERR-003), initial-fetch SSRF ERR-004 — and two scope rules: the body-cap/decode transfer rows preempt only the 200–299 success rows (an oversize 503 stays retryable ERR-006, not ERR-007), and hop-gate precedence is now stated once (DNS+SSRF → scope → robots → blocklist → politeness) identically in [R-131] and §4. Counter sentences added to the ERR-013/010/018 rows. [R-143] now defines **HTML type** = {`text/html`, `application/xhtml+xml`}; a missing Content-Type (e.g. bodyless 204) classifies ERR-008 by design. FetchResult fields `http_status`/`content_type`/`payload_size` are now nullable-per-outcome (UNCHANGED reports the reused stored hash/size). [R-142] gains XML-declaration precedence for XML-parsed XHTML and the `pages.charset`=NULL rule for binary stored types.
- **Taxonomy rows.** [DOC-13 §1] ERR-002/005/006/010/012/013 carried blank or bare Notes (no landing, no [R-112] counter semantics) and ERR-004 omitted its landing and [R-402] `suspicious` effect; ERR-018 omitted the [R-144] refetch trigger. All now state the budget-conditioned landing and counter behavior their hardened siblings (ERR-001/003) state.
- **[DOC-07] defensive edge** fired at `attempts = [CFG-020]` (equality) and never set `last_error_class`; a lowered [CFG-020] between Runs could strand a record with attempts above budget. Now `attempts ≥ [CFG-020]`, retaining the landed outcome's class. [R-051] gains the [R-105] follower release/re-acquire exception to "held until first transition out"; §2 gains a retained-by-default field-disposition rule (ST-190 entry clears `due_at_mono`; crash-exhausted ST-180 clears it too). [T-4] commits `→ ST-140` only if the record is still ST-130, and `pages.title` is defined as the stored (post-truncation) title.
- **Residual summaries (DOC-00–05).** DEC-004/INV-1 qualified to chains that actually sent to their final target; C3 no longer executes [T-2] serially ([T-1] only, [R-212]); C5's pool size decoupled from the [CFG-010] unit counter; INV-3's release timing restated per hop; INV-5 gains the [FR-006] `is_seed` exception; the startup rebase enumeration adds `last_fetch_mono` (DEC-012 likewise scoped). FR-021 enumerates the followable set {301,302,303,307,308}; FR-023 covers decoded bytes; FR-024 gains the ERR-013 failure path; FR-040 reads media types case-insensitively with parameters stripped; FR-042 names the depth source (the source record) for redirect-onto-pre-existing cases; FR-043/044 scoped to stored/parseable payloads and pages; FR-052 restates [DOC-13 §3]'s gate order, landings, and hygiene; FR-013 pins creation-time priority computation (a fresh seed is 600, not the schema default 500); FR-020 cites [DOC-09 §1] values verbatim. NFR-001/002/003/005 bounds scoped (fixture topology, measurement window, frontier/Host counts); NFR-004's generation bound scoped to the recrawl path (refresh/reset/crash fetches are swept, not generation-bounded); NFR-006 gains identical initial store state as an input; NFR-007 lists the base log fields; NFR-012 carves out the [CFG-021] refresh refetch; NFR-014 names the RFC 9309 deviations; NFR-015 defines a loop iteration. Glossary: Page (two rows on redirect success; 304 reuse), Filtering (not "never crawled"), Politeness Delay vs Effective Delay disambiguated (+ ceil rounding), Global Concurrency's follower exception, Retry Budget per attempt cycle, plus new entries **Attempt cycle**, **HTML type**, **One-shot record**. DOC-01: HTTP/2 is optional via ALPN; success criteria read "every non-retired AC".
- **[DOC-08] robots precision.** [R-105]'s blanket await scoped: expiry-OK queries use stale rules without awaiting ([R-104] governs); [R-100] equal-length group tie-break is first-in-file (and the combine-vs-select deviation documented, cf. [NFR-014]); [R-101] percent-matching rule documented (match the normalized identity literally; `Disallow: /a%2fb` never matches); §2.3 gains a catch-all row (SSRF/header-cap/type/cert/short-body ⇒ UNKNOWN) and the [CFG-016]-vs-500 KiB reconciliation; §3 exempts `/robots.txt` itself (RFC 9309 implicit allow); [R-111]'s "computed" operand defined (completion-time recomputation with the post-increment counter; HTTP-date converts against the response `Date` header). `Crawl Session`'s "store reset" is used but not separately defined — see the glossary (one-shot/attempt-cycle entries added alongside).
- **[DOC-06] normalization input classes.** Non-empty host required ([R-001]); trailing root dot stripped; empty labels/underscores/percent-encoded hosts are parse failures; IDNA2008 non-transitional (ß→`ss`); IPv4 literals canonicalized to dotted-quad (one address, one identity — previously `0177.0.0.1`/`2130706433`/`127.1` split); IPvFuture/zone-ids rejected; numeric port comparison (`:0443` removed for https), empty/>65535 ports are parse failures, [R-401] rejection pinned to fetch time; `%2F` decode applies to the query too; raw non-ASCII path/query is UTF-8-percent-encoded-and-accepted, C0/whitespace is a parse failure. [R-010] scoped to resolved absolute inputs. [R-031]/[R-032] gain the [R-062]-upsert and pre-existing-`is_seed` carve-outs.
- **[DOC-11] retention.** Artifact/blob collection in the §6 sweep is now **mandatory** (MUST) once unreferenced (was MAY — a conforming implementation could never collect, defeating [NFR-004]); `hosts` rows retained for the Session lineage by explicit design; `host_key` comment corrected to *effective* port; [T-2] gains the {ST-110, ST-120} upsert exception; hop transfers' atomicity (outside [T-1]/[T-2], crash-safety via [R-060]) stated. [DOC-10]: `srcset` per the WHATWG parser (invalid candidates skipped deterministically); meta-refresh delay is metadata-only; the main_text cap is 1 MiB of UTF-8 **bytes**.
- **[DOC-15]/[DOC-16].** The `urls_discovered_total` partition domain is now defined (ingestion candidates **plus** [R-062] upserts — upserts are not [FR-003]/[FR-004] ingestions); "three record-creating transitions" corrected to three classes (five edges); aborted-body byte counting defined (wire-received pre-abort). [R-405] enumerates exactly what [CFG-042]=true relaxes (loopback + RFC 1918, and [R-401] ports) — link-local/metadata, CGNAT, ULA, multicast, documentation, benchmarking, reserved and [CFG-041] stay blocked; [DOC-16 §3] gains the [CFG-029]/[CFG-037]/[CFG-004] trap-cap rows; **R-404 was never issued** (documented in place).
- **[DOC-14] rows.** CFG-001 (load-time filtering + re-ingestion), CFG-005 (all-non-EXCLUDED counting set), CFG-006 (successes+inflight set, dispatch gate, upsert exemption/transient excess), CFG-011/CFG-022/CFG-023 (dynamic-backoff second use), CFG-027 (pages-rows-only domain), CFG-028 (ERR-008/ST-180 consequence), CFG-042 ([R-405] enumeration) hardened to match their normative sources. [CFG-002] is now cited by ID at every use site ([DOC-06 §4], AC-004/005/057/058, CFG-039 row, [V-4]) per [DOC-14]'s "referenced only by its CFG id" convention.

### Completeness

- `verify_spec_test.md` drift repaired: AC-124's scenario table showed the shape counter stuck at 3 while exclusions rose 1→2→3 (every ST-190 record counts — now 4, then 5, matching [R-042]/[AC-087]); AC-139's duplicate reset rows merged and the count-vs-multiplier cap clarified; AC-161's false rationale ("config seeds are not re-ingested at startup", a [CFG-021]=0 sweep row conflating [CFG-043]) corrected ([FR-006] re-ingests config seeds every start; the loss is runtime-injected seeds' refresh path); AC-144 restated as the standing invariant with the correct **160** count (superseding the stale 158 narration); encroaching AC-087/AC-084 bullets removed from the once-gate section; duplicated AC-093 paragraphs merged; the [R-144] "UNCHANGED branch" phrase removed from [DOC-12 §4] and verify (the refetch has no UNCHANGED outcome — SUCCESS or PERMANENT/ERR-014); compact sections added for **AC-168/169/170**, which previously had none. [DOC-12 §4]'s trigger likewise no longer cites a nonexistent [R-144] UNCHANGED branch.

### Housekeeping (efficiency/effectiveness)

- Test suite strengthened and made cwd-independent: `test_ac_verification.py` now checks **all 160** AC bodies bounded per entry (was: first 20, greedy match to EOF) and pins the AC-144 count/well-formedness invariant; the dead assertion in `test_ac036_perhost_unit_column.py` replaced with the actual `hosts.inflight INT` schema check; every Python test resolves spec paths from `__file__` (the suite previously passed only from the repo root; `test_ac004/005` updated for the `[CFG-002]=` form, `test_retry_after_503_consistency.sh` for the §3 scoping). New `tests/test_consistency_guards.py` (12 tests) pins the invariants that had no automated coverage: §3 Retry-After scoping, §4 `interval_ms`, §4 transport rows and cap scoping, ERR-015/017/019 hop carve-outs, AC-055/061 budget conditioning, CFG-005/006 counting sets, the [R-406] loopback partition, [R-405]'s enumeration, mandatory retention collection, the `≥` defensive edge, the [R-051] follower exception, and verify's AC-168/169/170 sections + false-claim absence. Suite: 39 → 52 tests, green from repo root and from `tests/`.
- All twenty `version:` frontmatter fields and the KB version move from 1.38.0 to 1.39.0.

## 1.38.0 — 2026-12-11 (review pass: consistency, unambiguity, correctness, completeness, efficiency)

### Correctness fixes

- [DOC-09 §4]'s `429` and `5xx` rows stated their budget-exhausted landings with `urls.last_error_class` "recorded" but never named the class: the `429` row now records `urls.last_error_class='ERR-005'` and the `5xx` row `'ERR-006'` on the ST-180 landing, matching every other row of the same table and the [DOC-13 §1] taxonomy. No landing changes.
- `verify_spec_test.md`'s AC-139 scenario table labeled UNCHANGED `304` completions "RETRYABLE" and showed `consecutive_unchanged` as `[] (cleared by [R-052])` — the outcome name of a different path and the shape of a different column (`once_retried_classes`). UNCHANGED is a successful outcome [R-121]; the counter is an INT reset to 0 by any full (non-304) 2xx SUCCESS completion [DOC-11 §1], [T-2], and the 4× cap bounds the interval multiplier, not the count. The rows now state the outcome, the counter, and the cap correctly.
- `verify_spec_test.md`'s "AC-165" section presented the retired criterion as live ("AC-165 extends the precedence guarantee…; AC-165 closes that last gap"), contradicting DOC-17's numbering note and its tombstone line. The section is now a retirement tombstone pointing at the surviving [AC-167] (with [AC-093]/[AC-095] for the two fetch paths); the `CFG-020=1` edge scenarios are retained as AC-167 evidence. No requirement changed.
### Test-suite fixes (effectiveness)

- `tests/test_ac036_perhost_unit_column.sh` still asserted the phantom `hosts.per_host_unit` invariant ("non-NULL only in {ST-110, ST-120}", "cleared on every exit from ST-110/ST-120") that the spec removed in 1.36.0 — the suite's one failing test, contradicting its own Python twin. The shell test now pins the [AC-036] invariant as stated over the `hosts.inflight` counter (held only while a fetch task is in-flight, released exactly once on the first transition out of {ST-110, ST-120} [R-051]) and asserts neither file affirms a `hosts.per_host_unit` column outside the tombstone explanation.
- Nine Python test files were never collected by pytest (module-level code or `main()` under a `__main__` guard with no `test_` function): `python3 -m pytest tests/` reported "21 passed" while silently skipping them, including the duplicate-block guards (AC-168/169/170, verify no-dup) and the crash-exhausted `next_attempt_mono` pins (AC-030/129/131/132/133, AC-136). Each now exposes a `test_` entry point while remaining runnable standalone. `tests/test_shell_regressions.py` additionally runs every `tests/*.sh` under pytest, so one pytest invocation exercises the whole suite.
- `tests/test_ac165_once_retried_classes_cf020_edge.sh` asserted the retired AC-165 as a live criterion in `verify_spec_test.md`; it now asserts the tombstone (RETIRED heading, pointer to AC-167, retained `CFG-020=1` evidence, no live-criterion claims).
### Housekeeping (efficiency)

- All twenty `version:` frontmatter fields and the KB version move from 1.37.0 to 1.38.0. No normative requirement, default, or transition changed in this pass.

## 1.37.0 — 2026-12-11 (review pass: architecture/glossary drift, DOC-00–03)

### Correctness fixes

- [DOC-03]'s INV-3 counted "in-flight fetches to a Host NEVER exceed[ing] Per-Host Concurrency" — false for every redirect chain: Per-Host Concurrency meters units held by tasks [DOC-00], [R-051], and one task makes several sequential requests to one Host while holding one unit (transferred at hops [R-131]). INV-3 is restated over units held, released exactly once. INV-4 ("Two fetches ... separated by ≥ Effective Delay") governed the wrong subject: the spacing rule applies to successive *requests* (page requests, hops, [R-144] refetches, robots.txt exchanges [R-110], [DOC-08 §2.2]) and is further delayed by `Retry-After` [R-111]; restated accordingly. INV-5's "refreshes scheduling only if configured" dropped [FR-051]'s ST-140 qualifier, licensing refresh of DEAD/EXCLUDED records; scoped to ST-140 + [CFG-021]=true.
- [DOC-03]'s C1 contract ("only component that writes new URL Records with state ST-100") left the other two creation edges unowned: ST-190 audit records (ingestion) and ST-130/ST-150/ST-180 final-target records ([R-062]/[T-2]). C1 now owns both ingestion edges, C3 owns [T-1]/[T-2] execution, C6 owns [T-4]; the component diagram no longer routes blobs through EXTRACTOR (blob writes precede [T-2] on the fetch/completion path [T-3]/[R-501] — an extract-then-store reading violates INV-2). C4's contract now states the verdict is a function of `robots_state` [R-106] with atomic stale-while-revalidate replacement [R-104] and single-flight awaits [R-105]. C5's "never parses bodies beyond content-type sniffing" understated the mandatory transport decode duties [FR-024], [R-310]; restated.
- DEC-006's first clause still read "parsed only for metadata headers" — a parsing step [FR-041]/[T-4] explicitly deny (the residual AC-117 was written against) — and led with "(if under caps)", re-dropping the [CFG-028]+fixed-set gate. Restated: stored only when [CFG-028]=true and in the [R-143] set and under [CFG-016]; **not parsed**, Content-Type/length only, no `page_artifacts` row. DEC-011's "versioned" promised a config version [DOC-14] never defines (and unknown-keys-errors would reject one); restated as a single validated document whose parameter set is the version. DEC-008's "per-host virtual clocks" contradicted [DOC-12 §1]'s single monotonic counter; restated, with the startup epoch rebase (one per-store offset applied uniformly to every persisted monotonic column) added to [DOC-03]'s Deployment model. A crashed Run's `finished_at` ("crash-detection time") is now defined as the finalizing process's startup time (no heartbeat is specified).
- [DOC-00] violated its own controlled-vocabulary rule: **Crawler** carried two referents (system; also process instance) with no qualification — split into **Crawler** / **Crawler Instance**. **Downstream Consumer**, **Operator**, and **Ingestion** were used normatively with no glossary entries ([DOC-11 §4], [FR-045], [DOC-03 C1]) — added. **Crawl Session**'s "fresh (empty) store" test was unsupported (no `session_id` column; a fully retention-pruned store is "empty" in `urls` but not a new Session): "fresh" is now defined as "no `runs` rows". **Host** now states the `host_key` derivation (re-insert scheme default when the identity carries none). G-2's "never loses discovered URLs" scoped to *committed* discoveries; G-5's determinism scoped to captured fixtures [NFR-006] (live-web timeouts/`Retry-After` HTTP-dates are clock-dependent).

### Housekeeping (efficiency)

- Added `tests/test_inv345_units.py` pinning the INV-3/4/5 unit basis, DEC-006's not-parsed clause, and the monotonic-ms definition. All nineteen `version:` fields and the KB version move from 1.36.0 to 1.37.0.

## 1.36.0 — 2026-12-11 (review pass: consistency, unambiguity, correctness, completeness, efficiency)

### Correctness fixes

- [DOC-09 §4]'s response-classification table had no rows for a body exceeding [CFG-016] mid-stream (`ERR-007`, PERMANENT [FR-023]/[R-310]) or a body-decode failure (`ERR-013`, retryable-once [R-232]): both matched the `200–299` success row first under the table's top-down evaluation and would have been stored as successes. Two pre-success rows now state their landings (`ERR-007` → ST-180 with `urls.last_error_class='ERR-007'`, `urls.next_attempt_mono=NULL`; `ERR-013` first occurrence → ST-150 or ST-180 at budget exhaustion, second → PERMANENT/ST-180), and every permanent row now carries its field-level landing (`urls.last_error_class` recorded, `urls.next_attempt_mono=NULL`) exactly as the retryable rows already did [AC-022], [AC-101], [AC-109].
- [R-062]'s RETRYABLE-upsert ST-150 landing was guarded only on the target's own `attempts` < [CFG-020], but the installed timer is the source's mirrored `next_attempt_mono`: when the source's budget was exhausted by the same attempt (source → ST-180, timer NULL) the target landed ST-150 with a NULL timer and no next source attempt to re-run the chain — stranded forever, the exact failure the guard claimed to prevent. The landing is now conditioned on both the target's budget headroom and the source having landed ST-150 with a non-NULL timer; otherwise the target takes ST-180.
- [AC-126]'s fixture excluded the remaining ST-150 record at the 2nd dispatch with successes=1 < [CFG-006]=2, contradicting the [FR-011(e)] gate (exclusion only at successes+inflight ≥ [CFG-006]) and [AC-007]/[AC-008]/[AC-100]'s live-sum sequence. The fixture now admits dispatch 2 (successes→2) and excludes dispatch 3.
- [AC-144] narrated a defect that does not exist in the committed file (five entries with stray `+` diff markers, "5 of the 139 defined ACs"): zero lines begin with `+`, all criteria parse under `^- AC-nnn:`, and the defined count was 158, not 139. The criterion is restated as the positive invariant with the correct count (160 defined of 001–170, ten retired).
- [AC-060] swept every validation rule [V-1]–[V-7] into "aborts startup", including [V-3], which requires the config hash to be recorded in every `runs` row — a row created only after validation succeeds, so a V-3 violation cannot abort startup. The criterion is restricted to the abort-capable rules ([V-1], [V-2], [V-4]–[V-7]) with [V-3]'s exclusion stated.
- [AC-036] (and `verify_spec_test.md`'s copy) named a `hosts.per_host_unit` column as "non-NULL only in {ST-110, ST-120}": the [DOC-11 §1] schema defines no such column. The unit is an accounting concept over the `hosts.inflight` INT counter; the criterion is restated over that counter.
- [AC-165] duplicated [AC-167] in substance and falsely linked the [R-062] upsert landing to [AC-052]'s `urls_discovered_total` partition (which upsert landings never move [AC-098]); it is retired to a tombstone line. The same false linkage is removed from [AC-093] and [AC-167]. [AC-166] narrated a stale changelog defect with no fixture; it is restated as the executable pin (`503` + oversized `Retry-After` honored unclamped into ST-150 [R-111], [AC-024], [AC-156]).
- A fetch task awaiting an in-flight target-Host robots acquisition ([R-105] follower) held its [T-1] global unit while waiting, but the acquisition needs a global unit acquired before sending ([DOC-08 §2.2]): with the pool saturated the awaiter blocks the very unit the exchange needs — deadlock, contradicting §2.2's no-deadlock claim. The await is now unit-free (global unit released for the wait, re-acquired atomically before the next hop send).

### Consistency fixes

- The schema column is `hosts.next_allowed_fetch_at_mono` [DOC-11 §1] but 23 normative references in 10 documents spelled it `next_allowed_fetch_at` (dropping `_mono`, unlike sibling `due_at_mono`/`next_attempt_mono`). All 28 sites now use the schema spelling.
- The monotonic unit was never fixed anywhere: [DOC-13 §3] adds ms delays to `now` while [DOC-08 §2.3]/[R-103]/[R-111] added seconds-valued [CFG-040]/[CFG-044]/`Retry-After` raw to `*_mono` timestamps (a literal reading under-waits 1000×). [DOC-08 §2.1] now defines the monotonic unit as milliseconds once, and the three use sites carry their ×1000 conversions.
- [DOC-14]'s [CFG-039] row omitted the segment-boundary matching rule ("an entry path of `/foo` matches every path beneath it" would have admitted `/foobar`); the row now states the [DOC-06 §4] predicate (equal, or prefix followed by `/`).
- [DOC-07 §2]'s authoritative creation→ST-190 edge omitted the [CFG-038] condition: with [CFG-038]=false an out-of-scope candidate is dropped with no record. The edge now carries the qualifier.
- The `runs` table claim in [DOC-15 §4] ("durable aggregate record" with counts by state/error class) described columns the [DOC-11 §1] `runs` schema does not store; §4 now states `run_summary` events are log-only and `runs` carries configuration/lifecycle only. [R-402]'s `suspicious=true` lifetime (permanent until operator-cleared; no rule clears it) is now stated, so `suspicious_hosts` counts ever-flagged Hosts by definition.
- [R-400]'s operative predicate "global-unicast" was undefined and its enumeration missed IPv4-mapped IPv6 forms (`::ffff:127.0.0.1`, `::ffff:a9fe:a9fe`): mapped/6to4/NAT64 embeddings are now unwrapped and checked as the embedded IPv4 address, the predicate is anchored to the IANA special-purpose registries, and 198.18.0.0/15, 240.0.0.0/4, 192.0.0.0/24 are enumerated.
- [V-3]'s "canonical serialization" was defined nowhere (sole KB occurrence), leaving `config_hash` and every hash-seeded deterministic choice ([DOC-12 §4] jitter) irreproducible across implementations: [DOC-14] now fixes the canonical form (sorted keys, compact separators, list order preserved, shortest round-trip numbers).
- [DOC-17]'s Politeness section listed AC-034/AC-035/AC-036 interrupting numeric order (AC-034 before AC-010); the section is now numerically ordered. [README]'s AC category ranges (001–006, 050–059, …) no longer matched the section layout (AC-007/008 in Ingestion, AC-034–036 in Politeness, AC-062 in Extraction & storage, AC-063+ under Operations); the conventions text now describes the actual grouping. `verify_spec_test.md`'s three identically-titled `## AC-001/AC-096:` sections (three distinct normalization defects) are retitled distinctly, and its trailing AC-036 section moved into numeric position. [R-133] now records unacceptable hop targets (non-http(s)/userinfo) as resolved absolute strings, since they have no URL Identity to record [AC-056(b)].

### Completeness additions

- New [AC-168] pins the post-fetch parse-failure landing (`pages.parse_ok=false`, `parse_reason`=ERR-009 detail, no artifacts row, outcome still SUCCESS [T-4]) — the one error class with no landing criterion. New [AC-169] pins [FR-020] request headers (exact `User-Agent`=[CFG-018], `Accept-Encoding`, `From`, no cookies). New [AC-170] pins [R-400] rejection of IPv4-mapped non-global addresses and [CFG-041] deny entries (`ERR-004`, never connected).

### Housekeeping (efficiency)

- Consolidated twelve one-file-per-criterion presence tests (`test_ac001…`–`test_ac167…`, each asserting the identical exists-and-length template) into `tests/test_ac_presence.py`, preserving every assertion and adding AC-168/169/170. Substantive per-criterion tests (AC-004/005/006/007 key elements, AC-036 invariants, AC-037 retirement, AC-085/095/130/136/161/163–170 regressions) are unchanged. `tests/test_ac_verification.py` now asserts instead of returning booleans (pytest `PytestReturnNotNoneWarning` eliminated). All nineteen `version:` frontmatter fields and the KB version move from 1.35.0 to 1.36.0.

## 1.35.0 — 2026-12-11 (review pass: consistency, correctness, completeness)

### Correctness fixes

- The 1.34.0 `Clarification fixes` section contained a spliced bullet: the [DOC-09 §4] response-classification entry's opening line appeared twice (lines 61–62) and its tail (the UNKNOWN/`ERR-010` subcase discussion) resumed only after three unrelated bullets ([AC-125], [AC-126], [AC-128]) inserted mid-sentence — the continuation lines (`  hop refusal, but it is false …`) appeared as a dangling indented block with no bullet head. The bullet is reconstructed as one continuous entry, the three displaced bullets are restored to their own top-level items ahead of it, and a stray tab at `ST-150\t→` in the [AC-128] bullet is replaced with a space.
- `verify_spec_test.md` still described the [DOC-06 §2] normalization vector set as "50-case" in five places (the `## AC-096` heading, its narrative, the `AC-096` compliance check, the combined-normalization summary, and the hex-lowercase section), although the 1.34.0 entry at line 975 records that false claim as corrected to the eight-case set (a)–(h) in [DOC-06 §2] and [AC-001]. All five sites now read "eight-case", matching [DOC-06 §2], [AC-001] and [AC-146]'s own historical narration of the defect.
- `verify_spec_test.md`'s §3 once-retried-classes section attributed the two-consecutive-`ERR-003` outcome to [AC-024] in three places ("AC-024 compliance check", "AC-024 compliance verification" and the section's bullet list). [AC-024] is the `429`/`Retry-After` budget criterion; its own body mentions the double-`ERR-003` outcome only as a trailing cross-reference. The direct-fetch scenario is [AC-095] (`DOC-13 §1` ERR-003 row) and the redirect-upsert scenario is [AC-093], so the citations now name those criteria, leaving the genuine [AC-024] `429` compliance checks untouched.

### Consistency fixes

- Two rows in `verify_spec_test.md`'s `AC-096` normalization tables carried a surplus fifth cell against a four-column header (the "Fragment removal with combined normalization" and "Fragment removal in combined normalization" rows), rendering the trailing note as an unnamed column. The notes are folded into the `Normalized?` cell of each row, so every row in both tables has exactly four cells.
- The acceptance-criterion numbering gaps in [DOC-17] (AC-037, AC-038, AC-039, AC-044–AC-049) are now documented in the document header: AC-037 duplicated [AC-035], AC-038/AC-039 duplicated [AC-014]/[AC-015], and AC-044–AC-049 duplicated [AC-060] and [AC-059]–[AC-066] respectively; the surviving criteria keep their numbers so existing cross-references remain stable, and the retired numbers MUST NOT be reused.
- `spec/README.md`'s `last-updated` (2026-10-29) lagged the 1.34.0 release date (2026-12-11); it now reads 2026-12-11. All nineteen `version:` frontmatter fields and the KB version move from 1.34.0 to 1.35.0.

### Housekeeping

- Added `tests/test_no_false_50case_claim.py`, `tests/test_no_spliced_changelog_bullets.py`, `tests/test_ac_numbering_gaps_documented.py` and `tests/test_table_cell_counts.py` regression tests pinning the fixes above, and a `.gitignore` for `__pycache__/` and `.pytest_cache/` (the test suite is run with `python3 -m pytest tests/` from the repo root; every test also runs standalone via `python3 tests/test_*.py`).

## 1.34.0 — 2026-12-11 (review pass: consistency, deduplication, changelog consolidation)

### Clarification fixes

- The [DOC-09 §4] response-classification table's `429` and `5xx` retryable rows both state budget-conditioned landings with `urls.next_attempt_mono=NULL` when the retry budget is exhausted, as required by AC-106 and AC-136. The `429` row additionally specifies it honors `Retry-After` [R-111] unclamped within budget [DOC-13 §3]. A literal implementation re-arming a backoff timer on budget-exhausted 429 landings would strand records in ST-150 with `attempts ≥ [CFG-020]`, violating the "non-NULL `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085] and the AC-024 assertion that three consecutive `429` outcomes reach DEAD at the third occurrence. New verification in [verify_spec_test.md] documents the 429 Retry-After + budget exhaustion interaction across three consecutive responses, confirming that `Retry-After` is honored only within budget and not on the budget-exhausted ST-180 landing.
- [DOC-12 §4]'s freshness/recrawl formula still read "On success, a page's next recrawl time:", a v1.0.0 trigger scoped to the SUCCESS outcome, although its own 304-multiplier clause ("interval doubles per consecutive 304, capped at 4 × base_interval", with the count persisted as `urls.consecutive_unchanged` [DOC-11 §1]) is defined only for the UNCHANGED outcome of a `304` with a usable stored payload [R-121], and its "any full (non-304) 2xx success resets it (and the multiplier) to 0/1" comment names the reset boundary. [T-2] is outcome-blind ("a successful completion" commits `due_at_mono` and `consecutive_unchanged` for SUCCESS|UNCHANGED), and [AC-072]'s "or an UNCHANGED `304`" parenthetical already pins that the UNCHANGED completion installs the recrawl due time and returns the record to ST-100 when due [FR-050] — yet the authoritative formula those rules cite as the definition of a recrawl due time never qualified its "On success" trigger to the UNCHANGED outcome, and under [R-000] an implementer reading the formula literally could schedule recrawl for SUCCESS completions only: the UNCHANGED completion of [R-121] installs no due time, the ST-140→ST-100 due-time promotion [DOC-12 §1] has no trigger, the URL is never recrawled, and `urls.consecutive_unchanged` grows unboundedly without ever driving the 304 multiplier — a deterministic schedule divergence [NFR-006], [AC-033]. The trigger now reads "On a successful completion — outcome SUCCESS (2xx) or UNCHANGED (a `304` with a usable stored payload [R-121], including the UNCHANGED branch of the [R-144] cache-miss refetch)", covering both successful outcomes and excluding PERMANENT ones (the [R-144] double-304 cache miss [AC-059], [AC-101] installs no recrawl due time).
- New [AC-139] pins that the [DOC-12 §4] formula covers the UNCHANGED outcome: an UNCHANGED `304` completion under [CFG-025]>0 installs `due_at_mono` with the 304 multiplier (doubling per consecutive UNCHANGED, capped at 4 × [CFG-025]) and the ST-140→ST-100 promotion refetches the URL exactly as a plain 2xx success does [AC-072], [AC-033], while a PERMANENT outcome ([R-144] double-304 cache miss) lands ST-180 with `due_at_mono` NULL — the "Otherwise" branch of the §4 formula applies only to successful completions. An implementation of the former SUCCESS-only trigger that skips UNCHANGED completions fails this test even though it handles plain 2xx recrawl and the [R-144] PERMANENT case correctly. This is the same residual-summary defect [AC-089], [AC-104]–[AC-138] corrected elsewhere, left in the §4 formula whose own 304-multiplier comment names the outcome the "On success" trigger never covered.
- [DOC-17]'s [AC-137] case (a) — the [CFG-009]=1 3-hop-same-Host redirect fixture of the [DOC-00] Per-Host Concurrency entry — stated that a per-request metering implementation "would see 3 concurrent requests against H, violate [R-009], [FR-011(a)] and INV-3". No rule [R-009] exists in the KB: the R-0xx block is exhausted at [R-001]–[R-003] ([DOC-06 §1]), and [DOC-06 §2]'s rules run R-010/R-011, so R-004–R-009 are unassigned — every document is required to use the controlled vocabulary "exactly", and an acceptance criterion must not cite a rule that resolves to nothing. The citation now names the existing authorities for the same violation: [R-051] (a task holds at most one Host unit), [FR-011(a)] (the per-Host concurrency gate) and INV-3 (in-flight fetches to a Host never exceed Per-Host Concurrency).
- New [AC-138] pins the [R-112] host-counter consequence of the [DOC-09 §4] `429` and `5xx` rows that [AC-106] and [AC-136] state: the `hosts.consecutive_failures` increment fires on *either* landing — with [CFG-020]=2 a second consecutive `429` lands ST-180 with `urls.last_error_class='ERR-005'`, `urls.next_attempt_mono=NULL`, and the host counter incremented (backoff doubling [DOC-08 §4]) — and that a [R-062] redirect final-target upsert applies *no* host-counter effect to its pre-existing target, all host-side effects attributing to the Host of the exchange that produced the outcome [R-112], [AC-116]. An implementation that ties the increment to the ST-150 landing skips it on budget-exhausted 429/5xx landings, understating the host's dynamic backoff; one that applies the source attempt's counters to the upsert target double-attributes them.
- [DOC-00]'s controlled-vocabulary entry for **Per-Host Concurrency** still read "Max simultaneous in-flight HTTP requests to one Host (initial requests, redirect hops [R-131], robots.txt exchanges)". The sibling **Global Concurrency** entry in the same table was already task-based ("Max simultaneous in-flight HTTP tasks across all Hosts", a fetch task's single unit [T-1]..[T-2] spanning its hops [R-131] plus robots exchanges), and the normative rules agree: [R-051] "a task never holds two Host units", [R-131]'s release-before-acquire protocol (step 1: the responding Host's unit is released when its response arrives, so a multi-hop chain occupies at most one Host unit at a time), [R-212]'s unit accounting, and [T-2]'s single `hosts.inflight−1` per attempt. [AC-011] and [AC-035] pin it explicitly: "per-host inflight counts concurrent tasks, not individual HTTP requests". The entry is now defined in tasks/units, naming the same components (the task's per-Host unit [R-051] — transferred sequentially across redirect hops [R-131] — and robots.txt exchanges [DOC-08 §2.2]) while stating they are metered as units, not individual requests. An implementation following the former wording meters [CFG-009] in individual HTTP requests: a [CFG-009]=1 task following a 3-hop same-Host chain would see 3 concurrent requests against that Host and abort or serialize the chain, violating [R-051], [R-131], [R-212], [FR-011(a)] and INV-3 [AC-035] even though it handles single-request fetches and robots exchanges correctly. This is the same residual-summary defect [AC-089], [AC-104]–[AC-136] corrected in [R-051], [R-131], [R-212] and [AC-011]/[AC-035], left in the [DOC-00] entry every document is required to use "exactly". New [AC-137] pins the task/unit basis with the [CFG-009]=1 3-hop-same-Host case (a) and the two-task case (b).
- [DOC-09 §4]'s response-classification table: the `429` and `5xx` retryable rows were missing the `urls.next_attempt_mono=NULL` specification when the retry budget is exhausted, contradicting AC-106 and the normative [DOC-13 §3] procedure (the `3xx hop delayed` row already included this). Both rows now read "ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL` when the retry budget is exhausted", aligning them with the `ERR-018` row and [R-131] step-3 narration. An implementation omitting `urls.next_attempt_mono=NULL` would re-arm a backoff timer on budget-exhausted records, stranding records in ST-150 with `attempts >= [CFG-020]` and violating the "non-NULL `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085], even though it correctly honors `Retry-After` and the host-counter increment within budget.
- New [AC-106] pins that the [DOC-09 §4] response-classification table's retryable rows MUST state the landing conditioned on the retry budget exactly like the [R-131] ERR-018 row and the normative [DOC-13 §3] procedure: a `429` and a `5xx` land the record in ST-150 when `attempts < [CFG-020]` (the `429` honoring `Retry-After` unclamped [R-111]), but land it in ST-180 with `urls.last_error_class` recorded and `urls.next_attempt_mono=NULL` when the retry budget is exhausted [FR-052], [AC-024], [AC-085].
- [DOC-12 §4]'s freshness/recrawl formula still read "If [CFG-025]=0 the URL is never scheduled for recrawl (one-shot fetch). Otherwise: … `due_at_mono = fetch_complete_mono + interval`", a v1.1.0 blanket whose sole stated carve-out was [CFG-025]=0. The `Cache-Control: no-store` carve-out was added later in v1.31.0 to [R-221], mechanically restated in [T-2] and the [DOC-11 §1] `urls.due_at_mono` schema comment ("NULL for one-shot records ([CFG-025]=0, [R-221] no-store)"), and pinned by [AC-072], but §4 — the authoritative place an implementer computes a recrawl due time — was never qualified: its "Otherwise" branch prescribes `fetch_complete_mono + interval` for a no-store success with [CFG-025]>0, while [R-221] prescribes `due_at_mono` = NULL for that very completion. Per [R-000], the specific [R-221] rule wins over the level-4 §4 prose. The formula now names both one-shot carve-outs ([CFG-025]=0 and [R-221] no-store) before its "Otherwise" branch.
- New [AC-135] pins that a `200 OK` with `Cache-Control: no-store` under [CFG-025]>0 is fetched/stored/extracted normally [FR-043], [T-4] but leaves `urls.due_at_mono` NULL, suppresses the ST-140→ST-100 due-time promotion [DOC-12 §1] and stays terminal until a rediscovery refresh [FR-051], [R-052]; by contrast a plain 2xx/UNCHANGED-304 success installs the jittered due time and returns to ST-100 when due [FR-050], [AC-033], [AC-072]. An implementation following the former §4 "Otherwise" branch literally computes a due time for the no-store success, promotes and refetches it, contradicting [R-221], [T-2], the [DOC-11 §1] schema comment, [NFR-004]/[AC-086] and [AC-072] even though it handles [CFG-025]=0 and ordinary successes correctly. This is the same residual-summary defect [AC-089], [AC-104]–[AC-134] corrected elsewhere, left in the §4 formula those rules cite as the definition of a recrawl due time.
- [DOC-11 §1]'s `urls.last_seen_at` schema comment still read "most recent rediscovery [FR-051], [INV-5]", a v1.0.0 gloss that became incomplete when [R-062]'s redirect final-target completion upsert was qualified as explicitly **not** a rediscovery that nonetheless updates this column. The note was added to [INV-5] [DOC-03] and to [R-062] [DOC-07 §4] — twice, in the 1.32.0 and 1.33.0 changelog entries — yet the column's authoritative definition in the same [DOC-11 §1] table was never qualified, even though its three sibling comments were: `urls.last_error_class` [AC-089], `hosts.pages_crawled` [AC-116] and `urls.registrable_domain` [AC-119]. Per [R-000], the topic-doc rules [R-062]/[INV-5] override the stale column gloss. The comment now defines the column as a most-recent-sighting timestamp updated both by every rediscovery [FR-051] and by a [R-062] upsert onto a pre-existing record (which is not a rediscovery but still updates it), states that it is not a claim a rediscovery occurred, and recalls its retention-basis role [DOC-11 §6].
- New [AC-134] pins that a [R-062] upsert onto a pre-existing, never-rediscovered terminal record (ST-180/`ERR-014` or ST-190/`CAP_REACHED`) — reached through a gate-verified redirect chain [R-131] — MUST update that record's `last_seen_at` to the chain-completion sighting time, with all other field effects exactly those [R-062]/[T-2] name and no rediscovery `attempts`/`priority` reset [R-052]. Ordinary rediscovery still updates the column only [FR-051], [AC-058], and the column remains the retention basis when set [DOC-11 §6]. An implementation following the former comment literally skips the update for the non-rediscovery upsert, contradicting [R-062]'s "field effects are: `last_seen_at` updated" and [INV-5]'s "is not a rediscovery: it updates `last_seen_at`", failing [AC-026], [AC-083] and [AC-120] even though it handles ordinary rediscovery correctly. This is the same residual-summary defect [AC-089], [AC-104]–[AC-133] corrected in the sibling schema comments of the very same [DOC-11 §1] table, left in the `last_seen_at` column definition those rules cite.
- [DOC-05]'s NFR-007 still read "every fetch writes a structured log line [DOC-15]", a v1.0.0 general-doc blanket that the two immediately preceding bug hunts left untouched: [FR-025] [AC-131] and [DOC-09 §6] [AC-132] were qualified to attempts that reach a classified outcome, but NFR-007 — the general-doc observability target those topic docs implement — kept the unqualified "every fetch". The [DOC-15 §2] fetch-log fields (`outcome`, `error_class`, `http_status`, `timings_ms`) only exist for an attempt that reached a classified outcome: a crash mid-fetch counts the attempt at dispatch [T-1], [R-053] but produces none of them before the process dies, and [R-060], [DOC-13 §5] and [DOC-09 §6] forbid synthesizing them (the crash-exhausted ST-180 keeps `urls.last_error_class=NULL` [AC-121], [AC-089]); a send-time robots abort [R-054], [T-5] sends no request and is not a counted attempt [R-053], and a robots.txt exchange yields a gate verdict, not a page fetch [DOC-08 §2.2]. NFR-007 is now qualified to every fetch that reaches a classified outcome, with redirect hops [R-131] and the same-attempt [R-144] refetch folded into that one log line [R-133]; [DOC-15 §2] is qualified the same way.
- New [AC-133] pins the four cases: no synthesized fetch log at crash recovery, none for a send-time robots abort, none for a robots exchange, and exactly one for a chain/refetch attempt (never extra log lines). An implementation following the former NFR-007 clause literally invents an `outcome`, `error_class`, `http_status`, and `timings_ms` for an attempt that never reached a classification, reopening the defect [AC-131]/[AC-132] closed even though it emits correct lines for ordinary completions. This is the same residual-summary defect [AC-104]–[AC-132] corrected in [FR-025] and [DOC-09 §6], left in the general-doc observability target.
- [DOC-09 §6]'s FetchResult contract still read "Every attempt returns exactly:", a v1.0.0 blanket that the immediately preceding [FR-025] fix [AC-131] cites as the definition of "a classified FetchResult" while leaving the qualifier unstated in the contract itself. A crash mid-fetch counts the attempt at dispatch [T-1], [R-053] but produces no outcome before the process dies: [R-060], [DOC-13 §5] forbid fabricating a FetchResult, an `http_status`, timings, or an ERR-nnn class (the crash-exhausted ST-180 keeps `last_error_class=NULL` [AC-121], [AC-089]), and [T-2]/[FR-025] write no `fetch_events` row for it [AC-131]. A send-time robots abort [R-054], [T-5] likewise sends no request and writes no row (and is not a counted attempt [R-053]), and a robots.txt exchange yields a gate verdict rather than a URL FetchResult [DOC-08 §2.2]. The contract is now qualified to attempts that reach a classified outcome, with redirect hops [R-131] and the same-attempt [R-144] refetch folded into that single result [R-133]; [DOC-03]'s C5 FETCHER contract is qualified the same way.
- New [AC-132] pins the four cases: no synthesized FetchResult at crash recovery, none for a send-time robots abort, none for a robots exchange, and exactly one for a chain/refetch attempt (never extra results or `attempts` increments). An implementation following the former clause literally invents an outcome, status, timings, and error class for an attempt that never reached a classification, reopening the defect [AC-131] closed even though it emits correct results for ordinary completions.
- [DOC-04]'s FR-025 still read "The system MUST record every attempt as a fetch_event ...", a blanket obligation that cannot hold for an attempt interrupted by a crash: [T-1] counts the attempt [R-053], [DOC-13 §2], but the process dies before [T-2] can commit a `fetch_event`, and [R-060]/[DOC-13 §5] explicitly state that the crash wrote no fetch_event and no ERR-nnn class is fabricated (hence the classless crash-exhausted ST-180 [AC-121], [AC-089]). Per [R-000], the topic-doc crash rules [R-060], [DOC-13 §5] override the general-doc FR. FR-025 is now qualified to every attempt that reaches a classified FetchResult [DOC-09 §6], with the crash case, the send-time robots abort [R-054]/[T-5] (which rolls back the increment and is not a counted attempt [R-053]), and the one-row-per-attempt accounting for redirect chains [R-133] and same-attempt [R-144] refetches spelled out.
- New [AC-131] pins the crash case: a kill -9 in ST-110/ST-120 leaves `attempts` incremented but produces no `fetch_events` row, and startup recovery [R-060] must not fabricate a row or an error class; the first attempt that actually completes writes exactly one row. It also pins the send-time robots abort (no row, no counted attempt [AC-016]) and the redirect-chain/refetch one-row-per-attempt invariant. An implementation following the former FR-025 clause either invents an audit row and error class for a crashed attempt or writes a contentless placeholder, corrupting the `fetch_events` trail [DOC-11 §1].
- [DOC-07 §1]'s ST-190 meaning cell still read "Never crawled", a v1.0.0 gloss
  that predates two later rules. [R-103] sweeps ST-150 records — each with at
  least one counted fetch attempt [R-053] — into ST-190/`ROBOTS_UNKNOWN_TIMEOUT`,
  and such a record can even carry a stored `pages` row from an earlier
  completed cycle (ST-140 → ST-100 recrawl [FR-050] → retryable failure →
  ST-150 → sweep). [R-062] additionally overwrites pre-existing ST-190 records
  with a fetch-outcome state, clearing `exclude_reason`, so ST-190 is neither
  "never crawled" nor a permanent landing. The gloss now states the accurate
  invariant (not eligible for crawling; reason code required) together with
  the specific entry paths; per [R-000] the §2 transition table remains
  authoritative for the full set of edges.
- New [AC-130] pins the swept-ST-150 case: a fetched record with a fetch_event
  and `attempts=1` moves to ST-190/`ROBOTS_UNKNOWN_TIMEOUT` after a continuous
  robots failure, with its attempt history — and, in the stronger variant, its
  stored page — preserved, and remains overwritable by [R-062]. An
  implementation that skips ST-150 in the [R-103] sweep because "those were
  already crawled" fails [DOC-07 §2]'s `ST-150 ─► ST-190` edge.
- [DOC-05] NFR-011 still required `inflight` counts to be "rebuilt conservatively"
  on restart, but [R-060] [DOC-07 §4] mandates a precise rebuild to exactly 0
  for every Host — "exact, not merely conservative". A conservative over-count
  would strand Host slots forever (crashed {ST-110, ST-120} tasks and robots
  exchanges are gone and no [T-2] will release their slots), deadlocking
  dispatch and violating INV-3 that NFR-011 exists to protect. Per [R-000] the
  topic-doc rule [R-060] overrides the general-doc requirement, so NFR-011 now
  states the exact-zero rebuild and its rationale.
- New [AC-129] pins the restart inflight rebuild to exact-zero: two in-flight
  ST-110 fetches plus one in-flight robots exchange at kill -9 leave every
  `hosts.inflight = 0` after recovery, politeness preserved, and fresh dispatches
  admitted immediately; a conservative non-zero rebuild fails.
- The [DOC-11 §1] `hosts.pages_crawled` schema comment cross-reference: the column comment now explicitly reinforces [AC-116] prohibition against reading it as "lifetime successful page fetches on this host"; the comment's attribution per [R-112] to the final hop's Host for cross-chain attribution is now explicitly called out, preventing misinterpretation that could grant undeserved priority bonuses [DOC-12 §2] or perturb dispatch ordering [FR-010].
- New [AC-125] pins the deterministic shape-counter rebuild at startup from URL Records via `host_key` index [R-042], verifying that excluded ST-190/`TRAP_PATH_BUDGET` records are included in the counter just as ST-100 records are, and that the global cap [CFG-005] correctly excludes ST-190 from the non-EXCLUDED count.
- New [AC-126] pins the enqueue-time global-cap vs per-domain-cap dualism with ST-100/ST-150 coexistence: the global cap [CFG-005] counts non-EXCLUDED states inclusive of ST-100 and ST-150, while the per-domain check [CFG-006] and dispatch-time gate [FR-011(e)] exclude both ST-100 and ST-150 from successes(D)+inflight(D) evaluation, making the gate authoritative only after records transition into {ST-130,ST-140}.
- New [AC-128] pins the once_retried_classes field clearing on DEAD → ST-100 operator reset: the runtime API clears `once_retried_classes` when `attempts` resets to 0 [R-232], resetting the yes-once gate for subsequent retries; the ST-150 → ST-100 backoff-elapsed transition [AC-127] preserves the field, creating a distinct field-hygiene invariant between the two exits.
- [DOC-09 §4]'s response-classification table evaluated top-down, first
  matching row applying, and its `3xx hop blocked by target Host robots` row
  read `permanent | chain terminates at that hop; source → ST-180, ERR-017
  [R-131]`. That is a blanket class→action mapping for *every* robots-based
  hop refusal, but it is false for the UNKNOWN/deferred subcase: [R-131]
  distinguishes a target whose robots verdict is DISALLOW (PERMANENT,
  `ERR-017`, source → ST-180, target never fetched) from a target whose verdict
  is UNKNOWN because the Host is deferred [DOC-08 §2.3]. The latter aborts the
  chain as a RETRYABLE `ERR-010` outcome governed by the ordinary [DOC-13 §3]
  retry procedure — source → ST-150 with a backoff `next_attempt_mono` while
  `attempts < [CFG-020]`, or ST-180 with `urls.last_error_class='ERR-010'` and
  `next_attempt_mono=NULL` at budget exhaustion — no request sent to the
  deferred Host, no `Retry-After` and no [ERR-018] target-Host-window floor,
  next attempt re-running the chain from the source, `consecutive_failures`
  unchanged [R-112]. The URL-level retryable case was added to [R-131] and
  qualified in the [DOC-13 §1] `ERR-010` row [AC-112], the R-131 narration
  [AC-115], and the [AC-017]/[AC-070] acceptance tests [AC-118] — but the
  [DOC-09 §4] row those rules' cross-references point at was never split, so it
  still denies any retry semantics to the one robots-hop outcome that carries
  them. A literal implementation of that row classifies the UNKNOWN/deferred
  abort as PERMANENT/`ERR-017`/ST-180: it never re-dispatches the chain,
  lands a RETRYABLE outcome as a permanent DEAD record, and fails [AC-017],
  [AC-070], [AC-112], [AC-115], [AC-118] and [R-131] even though it handles the
  ordinary DISALLOW case correctly. The row is now split into the DISALLOW
  PERMANENT/`ERR-017` case and the UNKNOWN RETRYABLE/`ERR-010` case with the
  budget-conditioned landing spelled out; new [AC-123] pins both cases. This
  is the same residual-summary defect [AC-104]–[AC-122] corrected in the
  `304`, `429`, `5xx` and `200`–`299` rows of the very same [DOC-09 §4] table.

### Correctness fixes

- The [DOC-13 §4] dead-letter summary's two-lawful-exits clause ("An operator MAY reset a URL to ST-100 via the runtime API" and "the redirect final-target completion upsert [R-062]") MUST be understood as complementary, not exclusive: both paths operate independently — the operator reset is an audited manual action, the upsert is an automatic gate-verified chain completion. An implementation that treats the upsert as "forbidden automated re-activation" or that refuses to move a pre-existing ST-180 record out of ST-180 without an audited operator action violates [R-062], [FR-051], [R-052] and [AC-026], [AC-061], [AC-079], [AC-087], [AC-093], [AC-120], [AC-121] — the DEAD set is not uniformly class-bearing or uniformly exit-restricted. This expands on [AC-121]'s pin of the classless crash-exhausted landing, ensuring the two named exits of §4 are the only automation-permitted exit routes, and neither blocks the other.
- AC-122: The [DOC-13 §4] dead-letter summary names exactly two exits from ST-180, and both are necessary for a conformant implementation. (a) An audited operator MAY reset a URL to ST-100 via the runtime API — this clears `attempts` to 0, sets `due_at_mono` := now, clears `last_error_class` and any stale `next_attempt_mono`, and recomputes priority per [DOC-12 §2]. (b) The redirect final-target completion upsert [R-062] overwrites a pre-existing terminal record (ST-180 or ST-190) with the fetch-outcome state (ST-130, ST-150, or ST-180) once the chain reached that target and its gates were re-checked per hop [R-131]; this is not "automated re-activation" but a gate-verified fetch record that progress ST-180→ST-130→ST-140→ST-100 via ordinary recrawl/rediscovery paths. Both exits are required: omitting the upsert path leaves ST-180 records permanently stuck when a redirect chain's final target completes successfully, and omitting the operator-reset path leaves no mechanism for audited manual recovery [DOC-13 §4]. This test pins the two-exit model against implementations that interpret §4's summary as either a blanket "retain last error class" or a flat "forever DEAD" prohibition.
- [DOC-13 §4]'s dead-letter summary opened with the blanket claim that
  "ST-180 records retain last error class." That clause was written in
  v1.0.0. When crash classification was introduced (v1.8.0), [R-060]
  qualified it: a record whose final allowed attempt was in flight at
  crash time is reclassified at startup with attempts ≥ [CFG-020] ⇒ ST-180
  and `last_error_class = NULL`, because the crash wrote no fetch_event and
  no ERR-nnn class is fabricated. The sibling statements that cite §4 as
  authority were all qualified — [DOC-13 §5], the [DOC-11 §1]
  `urls.last_error_class` schema comment ("NULL for crash-exhausted ST-180
  records [R-060]") and [AC-089] — but §4's opening clause, the authoritative
  dead-letter summary they point to, was never updated. Read literally it
  tells an implementer that ST-180 always carries a class, so the
  crash-exhausted record of (a) either gets a fabricated ERR-nnn class,
  violating [R-060] and [AC-089], or the mandated NULL is rejected,
  breaking the schema's documented NULL case. The DEAD set is not uniformly
  class-bearing. §4 now names the crash exception, and new [AC-121] pins
  the classless crash-exhausted landing against the class-bearing
  PERMANENT / budget-exhausted RETRYABLE landings and the operator reset.
  This is the same residual-summary defect [AC-089], [AC-104]–[AC-120]
  corrected in [R-060], [DOC-13 §5], the [DOC-11 §1] schema comment and
  [AC-089] when the crash-classification reclassification was introduced:
  the dead-letter summary those rules cite as authority was left blanket.
- [DOC-13 §4]'s dead-letter summary read: ST-180 records "are excluded from
  scheduling forever, except: an operator MAY reset a URL to ST-100" and
  "Automated re-activation of DEAD URLs is forbidden." That was written in
  v1.0.0. When [R-062]'s redirect final-target completion upsert gained its
  pre-existing-record semantics in v1.9.0 — a terminal ST-180/ST-190 record is
  overwritten with the fetch-outcome state (ST-130/ST-150/ST-180) on a
  completed, gate-verified fetch — the sections that cite [DOC-13 §4] as
  authority were qualified: [R-062] now states the overwrite "is neither the
  forbidden automated re-activation of [DOC-13 §4] nor a rediscovery under
  [FR-051]", and [FR-051] and [R-052] now state the upsert "is not a
  rediscovery" and is governed by [R-062]. [DOC-13 §4] itself, the summary
  those rules point to, was never updated: it still presents the audited
  operator reset as the only exit from ST-180 and still forbids the very
  transition [R-062] mandates. An implementation following it literally
  refuses to overwrite a DEAD final target, discarding a gate-verified
  `pages` row and leaving the resource permanently dead; a RETRYABLE upsert
  that should land ST-150 is kept in ST-180 with no backoff. The section now
  names both exits — the operator reset and the [R-062] upsert — and makes
  clear that a plain rediscovery of a DEAD record still updates
  `last_seen_at` only [FR-051], [R-052], while automated re-activation is
  otherwise forbidden; new [AC-120] pins the success, retry and plain-rediscovery
  cases. This is the same residual-summary defect [AC-089], [AC-104]–[AC-119]
  corrected in the narrative rules that cite this section, but left in the
  dead-letter summary they cite.
- [DOC-11 §1]'s `urls.registrable_domain` schema comment described the column
  as "eTLD+1; per-domain success cap key [FR-005]". Read as the column's
  definition, that computes a Public Suffix List eTLD+1 for *every* Host. But
  [DOC-00]'s controlled-vocabulary definition of Registrable Domain states
  that "for a Host that is an IP literal, the Registrable Domain is the
  canonical literal string itself [R-003]", and [R-003] reiterates that the
  Registrable Domain of an IP-literal Host is the canonical literal used for
  the URL Identity and the `host_key`. That carve-out was added to [DOC-00]
  and [R-003] when IP-literal seeds were defined, and pinned at the
  scope/cap-gate boundary by [AC-057] and by the RFC 5952 canonicalization
  criteria [AC-096], [AC-097] (one scope verdict, one [CFG-006] per-domain
  accounting key), but the schema comment — the column's authoritative
  definition — was never qualified. An implementation following it literally
  has no PSL rule to apply to an IP literal (`127.0.0.1`,
  `[2001:db8::1]`): the value is implementation-defined (the host is
  rejected, or a fragment such as `1`/`0.1` is stored), splitting one
  IP-literal domain across several [CFG-006] cap keys or breaking
  SEED_DOMAINS scope matching [AC-057], even though it handles name-based
  hosts correctly. The comment now states the PSL eTLD+1 rule for name-based
  Hosts and the canonical-literal rule for IP-literal Hosts, citing
  [DOC-00]/[R-003]; new [AC-119] pins both the name-based case and the
  IPv4/IPv6-literal cases. This is the same residual-summary defect
  [AC-089], [AC-104]–[AC-118] corrected in the sibling `urls.last_error_class`,
  `urls.due_at_mono` and `hosts.pages_crawled` schema comments of the very
  same [DOC-11 §1] table.
- [DOC-17]'s `AC-017` and the UNKNOWN branch of `AC-070` — the authoritative
  acceptance tests for the URL-level `ERR-010` (robots-deferred hop) abort —
  stated that "the source → ST-150" unconditionally. Read literally, that
  lands every such abort in ST-150 even when `attempts` has reached
  `[CFG-020]`. But [DOC-13 §3] conditions *every* RETRYABLE landing on the
  retry budget: ST-150 with a backoff `next_attempt_mono` while
  `attempts < [CFG-020]`, and ST-180 with `urls.last_error_class` recorded
  and `next_attempt_mono=NULL` at exhaustion ([FR-052], [AC-024],
  [AC-085]). The normative [DOC-09 §3] R-131 narration [AC-115] and the
  [DOC-13 §1] `ERR-010` taxonomy cell [AC-112] were already qualified to
  this conditional, and both explicitly cite [AC-017]/[AC-070] as the
  authority that the abort is RETRYABLE and governed by [DOC-13 §3] —
  yet the landing clause of those two cited criteria was never updated.
  An implementation following the former "source → ST-150" clause as
  authoritative re-arms a backoff timer on a record whose `attempts`
  equals `[CFG-020]`, re-dispatches the chain beyond the retry budget, and
  strands a record in ST-150 whose ST-150→ST-100 promotion requires
  `attempts < [CFG-020]` [DOC-12 §1], violating the "non-NULL
  `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085]
  even though it lands the within-budget case correctly. Both criteria
  now condition the landing on the retry budget (no `Retry-After`, no
  [ERR-018] target-Host-window floor); new [AC-118] pins both the
  within-budget ST-150 case (a) and the budget-exhausted ST-180 case (b),
  including the pre-send UNKNOWN case of [AC-070]. This is the same
  residual-summary defect [AC-104]–[AC-117] corrected in the [DOC-09 §4]
  and [DOC-07 §2] tables, [FR-003], the [DOC-13 §1] taxonomy cells, the
  [DOC-08 §2.3] table, the [DOC-09 §3] R-131 narration, the [DOC-11 §1]
  schema comments and the binding [DOC-02] `DEC-006`, left in the two
  acceptance tests themselves: the budget-exhausted ST-180 landing was
  added to [DOC-13 §3] and propagated to the class-definition tables and
  narrations, but the two criteria cited as its authority kept their
  unconditional landing wording.
- [DOC-02]'s `DEC-006` — a *binding* design decision ([DOC-02] §intro: "Each
  decision is binding unless explicitly revised") — stated that "non-HTML
  types are stored (if under caps) but parsed only for metadata headers."
  Read as the storage contract, that stores every under-cap non-HTML payload.
  But [FR-041] mandates storing a non-HTML payload *iff* `[CFG-028]=true`
  and the type is in the effective allowed list [R-143], with types outside
  that list classified PERMANENT/`ERR-008` and the payload **discarded**
  (never stored, never parsed) — [ERR-008]'s "not stored or parsed; ST-180",
  and the [DOC-09 §4] `200`–`299` row [AC-109]. With `[CFG-028]=false` the
  effective allowed list is empty [R-143], so *no* non-HTML type is stored;
  even with `[CFG-028]=true`, types outside the fixed set (e.g.
  `application/zip`) are discarded. An implementation following the former
  DEC-006 clause as authoritative would write a blob and commit a ST-130
  success for a `200` serving `application/pdf` under `[CFG-028]=false` —
  fabricating a `pages` row the configuration forbids, inflating the Content
  Store and `pages` accounting, and reusing the ST-130 "2xx with payload
  stored" success edge [DOC-07 §2] — while failing [FR-041], [R-143] and
  [AC-029] even though it parses allowed types correctly. The decision now
  qualifies storage to the [R-143] effective allowed list and spells out the
  PERMANENT/`ERR-008` discard for out-of-list types; new [AC-117] pins both
  the allowed-store case (a) and the `[CFG-028]=false` / out-of-list discard
  case (b). This is the same residual-summary defect [AC-104]–[AC-109],
  [AC-116] corrected in the [DOC-09 §4] summary table and the [DOC-11 §1]
  schema comments, left in `DEC-006`: [FR-041] already cites [DEC-006] only
  for the *parsing* clause, so its blanket storage clause was never
  qualified when the `CFG-028`/`R-143` allow-list and its `ERR-008` discard
  were introduced.
- [DOC-11 §1]'s `hosts.pages_crawled` schema comment described the column as
  "lifetime successful page fetches (SUCCESS|UNCHANGED) on this host". Read as
  the column's definition, that attributes a successfully committed `pages`
  row to the Host of that row's own URL identity. But [R-112] mandates that
  all host-counter effects (`pages_crawled`, `consecutive_failures`) for a
  redirect chain attribute to the Host of the exchange that produced the
  outcome — the final hop's Host — with "the source Host's counters
  unaffected"; [T-2] restates this ("the same Host whose unit is
  decremented") and commits two `pages` rows for a chain success (the
  source's and the final target's [R-062]). A literal implementation of the
  former comment increments `pages_crawled` on both hosts of a cross-host
  chain A→B, granting Host A an undeserved `+ 50 if pages_crawled > 0`
  priority bonus [DOC-12 §2] and perturbing priority-ordered dispatch
  [FR-010], [AC-018], even though it handles same-host fetches correctly.
  The comment now attributes the counter per [R-112]/[T-2] (final hop's
  Host for a chain; source Host unaffected), and new [AC-116] pins both the
  cross-host and same-host cases. This is the same residual-summary defect
  [AC-089] corrected in the sibling `urls.last_error_class` schema comment
  of the same [DOC-11 §1] table — that comment was qualified with its
  [R-062]/[T-2] exceptions while this one was left with its blanket
  "on this host" wording.
- [DOC-09 §3]'s R-131 first paragraph narrated the URL-level `ERR-010`
  (redirect hop whose target Host is robots-deferred, robots verdict
  UNKNOWN) abort as "source URL → ST-150 under normal retry accounting
  [DOC-13 §3]". That is a blanket class→action landing, but `ERR-010`
  here is a RETRYABLE outcome [AC-017], [AC-070], so at
  `attempts ≥ [CFG-020]` the normative [DOC-13 §3] procedure lands the
  record in ST-180 with `urls.last_error_class='ERR-010'`,
  `urls.next_attempt_mono=NULL` and no backoff timer [AC-024], [AC-085],
  [DOC-12 §1] — exactly as the [DOC-13 §1] `ERR-010` row now states
  [AC-112]. A literal implementation of the former clause re-arms a
  backoff timer on a budget-exhausted record and re-dispatches the chain
  beyond [CFG-020], stranding a record whose `attempts` equals
  [CFG-020] in ST-150 (the ST-150→ST-100 promotion requires
  `attempts < [CFG-020]` [DOC-12 §1]) and violating the "non-NULL
  `next_attempt_mono` only in ST-150" field-hygiene invariant [AC-085],
  even while handling the within-budget `attempts < [CFG-020]` case
  correctly. The clause was left an unconditional "→ ST-150" when the
  budget-exhausted ST-180 branch was added to [DOC-13 §3] and to the
  class-definition tables, the same residual-summary defect [AC-102]–
  [AC-114] already corrected in the [DOC-09 §4] `429`/`5xx` rows
  [AC-106], the R-131 step-3 `ERR-018` narration [AC-103] (which fixed
  the sibling clause of this very rule) and the [DOC-13 §1] summary
  cells [AC-112]–[AC-114]. The `ERR-010` narration is now conditioned on
  the retry budget — ST-150 with a backoff `next_attempt_mono` below
  budget, ST-180 with `next_attempt_mono=NULL` at budget exhaustion, no
  `Retry-After` and no [ERR-018] target-Host-window floor — and new
  [AC-115] pins both landings and documents how the former blanket
  stranded and double-dispatched the record.
- [DOC-13 §1]'s error taxonomy table listed `ERR-003` (TLS_ERROR)
  with `Retryable = yes (once)`. That cell is the class→action mapping
  an implementation consults for a TLS failure, but it is false for one
  subcase: the row's own Notes state "cert verification failures are
  PERMANENT immediately," and certificate verification is mandatory
  and fail-closed [DOC-09 §1], [DOC-16 §2]. A deterministically invalid
  certificate (untrusted, expired, or wrong-host) cannot be repaired by
  retrying, so that subcase MUST be PERMANENT — `outcome=PERMANENT`,
  `error_class='ERR-003'`, `urls.last_error_class='ERR-003'`, source →
  ST-180 immediately with no retry, no backoff timer [DOC-13 §4] and no
  `once_retried_classes` append — leaving the Host's
  `consecutive_failures` unchanged [R-112], [R-231]. A transient TLS
  handshake failure (e.g. a [CFG-013] handshake timeout [DOC-09 §2])
  remains RETRYABLE at most once per attempt cycle under the yes-once
  gate [R-232] and the ordinary [DOC-13 §3] procedure. The cell was
  left a blanket `yes (once)` when the yes-once machinery was added, so
  an implementation following it as authoritative classifies a cert
  verification failure as retryable: it appends ERR-003 to
  `once_retried_classes`, re-arms a backoff timer and re-dispatches a
  handshake that will fail verification again, reaching ST-180 only
  after the second occurrence (or [CFG-020] attempts) and incrementing
  `consecutive_failures` along the way — contradicting the fail-closed
  TLS mandate [DOC-09 §1] and the row's own Notes, and failing [AC-095],
  [R-112] and the PERMANENT case even while handling the ordinary
  transient handshake failure correctly. The `Retryable` cell is now
  qualified to "yes (once), except cert verification failure" with the
  transient ST-150/ST-180 and cert-failure ST-180 landings spelled out,
  and new [AC-114] pins both cases and documents how the former
  blanket `yes (once)` stranded and double-counted the record. This is
  the same residual-summary defect [AC-104]–[AC-113] corrected in the
  DOC-09 §4, DOC-07 §2 and DOC-08 §2.3 summary tables and in [FR-003],
  left in the `Retryable` cell of the [DOC-13 §1] taxonomy table.
- [DOC-13 §1]'s error taxonomy table listed `ERR-001` (DNS_FAILURE)
  with `Retryable = yes`. That cell is the class→action mapping an
  implementation consults for a DNS failure, but it is false for one
  subcase: the row's own Notes state "NXDOMAIN is NOT retried
  (permanent)", and the security-level rule [R-403] mandates that a
  definitive NXDOMAIN is PERMANENT — `outcome=PERMANENT`,
  `error_class='ERR-001'`, source → ST-180 immediately with no retry and
  no backoff timer. [R-403] is a DOC-16 security rule and therefore has
  the highest precedence [R-000]; a transient DNS failure (timeouts,
  SERVFAIL) remains RETRYABLE under the ordinary [DOC-13 §3] procedure,
  and the Host's `consecutive_failures` is incremented only for that
  transient case, not for NXDOMAIN [R-112]. The cell was left a blanket
  `yes` when DNS-resolution timeouts were mapped to ERR-001, so an
  implementation following it as authoritative retries NXDOMAIN:
  re-arming a backoff timer and re-dispatching a hostname that will
  never resolve, reaching ST-180 only after [CFG-020] attempts and
  incrementing `consecutive_failures` along the way — contradicting
  [R-403]'s PERMANENT mandate and [R-112]'s counter exclusion, and
  failing [AC-024] and the NXDOMAIN case even while handling the
  ordinary transient DNS failure correctly. The `Retryable` cell is now
  qualified to "yes, except NXDOMAIN" with the transient ST-150/ST-180
  and NXDOMAIN ST-180 landings spelled out, and new [AC-113] pins both
  cases and documents how the former blanket `yes` stranded and
  double-counted the NXDOMAIN record. This is the same residual-summary
  defect [AC-104]–[AC-112] corrected in the DOC-09 §4, DOC-07 §2 and
  DOC-08 §2.3 summary tables and in [FR-003], left in the `Retryable`
  cell of the [DOC-13 §1] taxonomy table.
- [DOC-13 §1]'s error taxonomy table listed `ERR-010` (ROBOTS_DEFERRED)
  with `Retryable = n/a`. The Notes column already records the URL-level
  case — "URL-level only as the redirect-hop abort class [R-131]" — but
  that case is a RETRYABLE outcome: [R-131] aborts the chain as
  `outcome=RETRYABLE`/`ERR-010` with the source → ST-150 under normal
  [DOC-13 §3] retry accounting (or ST-180 when [CFG-020] is exhausted),
  no request sent to the deferred Host, and the next attempt re-running
  the chain [AC-017], [AC-070]. `n/a` is correct only of the Host-level
  case (an UNKNOWN verdict for page dispatches, where no URL state change
  occurs [DOC-08 §2.3]). The changelog entry that introduced the URL-level
  case updated only ERR-010's Notes and left the `Retryable` cell at `n/a`,
  so the cell an implementation consults as the class→action mapping
  still denied any retry semantics to the one URL-level retryable class
  in the table — every other URL-level retryable class is marked
  `yes`/`yes (once)`. A literal implementation would neither land the
  source in ST-150 with backoff nor retry the chain, stranding the record
  and failing [AC-017], [AC-070], [R-131] and the RETRYABLE branch of
  [DOC-13 §3], even while handling the ordinary Host-level deferral
  correctly. The `Retryable` cell is now split into "host-level: n/a;
  URL-level: yes" with the ST-150/ST-180 landing spelled out, and new
  [AC-112] pins both cases (including the unchanged
  `hosts.consecutive_failures` per [R-112]) and documents how the former
  blanket `n/a` stranded the URL-level abort. This is the same
  residual-summary defect [AC-104]–[AC-111] corrected in the DOC-09 §4,
  DOC-07 §2 and DOC-08 §2.3 summary tables and in [FR-003], left in the
  [DOC-13 §1] taxonomy table.
- [FR-003] (DOC-04 §Ingestion & scope) read "For every normalized URL
  passing the Scope predicate ([DOC-06 §4]) the system MUST create a URL
  Record in state ST-100." "Passing the Scope predicate" (IN_SCOPE) is not
  the same as passing all filters: [DOC-06 §5] applies the trap filters
  (URL blocklist, param blocklist, path budget, depth limit) precisely
  **to IN_SCOPE URLs**, landing failures in ST-190; [FR-005] records
  IN_SCOPE discoveries that breach the global/per-domain caps as
  ST-190/`CAP_REACHED`; and [DOC-07 §2] encodes the split with two distinct
  creation edges — "filters passed [FR-003]" to ST-100 and "scope/trap/
  blocklist filter failed … or enqueue-time cap reached [FR-005]" to
  ST-190. The blanket clause asserted the wrong state (ST-100 instead of
  ST-190) for a whole class of in-scope URLs; a literal implementation
  would enqueue and fetch an in-scope URL that matched a trap pattern or
  breached a cap, defeating [R-040], the [CFG-005]/[CFG-006] hard caps and
  the ST-190 reason-code accounting. [FR-003] is now qualified to require
  ST-100 only for new identities that pass scope **and** all trap filters
  and enqueue-time caps, with in-scope filter/cap failures explicitly
  routed to ST-190. New [AC-111] pins both the param-blocklist trap case
  (IN_SCOPE `?sid=` URL ⇒ ST-190/`TRAP_PARAM`, never enqueued) and the
  [CFG-005] global-cap case (IN_SCOPE discovery ⇒ ST-190/`CAP_REACHED`,
  non-EXCLUDED count unchanged), and documents how the former blanket
  clause enqueued and fetched both.
- The [DOC-08 §2.3] status-interpretation table maps a robots.txt final
  response to a verdict, and its verdict feeds the Host's `robots_state`
  gate [R-106]. A later review pass (recorded above) deliberately reserved
  UNKNOWN for "5xx, transport failures, and body-decode failures (e.g.
  Content-Encoding)", and the `5xx`/network-error bullet of the same table
  lists "body that fails to decode" as an UNKNOWN trigger. The `2xx`
  bullet, however, still read "a 2xx body always yields a rule set … a 2xx
  body never yields UNKNOWN," a leftover blanket label from the earlier
  "a 2xx body always parses" fix. A `200` robots.txt body carrying a
  `Content-Encoding` the crawler cannot decode is simultaneously a 2xx body
  and a body-decode failure, so the two bullets demand opposite verdicts:
  the blanket clause parses the undecodable bytes as an empty rule set and
  returns ALLOW, while the decode-failure rule mandates UNKNOWN and Host
  deferral. A literal implementation of the former defeats fail-closed
  robots handling [DEC-007], opens the Host to page fetches during what
  should be a deferral, and contradicts [R-106] (whose "parsed 2xx ⇒ OK"
  presupposes a body that actually decodes). The `2xx` bullet is now
  qualified: only a 2xx body that decodes successfully is guaranteed to
  yield a rule set and never UNKNOWN, while a decode-failed 2xx body is
  explicitly routed to the next bullet's UNKNOWN/deferral outcome. New
  [AC-110] pins both the decodable-2xx ALLOW/OK case and the decode-failed
  2xx UNKNOWN/DEFERRED case, and documents how the former blanket clause
  re-opens the fail-closed defect.
- The [DOC-09 §4] response-classification table is evaluated top-down with
  the first matching row applying, and its `Class` column feeds the
  `FetchResult` outcome and completion landing [DOC-09 §6]. The bug hunts
  that qualified the `304`, `429` and `5xx` rows (adding [AC-104],
  [AC-106], [AC-107], [AC-108]) never touched the `200–299` row, which
  still read `success | store payload [FR-043] → ST-130` for every
  successful status. That blanket claim is false for a `200` serving a
  non-HTML type outside the effective allowed list [R-143]: [R-143]
  mandates the payload is discarded and the outcome is `ERR-008`
  [DOC-13 §1], [FR-041] classifies it PERMANENT/`ERR-008`, the `ERR-008`
  taxonomy row says "not stored or parsed; ST-180", [AC-029] pins
  `[CFG-028]=false` + `application/pdf` to no blob and ST-180, and the
  [DOC-07 §2] ST-120→ST-130 edge is itself qualified "2xx with payload
  stored." A literal implementation of the former row stored a payload
  the configuration says MUST be discarded, emitted OUTCOME=SUCCESS and
  landed the record in ST-130, inflating the Content Store and `pages`
  accounting and failing [FR-041], [R-143] and [AC-029]. The row is now
  split into two disjoint cases — HTML or an allowed non-HTML type
  (`success`, store payload, ST-130) versus a non-HTML type outside the
  effective allowed list (`permanent`, `ERR-008`, payload discarded,
  ST-180) — and new [AC-109] pins both the ordinary success case and the
  disallowed-type PERMANENT case.
- The bug hunts that qualified the [DOC-09 §4] 304 row's Action cell, [R-121]
  [DOC-08 §5], the [R-130] parenthetical [DOC-09 §3], the [DOC-13 §1]
  `ERR-014` definition, and the [DOC-07 §2] transition table for the [R-144]
  double-304 cache-miss outcome (adding [AC-101], [AC-104], [AC-107]) never
  touched the **Class** cell of the [DOC-09 §4] 304 row itself. That cell still
  read `success-unchanged` — a blanket outcome label false for the one 304
  outcome the spec mandates be PERMANENT: a 304 with no usable stored payload
  whose single permitted unconditional refetch [R-144] also returns 304 must
  land ST-180 with `error_class='ERR-014'` [AC-059], [AC-101]. The row is
  evaluated top-down and its Class column is the outcome class (compare the
  `permanent`, `retryable`, `per cause` and `— (never an outcome)` cells of the
  other rows, and the `FetchResult` outcome enum [DOC-09 §6]); a literal
  implementation reading that Class cell classified the double-304 as
  SUCCESS/UNCHANGED — reusing a payload hash that by that outcome's own premise
  does not exist, resetting the Host's `consecutive_failures` [R-112], [R-231]
  even though a PERMANENT outcome must leave it unchanged, and self-
  contradicting the very same row's Action cell and the [DOC-07 §2]
  ST-120→ST-180 permanent-failure edge. The Class cell now states the
  conditional outcome — UNCHANGED in the ordinary case, PERMANENT/`ERR-014` on
  the [R-144] double-304 cache miss — and the 304 cross-reference in the '3xx
  outside the followable set' row no longer calls it unconditionally the
  'success-unchanged row'. New [AC-108] pins the row's classification in both
  the ordinary UNCHANGED case and the double-304 PERMANENT case, including the
  host-counter side effect.
- The bug hunt that qualified [R-121] [DOC-08 §5] and the [DOC-09 §4] 304
  row for the [R-144] double-304 cache-miss outcome, and added [AC-104],
  fixed the normative honesty rule and the response-classification table but
  never touched the [DOC-07 §2] state-transition diagram. That diagram's
  ST-120→ST-130 success edge still read "or 304 UNCHANGED reusing the existing
  payload [R-121], [R-144]" — a blanket claim false for the one 304 outcome
  the spec mandates be PERMANENT. It sent every 304 to ST-130/UNCHANGED even
  when no usable stored payload exists (nothing to reuse), and mis-cited
  [R-144], the very rule that mandates a PERMANENT/`ERR-014` landing on a
  second 304, as authority for the UNCHANGED landing. A literal implementation
  of that edge returned UNCHANGED/ST-130 for a first-fetch 304 whose
  unconditional refetch [R-144] also returned 304 — reusing a payload hash
  that by the outcome's own premise does not exist, resetting the Host's
  `consecutive_failures` [R-112], [R-231] even though a PERMANENT outcome must
  leave it unchanged, and self-contradicting the same table's ST-120→ST-180
  permanent-failure edge [AC-059], [AC-101], [AC-104]. The edge now classifies
  a 304 exactly like [R-121] and the [DOC-09 §4] row: UNCHANGED/ST-130 only
  when a usable stored payload exists, otherwise an [R-144] cache miss whose
  second 304 is PERMANENT/`ERR-014` routed to ST-180 via the permanent-failure
  edge. New [AC-107] pins the transition table's agreement with the normative
  304 treatment in both the ordinary UNCHANGED case and the double-304
  PERMANENT case, including the host-counter side effect.
- The [DOC-09 §4] response-classification table states a landing state in
  every row, and the [R-131] `ERR-018` row was qualified in an earlier bug
  hunt so a budget-exhausted hop abort lands in ST-180 with a NULL timer
  rather than an unconditional ST-150. The two ordinary retryable rows were
  left unqualified: `429` read "honor `Retry-After` [R-111] → ST-150" and
  `5xx` read "→ ST-150, increments host `consecutive_failures`". Both
  contradict the normative [DOC-13 §3] procedure, under which any RETRYABLE
  outcome with `attempts` ≥ [CFG-020] lands in ST-180 (DEAD) with
  `urls.last_error_class` recorded, and [FR-052]/[AC-024], which pin the
  budget-exhausted ST-180 landing for `429`. With [CFG-020]=3, a third
  consecutive `429` or `5xx` following the table literally re-arms a backoff
  timer on a record whose `attempts` equals the budget, stranding it in ST-150
  (the ST-150→ST-100 promotion requires `attempts < [CFG-020]` [DOC-12 §1])
  and violating the "non-NULL only in ST-150" field hygiene [AC-085], while
  re-dispatching beyond the budget. Both rows now condition the ST-150 landing
  on `attempts < [CFG-020]` and name the budget-exhausted ST-180 landing (the
  `5xx` row retains the [R-112] host-counter increment on either landing,
  since the outcome stays RETRYABLE); new [AC-106] pins the table's agreement
  with [DOC-13 §3] and [AC-024] in both the within-budget and
  budget-exhausted cases.
- The bug hunt that broadened `ERR-014` [DOC-13 §1] to cover the [R-144]
  double-304 cache-miss outcome, and added [AC-101], fixed the taxonomy row
  and the [DOC-09 §4] 304 row but never touched the normative honesty rule
  [DOC-08 §5], [R-121]. That rule still read "304 responses count as
  success with unchanged payload" — a blanket claim false for the one 304
  outcome the spec mandates be PERMANENT: a 304 with no usable stored
  payload whose single permitted unconditional refetch [R-144] also returns
  304 must land ST-180 with `error_class='ERR-014'` [AC-059], [AC-101]. A
  literal implementation of R-121 in the response classifier returned
  UNCHANGED/ST-130 for the second 304, reusing a payload hash that by the
  rule's own premise does not exist, and reset the Host's
  `consecutive_failures` [R-112], [R-231] even though a PERMANENT outcome
  must leave it unchanged — directly contradicting [R-144], [DOC-09 §4]
  and [AC-101]. The same blanket claim survived in the [DOC-09 §3]
  parenthetical of [R-130] ("a 304 is … classified earlier, as
  success-unchanged"). R-121 now distinguishes the two sub-cases — a 304
  with a usable stored payload is success-unchanged, while a 304 cache miss
  follows [R-144] to a PERMANENT/`ERR-014` landing on the second 304 — and
  states the [R-112] counter consequence; [R-130]'s parenthetical now points
  at both sub-cases instead of asserting that every 304 is
  success-unchanged. New [AC-104] pins both the ordinary UNCHANGED/304 case
  and the double-304 PERMANENT case, including the host-counter side effect.
- [AC-105] The `state_transitions_total` metric correctly distinguishes creation events from state-transition events involving ST-190 records: it emits `{from=creation,to=ST-190}` exclusively for ingestion-time ST-190 creation (scope/trap/blocklist filter failure [FR-004] or enqueue-time cap reached [FR-005]), and emits `{from=ST-100,to=ST-190}`, `{from=ST-110,to=ST-190}`, or `{from=ST-150,to=ST-190}` for later ST-190 state transitions (robots re-check [R-054], robots-unknown timeout sweep [R-103], dispatch-time domain-cap gate [FR-011(e)]). It emits no `{from=creation,to=ST-190}` for ST-190 record overwrites via [R-062] upserts (those overwrite existing records and are not record-creating transitions). An implementation that emits `{from=creation,to=ST-190}` for later transitions or upsert overwrites, or that fails to distinguish creation from transition, violates [AC-052] and [AC-098].
- The bug hunt that added `[AC-102]` qualified the two `ERR-018`
  class-definition summaries — the `[DOC-13 §1]` taxonomy row and the
  `[DOC-09 §4]` classification row — so the hop-abort politeness floor on
  `next_attempt_mono` applies only to a RETRYABLE ST-150 landing and a
  budget-exhausted abort lands in ST-180 with a NULL timer. It did not touch
  the normative hop-dispatch rule itself: `[DOC-09 §3]`, `[R-131]` step 3
  (untouched since its introduction) still read "source URL → ST-150, with
  the target Host's window opening acting as an unclamped floor on
  `next_attempt_mono` `[DOC-13 §3]`". That clause is the source the two
  summaries were copied from, so the defect survived in the rule that
  [FR-021] and every redirect-hop implementation follow: with `[CFG-020]=1`
  an implementation following step 3 literally lands the budget-exhausted
  `ERR-018` abort in ST-150 with a floored, non-NULL backoff timer,
  contradicting `[DOC-13 §3]`, `[AC-085]`, `[AC-102]` and the "non-NULL only
  in ST-150" field-hygiene invariant `[DOC-12 §1]`, `[DOC-11 §1]`, and
  stranding a record whose `attempts` equals `[CFG-020]` in ST-150 (the
  ST-150→ST-100 promotion requires `attempts < [CFG-020]`). Step 3 now
  conditions the ST-150 landing and the window-opening floor on
  `attempts < [CFG-020]` and sends a budget-exhausted abort to ST-180 with
  `next_attempt_mono=NULL`, and new `[AC-103]` pins the step-3 narration's
  agreement with `[DOC-13 §3]` in both the within-budget and
  budget-exhausted cases.
- The earlier bug hunt that fixed the `ERR-018` hop-abort floor (changelog
  entry "ERR-018 backoff floor on ST-180") re-indented the `[DOC-13 §3]`
  pseudocode so the `max(next_attempt_mono,
  target_host.next_allowed_fetch_at)` floor applies only inside the `else:`
  (ST-150) branch, and added `[AC-085]` to assert a budget-exhausted
  `ERR-018` abort reaches ST-180 with a NULL `next_attempt_mono`. That fix
  never touched the two class-definition summaries: the `[DOC-13 §1]`
  taxonomy row still read "chain aborts, source → ST-150, target window
  opening is an unclamped floor on `next_attempt_mono`", and the `[DOC-09
  §4]` classification row still read "source → ST-150, window opening floors
  `next_attempt_mono`". Both therefore described `ERR-018` as an
  unconditional ST-150 landing with an unconditional floor, contradicting
  `[DOC-13 §3]`, `[AC-085]`, and the "non-NULL only in ST-150" field-hygiene
  invariant `[DOC-13 §4]`, `[R-062]`, `[DOC-12 §1]`, `[DOC-11 §1]`: with
  `[CFG-020]=1` an implementation following either summary would write a
  backoff timer onto a DEAD ST-180 record. Both rows are now qualified so the
  floor applies only when `attempts < [CFG-020]` and a budget-exhausted abort
  lands in ST-180 with `next_attempt_mono=NULL`, and new `[AC-102]` pins the
  agreement of the two summaries with the `[DOC-13 §3]` procedure in both the
  within-budget and budget-exhausted cases.
- [DOC-13 §1] defined `ERR-014` as `HTTP_4XX_PERMANENT`, 'non-retryable
  client errors (401/403/404/410/418/451/other 4xx)'. But [R-144] — added
  later — mandates `ERR-014` for a different case: when a 304 with no usable
  stored payload is refetched unconditionally and that refetch also returns
  304, the outcome is PERMANENT with `error_class=ERR-014`. A 304 is a 3xx,
  and the [DOC-09 §4] classification table explicitly says 'a 304 is not
  this case' for the permanent-3xx row, routing it to the success-unchanged
  row instead. So the only normative definition of `ERR-014` excluded the
  one 3xx outcome for which it is the required class: an implementation
  following the taxonomy would refuse to record `ERR-014` for the
  double-304 and fail [AC-059]. `ERR-014` is now named `HTTP_PERMANENT` and
  defined status-neutrally to cover both 4xx client errors and the [R-144]
  double-304 case, with the status (including 304) recorded in
  `fetch_events.http_status`; the [DOC-09 §4] 304 row now states the
  PERMANENT/`ERR-014` landing explicitly, and new [AC-101] pins the outcome
  and the broadened taxonomy definition.
- [AC-008] asserted, for a domain with 5 ST-100 records and [CFG-006]=2, that
  "the dispatch-time gate [FR-011(e)] check does NOT trigger on the first 5
  dispatch attempts (since ST-100 is excluded from the per-domain check and the
  domain has no records in {ST-130,ST-140,ST-110,ST-120})". That rationale is
  only true *before* the first dispatch: [T-1] immediately moves the dispatched
  record to ST-110, so `inflight(D)` becomes 1, and [T-2] completion moves it to
  ST-140, so `successes(D)` becomes 1. After two successful dispatches
  `successes(D)+inflight(D)=2 ≥ [CFG-006]`, so the third dispatch attempt MUST
  be excluded [FR-005(2)], [FR-011(e)] — exactly as [AC-007] and [AC-078] (the
  latter an identical fixture) assert. The clause therefore made [AC-008]
  self-contradictory: its own next sentence says a subsequent dispatch after
  two successes is excluded, i.e. the third attempt, which is within the first
  five it had just declared exempt. It also contradicted [AC-006]'s bound of
  exactly two successes per Registrable Domain. Commit `bb896122` had already
  fixed the older "6th dispatch attempt" wording but left this clause intact,
  so a literal implementation of the criterion would dispatch attempts 3–5,
  overshoot the per-domain budget, and fail the very ACs pinning it. [AC-008]
  now states the live accounting and the first-two/ third-attempt split
  explicitly, and new [AC-100] pins the step-by-step sum, the ST-100→ST-190 /
  `CAP_REACHED` landing of the third attempt, and the failure mode of the
  former clause.
- [R-021] opens by stating that a valid `<base href>` overrides the final URL
  as the resolution base, and [FR-042]/[AC-040] resolve the page's relative
  links against that extraction base. Its middle sentence, however, read "A
  relative `href` is first resolved against the final URL per RFC 3986 §5; the
  result is valid only if it is an acceptable absolute http(s) URL". The older
  changelog entry "[R-021] now defines `<base href>` validity" confirms the
  intended subject is a relative **`<base href>` value**, which must be
  resolved against the final URL to obtain and validate the absolute base.
  Read literally as a rule about a page link's relative `href`, it directs the
  implementation to resolve every relative link against the final URL even
  when a valid `<base href>` is present — the very behaviour the rule's own
  first sentence forbids. A fixture with a valid relative base therefore
  produces links rooted at the final URL instead of the base, failing [AC-040]
  and contradicting [FR-042], [R-020] and [R-021]'s first clause. [R-021] now
  separates the two steps explicitly: resolve a relative `<base href>` value
  against the final URL to form the effective base, then resolve every relative
  link against that effective base (against the final URL only when no valid
  base is present), with an invalid base ignored. New [AC-099] pins both steps
  and the invalid-base fallback, and records that a literal implementation of
  the former clause fails the valid-base case while still passing the
  invalid-base case.
- Commit `138d934` (the `state_transitions_total`/`AC-052` clarification) and
  the earlier `exclusions_total` mapping fix added `robots DISALLOW` to the
  `creation→ST-190` filter-outcome list and to the `urls_discovered_total{excluded}`
  ingestion-event list in [DOC-15 §1], mirrored in [AC-052] and [AC-090].
  Both placements are false under [DOC-07 §2]: a robots verdict is never
  evaluated during ingestion — the gate runs during dispatch selection, where a
  DISALLOW moves an ST-100 record to ST-190/`ROBOTS_DISALLOW` [FR-031], and a
  verdict change after [T-1] takes the ST-110→ST-190 send-time path [R-054];
  a continuously deferred Host sweeps gated ST-100/ST-150 records to
  ST-190/`ROBOTS_UNKNOWN_TIMEOUT` [R-103]. None of these is a record creation
  or an ingestion event, so labelling the first `from=creation` emits a
  transition label the state machine does not define and counting it in
  `urls_discovered_total{excluded}` breaks that metric's exact four-bucket
  partition of ingestion events [AC-052], [AC-091]. The same overstatement made
  [AC-092] claim a one-to-one mapping between `exclusions_total` reason codes
  and `urls_discovered_total{excluded}` assignments: `exclusions_total` counts
  all ST-190 entries, creations and later transitions alike, so the
  transition-only reasons (`ROBOTS_DISALLOW` at the gate,
  `ROBOTS_UNKNOWN_TIMEOUT` via the sweep, dispatch-time `CAP_REACHED`) have no
  `excluded` counterpart. [DOC-15 §1] now confines `creation→ST-190` to the
  genuine ingestion filter outcomes, drops gate-time robots DISALLOW from the
  `excluded` bucket, and states that `exclusions_total` and
  `urls_discovered_total{excluded}` are related but not one-to-one; [AC-052],
  [AC-090] and [AC-092] are corrected to match. New [AC-098] pins the real
  labels (`ST-100→ST-190`, `ST-110→ST-190`, `ST-100/ST-150→ST-190`), that these
  events move no `urls_discovered_total` bucket, and that a literal
  implementation of the former enumeration fails both the transition-label
  check and the partition check.
- The v1.33.0 fix that made [DOC-06 §2] step 3 canonicalize IPv6 literals
  enumerated only three operations — lowercase every hex digit, compress the
  longest zero run, and retain the brackets — and so still omitted RFC 5952
  §4.1's suppression of leading zeros within each 16-bit field. That made the
  algorithm's own canonical-form claim, [R-003]'s examples, and the just-added
  [AC-096] internally unsatisfiable: lowercasing plus zero-run compression
  turns `[2001:0DB8::1]` into `[2001:0db8::1]` and
  `[2001:0DB8:0000:0000:0000:0000:0000:0001]` into `[2001:0db8::1]`, neither
  equal to `[2001:db8::1]`. A literal implementation of §2 step 3 therefore
  still produced two URL Identities, two URL Records, two
  `host_key`/Registrable-Domain values, and a split [CFG-006] per-domain cap
  for what [R-003] and [AC-096] assert is one resource. Step 3 now explicitly
  suppresses leading zeros in each 16-bit field (`0DB8`→`db8`, `0011`→`11`,
  an all-zero field becoming `0` before compression), [R-003] names the
  suppression sub-step, and the note records that RFC 3986 parsing does
  neither compression nor suppression. New [AC-097] isolates the missing
  sub-step with a fully expanded literal that has no compressible zero run,
  so it fails only on leading zeros even when compression is implemented —
  distinct from [AC-096]'s combined compression case.
- The [DOC-06 §2] "Normalization algorithm (normative)" — the exhaustive
  procedure [AC-001]'s normalization vector and every URL-Identity computation
  follow — lowercased the hostname (step 3) but never canonicalized IPv6
  literals, even though [R-003] requires IPv6 literals to be canonicalized to
  their RFC 5952 compressed form so that equivalent spellings share one URL
  Identity. RFC 3986 parsing alone does not compress IPv6 addresses, so a
  literal implementation of §2 produced two distinct identities for
  `[2001:0db8:0000:0000:0000:0000:0000:0001]` and `[2001:db8::1]`: two URL
  Records instead of one, two `host_key`/Registrable-Domain values, and a
  split [CFG-006] per-domain cap that could admit two separate batches of
  successes. [AC-057]'s existing example (`[2001:0DB8::1]` vs
  `[2001:db8::1]`) varied only hex-letter case, which step 3's lowercasing
  already handles, so it could not catch the gap. Step 3 now performs RFC 5952
  compressed-lowercase canonicalization (leftmost-longest zero-run compression,
  no `::` for a single field, brackets retained) before the identity and Host
  key are formed, with a note that RFC 3986 parsing alone is insufficient;
  [R-003] now cross-references §2 step 3 and lists the expanded form. New
  [AC-096] pins an expanded mixed-case literal and its compressed form to one
  identity/record/Host/domain key, and records why [AC-057]'s case-only
  example is insufficient.
- The [DOC-13 §3] "Retry decision procedure (normative)" — the procedure that
  [FR-052] and every ordinary retry landing point to — had no check of
  `urls.once_retried_classes`. Its `on RETRYABLE outcome` block went straight
  to the [CFG-020] budget test and, when budget remained, landed the record in
  ST-150 with backoff. That is wrong for the "yes (once)" classes [ERR-003],
  [ERR-013]: [R-232] makes a repeat occurrence PERMANENT (ST-180,
  `last_error_class` := that class) regardless of remaining budget, and
  [AC-024] pins "two ERR-003 outcomes … reaches DEAD at the second
  occurrence". A literal implementation of the normative pseudocode would
  therefore retry a second ERR-003/ERR-013 in ST-150 instead of dead-lettering
  it, violating [R-232] and failing [AC-024]. The gap also left the ordinary
  fetch path inconsistent with the redirect final-target upsert path, where
  [AC-093] had just pinned the identical once-retried-classes-before-budget
  precedence in [R-062]. §3 now opens its RETRYABLE branch with the [R-232]
  gate — already-listed class ⇒ PERMANENT/ST-180 with the class recorded;
  otherwise append the class and fall through to the normal budget/backoff
  path — with a note that the gate precedes the budget check on both paths;
  [R-232] now states the same precedence and its application to both landings.
  New [AC-095] pins the ordinary (non-upsert) behavior: first ERR-003 appends
  the class and lands ST-150, second ERR-003 with budget remaining is
  PERMANENT/ST-180, a plain class retries normally, and a successes-driven
  `attempts` reset clears the list so one retry is available again.
- The [DOC-15 §1] `ingested` bucket definition contained a residual clause that
  listed "an existing record's `is_seed` flag updated idempotently" as an
  `ingested` event. That operation is exactly seed re-injection [FR-006] /
  config-seed re-ingestion [NFR-012], which the `duplicate` bucket of the same
  table, [AC-032], [AC-058] and [AC-090] all classify as `duplicate` — [AC-090]
  says "not `ingested`". The clause also contradicted `ingested`'s own
  "excluding events that result in a `duplicate` … bucket assignment" qualifier,
  so a literal implementation would double-count or mis-bucket seed re-ingestion
  and break [AC-052]/[AC-091]'s exact four-bucket partition. The clause is
  removed and `ingested` now explicitly states that an idempotent `is_seed`
  update on a pre-existing record is `duplicate`, not `ingested`. New [AC-094]
  pins this: re-ingestion onto an existing identity increments `duplicate`
  exactly once, while creation of a new record (including an [R-062] upsert that
  creates its target) remains `ingested`.
- The [DOC-15 §1] `urls_discovered_total` definition lost four load-bearing
  pins when commit `5ac463b` (2026-11-15, "Review fixes: ... Broke down
  `urls_discovered_total` into four concise buckets") replaced the detailed
  bucket semantics with a short bullet list. The deleted text was not
  redundant: each clause had been added by an earlier bug hunt precisely
  because its absence let counters diverge across conformant implementations
  under R-240's closed-enum discipline — `ingested` also counts URL Records
  created by redirect final-target upserts [R-062] (v1.16.0), runtime-seed
  rejects violating [FR-002] count as `dropped` even though they have no URL
  Identity (v1.18.0), seed re-injection [FR-006] and [R-062] upserts onto
  pre-existing records count as `duplicate` so the four buckets partition
  every ingestion event exactly (v1.19.0), and `excluded` means an audit
  ST-190 record with a reason code, not a silent drop (`deeb358`,
  2026-11-13). After the simplification the `dropped` bullet read only
  "no-record discards (unacceptable URLs per [R-001]/[R-002] …)" — those
  rules are *discovery-time* discards, so a literal implementation would not
  count an FR-006 runtime API reject — and the `duplicate` bullet read only
  "rediscoveries and upserts onto pre-existing records", omitting seed
  re-injection and the explicit exact-partition guarantee; the "partitions
  every ingestion event exactly" clause dropped from the column header and
  the "not silently dropped" qualifier vanished from `excluded`. This reopens
  the very divergences those changelog entries say were fixed. The full
  bucket semantics and citations are restored. New [AC-090] pins the two most
  fragile cases: a runtime-seed [FR-002] reject increments `dropped` despite
  recording nothing, and a seed re-injection onto an existing identity
  increments `duplicate`, so a literal implementation of the former bullets
  fails and AC-052's exact-partition assertion is again testable.
- New [AC-091] verifies the four-bucket partition is exact and that
  `excluded` and `dropped` are disjoint: `excluded` captures URLs producing
  an ST-190 audit record with a reason code, while `dropped` captures URLs
  producing no-record discards (unacceptable URLs per [R-001]/[R-002],
  runtime-seed rejects per [FR-006], OUT_OF_SCOPE with [CFG-038]=false,
  per-page candidate-cap overflow per [R-159]); the four buckets partition
  every ingestion event exactly, each event increments exactly one bucket,
  and no event increments more than one bucket or zero buckets.
- The [DOC-15 §1] `exclusions_total` metric was ambiguous in its relationship
  to the `urls_discovered_total{excluded}` bucket and the `OUT_OF_SCOPE` handling
  under [CFG-038]. A literal implementation could miscount reason codes or
  double-count entries across the two metrics, violating [R-240]'s closed-enum
  discipline. New [AC-092] pins the exact mapping: reason codes in
  `exclusions_total` correspond directly to `urls_discovered_total{excluded}`
  bucket entries; `OUT_OF_SCOPE` drops under [CFG-038]=false create no ST-190
  record and are excluded from `exclusions_total`, being counted only by
  `urls_discovered_total{dropped}` [FR-004]. This prevents the class of
  divergences seen in v1.18.0–v1.19.0 where counter semantics were unspecified.
- New [AC-093] pins the exact interaction between the once-retried-classes check and the retry budget during redirect final-target upserts: if the class is already listed in `once_retried_classes`, the outcome is PERMANENT (ST-180) regardless of [CFG-020]; if the class is not yet listed, it is appended per [R-232] and the normal budget check applies (ST-150 when `attempts` < [CFG-020], ST-180 otherwise). This evaluation order — once-retried-classes check first, budget check second — is now explicitly stated in [R-062] and prevents divergent implementations where RETRYABLE outcomes are landed in ST-150 even when the class is already listed, which would contradict [R-232] and violate [R-062]'s accounting; new [AC-093] tests this behavior and ensures [AC-052]'s four-bucket partition exactness is preserved.
- The [DOC-11 §1] `urls.last_error_class` schema comment described the column
  as "error class to record on ST-180 per [DOC-13 §3]", implying a non-NULL
  class only ever accompanies a DEAD record. That is false under the spec's
  own completion rules: [T-2] and [R-062] require a failure upsert to SET the
  target's class to the outcome's class even when it lands in ST-150 (a
  RETRYABLE chain outcome), where the class stays transient until the
  target's own next successful completion clears it [AC-061(d)], [AC-084];
  ordinary RETRYABLE completions leave it unchanged, and an operator DEAD
  reset clears it [DOC-13 §4]. Following the comment literally would omit or
  clear the class on a RETRYABLE→ST-150 upsert landing — the exact defect the
  v1.16.0 changelog records as fixed ("Stale `last_error_class` survived
  recovery"), and the behavior [AC-084] fails. Git history pins the
  regression: commit `5ac463b` (2026-11-15, "Review fixes: ... DOC-11:
  Simplified last_error_class column comment") replaced the accurate comment
  — which named the RETRYABLE/ST-150 upsert case, the success clear, and the
  operator-reset/crash NULL cases — with the ST-180-only summary, and also
  dropped the line's leading indentation. The same commit is the source of
  the NFR-015 and ERR-018 regressions fixed immediately above. The comment
  now restores the outcome-based rule and its citations. New [AC-089] pins
  the observable behavior: a RETRYABLE ERR-002 upsert onto an ST-140 target
  leaves a non-NULL class in ST-150 until the target's own success clears it,
  so a literal implementation of the former comment fails [AC-084] and
  [R-062].
- [DOC-05 NFR-015] promised "every due URL whose gates pass is dispatched
  within one scheduling-loop iteration of becoming due [R-210]" — an absolute
  one-iteration guarantee. [DOC-12 R-210] is explicitly narrower: dispatch is
  guaranteed within one loop iteration "provided the global-unit pool is not
  full," and [R-212] states that a dispatch finding the pool full at [T-1]
  commit time commits nothing, leaving the record in ST-100 until a unit-release
  wake. A due, all-gates-passing URL at a moment when [CFG-010] is saturated is
  therefore *not* dispatched in that iteration, so NFR-015's literal claim is
  false — and following it would over-commit the global pool in breach of
  [FR-011(b)], [AC-011] and [INV-3]. Git history pins the regression: commit
  `5ac463b` (2026-11-15, "Review fixes: ... starvation freedom ...") amended
  R-210 from "it MUST be dispatched within one loop iteration; gates are the
  ONLY reason to wait" to the qualified form with the global-pool proviso and
  the [R-212] parenthetical, but left NFR-015 (introduced in `c5b8626`, v1.8.0)
  untouched. Under [R-000] both are level-(3) statements, but [DOC-12] is a
  topic document and [DOC-05] a general one, so R-210/R-212 govern and NFR-015
  was the erroneous text. NFR-015 now carries the same "provided the
  global-unit pool is not full" proviso, cites [R-212], and states that a
  [FR-011(b)] deferral keeps the record in ST-100 until the next wake rather
  than exempting it from [CFG-010]. The same commit also left R-210's
  "gates are the ONLY reason to wait" absolute unqualified beside its own
  global-pool exception and a stray closing bracket (`)]`); R-210 is now
  scoped with "subject to that proviso" and the stray bracket removed. New
  [AC-088] pins the observable behavior: with [CFG-010]=1 and two due,
  gate-passing URLs on different Hosts, one dispatch commits in the first
  iteration and the second stays ST-100 until the completion wake releases the
  unit, so a literal implementation of the former unconditional NFR-015 that
  dispatches both fails [FR-011(b)]/[AC-011].
- [DOC-06 §5] filter 3 and [DOC-14 CFG-030] both summarized the path-shape
  guard as "at most [CFG-030] URLs may share one shape per Host." That bound
  is false under the spec's own counting rule: once [CFG-030] records share a
  shape, every further candidate with that shape is *excluded* to
  ST-190/`TRAP_PATH_BUDGET`, and [R-041] requires excluded URLs to keep their
  ST-190 records while [R-042] requires every record on the Host — "including
  excluded ones" — to contribute its shape. The number of URL Records sharing
  the shape therefore grows past [CFG-030] without bound (501, 502, … at the
  default) even though no more than [CFG-030] are ever admitted. Git history
  pins the regression: commit `b4b0a1b` (v1.6.0) fixed the off-by-one
  comparison (`>` → `≥` on existing records) and introduced both "at most
  [CFG-030] URLs" summaries in the same change, without reconciling them with
  [R-042]'s "including excluded ones" rule, which had existed since `fe5351c`
  (v1.4.0); the v1.6.0 changelog repeats the same erroneous conclusion
  ("so at most [CFG-030] URLs share a shape"). Under [R-000] the summaries
  are level-(4) prose while [R-041]/[R-042] are level-(3) rules, and their
  "any state / including excluded ones" wording is also the more specific
  statement, so the summaries were the erroneous text. Both are now qualified
  to "at most [CFG-030] non-excluded URLs may be admitted per shape," with an
  explicit note that the ST-190 records themselves carry and count toward the
  shape so only admissions are bounded — deliberately unlike the global cap
  [CFG-005], whose ST-190 audit records are not counted [FR-005(1)(A)]. New
  [AC-087] asserts that with [CFG-030]=3 the 4th–6th candidates become
  ST-190/`TRAP_PATH_BUDGET` records that still share and count toward the
  shape (six records on one shape), so a literal implementation of the former
  "at most [CFG-030] URLs may share one shape" clause that suppresses those
  records or drops them from the counter fails.
- The [DOC-05 §NFR-004] `CFG-025=0` case asserted "each URL is fetched at
  most once — a single generation per URL." Read literally, this forbids a
  second fetch of a URL identity under *any* configuration, but the spec
  mandates exactly such a second fetch when `[CFG-021]=true`: [FR-051] moves a
  rediscovered terminal-success (ST-140) record back to ST-100, [R-052]
  explicitly states that this rediscovery-refresh edge "is still an edge for
  one-shot records (`[CFG-025]=0`, `[R-221]` no-store) — only the recrawl-due
  path is suppressed," [DOC-12 §1] repeats that the refresh "still promotes
  such a record, independently of recrawl eligibility," [DOC-11 §1] describes
  the resulting same-run second fetch ("a same-run refetch ever occurs (e.g.,
  a rediscovery refresh under `[CFG-021]=true` [FR-051]) ... UPSERTS (replaces)
  the prior row"), and [AC-072] makes the same ST-140 re-admission the terminal
  fate of a one-shot record. Under [R-000] a numbered NFR is level (3), but
  within that level a topic document overrides a general one: [DOC-07]/[DOC-11]/
  [DOC-12] therefore govern over the general [DOC-05], so NFR-004's absolute
  claim is the erroneous statement. Git history confirms the regression:
  commit `2ea28a5` ("Spec review v1.21.0 ... restructure NFR-004's disjoint
  generation-bound cases") introduced the unqualified "at most once" wording
  while splitting the cases, whereas [DOC-11 §1] had carried the correct
  qualified form — "fetched at most once **per recrawl cycle**" — since commit
  `3ac6169` (v1.1.0). The clause is now qualified to "at most once per fetch
  cycle — a single generation per cycle, not per URL identity," naming the
  rediscovery refresh, the operator DEAD reset, and the same-attempt [R-144]
  refetch as permitted re-fetches and reaffirming the one-blob-per-body
  [DEC-005] bound. New [AC-086] asserts that a `[CFG-025]=0`, `[CFG-021]=true`
  rediscovery performs the second fetch (upserting the same-run `pages` row)
  while a never-rediscovered one-shot record stays terminal, so a literal
  implementation of the former "at most once" clause fails.
- The [DOC-13 §3] retry-decision pseudocode applied the ERR-018 hop-abort
  floor (`next_attempt_mono = max(next_attempt_mono,
  target_host.next_allowed_fetch_at)`) as a top-level `if outcome is
  ERR-018:` statement, evaluated after the `if attempts ≥ CFG-020` budget
  test. An ERR-018 abort is RETRYABLE, so when the budget is already
  exhausted the record is sent to ST-180 (DEAD) at line 45 and the
  unconditional floor then wrote a non-NULL `next_attempt_mono` onto that
  DEAD record. This contradicts the field-hygiene invariant — "a backoff
  timer must not survive outside ST-150" and `next_attempt_mono` "is
  non-NULL only in ST-150" — asserted by [DOC-13 §4], [R-062], [DOC-07 §2],
  [DOC-12 §1] and the [DOC-11 §1] schema comment ("for ST-150 backoff"), and
  with the ST-150-only scope of the floor described in [R-131] and [AC-055]
  (which explicitly contemplates ERR-018 reaching ST-180 when the window
  never opens within the retry budget). Git history confirms the regression:
  commit `5ac463b` ("DOC-13: Clarified ERR-018 hop-abort floor description")
  dedented the block out of the `else:` branch that previously confined it
  to the ST-150 landing. The floor is now re-indented into that `else:`
  branch with an explicit "ST-150 landing only — never on a budget-exhausted
  ST-180 landing" note, so it applies only where a backoff timer exists. New
  [AC-085] asserts a budget-exhausted ERR-018 abort reaches ST-180 with a
  NULL `next_attempt_mono` while a within-budget abort still floors it on
  ST-150, so a literal implementation of the former top-level clause fails.
- The field-effects summary appended to the [DOC-07 §2] upsert transition
  diagram claimed that on "state changes outside ST-180" the upsert
  "clears `last_error_class`". A RETRYABLE redirect-chain upsert lands in
  ST-150 — outside ST-180 — yet [R-062] §4 explicitly says failure upserts
  SET `last_error_class` to the outcome's class (success upserts clear it),
  corroborated by [T-2] and [AC-061(d)], both of which rely on a transient
  class surviving a RETRYABLE upsert until the target's own next success
  clears it. The summary therefore prescribed the opposite of the normative
  rule for the common RETRYABLE→ST-150 case. The summary now states the
  outcome-based rule, aligns the `next_attempt_mono` clause with §4's
  "landing outside ST-150" wording, and repairs the "upsi rt's" typo from
  the bad edit that introduced the clause. New [AC-084] asserts a
  RETRYABLE upsert leaves a non-NULL class until the target's own success
  clears it, so a literal implementation of the former summary fails.
- [R-052] was garbled by an earlier review edit that inserted the note "the
  redirect final-target completion upsert [R-062] is not a rediscovery":
  the insertion consumed the original rule subject "ST-140→ST-100
  transitions (recrawl due [FR-050] and rediscovery refresh [FR-051])",
  leaving the fragment "[R-062] is not a rediscovery: [FR-050] and
  rediscovery refresh [FR-051]) reset `attempts=0` ...". Read literally,
  this credits the [R-062] upsert with the `attempts` reset and `due_at_mono`
  install that belong only to actual ST-140→ST-100 transitions, directly
  contradicting [R-062] ("the upsert never modifies the target's
  `attempts`"), [R-231], and [R-232] (the once-retried list clears exactly
  when `attempts` resets to 0). It also carried a stray `)` and a
  self-citation to [R-052] from the [FR-051] wording. The rule now restores
  the "ST-140→ST-100 transitions" subject, states explicitly that the
  [R-062] upsert never resets `attempts`, and drops the self-reference.
  New [AC-083] exercises an upsert onto a pre-existing ST-140 record and
  asserts `attempts`, priority, and `once_retried_classes` are preserved,
  contrasting with the genuine recrawl/rediscovery promotions.
- [R-051] listed "the robots paths [FR-031], [R-054]" among the transitions
  out of {ST-110, ST-120} that release held Host/global units, but [FR-031]
  is the selection-time robots DISALLOW exclusion, which fires on an ST-100
  candidate before [T-1] and therefore holds no units. The same rule's
  no-unit clause already named [FR-031] as releasing nothing, so R-051 was
  self-contradictory; a conformant implementation following the release list
  would decrement counters it never incremented, corrupting [INV-3] and
  [FR-011(b)]. The unit-release list now names only the send-time re-check
  path [R-054], and the DOC-07 note on the robots paths was reconciled.
- [AC-009] described the selection-time robots-DISALLOW exclusion as firing
  "with units released per [R-051]" — the exact inverse of R-051's no-unit
  clause — and cited "AC-011's cap gate" although AC-011 is the concurrency
  invariant and the cap gate is [FR-011(e)] (AC-007/AC-008). AC-009 now
  states that the gate-time exclusion holds and releases no units, keeps the
  termination argument against the correct cap gate, and distinguishes the
  send-time [R-054] path. New [AC-082] asserts no counter change on the
  gate-time path and exactly one release on the send-time path.
- [FR-005(1)(A)] had scoped the enqueue-time global cap [CFG-005] to "domain D
  (the candidate's Registrable Domain)", making a config named `max_urls_total`
  and tabled as a "total records" resource cap [DOC-16 §3] behave as a second
  per-domain cap. A conformant implementation following that wording could hold
  [CFG-005] non-EXCLUDED records on *each* domain, leaving the crawl-wide total
  unbounded, and it contradicted NFR-004 ([CFG-005] distinct payloads per
  generation), [AC-006] (counts all non-EXCLUDED records), and the changelog's
  note that [CFG-005], unlike [CFG-006], has no dispatch-time gate. The clause
  now states that [CFG-005] counts non-EXCLUDED records across the whole crawl,
  with only the [R-062] upsert exemption retained. New [AC-081] exercises a
  multi-domain fixture to detect a per-domain mis-implementation, and the
  "other domains" clauses in [AC-034] and [AC-080] (which described the
  per-domain cap, not the global one) were reconciled with system-wide
  enforcement.
- Removed stray `+` diff markers accidentally committed onto the start of
  [AC-077], [AC-079], and [AC-080], which broke their markdown list items.

### Completeness fixes

- Commit `5f707c1` announced "New [AC-091]" but appended its text to [AC-090]
  rather than defining a standalone `- AC-091:` criterion, leaving [AC-091]
  cited by [AC-052], [AC-090], [AC-092], [AC-094] and this new [AC-098] with no
  definition to resolve to. The exact-partition assertion is restored as a real
  [AC-091] criterion (with the gate-time robots exclusion carved out per
  [AC-098]), and [AC-090] now points to it instead of duplicating its body.

### Housekeeping

- Consolidated 54 duplicate `## Unreleased` changelog blocks into this single §1.34.0 section (every bullet preserved verbatim, grouped by category); the changelog now has exactly one version heading per release.

- Removed duplicate acceptance criterion AC-037 (89% identical to AC-035, asserting the same per-host unit transfer claim with no additional case); AC-035/AC-036 retain the normative content.

- Corrected the false "50-case" normalization vector-set claim: DOC-06 §2 enumerates eight cases (a)–(h), now named the eight-case vector set [§2‑50]; AC-001 updated to match. The §2‑50 anchor is preserved.

## 1.33.0 — 2026-10-29 (review pass v33: correctness, completeness, consistency)

### Correctness fixes

- [R-062] cannot produce an ST-190 landing: its fetch-outcome states are
  exactly ST-130, ST-150, and ST-180. The ST-190→ST-190 same-state landing
  re-added in v1.32 was therefore unreachable (a chain whose final target is
  robots-DISALLOWed aborts at the hop with ERR-017 and never reaches the
  upsert). The same-state list is back to ST-130→ST-130, ST-150→ST-150, and
  ST-180→ST-180; an existing ST-190 record is always overwritten
  (ST-190→ST-130/ST-150/ST-180) and its `exclude_reason` cleared.
  [DOC-07 §2], [DOC-07 §4], and AC-061(e) are aligned.
- The DOC-07 §2 same-state note now says only [T-2]'s URL-record completion
  fields apply to the target; the transaction's host-side effects
  (`hosts.inflight−1`, host counters) belong to the source attempt, so an
  upsert target is never double-decremented.
- [FR-050] said the 304-unchanged multiplier "shortens" the recrawl
  interval; [DOC-12 §4] doubles it (up to 4×). The clause now says the
  multiplier lengthens the interval and delays the next recrawl.
- [R-221] and [AC-072] offered an "operator reset" as a way to re-admit a
  no-store ST-140 record, but the operator reset is DEAD-only (ST-180→ST-100
  [DOC-13 §4]); it cannot leave ST-140. Both now name only the rediscovery
  refresh ([CFG-021]=true [FR-051]) and state the reset's scope explicitly.
- [R-141] now compares `Content-Length` against the body bytes received on
  the wire *before* Content-Encoding decode; the decoded Payload size is
  what `payload_size`/`payload_sha256` describe [FR-024]. Previously
  "actual bytes" was ambiguous and could flag every compressed response.
- [R-021] now defines `<base href>` validity: a relative `href` is resolved
  against the final URL, the result must be an acceptable absolute http(s)
  URL ([R-001], [R-002]), and an invalid base is ignored.
- [DEC-004] said every redirect target creates a URL Record; [R-062]
  creates one only for the final target, while intermediate hops live in
  `redirect_chain` [R-133]. The decision now matches the rule.
- NFR-004 jitter assumption fix: the specification previously claimed
  "jitter only shrinks intervals" while the 304 multiplier (≤4×) only grows
  them, so the bound holds for every URL. Jitter (CFG-026, up to 0.9) can both
  shrink and grow intervals by a factor of (1−[CFG-026]); the divisor
  (1−[CFG-026]) in the retention formula provides a conservative worst-case
  bound ensuring the at-most claim holds for every URL. Corresponding test
  AC-074 added to [DOC-17] verifying this correction.

### Completeness additions

- New [T-5] send-time robots abort transaction: the state change
  (ST-190/`ROBOTS_DISALLOW` or the ST-100 compensation with
  `due_at_mono` := now), the [T-1] `attempts` rollback, and the source
  Host's `inflight` decrement commit atomically, with no `fetch_event` and
  no `pages` row. [R-054], [AC-016], the DOC-07 send-time transitions, and
  the glossary's global-unit interval now cite it.
- [INV-5] now carries the [R-062] note v1.32's changelog described but did
  not actually add: an upsert onto a pre-existing record is not a
  rediscovery; it updates `last_seen_at`, and its state/scheduling effects
  are exactly R-062's; a record in {ST-110, ST-120} keeps its state,
  `attempts`, and scheduling (on chain success the target's `pages` row
  still commits).
- [R-062] now states the creation values of the non-nullable target fields
  it left implicit: `source_run_id` = the Run performing the chain,
  `raw_first_seen` = the final `Location` value after RFC 3986 §5
  resolution, and `is_seed` = false.
- [T-2] now states that [CFG-025]=0 also leaves `due_at_mono` NULL,
  matching the [DOC-11 §1] schema comment for one-shot records.
- [AC-029] no longer calls a non-HTML type "allowed" when [CFG-028]=false
  (the effective allowed list is empty [R-143]).

- [FR-005] clarified the enqueue-time global cap [CFG-005] excludes redirect final-target upserts [R-062] bounded by in-flight chains, and the per-domain cap [CFG-006] excludes ST-100 records (only counts successes+inflight in {ST-130,ST-140,ST-110,ST-120}); dispatch-time gate [FR-011(e)] is authoritative, with ST-100‑queued URLs bypassing the enqueue-time per-domain check but remaining subject to dispatch-time enforcement per AC-007/AC-008. ST-190 audit records remain excluded from the [CFG-005] budget. Redirect final-target upserts count toward the target domain's per-domain cap upon successful chain completion.
- [FR-005] dispatch-time gate text clarified: removed redundant "Note" stating candidate resides in ST-100 at dispatch time, replaced with clean statement that the gate is authoritative across all states, per AC-007/AC-008/AC-077. ST-100‑queued and ST-150‑gated URLs bypass the enqueue-time per-domain check but remain subject to dispatch-time enforcement. ST-190 audit records remain excluded from the [CFG-005] budget.
- [FR-005] dispatch-time gate explicitly invokes the FR-005(1)(B) per-domain budget condition, ensuring the gate's authoritative scope across ST-100/ST-150 states is grounded in the same evaluation as the enqueue-time check, maintaining consistent behavior between both exclusion points.
### Versioning

- KB version 1.32.0 → 1.33.0; touched documents (DOC-00, DOC-02, DOC-03,
  DOC-04, DOC-06, DOC-07, DOC-09, DOC-11, DOC-12, DOC-17, DOC-18, README)
  bumped accordingly.

## 1.32.0 — 2026-10-29 (review pass v32: consistency, completeness)

### Completeness additions

- The [R-062] upsert edge in [DOC-07 §2] named only three same-state
  landings (ST-130→ST-130, ST-150→ST-150, ST-180→ST-180), but its source
  set includes ST-190 and "fetch-outcome state replaces the record's
  current state" admits ST-190→ST-190 — e.g. a chain whose failure class
  matches the target's ST-190 reason. The same-state list now names all
  four, with [T-2]'s field effects applying regardless, and AC-061(e)
  aligned.
- [DOC-07 §4] (R-062) now states that a same-state ST-190 landing
  preserves `exclude_reason` (the reason is final [R-031], [R-041]) and
  that ST-190 carries no backoff timer to clear, so the landing affects
  only `last_seen_at` plus the failure bookkeeping [T-2] sets.
- [INV-5] gained a cross-reference note that [R-062] upserts onto
  pre-existing records are not rediscoveries: they update `last_seen_at`
  and, on chain success, commit the target's `pages` row only, and never
  change state, `attempts`, or scheduling of a record in {ST-110, ST-120}
  ([DOC-03] Data flow invariants).

### Consistency fixes

- [FR-050]'s "unless freshness headers dictate otherwise per [DOC-12 §4]"
  was a pointer to a section that never invokes freshness headers (only
  the 304 multiplier and [R-221] no-store); the clause now names both
  header-driven behaviors explicitly so the FR is self-contained.
- [R-051]'s unit-release list ended at "including the robots paths"
  without noting that [R-062] same-state upsert landings carry no units
  and release nothing; the note is now in the rule.
- [DOC-08 §4] R-101: the "no other character is special" clause now says
  no *other position* of `$` is special, removing the self-contradiction
  with the terminal-`$` anchor it had just defined.
- [DOC-03] Deployment model's graceful-shutdown sentence now cites
  [AC-050], pinning the exit-code-0 guarantee to its acceptance
  criterion.

### Versioning

- KB version 1.31.0 → 1.32.0; touched documents (DOC-03, DOC-04, DOC-07,
  DOC-08, DOC-17, DOC-18, README) bumped accordingly.

## 1.31.0 — 2026-10-28 (review pass v31: completeness, consistency)

### Completeness additions

- [R-221] (one-shot `no-store` responses) and [R-222] (retention-deleted
  records are never re-scheduled for recrawl) had no acceptance criterion,
  and R-221's one-shot behavior was not pinned to the state machine — the
  ST-140→ST-100 edge in [DOC-07 §2] read as firing for every recrawl-due
  record, which is false for a one-shot record that never installs a
  `due_at_mono`. New AC-072 (no-store: stored/extracted normally, `due_at_mono`
  left NULL, ST-140→ST-100 due-time promotion suppressed, rediscovery refresh
  and operator reset still apply) and AC-073 (retention-deleted URL Record:
  no recrawl re-scheduling, rediscovery may re-create it).
- The ST-140→ST-100 edge in [DOC-07 §2] now names the one-shot carve-out
  ([R-221], [CFG-025]=0) explicitly, matching [DOC-12 §4]. The matching
  due-time promotion in [DOC-12 §1] states the same suppression and the
  rediscovery-refresh exception, keeping the loop model and the state
  machine in agreement.
- [R-052] clarified that a rediscovery refresh remains an edge even for
  one-shot records — only the recrawl-due path is suppressed [DOC-12 §4].
- [DOC-12 §4] R-221 now states the mechanical basis: T-2 leaves
  `due_at_mono` NULL for a no-store success; R-222 now states that a
  retention sweep deleting a URL Record removes its `due_at_mono` with it.
- [DOC-11 §1] `urls.due_at_mono` schema comment and the [T-2] transaction
  now note the [R-221] NULL-due-time case so the column's semantics are
  complete in both places that write it.

### Consistency fixes

- [DOC-11 §1] the `urls` schema block had inconsistent indentation introduced
  by a prior edit (two rows four-space indented, the closing paren
  misaligned); normalized to the block's three-space style.
- [DOC-00] the Crawl Session term cited [DOC-03] bare; the Run lifecycle it
  anchors is defined in the unnumbered "Deployment model" section, so the
  reference now names the section [DOC-03 Deployment model] (the
  section-qualified form already used by [DOC-11 §1]).

### Versioning

- KB version 1.30.0 → 1.31.0; touched documents (DOC-07, DOC-11, DOC-12,
  DOC-17, DOC-18, README) bumped accordingly. DOC-00 carries a
  citation-only fix and keeps its last behavioral version.

## 1.30.0 — 2026-10-28 (review pass v30: consistency, housekeeping)

### Consistency fixes

- [DOC-18 §1.26.0] the versioning line listed DOC-09 twice in the
  touched-documents parenthetical (a copy artifact from the two separate
  DOC-09 edits in that pass); the duplicate entry was removed.

### Housekeeping

- [README] `last-updated` was stale at 2026-10-27; aligned to the release
  date.

### Versioning

- KB version 1.29.0 → 1.30.0; touched documents (README, DOC-18) bumped
  accordingly.

## 1.29.0 — 2026-10-27 (review pass v29: consistency)

### Consistency fixes

- [DOC-09 §4] the ERR-018 (hop politeness wait > [CFG-035]) row did not state
  the worker-release guarantee that [AC-055] requires ("no fetch worker is held
  for an over-threshold wait"), unlike the header-size row fixed in v1.28.0.
  Added the guarantee to the row so the cap's disposition matches the
  acceptance criterion.

### Versioning

- KB version 1.28.0 → 1.29.0; touched documents (DOC-09, README, DOC-18)
  bumped accordingly.

## 1.28.0 — 2026-10-27 (review pass v28: consistency)

### Consistency fixes

- [DEC-007] said an unreachable/broken robots.txt should "temporarily treat the
  entire Host as disallowed", but [DOC-08 §2.3] specifies the Host becomes
  DEFERRED (fail closed — no page fetches) and retried with backoff, not a
  DISALLOW verdict. Reworded DEC-007 to "deferred (fail closed — no page
  fetches)" so the decision matches the enforced behavior.
- [AC-064] called the `sid` glob "unanchored", contradicting [R-043] (patterns
  are implicitly anchored at both ends). Reworded to "(implicitly anchored,
  whole-string)".
- [README] KB version was stale at 1.26.0 while the changelog stood at 1.27.0;
  aligned to the current KB version.
- [DOC-09 §4] header-size row now states that no fetch worker is held on
  rejection, matching [AC-063].

### Versioning

- KB version 1.27.0 → 1.28.0; touched documents (README, DOC-02, DOC-17,
  DOC-09, DOC-18) bumped accordingly.


## 1.27.0 — 2026-10-27 (review pass v27: completeness)

### Completeness additions

- DOC-09 §4's response-classification table had no row for the 64 KiB header-size cap: error class ERR-016 `HEADER_TOO_LARGE` was declared in [DOC-16 §3], defined in [DOC-13 §1], and cited by [AC-063] as enforced in [DOC-09 §4], but no enforcement row existed there. Added the row so the cap's disposition (outcome PERMANENT, error_class ERR-016, state ST-180, no payload persisted) is specified exactly where the acceptance criterion points.

### Versioning

- KB version 1.26.0 → 1.27.0; touched documents (DOC-09, DOC-18) bumped accordingly.

## 1.26.0 — 2026-10-27 (review pass v26: correctness, completeness, consistency)

### Correctness fixes

- The blocklist glob language was undefined: [CFG-029] and [CFG-037] said
  "glob patterns" but never defined metacharacters, anchoring, case
  sensitivity, or escaping — two conformant implementations could disagree
  on a security-relevant blocklist, and [CFG-037] is enforced on redirect
  hops [R-131]. New [R-043] pins the language: whole-string, case-sensitive
  match; `*`, `?`, and `\` escapes only; no character classes or implicit
  wildcards; empty pattern matches only the empty string. [CFG-029]/[CFG-037]
  cite it; AC-064/AC-067 exercise matching.
- Runtime seeds on a new domain/Host were not always in scope: the Scope
  predicate derives the seed set from existing `is_seed` records [FR-006],
  but a runtime seed's own record is created only after the predicate passes
  — under SEED_DOMAINS/SEED_HOSTS a well-formed new-domain seed would be
  recorded OUT_OF_SCOPE and never fetched, contradicting "behaves identically
  to a config seed". New [R-032] includes the seed itself in the set before
  evaluation (PREFIX_LIST remains fixed by [CFG-039]/[V-4]); [FR-006] and
  AC-058 aligned.
- [R-062] said "both records move to ST-130" on a successful redirect chain,
  contradicting its own rule that an independently in-flight target record
  ({ST-110, ST-120}) is untouched; and for a failing chain it told the
  in-flight target to record "its `pages` row", although failure completions
  insert no page row. The success sentence now carries the target-in-flight
  exception, and the exception is scoped to "on chain success" with state,
  `attempts`, and `last_error_class` untouched. The same-state-landing list
  also omitted ST-130→ST-130 (a pre-existing extraction-pending target).
- [R-402] marked "the referring URL" ST-180 on an SSRF-blocked redirect. For
  a block at hop *n* > 1 the referring URL is an intermediate hop with no URL
  Record, while [DOC-09 §4] marks the source record. R-402 now names the
  source URL Record for the state change and the Host of the redirecting hop
  for the `suspicious` flag; AC-069 aligned.
- [DOC-13 §3]'s ERR-018 floor was dimensionally wrong: it took
  `max(delay, target_Host.next_allowed_fetch_at)`, mixing a duration with an
  absolute monotonic instant (the same class as the v1.7.0 NFR-004 unit
  error). The floor is now applied to `next_attempt_mono` as an absolute
  instant; Retry-After remains a converted, never-clamped delay floor.
- The extraction completion path had no storage transaction: [T-2] inserts
  `pages` rows at fetch completion, before parsing, yet `pages.title`,
  `noindex`, `parse_ok`, and `parse_reason` are extraction outputs and
  nothing wrote them. New [T-4] commits the page-artifact upsert/materialized
  metadata and ST-130→ST-140 transition atomically and idempotently; [T-2]
  now states the extraction-owned columns may be left at defaults. AC-041
  verifies title/noindex persistence.
- The artifacts 2 MiB cap was unenforceable for large non-list fields:
  truncation covered only headings/main_text/outlinks, so a huge
  title/description/meta string could exceed the cap even after those were
  emptied. The fixed truncation order now continues through the remaining
  variable-length strings, and `word_count` is recomputed from the final
  stored `main_text` so it never describes discarded text. AC-071 added.
- `outlinks` was ambiguous about deduplication, ordering, and which
  candidates it contains, although AC-040 demands byte-identical artifacts.
  It is now the deduplicated ([R-154]), document-ordered set of
  anchor-derived candidates including nofollow and later-filtered ones, with
  anchor text per [R-156]; non-anchor sources are explicitly excluded.
- [DOC-15 §1]'s `from=creation` description omitted creation→ST-100, the
  most common record-creating transition, although [DOC-07 §2] lists three
  creation arrows. All three are now enumerated, and AC-052 checks the label.
- [DOC-09 R-145] left timings undefined for a chain aborted before its next
  hop was sent; the phase timers are now the last exchange actually
  performed, with `total` spanning the attempt to that point.

### Completeness additions

- Redirect-hop robots re-check: the hop gate was evaluated before the
  politeness/capacity wait, and step 4 sent without re-reading the verdict, so
  a robots change during a (possibly [CFG-035]-long) wait could still send.
  Step 4 now re-reads the verdict immediately before send — the hop analogue
  of [R-054] — aborting DISALLOW as ERR-017 and UNKNOWN as ERR-010. New
  AC-070.
- [V-7]: [CFG-044] (`robots_defer_backoff_start_s`) could exceed [CFG-040]
  (`robots_defer_max_s`), making the "initial backoff capped by the maximum"
  rule ill-defined. Startup now requires `CFG-044 ≤ CFG-040`; AC-060 covers
  it.
- AC-056(b) now covers the userinfo case that [R-130] already classifies.

### Consistency fixes

- AC-012's "Allow longer-match wins on tie" was garbled; it now states the
  actual [R-101] rule (longest value wins; Allow wins an exact-length tie).
- README's AC categorical scheme claimed 060+ was "security/redirects", but
  AC-060–AC-071 also cover configuration validation, resource caps, trap
  filters, and extraction caps; the scheme now says "cross-cutting
  conformance".

### Versioning

- KB version 1.25.0 → 1.26.0; touched documents (README, DOC-04, DOC-06,
  DOC-07, DOC-09, DOC-10, DOC-11, DOC-13, DOC-14, DOC-15, DOC-16, DOC-17,
  DOC-18) bumped accordingly.

## 1.25.0 — 2026-10-26 (housekeeping)

### Correctness fixes

- Citation fixes: [FR-023] classified oversized payloads as PERMANENT/ERR-007 but pointed at [DOC-09 §6] (the FetchResult field contract); the class is defined in [DOC-13 §1], so the cite now points there. [AC-020] cited [DOC-09 §6] for redirect-cap ERR-011; that rule is [R-130] (§3), so the cite now points there. [R-062] attached [R-157] (extraction determinism) to "upsert-idempotent", which this rule itself defines; [R-157] now credits the identical-artifacts claim and idempotency is attributed to the rule.

### Versioning

- KB version 1.24.0 → 1.25.0; touched documents (README, DOC-04, DOC-07, DOC-17, DOC-18) bumped accordingly.

## 1.24.0 — 2026-08-29 (housekeeping)

### Housekeeping

- Fixed the README `last-updated` date, which had gone stale (2026-08-25 → 2026-08-29) after the v1.23.0 release.

### Versioning

- KB version 1.23.0 → 1.24.0; touched documents (README, DOC-18) bumped accordingly.

## 1.23.0 — 2026-08-29 (review pass v23: completeness)

### Completeness additions

- Added AC-063 through AC-069 to close acceptance-criterion gaps for behaviors
  that were fully specified but untested: header-size rejection (ERR-016,
  [DOC-16 §3]); all four trap-filter reason codes (TRAP_PARAM, TRAP_PATH_BUDGET,
  DEPTH_LIMIT, BLOCKLIST, [DOC-06 §5]); redirect-out-of-scope termination
  (ERR-015, [R-030]); and SSRF-block redirect with host suspicious-flag
  (ERR-004 + R-402). All four trap filters and ERR-016/ERR-015 had normative
  rules and ST-190/Error classifications but no verifiable AC, so a conformant
  implementation could pass all existing ACs while violating them.

### Consistency additions

- Documented the categorical AC numbering scheme in the README conventions
  section (001–006 ingestion, 010–019 politeness/scheduling, 020–029
  fetching/errors, 030–033 state machine, 040–043 extraction/storage,
  050–059 operations, 060+ security/redirects) so the intentional gaps are
  explicit rather than ambiguous.

### Versioning

- KB version 1.22.0 → 1.23.0; touched documents (DOC-00, DOC-17, DOC-18) bumped
  accordingly.

## 1.22.0 — 2026-08-25 (review pass v22: consistency, completeness)

### Consistency fixes

- The defensive ST-150→ST-180 edge stranded a stale `next_attempt_mono`,
  contradicting the field-hygiene invariant it sits under: [DOC-12 §1]
  asserts `next_attempt_mono` is non-NULL only in ST-150, and every other
  exit from ST-150 states its clearing (the due-time promotion, the
  [R-103] sweep, the operator reset, upsert landings outside ST-150) —
  but the machine's own legal edge (unreachable in practice, yet listed,
  so bound by AC-052's legality check) did not. An implementation
  exercising the defensive branch would carry a backoff timer into ST-180.
  The edge now clears the column like every sibling exit.

### Completeness additions

- Robots-exchange redirect hops had no pinned unit accounting: §2.2 sends
  the exchange with one global + one per-Host unit and follows redirects
  "per [DOC-09 §3] hop rules", but nothing said the per-Host unit
  transfers at each hop. An implementation could hold the original Host's
  unit through a cross-host robots redirect and its subsequent politeness/
  capacity waits, so per-host inflight attribution — which AC-011 counts
  robots exchanges toward — diverged across conformant implementations.
  Pinned: [R-131]'s hop dispatch protocol governs (release-before-acquire;
  waits hold no Host unit).
- R-133's `redirect_chain` refusal enumeration omitted the [ERR-011]
  refusals that have a usable target identity: a non-followable final 3xx
  status with a parsable `Location`, and a `Location` resolving to an
  unacceptable target (non-http(s) scheme, userinfo). Whether the
  stopped-at target was recorded was unspecified — audit divergence of
  exactly the class the loop-refusal precedent ([R-132], v1.13.0)
  eliminated for loops. Pinned: recorded, as a refused hop target; a
  `Location` missing or too broken to yield an identity leaves nothing to
  record; the last-element sentence now also covers refusal-terminal
  chains (the old "received a final response" phrasing presupposed a
  followed target). AC-056(b) extended to verify the recording.

### Versioning

- KB version 1.21.0 → 1.22.0; touched documents (DOC-07, DOC-08, DOC-09,
  DOC-17) bumped accordingly.

## 1.21.0 — 2026-08-25 (review pass v21: correctness, consistency, completeness)

### Correctness fixes

- AC-057's example IP-literal seed was `http://93.184.216.34/` — a globally
  routable address (example.com's former A record). DOC-17's preamble promises
  hermetic fixtures ("a local HTTP test server + recorded responses"), and
  IN_SCOPE URLs are enqueued and fetched, so a suite following the example
  would contact the real internet — non-deterministic and offline-breaking.
  The example is now `http://127.0.0.1/`, served by the local fixture under
  the [CFG-042]=true escape hatch [R-405]; scope matching is lexical over
  Registrable Domains, never DNS-dependent, so the AC's verdicts are
  unchanged.

### Consistency fixes

- NFR-004's generation-bound sentence contradicted itself on [CFG-027]=0:
  "else one" was the complement of "recrawl and retention are both enabled",
  so it covered [CFG-027]=0 — the very case the same sentence's parenthetical
  had just exempted ("this NFR claims no bound"). Restructured into explicit,
  disjoint cases: both enabled ⇒ ceil(...) generations; [CFG-025]=0 ⇒ one
  generation per URL; [CFG-027]=0 ⇒ keep forever, no bound claimed whatever
  [CFG-025] is.

### Completeness additions

- DOC-16 §3 declares a hard per-page resource cap ("URLs per page: 1000
  extracted + overflow flag", enforced pre-allocation), but DOC-10 §2 — which
  owns extraction — pinned no cap on the combined candidate set from its six
  sources; the only 1000 there was the outlinks artifact cap, which bounds
  the recorded list, not ingestion. An adversarial page could therefore flood
  discovery unboundedly while nominally violating the declared cap, and two
  conformant implementations would diverge. New R-159 pins it: after
  resolution, normalization, filtering ([R-153], [R-155]) and within-page
  deduplication ([R-154]), at most 1000 candidates per page proceed to
  ingestion — first 1000 in document order, overflow dropped with `truncated`
  set. The truncated-flag definition includes the new cap ([DOC-10 §3]), the
  urls_discovered_total{dropped} definition covers cap overflow — keeping the
  four-bucket partition exact ([DOC-15 §1]) — and AC-062 verifies the cap.

### Versioning

- KB version 1.20.0 → 1.21.0; touched documents (DOC-05, DOC-10, DOC-15,
  DOC-16, DOC-17) bumped accordingly.

## 1.20.0 — 2026-08-25 (review pass v20: correctness, consistency, completeness)

### Correctness fixes

- Retention could manufacture the exact dangling reference [INV-2] forbids:
  the blob-deletion step fired whenever no `pages` row referenced a blob, but
  an in-flight attempt may be about to commit one — a freshly staged write in
  the [T-3] crash window, or a 304 completion [R-144] re-affirming a hash
  whose last referencing row the same sweep had just deleted. Blob deletion
  now additionally requires that no fetch attempt is in flight
  ({ST-110, ST-120}), re-evaluated every sweep ([R-502], [DOC-11 §6]);
  crash-orphaned blobs remain collectible at the first post-restart sweep.
  AC-031 extended.

### Consistency fixes

- R-212 justified gate (e)'s race-freedom with mechanisms that do not bear
  the weight (C1 ingestion serialization and the [R-103] sweep — neither
  covers worker-side [T-2] completions). The load-bearing fact is now stated:
  a concurrent completion never raises successes(D)+inflight(D) (a success
  converts the record's own inflight unit into a success, net 0; a failure
  lowers the sum), so only [R-062] target upserts can lift the sum mid-window,
  and [FR-005] sanctions exactly that excess; an in-transaction re-check of
  (e) would wrongly convert that sanctioned transient excess into ST-190
  exclusions.
- T-2 attributed host counters to "the Host of the final response" —
  undefined for response-less outcomes such as timeouts; aligned with
  [R-112]'s "the exchange that produced the outcome".
- AC-032 demanded "zero duplicate ingestions", which the v1.19.0 metric pin
  makes impossible: config-seed re-ingestion counts as
  urls_discovered_total{duplicate} by definition [DOC-15 §1]. AC-032 now
  states the [NFR-012] property directly — no re-created records, rediscovery
  semantics only — and routes the counter expectation to the duplicate
  bucket.

### Completeness additions

- bytes_downloaded_total's "every response body received" basis was unpinned
  for robots.txt exchanges: bodies received through the same fetch machinery
  but not page fetches, so implementations could diverge on counting them
  (R-240's closed-enum discipline). Pinned: included, classed by their
  Content-Type like any body [DOC-15 §1].
- exclusions_total read as either a live stock ("ST-190 records") or a
  monotonic counter; the gauge excluded_count already carries the live count.
  Pinned: cumulative entries into ST-190, monotonic [DOC-15 §1].
- The DEAD/EXCLUDED retention sweep could delete `is_seed=true` records,
  silently shrinking the Crawl Scope set [FR-006] derives from that flag —
  permanent for runtime-injected seeds, which no startup re-ingests. Seed
  records are now exempt from the step ([DOC-11 §6]). AC-043 extended.

### Versioning

- KB version 1.19.0 → 1.20.0; touched documents (DOC-11, DOC-12, DOC-15,
  DOC-17) bumped accordingly.

## 1.19.0 — 2026-08-25 (review pass v19: correctness, consistency, completeness)

### Correctness fixes

- R-051 counted the dispatch-time cap gate [FR-011(e)] among unit-release
  cases, but that exclusion fires on an ST-100 candidate before [T-1]
  ([DOC-12 §3]): the record holds no units yet, and a literal implementation
  following R-051's list would decrement counters it never incremented —
  corrupting [INV-3]/[FR-011(b)] accounting. R-051 now states the no-unit
  fact for pre-dispatch exclusions explicitly.
- R-231 claimed `attempts` "resets to 0 only when the record leaves ST-140
  for ST-100", denying the operator DEAD reset's documented `attempts := 0`
  ([DOC-13 §4], [DOC-07 §2] edge) — an implementation treating R-231 as
  exhaustive would preserve exhausted budgets across resets. The reset path
  is now listed (same defect class as the v1.16.0 R-201 narrowing).

### Consistency fixes

- Priority recomputation points were enumerated inconsistently: [FR-006]
  recomputes priority when ingestion sets `is_seed=true` on a pre-existing
  record, while [R-201]/[DOC-12 §1] declared their three-point list
  exhaustive ("never recomputed mid-cycle"). The seed-flag case joined both
  enumerations.
- INV-5 said rediscovery "MAY update `last_seen_at`", but every [FR-051]
  branch mandates the update — the invariant understated a MUST.
- The `next_attempt_mono` field-hygiene principle ("a backoff timer must not
  survive outside ST-150", [DOC-13 §4]/[R-062]) was violated by two legal
  exits that left stale timers behind: the ST-150→ST-100 promotion
  ([DOC-12 §1]) and the [R-103] robots-unknown sweep (ST-150→ST-190). Both
  now clear the column; with this and the existing writers,
  `next_attempt_mono` is non-NULL only in ST-150. AC-027 and AC-053
  extended to verify it.

### Completeness additions

- `urls_discovered_total{duplicate}` had no defined trigger — the last
  unpinned bucket of that counter (same defect class as the v1.16–v1.18
  pins): whether a rediscovery, a seed re-injection hit, or an upsert onto
  a pre-existing record incremented it was unspecified and counts could
  diverge across conformant implementations (R-240's closed-enum
  discipline). Pinned: `duplicate` = ingestion events finding a
  pre-existing record ([FR-051]/[INV-5], seed re-injection [FR-006],
  [R-062] upserts onto pre-existing records), making the four buckets an
  exact partition of every ingestion event [DOC-15 §1].
- `bytes_downloaded_total`'s counting basis was undefined for discarded
  bodies: an [ERR-008]-rejected type or an [ERR-007] mid-stream abort could
  plausibly count or not, diverging implementations. Pinned: every received
  body counts (abort bodies up to the abort; a `304` body contributes
  nothing) [DOC-15 §1]. AC-052 extended.

### Versioning

- KB version 1.18.0 → 1.19.0; touched documents (DOC-03, DOC-07, DOC-08,
  DOC-12, DOC-13, DOC-15, DOC-17) bumped accordingly.

## 1.18.0 — 2026-08-25 (review pass v18: correctness, consistency, completeness)

### Correctness fixes

- FR-042 mandated resolving every discovered link "against the final response
  URL (post-redirect)", directly contradicting [R-021]/[R-153], which let a
  valid `<base href>` override the final URL as resolution base — an
  implementation following FR-042 verbatim would mis-resolve outlinks on
  base-href pages and violate [R-157]'s determinism contract for them.
  FR-042 now resolves against the extraction base ([R-020] with the [R-021]
  override); `discovered_from` remains the page's final URL identity, glossed
  as provenance rather than resolution base. AC-040 extended with a
  `<base href>` fixture.

### Consistency fixes

- The `page_artifacts.final_url_identity` column comment cited only [R-020]
  as "the link-resolution base", while its owning definition [DOC-10 §3] and
  the determinism framing treat the base as [R-020]/[R-021] (the payload's
  own `<base href>` participates). Comment aligned.
- The operator DEAD reset ([DOC-13 §4], [DOC-07 §2] edge label) left a stale
  `next_attempt_mono` in place — inert while the record sits in ST-100, but
  contradicting the field-hygiene principle [R-062] pinned for upsert
  landings ("a stale backoff timer must not survive" outside ST-150). Both
  statements now clear it; the reset's `once_retried_classes` clearing is
  cross-referenced to [R-232].

### Completeness additions

- `urls_discovered_total{dropped}` was ambiguous for runtime-seed rejects:
  [FR-006] demands rejection "identically to discovery-time discards"
  ([R-001]/[R-002]), but whether those rejects increment the dropped bucket
  (they have no URL Identity, yet the counter needs none) was unspecified and
  counts could diverge across conformant implementations (R-240's
  closed-enum discipline). Pinned: they count as `dropped` [DOC-15 §1].

### Versioning

- KB version 1.17.0 → 1.18.0; touched documents (DOC-04, DOC-07, DOC-11,
  DOC-13, DOC-15, DOC-17) bumped accordingly.

## 1.17.0 — 2026-08-25 (review pass v17: correctness, consistency, completeness)

### Correctness fixes

- Retention contradicted its own "0 = keep forever" parameters: [DOC-14]
  defines [CFG-027]=0, [CFG-033]=0, and [CFG-043]=0 as *keep forever*
  (and [NFR-004] reasons explicitly about the [CFG-027]=0 case), but every
  §6 deletion condition was stated as a bare threshold — "older than 0
  days" / "`fetch_ts` < now − 0" — which would purge the entire store on
  each sweep at those settings. Each of the three steps now states its
  zero-disables-deletion semantics. AC-043 extended.

### Completeness additions

- T-2 enumerated `last_error_class` writers incompletely: it listed only
  PERMANENT-sets / success-clears / ordinary-RETRYABLE-unchanged, but a
  RETRYABLE outcome that exhausts the budget enters ST-180 and sets the
  class ([DOC-13 §3]'s DEAD branch, echoed by the schema comment and
  [DOC-13 §4]'s "retain last error class"). An implementer reading only
  T-2 could leave the column NULL or stale on budget exhaustion. T-2 now
  names the DEAD branch; AC-024 extended to assert the recorded class.
- The counting basis of `exclusions_total` was ambiguous for OUT_OF_SCOPE
  drops under [CFG-038]=false: they produce no ST-190 record, so whether
  they increment a metric whose Meaning is "ST-190 reasons" was undefined
  and counts could diverge across conformant implementations (R-240's
  closed-enum discipline). Pinned: the series counts ST-190 records by
  reason code and is exposed regardless of [CFG-038]; drops are counted
  only by `urls_discovered_total{dropped}` [DOC-15 §1]; CFG-038's note
  aligned.

### Versioning

- KB version 1.16.0 → 1.17.0; touched documents (DOC-11, DOC-14, DOC-15,
  DOC-17) bumped accordingly.

## 1.16.0 — 2026-08-25 (review pass v16: correctness, consistency, completeness, unambiguity)

### Correctness fixes

- Stale `last_error_class` survived recovery: [R-062]/AC-061(d) require a
  RETRYABLE redirect-chain upsert to set the target's `last_error_class`, but
  no success path ever cleared it — [T-2] owned the column "on failures" only,
  and [DOC-13 §3] writes it only on DEAD/PERMANENT. A record upserted into
  ST-150 with the chain's class, then promoted ST-150→ST-100 and fetched
  successfully by itself, carried that stale failure class through
  ST-130/ST-140 indefinitely — contradicting the column's documented meaning
  ("the outcome that entered ST-180") and reporting a failure that no longer
  exists. [T-2] now owns `last_error_class` on both branches (PERMANENT sets,
  successful outcomes clear, ordinary RETRYABLE outcomes leave unchanged);
  the schema comment states both writers; R-062 notes the class's transience;
  AC-061(d) extended to verify the clear-after-recovery.
- R-201 was narrower than every other assignment of priority recomputation:
  [DOC-12 §1], DOC-07's operator-reset edge label, FR-051, and [DOC-13 §4]
  recompute on recrawl due, rediscovery refresh, and operator reset, while
  the normative rule named only recrawl — an implementation treating R-201 as
  the rule would skip recomputation on two legal paths (same defect class as
  the v1.4.0 R-231 unification). R-201 now lists all three.
- DOC-16's front-matter version was not bumped in the 1.15.0 pass although its
  §5 was edited there ("touched documents … bumped accordingly"); repaired to
  1.15.0.

### Completeness additions

- `urls_discovered_total` was undefined for URL Records created by redirect
  final-target upserts: they are not [FR-003]/[FR-004] ingestions, so whether
  they increment the counter was unspecified and counts could diverge across
  conformant implementations (R-240's closed-enum discipline). Pinned:
  upsert creations count as `ingested` [DOC-15 §1].
- ERR-018's host-counter treatment was defined only implicitly: R-112
  enumerates exactly which RETRYABLE classes increment
  `consecutive_failures` (ERR-018 absent ⇒ no increment) and calls out
  ERR-010 explicitly, but ERR-018 — also RETRYABLE — went unmentioned,
  inviting a plausible mis-implementation that increments it. The exclusion
  is now explicit, with the rationale (the wait reflects the target Host's
  own Crawl-delay, and the last exchange ran against the redirecting Host).
- R-141 still said "log anomaly metric" without naming it; the rule now names
  `content_length_mismatch_total` [DOC-15 §1] (the metric table already
  back-referenced R-141).

### Consistency fixes

- FR-030 glossed `robots_state` = INITIAL as "before any first fetch to that
  Host", but a Host whose robots acquisition failed has had fetch activity
  while legitimately remaining INITIAL — the operative criterion is the
  authoritative verdict ([R-106]). Gloss aligned.
- The `pages` primary-key comment justified same-run refetch upserts with an
  "operator-triggered refresh" — no such action exists in the operator API
  surface ([DOC-16 §5]: inject seeds, DEAD reset, drain). Replaced with the
  defined cause: rediscovery refresh under [CFG-021]=true [FR-051].

### Versioning

- KB version 1.15.0 → 1.16.0; touched documents (DOC-04, DOC-07, DOC-08,
  DOC-09, DOC-11, DOC-12, DOC-15, DOC-17) bumped accordingly; DOC-16 repaired
  to 1.15.0 for the missed prior-pass bump.

## 1.15.0 — 2026-08-25 (review pass v15: correctness, consistency, completeness, unambiguity)

### Correctness fixes

- DOC-07 §1's terminal note asserted that ST-140 "re-enters ST-100 only via
  recrawl [FR-050], rediscovery refresh [FR-051], **or the [R-062] upsert**",
  but the upsert never lands a record in ST-100 — its edges go directly to
  fetch-outcome states ([DOC-07 §2]). The note now separates ST-140's exits:
  the two ST-100 re-entry paths (recrawl, rediscovery refresh) versus the
  upsert's direct move to ST-130/ST-150/ST-180 without passing through
  ST-100.

### Completeness additions

- DOC-10 §4 mandates a parse-failure reason string "recorded on the `pages`
  row only", but the `pages` schema had no column to store it in.
  `pages.parse_reason` (NULL when `parse_ok=true`) now carries the ERR-009
  detail [DOC-11 §1].
- R-310's decompression-bomb abort named no error class; it is now pinned to
  the over-cap classification of [FR-023] — outcome PERMANENT, error_class
  ERR-007, no partial payload persisted. AC-022 extended with the
  decoded-size case.

### Consistency fixes

- DOC-09 §2's total-transfer timer note ("resets at each redirect hop; it
  does NOT span the whole chain") read as contradicting [R-145]'s
  "`timings_ms.total` spans the entire chain": one governs the enforcement
  timer, the other the reported metric. The note now states both explicitly.
- DOC-16 §5 said operator actions are served by the HTTP listener "when
  [CFG-034] is set", omitting [R-406]'s disablement on non-loopback binds;
  now scoped to loopback addresses with the cross-reference added.
- DOC-08 §2.3's deferral-backoff parenthetical buried the [CFG-040] cap after
  a clause about streak clearing ("...is cleared when an authoritative
  verdict is obtained — cap [CFG-040]"), making the cap's attachment
  ambiguous; restructured so the cap attaches to the backoff and the
  streak-clearing reads cleanly (no semantic change).
- R-211's wake-source clause contained a garbled verb form ("creates or
  re-due-s a candidate"); rewritten as "creates a candidate, makes a record
  due".

### Versioning

- KB version 1.14.0 → 1.15.0; touched documents (DOC-07, DOC-08, DOC-09,
  DOC-11, DOC-12, DOC-16, DOC-17) bumped accordingly.

## 1.14.0 — 2026-08-24 (review pass v14: correctness, consistency, completeness, unambiguity)

### Correctness fixes

- Global-concurrency TOCTOU on [FR-011(b)]: the gate was verified only at
  selection time, but robots exchanges acquire a global unit from outside
  the dispatch loop — a hop-gate query on a fetch worker can initiate an
  acquisition [R-105], [R-131] — so a robots acquisition landing between
  selection and [T-1] could push global inflight past [CFG-010].
  [DOC-08 §2.2] had made the robots side's acquisition atomic, but nothing
  said the page side's was. New R-212: the scheduling loop is the sole
  executor of [T-1] (dispatches strictly serialized), the global counter is
  in-memory and mutated only atomically (acquisitions are
  check-and-increments shared by dispatch and robots exchanges; releases
  are decrements), and a dispatch finding the pool full at commit time
  commits nothing — the record stays ST-100 and is re-selected on the next
  wake (unit-releasing events are wake sources [R-211]).

### Completeness additions

- Runtime seed injection onto a pre-existing record was undefined:
  [FR-006] said injections "behave identically to config seeds", but for
  an identity that already has a URL Record nothing said whether `is_seed`
  flips — and the scope set ([DOC-06 §4]) is derived from seed records, so
  an operator injecting a seed to expand scope could silently get no
  expansion. Ingesting a seed onto an existing record (config re-ingestion
  or injection) now sets `is_seed=true` idempotently, recomputes priority,
  and otherwise follows rediscovery semantics [FR-051] — injection never
  re-activates DEAD/EXCLUDED records [DOC-13 §4]. AC-058 extended.
- Interim `1xx` responses had no classification for page fetches: a stream
  that ends (or stalls) without a final status matched no row of the
  DOC-09 §4 table. New row: `1xx` is never an outcome — interim responses
  are consumed by the transport, the [CFG-014] header timer runs until the
  final status line's header block, and its expiry classifies ERR-012
  (robots already treated a final `1xx` as deferral [DOC-08 §2.3]); the
  §2 timer note aligned.
- [R-062] creation-time vs. overwrite fields: the rule assigns `depth` and
  `discovered_from` (and, implicitly, `source_run_id`, `raw_first_seen`,
  `is_seed`) to the target record but never said whether an upsert onto a
  pre-existing record rewrites them — an implementer could clobber the
  record's provenance (e.g. replace a discovered record's depth-0 lineage).
  These fields are now written only at creation; a pre-existing record
  keeps them, and the upsert's field effects are exactly those R-062/[T-2]
  name. New AC-061(g).
- Glossary **Host** did not define its port component: "a
  `(scheme, hostname, port)` triple" is ambiguous about whether the port is
  the URL's explicit port or the scheme default — `http://h/` and
  `http://h:80/` must share one Host key for robots, politeness, and scope.
  The port is now defined as the *effective* port (explicit if present,
  else the scheme default).
- [CFG-025], [CFG-027], [CFG-043] carried no explicit lower bound
  ("0 = never/keep forever" implies but does not state ≥0); the range
  column now states it so [V-1] validation is total for every key.

### Consistency fixes

- Every reference of the form "[DOC-08 §2.2]"/"§2.3"/"§2.4" (glossary,
  [DOC-09], [DOC-11], [DOC-13], [DOC-17]) pointed at subsections that did
  not exist as headings — DOC-08 §2 was a numbered list, so the anchors
  were unresolvable and an implementer had to guess that "§2.3" meant
  list item 3. The four items are now real subsections (§2.1 Cache lookup,
  §2.2 Fetch, §2.3 Status interpretation, §2.4 Cache stores), in-text
  "per item 3"-style references were normalized to the new anchors, and
  R-105's stale historical aside ("previously its initiator was implicit in
  §2.1's 'else fetch'") was dropped.
- [R-000] now states the specific-over-general tiebreak the README prose
  asserted but the normative rule omitted: within a level, the more
  specific document wins; R-nnn rules rank with FR/NFR except the security
  and politeness blocks already claimed by levels (1)–(2).
- [DOC-07 §1]'s ST-110 description ("holding its global unit and
  source-Host unit") contradicted [R-051]'s unit-transfer rule once a
  chain has hopped (the held unit belongs to the Host of the most recent
  request, not the source's). Now "at most one Host unit [R-051]".
- Unresolvable named section references normalized: "[DOC-03 §Deployment]"
  → "[DOC-03 Deployment model]" and "[DOC-01 §Success]" → "[DOC-01
  Success criteria]" (the headings are unnumbered).

### Versioning

- KB version 1.13.0 → 1.14.0; all touched documents bumped accordingly.

## 1.13.0 — 2026-08-24 (review pass v13: correctness, completeness, consistency, unambiguity)

### Correctness fixes

- The DOC-07 §2 transition list omitted every [R-062] upsert-overwrite
  edge: R-062 (and AC-026, AC-061) require a redirect final-target upsert
  to *replace the state of a pre-existing record* — e.g. ST-190/`CAP_REACHED`
  →ST-130 on success, ST-180→ST-150 on a retryable outcome, ST-140→ST-180 on
  a permanent one — but the machine listed only the creation arrow for new
  target records while declaring "no other transitions exist … any observed
  other transition is a defect". An R-062-conformant upsert onto an existing
  record would itself be a "defect", and AC-052's only-legal-pairs metric
  check would fail on it (same defect class as the v1.8/v1.11/v1.12
  missing-edge fixes). Grouped edge added, with the no-metric rule for
  same-state landings (ST-150→ST-150, ST-180→ST-180, ST-190→ST-190) so the
  metric check stays decidable. New AC-061(e).
- NFR-004's disk bound was false at the [CFG-027]=0 edge: the
  generations-retained formula ceil([CFG-027]×86400 / …) evaluates to 0
  when retention is disabled, while [CFG-027]=0 in fact means *keep
  forever* — pages never expire, so growth across recrawl generations is
  unbounded. The bound is now scoped to [CFG-025]>0 *and* [CFG-027]>0, with
  the keep-forever case explicitly excluded from the NFR's claim (operator
  choice, not a system property).
- R-132 loop detection did not include the original identity in the
  repetition check, so A→B→A was only catchable on a *later* B — yet AC-021
  requires detection "at first repetition". The rule now fires when a hop
  target equals the original identity or any earlier hop target. This in
  turn exposed a contradiction in R-133: `redirect_chain` "never [contains]
  the original identity", yet the loop-refused hop target *is* the original
  identity and AC-015/AC-020 require refused hops to be recorded. R-133 now
  says the list holds hop targets only (never the requested URL as such) and
  a loop-refused target equal to the original identity is still recorded.
  AC-021 extended to pin both.

### Completeness additions

- robots.txt status interpretation had no row for a final response that is
  neither 2xx, 4xx, 5xx/network-error, nor decode-failure, and not a
  followable redirect — concretely a spurious `304` (the robots request
  sends no validators, but that is not a guarantee [R-144]) or
  a `300`. Such a verdict was undefined, so implementations could diverge
  (e.g. treat 304 as "reuse cache", which no rule defines). DOC-08 §2.3 now
  routes every such final status to UNKNOWN/deferral, fail closed
  [DEC-007]. AC-013 extended.
- Page-fetch classification had the mirror gap: a `3xx` outside the
  followable set {301, 302, 303, 307, 308} — e.g. `300`, with or without a
  `Location` — matched no row of the DOC-09 §4 table (only
  missing/unparsable `Location` was covered). R-130 and the table now
  terminate such an attempt PERMANENT/ERR-011, with the `304` carve-out
  noted (success-unchanged per §4).
- [R-062] field hygiene on overwrite upserts was unspecified: moving a
  record out of ST-190 left a stale `exclude_reason` (the schema defines
  the column only for ST-190 [DOC-11 §1]), and landing outside ST-150 left
  a stale `next_attempt_mono`. Both are now cleared by rule. New AC-061(e).
- [R-062] yes-once accounting ([R-232]) was unspecified for the target
  record: a chain failing ERR-003/ERR-013 on its final hop appends the class
  to the source's `once_retried_classes`, but nothing said whether the
  upserted target's list is touched — leaving the target's own later retry
  cycle with undefined once-only semantics. The mirror rule is now
  normative: the class is evaluated against (and appended to) the target's
  own list; already-listed ⇒ PERMANENT for the target. New AC-061(f).
- T-2's transaction set said only "urls.state update" while several rules
  make [T-2] the commit point for other URL columns: the recrawl
  `due_at_mono` and `consecutive_unchanged` [DOC-12 §4] (R-211 already
  asserted this), and on failures `last_error_class` and
  `once_retried_classes` [DOC-13 §3], [R-232]. The set now names them, so
  crash-atomicity coverage is explicit rather than inferred.
- DOC-11 §5's index list omitted every index needed by the DEAD/EXCLUDED
  url-record retention scan (the §6 sweep keys on `last_seen_at` else
  `updated_at` filtered by state). Added (state, updated_at) and
  (state, last_seen_at).

### Consistency fixes

- R-240 claimed "all labeled values come from closed enums in this KB",
  but `inflight_per_host{host}` and `host_next_allowed_ms{host}` label on
  host keys — not a closed enum. The rule now scopes the closed-enum
  guarantee to everything except the per-host series' `host` label
  (cardinality bounded by contacted Hosts).

### Versioning

- KB version 1.12.0 → 1.13.0; all touched documents bumped accordingly.

## 1.12.0 — 2026-08-24 (review pass v12: correctness, completeness, consistency, unambiguity)

### Correctness fixes

- The DOC-07 §2 transition list was missing the crash-recovery edge
  ST-110→ST-180: [R-060] reclassifies every {ST-110, ST-120} record at
  startup and sends budget-exhausted ones to ST-180, but the machine listed
  the crash edge from ST-110 only to ST-150 while declaring every unlisted
  transition a defect — an R-060-conformant restart would itself be a
  "defect", and AC-052's only-legal-pairs metric check would fail on it
  (same defect class as the v1.8.0 missing-edge fixes). Edge added; AC-030
  extended to kill during either in-flight state.
- [R-062] retryable upserts could strand a record in ST-150 forever:
  overwriting a terminal ST-180 record whose `attempts` = [CFG-020] (the
  normal state of a budget-exhausted DEAD record) with a chain's RETRYABLE
  outcome produced an ST-150 record holding attempts ≥ [CFG-020] — but the
  ST-150→ST-100 promotion requires attempts < [CFG-020] [DOC-12 §1], the
  defensive ST-150→ST-180 edge is unreachable [DOC-07 §2], and retention
  deletes only DEAD/EXCLUDED records, so the record could never leave
  ST-150. A RETRYABLE-outcome upsert now lands in ST-180 when the target's
  own budget is exhausted, restoring the invariant that ST-150 records
  always hold attempts < [CFG-020]. New AC-061(b).
- T-2 hop-abort unit accounting risked a double decrement: it said the
  [ERR-018]/[ERR-010]/[ERR-017]/[ERR-019] aborts "release exactly the unit
  held, on the Host whose response carried the unfollowable redirect" —
  but under [R-051]/[R-131] release-before-acquire that unit was already
  released when the redirect response arrived (R-131's own robots-await
  note says "no Host unit held"), and R-131 never pinned where the hop
  gate checks sit relative to the release. The protocol now fixes the
  order — release at response receipt, then gate evaluation holding no
  unit, then the wait, then acquire immediately before the send — and T-2
  decrements the unit of the most recent request still in flight (none
  for pre-send aborts).
- [R-401] vs. the test harness: the fixture server had to bind port
  80/443 (privileged ports) because no escape hatch existed for the port
  restriction — [CFG-042] relaxed only R-400.2 — making every
  local-fixture AC impractical in unprivileged CI despite NFR-009.
  [CFG-042]=true now also relaxes [R-401] (test-only, WARN, and
  production-forbidden unchanged) [R-405].

### Completeness additions

- `robots_state` was never assigned by any rule: the enum
  (INITIAL|OK|ALLOW_ALL|DEFERRED) existed in the schema, but nothing mapped
  outcomes to states or states to gate verdicts — e.g. the verdict after a
  deferral expires but before the [R-105] retry completes was undefined.
  New R-106: parsed 2xx ⇒ OK, 4xx ⇒ ALLOW_ALL, deferral ⇒ DEFERRED,
  authoritative verdict clears DEFERRED; the gate returns UNKNOWN iff
  robots_state ∈ {INITIAL, DEFERRED}. AC-013 asserts the transitions.
- [R-062] scope for aborted chains was undefined: "on completion of a
  redirect chain … the chain's final target" did not say whether a chain
  aborted before sending to its would-be next hop ([ERR-004]/[ERR-015]/
  [ERR-017]/[ERR-019]/[ERR-010]/[ERR-018]/loop/cap) upserts a target
  record — every hop rule says "target never fetched", yet R-062's
  failure states (ST-150/ST-180) invited the opposite reading. Now: the
  upsert applies only when the final request was sent; pre-send aborts
  record the outcome on the source only. New AC-061(c).
- [R-062] failure upserts left the target's `last_error_class` and
  `next_attempt_mono` undefined. Now: failure upserts set
  `last_error_class` to the outcome's class (success clears it), and a
  retryable upsert's `next_attempt_mono` mirrors the source's — one
  chain, one retry schedule, since the source's next attempt re-runs the
  chain [R-131] and re-upserts. New AC-061(d).
- [R-133] `redirect_chain` membership was ambiguous (does the list include
  the followed final target, or only blocked hops?): AC-015 requires
  never-fetched blocked hops in the list, so the symmetric definition is
  now normative — every hop target the chain acted on (followed, or
  refused at a gate/limit), never the original identity, empty for a
  no-redirect fetch. `final_url_identity` is likewise pinned: the URL of
  the last response received (self for no-redirect; the redirecting hop
  for a pre-send abort; the final target otherwise). AC-020 extended.
- DOC-09 §4 lacked a row for SSRF-blocked redirect hops — [R-400]/[R-402]
  define the outcome but the response-classification table omitted it
  (permanent, ERR-004, referring Host flagged suspicious, target never
  fetched). Row added.
- [R-141] referenced an undefined "anomaly metric" (R-240's closed-enum
  discipline has no such series). New `content_length_mismatch_total`
  counter [DOC-15 §1].
- Hardcoded cadences parameterized per DOC-14's every-tunable-has-a-CFG-id
  rule (same class as the v1.9.0 CFG-044 fix): new CFG-045
  `run_summary_every` (was "N=1000" [DOC-15 §4]) and CFG-046
  `retention_sweep_interval_s` (was "runs hourly" [DOC-11 §6]); the
  retention job is also identified as an in-process maintenance task
  [DEC-002].
- The operator DEAD reset [DOC-13 §4] and the [R-054] UNKNOWN compensation
  did not set `due_at_mono` (immediate candidacy was only inferable from
  the stale pre-dispatch value): both now set `due_at_mono` := now.
- ST-150→ST-100 retry promotions left priority handling unspecified (a
  determinism-relevant ordering input): they preserve the record's
  priority; priority is recomputed only on [R-052] transitions and the
  operator reset [DOC-12 §1].

### Consistency fixes

- `text/xml` was absent from [R-143]'s stored-non-HTML set while
  `application/xml` was included — both are common XML media types and
  RSS/Atom feeds are frequently served as `text/xml`. Added, with the
  [DOC-15 §1] `content_type_class` xml note aligned.
- AC-050's "in-flight complete ≤ total_transfer_timeout" is unsatisfiable
  for multi-hop chains ([CFG-015] resets per hop [DOC-09 §2]; inter-hop
  waits ≤ [CFG-035] are legal [R-131]) — and DOC-03's drain wording had
  the same over-tight bound. Both now state the real bound: completion
  within the task's bounded timers.
- NFR-004's "at most [CFG-005] distinct payloads per recrawl generation"
  now carries the [R-062] bounded-exemption qualifier ([FR-005]) — the
  total can exceed [CFG-005] by in-flight-chain final targets.
- Crawl Session "lineage" was undefined although the term anchors the
  Run-spanning semantics [DOC-03], [DOC-11 §1]: a Session is now the
  sequence of Runs over one Metadata Store lineage; the first Run against
  a fresh (empty) store begins a new Session [DOC-00].

### Versioning

- KB version 1.11.0 → 1.12.0; all touched documents bumped accordingly.

## 1.11.0 — 2026-08-24 (review pass v11: correctness, completeness, consistency, unambiguity)

### Correctness fixes

- The DOC-07 transition list was incomplete and self-contradictory: it
  showed only two record-creating arrows ((creation)→ST-100,
  (creation)→ST-190) and declared "no other transitions exist", yet the
  [R-062] redirect final-target upsert creates records directly in the
  fetch-outcome states (ST-130/ST-150/ST-180) — an implementer following
  DOC-07 literally would reject those transitions as defects, and
  [DOC-15 §1] hardcoded "the two record-creating transitions", leaving
  the upsert's creation metrics unspecified. Added the creation arrow
  (with its no-ST-100-phase rationale: every per-hop gate was verified in
  flight [R-131]) and aligned DOC-15.
- FR-005 contradicted itself: the enqueue-time clause asserted "the total
  of non-EXCLUDED records never exceeds [CFG-005]", while the same
  requirement exempts [R-062] final-target upserts from [CFG-005] (bounded
  by in-flight chains) — so the total CAN exceed the cap by exactly those
  upserts. The parenthetical is now qualified with the exemption.
- robots.txt TTL was the only scheduler-consumed expiry measured against
  wall-clock time (`robots_fetched_at`), violating [DEC-012] (scheduler
  time is monotonic) and breaking replay determinism [NFR-006], [AC-033]:
  every other gate-relevant expiry (politeness window, deferral, backoff,
  due times) is monotonic, but a wall-clock TTL drifts under virtual time
  and clock jumps. New `hosts.robots_fetched_at_mono` column is the TTL
  basis ([DOC-08 §2.1]); the TEXT field remains as an audit timestamp
  only [DOC-11 §1].
- FR-031's exclusion timing was undefined in the dispatch loop: the
  [DOC-12 §3] pseudocode waits for and picks only gate-PASSING
  candidates, so a due record whose robots verdict is DISALLOW that is
  never selected (e.g. outranked by higher-priority work on other Hosts,
  or its Host's window never opens) would linger in ST-100 forever —
  never dispatched, never excluded, invisible to the [R-103] sweep
  (UNKNOWN timeouts only) and to retention (which deletes only
  DEAD/EXCLUDED records). §3 now requires the ST-100→ST-190/
  `ROBOTS_DISALLOW` exclusion at verdict-evaluation time, with the same
  termination argument as gate (e).

### Completeness additions

- R-105's trigger list omitted the post-deferral case: after
  `robots_deferred_until_mono` expires, some event must re-initiate
  robots acquisition, but only INITIAL and TTL-expiry triggers were
  enumerated (the §2.3 retry's initiator was implicit in §2.1's "else
  fetch"). The first gate query after a deferral expires is now an
  explicit trigger.
- Robots redirect-hop failure causes were under-enumerated: "terminates
  without a final response" listed only redirect-cap exhaustion, SSRF
  block, and ERR-018 — omitting redirect loops [R-132], missing/
  unparsable/non-http(s) `Location` [R-130], and URL-blocklist matches.
  All are now listed, and the [CFG-037] blocklist is explicitly applied
  to robots redirect hops (R-131's not-bypassable rule, robots fetches
  included; previously unstated whether it applied at all).
- Robots-exchange unit acquisition atomicity: [DOC-08 §2.2] said the
  exchange "holds one per-Host and one global unit while in flight" but
  not how they are acquired. Now: both units are acquired atomically
  before the request is sent (mirroring [T-1]); while waiting for
  capacity the exchange holds no units — ruling out a capacity-wait
  cycle against a saturated global pool by the same release-before-
  acquire argument as [R-131].
- `robots_deferred_until_mono` is now explicitly cleared together with
  `robots_deferred_since_mono` and the streak counter when an
  authoritative verdict is obtained (a stale expiry value could
  otherwise mis-key R-211's sleep list).
- R-131 vs R-105 interplay: a hop robots check returning UNKNOWN merely
  because an acquisition is in flight on the target Host is AWAITED
  (bounded by the robots exchange's timeouts, no Host unit held) —
  ERR-010 aborts apply only to actual deferral. Previously "verdict is
  UNKNOWN" read as an unconditional abort, wasting a retry attempt on a
  healthy Host whose robots.txt was simply still downloading.
- R-102: multiple `Crawl-delay` lines in the applicable group — the
  first one applies (error-tolerant parsing ignores the rest).
- `meta_robots` tokenization defined ([DOC-10 §3]): tokens split on
  commas/whitespace; `none` ≡ `noindex,nofollow`; unknown tokens ignored
  — previously `none` and separator handling were unstated, yet
  [FR-045]'s noindex/nofollow behavior keys off this artifact.
- New AC-060: the configuration validation rules [V-1]–[V-6] had no
  acceptance criterion (V-4/V-5 were only partially covered via
  AC-002/AC-005); it verifies abort-before-any-I/O with an offending-key
  error for every V-rule.

### Consistency fixes

- "Terminal" was used in two senses: the DOC-07 §1 table marks ST-140
  Terminal?=yes (yet it has outgoing transitions), while [R-062] writes
  "Terminal records (ST-180, ST-190)". §1 now defines the term (fetch-
  cycle terminal, no failure-path exits) and notes that rules meaning
  {ST-180, ST-190} name the states explicitly.
- INV-1 said hop chains are "persisted on the source record's
  `redirect_chain`" — the column lives on the attempt's `fetch_events`
  row [R-133], [DOC-11 §1]; wording fixed.
- DOC-12 §4: "any full 200 resets it" → any full (non-304) 2xx success
  (a 204/206-style success also ends an unchanged streak; "200" read
  literally excluded them).
- FR-032 carried a duplicated trailing "[DOC-08 §4]" cross-reference;
  removed.

### Versioning

- KB version 1.10.0 → 1.11.0; all touched documents bumped accordingly.

## 1.10.0 — 2026-08-23 (review pass v10: correctness, completeness, consistency, unambiguity)

### Correctness fixes

- Redirect-hop concurrency accounting could deadlock (R-131/T-2/R-051):
  the model had a task hold its source Host's [T-1] unit for the whole
  chain AND acquire a target-Host unit per hop AND a second global unit
  per hop. Two cross-host chains A→B and B→A under [CFG-009]=1 each hold
  their source Host's unit while waiting for the other's — a wait cycle
  with no timeout covering slot waits (fetch timers only run during HTTP
  exchanges); a same-host redirect self-deadlocks at [CFG-009]=1, and small
  [CFG-010] deadlocks on the phantom second global unit (a chain runs in
  one worker and cannot consume two). Replaced with release-before-acquire
  unit transfers [R-051]: one global unit per task spanning [T-1]..[T-2]
  ([DOC-00] glossary now defines Global/Per-Host Concurrency in task/request
  terms); at most one Host unit per task, released when its response is
  received and re-acquired immediately before the next request, so a
  waiting task holds no Host unit and waits cannot cycle. T-2 decrements
  exactly the one unit still held (Host of the most recent request — which
  is also [R-112]'s counter-attribution Host); hop window advance made
  explicit (identical to [FR-012]); R-060's inflight rebuild restated as an
  exact reset-to-0 (a crashed record's unit Host is unrecoverable under
  transfers, and every unit-owning record is reclassified anyway). AC-011,
  AC-026, AC-055 aligned, incl. a new A↔B deadlock fixture.
- EffectiveDelay unit mismatch [DOC-08 §4]: `max(CFG-007 /*ms*/,
  crawl_delay(h) /*seconds*/, backoff_ms(h))` compared a raw seconds value
  against millisecond terms — a `Crawl-delay: 5` would be honored as 5 ms
  (same dimensional class as the v1.7.0 NFR-004 fix). The formula now
  converts: `1000 × crawl_delay_s(h)`, with all three terms annotated in
  milliseconds; FR-032 and AC-014 aligned (AC-014 previously wrote
  "CFG-007=5s" for a ms-valued parameter).

### Completeness additions

- New R-105: robots acquisition is single-flight per Host and lazily
  initiated (first gate query against an INITIAL Host, or first query after
  TTL expiry [R-104]); concurrent queries await the in-flight exchange;
  acquisition completion is a scheduler wake source. Previously nothing
  defined who initiates the robots fetch or deduplicated concurrent gate
  queries, and R-211's wake list covered only revalidation completions.
- Robots deferral-backoff streak persisted: `hosts.robots_defer_failures`
  column added [DOC-11 §1] — the "×2 per consecutive failure" escalation
  [DOC-08 §2.3] otherwise resets on restart (same phantom-state class as
  the v1.9.0 once_retried_classes fix).
- R-144 generalized to all 304s with no usable stored payload: retention-
  deleted blobs (already covered) plus first-fetch/unconditional 304s
  (previously undefined); an unconditional refetch that also returns 304 is
  PERMANENT/ERR-014 — the guard bounds the refetch to one per attempt
  (otherwise a broken server could loop it). New AC-059 (the R-144 path
  had no acceptance criterion at all).
- FR-005(1): the enqueue-time [CFG-005] check and record insertion are one
  transaction (ingestion serialized in C1) — concurrent discoveries could
  otherwise overshoot the total (TOCTOU; [CFG-005], unlike [CFG-006], has
  no dispatch-time gate to catch an overshoot).
- New V-6: [CFG-003] must be a non-empty subset of {http, https} (an empty
  set silently crawls nothing).
- DOC-15 §1: `urls_discovered_total` gains outcome `dropped` for no-record
  discards ([R-001]/[R-002], OUT_OF_SCOPE with [CFG-038]=false) — R-240's
  closed-enum rule had no value for them.

### Consistency fixes

- R-211 attributed recrawl-due installation to extraction completion
  (ST-130→ST-140), contradicting [DOC-12 §4]/[T-2] ("computed at fetch
  completion"); [T-2] itself was not a wake source (with an empty
  ST-100/ST-150 frontier the loop could sleep past a recrawl due time
  installed by a completion), and first-time robots acquisitions were not
  covered by "revalidation completion". Wake sources now: fetch completion
  [T-2], extraction completion (can make a record due immediately), robots
  acquisition/revalidation completion ([R-104], [R-105]).
- AC-055 "no worker slot … held during the wait" contradicted the accepted
  design (waits ≤ [CFG-035] legitimately hold the task's worker — that is
  why ERR-018 exists as a threshold); the real invariants are: no Host unit
  held during any wait, and no worker held for an over-threshold wait.

### Versioning

- KB version 1.9.0 → 1.10.0; all touched documents bumped accordingly.

## 1.9.0 — 2026-08-23 (review pass v9: correctness, completeness, consistency, unambiguity)

### Correctness fixes

- R-062 redirect final-target upsert was undefined for pre-existing records,
  with two hazardous readings: overwriting a record in {ST-110, ST-120} (an
  independent fetch in flight) would corrupt its slot accounting [R-051] and
  `attempts`, while blanket-applying FR-051's "never re-activated" rule would
  discard a completed, gate-verified fetch. Now: terminal records are
  overwritten with the fetch outcome (all per-hop gates were re-checked
  [R-131]; success clears `last_error_class`) — explicitly not the forbidden
  automated re-activation [DOC-13 §4] nor a rediscovery [FR-051 gained the
  disambiguating cross-reference]; in-flight records keep their state and
  `attempts` (the chain records `last_seen_at` and its `pages` row only);
  other non-terminal records take the outcome state. AC-026 extended.
- Redirect-chain success accounting was unstated: T-2 described a single
  `pages` insert and R-062 said only "state per the fetch outcome" — leaving
  open whether the source, the target, or both get page rows and ST-130
  transitions. Now both rows commit in one [T-2] (source's with
  `final_url_identity` = target [FR-044]; target's with itself), and both
  records progress ST-130→ST-140 (identical payload + resolution base ⇒
  identical, upsert-idempotent artifacts [R-157]).
- R-232 ("yes (once)" classes) was ambiguous and unimplementable as written:
  "effective retry budget of 2 total attempts" reads both as a per-class
  occurrence rule and as an attempts-based cutoff (which would permanently
  fail a first-occurrence ERR-003 appearing at attempts=2), and no persisted
  state existed to count occurrences — fetch_events are retention-bounded
  [CFG-033]. Now: per class, at most one retry per attempt cycle, tracked in
  the new `urls.once_retried_classes` column, cleared exactly when `attempts`
  resets to 0; a repeat occurrence ⇒ PERMANENT. AC-024 extended.

### Completeness additions

- R-103 covered only records gated at the threshold expiry: discoveries and
  ST-140→ST-100 recrawl promotions arriving on a Host already past [CFG-040]
  of continuous deferral had no defined treatment. The sweep condition is now
  re-evaluated on every scheduler iteration; AC-027 extended.
- Robots-exchange slot lifecycle was dangling: §2.2 acquires a politeness
  advance plus a concurrency slot, but neither [T-1] nor [T-2] covers robots
  exchanges (no URL Record participates). The advance/acquire/release
  mapping is now stated explicitly (release when the exchange completes and
  its verdict/cache update commits).
- `urls.last_fetch_mono` had no writer (phantom column, same class as the
  v1.2.0 schema-gap fixes): now set to the attempt completion time in [T-2].
- New CFG-044 `robots_defer_backoff_start_s` (default 60): the robots-
  deferral backoff start was a hardcoded constant violating DOC-14's
  every-tunable-has-a-CFG-id rule (same class as the v1.1.0 CFG-035/036
  fixes); the ×2 doubling factor is now labeled fixed.
- CFG-031 boost prefixes: the matched string was never stated — now the
  case-sensitive URL-identity prefix [DOC-12 §2].
- [CFG-029] parameter-name extraction defined [DOC-06 §5]: split the query
  on `&`; name = text before the first `=`, or the whole token when no `=`.
- DOC-15: `state_transitions_total` gains the `from=creation` label for the
  two record-creating transitions (R-240's closed-enum rule had no value for
  them); counter lifetime across restarts defined (reset per Run;
  `run_summary` events and the `runs` table are the durable aggregates).
- R-221: `Cache-Control: no-store` now explicitly affects recrawl
  eligibility only in v1 — the payload is fetched, stored [FR-043], and
  extracted normally (the storage question was left implicit).

### Consistency fixes

- DOC-12 §3 pseudocode: "gates pass for c.host" contradicted gate (d) being
  per-URL [FR-011]; the wait condition now reads "gates [FR-011] a–d pass"
  with the per-Host (a–c) vs per-URL (d) split noted.

### Versioning

- KB version 1.8.0 → 1.9.0; all touched documents bumped accordingly.

## 1.8.0 — 2026-08-23 (review pass v8: correctness, completeness, consistency, unambiguity)

### Correctness fixes

- Crash recovery could exceed the Retry Budget and skipped retry backoff
  ([R-060] vs [DOC-13 §5]): resetting in-flight {ST-110, ST-120} records
  directly to ST-100 — a state that is immediately due — (a) re-dispatches a
  record whose final allowed attempt was in flight at crash time, so
  `attempts` would exceed [CFG-020] (violating the glossary Retry Budget
  invariant and FR-052), and (b) retries immediately with no per-URL backoff,
  contradicting §5's "equivalent to a RETRYABLE outcome". R-060 now
  reclassifies at startup per [DOC-13 §5]: budget exhausted ⇒ ST-180, else
  ST-150 with backoff per §3 (jitter seeded by hash(url_identity, attempt),
  as for any retry). The ST-110→ST-150 edge was added to the state machine
  (crash while ST-110 had no retryable exit; ST-120 used the existing edge);
  DOC-03's deployment text and AC-030 aligned. Crash-exhausted DEAD records
  carry `last_error_class` = NULL — the crash wrote no fetch_event and no
  class is fabricated (§5).
- Missing legal transition ST-100→ST-190/`ROBOTS_UNKNOWN_TIMEOUT` [R-103]:
  the sweep covers gated records in ST-100 or ST-150, but the state machine
  listed only the ST-150 edge and declares every unlisted transition a
  defect — a compliant R-103 sweep of queued records would itself be a
  "defect", and AC-027 exercises exactly that path. The ST-100→ST-190 edge
  label now includes the robots-unknown threshold; AC-027 extended to cover
  both gated states and to require the sweep to fire at the threshold expiry.
- NFR-004 generation bound ignored recrawl jitter: ceil([CFG-027] × 86400 /
  [CFG-025]) divides by the base interval, but jitter ([CFG-026], up to 0.9)
  only ever shrinks intervals — a URL jittered to the minimum retains
  1/(1−jitter)× more generations, so the "at most" disk bound was understated
  up to 10× at range extremes (same dimensional-analysis class as the v1.7.0
  fix). Divisor corrected to the minimum jittered interval
  [CFG-025] × (1 − [CFG-026]).
- T-2 released only one host slot for cross-host redirect chains: [R-131]
  (since v1.6.0/v1.7.0) holds one concurrency slot per in-flight hop on the
  target Host plus the source Host's [T-1] slot, but the completion
  transaction decremented "hosts.inflight−1" once — leaking a target-Host
  slot per cross-host completion until restart (same leak class as the v1.3.0
  R-051 fix). T-2 now decrements once per held slot and assigns host-counter
  attribution (final hop's Host), with the matching rule added to [R-112];
  AC-026 extended to verify both releases.
- `hosts.crawl_delay_s` was INT, truncating fractional `Crawl-delay` values
  (e.g. 0.5) and violating [R-102]'s "honored exactly as received" — with
  [CFG-007]=0 a truncated 0.5 s delay under-waits. Column is now REAL
  (seconds, exactly as received).

### Completeness additions

- `urls.last_error_class` column added [DOC-11 §1]: [DOC-13 §4] requires DEAD
  records to "retain last error class" and the operator reset to clear it
  (verified by AC-053), but no column existed and `fetch_events` (the only
  error-class bearer) are retention-bounded [CFG-033] — the value was
  unrecoverable after retention. The PERMANENT path of [DOC-13 §3] now names
  the column it writes.
- FR-006 recorded runtime seeds violating [FR-002] as ST-190 "with the
  applicable reason", but no reason code exists for invalid URLs and an
  unparseable URL has no URL Identity to store — [R-001]/[R-002] mandate
  discard-with-no-record. [FR-002] violations are now rejected with an error
  response and never recorded; [V-4] violations keep the
  ST-190/`OUT_OF_SCOPE` treatment (iff [CFG-038]=true). AC-058 aligned.
- [R-211] wake/sleep gaps (same class as the v1.6.0/v1.7.0 fixes):
  (a) the [R-103] threshold expiry (`robots_deferred_since_mono + [CFG-040])
  was not a sleep target — the sweep could fire a full deferral-backoff
  period late; (b) extraction completion (ST-130→ST-140) installs recrawl
  due times that may precede the current sleep target — with no ST-100/ST-150
  work pending, the loop could sleep past them; (c) robots revalidation
  completion ([R-104]) can gate or un-gate candidates but was not a wake
  source. All three added; R-103 now names the scheduling loop as the sweep
  actor.
- Robots fetches that terminate without a final response (redirect cap
  exhausted [R-130], hop SSRF block [R-400], [ERR-018] hop-wait abort) had no
  defined verdict: now a network-class failure ⇒ UNKNOWN/deferral, fail
  closed [DEC-007] [DOC-08 §2.2].
- R-144: a politeness wait > [CFG-035] during a 304 cache-miss refetch now
  aborts RETRYABLE/ERR-018 exactly like a redirect hop — the "modeled like
  [R-131]" phrase left the abort case implicit.
- New V-5 [DOC-14]: [CFG-018] must match the UA Token pattern [R-120] and
  [CFG-019] (when set) must be a valid email — both were described in the
  parameter table but never validated at startup.
- `<area href>` added as a discovery source [DOC-10 §2] — image-map links, a
  standard HTML link vector the candidate table omitted.
- Artifacts JSON truncation made deterministic [DOC-10 §3], [DOC-16 §3]:
  `headings` capped at 1000 entries (it was the one unbounded list, and is
  added to the `truncated` flag's cap list); when the serialized JSON still
  exceeds the 2 MiB row cap, fields are tail-truncated in a fixed order
  (headings → main_text → outlinks) — the old "truncate deterministic fields"
  named no order, so two conformant implementations could diverge and break
  [R-157]/AC-040.

### Consistency fixes

- PREFIX_LIST matching precision [DOC-06 §4], [CFG-039]: scheme/host compare
  case-insensitively (candidates are normalized lowercase; entries are used
  verbatim) and the path verbatim/case-sensitively; an entry with an empty
  path matches every path on its host while an entry path of `/` matches only
  the root — the surprising asymmetry is now stated instead of left to be
  inferred.
- DOC-12 §3 pseudocode: "pick c = highest-priority candidate" now says
  "gate-passing candidate" — the wait condition admits candidates by gates,
  and the pick must be from that same set (otherwise gates would be
  re-evaluated implicitly and [R-210]'s one-iteration bound is ambiguous).
- NFR-015: "within one scheduling round" → "one scheduling-loop iteration"
  (terminology drift vs [R-210]).
- DOC-06 §5 filter 2: "drop URLs …" → "exclude URLs …" — "drop" suggested
  no-record discard, contradicting the → ST-190/`TRAP_PARAM` outcome and
  [R-041] (same wording class as the v1.7.0 R-143 fix).
- DOC-09 §1: "no request headers beyond those specified" now exempts
  transport-mandated headers (`Host`/`:authority`, `Content-Length`,
  connection management) — as written, even HTTP itself was forbidden.
- `word_count` defined as the count of whitespace-separated tokens in
  `main_text` — AC-040's exact-JSON comparison was untestable without a
  tokenization rule.
- CFG-035's notes now mention its third role: the [ERR-018] hop-wait
  threshold [R-131].

### Versioning

- KB version 1.7.0 → 1.8.0; all touched documents bumped accordingly.

## 1.7.0 — 2026-08-23 (review pass v7: correctness, completeness, consistency, unambiguity)

### Correctness fixes

- NFR-004 dimensional error: `ceil([CFG-027]/[CFG-025])` divides days by
  seconds — with the defaults (90 d retention, 7 d recrawl) it yields 1
  generation instead of 13, understating the disk bound 13×. Corrected to
  `ceil([CFG-027] × 86400 / [CFG-025])` with the unit conversion stated
  inline.
- Recrawl promotion/wake gap (same defect class as the v1.6.0 R-211 fix):
  `due_at_mono` for recrawl is set at fetch completion [DOC-12 §4] while the
  record sits in ST-140, but no actor performed the ST-140→ST-100 transition
  when it expired, and R-211's earliest-of sleep list omitted recrawl due
  times — with no ST-100/ST-150 work pending, the loop could sleep past every
  recrawl forever. DOC-12 §1 now assigns both due-time promotions
  (ST-150→ST-100 on `next_attempt_mono`, ST-140→ST-100 on `due_at_mono`) to
  the scheduling loop before candidacy (resolving the tension with R-050's
  "only ST-100 visible"), and R-211's sleep list gains "next recrawl
  `due_at_mono` over ST-140".
- R-053/R-054 asymmetry: a send-time robots refresh to DISALLOW kept the
  [T-1] attempts increment while the UNKNOWN path rolled it back — yet
  neither sends a request, and R-053's own justification ("no request was
  sent, so no attempt occurred") applies to both. Both send-time aborts now
  roll back the increment and write no fetch_event; R-053, R-054, and
  AC-016 aligned.
- DOC-08 §2.3 mapped an "unparseable body" to UNKNOWN (conservative
  deferral), contradicting NFR-014: RFC 9309 parsing is error-tolerant —
  unrecognized or malformed lines are ignored — so a 2xx body always yields
  a rule set (possibly empty ⇒ ALLOW everything, exactly like 4xx), and
  "unparseable" never occurs. UNKNOWN is now reserved for 5xx, transport
  failures, and body-decode failures (e.g. Content-Encoding).
- Blocklist bypass via redirects: R-131 checked scope, robots, and SSRF per
  hop but not [CFG-037] — a site could 301 the crawler into blocklisted
  URLs, defeating the operator's "never crawl" policy. New error class
  ERR-019 `REDIRECT_BLOCKLISTED` (permanent; chain terminates at that hop,
  source → ST-180, target never fetched, hop recorded in `redirect_chain`);
  new DOC-09 §4 row; R-062's creation-point exemption narrowed to the trap
  filters ([DOC-06 §5] items 2–4) since scope/robots/SSRF/blocklist are all
  per-hop checks now; new AC-056(c).
- R-130: relative `Location` values (legal and common) had no resolution
  rule, and hop targets with a non-http(s) scheme or userinfo were
  unclassifiable. Each `Location` is now resolved against the current hop's
  URL per RFC 3986 §5; an unacceptable target terminates the chain as
  PERMANENT/ERR-011 (note extended). New AC-056(a)(b).
- Registrable Domain was undefined for IP-literal hosts, leaving CFG-006's
  per-domain key and SEED_DOMAINS scope undefined for IP-literal seeds. It
  is now the canonical literal string itself [DOC-00], and R-003
  canonicalizes IPv6 literals to RFC 5952 compressed lowercase form so
  `[2001:0DB8::1]` and `[2001:db8::1]` share one identity. New AC-057.

### Completeness additions

- Robots matching made implementable (R-100/R-101): group selection — a
  group matches when its `User-agent` value is a case-insensitive substring
  of the product name; most specific (longest) matching group wins; no
  matching group and no `*` group ⇒ empty rule set ⇒ allow all. Rule
  matching — byte-wise, case-sensitive, against the path plus `?query` when
  present (so `Disallow: /*?` works); exactly two special characters (`*`
  any sequence incl. empty, terminal `$` anchor); precedence by longest
  rule value (wildcards count as one); empty `Disallow` ⇒ allow all.
  AC-012 extended to cover these cases.
- FR-006 runtime-injection failure semantics: a runtime seed violating
  [FR-002] or [V-4] is now rejected with an error response (recorded ST-190
  where applicable and [CFG-038]=true) instead of the only defined behavior
  being V-4's startup abort — which would kill a live crawl. The Scope
  seed set is also defined as all `is_seed` URL Records, so runtime-injected
  seeds keep expanding scope after restart. New AC-058.
- R-062: the final-target upsert never modifies the target's `attempts` —
  the attempt is accounted on the source record [T-1].
- R-131: hop slot accounting — an in-flight hop holds one concurrency slot
  on the target Host and one global slot, acquired immediately before the
  hop request is sent and released at hop completion (symmetry with robots
  fetches; no slot is held during an [ERR-018] politeness wait).
- DOC-13 §4: the operator DEAD reset also recomputes priority per
  [DOC-12 §2] (previously unspecified, unlike every other ST-→ST-100 path).
- DOC-11 §5: retention sweep indexes added — (fetch_events.ts),
  (pages.fetch_ts), (pages.payload_sha256), (pages.final_url_identity,
  payload_sha256) — the §6 sweeps and blob/artifact reference checks had no
  index support.
- DOC-16 §5: with [CFG-034]=null the mutating operator actions were
  unreachable (no listener existed); they are now served over an
  implementation-defined local channel that accepts no network connections.
- README: the auxiliary ID families (G-, NG-, INV-, C1–C9, P-, T-, V-,
  EXT-*) are declared in the conventions section — they were used throughout
  but absent from the stated convention list.

### Consistency fixes

- FR-005(1): the enqueue-time [CFG-005] trigger condition was implied, not
  stated (unlike the precisely spelled-out [CFG-006] condition). Now
  explicit: count of non-EXCLUDED records ≥ [CFG-005] before insertion ⇒
  ST-190/`CAP_REACHED`; the total never exceeds [CFG-005].
- R-143: "Non-text types" → "Non-HTML types" (`text/plain` is a text type);
  the "set intersected with [CFG-028]" phrasing (a bool cannot be
  intersected) replaced by: effective allowed list = the fixed set when
  [CFG-028]=true, empty when false.
- CFG-038 renamed `log_exclusions` → `record_out_of_scope`: the parameter
  governs ST-190 audit rows, not logging (the `exclusions_total` metric is
  always emitted regardless).
- DOC-11 §6: "blobs left unreferenced by those deletions" was readable as
  only those orphaned by the sweep's own page deletions, contradicting
  AC-031 (crash orphans [T-3] must be swept). Now: all artifacts/blobs with
  no remaining `pages`-row reference after the pages step, explicitly
  including crash orphans.
- T-2: the `pages` insert applies to SUCCESS/UNCHANGED outcomes only;
  failure completions commit the same set minus it (the transaction was
  described as unconditional).
- FR-042: `discovered_from` for extracted links = the page's final URL
  identity (the extraction base [R-020]) — previously ambiguous between
  source and final identity after redirect chains.
- Glossary: Backoff distinguished from the per-URL retry delay ([R-230]
  both may apply); Effective Delay notes the [CFG-011] gating of the
  backoff term.
- DOC-07 §2: the ST-150→ST-180 ("attempts = CFG-020") edge annotated as
  defensive/unreachable — [DOC-13 §3] evaluates the budget at failure time,
  so ST-150 records always hold attempts < [CFG-020]; prevents confusion
  against AC-052's "only legal transitions" check.

### Versioning

- KB version 1.6.0 → 1.7.0; all touched documents bumped accordingly.

## 1.6.0 — 2026-08-23 (review pass v6: correctness, completeness, consistency, unambiguity)

### Correctness fixes

- DOC-11 `page_artifacts` was keyed by `payload_sha256` alone, but artifacts
  are not a pure function of payload bytes: `outlinks` hold identities
  resolved against the fetch's final URL [R-020], so byte-identical payloads
  fetched under different final URLs (mirrors) would collide on a single
  artifacts row with wrong outlinks for one of them — and R-157's "same
  input bytes ⇒ byte-identical artifact JSON" was false as stated. PK is now
  `(payload_sha256, final_url_identity)`; R-157 qualified ("same input bytes
  and same resolution base"); the §6 retention reference rule split per
  store (artifacts keyed on the pair, blobs on the hash); AC-042 extended
  with the mirror case.
- R-211 wake sources omitted enqueue events: discovery/ingestion [C1] and
  operator actions (seed injection, DEAD reset) run concurrently with fetch
  workers, so with an empty frontier the loop could sleep forever past a new
  candidate. The loop is now woken immediately by any event that creates or
  re-due-s a candidate.
- DOC-12 §3 pseudocode listed gates "[FR-011] a–d" with no evaluation point
  for gate (e) (registrable-domain cap), although FR-005(2)/FR-011(e) require
  a dispatch-time exclusion. The loop now evaluates (e) on the selected
  candidate and re-picks without waiting (exclusion, not deferral); noted
  that the re-pick terminates because ST-190 is terminal.
- Adversarial `Crawl-delay` + redirect hops: R-102 honors Crawl-delay
  unclamped and R-131 made each hop wait in-line for the target Host's
  window while holding a fetch worker and the source Host's concurrency
  slot — a hostile robots.txt (`Crawl-delay` ≈ years) could pin global
  workers/slots indefinitely, violating G-4. New error class ERR-018
  `HOP_RATE_LIMITED`: a hop whose target window delays the send by more than
  [CFG-035] aborts the chain RETRYABLE (source → ST-150), with the target
  window's opening as an unclamped floor on `next_attempt_mono`; the retry
  budget bounds pathological hosts to DEAD. New row in DOC-09 §4; DOC-13 §3
  floor comment generalized; new AC-055.
- DOC-06 §5 filter 3 off-by-one: the `>` comparison with existing records
  (the candidate cannot be counted — filters run before insertion [R-040])
  admitted [CFG-030]+1 URLs per path shape, off by one from the parameter's
  meaning, and the counting basis was unstated. Now: existing records ≥
  [CFG-030] ⇒ exclude, so at most [CFG-030] URLs share a shape; CFG-030
  given range >0.
- R-110: the politeness window is advanced at dispatch [T-1], but nothing
  required the request to be sent promptly afterwards, so on-wire
  start-to-start spacing could undercut EffectiveDelay by the
  dispatch-to-send latency. R-110 now requires the request to be sent
  immediately after [T-1] commits (the only permitted pre-send step is the
  R-054 re-check, which sends nothing when it fires).

### Completeness additions

- New R-104 (stale-while-revalidate): on robots cache TTL expiry with a
  cached entry, the verdict during the in-flight revalidation fetch was
  undefined. Previous rules remain authoritative while revalidating; a
  terminal 2xx/4xx response replaces them atomically; a failure defers the
  Host per §2.3. New AC-019.
- New R-112: which outcomes increment `hosts.consecutive_failures` was
  undefined (only "5xx increments" [DOC-09 §4] and "success resets" [R-231]
  were stated). Now: exactly the retryable page-fetch failures against the
  Host (ERR-001 excl. permanent NXDOMAIN, ERR-002, ERR-003, ERR-005, ERR-006,
  ERR-012, ERR-013); ERR-010 and PERMANENT outcomes never increment; robots
  exchanges never modify it (deferral streak instead). R-231 aligned
  ("successful page fetch").
- robots.txt exchange side effects fully specified [DOC-08 §2.2]: no
  fetch_events rows (visibility via robots_queries_total [DOC-15 §1]); no
  effect on consecutive_failures or pages_crawled.
- New R-406 (security): §5 said the operator API requires "no network
  exposure by default", yet nothing prevented exposing the mutating actions
  (seed injection, DEAD reset, drain) via a public [CFG-034] listener.
  Binding a non-loopback address now MUST disable the mutating actions
  (read-only /healthz and /metrics only) and MUST log a startup WARN. New
  AC-054.
- Run lifecycle defined [DOC-03 §Deployment], [DOC-11 §1]: one Run per
  process start (after config validation), closed at graceful shutdown,
  crashed Runs finalized by the next startup; the glossary's Crawl Session
  term (previously defined but used nowhere) is now the anchor for the
  span of Runs across restarts.
- DOC-11 §5 index set extended with (state, priority DESC, url_identity
  ASC) for dispatch selection [FR-010], [NFR-002] and (registrable_domain,
  state) for the cap gates [FR-005], [FR-011(e)] — the single-column indexes
  could not serve the selection order or the cap-count queries.
- Configuration gaps [DOC-14]: CFG-006 and CFG-030 lacked ranges (now >0
  each, per V-1); CFG-033 gains "0 = keep forever" (matching CFG-027/CFG-043
  zero conventions); CFG-039 entry format defined (absolute http(s) URLs;
  scheme+host+path participate, query/fragment ignored).
- ERR-009's recording location defined: parse failures live on the `pages`
  row (parse_ok=false, reason = ERR-009 + detail) and never appear as a
  FetchResult error_class — parsing is post-fetch [DOC-10 §4].
- R-400.3: "sorted ascending" pinned to a fixed total order (IPv4 before
  IPv6, numeric within family) so replay determinism [NFR-006] has an
  implementable sort key.

### Consistency fixes

- `hosts.scheme_host_port` renamed `host_key`, matching `urls.host_key` and
  the glossary Host triple (same column-name drift class as the `due_at_mono`
  fix in v1.5.0).
- FR-045: "nofollow MUST suppress link extraction" reworded to "suppress
  ingestion of anchor-derived candidates" — outlinks are still recorded
  (flagged) per DOC-10 §3, which the old phrasing contradicted.

### Versioning

- KB version 1.5.0 → 1.6.0; all touched documents bumped accordingly.

## 1.5.0 — 2026-08-23 (review pass v5: correctness, completeness, consistency)

### Correctness fixes

- FR-005 / FR-011: the per-Registrable-Domain cap [CFG-006] was enforced only
  at enqueue time — a TOCTOU race. Discoveries routinely enqueue before any
  fetch completes, so a domain could fetch far beyond [CFG-006] while the
  success counter was still zero (AC-006's "exactly two page successes" could
  be violated by concurrent dispatch). Caps are now enforced at two points:
  enqueue time (early exclusion) and dispatch time as a new authoritative
  gate [FR-011(e)], with `successes(D)` ({ST-130, ST-140}) and `inflight(D)`
  ({ST-110, ST-120}) defined precisely. Redirect final-target upserts [R-062]
  are exempt from [CFG-005] and count toward the target domain from
  completion (bounded overshoot documented).
- FR-010 vs DOC-12 §1 vs §3 vs DOC-03 C2: the Frontier ordering key
  `(due_at_mono ASC, priority DESC, …)` contradicted the dispatch rule
  "pick the highest-priority candidate" whenever two candidates with
  different due times and priorities were simultaneously due. Unified:
  `due_at_mono` determines candidacy only; selection among due candidates is
  `(priority DESC, url_identity ASC)`. Also fixes the `due_at_monotonic` vs
  `due_at_mono` column-name drift in DOC-03 C2.
- DOC-13 §3: `max(delay, Retry-After)` followed by `min(delay, CFG-035)`
  clamped `Retry-After` values larger than [CFG-035], contradicting
  "honor Retry-After" (the host-level rule [R-111] applies it unclamped).
  The clamp now applies to the computed backoff only; Retry-After is applied
  last, as a never-clamped floor.
- DOC-07 §2: the ST-110→ST-190 edge label included "UNKNOWN-timeout", yet
  R-103 states in-flight records are never affected by the deferral
  threshold — and a send-time robots refresh to UNKNOWN (Host deferred) had
  no legal handling at all: sending would violate "no page fetches while
  deferred" [DOC-08 §2.3], permanent exclusion was premature, and no
  ST-110→ST-100 transition existed. New R-054: DISALLOW ⇒ ST-110→ST-190;
  UNKNOWN ⇒ the dispatch is compensated (state → ST-100, attempts rolled
  back because no request was sent, slot released) and the record is
  reconsidered after deferral expiry [R-103]. R-051's release-target list and
  R-053 updated; the politeness advance is never rolled back.
- DOC-13 §4 / DOC-16 §5 vs DOC-07 §2: the operator reset of a DEAD URL to
  ST-100 was required but absent from the state machine, which declares every
  other transition a defect. The ST-180→ST-100 transition is now explicit
  (audited; attempts := 0; last error class cleared).
- FR-003: "create or refresh a URL Record and set state ST-100" forced
  already-terminal records back to ST-100 on rediscovery, contradicting
  FR-051/INV-5. Creation is now scoped to new identities.
- DOC-11 §6: DEAD/EXCLUDED deletion keyed on `updated_at` while FR-051/INV-5
  update `last_seen_at` on rediscovery — the two columns could diverge and
  the intended semantics were ambiguous. Deletion now keys on `last_seen_at`
  when set, else `updated_at`, and the deleted-then-recreated re-evaluation
  loop is documented as bounded and distinct from forbidden automated
  re-activation [DOC-13 §4].

### Completeness additions

- New CFG-043 `url_record_retention_days` (default 180): parameterizes the
  previously hardcoded 180-day DEAD/EXCLUDED retention [DOC-11 §6], per
  DOC-14's every-tunable-has-a-CFG-id rule.
- Redirect hops whose target Host is robots-deferred (verdict UNKNOWN) had no
  outcome: R-131 now aborts the chain as RETRYABLE/ERR-010 (source → ST-150,
  next attempt re-runs the chain), so no concurrency slot is held for a
  [CFG-040] deferral; ERR-010's note updated accordingly. New AC-017.
- Redirect responses for the robots.txt request itself were undefined
  ("same machinery as pages" would recurse robots-for-robots): followed per
  [DOC-09 §3] hop rules with SSRF/politeness/caps; scope and robots gates do
  not apply recursively; verdict from the final response [DOC-08 §2.2].
- R-144: the 304-after-retention refetch is defined mechanically — modeled
  like a redirect hop (politeness/caps respected), completing the same fetch
  attempt (no extra `attempts` increment).
- FR-051: rediscovery of records in non-success states now specified —
  `last_seen_at` only, state unchanged; DEAD/EXCLUDED re-activation stays
  operator-only [DOC-13 §4].
- DOC-06 §5 filter 3: "shape count" made precise — shape = normalized path
  with each maximal digit run replaced by one `N` (query excluded); count =
  URL Records on the Host sharing the shape (any state, per [R-042]).
- DOC-12 §2: multiple matching manual-boost prefixes — the largest single
  boost applies, never summed.
- `hosts.pages_crawled` defined (lifetime successful page fetches,
  SUCCESS|UNCHANGED; priority input) — referenced by the priority formula but
  never defined before.
- New AC-016 (send-time robots re-check), AC-018 (priority-first selection),
  AC-053 (operator DEAD reset — previously untested operator-API behavior);
  AC-006 extended to the dispatch-time cap gate; AC-024 extended to the
  unclamped-Retry-After case.

### Consistency fixes

- DOC-10 §3: `outlinks` includes all extracted anchor candidates — including
  `nofollow` ones, flagged — regardless of ingestion [R-155]; the `nofollow`
  flag in the tuple is now meaningful, and page-level `nofollow` pages
  [FR-045] store a fully flagged list while ingesting none.
- R-102 reworded: Crawl-delay honored exactly as received (the "> 60 s"
  phrasing implied smaller values might not be).
- R-402: "the host is flagged suspicious" → the referring URL's Host (the
  host that served the malicious redirect).
- Glossary "Page": the identity formula `(final URL identity, SHA-256)` —
  clashing with the actual `pages` primary key `(url_identity, run_id)` —
  replaced by a definition aligned to the storage model.
- DOC-07 §2 edge labels aligned with the rules that trigger them:
  creation→ST-190 gains enqueue-time `CAP_REACHED` [FR-005]; ST-100→ST-190
  gains the dispatch-time cap gate [FR-011(e)]; ST-140→ST-100 gains
  rediscovery refresh [FR-051].

### Versioning

- KB version 1.4.0 → 1.5.0; all touched documents bumped accordingly.

## 1.4.0 — 2026-08-23 (review pass v4: correctness, completeness, consistency)

### Correctness fixes

- DOC-00 glossary: the Processing-stages table cited the wrong documents for
  three terms — Scheduling → [DOC-13] (errors), Fetching → [DOC-10] (parsing),
  Parsing → [DOC-11] (storage). Corrected to [DOC-12], [DOC-09], [DOC-10].
- DEC-011 cited [DOC-15] (observability) for the configuration document;
  corrected to [DOC-14]. (Same off-by-one defect class as the glossary fixes.)
- R-030: still used the ad-hoc outcome label `REDIRECT_OUT_OF_SCOPE` — not
  a FetchResult enum member (same defect class the v1.3.0 pass fixed for
  FR-023/AC-020). Now outcome PERMANENT, error_class ERR-015.
- DOC-06 §2 step 1 (normalization): "percent-decode then re-encode using the
  unreserved set" would re-encode literal reserved delimiters (`/`, `=`, `&`)
  and corrupt every URL if implemented as written. Rewritten to RFC 3986
  §6.2.2 semantics: uppercase `%XX` hex; decode only unreserved octets; keep
  encoded reserved octets (e.g. `%2F`) encoded and literal delimiters as-is.
  Unparseable URLs are discarded at discovery / abort as seeds [FR-002].
- DOC-11 §6 retention: the stated deletion order (artifacts → pages → blobs)
  contradicted the rule that artifacts/blobs may be deleted only when no
  pages row references them. Correct order: pages rows → artifacts/blobs left
  unreferenced by those deletions → url records, each step committing before
  the next.
- FR-051 vs R-201: rediscovery refresh said "priority unchanged" while R-201
  requires recomputation on every ST-140→ST-100 transition. FR-051 now
  specifies attempts := 0, due_at_mono := now, priority recomputed.
- R-231 said `attempts` resets "on terminal success (ST-140)", R-052 said on
  the ST-140→ST-100 transition. Unified: the reset happens when the record
  leaves ST-140 for ST-100 (recrawl or rediscovery refresh).
- DOC-12 §4: recrawl jitter was seeded by hash(url_identity, run_id) — run_id
  changes across runs/restarts, breaking replay determinism [NFR-006],
  [AC-033]. Seed is now hash(url_identity, config_hash). Per-URL retry jitter
  (DOC-13 §3) is now explicitly seeded by hash(url_identity, attempt).
- R-103 said "every non-terminal URL Record" but enumerated only ST-100/ST-150
  (ST-130 is also non-terminal yet already fetched). Reworded to "gated states
  (ST-100 or ST-150)" with in-flight/ST-130 behavior stated.
- FR-010 cited [DOC-12 §2] for the ordering key; the key (heap + tie-breaks)
  is defined in [DOC-12 §1].
- FR-030 "first fetch to a Host in the current Run" implied per-run robots
  refetching; reworded to the persisted `robots_state = INITIAL` condition.

### Completeness additions

- Redirect hops blocked by the target Host's robots gate were required by
  FR-021/R-131 but had no outcome classification. New error class ERR-017
  `REDIRECT_ROBOTS_DISALLOWED` (permanent; source → ST-180, target never
  fetched, hop recorded in redirect_chain), mirroring the SSRF [R-402] and
  out-of-scope [ERR-015] treatments; new AC-015.
- 3xx responses with a missing/unparsable `Location` were unclassifiable;
  now PERMANENT/ERR-011 [DOC-09 §4]; new AC-028.
- CFG-028=false semantics were undefined for allowed non-HTML types (no
  stored payload ⇒ no pages row ⇒ no terminal state). ERR-008 now keys on the
  effective allowed list ([R-143] list ∩ [CFG-028]); FR-041/R-143 aligned;
  missing Content-Type defaults to `application/octet-stream`; new AC-029.
- Schema gaps closed in DOC-11 §1: `urls.host_key` and
  `urls.registrable_domain` (FR-005's per-domain cap, R-103 host queries, and
  trap path-shape rebuild had no indexed columns), `urls.consecutive_unchanged`
  (DOC-12 §4's 304-doubling had no persisted state), and
  `hosts.robots_deferred_since_mono` (R-103's "continuously deferred ≥ CFG-040"
  had no anchor, especially across restarts). New R-042 defines the
  deterministic startup rebuild of path-shape counters from `host_key`.
- R-211's sleep condition omitted ST-150 backoff expiries and robots-deferral
  expiries — the scheduler could sleep past both. Wake sources enumerated.
- New ST-100 records are now explicitly due at enqueue time (DOC-12 §1).
- R-111: Retry-After parsing defined (delta-seconds or HTTP-date per RFC
  9110; unparseable values ignored).
- DOC-08 §2.3: robots.txt bodies processed only up to the first 500 KiB
  (RFC 9309 recommended cap).
- DOC-09 §1: TLS 1.2 minimum with mandatory fail-closed verification;
  HTTP/2 server push MUST be disabled when negotiated; no request headers
  beyond those specified (fingerprint surface).
- R-400.3: deterministic address selection (sorted ascending) when several
  validated IPs exist — closes a replay-determinism hole.
- R-145 (DOC-09 §6): timings/payload fields of a FetchResult are defined for
  redirect chains (total spans the chain incl. politeness waits; per-phase
  timers describe the final hop).
- DOC-13 §4: operator reset of a DEAD URL now specifies attempts := 0 and
  clearing the last error class.
- DOC-10 §3: new `meta_refresh` artifact (the §2 table promised
  "discovery + metadata" but no artifact field existed); images row no longer
  implies a nonexistent discovery-type column.
- New AC-006 covers [CFG-006] per-Registrable-Domain capping and the
  ST-190-audit-records-don't-consume-[CFG-005] rule [FR-005].

### Consistency fixes

- DOC-16 §5 operator API and DOC-07 §2: the two robots-exclusion transitions
  (ST-100→ST-190 vs ST-110→ST-190) are now disambiguated — the gate is
  evaluated at dispatch selection (ST-100); the ST-110 path covers verdict
  changes between [T-1] and request send; slots release exactly once either
  way [R-051].
- DOC-03 C5: FetchResult field list aligned to the canonical contract
  [DOC-09 §6] (was an ad-hoc shorthand: status/payload_ref/error).
- NFR-004: disk bound restated correctly for recrawl (per-generation
  retention), not the single-generation formula.
- DOC-15 §1: `robots_queries_total` label `deferred` → `unknown` (matches the
  C4 verdict enum and R-240's closed-enum rule); `content_type_class` enum
  defined; new `suspicious_hosts` gauge (R-402 called for an
  operator-visible signal that no metric exposed).
- R-100: unverifiable citation "RFC 9309 §5.2" reduced to RFC 9309.
- PREFIX_LIST scope match defined precisely (segment-boundary path prefix,
  query ignored) [DOC-06 §4].
- R-031 no longer implies a nonexistent scope-verdict cache column; the
  verdict is state-reflected and evaluated once per identity at ingestion.

### Versioning

- KB version 1.3.0 → 1.4.0; all touched documents bumped accordingly.

## 1.3.0 — 2026-08-23 (review pass v3: consistency, completeness, correctness)

### Correctness fixes

- R-051: host/global concurrency slots are now released on the first
  transition out of {ST-110, ST-120}. Previously they were released only on
  transitions out of ST-120, but ST-110→ST-190 (robots exclusion at gate
  time [FR-031]) is a legal transition — each occurrence leaked one slot and
  could permanently starve a Host's concurrency caps until restart.
- R-103: robots-unknown exclusion now applies to every non-terminal record on
  the deferred Host (ST-100 or ST-150), and the transition ST-150→ST-190 was
  added to the state machine. Previously ST-150 records were never covered:
  with no legal transition to exclude them, they waited in ST-150 forever on
  a permanently deferred Host.
- FR-023 / AC-020: outcome labels aligned to the FetchResult enum [DOC-09 §6];
  oversized payloads and redirect-cap exhaustion are recorded as
  outcome=PERMANENT with error_class ERR-007 / ERR-011 (the ad-hoc labels
  `PAYLOAD_TOO_LARGE` / "REDIRECT cap error" were not enum members).
- DOC-13 §2: `attempts` is now described as the count of started attempts,
  incremented in the dispatch transaction [T-1] — "completed" contradicted
  R-053/FR-012 crash counting.
- DOC-13 §3: jitter term `U(−j, +j)` had an undefined `j`; corrected to
  `U(−1, +1) × CFG-024`.
- DOC-09 §2: DNS-resolution timeouts were not mapped to any error class;
  now ERR-001 (retryable — NXDOMAIN remains permanent).
- DOC-16 §3: the 64 KiB header-size cap had no outcome classification; new
  error class ERR-016 `HEADER_TOO_LARGE` (permanent).
- R-402: "ST-180/`SSRF_BLOCKED`" cited an undefined reason code (reason codes
  exist only for ST-190); now ST-180 with error_class ERR-004.
- Section-reference corrections (all verified against actual section
  numbering): DEC-007 → [DOC-08 §2]; DOC-03 C3 → [DOC-08 §4]; FR-013 →
  [DOC-12 §2]; FR-025 → [DOC-11 §1]; FR-032 → [DOC-08 §4]; R-220 →
  [DOC-08 §3]. DOC-07's sections are now numbered and the stale [DOC-07 §5]
  references in DOC-03 point to §4 (R-060/R-062).
- FR-013 no longer lists "change frequency hints" as a priority input; the
  [DOC-12 §2] formula's actual inputs are depth, seed status, host failure
  history, prior host success, and manual boost.

### Completeness additions

- DOC-11 `hosts` schema: added `robots_rules` (persisted parsed robots rules —
  DOC-08 §2.4 required caching "verdict function inputs" but nothing stored
  them across restarts) and the `INITIAL` robots_state (pre-first-fetch).
- DOC-08 §2.2: the robots.txt fetch is now explicitly specified to advance
  `next_allowed_fetch_at` and hold one concurrency slot (previously only
  "obeys the host politeness window" — consumption was undefined), and
  "exempt from page caps" is qualified to page-success caps and Content Store
  storage only; transport safety caps [DOC-16 §3] still apply per security
  precedence [R-000].
- R-400's "configured deny-list" now has a real parameter: CFG-041
  `egress_deny_ips`. New CFG-042 `egress_allow_private_ranges` (default false,
  startup WARN, production-forbidden via new R-405) gives the acceptance-test
  fixture server a documented escape hatch from fail-closed SSRF blocking —
  previously every fixture-server-based AC (AC-010 et al.) was unsatisfiable
  because R-400 blocks loopback; DOC-17's preamble now states fixture configs
  set it, with AC-025 running with it false.
- FR-002 extended to reject userinfo-bearing seeds [R-002], matching AC-002
  (which tested a rule no FR specified).
- ST-150→ST-100 now specifies `due_at_mono := next_attempt_mono` (the mapping
  between the two scheduler columns was previously undefined).
- FR-005: the CFG-005 total now counts only non-EXCLUDED records — ST-190
  audit records (e.g., OUT_OF_SCOPE under CFG-038=true) no longer consume the
  crawl budget.
- DOC-12 §4: 304-based recrawl-interval doubling now specifies
  consecutive-304 semantics with reset on the next full 200 (was ambiguous
  between one and repeated doublings, with no reset rule).
- DOC-10 §3: `truncated` artifact flag added (DOC-16 §3 required flagging
  truncation but no such field existed in the artifact schema).
- CFG-016 given a lower bound (1) — its range was one-sided.

### Consistency fixes

- DOC-16 §5: `[health_listen_addr]` → [CFG-034] (DOC-14 requires parameters
  be referenced by CFG id only).
- DOC-11 §2: "two-level fanout" → sharded on the first two hex chars (the
  actual layout `blobs/ab/abcdef…` has a single fanout level).
- R-401: redundant "(plus explicit scheme defaults)" removed; ports are
  restricted to the scheme defaults (80/443).
- ERR-008 note aligned with ST-180 semantics ("not fetched again this run"
  implied a per-run scope that does not exist; DEAD is permanent until
  operator reset [DOC-13 §4]).
- DOC-07's final section retitled "Recovery and redirect completion" to
  match its content (R-061/R-062 are not crash-recovery rules).

### Versioning

- KB version 1.2.0 → 1.3.0; all touched documents bumped accordingly.
## 1.2.0 — 2026-08-23 (review pass v2: correctness, completeness, consistency)

### Correctness fixes

- FR-012, T-1, R-053: `urls.attempts` is now incremented inside the dispatch
  transaction. Previously no rule incremented it, yet DOC-13 §5 crash
  classification and the ST-150→ST-180 budget check both depended on "attempt
  already counted at dispatch".
- DOC-11 §6 retention: blobs and page_artifacts rows are now deleted only when
  NO remaining `pages` row references their payload_sha256. The old age-only
  rule would have dangled references whenever dedup shared a hash across URLs.
  Deletion basis for DEAD/EXCLUDED records specified (`updated_at`); fetch_events
  retention now references [CFG-033] instead of a hardcoded 7 days.
- INV-1 vs redirects: INV-1 now exempts redirect-hop targets; new R-062 defines
  URL Record creation for a chain's final target (depth = source depth per
  DEC-009). Previously DEC-004 required such records but nothing created them,
  and INV-1 contradicted hop fetching outright.
- Error taxonomy: added ERR-014 HTTP_4XX_PERMANENT and ERR-015
  REDIRECT_OUT_OF_SCOPE; DOC-09 §4's ad-hoc ST-180 labels (`HTTP_4xx_AUTH`,
  `GONE`, `HTTP_4xx_OTHER`) and the unmapped `REDIRECT_OUT_OF_SCOPE` outcome now
  resolve to real error classes.
- State machine: ST-120→ST-130 now explicitly covers 304/UNCHANGED (it said
  "2xx" only); new R-144 defines the 304-after-retention cache-miss refetch.
- DOC-08 §4 / FR-012: harmonized the dispatch advance to
  `max(next_allowed_fetch_at, now) + EffectiveDelay` (FR-012 previously said
  "advance by", which drifts when now < next_allowed_fetch_at).

### Completeness additions

- R-103 + CFG-040: defined when ST-190/`ROBOTS_UNKNOWN_TIMEOUT` is actually
  applied (continuous robots deferral ≥ CFG-040) — the reason code existed but
  nothing triggered it; robots deferral backoff cap parameterized (was
  hardcoded 24 h).
- Schema gaps filled: `urls.is_seed` (priority formula input),
  `urls.last_seen_at` (FR-051/INV-5), `hosts.suspicious` (R-402) — all
  referenced elsewhere but missing from DOC-11 §1.
- R-131 extended: every redirect hop must respect the target host's politeness
  window and concurrency caps (previously unspecified).
- R-232: "retryable (once)" classes (ERR-003, ERR-013) given a defined
  effective budget of 2 total attempts.
- Priority term "+50 if same host has fresh successful history" replaced with
  the testable `host.pages_crawled > 0`.
- V-4 + AC-005: PREFIX_LIST mode aborts startup if any seed matches no prefix
  (previously such a config crawled nothing silently).
- New acceptance criteria AC-026 (cross-host redirect politeness + final-target
  record) and AC-027 (ROBOTS_UNKNOWN_TIMEOUT); AC-043 extended to the shared-
  blob retention case.

### Consistency fixes

- Rule ID blocks made collision-free and documented: DOC-11 storage rules
  renumbered R-300..R-302 → R-500..R-502 (all references updated); DOC-16 note
  corrected to "owns R-3xx and R-4xx"; README example updated.
- CFG-003b renamed CFG-039 (ID convention is CFG-nnn); reference in DOC-06 §4
  updated.
- DOC-03 C7 table list aligned with the actual DOC-11 schema (dropped phantom
  `kv_config_state`; added `pages`, `page_artifacts`).
- Removed remaining self-dialogue prose (same defect class as DEC-009 in
  v1.1.0): DOC-06 normalization steps 8–9, DOC-09 §2 total-transfer cell.
- R-041 qualified to except OUT_OF_SCOPE drops under [CFG-038]=false (was
  inconsistent with FR-004); garbled recovery parenthetical in DOC-03 fixed;
  NFR-015 editorial aside rewritten normatively; fetch_events "bounded ring
  buffer" wording aligned with its time-based retention.

### Versioning

- KB version 1.1.0 → 1.2.0; all touched documents bumped accordingly.

## 1.1.0 — 2026-08-23 (review pass: consistency, completeness, correctness)

No behavioral semantics changed except where noted; this revision resolves
defects found in a full cross-reference audit of v1.0.0.

### Correctness fixes

- FR-050, R-052: fixed wrong section references ([DOC-12 §6] → §4 and §2
  respectively).
- DOC-08 §4: per-host backoff formula produced a nonzero baseline (CFG-022)
  with zero consecutive failures and used an exponent inconsistent with the
  per-URL retry formula; corrected to `0` when `consecutive_failures = 0`,
  else `CFG-022 × CFG-023^(failures − 1)`.
- DOC-07 state machine: added missing legal transitions `(creation) → ST-190`
  (filter failures [FR-004]) and `ST-100 → ST-190` (robots DISALLOW at gate
  time [FR-031]); previously required by other documents while the machine
  claimed "no other transitions exist".
- R-060: crash recovery now explicitly rebuilds `hosts.inflight` from URL
  record states after the ST-110/ST-120 reset (required for INV-3/NFR-011;
  previously the persisted value could be stale after kill -9).
- DEC-009: removed leftover editorial self-dialogue ("? — NO:") from the
  binding decision text.
- R-231: rewrote garbled sentence about what resets host vs URL counters.

### Completeness additions

- CFG-035 `max_backoff_delay_ms`: parameterizes the hardcoded backoff caps
  (600000 ms in DOC-08, "1 hour" in DOC-13) into one tunable.
- CFG-036 `dns_timeout_ms`: the DNS timeout was a non-conformance constant
  ("10 s fixed"), violating DOC-14's "every parameter referenced by CFG id"
  rule; also now covered by FR-022.
- CFG-037 `url_blocklist`: the `BLOCKLIST` exclusion reason existed in DOC-07
  but no mechanism defined it; added as trap-filter step 1 in DOC-06 §5.
- CFG-038 `log_exclusions`: referenced by FR-004 but never defined; added
  (default true).
- DOC-11: `fetch_events.redirect_chain` column added so the redirect chain is
  actually persisted [R-133]; documented same-run refetch UPSERT semantics for
  the `pages` primary key.
- Seed depth defined as 0 (was implied but never stated).

### Consistency fixes

- DOC-16 §2: renumbered colliding rule IDs R-300b..R-303b → R-400..R-403
  (they clashed with DOC-11's R-300..R-302); README now states that R-nnn IDs
  are globally unique per ID block.
- CFG-006 renamed `max_pages_per_host` → `max_pages_per_registrable_domain`
  to match its actual scope ([FR-005], glossary Host vs Registrable Domain).
- DOC-12 §2 priority formula: sloppy `[CFG: manual per-prefix boosts]`
  replaced with a proper [CFG-031] reference.
- DOC-12 §4: removed confusing stray line ("override = Retry-After never
  applies here") and made CFG-025=0 ⇒ never-recrawl explicit in the formula.
- R-002: clarified userinfo URL handling (discarded at discovery with no
  record, like R-001).

### Versioning

- KB version 1.0.0 → 1.1.0; all touched documents bumped accordingly.

## 1.0.0 — 2026-08-23

Initial approved draft.
