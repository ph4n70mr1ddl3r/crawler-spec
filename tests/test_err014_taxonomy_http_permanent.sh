#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-179):
#   The DOC-13 §1 error-taxonomy row for ERR-014 (HTTP_PERMANENT)
#   read only "non-retryable permanent HTTP responses: 4xx client
#   errors (401/403/404/410/418/451/other 4xx) and the double-304
#   case where an unconditional refetch of a 304 with no usable
#   stored payload also returns 304 [R-144]; the specific status
#   (including 304) is recorded in fetch_events.http_status
#   [DOC-09 §4]" — omitting the full landing contract that R-121,
#   R-144, R-112, AC-059, AC-101, AC-104 and DOC-09 §4 all mandate:
#     * producers: (i) 4xx client errors — 401/403/404/410/418/451/
#       other 4xx [DOC-09 §4]; (ii) the double-304 cache miss — a
#       304 with no usable stored payload (blob removed by
#       retention, or none ever stored / first-fetch 304) refetched
#       with exactly one unconditional refetch in the same attempt
#       (no extra attempts increment), and that refetch also
#       returns 304 [R-144], [AC-059], [AC-101];
#     * landing: outcome PERMANENT with error_class='ERR-014'; the
#       source lands ST-180 immediately with
#       urls.last_error_class='ERR-014' and
#       urls.next_attempt_mono=NULL, no retry [§3], [DOC-09 §4];
#     * recording: the specific status (including 304) is recorded
#       in fetch_events.http_status [DOC-09 §4] — 304 on the
#       double-304 [AC-101];
#     * counter: consecutive_failures is left unchanged — every
#       PERMANENT outcome leaves it unchanged [R-112]; by contrast
#       a 304 with a usable stored payload is UNCHANGED and resets
#       it [R-121], [R-231];
#     * carve-outs: a 304 with a usable stored payload is not this
#       case (UNCHANGED/success-unchanged reusing the old payload
#       hash [R-121]); 429/5xx are ERR-005/ERR-006, not ERR-014
#       [DOC-09 §4]; ERR-014 is status-neutral, not 4xx-only [AC-101].
#   An implementer building the classifier against the taxonomy
#   table alone cannot learn: that the double-304 producer is
#   bounded to exactly one unconditional refetch in the same
#   attempt (rather than refetching unboundedly, or classifying
#   the first 304 itself as ERR-014); its two sub-cases (retention-
#   removed blob vs. never-stored/first-fetch); that every
#   producer is PERMANENT (never budget-conditioned ST-150) with
#   the class recorded and no timer on the ST-180 landing; that
#   the host counter is untouched for ERR-014 yet reset by the
#   usable-payload 304; or that a first, usable-payload 304 is
#   UNCHANGED, not ERR-014. It may re-arm a backoff timer on the
#   ST-180 record (violating the "non-NULL next_attempt_mono only
#   in ST-150" invariant [AC-085]), increment
#   consecutive_failures for a PERMANENT outcome [R-112], or
#   swallow the 429/5xx retryable statuses into ERR-014.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [R-144] cache-miss refetch bound: one refetch per attempt,
#      no extra attempts increment, double-304 PERMANENT/ERR-014. [anchor]
#   2. [R-121] usable-payload 304 UNCHANGED vs. cache-miss split,
#      exactly one unconditional refetch, counter reset only on
#      the first sub-case.                                     [anchor]
#   3. [AC-059] exactly one unconditional refetch, same attempt,
#      first-fetch double-304 PERMANENT/ERR-014.               [anchor]
#   4. [AC-101] status-neutral ERR-014: PERMANENT, ST-180,
#      last_error_class/next_attempt_mono/http_status=304.     [anchor]
#   5. [AC-104(b)] double-304 landing incl. unchanged
#      consecutive_failures.                                   [anchor]
#   6. [DOC-09 §4] 4xx rows (401/403, 404/410, 418/451, other 4xx)
#      permanent/ST-180/ERR-014, and the 304 row split.        [anchor]
#   7. [§3] PERMANENT outcome -> ST-180 with last_error_class
#      recorded.                                               [anchor]
#   8. [R-112] every PERMANENT outcome leaves consecutive_failures
#      unchanged; SUCCESS/UNCHANGED resets it to 0.            [anchor]
#   9. The DOC-13 §1 ERR-014 row states the full contract:
#      4xx producer, double-304 producer with its retention /
#      never-stored sub-cases and exactly-one unconditional
#      refetch in the same attempt (no extra attempts increment),
#      status-neutral character, PERMANENT/error_class='ERR-014',
#      ST-180 landing with last_error_class and
#      next_attempt_mono=NULL, no retry, http_status recording
#      (incl. =304 on the double-304), the consecutive_failures
#      exclusion, and the usable-payload-304 UNCHANGED and
#      429/5xx carve-outs.                                     [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC18="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-014 taxonomy HTTP-permanent regression test (AC-179) =="

# 1. normative anchor: R-144 cache-miss refetch bound and double-304 outcome
if grep -Fq 'cache miss: refetch with a full unconditional GET and store a fresh' "$DOC09" \
   && grep -Fq 'a new request completing the same' "$DOC09" \
   && grep -Fq "fetch attempt (no additional \`attempts\` increment)" "$DOC09" \
   && grep -Fq 'If the unconditional refetch also returns 304,' "$DOC09" \
   && grep -Fq 'the outcome is PERMANENT with error_class ERR-014' "$DOC09" \
   && grep -Fq 'guard bounds the refetch to one per attempt' "$DOC09"; then
  note "PASS  R-144 cache-miss refetch bound / double-304 PERMANENT/ERR-014"
else
  note "FAIL  R-144 anchor missing"
  fail=1
fi

# 2. normative anchor: R-121 usable-payload vs cache-miss 304 split
r121="$(grep -E '^- R-121:' "$DOC08" || true)"
if printf '%s' "$r121" | grep -Fq "A \`304\` received when a usable stored payload exists is classified as success-unchanged" \
   && printf '%s' "$r121" | grep -Fq 'the crawler performs exactly one unconditional refetch in the same attempt' \
   && printf '%s' "$r121" | grep -Fq "the outcome is PERMANENT with \`error_class='ERR-014'\`" \
   && printf '%s' "$r121" | grep -Fq "Only the first sub-case resets host \`consecutive_failures\`"; then
  note "PASS  R-121 usable-payload/cache-miss 304 split and counter reset"
else
  note "FAIL  R-121 anchor missing"
  fail=1
fi

# 3. normative anchor: AC-059 exactly one refetch in the same attempt
if grep -Fq "triggers exactly one full unconditional refetch completing the same fetch attempt (no extra \`attempts\` increment)" "$DOC18" \
   && grep -Fq 'first-fetch 304 (no validators sent) — if the refetch also returns 304, the outcome is PERMANENT/ERR-014 [R-144]' "$DOC18"; then
  note "PASS  AC-059 exactly-one-refetch / first-fetch double-304 anchor"
else
  note "FAIL  AC-059 anchor missing"
  fail=1
fi

# 4. normative anchor: AC-101 status-neutral ERR-014 landing
if grep -Fq 'is a status-neutral permanent-HTTP class, not a 4xx-only class' "$DOC18" \
   && grep -Fq "the outcome is PERMANENT, \`urls.last_error_class='ERR-014'\`, \`urls.next_attempt_mono=NULL\`, and \`fetch_events.http_status=304\`" "$DOC18"; then
  note "PASS  AC-101 status-neutral ERR-014 landing anchor"
else
  note "FAIL  AC-101 anchor missing"
  fail=1
fi

# 5. normative anchor: AC-104(b) double-304 landing with unchanged counter
if grep -Fq "unconditional refetch returning \`304\` MUST produce OUTCOME=PERMANENT" "$DOC18" \
   && grep -Fq "\`fetch_events.http_status=304\`, and leave \`hosts.consecutive_failures\` unchanged [R-112]" "$DOC18"; then
  note "PASS  AC-104(b) double-304 landing / unchanged counter anchor"
else
  note "FAIL  AC-104(b) anchor missing"
  fail=1
fi

# 6. normative anchor: DOC-09 §4 4xx and 304 classification rows
if grep -Fq "| 401, 403 | permanent | ST-180 with \`urls.last_error_class='ERR-014'\` and \`urls.next_attempt_mono=NULL\` (status recorded in fetch_events.http_status); Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; do NOT retry |" "$DOC09" \
   && grep -Fq "| 404, 410 | permanent | ST-180 with \`urls.last_error_class='ERR-014'\` and \`urls.next_attempt_mono=NULL\`; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; status recorded in fetch_events.http_status |" "$DOC09" \
   && grep -Fq "| 418, 451 | permanent | ST-180 with \`urls.last_error_class='ERR-014'\` and \`urls.next_attempt_mono=NULL\`; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; status recorded in fetch_events.http_status |" "$DOC09" \
   && grep -Fq "| other 4xx | permanent | ST-180 with \`urls.last_error_class='ERR-014'\` and \`urls.next_attempt_mono=NULL\`; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; status recorded in fetch_events.http_status |" "$DOC09" \
   && grep -Fq '| 304 | success-unchanged, or permanent on double-304 cache miss |' "$DOC09"; then
  note "PASS  DOC-09 §4 4xx / 304 rows (permanent ERR-014, 304 split)"
else
  note "FAIL  DOC-09 §4 4xx/304 row anchor missing"
  fail=1
fi

# 7. normative anchor: DOC-13 §3 PERMANENT landing records the class
if grep -Fq 'on PERMANENT outcome:' "$DOC13" \
   && grep -Fq "(\`urls.last_error_class\` recorded," "$DOC13" \
   && grep -Fq 'next_attempt_mono = NULL' "$DOC13"; then
  note "PASS  DOC-13 §3 PERMANENT landing (ST-180, last_error_class recorded) anchor present"
else
  note "FAIL  DOC-13 §3 PERMANENT landing anchor missing"
  fail=1
fi

# 8. normative anchor: R-112 PERMANENT exclusion and UNCHANGED reset
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged' \
   && printf '%s' "$r112" | grep -Fq 'any SUCCESS/UNCHANGED page fetch resets it to 0'; then
  note "PASS  R-112 PERMANENT exclusion / SUCCESS-UNCHANGED reset"
else
  note "FAIL  R-112 anchor missing"
  fail=1
fi

# 9. the fix: DOC-13 §1 ERR-014 row must carry the full contract
row="$(grep -E '^\| ERR-014 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-014 row states: $2"
  else
    note "FAIL  ERR-014 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-014 row not found in DOC-13 §1"
  fail=1
else
  check '4xx client errors'                                         '4xx producer'
  check '(401/403/404/410/418/451/other 4xx)'                       '4xx status enumeration'
  check 'double-304'                                                'double-304 producer'
  check 'no usable stored payload'                                  'no-usable-payload cache-miss condition'
  check 'blob removed by retention'                                 'retention-removed sub-case [R-144]'
  check 'none ever stored'                                          'never-stored / first-fetch sub-case [R-144]'
  check 'first-fetch'                                               'first-fetch 304 sub-case'
  check 'exactly one unconditional refetch'                         'exactly-one unconditional refetch bound'
  check 'same attempt'                                              'refetch completes the same attempt'
  check 'no extra `attempts` increment'                             'no extra attempts increment'
  check '[R-144]'                                                   'R-144 citation for the double-304 case'
  check '[AC-059]'                                                  'AC-059 citation for the single refetch'
  check '[AC-101]'                                                  'AC-101 citation for the status-neutral landing'
  check 'status-neutral'                                            'status-neutral (not 4xx-only) character'
  check 'outcome PERMANENT'                                         'PERMANENT outcome'
  check "error_class='ERR-014'"                                     'error_class ERR-014'
  check '→ ST-180'                                                  'ST-180 landing'
  check "urls.last_error_class='ERR-014'"                           'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                               'next_attempt_mono=NULL (no backoff timer)'
  check 'no retry'                                                  'no retry on the PERMANENT landing'
  check '[§3]'                                                      '§3 citation'
  check '[DOC-09 §4]'                                               'DOC-09 §4 citation'
  check 'fetch_events.http_status'                                  'specific status recorded in fetch_events.http_status'
  check 'fetch_events.http_status=304'                              'http_status=304 on the double-304'
  check 'consecutive_failures'                                      'consecutive_failures treatment'
  check 'left unchanged'                                            'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                                   'R-112 citation for the counter exclusion'
  check 'usable stored payload is not this case'                    'usable-payload 304 is not ERR-014 carve-out'
  check 'UNCHANGED'                                                 'usable-payload 304 is UNCHANGED'
  check 'resets'                                                    'usable-payload 304 resets consecutive_failures'
  check '[R-121]'                                                   'R-121 citation for the 304 carve-out'
  check '[R-231]'                                                   'R-231 citation for the counter reset'
  check 'ERR-005/ERR-006'                                           '429/5xx are ERR-005/ERR-006, not ERR-014 carve-out'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
