#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-175):
#   The DOC-13 §1 error-taxonomy row for ERR-015 (REDIRECT_OUT_OF_SCOPE)
#   read only "redirect target failed the Scope predicate [R-030];
#   source URL → ST-180, target never fetched" — omitting the full
#   landing contract that FR-004, FR-021, R-030, the CFG-038 row and
#   AC-068 all mandate:
#     * producer: a redirect hop target failing the Scope predicate
#       [R-030], [FR-021];
#     * landing: the chain terminates at that hop with outcome
#       PERMANENT and error_class='ERR-015'; the source URL lands
#       ST-180 with urls.last_error_class='ERR-015' and
#       urls.next_attempt_mono=NULL, no retry [§3], [AC-068];
#     * disposition: the target is never fetched, no URL Record is
#       created for the unfetched target [R-062], and the refused hop
#       is recorded in the source's redirect_chain [R-133];
#     * carve-out: this is NOT the ST-190/OUT_OF_SCOPE ingestion-time
#       exclusion governed by [CFG-038] [FR-004] — it applies
#       regardless of [CFG-038];
#     * counter: consecutive_failures is left unchanged — ERR-015 is
#       absent from the RETRYABLE increment set and every PERMANENT
#       outcome leaves it unchanged [R-112].
#   An implementer building the classifier against the taxonomy table
#   alone gets none of this: a scope-keyed implementation applies
#   FR-004's ingestion-time landing to the hop case (ST-190/
#   OUT_OF_SCOPE when [CFG-038]=true, silently dropped otherwise),
#   discarding the PERMANENT/ERR-015 outcome, the source's ST-180
#   landing and the redirect_chain audit trail [AC-068]; or it creates
#   a URL Record for the unfetched target, re-arms a backoff timer on
#   the ST-180 source (violating the "non-NULL next_attempt_mono only
#   in ST-150" invariant [AC-085]), or keys the [R-112] increment on
#   the failure alone and wrongly increments consecutive_failures for
#   a PERMANENT outcome.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [R-030] redirect leaving scope: chain terminates at that hop,
#      PERMANENT/ERR-015, no fetch of the target.              [anchor]
#   2. [FR-004] hop case is not an ST-190 exclusion: source ST-180
#      with last_error_class/next_attempt_mono=NULL, refused hop in
#      redirect_chain, no target Record, regardless of [CFG-038]. [anchor]
#   3. [AC-068] PERMANENT/ERR-015, source ST-180, target never
#      fetched, refused hop in redirect_chain.                  [anchor]
#   4. [§3] PERMANENT outcome -> ST-180 with last_error_class recorded. [anchor]
#   5. [R-112] every PERMANENT outcome leaves consecutive_failures
#      unchanged.                                                  [anchor]
#   6. The DOC-13 §1 ERR-015 row states the full contract:
#      Scope-predicate producer [R-030], chain termination with
#      PERMANENT/error_class='ERR-015', ST-180 source landing with
#      last_error_class and next_attempt_mono=NULL, target never
#      fetched, no URL Record for the unfetched target [R-062],
#      refused hop in redirect_chain [R-133], the not-ST-190 /
#      regardless-of-[CFG-038] carve-out, and the [R-112] counter
#      exclusion.                                                    [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC04="$root/spec/05-functional-requirements.md"
DOC06="$root/spec/07-url-model-and-normalization.md"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC18="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-015 taxonomy out-of-scope regression test (AC-175) =="

# 1. normative anchor: R-030 redirect leaving scope
if grep -Fq "A redirect leaving scope terminates the chain at that hop with outcome PERMANENT and error_class ERR-015; the source URL → ST-180 with \`urls.last_error_class='ERR-015'\` and \`urls.next_attempt_mono=NULL\`; no fetch of the target occurs." "$DOC06"; then
  note "PASS  R-030 redirect-leaving-scope rule (terminate/PERMANENT/ERR-015/no fetch)"
else
  note "FAIL  R-030 anchor missing"
  fail=1
fi

# 2. normative anchor: FR-004 hop carve-out (not ST-190, regardless of CFG-038)
if grep -Fq 'a URL failing the scope check as a redirect hop target is not an ST-190 exclusion' "$DOC04" \
   && grep -Fq "lands the source URL in ST-180 with \`urls.last_error_class='ERR-015'\` and \`urls.next_attempt_mono=NULL\`" "$DOC04" \
   && grep -Fq 'records the refused hop in the source' "$DOC04" \
   && grep -Fq 'creates no URL Record for the unfetched target [R-062], regardless of [CFG-038]' "$DOC04"; then
  note "PASS  FR-004 hop carve-out (not ST-190, ST-180/ERR-015/NULL timer, redirect_chain, no target Record, regardless of CFG-038)"
else
  note "FAIL  FR-004 hop carve-out anchor missing"
  fail=1
fi

# 3. normative anchor: AC-068
if grep -Fq "terminates that hop with outcome=PERMANENT and error_class=ERR-015; the source URL → ST-180 with \`urls.last_error_class='ERR-015'\` and \`urls.next_attempt_mono=NULL\`, the out-of-scope target is never fetched, and the refused hop appears in the source's \`redirect_chain\` [R-030], [DOC-09 §4]" "$DOC18"; then
  note "PASS  AC-068 PERMANENT/ERR-015/ST-180 anchor present"
else
  note "FAIL  AC-068 anchor missing"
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

# 6. the fix: DOC-13 §1 ERR-015 row must carry the full out-of-scope contract
row="$(grep -E '^\| ERR-015 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-015 row states: $2"
  else
    note "FAIL  ERR-015 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-015 row not found in DOC-13 §1"
  fail=1
else
  check 'failed the Scope predicate'                         'Scope-predicate producer'
  check '[R-030]'                                           'R-030 citation'
  check 'terminates the chain at that hop'                  'chain terminates at that hop'
  check 'outcome PERMANENT'                                 'PERMANENT outcome'
  check "error_class='ERR-015'"                             'error_class ERR-015'
  check 'not an ST-190'                                     'not an ST-190 exclusion carve-out'
  check 'regardless of [CFG-038]'                           'regardless of [CFG-038] carve-out'
  check '[FR-004]'                                          'FR-004 citation'
  check 'source URL'                                        'source URL landing'
  check '→ ST-180'                                          'ST-180 landing'
  check "urls.last_error_class='ERR-015'"                   'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                       'next_attempt_mono=NULL (no backoff timer)'
  check 'no retry'                                          'no retry on the PERMANENT landing'
  check '[§3]'                                              '§3 citation'
  check '[AC-068]'                                          'AC-068 citation'
  check '[DOC-09 §4]'                                       'DOC-09 §4 citation'
  check 'target never fetched'                              'target never fetched'
  check 'redirect_chain'                                    'refused hop in redirect_chain'
  check '[R-133]'                                           'R-133 citation for redirect_chain'
  check 'no URL Record created for the unfetched target'    'no URL Record for the unfetched target'
  check '[R-062]'                                           'R-062 citation for no target Record'
  check 'consecutive_failures'                              'consecutive_failures treatment'
  check 'left unchanged'                                    'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                           'R-112 citation for the counter exclusion'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
