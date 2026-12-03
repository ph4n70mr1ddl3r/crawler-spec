#!/usr/bin/env python3
"""Test that AC-036 DOC-07 §1 per-host unit column field hygiene is present in acceptance criteria."""
import sys
import re

def test_ac036_present():
    """Check that AC-036 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-036 entry
    assert re.search(r'AC-036:', content), "AC-036 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-036:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-036 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-036 description too short"
    
    print("PASS: AC-036 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac036_present()
    print("All checks passed!")