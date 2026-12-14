#!/usr/bin/env python3
"""Regression: AC-036 must state the per-Host unit invariant over
`hosts.inflight`, not over a `hosts.per_host_unit` column — the [DOC-11 §1]
schema defines no such column (the unit is an accounting concept over the
`hosts.inflight` INT counter, acquired/released by [T-1]/[T-2]/[T-5]).
The criterion formerly named the phantom column as "non-NULL only in
{ST-110, ST-120}", which no schema row can satisfy.
"""
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def test_ac036_present():
    """Check that AC-036 is documented in the acceptance criteria file."""
    content = (ROOT / 'spec' / '18-acceptance-criteria.md').read_text()
    
    # Check for AC-036 entry
    assert re.search(r'AC-036:', content), "AC-036 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-036:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-036 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-036 description too short"
    
    # Phantom-column regression: the invariant must be stated over
    # hosts.inflight; `per_host_unit` may appear only in the tombstone
    # explanation, never as "[DOC-07 §1] `hosts.per_host_unit` column".
    assert "§1] `hosts.per_host_unit` column" not in content and \
        '"non-NULL only in {ST-110, ST-120}" — a per-Host unit must not survive' not in content, \
        "AC-036 must state the invariant over hosts.inflight, not the phantom column"
    assert "`hosts.inflight`" in ac_section.group(0), \
        "AC-036 must state the unit invariant over the hosts.inflight counter"
    schema = (ROOT / 'spec' / '12-storage-model.md').read_text()
    assert re.search(r'^\s+inflight\s+INT', schema, re.M), \
        "DOC-11 §1 must define the hosts.inflight INT counter the unit is accounted over"

    # The verify-side mirror (formerly the .sh twin of this test): the
    # verify_spec_test.md AC-036 material must state the same invariant,
    # and neither file may affirm the phantom column outside its tombstone
    # explanation.
    verify = (ROOT / 'verify_spec_test.md').read_text()
    assert "AC-036" in verify, "verify_spec_test.md missing AC-036 section"
    assert "hosts.inflight" in verify and \
        "released exactly once on the first transition out of {ST-110, ST-120}" in verify, \
        "verify AC-036 must state the hosts.inflight unit invariant"
    for name, text in (("verify_spec_test.md", verify),
                       ("18-acceptance-criteria.md", content)):
        bad = [ln for ln in text.splitlines()
               if "hosts.per_host_unit" in ln
               and not re.search(r"non-existent|no such column|formerly named", ln)]
        assert not bad, f"{name} affirms phantom hosts.per_host_unit column: {bad}"

    print("PASS: AC-036 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac036_present()
    print("All checks passed!")