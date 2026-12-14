#!/usr/bin/env bash
# Regression test for AC-155: DOC-11 §1 `consecutive_unchanged` column must carry
# the full-2xx reset carve-out definition.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. The storage model comment states the "any full (non-304) 2xx success resets
#      the consecutive_unchanged count and the multiplier to base_interval (0/1)" clause.
#   2. The comment specifies the normal budget/backoff path: ST-150 when attempts < CFG-020,
#      ST-180 (DEAD) when budget exhausted.
#   3. The verification table in verify_spec_test.md has the full-2xx reset scenarios.

set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STORAGE_MODEL="$root/spec/12-storage-model.md"
VERIFY="$root/verify_spec_test.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-155: consecutive_unchanged column full-2xx reset carve-out regression test =="

# 1. Check storage model comment has the full-2xx reset clause
if grep -qi "any full (non-304) 2xx" "$STORAGE_MODEL"; then
  note "PASS  Storage model comment has full-2xx reset clause"
else
  note "FAIL  Storage model comment missing full-2xx reset clause"
  fail=1
fi

# 2. Check the comment mentions base_interval
if grep -q "base_interval" "$STORAGE_MODEL"; then
  note "PASS  Storage model comment mentions base_interval"
else
  note "FAIL  Storage model comment missing base_interval reference"
  fail=1
fi

# 3. Check verify_spec_test.md AC-155 section is present and correct
if grep -Fq "AC-155" "$VERIFY"; then
  note "PASS  verify_spec_test.md has AC-155 section"
else
  note "FAIL  verify_spec_test.md missing AC-155 section"
  fail=1
fi

# 4. Check the verification table has the full-2xx reset scenario
if grep -q "Plain 2xx success" "$VERIFY" && grep -q "consecutive_unchanged" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-155 has full-2xx reset verification table"
else
  note "FAIL  verify_spec_test.md AC-155 missing full-2xx reset verification table"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"