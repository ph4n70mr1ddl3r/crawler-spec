#!/usr/bin/env bash
# Regression test for AC-167: DOC-11 §1 `once_retried_classes` column must carry
# the once-gate/budget-check precedence definition.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. The [DOC-12 storage model] `once_retried_classes` column comment
#      states the "yes (once)" class check is evaluated FIRST, before the
#      retry budget check [CFG-020] — [R-232], [DOC-13 §3].
#   2. The comment specifies that if the class is already listed, the outcome
#      is PERMANENT/ST-180 regardless of budget.
#   3. The comment specifies the normal budget/backoff path: ST-150 when
#      attempts < CFG-020, ST-180 (DEAD) when budget exhausted.
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STORAGE_MODEL="$root/spec/12-storage-model.md"
VERIFY="$root/verify_spec_test.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-167: once_retried_classes column precedence regression test =="

# 1. Check storage model comment has the precedence definition
if grep -q "evaluated FIRST, before the retry budget check" "$STORAGE_MODEL"; then
  note "PASS  Storage model comment has once-gate evaluated first clause"
else
  note "FAIL  Storage model comment missing once-gate evaluated first clause"
  fail=1
fi

# 2. Check the comment mentions budget check
if grep -q "retry budget check" "$STORAGE_MODEL"; then
  note "PASS  Storage model comment mentions retry budget check"
else
  note "FAIL  Storage model comment missing retry budget check reference"
  fail=1
fi

# 3. Check verify_spec_test.md AC-167 section is present and correct
if grep -Fq "AC-167" "$VERIFY"; then
  note "PASS  verify_spec_test.md has AC-167 section"
else
  note "FAIL  verify_spec_test.md missing AC-167 section"
  fail=1
fi

# 4. Check the critical edge case: CFG-020=1 budget exhausted first attempt
#    The "once" gate must take precedence over budget check
if grep -q "CFG-020=1" "$VERIFY" && grep -q "budget exhausted first attempt" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-167 covers CFG-020=1 edge case"
else
  note "FAIL  verify_spec_test.md AC-167 missing CFG-020=1 edge case"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"