#!/usr/bin/env python3
"""Regression: changelog must not contain duplicated/mislabeled unreleased blocks."""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path


def unreleased_blocks(text: str):
    pattern = re.compile(r"^## (Unreleased — .*?)\n(.*?)(?=^## Unreleased — |\Z)", re.M | re.S)
    return [(m.group(1), m.group(2)) for m in pattern.finditer(text)]


def main() -> int:
    p = Path("spec/19-changelog.md")
    text = p.read_text()

    blocks = unreleased_blocks(text)
    headings = [h for h, _ in blocks]
    dup_headings = [(h, n) for h, n in Counter(headings).items() if n > 1]
    if dup_headings:
        print("FAIL: duplicated '## Unreleased — ...' headings in spec/19-changelog.md:")
        for h, n in sorted(dup_headings):
            print(f"  x{n}: {h}")
        return 1

    # The R-121/AC-104 entry must exist exactly once and must actually describe R-121.
    r121 = [(h, b) for h, b in blocks if "R-121 said all 304 responses count as success" in h]
    if len(r121) != 1:
        print(f"FAIL: expected exactly 1 R-121/AC-104 changelog block, found {len(r121)}")
        return 1
    _, r121_body = r121[0]
    if "The bug hunt that added `[AC-102]` qualified the two `ERR-018`" in r121_body:
        print("FAIL: R-121/AC-104 changelog block contains the AC-103/ERR-018 body (mislabeled duplicate)")
        return 1
    if "R-121" not in r121_body or "AC-104" not in r121_body:
        print("FAIL: R-121/AC-104 changelog block is missing expected R-121/AC-104 content")
        return 1

    # The AC-103/ERR-018 step-3 entry must exist and carry its own body (not R-121's).
    ac103 = [
        (h, b)
        for h, b in blocks
        if "AC-103" in h and "ERR-018" in h and "step-3" in h.lower()
    ]
    if len(ac103) != 1:
        print(f"FAIL: expected exactly 1 AC-103/ERR-018 step-3 changelog block, found {len(ac103)}")
        return 1
    _, ac103_body = ac103[0]
    if "new `[AC-103]` pins the step-3 narration" not in ac103_body:
        print("FAIL: AC-103/ERR-018 step-3 changelog block is missing its AC-103 body")
        return 1
    if "R-121" in ac103_body:
        print("FAIL: AC-103/ERR-018 step-3 changelog block incorrectly contains R-121 content")
        return 1

    # The last_error_class ST-180-only heading must not appear twice (no stray indented duplicate).
    st180_heading = "## Unreleased — 2026-11-18 (bug hunt: last_error_class schema comment ST-180-only)"
    count = text.count(st180_heading)
    if count != 1:
        print(f"FAIL: expected 1 occurrence of last_error_class ST-180-only heading, found {count}")
        return 1
    if re.search(r"^[ \t]+## Unreleased — 2026-11-18 \(bug hunt: last_error_class schema comment ST-180-only\)", text, re.M):
        print("FAIL: last_error_class ST-180-only heading is indented")
        return 1

    print("PASS: changelog unreleased blocks are unique and correctly labeled")
    return 0


if __name__ == "__main__":
    sys.exit(main())
