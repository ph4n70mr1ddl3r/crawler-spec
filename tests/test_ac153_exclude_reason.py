#!/usr/bin/env python3
"""Test that AC-153 DOC-11 §1 urls.exclude_reason column field hygiene is present in acceptance criteria."""
import sys
import re

def test_ac153_present():
    """Check that AC-153 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-153 entry
    assert re.search(r'AC-153:', content), "AC-153 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-153:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-153 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-153 description too short"
    
    print("PASS: AC-153 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac153_present()
    print("All checks passed!")
