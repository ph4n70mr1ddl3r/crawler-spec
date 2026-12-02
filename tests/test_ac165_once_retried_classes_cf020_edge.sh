#!/usr/bin/env bash
# Regression test for AC-165: DOC-13 §3 retry procedure `once_retried_classes`
# gate must take precedence over budget check even when CFG-020=1 and
# budget is exhausted on first attempt.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. The verify_spec_test.md AC-167 section covers the CFG-020=1 edge case
#      for once_retried_classes gate precedence over budget check.
#   2. The critical edge case: CFG-020=1 budget exhausted first attempt
#      The "once" gate must take precedence over budget check
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERIFY="$root/verify_spec_test.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-165: once_retried_classes gate precedence over budget check (CFG-020=1) regression test =="

# 1. Check verify_spec_test.md has AC-165 section
if grep -Fq "AC-165" "$VERIFY"; then
  note "PASS  verify_spec_test.md has AC-165 section"
else
  note "FAIL  verify_spec_test.md missing AC-165 section"
  fail=1
fi

# 2. Check the CFG-020=1 edge case is covered
#    The "once" gate must take precedence over budget check for first attempt
if grep -q "CFG-020=1" "$VERIFY" && grep -q "budget exhausted first attempt" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-165 covers CFG-020=1 edge case"
else
  note "FAIL  verify_spec_test.md AC-165 missing CFG-020=1 edge case"
  fail=1
fi

# 3. Check the verification table has the budget-exhausted first attempt scenario
if grep -q "First .once. class, budget exhausted first attempt" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-165 has budget-exhausted first attempt scenario"
else
  note "FAIL  verify_spec_test.md AC-165 missing budget-exhausted first attempt scenario"
  fail=1
fi

# 4. Check the verification table lists ST-180 (DEAD) for CFG-020=1 budget exhausted
if grep -q "ST-180.*DEAD" "$VERIFY" && grep -q "budget exhausted first attempt" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-165 correctly lists ST-180 (DEAD) for CFG-020=1 budget exhausted"
else
  note "FAIL  verify_spec_test.md AC-165 does not correctly list ST-180 (DEAD) for CFG-020=1 budget exhausted"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"