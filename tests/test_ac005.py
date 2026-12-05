#!/usr/bin/env python3
"""Test that AC-005 PREFIX_LIST scope mode is documented in the acceptance criteria."""
import sys
import re

def test_ac005_present():
    """Check that AC-005 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-005 entry
    assert re.search(r'AC-005:', content), "AC-005 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-005:.*?(?=\n- AC-|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-005 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-005 description too short"
    
    # Verify key elements of AC-005
    ac_text = ac_section.group(0)
    assert 'scope_mode=PREFIX_LIST' in ac_text, "AC-005 must mention scope_mode=PREFIX_LIST"
    assert 'exit code' in ac_text.lower() or 'exit_code' in ac_text.lower(), "AC-005 must mention exit code"
    assert '[V-4]' in ac_text, "AC-005 must mention V-4 validation rule"
    
    print("PASS: AC-005 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac005_present()
    print("All checks passed!")