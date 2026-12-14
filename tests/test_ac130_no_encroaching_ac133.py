#!/usr/bin/env python3
"""Regression: AC-130 compliance check must not contain encroaching AC-133 text."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    text = Path(ROOT / 'verify_spec_test.md').read_text()
    # extract AC-130 section
    m = re.search(r'^## AC-130:.*?(?=^## |\Z)', text, re.M | re.S)
    assert m, "AC-130 section not found"
    section = m.group(0)
    bad_phrases = [
        "fetch log line carrying",
        "A robots.txt exchange yields a gate verdict",
        "never extra log lines",
    ]
    for phrase in bad_phrases:
        if phrase in section:
            print(f"FAIL: encroaching AC-133 text found in AC-130 section: {phrase!r}")
            return 1
    print("PASS: no encroaching AC-133 text in AC-130 section")
    return 0

if __name__ == "__main__":
    sys.exit(main())


def test_ac130_no_encroaching_ac133():
    assert main() == 0
