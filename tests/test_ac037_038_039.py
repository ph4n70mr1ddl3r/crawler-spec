#!/usr/bin/env python3
"""Regression: AC-037 was a duplicate of AC-035 and has been removed.

Historical note: this file once asserted AC-037/AC-038/AC-039 were present.
AC-038/AC-039 never existed as numbered criteria, and AC-037 duplicated
AC-035's normative claim (per-host inflight <= 1 across a 3-hop same-Host
redirect chain under the [R-131] release-before-acquire protocol) with no
additional assertion. The duplicate is removed; AC-035 and AC-036 remain.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _body(content, ac):
    m = re.search(rf'^- {ac}:.*?(?=^- AC-\d+:|\Z)', content, re.M | re.S)
    return m.group(0) if m else None


def test_ac037_duplicate_removed_ac035_ac036_present():
    with open(ROOT / 'spec' / '18-acceptance-criteria.md') as f:
        content = f.read()
    assert not re.search(r'^- AC-037:', content, re.M), \
        "AC-037 duplicate of AC-035 must not be reintroduced"
    for ac in ('AC-035', 'AC-036'):
        body = _body(content, ac)
        assert body is not None and len(body) > 50, f"{ac} missing or too short"


if __name__ == '__main__':
    test_ac037_duplicate_removed_ac035_ac036_present()
    print("PASS: AC-037 duplicate removed; AC-035/AC-036 present")
