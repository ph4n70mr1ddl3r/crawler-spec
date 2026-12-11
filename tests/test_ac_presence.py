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
#
# The set is COMPUTED from DOC-17 (1.43.0): every `- AC-nnn:` entry except
# the documented retirements — the criterion numbers the DOC-17 header
# names as retired (AC-037/038/039, AC-044–AC-049, AC-165 tombstone).
# The former hardcoded list silently stopped growing at AC-171: AC-172
# was defined in DOC-17 yet never required by this suite, so a dropped
# entry would have passed unnoticed. Deriving the set mechanically makes
# a missing criterion unrepresentable.
RETIRED = {'AC-037', 'AC-038', 'AC-039', 'AC-165'} | {f'AC-{n:03d}' for n in range(44, 50)}


def _all_ids():
    return [f'AC-{n}' for n in
            (_m.group(1) for _m in re.finditer(r'^- AC-(\d+):', CONTENT, re.M))]


CRITERIA = [ac for ac in _all_ids() if ac not in RETIRED]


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
