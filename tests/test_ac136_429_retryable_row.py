#!/usr/bin/env python3
"""AC-136 must name the 429 retryable row explicitly (not a malformed blank)."""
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
    if "table's  retryable row" in line:
        print("FAIL: AC-136 is malformed (missing '429' before 'retryable row')")
        return 1
    if "table's `429` retryable row" not in line and "table's 429 retryable row" not in line:
        print("FAIL: AC-136 does not explicitly name the 429 retryable row")
        return 1
    print("PASS: AC-136 explicitly names the 429 retryable row")
    return 0


def test_ac136_names_429_retryable_row():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
