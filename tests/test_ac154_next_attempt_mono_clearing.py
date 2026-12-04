#!/usr/bin/env python3
"""Test that AC-154 DOC-07 §2 next_attempt_mono clearing carve-out is present in acceptance criteria."""
import sys
import re

def test_ac154_present():
    """Check that AC-154 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-154 entry
    assert re.search(r'AC-154:', content), "AC-154 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-154:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-154 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-154 description too short"
    
    print("PASS: AC-154 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac154_present()
    print("All checks passed!")
