#!/usr/bin/env python3
"""Test that AC-006 DOC-06 per-domain budget check is documented in acceptance criteria."""
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def test_ac006_present():
    """Check that AC-006 is documented in the acceptance criteria file."""
    with open(ROOT / 'spec' / '18-acceptance-criteria.md') as f:
        content = f.read()
    
    # Check for AC-006 entry
    assert re.search(r'AC-006:', content), "AC-006 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-006:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-006 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-006 description too short"
    
    # Verify key elements of AC-006
    ac_text = ac_section.group(0)
    assert 'CFG-005' in ac_text, "AC-006 must mention CFG-005 (global cap)"
    assert 'CFG-006' in ac_text, "AC-006 must mention CFG-006 (per-domain cap)"
    assert 'CAP_REACHED' in ac_text, "AC-006 must mention CAP_REACHED"
    assert 'enqueue-time' in ac_text.lower(), "AC-006 must mention enqueue-time check"
    assert 'dispatch-time' in ac_text.lower(), "AC-006 must mention dispatch-time gate"
    
    print("PASS: AC-006 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac006_present()
    print("All checks passed!")
