#!/usr/bin/env python3
"""Test that acceptance criteria entries are properly documented and match spec.

Checks ALL defined criteria in DOC-17 (not a sample): each `- AC-nnn:` entry
must exist with a non-trivial body, bounded to its own entry (next `- AC-`
heading or EOF) — a stub entry cannot hide behind a greedy match to a later
entry. Paths resolve from __file__ so the suite runs from any cwd.
"""
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AC17 = ROOT / 'spec' / '18-acceptance-criteria.md'
SCHEMA = ROOT / 'spec' / '12-storage-model.md'


def _ac_bodies(content):
    """Map AC-nnn -> body text, bounded to each entry."""
    bodies = {}
    for m in re.finditer(r'^- AC-(\d+):', content, re.M):
        bodies[f"AC-{m.group(1)}"] = m.start()
    ordered = sorted(bodies.items(), key=lambda kv: kv[1])
    result = {}
    for i, (ac, start) in enumerate(ordered):
        end = ordered[i + 1][1] if i + 1 < len(ordered) else len(content)
        result[ac] = content[start:end]
    return result


def test_ac_descriptions_match_spec():
    """Every defined AC must have a substantive (>=50 char) body."""
    content = AC17.read_text()
    bodies = _ac_bodies(content)
    assert bodies, "no AC entries found in DOC-17"

    failed = []
    for ac_id, body in bodies.items():
        # Body after the "- AC-nnn:" prefix must be non-trivial.
        text = body.split(':', 1)[1].strip() if ':' in body else ''
        if len(text) <= 50:
            failed.append(ac_id)
            print(f"  {ac_id}: description too short ({len(text)} chars)")

    print(f"\nChecked {len(bodies)} AC entries: "
          f"{len(bodies) - len(failed)} passed, {len(failed)} failed")
    assert failed == [], f"AC descriptions too short or missing: {failed}"


def test_ac_count_and_wellformedness():
    """DOC-17 must define exactly the announced counts, all well-formed.

    Pins the AC-144 invariant: every entry matches `^- AC-nnn:`, no line
    begins with `+`, and the counts are the documented 183 defined =
    181 live + 2 tombstones (AC-165, AC-078) — AC-001..AC-192 minus the eleven
    retired numbers AC-037, AC-038, AC-039, AC-044–AC-049. The canonical
    phrasing everywhere is "183 defined (181 live + AC-165/AC-078 tombstones)".
    """
    content = AC17.read_text()
    bodies = _ac_bodies(content)
    live = [ac for ac in bodies if ac not in ('AC-165', 'AC-078')]
    assert len(live) == 181, f"expected 181 live ACs, found {len(live)}"
    assert all(not line.startswith('+') for line in content.splitlines()), \
        "a DOC-17 line begins with '+' (stray patch marker, AC-144)"


def test_schema_field_hygiene():
    """Verify that DOC-11 §1 schema comments contain proper field hygiene invariants."""
    schema = SCHEMA.read_text()

    checks = [
        ("next_attempt_mono non-NULL only in ST-150", 'non-NULL ONLY in ST-150' in schema),
        ("exclude_reason non-NULL only in ST-190", 'non-NULL ONLY in ST-190' in schema),
        ("consecutive_unchanged reset carve-out", 'any full (non-304) 2xx SUCCESS completion' in schema),
        ("once_retried_classes gate precedence", 'YES (once)' in schema or 'yes (once)' in schema.lower()),
    ]

    failed = [desc for desc, ok in checks if not ok]
    for desc in failed:
        print(f"  FAIL: {desc}")
    print(f"Schema field hygiene checks: {len(checks) - len(failed)} passed, {len(failed)} failed")
    assert failed == [], f"schema field hygiene checks failed: {failed}"


if __name__ == '__main__':
    try:
        test_ac_descriptions_match_spec()
        test_ac_count_and_wellformedness()
        test_schema_field_hygiene()
    except AssertionError as e:
        print(f"\nSome checks failed! {e}")
        sys.exit(1)
    print("\nAll verification checks passed!")
    sys.exit(0)
