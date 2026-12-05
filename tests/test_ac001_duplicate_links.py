#!/usr/bin/env python3
"""Test that AC-001 DOC-06 §2 normalization field hygiene is present in acceptance criteria."""
import sys
import re

def test_ac001_present():
    """Check that AC-001 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-001 entry
    assert re.search(r'AC-001:', content), "AC-001 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-001:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-001 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-001 description too short"
    
    print("PASS: AC-001 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac001_present()
    print("All checks passed!")