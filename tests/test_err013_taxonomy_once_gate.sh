#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-177):
#   The DOC-13 §1 error-taxonomy row for ERR-013 (DECODE_FAILED) was a
#   bare "[R-140]" — no landing action at all. ERR-013 is one of only
#   two "yes (once)" classes (with ERR-003 [R-232]); its sibling
#   ERR-003 row states the full yes-once contract, and the normative
#   DOC-13 §3 procedure, R-140 ("unknown encodings ⇒ ERR-013
#   (retryable once, then permanent)"), and R-112 (ERR-013 is in the
#   consecutive_failures increment set for RETRYABLE outcomes, while
#   every PERMANENT outcome leaves it unchanged) all mandate:
#     * the once-gate is evaluated FIRST, before the [CFG-020] budget
#       check [§3], [R-232];
#     * first occurrence: append ERR-013 to
#       urls.once_retried_classes, fall through to the budget check —
#       ST-150 with a backoff next_attempt_mono when
#       attempts < [CFG-020], ST-180 with next_attempt_mono=NULL at
#       budget exhaustion [§3], [AC-085];
#     * second occurrence in the same attempt cycle: PERMANENT/ST-180
#       with last_error_class='ERR-013' even below budget [AC-095],
#       and (as a PERMANENT outcome) no consecutive_failures increment
#       [R-112];
#     * a decoded-size overflow of [CFG-016] stays ERR-007 [R-310],
#       not ERR-013.
#   An implementer building the classifier against the taxonomy table
#   alone gets none of this: a budget-only implementation re-arms a
#   second ERR-013 in ST-150 (violating [R-232]/[AC-095]) or arms a
#   timer on a DEAD record at budget exhaustion (violating [AC-085]),
#   and may either skip the [R-112] increment on the budget-exhausted
#   first-occurrence landing or wrongly increment it for the second,
#   PERMANENT occurrence.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. DOC-13 §3 budget branch and yes-once gate {ERR-003, ERR-013},
#      gate evaluated before the budget check.                    [anchor]
#   2. R-112 includes ERR-013 in the RETRYABLE increment set, and
#      every PERMANENT outcome leaves the counter unchanged.       [anchor]
#   3. R-140 classifies unknown Content-Encodings as ERR-013,
#      retryable once, then permanent.                             [anchor]
#   4. Sibling ERR-003 row carries the yes-once contract.          [anchor]
#   5. The DOC-13 §1 ERR-013 row states the same full contract:
#      producer [R-140], once-gate precedence, append + ST-150 /
#      budget-exhausted ST-180 landings, second-occurrence PERMANENT
#      landing even below budget, consecutive_failures conditioned
#      on RETRYABLE vs PERMANENT, and the ERR-007/[R-310] carve-out. [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-013 taxonomy once-gate regression test (AC-177) =="

# 1. normative anchor: DOC-13 §3 budget branch; yes-once gate; gate first
if grep -Fq 'if outcome class ∈ {ERR-003, ERR-013}' "$DOC13" \
   && grep -Fq 'if attempts ≥ CFG-020' "$DOC13" \
   && grep -Fq 'evaluated before the [CFG-020] budget' "$DOC13"; then
  note "PASS  DOC-13 §3 has yes-once gate (ERR-003/ERR-013) before the budget branch"
else
  note "FAIL  DOC-13 §3 once-gate/budget anchors missing"
  fail=1
fi

# 2. normative anchor: R-112 increment set includes ERR-013; PERMANENT excluded
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'ERR-013' \
   && printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 includes ERR-013 (RETRYABLE) and excludes PERMANENT outcomes"
else
  note "FAIL  R-112 anchor for ERR-013/PERMANENT exclusion missing"
  fail=1
fi

# 3. normative anchor: R-140 unknown encodings => ERR-013 retryable once
if grep -Fq 'unknown encodings ⇒ ERR-013 (retryable once, then permanent)' "$DOC09"; then
  note "PASS  R-140 classifies unknown Content-Encodings as ERR-013 (once, then permanent)"
else
  note "FAIL  R-140 ERR-013 anchor missing"
  fail=1
fi

# 4. sibling anchor: DOC-13 §1 ERR-003 row carries the yes-once contract
row003="$(grep -E '^\| ERR-003 \|' "$DOC13" || true)"
if printf '%s' "$row003" | grep -Fq 'once_retried_classes' \
   && printf '%s' "$row003" | grep -Fq 'second occurrence is PERMANENT/ST-180'; then
  note "PASS  DOC-13 §1 ERR-003 sibling row is yes-once-conditioned"
else
  note "FAIL  DOC-13 §1 ERR-003 sibling anchor missing"
  fail=1
fi

# 5. the fix: DOC-13 §1 ERR-013 row must carry the full once-gate contract
row="$(grep -E '^\| ERR-013 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-013 row states: $2"
  else
    note "FAIL  ERR-013 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-013 row not found in DOC-13 §1"
  fail=1
else
  check 'unknown encodings ⇒ ERR-013'                       'R-140 producer: unknown encodings => ERR-013'
  check '[R-140]'                                           'R-140 citation'
  check 'evaluated first, before the budget check'          'once-gate precedence over the budget check'
  check 'appends ERR-013 to `urls.once_retried_classes`'    'first occurrence appends to once_retried_classes'
  check 'attempts < [CFG-020]'                              'ST-150 only when attempts < CFG-020'
  check 'ST-150'                                            'within-budget ST-150 landing'
  check 'ST-180'                                            'budget-exhausted / second-occurrence ST-180 landing'
  check "last_error_class='ERR-013'"                        'last_error_class recorded on ST-180 landings'
  check 'next_attempt_mono=NULL'                            'next_attempt_mono=NULL at exhaustion / PERMANENT landing'
  check 'second occurrence'                                 'second-occurrence PERMANENT conversion'
  check 'even below budget'                                 'PERMANENT landing regardless of remaining budget'
  check '[AC-095]'                                          'AC-095 citation for the once-gate landing'
  check 'consecutive_failures'                              'consecutive_failures increment conditioning'
  check 'not for the second occurrence converted to PERMANENT' 'no increment for the PERMANENT conversion [R-112]'
  check '[R-112]'                                           'R-112 citation for the increment conditioning'
  check 'remains ERR-007 [R-310], not ERR-013'              'decoded-size overflow carve-out to ERR-007 [R-310]'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
