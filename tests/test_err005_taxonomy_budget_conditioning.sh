#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-173):
#   The DOC-13 §1 error-taxonomy row for ERR-005 (HTTP_429) stated only
#   "honor Retry-After [R-111]" with Retryable = "yes" — no retry-budget
#   conditioning. That contradicts the normative DOC-13 §3 procedure, where
#   `if Retry-After present` sits in the `else` (ST-150) branch only: at
#   `attempts >= CFG-020` the outcome lands ST-180 with
#   `error_class := class` and no timer. It also contradicts the sibling
#   taxonomy rows (ERR-001/ERR-003/ERR-010/ERR-018, all budget-conditioned),
#   the DOC-09 §4 429 row [AC-106]/[AC-136]/[AC-138], and R-112 (ERR-005 is
#   in the consecutive_failures increment set on either landing).
#   A literal reading of the former row re-arms a (Retry-After-derived) timer
#   on a budget-exhausted record, stranding it in ST-150 with
#   `attempts >= CFG-020` and violating the "non-NULL next_attempt_mono only
#   in ST-150" invariant [AC-085].
#
# What this test checks (all must hold; the test fails if any does not):
#   1. DOC-13 §3 applies Retry-After only on the ST-150 (else) branch and
#      lands ST-180 with error_class := class at budget exhaustion. [anchor]
#   2. R-112 includes ERR-005 in the consecutive_failures increment set. [anchor]
#   3. The DOC-09 §4 429 row is budget-conditioned.                    [anchor]
#   4. The DOC-13 §1 ERR-005 row states the budget-conditioned landing:
#      ST-150 when attempts < CFG-020 (Retry-After honored), ST-180 with
#      last_error_class ERR-005 and next_attempt_mono=NULL at exhaustion,
#      and the consecutive_failures increment on either landing.      [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-005 taxonomy budget-conditioning regression test (AC-173) =="

# 1. normative anchor: DOC-13 §3 budget branch before the Retry-After branch
if grep -Fq 'if attempts ≥ CFG-020' "$DOC13" \
   && grep -Fq 'if outcome is 429, or ERR-006 with http_status 503' "$DOC13"; then
  note "PASS  DOC-13 §3 has budget-exhaustion branch and separate Retry-After branch"
else
  note "FAIL  DOC-13 §3 anchors missing"
  fail=1
fi

# 2. normative anchor: R-112 increment set includes ERR-005
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'ERR-005'; then
  note "PASS  R-112 includes ERR-005 in consecutive_failures increment set"
else
  note "FAIL  R-112 no longer includes ERR-005"
  fail=1
fi

# 3. sibling anchor: DOC-09 §4 429 row is budget-conditioned with NULL timer
row429="$(grep -E '^\| 429 \|' "$DOC09" || true)"
if printf '%s' "$row429" | grep -Fq 'attempts < CFG-020' \
   && printf '%s' "$row429" | grep -Fq 'next_attempt_mono=NULL'; then
  note "PASS  DOC-09 §4 429 row is budget-conditioned"
else
  note "FAIL  DOC-09 §4 429 row anchor missing"
  fail=1
fi

# 4. the fix: DOC-13 §1 ERR-005 row must carry the full conditioned contract
row="$(grep -E '^\| ERR-005 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-005 row states: $2"
  else
    note "FAIL  ERR-005 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-005 row not found in DOC-13 §1"
  fail=1
else
  check 'Retry-After'                                     'Retry-After honoring'
  check 'attempts < [CFG-020]'                            'ST-150 only when attempts < CFG-020'
  check 'ST-150'                                          'within-budget ST-150 landing'
  check 'ST-180'                                          'budget-exhausted ST-180 landing'
  check "last_error_class='ERR-005'"                      'last_error_class recorded on ST-180 landing'
  check 'next_attempt_mono=NULL'                          'next_attempt_mono=NULL at exhaustion'
  check 'consecutive_failures'                            'consecutive_failures increment'
  check '[R-112]'                                         'R-112 citation for the increment'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
