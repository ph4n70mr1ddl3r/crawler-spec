#!/usr/bin/env python3
"""Regression: changelog unreleased headings must have no leading whitespace."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    text = Path(ROOT / "spec/19-changelog.md").read_text()
    bad = [line for line in text.splitlines() if re.match(r'^[ \t]+## Unreleased', line)]
    if bad:
        print("FAIL: indented '## Unreleased' headings found:")
        for line in bad:
            print(f"  {line!r}")
        return 1
    print("PASS: no leading-whitespace unreleased headings")
    return 0


def test_main():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
