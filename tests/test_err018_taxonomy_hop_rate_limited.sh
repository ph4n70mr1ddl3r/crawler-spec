#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-182):
#   The DOC-13 §1 error-taxonomy row for ERR-018 (HOP_RATE_LIMITED)
#   states the >[CFG-035] politeness-window hop abort and the
#   budget-conditioned floor, but omits most of the landing
#   contract that R-051, R-112, R-131, R-133, R-144, §3, AC-055,
#   AC-085 and AC-102 all mandate:
#     * producers: a redirect hop whose target Host politeness
#       window would delay the send beyond [CFG-035] (adversarial
#       Crawl-delay) [R-102], [R-131] — and, identically, a
#       politeness wait exceeding [CFG-035] on the [R-144] 304
#       cache-miss unconditional refetch [R-144];
#     * classification: outcome RETRYABLE, error_class ERR-018
#       [R-131], [AC-055];
#     * pre-send abort: no request is sent to the target Host,
#       no Host unit is held [R-051], and no fetch worker is held
#       for the over-threshold wait [AC-055];
#     * recording: on a redirect hop the refused hop is recorded
#       in the source's redirect_chain [R-133];
#     * landing: ordinary [§3] backoff, floored by
#       max(next_attempt_mono, target_host.next_allowed_fetch_at_mono)
#       only on the ST-150 landing (attempts < [CFG-020]); at
#       budget exhaustion ST-180 with
#       urls.last_error_class='ERR-018' and
#       urls.next_attempt_mono=NULL — the floor never lands on a
#       DEAD record [§3], [AC-085], [AC-102];
#     * counter: consecutive_failures is left unchanged on
#       either Host — the wait reflects the target Host's own
#       Crawl-delay and the last exchange ran against the
#       redirecting Host; penalizing either would be wrong
#       [R-112]. ERR-018 is RETRYABLE yet absent from the [R-112]
#       increment set {ERR-001 transient, ERR-002, ERR-003,
#       ERR-005, ERR-006, ERR-012, ERR-013}, unlike its retryable
#       siblings ERR-005/ERR-006 which increment on either landing;
#     * carve-out: a capacity wait (all [CFG-009] target-Host
#       units in use) is not ERR-018 and needs no threshold
#       [R-131].
#   An implementer building the classifier against the taxonomy
#   table alone cannot learn: that the [R-144] refetch producer
#   exists; that no request, Host unit or fetch worker is held;
#   that the refused hop goes into redirect_chain; that the
#   budget-exhausted landing records last_error_class='ERR-018';
#   or — most misleadingly, because every sibling retryable row
#   (ERR-001/002/003/005/006/012/013) increments the host counter
#   on either landing — that ERR-018 must NOT increment
#   consecutive_failures on either Host. It may penalize the
#   target Host for its own Crawl-delay or the redirecting Host
#   for a failure it did not cause, failing AC-055/AC-085/AC-102
#   even though it floors the within-budget timer correctly.
#   (AC-102 already pinned the budget-conditioned floor; this
#   test pins the rest of the row's contract.)
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [R-131] step 3: >[CFG-035] politeness wait aborts the
#      chain RETRYABLE/ERR-018 instead of holding a worker;
#      capacity waits need no threshold.                   [anchor]
#   2. [DOC-09 §4] 3xx-hop-delayed row: retryable ERR-018,
#      budget-conditioned landing, no worker held.          [anchor]
#   3. [R-144] 304 cache-miss refetch: >[CFG-035] wait aborts
#      RETRYABLE/ERR-018 exactly like a redirect hop.       [anchor]
#   4. [§3] ERR-018 floor: max(backoff, target window open),
#      ST-150 only; budget test precedes it.                [anchor]
#   5. [AC-055] RETRYABLE/ERR-018, no Host unit, no worker
#      held for the over-threshold wait.                    [anchor]
#   6. [AC-085] budget-exhausted landing: ST-180,
#      last_error_class='ERR-018', NULL timer.               [anchor]
#   7. [AC-102] taxonomy row must agree with §3: floor only
#      on the ST-150 RETRYABLE landing.                      [anchor]
#   8. [R-112] ERR-018 leaves both Hosts' counters unchanged,
#      with the Crawl-delay/redirecting-Host rationale.     [anchor]
#   9. [R-133] rate-limit abort recorded in redirect_chain;
#      refusal-terminated chain ends with refused target.   [anchor]
#  10. [T-2] over-threshold abort holds NO Host unit at
#      completion.                                          [anchor]
#  11. The DOC-13 §1 ERR-018 row states the full contract:
#      both producers, RETRYABLE/error_class='ERR-018', no
#      request/unit/worker held, redirect_chain recording,
#      backoff-then-window floor on ST-150 only, ST-180 with
#      last_error_class and NULL timer at exhaustion, the
#      consecutive_failures exclusion for either Host, and
#      the capacity-wait carve-out.                          [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC11="$root/spec/12-storage-model.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC17="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-018 taxonomy hop-rate-limited regression test (AC-182) =="

# 1. normative anchor: R-131 step 3 (>CFG-035 abort; capacity carve-out)
if grep -Fq 'the chain is aborted as RETRYABLE with error_class ERR-018' "$DOC09" \
   && grep -Fq 'instead of holding a fetch worker for the wait [G-4]: source URL →' "$DOC09" \
   && grep -Fq 'A capacity wait (all' "$DOC09" \
   && grep -Fq 'needs no such threshold:' "$DOC09"; then
  note "PASS  R-131 step-3 >CFG-035 abort + capacity-wait carve-out anchor"
else
  note "FAIL  R-131 step-3 anchor missing"
  fail=1
fi

# 2. normative anchor: DOC-09 §4 3xx-hop-delayed row
if grep -Fq '| 3xx hop delayed > [CFG-035] by target Host politeness | retryable | chain aborts, ERR-018 [R-131];' "$DOC09" \
   && grep -Fq 'no fetch worker is held for the over-threshold wait [AC-055]' "$DOC09"; then
  note "PASS  DOC-09 §4 hop-delayed row anchor"
else
  note "FAIL  DOC-09 §4 hop-delayed row anchor missing"
  fail=1
fi

# 3. normative anchor: R-144 refetch producer aborts identically
if grep -Fq 'would exceed [CFG-035] aborts the attempt RETRYABLE/ERR-018 exactly like' "$DOC09" \
   && grep -Fq 'of a hop abort [R-131]/[DOC-13 §1] on the current attempt. If the unconditional refetch also returns 304,' "$DOC09"; then
  note "PASS  R-144 refetch ERR-018 producer anchor"
else
  note "FAIL  R-144 refetch anchor missing"
  fail=1
fi

# 4. normative anchor: DOC-13 §3 floor is max(backoff, window), ST-150 only
if grep -Fq 'next_attempt_mono = max(next_attempt_mono, target_host.next_allowed_fetch_at_mono)' "$DOC13" \
   && grep -Fq 'if attempts ≥ CFG-020:' "$DOC13"; then
  note "PASS  DOC-13 §3 ERR-018 max() floor anchor"
else
  note "FAIL  DOC-13 §3 ERR-018 floor anchor missing"
  fail=1
fi

# 5. normative anchor: AC-055 no unit / no worker held
if grep -Fq 'aborts the chain with outcome=RETRYABLE and error_class=ERR-018' "$DOC17" \
   && grep -Fq 'no Host concurrency unit is held during any politeness or capacity wait [R-051]' "$DOC17" \
   && grep -Fq 'no fetch worker is held for an over-threshold wait' "$DOC17"; then
  note "PASS  AC-055 no-unit/no-worker anchor"
else
  note "FAIL  AC-055 anchor missing"
  fail=1
fi

# 6. normative anchor: AC-085 budget-exhausted ST-180 records ERR-018, NULL timer
if grep -Fq "sends the source URL to ST-180 with \`urls.last_error_class='ERR-018'\`" "$DOC17" \
   && grep -Fq "floor on \`next_attempt_mono\` applies only to a RETRYABLE landing in ST-150, never to a budget-exhausted landing in ST-180" "$DOC17"; then
  note "PASS  AC-085 budget-exhausted ERR-018 landing anchor"
else
  note "FAIL  AC-085 anchor missing"
  fail=1
fi

# 7. normative anchor: AC-102 taxonomy row must agree with §3
if grep -Fq 'summaries — the [DOC-13 §1] taxonomy row and the [DOC-09 §4] classification row — MUST agree with the normative [DOC-13 §3] retry procedure' "$DOC17"; then
  note "PASS  AC-102 taxonomy-row/§3 agreement anchor"
else
  note "FAIL  AC-102 anchor missing"
  fail=1
fi

# 8. normative anchor: R-112 ERR-018 excluded from the increment set, either Host
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'ERR-013}. ERR-010 (deferral), ERR-018 (hop politeness abort' \
   && printf '%s' "$r112" | grep -Fq "penalizing either Host's failure history would be wrong" \
   && printf '%s' "$r112" | grep -Fq 'and every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 ERR-018 both-Hosts counter exclusion anchor"
else
  note "FAIL  R-112 ERR-018 anchor missing"
  fail=1
fi

# 9. normative anchor: R-133 refused rate-limit hop is recorded
if grep -Fq 'rate-limit abort [ERR-018]' "$DOC09" \
   && grep -Fq 'a chain terminated at a refusal ends with the refused hop target' "$DOC09"; then
  note "PASS  R-133 redirect_chain rate-limit recording anchor"
else
  note "FAIL  R-133 anchor missing"
  fail=1
fi

# 10. normative anchor: T-2 pre-send abort holds NO Host unit at completion
if grep -Fq 'or an over-threshold politeness wait ([ERR-018]) — holds NO Host unit at completion' "$DOC11"; then
  note "PASS  T-2 no-Host-unit-at-completion anchor"
else
  note "FAIL  T-2 anchor missing"
  fail=1
fi

# 11. the fix: DOC-13 §1 ERR-018 row must carry the full contract
row="$(grep -E '^\| ERR-018 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-018 row states: $2"
  else
    note "FAIL  ERR-018 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-018 row not found in DOC-13 §1"
  fail=1
else
  check 'redirect hop whose target Host politeness window would delay the send beyond [CFG-035]' 'redirect-hop >CFG-035 producer'
  check 'adversarial Crawl-delay'                                          'adversarial Crawl-delay example'
  check "outcome RETRYABLE and \`error_class='ERR-018'\`"                  'RETRYABLE/ERR-018 classification'
  check '[R-131]'                                                          'R-131 citation for the hop abort'
  check '[AC-055]'                                                         'AC-055 citation for the hop abort'
  check 'also a politeness wait that would exceed [CFG-035] on the [R-144]' 'R-144 refetch producer'
  check 'cache-miss unconditional refetch aborts the attempt RETRYABLE/ERR-018 exactly like a redirect hop' 'R-144 refetch aborts identically'
  check '[R-144]'                                                          'R-144 citation for the refetch producer'
  check 'no request is sent to the target Host'                            'no request sent to the target Host'
  check 'no Host unit is held'                                             'no Host unit held'
  check '[R-051]'                                                          'R-051 citation for no Host unit'
  check 'no fetch worker is held for the over-threshold wait'              'no fetch worker held for the wait'
  check "on a redirect hop the refused hop is recorded in the source's \`redirect_chain\`" 'refused hop recorded in redirect_chain'
  check '[R-133]'                                                          'R-133 citation for redirect_chain recording'
  check 'RETRYABLE under the ordinary [§3] procedure'                      'ordinary §3 retry procedure'
  check 'backoff `next_attempt_mono` floored at the target Host'           'backoff floored at the target window opening (ST-150)'
  check 'max(next_attempt_mono, target_host.next_allowed_fetch_at_mono)'        'floor is max(backoff, target window opening)'
  check "urls.last_error_class='ERR-018'"                                  'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                                      'next_attempt_mono=NULL on budget-exhausted landing'
  check 'the floor never applies to a DEAD record'                         'floor never lands on a DEAD record'
  check '[§3]'                                                             '§3 citation'
  check '[AC-085]'                                                         'AC-085 citation'
  check '[AC-102]'                                                         'AC-102 citation'
  check 'consecutive_failures'                                             'consecutive_failures treatment'
  check 'left unchanged on either Host'                                    'counter unchanged on either Host (not just the target)'
  check "penalizing either Host's failure history would be wrong"          'R-112 either-Host rationale'
  check '[R-112]'                                                          'R-112 citation for the counter exclusion'
  check 'a capacity wait (all [CFG-009] target-Host units in use) is not ERR-018' 'capacity-wait carve-out'
  check 'needs no threshold and holds no Host unit'                        'capacity wait needs no threshold / holds no unit'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
