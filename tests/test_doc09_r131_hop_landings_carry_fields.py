#!/usr/bin/env python3
"""Regression: every hop landing stated by [R-131] must state its
field-level landing.

The [DOC-09 §3] [R-131] hop-dispatch rule is the normative narration an
implementer builds hop-abort handling from, and [AC-103] / [AC-115]
require its clauses to agree with [DOC-13 §3] field-for-field. But
all four landings R-131 itself states omit one or both fields:

- the blocklist gate: "outcome PERMANENT, error_class ERR-019,
  source URL → ST-180" — no `urls.last_error_class`, no timer clear;
- the robots DISALLOW gate: the same for ERR-017;
- the robots UNKNOWN (deferred) abort: "ST-180 with
  `next_attempt_mono=NULL` when the retry budget is exhausted" —
  timer cleared but no `urls.last_error_class='ERR-010'`, although
  [AC-115] pins exactly that landing ("ST-180 with
  `next_attempt_mono=NULL` and `urls.last_error_class='ERR-010'`");
- step 3's politeness-delay abort: "a budget-exhausted abort lands
  in ST-180 with `next_attempt_mono=NULL`" — again no
  `urls.last_error_class='ERR-018'`, although [AC-103] pins it.

Every sibling representation of these landings carries the pair —
the [DOC-09 §4] rows, the [DOC-13 §1] taxonomy rows (fixed by the
two preceding bug hunts), [FR-021]'s generic permanent-gate landing,
and [AC-017] / [AC-070] / [AC-102] / [AC-123]. [DOC-13 §4] requires
ST-180 records to retain the error class of the outcome that
entered them, and the "non-NULL `next_attempt_mono` only in ST-150"
hygiene [AC-085] requires the timer cleared. An implementer
following R-131 alone could land budget-exhausted ERR-010/ERR-018
aborts (and the permanent ERR-017/ERR-019 refusals) in ST-180 with
a stale or NULL class, or a timer still armed — the same
residual-summary defect [AC-172] corrected in the taxonomy table's
PERMANENT half and the preceding bug hunt in the RETRYABLE half,
left in the normative hop rule itself.

The check requires the adjacent pair
`` `urls.last_error_class='ERR-nnn'` and `next_attempt_mono=NULL` ``
(within the R-131 block only, so the §4 rows cannot satisfy it):
ERR-017/019/010/018 are named elsewhere in the block without their
landings, and only the adjacent form pins each stated landing.
Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC09 = ROOT / "spec" / "10-fetching-spec.md"

# The four hop landings R-131 states itself: the two PERMANENT gate
# refusals in its first paragraph (ERR-019 blocklist, ERR-017 robots
# DISALLOW) and the two budget-conditioned RETRYABLE aborts (ERR-010
# robots-deferred, ERR-018 politeness delay in step 3). The SSRF and
# scope gates are not counted: R-131 names their checks but states
# no landing for them (delegated to [R-402] / [R-030]).
HOP_CODES = ("ERR-019", "ERR-017", "ERR-010", "ERR-018")


def _r131_block():
    """The [R-131] rule text, whitespace-normalized (it wraps lines)."""
    text = DOC09.read_text()
    start = next(i for i, l in enumerate(text.splitlines())
                 if l.startswith("- R-131:"))
    lines = text.splitlines()[start:]
    # The rule ends at the next top-level "- R-132:" bullet.
    end = next(i for i, l in enumerate(lines[1:], 1)
               if l.startswith("- R-132:"))
    return " ".join(" ".join(lines[:end]).split())


def main():
    block = _r131_block()
    bad = []
    for code in HOP_CODES:
        landing = re.compile(
            rf"`urls\.last_error_class='{code}'` and "
            rf"`(?:urls\.)?next_attempt_mono=NULL`")
        if not landing.search(block):
            bad.append(
                f"{code}: no field landing "
                f"`urls.last_error_class='{code}'` and "
                "`next_attempt_mono=NULL` in the [R-131] hop rule")
    assert not bad, "[R-131] hop landings missing field pairs:\n  " + \
        "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc09_r131_hop_landings_carry_fields():
    assert main() == 0
