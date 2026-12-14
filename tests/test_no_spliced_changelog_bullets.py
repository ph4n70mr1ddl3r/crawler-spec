#!/usr/bin/env python3
"""Regression: the changelog 1.34.0 DOC-09 §4 bullet was spliced.

History: the entry opening `- [DOC-09 §4]'s response-classification table
evaluated top-down, first` appeared twice in a row, and its tail (the
UNKNOWN/`ERR-010` subcase discussion) resumed only after three unrelated
bullets ([AC-125], [AC-126], [AC-128]) inserted mid-sentence — leaving a
dangling indented continuation with no bullet head. The bullet is now one
continuous entry. This test pins: the opening occurs exactly once, no
bullet body is interrupted by another top-level bullet mid-sentence, and
the file contains no tab characters.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    text = Path(ROOT / "spec/19-changelog.md").read_text()
    opening = "- [DOC-09 §4]'s response-classification table evaluated top-down, first"
    if text.count(opening) != 1:
        print(f"FAIL: expected exactly 1 DOC-09 §4 bullet opening, found {text.count(opening)}")
        return 1
    if "\t" in text:
        line = next(i for i, l in enumerate(text.splitlines(), 1) if "\t" in l)
        print(f"FAIL: tab character at changelog line {line}")
        return 1
    # The UNKNOWN-subcase tail must belong to the DOC-09 bullet: it follows
    # the bullet head with no intervening top-level '- ' bullet.
    head = text.index(opening)
    tail = text.index("hop refusal, but it is false for the UNKNOWN/deferred subcase", head)
    if "\n- " in text[head:tail]:
        print("FAIL: DOC-09 §4 bullet is interrupted by another bullet before its tail")
        return 1
    print("PASS: changelog DOC-09 §4 bullet is continuous; no tabs")
    return 0


def test_no_spliced_changelog_bullets():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
