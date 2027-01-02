# Web Crawler Specification Review Summary

## Summary
- **Repository state**: Clean working tree after this pass, all 213 guard tests pass
- **Version**: All 20 documents (DOC-00 through DOC-18 + README) at version 1.59.0
- **Status**: APPROVED-DRAFT, complete and consistent
- **Acceptance criteria**: 224 defined criteria (222 live + AC-078/AC-165 tombstones; 001–233 minus the nine retired-and-absent numbers 37–39 and 44–49)
- **Error taxonomy**: All 19 error classes (ERR-001→ERR-019) defined with landing semantics

## Review pass (v1.59.0) — implemented recommendations

1. **"Yes (once)" gate timing phrasing clarified (DOC-07 §2 / R-060 / AC-127).** The ST-150→ST-100 transition, crash-recovery rule (R-060), and AC-127 said the once-retried-classes gate "applies on the first retry after the backoff elapses/restart", which could be misread as evaluating at dispatch/retry time. [DOC-13 §3]/[R-232] evaluate the gate at failure-time when a RETRYABLE outcome is classified (before the budget check). Wording now states the gate applies to a subsequent same-class RETRYABLE outcome on the next attempt after the backoff elapses / after restart, consistent with the preserved-field rule and [R-232]. Minor indentation in the ST-150→ST-100 transition note was normalized. No landing, gate, transition, attribution, or numeric outcome changed.

## Verified consistency
- All 213 tests pass (67 test files, including shell and Python guard suites).
- Cross-references, state-machine transitions, error taxonomy landings, config references, and AC numbering remain consistent with the existing guard suite.
- No landing, gate, transition, attribution, or numeric outcome changed for any previously-defined case.

## Conclusion
The v1.59.0 pass resolves a normative-clarity ambiguity around once-retried-classes gate timing and confirms the spec remains internally consistent and ready for use.
