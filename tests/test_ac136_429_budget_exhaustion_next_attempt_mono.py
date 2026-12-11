#!/usr/bin/env python3
"""AC-136 must require next_attempt_mono=NULL on budget-exhausted 429 landing.

DOC-09 §4 429/5xx rows, AC-085, AC-106, and AC-138 all require the
budget-exhausted landing to clear next_attempt_mono (NULL) so no DEAD record
carries a backoff timer. AC-136 restates the 429 row contract but must not omit
that field-hygiene requirement.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import re
import sys


def main() -> int:
    text = Path(ROOT / "spec/18-acceptance-criteria.md").read_text()
    m = re.search(r"^- AC-136:.*$", text, re.M)
    if not m:
        print("FAIL: AC-136 entry not found")
        return 1

    line = m.group(0)

    # AC-136 covers the budget-exhausted 429 landing; that landing must clear the
    # retry timer just like the 5xx row / AC-106 / DOC-09 §4 require.
    if "next_attempt_mono=NULL" not in line:
        print("FAIL: AC-136 omits next_attempt_mono=NULL for budget-exhausted 429 landing")
        return 1

    # Guard against a vague mention: the NULL must be tied to the exhausted/ST-180 path.
    if not re.search(r"ST-180[^\n]*next_attempt_mono\s*=\s*NULL|next_attempt_mono\s*=\s*NULL[^\n]*ST-180", line):
        print("FAIL: AC-136 mentions next_attempt_mono=NULL but not in the ST-180 budget-exhausted context")
        return 1

    print("PASS: AC-136 requires next_attempt_mono=NULL on budget-exhausted 429 landing")
    return 0


def test_ac136_requires_next_attempt_mono_null():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
