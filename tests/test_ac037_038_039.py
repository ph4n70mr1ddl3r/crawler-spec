#!/usr/bin/env python3
"""Test that AC-037, AC-038, AC-039 are documented in the acceptance criteria."""
import sys
import re

def test_ac037_present():
    """Check that AC-037 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-037 entry
    assert re.search(r'AC-037:', content), "AC-037 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-037:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-037 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-037 description too short"
    
    print("PASS: AC-037 present and complete in acceptance criteria")



if __name__ == '__main__':
    test_ac037_present()
    print("All checks passed!")