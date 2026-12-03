#!/usr/bin/env bash
# Regression test for AC-036: per-host unit column field hygiene
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERIFY="$root/verify_spec_test.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-036: per-host unit column field hygiene regression test =="

# 1. Check verify_spec_test.md has AC-036 section
if grep -Fq "AC-036" "$VERIFY"; then
  note "PASS  verify_spec_test.md has AC-036 section"
else
  note "FAIL  verify_spec_test.md missing AC-036 section"
  fail=1
fi

# 2. Check the per-host unit field-hygiene invariant is described
if grep -q "non-NULL only in.*ST-110.*ST-120" "$VERIFY" && grep -q "cleared on every exit from ST-110/ST-120" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-036 describes per-host unit field hygiene invariant"
else
  note "FAIL  verify_spec_test.md AC-036 missing field hygiene invariant description"
  fail=1
fi

# 3. Check the unit column must not survive outside in-flight states
if grep -q "non-NULL only in.*ST-110.*ST-120" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-036 states unit column non-NULL only in in-flight states"
else
  note "FAIL  verify_spec_test.md AC-036 missing non-NULL only in in-flight states clause"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"