#!/usr/bin/env python3
"""Test that AC-007 DOC-06 per-domain budget check enqueue/exclude is present in acceptance criteria."""
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def test_ac007_present():
    """Check that AC-007 is documented in the acceptance criteria file."""
    with open(ROOT / 'spec' / '18-acceptance-criteria.md') as f:
        content = f.read()
    
    # Check for AC-007 entry
    assert re.search(r'AC-007:', content), "AC-007 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-007:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-007 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-007 description too short"
    
    # Verify key elements of AC-007
    ac_text = ac_section.group(0)
    assert 'CFG-006' in ac_text, "AC-007 must mention CFG-006 (per-domain cap)"
    assert 'CFG-005' in ac_text, "AC-007 must mention CFG-005 (global cap)"
    assert 'CAP_REACHED' in ac_text, "AC-007 must mention CAP_REACHED"
    assert 'enqueue-time' in ac_text.lower(), "AC-007 must mention enqueue-time check"
    assert 'dispatch-time' in ac_text.lower(), "AC-007 must mention dispatch-time gate"
    assert 'per-domain' in ac_text.lower(), "AC-007 must mention per-domain check"
    assert 'ST-100' in ac_text, "AC-007 must mention ST-100 state"
    
    print("PASS: AC-007 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac007_present()
    print("All checks passed!")