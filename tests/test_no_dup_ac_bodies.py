#!/usr/bin/env python3
"""Regression: no two acceptance criteria entries may share identical body text."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    text = Path(ROOT / 'spec/18-acceptance-criteria.md').read_text()
    entries = re.findall(r'- (AC-\d+):(.*?)(?=\n- AC-|\Z)', text, re.S)
    seen = {}
    dups = []
    for num, body in entries:
        norm = re.sub(r'\s+', ' ', body).strip()
        if norm in seen:
            dups.append((seen[norm], num))
        else:
            seen[norm] = num
    if dups:
        print('FAIL: duplicate AC bodies found:')
        for a, b in dups:
            print(f'  {a} == {b}')
        return 1
    print(f'PASS: all {len(entries)} AC entries have unique bodies')
    return 0


def test_main():
    assert main() == 0


if __name__ == '__main__':
    sys.exit(main())
