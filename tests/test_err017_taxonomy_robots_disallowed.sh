#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-176):
#   The DOC-13 §1 error-taxonomy row for ERR-017 (REDIRECT_ROBOTS_DISALLOWED)
#   read only "redirect hop target failed the target Host's robots gate
#   [R-131]; source URL → ST-180, target never fetched" — omitting the full
#   landing contract that R-131, FR-021, FR-031, AC-015, AC-061(c) and
#   AC-123(a) all mandate:
#     * producer: a redirect hop target whose target-Host robots verdict
#       is DISALLOW [R-131] — an UNKNOWN verdict (Host deferred) is NOT
#       ERR-017: it aborts RETRYABLE/ERR-010 under the ordinary [§3]
#       procedure [R-131], [AC-123];
#     * landing: the chain terminates at that hop with outcome
#       PERMANENT and error_class='ERR-017'; the source URL lands
#       ST-180 with urls.last_error_class='ERR-017' and
#       urls.next_attempt_mono=NULL, no retry [§3], [AC-015];
#     * disposition: the target is never fetched, no URL Record is
#       created for the unfetched target [R-062], and the refused hop
#       is recorded in the source's redirect_chain [R-133];
#     * carve-out: this is NOT the ST-190/ROBOTS_DISALLOW exclusion
#       governing an initial fetch, a recrawl, or a send-time re-check
#       [FR-031] — it lands the SOURCE record, not a target record;
#     * counter: consecutive_failures is left unchanged — ERR-017 is
#       absent from the RETRYABLE increment set and every PERMANENT
#       outcome leaves it unchanged [R-112].
#   An implementer building the classifier against the taxonomy table
#   alone gets none of this: a robots-gate-keyed implementation applies
#   FR-031's initial-fetch landing to the hop case (moving the source
#   to ST-190/ROBOTS_DISALLOW, or creating an ST-190 record for the
#   unfetched target), discarding the PERMANENT/ERR-017 outcome, the
#   source's ST-180 landing and the redirect_chain audit trail
#   [AC-015], [AC-061(c)]; one that blanket-classifies every robots hop
#   refusal (DISALLOW and UNKNOWN alike) as ERR-017 misclassifies the
#   RETRYABLE/ERR-010 deferral abort as PERMANENT, never retrying the
#   chain [AC-123]; or it re-arms a backoff timer on the ST-180 source
#   (violating the "non-NULL next_attempt_mono only in ST-150"
#   invariant [AC-085]), or keys the [R-112] increment on the failure
#   alone and wrongly increments consecutive_failures for a PERMANENT
#   outcome.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [R-131] DISALLOW hop refusal: chain terminates, PERMANENT/
#      ERR-017, source ST-180, target never fetched, hop recorded. [anchor]
#   2. [R-131] UNKNOWN verdict split: RETRYABLE/ERR-010, not ERR-017. [anchor]
#   3. [FR-031] hop DISALLOW is not an ST-190 exclusion: source ST-180
#      with last_error_class/next_attempt_mono=NULL, no target Record. [anchor]
#   4. [FR-021] ERR-017 (robots DISALLOW) among the four hop gates,
#      with the ST-180/NULL-timer/redirect_chain/no-target-Record
#      landing and the UNKNOWN/ERR-010 carve-out.                  [anchor]
#   5. [AC-015] PERMANENT/ERR-017, source ST-180, target never
#      fetched, hop in redirect_chain.                             [anchor]
#   6. [AC-061(c)] aborted chain creates no target URL Record;
#      failure and redirect_chain recorded on the source only.     [anchor]
#   7. [AC-123(a)] DISALLOW case: PERMANENT/ERR-017, source ST-180,
#      redirect_chain ending in the refused target, no request sent. [anchor]
#   8. [DOC-09 §4] DISALLOW row scoping: do NOT apply to UNKNOWN.   [anchor]
#   9. [§3] PERMANENT outcome -> ST-180 with last_error_class recorded. [anchor]
#  10. [R-112] every PERMANENT outcome leaves consecutive_failures
#      unchanged.                                                  [anchor]
#  11. The DOC-13 §1 ERR-017 row states the full contract:
#      DISALLOW-verdict producer [R-131], chain termination with
#      PERMANENT/error_class='ERR-017', ST-180 source landing with
#      last_error_class and next_attempt_mono=NULL, target never
#      fetched, no URL Record for the unfetched target [R-062],
#      refused hop in redirect_chain [R-133], the not-ST-190/
#      ROBOTS_DISALLOW carve-out [FR-031], the UNKNOWN/ERR-010
#      carve-out [AC-123], and the [R-112] counter exclusion.        [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC04="$root/spec/05-functional-requirements.md"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC18="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-017 taxonomy robots-disallowed regression test (AC-176) =="

# 1. normative anchor: R-131 DISALLOW hop refusal
if grep -Fq "chain terminates at that hop; source → ST-180 with \`urls.last_error_class='ERR-017'\` and \`urls.next_attempt_mono=NULL\` [R-131]; target never fetched, no URL Record created for the unfetched target [R-062], refused hop recorded in \`redirect_chain\` [R-133]; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; do NOT apply this row to an UNKNOWN verdict — the next row governs it [AC-123]" "$DOC09"; then
  note "PASS  R-131 DISALLOW hop refusal (terminate/PERMANENT/ERR-017/ST-180/no fetch/redirect_chain)"
else
  note "FAIL  R-131 DISALLOW anchor missing"
  fail=1
fi

# 2. normative anchor: R-131 UNKNOWN verdict split (RETRYABLE/ERR-010, not ERR-017)
if grep -Fq 'A hop target whose robots verdict is UNKNOWN aborts the chain as outcome RETRYABLE with error_class ERR-010' "$DOC09"; then
  note "PASS  R-131 UNKNOWN split (RETRYABLE/ERR-010, not ERR-017)"
else
  note "FAIL  R-131 UNKNOWN-split anchor missing"
  fail=1
fi

# 3. normative anchor: FR-031 hop carve-out (not ST-190, source lands ST-180)
if grep -Fq 'A DISALLOW verdict on a redirect hop target is not an ST-190 exclusion' "$DOC04" \
   && grep -Fq "lands the source URL in ST-180 with \`urls.last_error_class='ERR-017'\` and \`urls.next_attempt_mono=NULL\`" "$DOC04" \
   && grep -Fq 'creates no URL Record for the unfetched target [ERR-017], [R-062], [DOC-09 §4], [AC-015], [AC-061(c)], [AC-123(a)]' "$DOC04"; then
  note "PASS  FR-031 hop carve-out (not ST-190, ST-180/ERR-017/NULL timer, no target Record)"
else
  note "FAIL  FR-031 hop carve-out anchor missing"
  fail=1
fi

# 4. normative anchor: FR-021 hop-gate enumeration + landing + UNKNOWN carve-out
if grep -Fq "\`ERR-017\` (robots DISALLOW [R-131], [AC-015])" "$DOC04" \
   && grep -Fq "the source URL → ST-180 with \`urls.last_error_class\` recorded and \`urls.next_attempt_mono=NULL\`" "$DOC04" \
   && grep -Fq 'no URL Record created for the unfetched target [R-062]' "$DOC04" \
   && grep -Fq "An UNKNOWN robots verdict (Host deferred [DOC-08 §2.3]) instead aborts the chain RETRYABLE/\`ERR-010\`" "$DOC04"; then
  note "PASS  FR-021 ERR-017 hop-gate landing (ST-180 timer/record handling, UNKNOWN/ERR-010 split)"
else
  note "FAIL  FR-021 ERR-017 anchor missing"
  fail=1
fi

# 5. normative anchor: AC-015
if grep -Fq "terminates the chain with outcome=PERMANENT and error_class=ERR-017; the source URL → ST-180 with \`urls.last_error_class='ERR-017'\` and \`urls.next_attempt_mono=NULL\`; the target is never fetched; the hop appears in the source's \`redirect_chain\` [R-131]" "$DOC18"; then
  note "PASS  AC-015 PERMANENT/ERR-017/ST-180 anchor present"
else
  note "FAIL  AC-015 anchor missing"
  fail=1
fi

# 6. normative anchor: AC-061(c) no target Record for an aborted chain
if grep -Fq "(c) a chain aborted before sending to its final target (e.g. an ERR-017 robots-blocked hop) creates no target URL Record — the failure and \`redirect_chain\` are recorded on the source only" "$DOC18"; then
  note "PASS  AC-061(c) no-target-Record anchor present"
else
  note "FAIL  AC-061(c) anchor missing"
  fail=1
fi

# 7. normative anchor: AC-123(a) DISALLOW case
if grep -Fq "the chain terminates at that hop with outcome=PERMANENT, \`error_class='ERR-017'\`, source → ST-180, \`fetch_events.redirect_chain\` ending in the refused target [R-133], and no request is sent to the target [AC-015]" "$DOC18"; then
  note "PASS  AC-123(a) DISALLOW-case anchor present"
else
  note "FAIL  AC-123(a) anchor missing"
  fail=1
fi

# 8. normative anchor: DOC-09 §4 DISALLOW row scoped away from UNKNOWN
if grep -Fq "| 3xx hop blocked by target Host robots (verdict DISALLOW) | permanent | chain terminates at that hop; source → ST-180 with \`urls.last_error_class='ERR-017'\` and \`urls.next_attempt_mono=NULL\` [R-131]; target never fetched, no URL Record created for the unfetched target [R-062], refused hop recorded in \`redirect_chain\` [R-133]; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; do NOT apply this row to an UNKNOWN verdict — the next row governs it [AC-123] |" "$DOC09"; then
  note "PASS  DOC-09 §4 DISALLOW row (UNKNOWN explicitly excluded) anchor present"
else
  note "FAIL  DOC-09 §4 DISALLOW-row anchor missing"
  fail=1
fi

# 9. normative anchor: DOC-13 §3 PERMANENT landing records the class
if grep -Fq 'on PERMANENT outcome:' "$DOC13" \
   && grep -Fq "(\`urls.last_error_class\` recorded," "$DOC13" \
   && grep -Fq 'next_attempt_mono = NULL' "$DOC13"; then
  note "PASS  DOC-13 §3 PERMANENT landing (ST-180, last_error_class recorded) anchor present"
else
  note "FAIL  DOC-13 §3 PERMANENT landing anchor missing"
  fail=1
fi

# 10. normative anchor: R-112 PERMANENT outcomes leave the counter unchanged
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 excludes PERMANENT outcomes from the increment"
else
  note "FAIL  R-112 PERMANENT-exclusion anchor missing"
  fail=1
fi

# 11. the fix: DOC-13 §1 ERR-017 row must carry the full robots-disallowed contract
row="$(grep -E '^\| ERR-017 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-017 row states: $2"
  else
    note "FAIL  ERR-017 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-017 row not found in DOC-13 §1"
  fail=1
else
  check "failed the target Host's robots gate"              'robots-gate producer'
  check 'with a DISALLOW verdict'                           'DISALLOW verdict (not merely any gate failure)'
  check '[R-131]'                                           'R-131 citation'
  check 'terminates the chain at that hop'                  'chain terminates at that hop'
  check 'outcome PERMANENT'                                 'PERMANENT outcome'
  check "error_class='ERR-017'"                             'error_class ERR-017'
  check 'not an ST-190'                                     'not an ST-190 exclusion carve-out'
  check 'ST-190/`ROBOTS_DISALLOW` exclusion'                'ST-190/ROBOTS_DISALLOW exclusion named'
  check '[FR-031]'                                          'FR-031 citation'
  check 'source URL'                                        'source URL landing'
  check '→ ST-180'                                          'ST-180 landing'
  check "urls.last_error_class='ERR-017'"                   'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                       'next_attempt_mono=NULL (no backoff timer)'
  check 'no retry'                                          'no retry on the PERMANENT landing'
  check '[§3]'                                              '§3 citation'
  check '[AC-015]'                                          'AC-015 citation'
  check '[DOC-09 §4]'                                       'DOC-09 §4 citation'
  check 'target never fetched'                              'target never fetched'
  check 'redirect_chain'                                    'refused hop in redirect_chain'
  check '[R-133]'                                           'R-133 citation for redirect_chain'
  check 'no URL Record created for the unfetched target'    'no URL Record for the unfetched target'
  check '[R-062]'                                           'R-062 citation for no target Record'
  check 'consecutive_failures'                              'consecutive_failures treatment'
  check 'left unchanged'                                    'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                           'R-112 citation for the counter exclusion'
  check 'UNKNOWN'                                           'UNKNOWN-verdict carve-out'
  check 'ERR-010'                                           'UNKNOWN maps to ERR-010, not ERR-017'
  check '[AC-123]'                                          'AC-123 citation for the UNKNOWN split'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
