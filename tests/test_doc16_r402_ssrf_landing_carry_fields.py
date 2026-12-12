#!/usr/bin/env python3
"""Regression: [R-402]'s ERR-004 landing must state its field-level landing.

[R-402] ([DOC-16 §2]) is the normative security rule — highest
precedence under [R-000] — for the SSRF/egress block landing, and it
states that landing for both cases it covers: a redirect-hop block
("The source URL Record is marked ST-180 with error_class ERR-004")
and an initial fetch ("the same ERR-004/ST-180 landing applies").
But it never states the timer half of the landing: no
`next_attempt_mono=NULL` anywhere in the rule, so an ST-180 (DEAD)
record landed per [R-402] alone could keep a stale backoff timer
armed, violating the "non-NULL `next_attempt_mono` only in ST-150"
hygiene [DOC-11 §1], [AC-085]. It also names the class only via the
generic outcome field (`error_class ERR-004`), not the persisted
`urls.last_error_class='ERR-004'` assignment its siblings use.

Every sibling representation of this landing carries both fields:
the [DOC-09 §4] SSRF-hop row and initial-fetch row, the [DOC-13 §1]
ERR-004 row, [FR-021]'s generic permanent-gate landing, and
verify_spec_test.md's SSRF compliance row. [R-402] is the same
residual-summary defect the preceding bug hunts corrected in
[DOC-13 §1], the [DOC-09 §4] table, and [R-131] — left in the
highest-precedence security rule itself, which [R-131] expressly
delegates the SSRF gate landing to.

The check requires the adjacent pair
`` `urls.last_error_class='ERR-004'` and `urls.next_attempt_mono=NULL` ``
within the [R-402] block only, so the sibling rows cannot satisfy
it; it also requires the initial-fetch "same landing" sentence to
survive, so both cases [R-402] covers keep the pinned landing.
Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC16 = ROOT / "spec" / "17-security-and-abuse-prevention.md"


def _r402_block():
    """The [R-402] rule text, whitespace-normalized (it is one long line)."""
    text = DOC16.read_text()
    start = next(i for i, l in enumerate(text.splitlines())
                 if l.startswith("- R-402:"))
    lines = text.splitlines()[start:]
    # The rule ends at the next top-level "- R-403:" bullet.
    end = next(i for i, l in enumerate(lines[1:], 1)
               if l.startswith("- R-403:"))
    return " ".join(" ".join(lines[:end]).split())


def main():
    block = _r402_block()
    bad = []
    landing = re.compile(
        r"`urls\.last_error_class='ERR-004'` and "
        r"`(?:urls\.)?next_attempt_mono=NULL`")
    if not landing.search(block):
        bad.append(
            "ERR-004: no field landing "
            "`urls.last_error_class='ERR-004'` and "
            "`next_attempt_mono=NULL` in the [R-402] SSRF rule")
    if "the same ERR-004/ST-180 landing applies" not in block:
        bad.append(
            "[R-402] initial-fetch case lost: its 'same ERR-004/ST-180 "
            "landing applies' sentence is missing, so the initial-fetch "
            "landing is no longer pinned to the hop landing")
    assert not bad, "[R-402] SSRF landing missing field pair:\n  " + \
        "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc16_r402_ssrf_landing_carry_fields():
    assert main() == 0
