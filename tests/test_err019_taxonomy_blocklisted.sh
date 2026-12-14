#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-177):
#   The DOC-13 §1 error-taxonomy row for ERR-019 (REDIRECT_BLOCKLISTED)
#   read only "redirect hop target matches the [CFG-037] URL blocklist;
#   chain terminates at that hop, source → ST-180, target never fetched,
#   hop recorded in `redirect_chain` [R-131] — the blocklist is not
#   bypassable by redirects" — omitting the full landing contract that
#   R-131, FR-021, CFG-037, AC-056(c), AC-067 and R-062 all mandate:
#     * producer: a redirect hop target matching a [CFG-037] glob
#       pattern (matched against the whole normalized URL per [R-043]);
#     * landing: the chain terminates at that hop with outcome
#       PERMANENT and error_class='ERR-019'; the source URL lands
#       ST-180 with urls.last_error_class='ERR-019' and
#       urls.next_attempt_mono=NULL, no retry [§3], [AC-056(c)],
#       [AC-067];
#     * disposition: the target is never fetched, no URL Record is
#       created for the unfetched target [R-062], and the refused hop
#       is recorded in the source's redirect_chain [R-133];
#     * carve-out: this is NOT the ST-190/BLOCKLIST exclusion of the
#       ingestion-time URL-blocklist trap filter applied to a new
#       identity [DOC-06 §5], [CFG-037] — it lands the SOURCE record,
#       not a target record;
#     * counter: consecutive_failures is left unchanged — ERR-019 is
#       absent from the RETRYABLE increment set and every PERMANENT
#       outcome leaves it unchanged [R-112].
#   An implementer building the classifier against the taxonomy table
#   alone gets none of this: a blocklist-keyed implementation applies
#   the ingestion-time ST-190/BLOCKLIST landing to the hop case
#   (creating an ST-190 record for the unfetched target, or moving the
#   source to ST-190), discarding the PERMANENT/ERR-019 outcome, the
#   source's ST-180 landing, the class/timer fields and the
#   redirect_chain audit trail [AC-056(c)], [AC-067], [AC-061(c)];
#   or it re-arms a backoff timer on the ST-180 source (violating the
#   "non-NULL next_attempt_mono only in ST-150" invariant [AC-085]),
#   or keys the [R-112] increment on the failure alone and wrongly
#   increments consecutive_failures for a PERMANENT outcome. Worst
#   case it treats the bare row as the whole blocklist contract and
#   lets a redirect bypass [CFG-037] entirely — the exact bypass
#   [R-131] exists to forbid.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [R-131] blocklist hop refusal: chain terminates, PERMANENT/
#      ERR-019, source ST-180, target never fetched, hop recorded,
#      blocklist not bypassable.                               [anchor]
#   2. [FR-021] ERR-019 (URL blocklist) among the four hop gates,
#      with the ST-180/NULL-timer/redirect_chain/no-target-Record
#      landing and the not-bypassable invariant.                [anchor]
#   3. [CFG-037] hop carve-out: not an ST-190 exclusion; source
#      ST-180 with last_error_class/next_attempt_mono=NULL,
#      no target Record.                                       [anchor]
#   4. [DOC-06 §5] ingestion-time blocklist trap filter is the
#      ST-190/BLOCKLIST landing this hop case must not take.    [anchor]
#   5. [AC-056(c)] PERMANENT/ERR-019, source ST-180, target never
#      fetched, hop in redirect_chain.                         [anchor]
#   6. [AC-067] discovered-URL ST-190 vs redirect-hop PERMANENT/
#      ERR-019 split; whole-normalized-URL glob matching [R-043]. [anchor]
#   7. [DOC-09 §4] blocklist hop row.                           [anchor]
#   8. [R-062] aborted chain (incl. ERR-019) creates no target
#      URL Record; outcome recorded on the source only.         [anchor]
#   9. [R-133] blocklist [ERR-019] in the redirect_chain
#      refused-hop enumeration.                                 [anchor]
#  10. [§3] PERMANENT outcome -> ST-180 with last_error_class
#      recorded.                                                [anchor]
#  11. [R-112] every PERMANENT outcome leaves consecutive_failures
#      unchanged.                                               [anchor]
#  12. The DOC-13 §1 ERR-019 row states the full contract:
#      [CFG-037] glob producer, chain termination with
#      PERMANENT/error_class='ERR-019', ST-180 source landing with
#      last_error_class and next_attempt_mono=NULL, target never
#      fetched, no URL Record for the unfetched target [R-062],
#      refused hop in redirect_chain [R-133], the not-ST-190/
#      BLOCKLIST carve-out [DOC-06 §5], the not-bypassable
#      invariant [R-131], and the [R-112] counter exclusion.    [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC04="$root/spec/05-functional-requirements.md"
DOC06="$root/spec/07-url-model-and-normalization.md"
DOC07="$root/spec/08-url-lifecycle-state-machine.md"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC14="$root/spec/15-configuration.md"
DOC18="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-019 taxonomy blocklisted regression test (AC-177) =="

# 1. normative anchor: R-131 URL-blocklist hop refusal
if grep -Fq 'URL-blocklist check ([CFG-037]: a hop target' "$DOC09" \
   && grep -Fq "outcome PERMANENT, error_class ERR-019, source URL → ST-180 with" "$DOC09" \
   && grep -Fq "\`urls.last_error_class='ERR-019'\` and \`urls.next_attempt_mono=NULL\` [R-131]; target never fetched, no URL Record created" "$DOC09" \
   && grep -Fq 'bypassable by redirects' "$DOC09"; then
  note "PASS  R-131 blocklist hop refusal (terminate/PERMANENT/ERR-019/ST-180/no fetch/not bypassable)"
else
  note "FAIL  R-131 blocklist anchor missing"
  fail=1
fi

# 2. normative anchor: FR-021 hop-gate enumeration + landing + not-bypassable invariant
if grep -Fq "\`ERR-019\` (URL blocklist [R-131], [AC-056(c)], [AC-067])" "$DOC04" \
   && grep -Fq "the source URL → ST-180 with \`urls.last_error_class\` recorded and \`urls.next_attempt_mono=NULL\`" "$DOC04" \
   && grep -Fq 'no URL Record created for the unfetched target [R-062]' "$DOC04" \
   && grep -Fq 'The URL-blocklist gate MUST NOT be bypassable by redirects [R-131]' "$DOC04"; then
  note "PASS  FR-021 ERR-019 hop-gate landing (ST-180 timer/record handling, not bypassable)"
else
  note "FAIL  FR-021 ERR-019 anchor missing"
  fail=1
fi

# 3. normative anchor: CFG-037 hop carve-out (not ST-190, source lands ST-180)
if grep -Fq 'a URL matching a [CFG-037] pattern as a redirect hop target is not an ST-190 exclusion' "$DOC14" \
   && grep -Fq "terminates the chain PERMANENT with \`error_class='ERR-019'\`" "$DOC14" \
   && grep -Fq "lands the source URL in ST-180 with \`urls.last_error_class='ERR-019'\` and \`urls.next_attempt_mono=NULL\`" "$DOC14" \
   && grep -Fq 'creates no URL Record for the unfetched target [R-062]' "$DOC14"; then
  note "PASS  CFG-037 hop carve-out (not ST-190, ST-180/ERR-019/NULL timer, no target Record)"
else
  note "FAIL  CFG-037 hop carve-out anchor missing"
  fail=1
fi

# 4. normative anchor: DOC-06 §5 ingestion-time ST-190/BLOCKLIST landing
if grep -Fq "URL blocklist**: URL matches any [CFG-037] glob pattern → ST-190/\`BLOCKLIST\`." "$DOC06"; then
  note "PASS  DOC-06 §5 ingestion-time ST-190/BLOCKLIST anchor present"
else
  note "FAIL  DOC-06 §5 ST-190/BLOCKLIST anchor missing"
  fail=1
fi

# 5. normative anchor: AC-056(c)
if grep -Fq "(c) a hop target matching a [CFG-037] pattern yields outcome=PERMANENT, error_class=ERR-019, source → ST-180 with \`urls.last_error_class='ERR-019'\` and \`urls.next_attempt_mono=NULL\`, target never fetched, hop recorded in \`redirect_chain\`." "$DOC18"; then
  note "PASS  AC-056(c) PERMANENT/ERR-019/ST-180 anchor present"
else
  note "FAIL  AC-056(c) anchor missing"
  fail=1
fi

# 6. normative anchor: AC-067 ingestion/hop split + whole-URL glob matching
if grep -Fq "A redirect hop target matching the blocklist terminates the chain PERMANENT/ERR-019, source → ST-180 with \`urls.last_error_class='ERR-019'\` and \`urls.next_attempt_mono=NULL\`, target never fetched, hop recorded in \`redirect_chain\` [R-131]." "$DOC18" \
   && grep -Fq 'matching is against the whole normalized URL, case-sensitively' "$DOC18"; then
  note "PASS  AC-067 hop/ingestion split + whole-normalized-URL matching anchor present"
else
  note "FAIL  AC-067 anchor missing"
  fail=1
fi

# 7. normative anchor: DOC-09 §4 blocklist hop row
if grep -Fq "| 3xx hop target matches the [CFG-037] blocklist | permanent | chain terminates at that hop; source → ST-180 with \`urls.last_error_class='ERR-019'\` and \`urls.next_attempt_mono=NULL\` [R-131]; target never fetched, no URL Record created for the unfetched target [R-062], refused hop recorded in \`redirect_chain\` [R-133]; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112] |" "$DOC09"; then
  note "PASS  DOC-09 §4 blocklist hop row anchor present"
else
  note "FAIL  DOC-09 §4 blocklist-hop-row anchor missing"
  fail=1
fi

# 8. normative anchor: R-062 aborted chain (incl. ERR-019) creates no target Record
if grep -Fq 'URL blocklist [ERR-019], SSRF [ERR-004]' "$DOC07" \
   && grep -Fq 'the unfetched hop URL receives no URL Record' "$DOC07"; then
  note "PASS  R-062 no-target-Record anchor present (ERR-019 named)"
else
  note "FAIL  R-062 no-target-Record anchor missing"
  fail=1
fi

# 9. normative anchor: R-133 refused-hop enumeration names blocklist [ERR-019]
if grep -Fq 'blocklist [ERR-019]; SSRF [ERR-004]' "$DOC09"; then
  note "PASS  R-133 redirect_chain ENUMERATION (blocklist ERR-019) anchor present"
else
  note "FAIL  R-133 blocklist anchor missing"
  fail=1
fi

# 10. normative anchor: DOC-13 §3 PERMANENT landing records the class
if grep -Fq 'on PERMANENT outcome:' "$DOC13" \
   && grep -Fq "(\`urls.last_error_class\` recorded," "$DOC13" \
   && grep -Fq 'next_attempt_mono = NULL' "$DOC13"; then
  note "PASS  DOC-13 §3 PERMANENT landing (ST-180, last_error_class recorded) anchor present"
else
  note "FAIL  DOC-13 §3 PERMANENT landing anchor missing"
  fail=1
fi

# 11. normative anchor: R-112 PERMANENT outcomes leave the counter unchanged
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 excludes PERMANENT outcomes from the increment"
else
  note "FAIL  R-112 PERMANENT-exclusion anchor missing"
  fail=1
fi

# 12. the fix: DOC-13 §1 ERR-019 row must carry the full blocklisted contract
row="$(grep -E '^\| ERR-019 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-019 row states: $2"
  else
    note "FAIL  ERR-019 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-019 row not found in DOC-13 §1"
  fail=1
else
  check 'matches'                                           'blocklist-matching producer'
  check '[CFG-037]'                                         'CFG-037 citation'
  check 'glob pattern'                                      'glob-pattern producer (matched per [R-043])'
  check '[R-043]'                                           'R-043 citation for glob matching'
  check '[R-131]'                                           'R-131 citation'
  check 'terminates the chain at that hop'                  'chain terminates at that hop'
  check 'outcome PERMANENT'                                 'PERMANENT outcome'
  check "error_class='ERR-019'"                             'error_class ERR-019'
  check 'not an ST-190'                                     'not an ST-190 exclusion carve-out'
  check 'ST-190/`BLOCKLIST` exclusion'                      'ST-190/BLOCKLIST exclusion named'
  check '[DOC-06 §5]'                                       'DOC-06 §5 citation for the ingestion-time landing'
  check 'source URL'                                        'source URL landing'
  check '→ ST-180'                                          'ST-180 landing'
  check "urls.last_error_class='ERR-019'"                   'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                       'next_attempt_mono=NULL (no backoff timer)'
  check 'no retry'                                          'no retry on the PERMANENT landing'
  check '[§3]'                                              '§3 citation'
  check '[AC-056(c)]'                                       'AC-056(c) citation'
  check '[AC-067]'                                          'AC-067 citation'
  check '[DOC-09 §4]'                                       'DOC-09 §4 citation'
  check 'target never fetched'                              'target never fetched'
  check 'redirect_chain'                                    'refused hop in redirect_chain'
  check '[R-133]'                                           'R-133 citation for redirect_chain'
  check 'no URL Record created for the unfetched target'    'no URL Record for the unfetched target'
  check '[R-062]'                                           'R-062 citation for no target Record'
  check 'consecutive_failures'                              'consecutive_failures treatment'
  check 'left unchanged'                                    'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                           'R-112 citation for the counter exclusion'
  check 'MUST NOT be bypassable by redirects'               'blocklist not bypassable by redirects invariant'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
