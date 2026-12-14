#!/usr/bin/env python3
"""Regression: AC-161 in verify_spec_test.md must not repeat the same sentence twice."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    p = Path(ROOT / 'verify_spec_test.md')
    if not p.exists():
        print('verify_spec_test.md not found')
        return 1
    s = p.read_text()
    m = re.search(r'^## AC-161:.*?(?=^## AC-\d+:|\Z)', s, re.M | re.S)
    if not m:
        print('AC-161 not found')
        return 1
    block = m.group(0)
    count = block.count('This is the same residual-summary defect')
    if count != 1:
        print(f'FAIL: expected 1 occurrence of the duplicate sentence in AC-161, got {count}')
        return 1
    print('PASS: AC-161 has no duplicate "same residual-summary defect" sentence')
    return 0


def test_main():
    assert main() == 0


if __name__ == '__main__':
    sys.exit(main())
