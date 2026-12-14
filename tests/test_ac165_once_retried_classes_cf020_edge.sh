#!/usr/bin/env bash
# Regression test for AC-165 retirement / AC-167 precedence edge.
#
# AC-165 was retired in DOC-17 (it duplicated AC-167 and falsely linked the
# [R-062] upsert landing to AC-052's urls_discovered_total partition).
# verify_spec_test.md's AC-165 section must therefore present itself as a
# RETIRED tombstone pointing at AC-167 — never as a live criterion — while
# retaining the CFG-020=1 first-attempt edge scenarios as evidence. The
# normative precedence itself is pinned by
# tests/test_once_retried_classes_precedence.sh (DOC-11 §1 column).
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERIFY="$root/verify_spec_test.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-165 retirement / AC-167 CFG-020=1 edge regression test =="

# 1. The AC-165 section must be marked RETIRED.
if grep -q "## AC-165: RETIRED" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-165 section is marked RETIRED"
else
  note "FAIL  verify_spec_test.md AC-165 section is not marked RETIRED"
  fail=1
fi

# 2. The tombstone must point at the surviving criterion AC-167.
if grep -q "surviving criterion is \*\*\[AC-167\]\*\*" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-165 tombstone points at AC-167"
else
  note "FAIL  verify_spec_test.md AC-165 tombstone does not point at AC-167"
  fail=1
fi

# 3. The CFG-020=1 edge scenarios are retained as AC-167 evidence.
if grep -q "CFG-020=1" "$VERIFY" && grep -q "budget exhausted first attempt" "$VERIFY"; then
  note "PASS  verify_spec_test.md retains CFG-020=1 budget-exhausted edge scenarios"
else
  note "FAIL  verify_spec_test.md missing CFG-020=1 edge scenarios"
  fail=1
fi

# 4. No present-tense "AC-165 extends/closes" claims may remain (the retired
#    criterion must not read as live anywhere in the file).
if grep -Eq "AC-165 (extends|closes)" "$VERIFY"; then
  note "FAIL  verify_spec_test.md still presents AC-165 as a live criterion"
  fail=1
else
  note "PASS  verify_spec_test.md has no live-criterion AC-165 claims"
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
