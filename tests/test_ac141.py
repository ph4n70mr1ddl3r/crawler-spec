#!/usr/bin/env python3
"""Test that AC-141 DOC-04 FR-050 recrawl interval carve-outs is documented in acceptance criteria."""
import sys
import re

def test_ac141_present():
    """Check that AC-141 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-141 entry
    assert re.search(r'AC-141:', content), "AC-141 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-141:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-141 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-141 description too short"
    
    print("PASS: AC-141 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac141_present()
    print("All checks passed!")
