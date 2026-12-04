#!/usr/bin/env python3
"""Test that AC-152 DOC-13 §1 ERR-007 taxonomy row field hygiene is present in acceptance criteria."""
import sys
import re

def test_ac152_present():
    """Check that AC-152 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-152 entry
    assert re.search(r'AC-152:', content), "AC-152 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-152:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-152 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-152 description too short"
    
    print("PASS: AC-152 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac152_present()
    print("All checks passed!")
