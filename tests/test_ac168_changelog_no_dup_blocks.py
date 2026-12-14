#!/usr/bin/env python3
"""Regression: changelog must have at most one '## Unreleased' heading and
no duplicated version headings.

History: the changelog once carried 54 separate '## Unreleased — <date>
(bug hunt: ...)' blocks stacked above the last released version. They were
consolidated into a single released section (## 1.34.0), preserving every
bullet. This test now guards the consolidated invariant: no 'Unreleased'
stack may accumulate again, the consolidated release section exists once,
and the formerly mislabeled R-121/AC-104 and AC-103/ERR-018 entries retain
their correct, distinct bodies.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    p = Path(ROOT / "spec/19-changelog.md")
    text = p.read_text()

    unreleased = re.findall(r"^## Unreleased\b.*$", text, re.M)
    if len(unreleased) > 1:
        print(f"FAIL: expected at most 1 '## Unreleased' heading, found {len(unreleased)}:")
        for h in unreleased:
            print(f"  {h}")
        return 1

    version_heads = re.findall(r"^## (\d+\.\d+\.\d+) —", text, re.M)
    dup_versions = [(v, n) for v, n in Counter(version_heads).items() if n > 1]
    if dup_versions:
        print(f"FAIL: duplicated version headings: {dup_versions}")
        return 1

    # The consolidated 1.34.0 section must exist exactly once and carry the
    # housekeeping bullets recording this consolidation.
    if version_heads.count("1.34.0") != 1:
        print("FAIL: expected exactly 1 '## 1.34.0' section")
        return 1
    if "Consolidated 54 duplicate" not in text:
        print("FAIL: 1.34.0 section is missing the consolidation housekeeping bullet")
        return 1

    # The R-121/AC-104 entry bullet must exist and must not carry the
    # AC-103/ERR-018 body (historical mislabeling guard). After consolidation
    # the former block heading text survives only as bullet prose, so assert
    # on the bullet's distinctive opening phrase.
    r121_bullet = "The bug hunts that qualified the [DOC-09 §4] 304 row's Action cell, [R-121]"
    if text.count(r121_bullet) != 1:
        print(f"FAIL: expected exactly 1 R-121/AC-104 entry bullet, found {text.count(r121_bullet)}")
        return 1
    r121_line = next(l for l in text.splitlines() if r121_bullet in l)
    if "ERR-018" in r121_line and "qualified the two" in r121_line:
        print("FAIL: R-121/AC-104 entry contains the AC-103/ERR-018 body (mislabeled duplicate)")
        return 1

    # The AC-103/ERR-018 step-3 entry must exist with its own body.
    if "new `[AC-103]` pins the step-3 narration" not in text:
        print("FAIL: AC-103/ERR-018 step-3 entry is missing its body")
        return 1

    # The last_error_class entry must not resurface as an indented duplicate
    # heading (its former '## Unreleased' heading text is gone entirely).
    if "last_error_class schema comment ST-180-only" in text:
        print("FAIL: stale ST-180-only Unreleased heading text survives consolidation")
        return 1
    if re.search(r"^[ \t]+## ", text, re.M):
        print("FAIL: changelog contains an indented '## ' heading")
        return 1

    print("PASS: changelog has a single consolidated release structure, no duplicate blocks")
    return 0



def test_main():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
