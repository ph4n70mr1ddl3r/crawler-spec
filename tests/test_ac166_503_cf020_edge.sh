#!/usr/bin/env bash
# Regression test for AC-166: 5xx Retry-After claim contradicted [R-111]
# Tests that the 5xx row in DOC-09 §4 correctly handles Retry-After on 503
# and that the false claim about 5xx not carrying Retry-After is removed.

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERIFY="$root/verify_spec_test.md"
DOC09="$root/spec/10-fetching-spec.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-166: 5xx Retry-After claim contradiction regression test =="

# 1. Check verify_spec_test.md has AC-166 section
if grep -q "AC-166" "$VERIFY"; then
  note "PASS  verify_spec_test.md has AC-166 section"
else
  note "FAIL  verify_spec_test.md missing AC-166 section"
  fail=1
fi

# 2. Check the false claim is removed/ corrected
if grep -q "false rationale" "$VERIFY" && ! grep -q "5xx responses do not carry a .Retry-After. header per \[R-111\]" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-166 removes the false 5xx Retry-After claim"
else
  note "FAIL  verify_spec_test.md AC-166 false claim not properly removed"
  fail=1
fi

# 3. Check the 5xx row in DOC-09 §4 mentions Retry-After on 503
if grep -q '503' "$DOC09" && grep -q 'Retry-After' "$DOC09"; then
  note "PASS  DOC-09 §4 5xx row mentions 503 and Retry-After"
else
  note "FAIL  DOC-09 §4 5xx row missing 503 or Retry-After"
  fail=1
fi

# 4. Check the 5xx row mentions R-111 or DOC-13 §3
if grep -q 'R-111\|DOC-13 §3' "$DOC09"; then
  note "PASS  DOC-09 §4 5xx row mentions R-111/DOC-13 §3"
else
  note "FAIL  DOC-09 §4 5xx row missing R-111/DOC-13 §3"
  fail=1
fi

# 5. Check the verification table has the 503 Retry-After scenarios
if grep -q '503.*Retry-After' "$VERIFY" && grep -q 'ST-180.*ERR-006' "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-166 has 503 Retry-After verification table"
else
  note "FAIL  verify_spec_test.md AC-166 missing 503 Retry-After verification table"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
