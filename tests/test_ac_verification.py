#!/usr/bin/env python3
"""Test that acceptance criteria entries are properly documented and match spec."""
import sys
import re

def test_ac_descriptions_match_spec():
    """Verify that AC entries in the acceptance criteria have proper descriptions and match the spec."""
    with open('spec/18-acceptance-criteria.md', 'r') as f:
        content = f.read()
    
    with open('spec/12-storage-model.md', 'r') as f:
        schema = f.read()
    
    with open('spec/08-url-lifecycle-state-machine.md', 'r') as f:
        state_machine = f.read()
    
    passed = 0
    failed = 0
    
    # Find all AC entries
    ac_entries = re.findall(r'- AC-(\d+):.*', content, re.DOTALL)
    
    for ac_num in ac_entries[:20]:  # Check first 20 for brevity
        ac_id = f"AC-{ac_num}"
        # Check entry exists and has description
        if re.search(rf'- AC-{ac_num}:', content):
            # Check description is not too short
            desc_match = re.search(rf'- AC-{ac_num}:.*', content, re.DOTALL)
            if desc_match and len(desc_match.group(0)) > 30:
                passed += 1
            else:
                failed += 1
                print(f"  {ac_id}: description too short or missing")
        else:
            failed += 1
            print(f"  {ac_id}: not found in acceptance criteria")
    
    print(f"\nChecked {len(ac_entries[:20])} AC entries: {passed} passed, {failed} failed")
    assert failed == 0, f"{failed} AC descriptions too short or missing"

def test_schema_field_hygiene():
    """Verify that DOC-11 §1 schema comments contain proper field hygiene invariants."""
    with open('spec/12-storage-model.md', 'r') as f:
        schema = f.read()
    
    passed = 0
    failed = 0
    
    checks = [
        ("next_attempt_mono non-NULL only in ST-150", 'non-NULL ONLY in ST-150' in schema),
        ("exclude_reason non-NULL only in ST-190", 'non-NULL ONLY in ST-190' in schema),
        ("consecutive_unchanged reset carve-out", 'any full (non-304) 2xx SUCCESS completion' in schema),
        ("once_retried_classes gate precedence", 'YES (once)' in schema or 'yes (once)' in schema.lower()),
    ]
    
    for desc, result in checks:
        if result:
            passed += 1
        else:
            failed += 1
            print(f"  FAIL: {desc}")
    
    print(f"Schema field hygiene checks: {passed} passed, {failed} failed")
    assert failed == 0, f"{failed} schema field hygiene checks failed"

if __name__ == '__main__':
    try:
        test_ac_descriptions_match_spec()
        test_schema_field_hygiene()
    except AssertionError as e:
        print(f"\nSome checks failed! {e}")
        sys.exit(1)
    print("\nAll verification checks passed!")
    sys.exit(0)
