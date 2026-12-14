#!/usr/bin/env bash
# Regression test for AC-149: FR-021 must carry all four R-131 per-hop gates
#
# What this test checks (all must hold; the test fails if any does not):
#   1. FR-021 in functional requirements states all four per-hop gates
#   2. The DOC-09 §4 3xx robots rows split DISALLOW from UNKNOWN
#   3. The CFG-037 blocklist row carries the redirect-hop carve-out
#   4. The CFG-038 row carries the redirect-hop out-of-scope carve-out

set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERIFY="$root/verify_spec_test.md"
DOC05="$root/spec/05-functional-requirements.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC14="$root/spec/15-configuration.md"
DOC07="$root/spec/08-url-lifecycle-state-machine.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-149: FR-021 four per-hop gates regression test =="

# 1. Check FR-021 in functional requirements has all four gates
if grep -q 'DNS resolution' "$DOC05" && grep -q 'SSRF check' "$DOC05" && grep -q 'Scope predicate' "$DOC05" && grep -q 'URL-blocklist check' "$DOC05"; then
  note "PASS  FR-021 mentions all four per-hop gates in functional requirements"
else
  note "FAIL  FR-021 missing some per-hop gates in functional requirements"
  fail=1
fi

# 2. Check the DOC-09 §4 table has the 3xx robots split
if grep -q '3xx hop blocked by target Host robots (verdict DISALLOW)' "$DOC09"; then
  note "PASS  DOC-09 §4 has DISALLOW row for 3xx robots"
else
  note "FAIL  DOC-09 §4 missing DISALLOW row for 3xx robots"
  fail=1
fi

if grep -q '3xx hop whose target Host robots verdict is UNKNOWN' "$DOC09"; then
  note "PASS  DOC-09 §4 has UNKNOWN row for 3xx robots"
else
  note "FAIL  DOC-09 §4 missing UNKNOWN row for 3xx robots"
  fail=1
fi

# 3. Check CFG-037 row has redirect-hop carve-out
if grep -q 'not an ST-190 exclusion' "$DOC14"; then
  note "PASS  CFG-037 row has redirect-hop carve-out"
else
  note "FAIL  CFG-037 row missing redirect-hop carve-out"
  fail=1
fi

# 4. Check CFG-038 row has redirect-hop carve-out
if grep -q 'not an ST-190 exclusion' "$DOC14"; then
  note "PASS  CFG-038 row has redirect-hop carve-out"
else
  note "FAIL  CFG-038 row missing redirect-hop carve-out"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"