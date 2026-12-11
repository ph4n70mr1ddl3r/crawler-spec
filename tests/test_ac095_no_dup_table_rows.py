#!/usr/bin/env python3
"""Regression: AC-095 / AC-163 / AC-164 must not contain duplicated table rows or bullets."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def section(text, heading):
    m = re.search(rf'^## {re.escape(heading)}\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    assert m, f'missing section {heading}'
    return m.group(1)


def assert_no_dup_lines(block, label, predicate):
    seen = {}
    for line in block.splitlines():
        s = line.strip()
        if not s or not predicate(s):
            continue
        seen.setdefault(s, 0)
        seen[s] += 1
    dups = [(n, s[:140]) for s, n in seen.items() if n > 1]
    if dups:
        print(f'FAIL: duplicated lines in {label}:')
        for n, s in dups:
            print(f'  x{n}: {s}')
        return False
    return True


def main():
    text = Path(ROOT / 'verify_spec_test.md').read_text()
    ok = True

    ac095 = section(text, 'AC-095: once_retried_classes gate on directly fetched URLs')
    ok &= assert_no_dup_lines(
        ac095,
        'AC-095',
        lambda s: s.startswith('|') or s.startswith('- **After success + recrawl promotion**'),
    )

    for heading in (
        "AC-163: DOC-11 §1 `hosts.robots_deferred_until_mono` column must carry the deferral-expiry definition",
        "AC-164: DOC-11 §1 `hosts.robots_deferred_since_mono` column must carry the deferral-streak-start definition",
    ):
        block = section(text, heading)
        ok &= assert_no_dup_lines(block, heading.split(':', 1)[0], lambda s: s.startswith('|'))

    if ok:
        print('PASS: no duplicated table rows/bullets in AC-095/AC-163/AC-164')
        return 0
    return 1



def test_main():
    assert main() == 0


if __name__ == '__main__':
    sys.exit(main())
