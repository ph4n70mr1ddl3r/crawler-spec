#!/usr/bin/env python3
"""Test that AC-158 DOC-11 §1 hosts.consecutive_failures column hygiene is present in acceptance criteria."""
import sys
import re

def test_ac158_present():
    """Check that AC-158 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-158 entry
    assert re.search(r'AC-158:', content), "AC-158 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-158:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-158 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-158 description too short"
    
    print("PASS: AC-158 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac158_present()
    print("All checks passed!")
