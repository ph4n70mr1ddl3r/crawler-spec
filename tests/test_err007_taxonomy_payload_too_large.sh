#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-181):
#   The DOC-13 §1 error-taxonomy row for ERR-007 (PAYLOAD_TOO_LARGE)
#   states the [FR-023] wire-size cap and the [R-310]
#   decompression-bomb case, but omits the full landing contract
#   that FR-023, R-112, R-140, R-158, R-310, §3, AC-022 and
#   AC-052 all mandate:
#     * producers: a body exceeding [CFG-016] on the wire,
#       aborted and discarded mid-stream [FR-023], [AC-022]; and
#       a decoded-size overflow — decoded size counts toward
#       [CFG-016] and decoding streams MUST abort as soon as the
#       running byte count exceeds it [R-310], [AC-022];
#     * classification: outcome PERMANENT with error_class
#       ERR-007 for the wire case, and identically for the
#       decoded case [FR-023], [R-310];
#     * landing: the URL lands ST-180 immediately with
#       urls.last_error_class='ERR-007' and
#       urls.next_attempt_mono=NULL, no retry [§3];
#     * disposition: no partial payload persisted [FR-023],
#       [R-310], and the over-cap payload never reaches parsing
#       [R-158];
#     * counter: consecutive_failures is left unchanged — every
#       PERMANENT outcome leaves it unchanged [R-112];
#     * carve-out: an unknown Content-Encoding is ERR-013, not
#       ERR-007 [R-140].
#   An implementer building the classifier against the taxonomy
#   table alone cannot learn: that the wire-size case is itself
#   PERMANENT (the row states PERMANENT only inside the [R-310]
#   parenthetical); that the URL lands ST-180 immediately with
#   the class recorded and no backoff timer; that the host
#   counter is untouched; or that the payload never reaches
#   parsing. It may re-arm a backoff timer on the ST-180 record
#   (violating the "non-NULL next_attempt_mono only in ST-150"
#   invariant [AC-085]), increment consecutive_failures for a
#   PERMANENT outcome [R-112], or persist/parse the over-cap
#   payload, failing [AC-022].
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [FR-023] wire-size cap: PERMANENT/ERR-007, discard, no
#      partial persistence.                                   [anchor]
#   2. [R-310] decoded size counts toward [CFG-016], abort as
#      soon as the running count exceeds it, identically
#      PERMANENT/ERR-007 with no partial payload.             [anchor]
#   3. [CFG-016] cap applies to decoded payload as well as wire
#      body, identically classified.                          [anchor]
#   4. [AC-022] CFG-016+1 wire case and gzip decoded case both
#      abort identically, PERMANENT/ERR-007, nothing persisted.[anchor]
#   5. [§3] PERMANENT outcome -> ST-180 with last_error_class
#      recorded.                                              [anchor]
#   6. [R-112] every PERMANENT outcome leaves
#      consecutive_failures unchanged.                        [anchor]
#   7. [R-158] pages over [CFG-016] never reach parsing.      [anchor]
#   8. [R-140] unknown Content-Encoding => ERR-013.           [anchor]
#   9. The DOC-13 §1 ERR-007 row states the full contract:
#      both producers, PERMANENT/error_class='ERR-007' for the
#      wire case and identically for the decoded case, ST-180
#      landing with last_error_class and next_attempt_mono=NULL,
#      no retry, no partial payload persisted, never reaches
#      parsing, consecutive_failures exclusion, and the
#      ERR-013 unknown-encoding carve-out.                    [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC04="$root/spec/05-functional-requirements.md"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC10="$root/spec/11-parsing-and-extraction.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC14="$root/spec/15-configuration.md"
DOC16="$root/spec/17-security-and-abuse-prevention.md"
DOC17="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-007 taxonomy payload-too-large regression test (AC-181) =="

# 1. normative anchor: FR-023 PERMANENT/ERR-007 wire-size cap, no partial persistence
if grep -Fq 'The system MUST abort and discard a body exceeding [CFG-016] — whether the excess is in the wire bytes or in the decoded bytes ([R-310] counts decoded bytes toward the cap) — classifying the outcome PERMANENT with error_class ERR-007 [DOC-13 §1]; partial data MUST NOT be persisted.' "$DOC04"; then
  note "PASS  FR-023 PERMANENT/ERR-007 wire-size anchor"
else
  note "FAIL  FR-023 anchor missing"
  fail=1
fi

# 2. normative anchor: R-310 decoded-size decompression-bomb case
if grep -Fq -e '- R-310: Decompression bomb defense: decoded size counts toward [CFG-016];' "$DOC16" \
   && grep -Fq 'decoding streams MUST abort as soon as the running byte count exceeds it.' "$DOC16" \
   && grep -Fq 'The abort is classified identically to [FR-023]: outcome PERMANENT,' "$DOC16" \
   && grep -Fq 'error_class ERR-007, and no partial payload is persisted.' "$DOC16"; then
  note "PASS  R-310 decoded-size identical-classification anchor"
else
  note "FAIL  R-310 anchor missing"
  fail=1
fi

# 3. normative anchor: CFG-016 cap applies to decoded payload as well as wire body
if grep -Fq 'the cap applies to the decoded Payload as well as the wire body: [R-310] decompression-bomb defense' "$DOC14"; then
  note "PASS  CFG-016 decoded+wire cap anchor"
else
  note "FAIL  CFG-016 anchor missing"
  fail=1
fi

# 4. normative anchor: AC-022 wire and gzip decoded cases abort identically
if grep -Fq 'Payload of CFG-016+1 bytes aborted mid-stream; nothing persisted for it; ERR-007 recorded [FR-024]. A gzip body whose *decoded* size exceeds [CFG-016] aborts identically (the running byte count is checked during decode) — PERMANENT, ERR-007, no partial payload persisted [R-310].' "$DOC17"; then
  note "PASS  AC-022 wire + decoded abort anchor"
else
  note "FAIL  AC-022 anchor missing"
  fail=1
fi

# 5. normative anchor: DOC-13 §3 PERMANENT landing records the class
if grep -Fq 'on PERMANENT outcome:' "$DOC13" \
   && grep -Fq "(\`urls.last_error_class\` recorded," "$DOC13"; then
  note "PASS  DOC-13 §3 PERMANENT landing (ST-180, last_error_class recorded) anchor present"
else
  note "FAIL  DOC-13 §3 PERMANENT landing anchor missing"
  fail=1
fi

# 6. normative anchor: R-112 PERMANENT exclusion
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 PERMANENT exclusion"
else
  note "FAIL  R-112 anchor missing"
  fail=1
fi

# 7. normative anchor: R-158 over-cap pages never reach parsing
if grep -Fq -e '- R-158: Pages > [CFG-016] never reach parsing [FR-023].' "$DOC10"; then
  note "PASS  R-158 never-reach-parsing anchor"
else
  note "FAIL  R-158 anchor missing"
  fail=1
fi

# 8. normative anchor: R-140 unknown Content-Encoding => ERR-013
if grep -Fq 'unknown encodings ⇒ ERR-013 (retryable once, then permanent)' "$DOC09"; then
  note "PASS  R-140 unknown-encoding ERR-013 anchor"
else
  note "FAIL  R-140 anchor missing"
  fail=1
fi

# 9. the fix: DOC-13 §1 ERR-007 row must carry the full contract
row="$(grep -E '^\| ERR-007 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-007 row states: $2"
  else
    note "FAIL  ERR-007 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-007 row not found in DOC-13 §1"
  fail=1
else
  check '[FR-023] wire-size cap'                                    'FR-023 wire-size producer'
  check 'abort and discard a body exceeding [CFG-016] mid-stream'   'wire body exceeding CFG-016 aborted mid-stream'
  check 'classifying the outcome PERMANENT'                         'wire case classified PERMANENT'
  check "error_class='ERR-007'"                                     'wire case error_class ERR-007'
  check '[AC-022]'                                                  'AC-022 citation'
  check 'decompression-bomb'                                        'R-310 decompression-bomb producer'
  check 'decoded size counts toward [CFG-016]'                      'decoded size counts toward CFG-016'
  check 'MUST abort as soon as the running byte count exceeds it'   'abort as soon as running decoded count exceeds cap'
  check 'classified identically to [FR-023]'                        'decoded case classified identically to FR-023'
  check '[R-310]'                                                   'R-310 citation'
  check 'highest precedence [R-000]'                                'R-310 security-rule precedence'
  check '→ ST-180 immediately'                                      'ST-180 landing'
  check "urls.last_error_class='ERR-007'"                           'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                               'next_attempt_mono=NULL (no backoff timer)'
  check 'no retry'                                                  'no retry on the PERMANENT landing'
  check '[§3]'                                                      '§3 citation'
  check 'no partial payload persisted'                              'no partial payload persisted'
  check 'never reaches parsing'                                     'over-cap payload never reaches parsing'
  check '[R-158]'                                                   'R-158 citation for never-reach-parsing'
  check 'consecutive_failures'                                      'consecutive_failures treatment'
  check 'left unchanged'                                            'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                                   'R-112 citation for the counter exclusion'
  check 'unknown `Content-Encoding` is `ERR-013`, not `ERR-007`'    'unknown-encoding ERR-013 carve-out'
  check '[R-140]'                                                   'R-140 citation for the carve-out'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
