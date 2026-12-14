#!/usr/bin/env bash
# Regression test for AC-036: per-Host unit accounting over `hosts.inflight`.
#
# The [DOC-11 §1] schema defines no `hosts.per_host_unit` column — the unit is
# an accounting concept over the `hosts.inflight` INT counter, acquired at
# [T-1] and released exactly once on the first transition out of
# {ST-110, ST-120} [R-051]. The former phantom-column wording ("non-NULL only
# in {ST-110, ST-120}", "cleared on every exit from ST-110/ST-120") must NOT
# reappear as the invariant; the Python twin
# (tests/test_ac036_perhost_unit_column.py) pins the same basis.
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERIFY="$root/verify_spec_test.md"
AC="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== AC-036: per-host unit accounting (hosts.inflight) regression test =="

# 1. Check verify_spec_test.md has AC-036 section
if grep -Fq "AC-036" "$VERIFY"; then
  note "PASS  verify_spec_test.md has AC-036 section"
else
  note "FAIL  verify_spec_test.md missing AC-036 section"
  fail=1
fi

# 2. The invariant must be stated over hosts.inflight: held only while a
#    fetch task is in-flight, released exactly once on the first transition
#    out of {ST-110, ST-120} [R-051].
if grep -q "hosts.inflight" "$VERIFY" && grep -q "released exactly once on the first transition out of {ST-110, ST-120}" "$VERIFY"; then
  note "PASS  verify_spec_test.md AC-036 states the hosts.inflight unit invariant"
else
  note "FAIL  verify_spec_test.md AC-036 missing hosts.inflight unit invariant"
  fail=1
fi

# 3. The phantom-column phrasing must not be affirmed anywhere in either file:
#    `hosts.per_host_unit` may appear only in the tombstone explanation
#    ("non-existent", "defines no such column", "formerly named").
for f in "$VERIFY" "$AC"; do
  bad=$(grep "hosts\.per_host_unit" "$f" | grep -vc "non-existent\|no such column\|formerly named")
  if [ "$bad" -eq 0 ]; then
    note "PASS  $(basename "$f") does not affirm a hosts.per_host_unit column"
  else
    note "FAIL  $(basename "$f") affirms phantom hosts.per_host_unit column ($bad line(s))"
    fail=1
  fi
done

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
