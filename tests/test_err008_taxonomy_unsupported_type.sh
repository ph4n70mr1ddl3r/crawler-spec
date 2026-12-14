#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-180):
#   The DOC-13 §1 error-taxonomy row for ERR-008 (UNSUPPORTED_TYPE)
#   read only "content type outside the effective allowed list
#   ([R-143]: fixed set when [CFG-028]=true, empty when false);
#   not stored or parsed; ST-180 [FR-041]" — omitting the full
#   landing contract that FR-041, R-112, R-143, §3, AC-029,
#   AC-109, AC-117 and DOC-09 §4 all mandate:
#     * producer: a 200-299 response whose non-HTML content type
#       is outside the effective allowed list [R-143] — the fixed
#       set {image/*, application/pdf, text/plain,
#       application/xml, text/xml, application/rss+xml,
#       application/atom+xml} when [CFG-028]=true, empty when
#       [CFG-028]=false; a missing Content-Type is treated as
#       application/octet-stream [R-143] (outside the fixed set);
#     * landing: outcome PERMANENT with error_class='ERR-008';
#       the URL lands ST-180 immediately with
#       urls.last_error_class='ERR-008' and
#       urls.next_attempt_mono=NULL, no retry [§3], [AC-029];
#     * disposition: payload discarded [FR-041] — no blob
#       persisted and no pages row [AC-109], never stored or
#       parsed and never a SUCCESS/ST-130 landing [DOC-09 §4];
#     * recording: the specific status in
#       fetch_events.http_status (=200 in the AC-109 fixture);
#     * counter: consecutive_failures is left unchanged — every
#       PERMANENT outcome leaves it unchanged [R-112];
#     * carve-outs: an HTML type (text/html,
#       application/xhtml+xml [DEC-006]) or a non-HTML type in
#       the effective allowed list is not this case — the
#       payload is stored [FR-043] and lands ST-130 [DOC-09 §4].
#   An implementer building the classifier against the taxonomy
#   table alone cannot learn: that the class is PERMANENT (never
#   budget-conditioned ST-150) with the class recorded and no
#   timer on the ST-180 landing; that the payload is discarded
#   with no blob and no pages row (rather than merely "not
#   stored" while still committing a pages/ST-130 success); the
#   contents of the fixed set or the missing-Content-Type rule;
#   or that the host counter is untouched. It may re-arm a
#   backoff timer on the ST-180 record (violating the "non-NULL
#   next_attempt_mono only in ST-150" invariant [AC-085]),
#   increment consecutive_failures for a PERMANENT outcome
#   [R-112], or store-and-succeed an out-of-list type, failing
#   [AC-029], [AC-109] and [AC-117].
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [R-143] fixed set / empty-when-false list, ERR-008 outside
#      the list, missing Content-Type = application/octet-stream. [anchor]
#   2. [FR-041] outside-list types are PERMANENT/ERR-008 and the
#      payload is discarded.                                   [anchor]
#   3. [DOC-09 §4] 200-299 rows: in-list/HTML success ST-130 vs.
#      out-of-list permanent/ST-180/ERR-008, never ST-130.     [anchor]
#   4. [AC-029] CFG-028=false: no blob, ERR-008 recorded,
#      URL -> ST-180.                                          [anchor]
#   5. [AC-109] PERMANENT landing: last_error_class, NULL timer,
#      http_status=200, no blob, no pages row.                 [anchor]
#   6. [AC-117] / [DEC-006]: out-of-fixed-set type under
#      CFG-028=true is the same discard; HTML gets parsing.    [anchor]
#   7. [§3] PERMANENT outcome -> ST-180 with last_error_class
#      recorded.                                               [anchor]
#   8. [R-112] every PERMANENT outcome leaves
#      consecutive_failures unchanged.                         [anchor]
#   9. The DOC-13 §1 ERR-008 row states the full contract:
#      200-299 non-HTML-outside-list producer with fixed set,
#      empty-when-false and missing-Content-Type rules,
#      PERMANENT/error_class='ERR-008', ST-180 landing with
#      last_error_class and next_attempt_mono=NULL, no retry,
#      payload discarded with no blob/no pages row, http_status
#      recording, consecutive_failures exclusion, and the
#      HTML/in-list ST-130 carve-out.                          [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC02="$root/spec/03-design-decisions.md"
DOC05="$root/spec/05-functional-requirements.md"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC18="$root/spec/18-acceptance-criteria.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-008 taxonomy unsupported-type regression test (AC-180) =="

# 1. normative anchor: R-143 effective allowed list and missing-Content-Type rule
if grep -Fq 'Non-HTML types: sniff Content-Type only; payload stored iff' "$DOC09" \
   && grep -Fq "[CFG-028]=true and the media type is in the fixed set {\`image/*\`," "$DOC09" \
   && grep -Fq "\`application/rss+xml\`, \`application/atom+xml\`} — the **effective allowed list** (empty when" "$DOC09" \
   && grep -Fq '[CFG-028]=false). Types outside the effective allowed list ⇒ ERR-008' "$DOC09" \
   && grep -Fq "header is treated as \`application/octet-stream\`" "$DOC09"; then
  note "PASS  R-143 fixed set / empty-when-false / missing-Content-Type anchors"
else
  note "FAIL  R-143 anchor missing"
  fail=1
fi

# 2. normative anchor: FR-041 PERMANENT/ERR-008 discard
if grep -Fq 'Types outside the effective allowed list are classified PERMANENT/ERR-008 [DOC-13 §1] and the payload is discarded.' "$DOC05"; then
  note "PASS  FR-041 PERMANENT/ERR-008 payload-discarded anchor"
else
  note "FAIL  FR-041 anchor missing"
  fail=1
fi

# 3. normative anchor: DOC-09 §4 200-299 success vs ERR-008 rows
if grep -Fq '| 200–299, HTML type or type in the effective allowed list [R-143] | success | store payload [FR-043] → ST-130; Host `consecutive_failures` reset to 0, `last_error_class` cleared, `next_attempt_mono=NULL` per [T-2] [R-112], [R-231] |' "$DOC09" \
   && grep -Fq "| 200–299, non-HTML type outside the effective allowed list [R-143] (e.g. any non-HTML type when [CFG-028]=false) | permanent | payload discarded [FR-041] → ST-180 with \`urls.last_error_class='ERR-008'\` and \`urls.next_attempt_mono=NULL\` [DOC-13 §1], never success/ST-130 [AC-109]; Host \`consecutive_failures\` left unchanged (a PERMANENT outcome) [R-112] |" "$DOC09"; then
  note "PASS  DOC-09 §4 200-299 in-list ST-130 vs out-of-list ERR-008 rows"
else
  note "FAIL  DOC-09 §4 200-299 row anchor missing"
  fail=1
fi

# 4. normative anchor: AC-029 no blob / ERR-008 / ST-180
if grep -Fq "fetching a non-HTML type (e.g. \`application/pdf\`) stores no blob, records error_class=ERR-008, and the URL → ST-180 with \`urls.last_error_class='ERR-008'\` and \`urls.next_attempt_mono=NULL\` (the effective allowed list is empty)" "$DOC18"; then
  note "PASS  AC-029 no-blob / ERR-008 / ST-180 anchor"
else
  note "FAIL  AC-029 anchor missing"
  fail=1
fi

# 5. normative anchor: AC-109 full PERMANENT landing
if grep -Fq "MUST produce OUTCOME=PERMANENT, \`error_class='ERR-008'\`, \`urls.last_error_class='ERR-008'\`, \`urls.next_attempt_mono=NULL\`, state ST-180, and \`fetch_events.http_status=200\`, with no blob persisted and no \`pages\` row [FR-041], [AC-029]" "$DOC18"; then
  note "PASS  AC-109 PERMANENT/ERR-008 landing anchor"
else
  note "FAIL  AC-109 anchor missing"
  fail=1
fi

# 6. normative anchor: AC-117 out-of-fixed-set discard + DEC-006 HTML carve-out
if grep -Fq "a \`200\` serving a non-HTML type outside the fixed set (e.g. \`application/zip\`) MUST be the same PERMANENT/\`ERR-008\` discard [R-143]" "$DOC18" \
   && grep -Fq "an HTML \`200\` (\`text/html\` or \`application/xhtml+xml\`) gets full parsing [DEC-006]" "$DOC18" \
   && grep -Fq "\`text/html\` and \`application/xhtml+xml\` get full parsing" "$DOC02"; then
  note "PASS  AC-117 / DEC-006 out-of-set discard and HTML carve-out anchors"
else
  note "FAIL  AC-117/DEC-006 anchor missing"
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

# 8. normative anchor: R-112 PERMANENT exclusion
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 PERMANENT exclusion"
else
  note "FAIL  R-112 anchor missing"
  fail=1
fi

# 9. the fix: DOC-13 §1 ERR-008 row must carry the full contract
row="$(grep -E '^\| ERR-008 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-008 row states: $2"
  else
    note "FAIL  ERR-008 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-008 row not found in DOC-13 §1"
  fail=1
else
  check 'non-HTML content type is outside the effective allowed list' 'non-HTML-outside-effective-allowed-list producer'
  check '[R-143]'                                                   'R-143 citation for the effective allowed list'
  check 'fixed set'                                                 'fixed-set (CFG-028=true) producer'
  check '`image/*`, `application/pdf`, `text/plain`, `application/xml`, `text/xml`, `application/rss+xml`, `application/atom+xml`' 'fixed set enumeration'
  check 'empty when [CFG-028]=false'                                'empty list when CFG-028=false'
  check 'missing `Content-Type`'                                    'missing-Content-Type producer rule'
  check '`application/octet-stream`'                                'missing Content-Type treated as application/octet-stream'
  check 'outcome PERMANENT'                                         'PERMANENT outcome'
  check "error_class='ERR-008'"                                     'error_class ERR-008'
  check '→ ST-180'                                                  'ST-180 landing'
  check "urls.last_error_class='ERR-008'"                           'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                               'next_attempt_mono=NULL (no backoff timer)'
  check 'no retry'                                                  'no retry on the PERMANENT landing'
  check '[§3]'                                                      '§3 citation'
  check '[AC-029]'                                                  'AC-029 citation'
  check '[AC-109]'                                                  'AC-109 citation for the full landing'
  check 'payload discarded'                                         'payload discarded [FR-041]'
  check '[FR-041]'                                                  'FR-041 citation for the discard'
  check 'no blob persisted'                                         'no blob persisted'
  check 'no `pages` row'                                            'no pages row'
  check 'never stored or parsed'                                    'never stored or parsed'
  check 'fetch_events.http_status'                                  'specific status recorded in fetch_events.http_status'
  check 'consecutive_failures'                                      'consecutive_failures treatment'
  check 'left unchanged'                                            'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                                   'R-112 citation for the counter exclusion'
  check 'not this case'                                             'HTML / in-list carve-out'
  check '`text/html`, `application/xhtml+xml`'                      'HTML types carve-out [DEC-006]'
  check '[DEC-006]'                                                 'DEC-006 citation for the HTML carve-out'
  check 'payload stored [FR-043] → ST-130'                          'in-list payload stored to ST-130 carve-out'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
