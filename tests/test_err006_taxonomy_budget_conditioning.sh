#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-174):
#   The DOC-13 §1 error-taxonomy row for ERR-006 (HTTP_5XX) was blank
#   ("yes" with no Notes), omitting the entire budget-conditioned landing
#   contract that its sibling ERR-005 row (fixed in AC-173), ERR-001,
#   ERR-003, ERR-010 and ERR-018 all state, and that the normative
#   DOC-13 §3 procedure, the DOC-09 §4 5xx row [AC-106]/[AC-136]/[AC-138],
#   R-112 (ERR-006 is in the consecutive_failures increment set on either
#   landing) and R-111 (Retry-After on 429/503; 503 is a 5xx) mandate.
#   An implementer building the classifier against the taxonomy table
#   alone gets no statement that a budget-exhausted 5xx lands ST-180 with
#   last_error_class='ERR-006' and next_attempt_mono=NULL (rather than
#   re-arming a timer in ST-150, violating [AC-085]), no statement that
#   hosts.consecutive_failures is incremented on either landing [R-112],
#   and no statement that a 503 carrying Retry-After honors it [R-111]
#   (cf. tests/test_retry_after_503_consistency.sh).
#
# What this test checks (all must hold; the test fails if any does not):
#   1. DOC-13 §3 budget branch before the Retry-After (ST-150) branch. [anchor]
#   2. R-112 includes ERR-006 in the consecutive_failures increment set. [anchor]
#   3. R-111 honors Retry-After on 429/503 (503 is 5xx).                 [anchor]
#   4. The DOC-09 §4 5xx row is budget-conditioned, increments the host
#      counter on either landing, and honors Retry-After on 503.        [anchor]
#   5. The DOC-13 §1 ERR-006 row states the same full contract:
#      ST-150 when attempts < CFG-020, ST-180 with
#      last_error_class='ERR-006' and next_attempt_mono=NULL at
#      exhaustion, the consecutive_failures increment on either landing,
#      and Retry-After honoring on 503 per R-111.                        [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-006 taxonomy budget-conditioning regression test (AC-174) =="

# 1. normative anchor: DOC-13 §3 budget branch and separate Retry-After branch
if grep -Fq 'if attempts ≥ CFG-020' "$DOC13" \
   && grep -Fq 'if outcome is 429, or ERR-006 with http_status 503' "$DOC13"; then
  note "PASS  DOC-13 §3 has budget-exhaustion branch and separate Retry-After branch"
else
  note "FAIL  DOC-13 §3 anchors missing"
  fail=1
fi

# 2. normative anchor: R-112 increment set includes ERR-006
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'ERR-006'; then
  note "PASS  R-112 includes ERR-006 in consecutive_failures increment set"
else
  note "FAIL  R-112 no longer includes ERR-006"
  fail=1
fi

# 3. normative anchor: R-111 honors Retry-After on 429/503
if grep -Eq 'R-111:.*Retry-After.*429/503' "$DOC08"; then
  note "PASS  R-111 honors Retry-After on 429/503"
else
  note "FAIL  R-111 no longer states Retry-After on 429/503"
  fail=1
fi

# 4. sibling anchor: DOC-09 §4 5xx row is budget-conditioned with NULL timer,
#    increments on either landing, and honors Retry-After on 503
row5xx="$(grep -E '^\| 5xx \|' "$DOC09" || true)"
if printf '%s' "$row5xx" | grep -Fq 'attempts < CFG-020' \
   && printf '%s' "$row5xx" | grep -Fq 'next_attempt_mono=NULL' \
   && printf '%s' "$row5xx" | grep -Fq 'consecutive_failures' \
   && printf '%s' "$row5xx" | grep -Fq '503' \
   && printf '%s' "$row5xx" | grep -Fq 'Retry-After'; then
  note "PASS  DOC-09 §4 5xx row is budget-conditioned and honors Retry-After on 503"
else
  note "FAIL  DOC-09 §4 5xx row anchor missing"
  fail=1
fi

# 5. the fix: DOC-13 §1 ERR-006 row must carry the full conditioned contract
row="$(grep -E '^\| ERR-006 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-006 row states: $2"
  else
    note "FAIL  ERR-006 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-006 row not found in DOC-13 §1"
  fail=1
else
  check 'attempts < [CFG-020]'                            'ST-150 only when attempts < CFG-020'
  check 'ST-150'                                          'within-budget ST-150 landing'
  check 'ST-180'                                          'budget-exhausted ST-180 landing'
  check "last_error_class='ERR-006'"                      'last_error_class recorded on ST-180 landing'
  check 'next_attempt_mono=NULL'                          'next_attempt_mono=NULL at exhaustion'
  check 'consecutive_failures'                            'consecutive_failures increment'
  check '[R-112]'                                         'R-112 citation for the increment'
  check '503'                                             'Retry-After honoring scoped to 503 (a 5xx)'
  check 'Retry-After'                                     'Retry-After honoring on 503'
  check '[R-111]'                                         'R-111 citation for the 503 honoring'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
