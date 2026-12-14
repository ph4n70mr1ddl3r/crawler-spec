#!/usr/bin/env python3
"""Regression: every RETRYABLE row in DOC-13 §1 must state its
budget-exhausted field landing.

[AC-172] fixed the [DOC-13 §1] PERMANENT rows on the premise that their
RETRYABLE siblings (ERR-001/002/003/005/006/010/012/013/018) "already"
state the field-level landing (`urls.last_error_class` set,
`urls.next_attempt_mono=NULL`, ST-180) exactly as the [DOC-09 §4] rows
do. That premise is false for five of the nine: the ERR-001 (transient),
ERR-003 (first occurrence), ERR-010 (URL-level), ERR-013 (first
occurrence) and ERR-018 rows state the budget-exhausted landing only as
"ST-180 with `next_attempt_mono=NULL`" — naming no `last_error_class`
at all, or (ERR-001/003/013) naming their own class only in a different
sub-case (NXDOMAIN, certificate failure, second occurrence). Their
[DOC-09 §4] counterparts (transport, decode, robots-UNKNOWN hop,
politeness-delay hop) and [AC-085]/[AC-102]/[AC-112] all require the
class recorded on that landing ([DOC-13 §4]: ST-180 records retain the
error class of the outcome that entered them). An implementer following
the terse taxonomy row could land budget-exhausted records ST-180 with
a stale (or NULL) `last_error_class`, losing the class [DOC-13 §4]
retains for exactly those records — the same residual-summary defect
[AC-172] corrected in the PERMANENT half of the table, left in its
RETRYABLE half.

The check requires the adjacent pair
`` `urls.last_error_class='ERR-nnn'` and `next_attempt_mono=NULL` ``,
not mere presence of the class somewhere in the row: ERR-001/003/013
mention their class for other sub-cases, and only the adjacent form
pins the budget-exhausted RETRYABLE landing (the form ERR-002/005/006/012
already use). Paths resolve from __file__ so the suite runs from any cwd.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC13 = ROOT / "spec" / "14-error-taxonomy-and-retry.md"

# The RETRYABLE classes named by [AC-172] (ERR-009 is excluded: it is
# never a FetchResult error_class, so it has no ST-180 landing).
RETRYABLE = ("ERR-001", "ERR-002", "ERR-003", "ERR-005", "ERR-006",
             "ERR-010", "ERR-012", "ERR-013", "ERR-018")


def _row(code):
    return next(ln for ln in DOC13.read_text().splitlines()
                if ln.startswith(f"| {code}"))


def main():
    bad = []
    for code in RETRYABLE:
        row = _row(code)
        landing = f"`urls.last_error_class='{code}'` and `next_attempt_mono=NULL`"
        if landing not in row:
            bad.append(
                f"{code}: no budget-exhausted landing {landing} "
                "(class recorded, timer cleared) in the [DOC-13 §1] row")
    assert not bad, "RETRYABLE taxonomy rows missing field landings:\n  " + \
        "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc13_retryable_rows_carry_landing():
    assert main() == 0
