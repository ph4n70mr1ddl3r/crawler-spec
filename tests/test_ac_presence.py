#!/usr/bin/env python3
"""Consolidated presence tests for acceptance criteria (DOC-17).

Replaces the former one-file-per-criterion presence tests
(test_ac001_duplicate_links.py, test_ac002_duplicate_links.py,
test_ac003_duplicate_links.py, test_ac140.py, test_ac141.py,
test_ac151_next_attempt_mono.py, test_ac152_err007_taxonomy.py,
test_ac153_exclude_reason.py, test_ac154_next_attempt_mono_clearing.py,
test_ac156_max_backoff_delay.py, test_ac158_consecutive_failures.py,
test_ac167_once_retried_classes_column.py), each of which asserted the
identical template: the criterion exists under `- AC-nnn:` and its body
exceeds 50 characters. Key-element assertions that carried substance stay
in their dedicated files (test_ac004.py, test_ac005.py, test_ac006.py,
test_ac007_duplicate_links.py).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = (ROOT / 'spec' / '18-acceptance-criteria.md').read_text()

# Criteria whose presence+completeness these files pinned (AC-036 is
# pinned, with its hosts.inflight invariants, in
# test_ac036_perhost_unit_column.py).
CRITERIA = [
    'AC-001', 'AC-002', 'AC-003',
    'AC-140', 'AC-141',
    'AC-151', 'AC-152', 'AC-153', 'AC-154', 'AC-156', 'AC-158',
    'AC-167', 'AC-168', 'AC-169', 'AC-170', 'AC-171',
]


def _body(ac):
    m = re.search(rf'^- {ac}:.*?(?=^- AC-\d+:|\Z)', CONTENT, re.M | re.S)
    return m.group(0) if m else None


def test_ac_presence():
    for ac in CRITERIA:
        body = _body(ac)
        assert body is not None, f"{ac} not found in acceptance criteria"
        assert len(body) > 50, f"{ac} description too short or incomplete"


def main():
    test_ac_presence()
    print(f"PASS: {len(CRITERIA)} criteria present and complete")


if __name__ == '__main__':
    main()
