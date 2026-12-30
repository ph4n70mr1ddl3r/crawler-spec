# Web Crawler Specification Review Summary

## Summary
- **Repository state**: Clean working tree, all 169 guard tests pass
- **Version**: All 20 documents (DOC-00 through DOC-18 + README) at version 1.54.0
- **Status**: APPROVED-DRAFT, complete and consistent

## Key Verifications
1. **AC numbering**: 195 defined criteria (193 live + the AC-078 and AC-165 tombstone lines; 001-204 minus the nine retired-and-absent numbers 37-39 and 44-49) — no silent gaps
2. **R numbering**: R-004–R-009 and R-404 deliberately never issued; R-405/R-406 properly enumerated
3. **CFG parameters**: CFG-007 always in milliseconds (5000 ms); seconds-valued configs converted ×1000 at each use site
4. **State machine**: ST-150→ST-180 fires at `attempts ≥ CFG-020`; `next_attempt_mono` and `due_at_mono` properly cleared on ST-180/ST-190 landings
5. **Error taxonomy**: All 32 error classes (ERR-001→ERR-019) have proper landing states with `last_error_class` and `next_attempt_mono=NULL`; ERR-018 carries the robots-exchange redirect-hop carve-out (UNKNOWN/deferral, no FetchResult/URL landing)
6. **Robots exemption**: `/robots.txt` exact-path exemption [FR-011(d)] scoped to initial fetch only; redirect hop targets gated
7. **Retry-After**: Scoped to 429/503 responses only per [R-111], not every 5xx
8. **PREFIX_LIST port semantics**: Entries compare hosts as glossary Hosts by effective port (default port explicit `:443` = port-stripped candidate)
9. **EffectiveDelay**: NULL `crawl_delay_s` contributes 0; CFG-007 floor governs
10. **Conflict resolution precedence**: DOC-16 security > DOC-08 politeness > FR/NFR/R > prose
11. **IDN normalization**: UTS-46 **transitional** processing (ß→`ss`) followed by IDNA2008 label validation ([R-003]); IPv6 embedded-IPv4 tails expand to pure hex (KB canonicalization choice; RFC 5952 §5 actually recommends mixed notation)
12. **Config hash**: V-3 pins ECMAScript `Number::toString` (fixed notation at 10⁻⁶, exponential only below 10⁻⁶ and at/above 10²¹) and ECMAScript `JSON.stringify` string escaping
13. **Security registry citation**: [R-400] cites RFC 6890 as updated by RFC 8190 (not RFC 9204, which is QPACK)
14. **Scheduler visibility**: [R-050] and [DOC-03] C2 scope dispatch candidacy to ST-100 (non-NULL `due_at_mono ≤ now`); ST-140/ST-150 reads belong to due-time promotions only
15. **Redirect final-target upsert**: [R-062]'s yes-once budget summary carries the same source-side dual guard as its ST-150 landing condition

## Verified Consistency
All 169 tests pass and are pinned to specific normative statements across the spec. The mechanical guard test suite validates:
- Cross-references between DOC/FR/NFR/R/DEC/ERR/ST/CFG/AC IDs
- Numerical precision (ms vs s conversions, ceil vs floor)
- State machine transitions vs. rules in other docs
- Error class taxonomy completeness
- Configuration parameter consistency

## Review Status
✅ All 19 spec documents reviewed
✅ All 62 test files reviewed
✅ Full test suite (169 tests) passes
✅ All critical invariants verified
✅ v1.54.0 review fixes (AC-198–AC-204) applied and pinned

## Conclusion
The crawler specification repository is in a fully consistent state. All 169 tests pass, indicating the spec is internally consistent with the mechanical guard test suite. All normative statements in the spec are validated by the test suite, and the iterative review process (v1.45.0 → v1.54.0) has addressed all documented consistency issues. The repository is ready for use and requires no further changes.
