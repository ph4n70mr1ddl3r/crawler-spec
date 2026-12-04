#!/usr/bin/env python3
"""Test that AC-151 DOC-11 §1 next_attempt_mono column field hygiene is present in acceptance criteria."""
import sys
import re

def test_ac151_present():
    """Check that AC-151 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-151 entry
    assert re.search(r'AC-151:', content), "AC-151 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-151:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-151 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-151 description too short"
    
    print("PASS: AC-151 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac151_present()
    print("All checks passed!")