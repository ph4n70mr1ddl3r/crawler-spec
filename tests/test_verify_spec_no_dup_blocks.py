#!/usr/bin/env python3
"""Regression: verify_spec_test.md must not contain duplicated normative paragraphs."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    text = Path(ROOT / 'verify_spec_test.md').read_text()
    # Split into non-empty paragraphs; ignore very short ones.
    paras = [p.strip() for p in re.split(r'\n\s*\n', text) if len(p.strip()) > 60]
    seen = {}
    dups = []
    for p in paras:
        # normalize internal whitespace for comparison
        norm = re.sub(r'\s+', ' ', p).strip()
        seen.setdefault(norm, 0)
        seen[norm] += 1
    for norm, count in seen.items():
        if count > 1:
            dups.append((count, norm[:140]))
    if dups:
        print('FAIL: duplicated paragraphs found in verify_spec_test.md:')
        for count, snippet in dups:
            print(f'  x{count}: {snippet}')
        return 1
    print('PASS: no duplicated paragraphs in verify_spec_test.md')
    return 0



def test_main():
    assert main() == 0


if __name__ == '__main__':
    sys.exit(main())
