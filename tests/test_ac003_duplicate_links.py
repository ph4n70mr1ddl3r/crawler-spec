#!/usr/bin/env python3
"""Test that AC-003 DOC-00 duplicate link normalization is present in acceptance criteria."""
import sys
import re

def test_ac003_present():
    """Check that AC-003 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-003 entry
    assert re.search(r'AC-003:', content), "AC-003 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-003:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-003 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-003 description too short"
    
    print("PASS: AC-003 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac003_present()
    print("All checks passed!")
