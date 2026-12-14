#!/usr/bin/env python3
"""Test that AC-085 DOC-12 §1 next_attempt_mono field hygiene invariant is present in acceptance criteria."""
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def test_ac085_present():
    """Check that AC-085 is documented in the acceptance criteria file."""
    with open(ROOT / 'spec' / '18-acceptance-criteria.md') as f:
        content = f.read()
    
    # Check for AC-085 entry
    assert re.search(r'AC-085:', content), "AC-085 not found in acceptance criteria"
    
    # Verify it has a proper description (not just a heading)
    ac_section = re.search(r'- AC-085:.*?(?=\n- AC-|\n--|$)', content, re.DOTALL)
    assert ac_section is not None, "AC-085 section is incomplete"
    assert len(ac_section.group(0)) > 50, "AC-085 description too short"
    
    print("PASS: AC-085 present and complete in acceptance criteria")

if __name__ == '__main__':
    test_ac085_present()
    print("All checks passed!")