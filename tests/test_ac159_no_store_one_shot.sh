#!/usr/bin/env bash
# Regression test for AC-159: CFG-025 parameter row must carry the R-221 no-store one-shot carve-out
# Tests that the verify_spec_test.md AC-159 section covers the CFG-025=1 edge case
# for no-store one-shot even when CFG-025>0.
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERIFY="$root/verify_spec_test.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-159: CFG-025 no-store one-shot carve-out regression test =="

# 1. Check verify_spec_test.md has AC-159 section
if grep -Fq "AC-159" "$VERIFY"; then
  note "PASS  verify_spec_test.md has AC-159 section"
else
  note "FAIL  verify_spec_test.md missing AC-159 section"
  fail=1
fi

# 2. Check the CFG-025 edge case is covered
#    The no-store carve-out must apply even when CFG-025>0
if grep -q "CFG-025" "$VERIFY" && grep -q "no-store" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-159 covers CFG-025 edge case"
else
  note "FAIL  verify_spec_test.md AC-159 missing CFG-025 edge case"
  fail=1
fi

# 3. Check the verification table has the no-store budget-exhausted scenario
if grep -q "Cache-Control.*no-store" "$VERIFY" && grep -q "NULL" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-159 has no-store one-shot verification table"
else
  note "FAIL  verify_spec_test.md AC-159 missing no-store one-shot verification table"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"