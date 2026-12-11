#!/usr/bin/env python3
"""Regression: acceptance-criteria section headings must have no leading whitespace."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    text = Path(ROOT / "spec/18-acceptance-criteria.md").read_text()
    bad = [line for line in text.splitlines() if re.match(r'^[ \t]+#{1,6} ', line)]
    if bad:
        print("FAIL: indented headings found in acceptance criteria:")
        for line in bad:
            print(f"  {line!r}")
        return 1
    print("PASS: no leading-whitespace headings in acceptance criteria")
    return 0

def test_no_leading_space_headings():
    assert main() == 0

if __name__ == "__main__":
    sys.exit(main())
