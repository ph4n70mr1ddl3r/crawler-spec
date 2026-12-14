#!/usr/bin/env python3
"""Test that AC-004 DOC-06 scope_mode=SEED_DOMAINS is documented in acceptance criteria."""
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def test_ac004_present():
    """Check that AC-004 is documented in the acceptance criteria file."""
    with open(ROOT / 'spec' / '18-acceptance-criteria.md') as f:
        content = f.read()
    
    # Check for AC-004 entry
    assert re.search(r'AC-004:', content), "AC-004 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-004:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-004 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-004 description too short"
    
    # Verify key elements of AC-004
    ac_text = ac_section.group(0)
    assert '[CFG-002]=SEED_DOMAINS' in ac_text, "AC-004 must mention [CFG-002]=SEED_DOMAINS"
    assert 'IN_SCOPE' in ac_text, "AC-004 must mention IN_SCOPE"
    assert 'OUT_OF_SCOPE' in ac_text, "AC-004 must mention OUT_OF_SCOPE"
    
    print("PASS: AC-004 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac004_present()
    print("All checks passed!")
