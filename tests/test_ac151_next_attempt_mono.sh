#!/usr/bin/env bash
# Regression test for AC-151: urls.next_attempt_mono column field hygiene
# Tests that verify_spec_test.md has the AC-151 section covering the field-hygiene invariant
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERIFY="$root/verify_spec_test.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-151: urls.next_attempt_mono column field hygiene regression test =="

# 1. Check verify_spec_test.md has AC-151 section
if grep -Fq "AC-151" "$VERIFY"; then
  note "PASS  verify_spec_test.md has AC-151 section"
else
  note "FAIL  verify_spec_test.md missing AC-151 section"
  fail=1
fi

# 2. Check the field-hygiene invariant is described
#    The column is non-NULL only in ST-150, and budget-exhausted ST-180 carries NULL
if grep -q "non-NULL only in ST-150" "$VERIFY" && grep -q "next_attempt_mono" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-151 describes field-hygiene invariant"
else
  note "FAIL  verify_spec_test.md AC-151 missing field-hygiene invariant description"
  fail=1
fi

# 3. Check the verification table mentions NULL on budget-exhausted path
if grep -q "budget-exhausted.*NULL" "$VERIFY" || grep -q "budget exhausted.*NULL" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-151 has NULL budget-exhausted verification"
else
  note "FAIL  verify_spec_test.md AC-151 missing NULL budget-exhausted verification"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"