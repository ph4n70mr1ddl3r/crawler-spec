#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-175):
#   The DOC-13 §1 error-taxonomy row for ERR-002 (CONNECT_TIMEOUT /
#   CONN_REFUSED / NET_UNREACH) was blank ("yes" with no Notes), omitting
#   the entire budget-conditioned landing contract that its sibling
#   ERR-001, ERR-003, ERR-005, ERR-006, ERR-010 and ERR-018 rows all
#   state, and that the normative DOC-13 §3 procedure, DOC-09 §2
#   ("Timeout violations classify ERR-001 (DNS), ERR-002 (connect), ..."),
#   and R-112 (ERR-002 is in the consecutive_failures increment set on
#   either landing) mandate. ERR-002 is a plain retryable class — it is
#   NOT in the yes-once gate {ERR-003, ERR-013} [R-232], so every
#   occurrence follows the ordinary budget/backoff path [AC-095].
#   An implementer building the classifier against the taxonomy table
#   alone gets no statement that a budget-exhausted connect failure
#   lands ST-180 with last_error_class='ERR-002' and
#   next_attempt_mono=NULL (rather than re-arming a timer in ST-150,
#   violating [AC-085]), and no statement that
#   hosts.consecutive_failures is incremented on either landing [R-112].
#   (The ERR-002 row was already named in AC-173 as one of the rows
#   stating no landing action at all; ERR-006 was fixed in AC-174.)
#
# What this test checks (all must hold; the test fails if any does not):
#   1. DOC-13 §3 budget branch, and the yes-once gate naming only
#      ERR-003/ERR-013 (ERR-002 is not a once class).             [anchor]
#   2. R-112 includes ERR-002 in the consecutive_failures increment set. [anchor]
#   3. DOC-09 §2 classifies connect timeout violations as ERR-002. [anchor]
#   4. Sibling ERR-001 row is budget-conditioned.                  [anchor]
#   5. The DOC-13 §1 ERR-002 row states the same full contract:
#      ST-150 when attempts < CFG-020, ST-180 with
#      last_error_class='ERR-002' and next_attempt_mono=NULL at
#      exhaustion, and the consecutive_failures increment on either
#      landing.                                                   [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-002 taxonomy budget-conditioning regression test (AC-175) =="

# 1. normative anchor: DOC-13 §3 budget branch; yes-once gate is ERR-003/ERR-013 only
if grep -Fq 'if attempts ≥ CFG-020' "$DOC13" \
   && grep -Fq 'if outcome class ∈ {ERR-003, ERR-013}' "$DOC13"; then
  note "PASS  DOC-13 §3 has budget-exhaustion branch and yes-once gate limited to ERR-003/ERR-013"
else
  note "FAIL  DOC-13 §3 anchors missing"
  fail=1
fi

# 2. normative anchor: R-112 increment set includes ERR-002
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'ERR-002'; then
  note "PASS  R-112 includes ERR-002 in consecutive_failures increment set"
else
  note "FAIL  R-112 no longer includes ERR-002"
  fail=1
fi

# 3. normative anchor: DOC-09 §2 classifies connect timeouts as ERR-002
if grep -Fq 'Timeout violations classify ERR-001 (DNS), ERR-002 (connect)' "$DOC09"; then
  note "PASS  DOC-09 §2 classifies connect timeout violations as ERR-002"
else
  note "FAIL  DOC-09 §2 ERR-002 classification anchor missing"
  fail=1
fi

# 4. sibling anchor: DOC-13 §1 ERR-001 row is budget-conditioned with NULL timer
row001="$(grep -E '^\| ERR-001 \|' "$DOC13" || true)"
if printf '%s' "$row001" | grep -Fq 'attempts < [CFG-020]' \
   && printf '%s' "$row001" | grep -Fq 'next_attempt_mono=NULL' \
   && printf '%s' "$row001" | grep -Fq 'consecutive_failures'; then
  note "PASS  DOC-13 §1 ERR-001 sibling row is budget-conditioned"
else
  note "FAIL  DOC-13 §1 ERR-001 sibling anchor missing"
  fail=1
fi

# 5. the fix: DOC-13 §1 ERR-002 row must carry the full conditioned contract
row="$(grep -E '^\| ERR-002 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-002 row states: $2"
  else
    note "FAIL  ERR-002 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-002 row not found in DOC-13 §1"
  fail=1
else
  check 'attempts < [CFG-020]'                            'ST-150 only when attempts < CFG-020'
  check 'ST-150'                                          'within-budget ST-150 landing'
  check 'ST-180'                                          'budget-exhausted ST-180 landing'
  check "last_error_class='ERR-002'"                      'last_error_class recorded on ST-180 landing'
  check 'next_attempt_mono=NULL'                          'next_attempt_mono=NULL at exhaustion'
  check 'consecutive_failures'                            'consecutive_failures increment'
  check '[R-112]'                                         'R-112 citation for the increment'
  check '[CFG-012]'                                       'connect timeout timer [CFG-012]'
  check '[DOC-09 §2]'                                     'DOC-09 §2 classification citation'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
