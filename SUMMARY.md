# Web Crawler Specification Review Summary

## Summary
- **Repository state**: Clean working tree, all 207 guard tests pass
- **Version**: All 20 documents (DOC-00 through DOC-18 + README) at version 1.57.0
- **Status**: APPROVED-DRAFT, complete and consistent

## Key Verifications
1. **AC numbering**: 224 defined criteria (222 live + the AC-078 and AC-165 tombstone lines; 001–233 minus the nine retired-and-absent numbers 37–39 and 44–49) — no silent gaps
2. **R numbering**: R-004–R-009 and R-404 deliberately never issued; R-405/R-406 properly enumerated
3. **CFG parameters**: CFG-007 always in milliseconds (5000 ms); seconds-valued configs converted ×1000 at each use site; [CFG-024] jitters per-URL retry backoff only, never host-level dynamic backoff [AC-228]
4. **State machine**: ST-150→ST-180 fires at `attempts ≥ CFG-020`; `next_attempt_mono` and `due_at_mono` properly cleared on ST-180/ST-190 landings; the ST-150 invariant is scoped within a Run (a between-Run CFG-020 lowering is handled at promotion); per-Host unit release enumerates only actual exits from {ST-110, ST-120} [AC-036]; the [DOC-12 §3] normative dispatch loop names the due-time promotions, the [R-103] sweep and the [R-212] global-unit check [AC-229]
5. **Error taxonomy**: All 19 error classes (ERR-001→ERR-019) have documented landing semantics, with `last_error_class` set and `next_attempt_mono=NULL` on every classed ST-180 landing (crash-exhausted landings carry NULL); ERR-018 carries the robots-exchange redirect-hop carve-out (UNKNOWN/deferral, no FetchResult/URL landing); the ERR-010/ERR-018 hop rows record the refused hop in `redirect_chain` and create no URL Record for the unfetched target
6. **Robots exemption**: `/robots.txt` exact-path exemption [FR-011(d)] scoped to the initial fetch only across all restatements — including [DOC-08 §2.3]'s deferral no-page-fetch bullet [AC-226] and [DOC-02] `DEC-007` — a recrawl re-check is gated, redirect hop targets are gated, and the exempt fetch has no applicable [R-054] verdict; [DOC-08 §2.3]'s decode-failure pointer names the UNKNOWN/deferral bullet, not the `4xx` allow-all bullet [AC-227]; the [R-103] robots-unknown sweep is continuous over newly gated records [AC-232]
7. **Retry-After**: Scoped to 429/503 responses only per [R-111], not every 5xx
8. **PREFIX_LIST port semantics**: Entries compare hosts as glossary Hosts by effective port (default port explicit `:443` = port-stripped candidate)
9. **EffectiveDelay**: NULL `crawl_delay_s` contributes 0; CFG-007 floor governs
10. **Conflict resolution precedence**: DOC-16 security > DOC-08 politeness > FR/NFR/R > prose
11. **IDN normalization**: UTS-46 **transitional** processing (ß→`ss`) followed by IDNA2008 label validation ([R-003]); IPv6 embedded-IPv4 tails expand to pure hex (KB canonicalization choice; RFC 5952 §5 actually recommends mixed notation)
12. **Config hash**: V-3 pins ECMAScript `Number::toString` and `JSON.stringify` string escaping
13. **Security registry citation**: [R-400] cites RFC 6890 as updated by RFC 8190 (not RFC 9204, which is QPACK)
14. **Scheduler visibility**: [R-050] and [DOC-03] C2 scope dispatch candidacy to ST-100 (non-NULL `due_at_mono ≤ now`); ST-140/ST-150 reads belong to due-time promotions only
15. **Redirect final-target upsert**: [R-062] carries the same source-side dual guard as its ST-150 landing condition, pins new-target `attempts`=0 and `priority`=500 defaults, sets `last_error_class` on created as well as pre-existing ST-150 targets [AC-230], and creates no target record when the chain aborts pre-send
16. **304 Content-Length**: [R-141] exempts `304`s from the received-body mismatch comparison (the header describes the selected representation; RFC 9110 §8.6)
17. **Credential hygiene**: a userinfo target's resolved-URL fallback in `redirect_chain` is recorded with userinfo stripped per [R-320]
18. **URL normalization boundaries**: retained non-default ports render in canonical decimal; an empty query is removed (steps 4 and 8)
19. **Allowed schemes**: [R-001] accepts only schemes in the configured [CFG-003] allowed_schemes subset (default admits both http and https)
20. **Robots-exchange SSRF**: a robots-exchange hop block defers the Host and flags the referring Host suspicious ([R-402]) with no URL landing
21. **Rediscovery refresh**: the [CFG-021] row states the general ST-140 re-admission rule (including no-store); the [DOC-11 §1] `pages` PK comment covers every same-run upsert path
22. **Per-domain cap row**: [CFG-006] scopes the [R-062] upsert exemption to the creation-point enqueue/dispatch checks and states the record counts toward successes(D) on successful chain completion
23. **Metrics monotonicity**: [R-240] scopes counter monotonicity within a Run (process-level counters reset on restart, [DOC-15 §4]); `robots_queries_total` counts one increment per committed robots acquisition verdict, not per coalesced gate query [AC-233]
24. **Field writers**: [DOC-11 §1] `raw_first_seen` and [FR-042] define the pre-normalization absolute input (seed string as supplied / resolved link reference), creation-time only
25. **AC fixture integrity**: [AC-126]'s remaining record after the ST-150 retry completes is ST-100 (excluded directly at dispatch selection); [AC-036]'s unit-release list matches [R-051]/[DOC-07 §2]
26. **Caps and observations**: [DOC-16 §3]'s "URLs per page" row separates uncapped extraction from the 1000-entry `outlinks` artifact and 1000-candidate ingestion caps [AC-231]

## Verified Consistency
All 207 tests pass and are pinned to specific normative statements across the spec. The mechanical guard test suite validates:
- Cross-references between DOC/FR/NFR/R/DEC/ERR/ST/CFG/AC IDs
- Numerical precision (ms vs s conversions, ceil vs floor)
- State machine transitions vs. rules in other docs
- Error class taxonomy completeness
- Configuration parameter consistency

## Review Status
✅ All 19 spec documents reviewed
✅ All 65 test files reviewed
✅ Full test suite (207 tests) passes
✅ All critical invariants verified
✅ v1.57.0 review fixes (AC-226–AC-233) applied and pinned
✅ Latest editorial review pass: fixed garbled "MUST NOT is not a guarantee" phrasing in DOC-08/DOC-09/changelog; clarified DOC-11 `host_key` port-form wording; clarified DOC-09 304-row `consecutive_failures` reset as ordinary-success-unchanged only (double-304 remains PERMANENT/ERR-014 with counter unchanged per [R-112])

## Conclusion
The crawler specification repository is in a fully consistent state. All 207 tests pass, indicating the spec is internally consistent with the mechanical guard test suite. All normative statements in the spec are validated by the test suite, and the iterative review process (v1.45.0 → v1.57.0) has addressed all documented consistency issues. The latest pass applied small editorial clarifications (no normative behavior change) and the repository remains ready for use.
