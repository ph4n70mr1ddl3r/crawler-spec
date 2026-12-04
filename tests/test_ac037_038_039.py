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

def test_ac038_present():
    """Check that AC-038 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-038 entry
    assert re.search(r'AC-038:', content), "AC-038 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-038:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-038 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-038 description too short"
    
    print("PASS: AC-038 present and complete in acceptance criteria")

def test_ac039_present():
    """Check that AC-039 is documented in the acceptance criteria file."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    # Check for AC-039 entry
    assert re.search(r'AC-039:', content), "AC-039 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-039:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-039 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-039 description too short"
    
    print("PASS: AC-039 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac037_present()
    test_ac038_present()
    test_ac039_present()
    print("All checks passed!")