#!/usr/bin/env python3
"""Test that AC-167 DOC-11 §1 once_retried_classes column precedence definition is present in acceptance criteria."""
import sys
import re

def test_ac167_present():
    """Check that AC-167 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-167 entry
    assert re.search(r'AC-167:', content), "AC-167 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-167:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-167 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-167 description too short"
    
    print("PASS: AC-167 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac167_present()
    print("All checks passed!")