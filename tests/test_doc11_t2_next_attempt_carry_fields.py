#!/usr/bin/env python3
"""Regression: [T-2] must state its `next_attempt_mono` field effect.

[T-2] ([DOC-11 §3]) is the completion transaction that persists every
completion-time URL field: it enumerates `last_fetch_mono`, the recrawl
`due_at_mono` and `consecutive_unchanged`, the `last_error_class`
branch-by-branch (PERMANENT sets it, SUCCESS|UNCHANGED clears it,
ordinary RETRYABLE leaves it unchanged, budget-exhausted RETRYABLE
enters ST-180 and sets it), and `once_retried_classes` on failures.
But it never mentions `next_attempt_mono` at all.

Every governing representation of a completion landing carries that
field's effect: the [DOC-13 §3] procedure — whose append and DEAD-class
writes the §3 narration says are "persisted by [T-2]" — sets
`next_attempt_mono = now + ceil(delay)` (with the [ERR-018] floor) on the
ST-150 landing and `next_attempt_mono = NULL` on both ST-180 branches
and on the PERMANENT landing; the [DOC-11 §1] schema column is
non-NULL only in ST-150 and NULL in every other state, cleared on
every landing outside ST-150 ([R-062] upsert landings included).

An implementer building [T-2] from its own field list therefore never
writes the backoff timer on an ST-150 landing (stranding the record:
the ST-150→ST-100 promotion requires a non-NULL `next_attempt_mono`
[DOC-12 §1]) and never clears a stale timer on an ST-130/ST-180
landing (violating the non-NULL-only-in-ST-150 hygiene [AC-085]) —
the same residual-summary defect the preceding bug hunts corrected
in [DOC-13 §1], [DOC-09 §4], [R-131], [R-402], [DOC-13 §3], [R-030]
and the [DOC-17] criteria, left in the transaction definition those
landings are persisted through.

The fix states the timer effect inside the [T-2] field list, mirroring
the sibling `last_error_class` clause, and keeps the [R-062] in-flight
exception attached to it: an upsert onto a pre-existing {ST-110, ST-120}
target makes no landing, so — like `last_error_class` there — the
timer is left untouched and the concurrent attempt's own [T-2]
governs. Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC11 = ROOT / "spec" / "12-storage-model.md"

ST150_SETTING = re.compile(
    r"`next_attempt_mono` set to the \[DOC-13 §3\] backoff "
    r"\(`now \+ delay`.*?\) on an ST-150 landing")
NULL_LANDING = re.compile(
    r"`next_attempt_mono=NULL` on every other landing")

# Core [T-2] content that must survive the fix untouched.
CORE = ("`last_fetch_mono` := attempt", "`due_at_mono`",
        "`consecutive_unchanged`", "`last_error_class` on both branches",
        "PERMANENT outcomes set it", "successful outcomes (SUCCESS|UNCHANGED) clear it",
        "ordinary RETRYABLE outcomes leave it unchanged",
        "enters ST-180 and sets it", "`once_retried_classes` [R-232]",
        "MUST be left untouched", "hosts.inflight−1")


def _t2_block():
    text = DOC11.read_text()
    m = re.search(r"^- T-2:.*?(?=^- T-3:)", text, re.M | re.S)
    assert m, "[T-2] bullet not found in [DOC-11 §3]"
    return " ".join(m.group(0).split())


def main():
    block = _t2_block()
    bad = []
    if "`next_attempt_mono`" not in block:
        bad.append("[T-2] never mentions `next_attempt_mono`: the "
                   "completion transaction does not state its backoff-"
                   "timer field effect at all")
    if not ST150_SETTING.search(block):
        bad.append("no ST-150 timer setting (`next_attempt_mono` set to "
                   "the [DOC-13 §3] backoff (`now + ceil(delay)`) on an ST-150 "
                   "landing) in [T-2]")
    if not NULL_LANDING.search(block):
        bad.append("no non-ST-150 timer clear (`next_attempt_mono=NULL` "
                   "on every other landing) in [T-2]")
    if "ST-180" not in block or "ST-130" not in block:
        bad.append("the [T-2] timer clause does not name the ST-130 / "
                   "ST-180 landings it clears the timer on")
    for required in CORE:
        if required not in block:
            bad.append(f"core [T-2] content lost: '{required}' is missing")
    assert not bad, "[T-2] missing next_attempt_mono field effect:\n  " + \
        "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc11_t2_next_attempt_carry_fields():
    assert main() == 0
