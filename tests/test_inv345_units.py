#!/usr/bin/env python3
"""Regression (1.36.0 review): DOC-03 invariants must state the metered
quantities the normative rules use — INV-3 over per-Host *units* held by
tasks (not "in-flight fetches"), INV-4 over successive *requests*
(start-to-start, incl. robots exchanges), INV-5's refresh scoped to
ST-140 records. The former INV-3/INV-4 wording ("in-flight fetches ...
NEVER exceeds", "Two fetches ... separated") is false for every
redirect chain: one task makes several sequential requests to one Host
while holding one unit, and robots exchanges consume the window without
being fetches.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_inv3_inv4_unit_request_basis():
    arch = Path(ROOT / 'spec/04-architecture.md').read_text()
    inv3 = re.search(r'- INV-3:.*?(?=\n- INV-4:)', arch, re.S).group(0)
    inv4 = re.search(r'- INV-4:.*?(?=\n- INV-5:)', arch, re.S).group(0)
    assert 'fetches' not in inv3, "INV-3 must count per-Host units, not fetches"
    assert 'units held against a Host' in inv3
    assert 'Two fetches to the same Host' not in inv4
    assert 'request send-times' in inv4 and 'robots.txt exchanges alike' in inv4
    # INV-5 refresh scoped to ST-140 + CFG-021
    inv5 = re.search(r'- INV-5:.*?(?=\n## |\Z)', arch, re.S).group(0)
    assert 'only for a record in ST-140' in inv5


def test_dec006_not_parsed():
    dec = Path(ROOT / 'spec/03-design-decisions.md').read_text()
    row = re.search(r'\| DEC-006 \|.*', dec).group(0)
    assert 'parsed only for metadata headers' not in row
    assert 'not parsed' in row and 'no `page_artifacts` row' in row


def test_mono_unit_defined():
    pol = Path(ROOT / 'spec/09-politeness-and-robots.md').read_text()
    assert 'milliseconds** on the single monotonic counter' in pol
    assert 'now + 1000 × backoff_s' in pol
    assert 'now + 1000 × Retry-After' in pol


if __name__ == '__main__':
    test_inv3_inv4_unit_request_basis()
    test_dec006_not_parsed()
    test_mono_unit_defined()
    print("PASS: INV-3/4/5 unit basis, DEC-006, monotonic unit")
