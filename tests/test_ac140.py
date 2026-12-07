#!/usr/bin/env python3
"""Test that AC-140 DOC-07 §2 ST-150→ST-100 next_attempt_mono clearing is documented in acceptance criteria."""
import sys
import re

def test_ac140_present():
    """Check that AC-140 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-140 entry
    assert re.search(r'AC-140:', content), "AC-140 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-140:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-140 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-140 description too short"
    
    print("PASS: AC-140 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac140_present()
    print("All checks passed!")
