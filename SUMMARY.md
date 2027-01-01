# Web Crawler Specification Review Summary

## Summary
- **Repository state**: Clean working tree after this pass, all 212 guard tests pass
- **Version**: All 20 documents (DOC-00 through DOC-18 + README) at version 1.58.0
- **Status**: APPROVED-DRAFT, complete and consistent
- **Acceptance criteria**: 224 defined criteria (222 live + AC-078/AC-165 tombstones; 001–233 minus the nine retired-and-absent numbers 37–39 and 44–49)
- **Error taxonomy**: All 19 error classes (ERR-001→ERR-019) defined with landing semantics

## Review pass (v1.58.0) — implemented recommendations

1. **Initial ST-100 creation completeness (FR-003 / DOC-11 due_at_mono).** FR-003 required creating a URL Record in ST-100 but did not set `due_at_mono`; with the schema default NULL and [FR-010]/`v_frontier` requiring `due_at_mono ≤ now`, a literal implementation could produce undispatchable new records. FR-003 now sets `due_at_mono := now` on creation (initial fetch not suppressed by [CFG-025]=0, which governs recrawl only) and names priority computation per [DOC-12 §2]/[R-201]. The DOC-11 `due_at_mono` schema comment now lists the explicit set points (creation, rediscovery refresh, operator DEAD reset, recrawl due-time install, ST-150→ST-100 promotion).
2. **Recrawl `consecutive_unchanged` increment/reset made normative (DOC-12 §4 / DOC-11 T-2).** The §4 formula implied the increment only in a comment and the reset only in trailing prose; T-2 named the field without the rule. §4 pseudocode now increments `urls.consecutive_unchanged` on UNCHANGED (post-increment `k`) and resets it to 0 on a full (non-304) 2xx SUCCESS (multiplier back to base_interval (k=0, multiplier=1)), both committed by [T-2]. T-2 states the same rule inline. This aligns the normative text with AC-139/AC-155.
3. **Dispatch-loop gate-passing scope clarified (DOC-12 §3).** The pick line now names "gate-passing (a–d) candidate", matching the wait condition and avoiding ambiguity with gate (e), which is checked after selection.

## Verified consistency
- All 212 tests pass (66 test files, including shell and Python guard suites).
- Cross-references, state-machine transitions, error taxonomy landings, config references, and AC numbering remain consistent with the existing guard suite.
- No landing, gate, transition, attribution, or numeric outcome changed for any previously-defined case.

## Conclusion
The v1.58.0 pass fixes a real completeness gap (initial ST-100 `due_at_mono`) and two normative-clarity gaps (consecutive_unchanged increment/reset; dispatch gate scope). The spec remains internally consistent and ready for use.
