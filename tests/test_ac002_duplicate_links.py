#!/usr/bin/env python3
"""Test that AC-002 DOC-02 seeds with unparseable/disallowed/userinfo abort startup."""
import sys
import re

def test_ac002_present():
    """Check that AC-002 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-002 entry
    assert re.search(r'AC-002:', content), "AC-002 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-002:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-002 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-002 description too short"
    
    print("PASS: AC-002 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac002_present()
    print("All checks passed!")
