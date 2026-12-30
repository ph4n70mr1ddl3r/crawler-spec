#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-174):
#   The DOC-13 §1 error-taxonomy row for ERR-016 (HEADER_TOO_LARGE) was a
#   bare "response header block exceeds 64 KiB [DOC-16 §3]" — no landing
#   action at all. The normative classification in DOC-09 §4, the
#   resource cap in DOC-16 §3, and AC-063 all mandate:
#     * producer: a response header block exceeding the fixed 64 KiB
#       cap is rejected beyond the cap [DOC-16 §3], [DOC-09 §4];
#     * landing: outcome PERMANENT -> ST-180 immediately with
#       urls.last_error_class='ERR-016' and urls.next_attempt_mono=NULL,
#       no retry [§3], [AC-063];
#     * disposition: no payload is persisted and no fetch worker is
#       held [DOC-09 §4], [AC-063];
#     * counter: consecutive_failures is left unchanged — ERR-016 is
#       absent from the RETRYABLE increment set and every PERMANENT
#       outcome leaves it unchanged [R-112].
#   An implementer building the classifier against the taxonomy table
#   alone gets none of this: a retry-keyed implementation re-arms a
#   backoff timer on an oversized-header record (violating the
#   PERMANENT landing of [§3]/[AC-063] and the "non-NULL
#   next_attempt_mono only in ST-150" invariant [AC-085]), or persists
#   a partial payload / holds a fetch worker for the rejected response
#   [DOC-09 §4], or keys the [R-112] increment on the failure alone and
#   wrongly increments consecutive_failures for a PERMANENT outcome.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [DOC-16 §3] fixed 64 KiB header-size cap, reject beyond.  [anchor]
#   2. [DOC-09 §4] Header block > 64 KiB row: permanent, ST-180,
#      ERR-016, no payload persisted, no fetch worker held.     [anchor]
#   3. [AC-063] PERMANENT/ERR-016/ST-180 with the same disposition. [anchor]
#   4. [§3] PERMANENT outcome -> ST-180 with last_error_class recorded. [anchor]
#   5. [R-112] every PERMANENT outcome leaves consecutive_failures
#      unchanged.                                                  [anchor]
#   6. The DOC-13 §1 ERR-016 row states the full contract:
#      fixed 64 KiB producer, PERMANENT/ST-180 landing with
#      last_error_class and next_attempt_mono=NULL, no payload
#      persisted, no fetch worker held, and the [R-112] counter
#      exclusion.                                                    [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC16="$root/spec/17-security-and-abuse-prevention.md"
DOC18="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-016 taxonomy header-cap regression test (AC-174) =="

# 1. normative anchor: DOC-16 §3 fixed 64 KiB header-size cap
if grep -Fq '| header size | 64 KiB fixed | reject beyond, ERR-016 [DOC-09 §4]; a robots.txt exchange failing here is UNKNOWN/deferral with no FetchResult or URL landing [DOC-08 §2.3] |' "$DOC16"; then
  note "PASS  DOC-16 §3 has the fixed 64 KiB header-size cap (reject beyond, ERR-016)"
else
  note "FAIL  DOC-16 §3 header-size cap anchor missing"
  fail=1
fi

# 2. normative anchor: DOC-09 §4 header-block row
if grep -Fq "| Header block > 64 KiB | permanent | reject beyond the fixed 64 KiB cap, ST-180 with \`urls.last_error_class='ERR-016'\` and \`urls.next_attempt_mono=NULL\`; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; no payload is persisted; no fetch worker is held [DOC-16 §3]" "$DOC09"; then
  note "PASS  DOC-09 §4 header-block row (permanent/ST-180/ERR-016, no payload, no worker held)"
else
  note "FAIL  DOC-09 §4 header-block row anchor missing"
  fail=1
fi

# 3. normative anchor: AC-063
if grep -Fq 'header block exceeds 64 KiB is rejected with outcome=PERMANENT and error_class=ERR-016; no payload is persisted, no fetch_worker is held, and the URL Record moves to ST-180' "$DOC18"; then
  note "PASS  AC-063 PERMANENT/ERR-016/ST-180 anchor present"
else
  note "FAIL  AC-063 anchor missing"
  fail=1
fi

# 4. normative anchor: DOC-13 §3 PERMANENT landing records the class
if grep -Fq 'on PERMANENT outcome:' "$DOC13" \
   && grep -Fq "(\`urls.last_error_class\` recorded," "$DOC13" \
   && grep -Fq 'next_attempt_mono = NULL' "$DOC13"; then
  note "PASS  DOC-13 §3 PERMANENT landing (ST-180, last_error_class recorded) anchor present"
else
  note "FAIL  DOC-13 §3 PERMANENT landing anchor missing"
  fail=1
fi

# 5. normative anchor: R-112 PERMANENT outcomes leave the counter unchanged
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 excludes PERMANENT outcomes from the increment"
else
  note "FAIL  R-112 PERMANENT-exclusion anchor missing"
  fail=1
fi

# 6. the fix: DOC-13 §1 ERR-016 row must carry the full header-cap contract
row="$(grep -E '^\| ERR-016 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-016 row states: $2"
  else
    note "FAIL  ERR-016 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-016 row not found in DOC-13 §1"
  fail=1
else
  check 'response header block exceeds the fixed 64 KiB cap' 'fixed 64 KiB header-block producer'
  check 'reject beyond the cap'                              'reject-beyond-cap disposition'
  check '[DOC-16 §3]'                                        'DOC-16 §3 citation'
  check '[DOC-09 §4]'                                        'DOC-09 §4 citation'
  check 'outcome PERMANENT'                                  'PERMANENT outcome'
  check '→ ST-180 immediately'                               'ST-180 immediate landing'
  check "urls.last_error_class='ERR-016'"                    'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                        'next_attempt_mono=NULL (no backoff timer)'
  check 'no retry'                                           'no retry on the PERMANENT landing'
  check '[§3]'                                               '§3 citation'
  check '[AC-063]'                                           'AC-063 citation'
  check 'no payload is persisted'                            'no payload persisted [DOC-09 §4]/[AC-063]'
  check 'no fetch worker is held'                            'no fetch worker held [DOC-09 §4]/[AC-063]'
  check 'consecutive_failures'                               'consecutive_failures treatment'
  check 'left unchanged'                                     'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                            'R-112 citation for the counter exclusion'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
