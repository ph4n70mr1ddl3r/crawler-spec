#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-178):
#   The DOC-13 §1 error-taxonomy row for ERR-011 (REDIRECT_LOOP /
#   TOO_MANY_REDIRECTS) read only "also covers 3xx responses with a
#   missing or unparsable `Location`, and hop targets that are not
#   acceptable absolute http(s) URLs after RFC 3986 §5 resolution
#   (e.g. `ftp:`, `data:`, userinfo) [R-130], [DOC-09 §4]" — omitting
#   the producers and the full landing contract that R-130, R-132,
#   R-133, CFG-017, AC-020, AC-021, AC-028, AC-056(b), AC-061(c) and
#   R-062 all mandate:
#     * producers: (i) loop — a hop target whose identity equals the
#       original identity or repeats any earlier hop target's identity
#       within the chain, stopping at the first repetition [R-132];
#       (ii) redirect-cap exhaustion — following 301/302/303/307/308
#       up to [CFG-017] hops [R-130], [AC-020]; (iii) a 3xx with a
#       missing or unparsable `Location` [AC-028]; (iv) an
#       unacceptable resolved target — not an acceptable absolute
#       http(s) URL after RFC 3986 §5 resolution (disallowed scheme
#       or userinfo) [R-130], [AC-056(b)]; (v) a 3xx outside the
#       followable set (e.g. 300), with or without a `Location`;
#     * landing: outcome PERMANENT with error_class='ERR-011'; the
#       source URL lands ST-180 with urls.last_error_class='ERR-011'
#       and urls.next_attempt_mono=NULL, no retry [§3];
#     * disposition: no follow — the unfollowed/unfetched hop target
#       receives no URL Record and the outcome is recorded on the
#       source only [R-062], [AC-061(c)];
#     * redirect_chain [R-133]: a parsable `Location` that yields an
#       identity is recorded (including a loop-refused target equal
#       to the original identity); a missing/broken `Location`
#       leaves nothing to record;
#     * counter: consecutive_failures is left unchanged — ERR-011 is
#       absent from the RETRYABLE increment set and every PERMANENT
#       outcome leaves it unchanged [R-112];
#     * carve-outs: an out-of-scope hop target is ERR-015, not
#       ERR-011 [DOC-09 §4]; a 304 is not this case (success-unchanged
#       with a usable stored payload, else PERMANENT/ERR-014 on the
#       double-304 cache miss [R-144]).
#   An implementer building the classifier against the taxonomy table
#   alone gets none of this: it cannot learn the loop or cap
#   producers at all (the row's name hints at them but states no
#   [CFG-017] cap, no first-repetition rule), blanket-applies the
#   missing-`Location` sub-case to the unfollowable-`300` case or
#   swallows out-of-scope (`ERR-015`) and `304` (`ERR-014`) cases into
#   `ERR-011`; discards the PERMANENT outcome, the source's ST-180
#   landing and the class/timer fields; creates a Record (or an
#   upsert) for the unfollowed 6th hop / refused loop-back target
#   [AC-020], [AC-021]; drops the `redirect_chain` audit trail — or,
#   for a loop back to the original identity, suppresses it as "the
#   requested URL" [R-133]; records a phantom identity for a
#   missing/broken `Location`; re-arms a backoff timer on the ST-180
#   source (violating the "non-NULL next_attempt_mono only in ST-150"
#   invariant [AC-085]); or keys the [R-112] increment on the failure
#   alone and wrongly increments consecutive_failures for a PERMANENT
#   outcome.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [R-130] followable set up to [CFG-017]; unacceptable target
#      PERMANENT/ERR-011; non-followable 3xx PERMANENT/ERR-011 with
#      or without `Location`; `304` carve-out to ERR-014.       [anchor]
#   2. [R-132] loop detection at first repetition (A→B→A).       [anchor]
#   3. [R-133] redirect_chain: loop/cap/unfollowable/unacceptable
#      recorded when parsable; missing/broken records nothing;
#      loop-back to original still recorded.                    [anchor]
#   4. [AC-020] cap exhaustion PERMANENT/ERR-011; un-followed 6th
#      target in redirect_chain.                                [anchor]
#   5. [AC-021] loop at first repetition; refused loop-back hop
#      target in redirect_chain.                                [anchor]
#   6. [AC-028] missing/unparsable Location PERMANENT/ERR-011,
#      no follow.                                               [anchor]
#   7. [AC-056(b)] non-http(s) scheme/userinfo PERMANENT/ERR-011,
#      no follow, refused target in redirect_chain.             [anchor]
#   8. [DOC-09 §4] non-followable row (per cause; ERR-015 for
#      out-of-scope), missing-Location row, outside-followable-set
#      row.                                                     [anchor]
#   9. [R-062] loop/cap [ERR-011] aborted chain has no fetched final
#      target; outcome on source only; unfetched hop gets no Record. [anchor]
#  10. [AC-061(c)] aborted chain creates no target Record; failure
#      and redirect_chain on source only.                       [anchor]
#  11. [CFG-017] max_redirects parameter row.                   [anchor]
#  12. [§3] PERMANENT outcome -> ST-180 with last_error_class
#      recorded.                                                [anchor]
#  13. [R-112] every PERMANENT outcome leaves consecutive_failures
#      unchanged.                                               [anchor]
#  14. The DOC-13 §1 ERR-011 row states the full contract:
#      loop producer [R-132] with first-repetition rule, cap
#      producer [CFG-017]/[R-130], missing/unparsable Location
#      producer, unacceptable-target producer (RFC 3986 §5,
#      non-http(s) scheme/userinfo), non-followable-3xx producer,
#      PERMANENT/error_class='ERR-011', ST-180 source landing with
#      last_error_class and next_attempt_mono=NULL, no retry [§3],
#      no follow/no Record for the unfollowed target [R-062],
#      redirect_chain recording incl. the missing-Location and
#      loop-back nuances [R-133], the consecutive_failures exclusion
#      [R-112], the ERR-015 out-of-scope carve-out, and the 304 /
#      ERR-014 carve-out [R-144].                               [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC07="$root/spec/08-url-lifecycle-state-machine.md"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC14="$root/spec/15-configuration.md"
DOC18="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-011 taxonomy redirect-loop regression test (AC-178) =="

# 1. normative anchor: R-130 followable set, unacceptable target, 304 carve-out
if grep -Fq 'Follow 301, 302, 303, 307, 308 up to [CFG-017] hops' "$DOC09" \
   && grep -Fq 'is not an acceptable absolute http(s) URL after resolution (disallowed' "$DOC09" \
   && grep -Fq 'PERMANENT and error_class ERR-011 (unacceptable target)' "$DOC09" \
   && grep -Fq "outside the followable set (e.g. \`300\`) likewise terminates the attempt" "$DOC09" \
   && grep -Fq "PERMANENT/ERR-011, with or without a \`Location\`" "$DOC09" \
   && grep -Fq 'PERMANENT/ERR-014 on the [R-144] double-304 cache-miss' "$DOC09"; then
  note "PASS  R-130 followable set / unacceptable target / non-followable 3xx / 304 carve-out"
else
  note "FAIL  R-130 anchor missing"
  fail=1
fi

# 2. normative anchor: R-132 loop detection at first repetition
if grep -Fq 'a hop target whose identity equals the' "$DOC09" \
   && grep -Fq 'original identity or repeats any earlier hop target' "$DOC09" \
   && grep -Fq 'stop, ERR-011 (the check fires at the first such repetition' "$DOC09" \
   && grep -Fq "A→B→A is caught when the second hop target \`A\` is seen" "$DOC09"; then
  note "PASS  R-132 loop detection at first repetition (A→B→A)"
else
  note "FAIL  R-132 loop anchor missing"
  fail=1
fi

# 3. normative anchor: R-133 redirect_chain recording nuances
if grep -Fq 'redirect-cap exhaustion, an unfollowable final 3xx status, or an unacceptable resolved target' "$DOC09" \
   && grep -Fq "each recorded when its parsable \`Location\` yields an identity (a non-http(s) or userinfo target has no URL Identity [R-001], [R-002], so for those the resolved absolute URL *string* is recorded in its place [AC-056(b)])" "$DOC09" \
   && grep -Fq 'a loop-refused hop target that happens to equal the original identity is still recorded' "$DOC09"; then
  note "PASS  R-133 redirect_chain recording (parsable recorded, broken nothing, loop-back recorded)"
else
  note "FAIL  R-133 redirect_chain anchor missing"
  fail=1
fi

# 4. normative anchor: AC-020 cap exhaustion
if grep -Fq "6-hop redirect chain with CFG-017=5 follows 5 hops and refuses the 6th \`Location\`; outcome=PERMANENT with error_class=ERR-011 recorded [R-130]; the un-followed 6th \`Location\` target is recorded in the source" "$DOC18"; then
  note "PASS  AC-020 cap exhaustion (PERMANENT/ERR-011, un-followed 6th in redirect_chain)"
else
  note "FAIL  AC-020 anchor missing"
  fail=1
fi

# 5. normative anchor: AC-021 loop at first repetition
if grep -Fq 'Redirect loop (A→B→A) detected at first repetition — the hop target equal to the original identity counts [R-132]; the refused loop-back hop target appears in the source' "$DOC18"; then
  note "PASS  AC-021 loop at first repetition (loop-back target in redirect_chain)"
else
  note "FAIL  AC-021 anchor missing"
  fail=1
fi

# 6. normative anchor: AC-028 missing/unparsable Location
if grep -Fq "A 3xx response with a missing or unparsable \`Location\` header yields outcome=PERMANENT with error_class=ERR-011; no follow occurs [DOC-09 §4]." "$DOC18"; then
  note "PASS  AC-028 missing/unparsable Location (PERMANENT/ERR-011, no follow)"
else
  note "FAIL  AC-028 anchor missing"
  fail=1
fi

# 7. normative anchor: AC-056(b) unacceptable scheme/userinfo
if grep -Fq "(b) a \`Location\` with a non-http(s) scheme or userinfo yields outcome=PERMANENT, error_class=ERR-011, no follow, and the refused target appears in the source" "$DOC18"; then
  note "PASS  AC-056(b) non-http(s)/userinfo (PERMANENT/ERR-011, no follow, in redirect_chain)"
else
  note "FAIL  AC-056(b) anchor missing"
  fail=1
fi

# 8. normative anchor: DOC-09 §4 ERR-011 rows
if grep -Fq "| 3xx non-followable (loop/cap/out-of-scope) | per cause | ERR-011, or ERR-015 for out-of-scope targets [R-030]; source → ST-180 with \`urls.last_error_class\` set to the cause's class and \`urls.next_attempt_mono=NULL\` — despite this row's physical position, the loop/cap causes are evaluated **after** the four gate rows below and before the politeness row per scope rule (2) (a hop failing a gate classifies by that gate, not ERR-011 under [R-132]); the out-of-scope cause retains its gate-2 precedence [AC-183]; Host \`consecutive_failures\` left unchanged (the PERMANENT outcome) [R-112]; no URL Record created for the unfetched target [R-062], the refused hop recorded in \`redirect_chain\` [R-133] |" "$DOC09" \
   && grep -Fq "| 3xx without parsable \`Location\` | permanent | ST-180 with \`urls.last_error_class='ERR-011'\` and \`urls.next_attempt_mono=NULL\` (missing, unparsable, or non-http(s) target [R-130]); Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; target never fetched and no URL Record created for the unfetched target [R-062] — a missing/unparsable \`Location\` leaves nothing to record in \`redirect_chain\`, a parsable one IS recorded [R-133] |" "$DOC09" \
   && grep -Fq "| 3xx outside the followable set (e.g. 300) | permanent | ST-180 with \`urls.last_error_class='ERR-011'\` and \`urls.next_attempt_mono=NULL\`, with or without a \`Location\` [R-130]; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112]; target never fetched and no URL Record created for the unfetched target [R-062], a parsable \`Location\` recorded in \`redirect_chain\` [R-133];" "$DOC09"; then
  note "PASS  DOC-09 §4 ERR-011 rows (non-followable per-cause, missing Location, outside followable set)"
else
  note "FAIL  DOC-09 §4 ERR-011-row anchor missing"
  fail=1
fi

# 9. normative anchor: R-062 loop/cap aborted chain, no target Record
if grep -Fq 'or loop/cap exhaustion' "$DOC07" \
   && grep -Fq '[ERR-011]) has no fetched final target: the outcome is recorded on the' "$DOC07" \
   && grep -Fq 'the unfetched hop URL receives no URL Record' "$DOC07"; then
  note "PASS  R-062 no-target-Record anchor present (loop/cap ERR-011 named)"
else
  note "FAIL  R-062 no-target-Record anchor missing"
  fail=1
fi

# 10. normative anchor: AC-061(c) aborted chain creates no target Record
if grep -Fq "a chain aborted before sending to its final target (e.g. an ERR-017 robots-blocked hop) creates no target URL Record — the failure and \`redirect_chain\` are recorded on the source only" "$DOC18"; then
  note "PASS  AC-061(c) aborted-chain no-target-Record anchor present"
else
  note "FAIL  AC-061(c) anchor missing"
  fail=1
fi

# 11. normative anchor: CFG-017 max_redirects parameter row
if grep -Fq '| CFG-017 | max_redirects | int | 5 | 0–10 |' "$DOC14"; then
  note "PASS  CFG-017 max_redirects anchor present"
else
  note "FAIL  CFG-017 anchor missing"
  fail=1
fi

# 12. normative anchor: DOC-13 §3 PERMANENT landing records the class
if grep -Fq 'on PERMANENT outcome:' "$DOC13" \
   && grep -Fq "(\`urls.last_error_class\` recorded," "$DOC13" \
   && grep -Fq 'next_attempt_mono = NULL' "$DOC13"; then
  note "PASS  DOC-13 §3 PERMANENT landing (ST-180, last_error_class recorded) anchor present"
else
  note "FAIL  DOC-13 §3 PERMANENT landing anchor missing"
  fail=1
fi

# 13. normative anchor: R-112 PERMANENT outcomes leave the counter unchanged
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 excludes PERMANENT outcomes from the increment"
else
  note "FAIL  R-112 PERMANENT-exclusion anchor missing"
  fail=1
fi

# 14. the fix: DOC-13 §1 ERR-011 row must carry the full contract
row="$(grep -E '^\| ERR-011 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-011 row states: $2"
  else
    note "FAIL  ERR-011 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-011 row not found in DOC-13 §1"
  fail=1
else
  check 'loop'                                                    'loop producer'
  check 'equals the original identity or repeats any earlier hop target' 'loop identity condition [R-132]'
  check 'first such repetition'                                   'loop stops at first repetition'
  check '[R-132]'                                                 'R-132 citation for loop detection'
  check '[AC-021]'                                                'AC-021 citation for loop at first repetition'
  check 'redirect-cap exhaustion'                                 'redirect-cap producer'
  check 'up to [CFG-017]'                                         'CFG-017 hop cap'
  check '[CFG-017]'                                               'CFG-017 citation'
  check '[AC-020]'                                                'AC-020 citation for cap exhaustion'
  check '301/302/303/307/308'                                     'followable status set [R-130]'
  check 'missing or unparsable'                                   'missing/unparsable Location producer'
  check '[AC-028]'                                                'AC-028 citation for missing Location'
  check 'RFC 3986 §5'                                             'RFC 3986 §5 resolution basis'
  check 'non-http(s)'                                             'non-http(s) scheme producer'
  check 'userinfo'                                                'userinfo producer'
  check '[R-130]'                                                 'R-130 citation'
  check '[AC-056(b)]'                                             'AC-056(b) citation for unacceptable target'
  check 'outside the followable set'                              'non-followable 3xx producer (e.g. 300)'
  check 'with or without a `Location`'                            'non-followable 3xx applies with or without Location'
  check 'outcome PERMANENT'                                       'PERMANENT outcome'
  check "error_class='ERR-011'"                                   'error_class ERR-011'
  check 'source URL'                                              'source URL landing'
  check '→ ST-180'                                                'ST-180 landing'
  check "urls.last_error_class='ERR-011'"                         'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                             'next_attempt_mono=NULL (no backoff timer)'
  check 'no retry'                                                'no retry on the PERMANENT landing'
  check '[§3]'                                                    '§3 citation'
  check '[DOC-09 §4]'                                             'DOC-09 §4 citation'
  check 'no follow'                                               'no follow of the refused/unfollowed target'
  check 'receives no URL Record'                                  'no URL Record for the unfollowed target'
  check '[R-062]'                                                 'R-062 citation for no target Record'
  check 'recorded on the source only'                             'outcome recorded on the source only'
  check '[AC-061(c)]'                                             'AC-061(c) citation for aborted chain'
  check 'redirect_chain'                                          'refused/unfollowed hop in redirect_chain'
  check '[R-133]'                                                 'R-133 citation for redirect_chain'
  check 'parsable `Location` that yields an identity is recorded' 'parsable-Location recording rule [R-133]'
  check 'leaves nothing to record'                                'missing/broken Location records nothing [R-133]'
  check 'loop-refused hop target that happens to equal the original identity is still recorded' 'loop-back-to-original still recorded [R-133]'
  check 'consecutive_failures'                                    'consecutive_failures treatment'
  check 'left unchanged'                                          'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                                 'R-112 citation for the counter exclusion'
  check 'ERR-015'                                                 'out-of-scope hop is ERR-015, not ERR-011, carve-out'
  check '`304` is not this case'                                  '304 is not an ERR-011 case carve-out'
  check 'ERR-014'                                                 'double-304 lands ERR-014, not ERR-011'
  check '[R-144]'                                                 'R-144 citation for the 304 carve-out'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
