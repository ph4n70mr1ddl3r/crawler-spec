#!/usr/bin/env bash
# Regression test for bug-hunt finding (AC-173):
#   The DOC-13 §1 error-taxonomy row for ERR-004 (SSRF_BLOCKED) was a
#   bare "security; log at WARN [DOC-16]" — no producer, no landing
#   action at all. The normative egress policy in DOC-16 §2 and the
#   rules that cite ERR-004 all mandate:
#     * producers: before every TCP connection (initial fetch AND
#       each redirect hop [R-400]) every resolved A/AAAA address MUST
#       be global-unicast — reject if any address is loopback,
#       RFC1918, CGNAT 100.64/10, link-local, ULA fc00::/7, multicast,
#       0.0.0.0/8, ::1, ::, a documentation range, or a [CFG-041]
#       entry [R-400]; any non-default port ⇒ ERR-004 [R-401];
#     * landing: PERMANENT → ST-180 immediately with
#       urls.last_error_class='ERR-004' and next_attempt_mono=NULL,
#       no retry, no connection to the blocked address [§3], [AC-025];
#     * redirect-hop case [R-402]: the chain terminates at that hop,
#       the source → ST-180, the target is never fetched, the refused
#       hop is recorded in redirect_chain [R-133], and the Host of
#       the redirecting hop that supplied the offending Location
#       (which may be an intermediate hop) is flagged
#       suspicious=true [R-402], [AC-069];
#     * counter: consecutive_failures is left unchanged — every
#       PERMANENT outcome leaves it unchanged [R-112];
#     * carve-out: [CFG-042]=true relaxes [R-400] step 2 and [R-401]
#       for the test fixture only [R-405], so loopback/private
#       addresses and non-default ports under [CFG-042] are not
#       ERR-004.
#   An implementer building the classifier against the taxonomy table
#   alone gets none of this: a retry-keyed implementation re-arms a
#   timer on an SSRF-blocked record (violating [§3]/[AC-025]), never
#   flags the referring Host suspicious=true or records the refused
#   hop [R-402]/[R-133]/[AC-069], wrongly increments
#   consecutive_failures for a PERMANENT outcome [R-112], or — reading
#   "blocked" unconditionally — rejects the loopback fixture server
#   that [CFG-042]/[R-405] exists to permit.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. [R-400] global-unicast reject list and [R-401] non-default
#      port ⇒ ERR-004.                                            [anchor]
#   2. [R-402] hop termination, source ST-180, referring Host
#      suspicious=true, target never fetched.                      [anchor]
#   3. [R-112] every PERMANENT outcome leaves consecutive_failures
#      unchanged.                                                  [anchor]
#   4. [DOC-09 §4] hop SSRF row and [R-133] redirect_chain listing
#      of the refused SSRF hop.                                    [anchor]
#   5. [R-405] [CFG-042] relaxes [R-400].2 and [R-401].            [anchor]
#   6. The DOC-13 §1 ERR-004 row states the full contract:
#      producers [R-400]/[R-401], PERMANENT/ST-180 landing with
#      last_error_class and next_attempt_mono=NULL, hop termination
#      with suspicious=true and redirect_chain, the [R-112] counter
#      exclusion, and the [CFG-042]/[R-405] carve-out.               [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
DOC16="$root/spec/17-security-and-abuse-prevention.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== ERR-004 taxonomy egress-block regression test (AC-173) =="

# 1. normative anchor: R-400 producers; R-401 non-default port
if grep -Fq 'Every resolved address MUST be global-unicast' "$DOC16" \
   && grep -Fq 'any other port ⇒ ERR-004' "$DOC16"; then
  note "PASS  DOC-16 §2 has R-400 global-unicast reject list and R-401 port rule"
else
  note "FAIL  DOC-16 §2 R-400/R-401 anchors missing"
  fail=1
fi

# 2. normative anchor: R-402 hop termination + suspicious referring Host
r402="$(grep -E '^- R-402:' "$DOC16" || true)"
if printf '%s' "$r402" | grep -Fq 'terminates the chain with ERR-004' \
   && printf '%s' "$r402" | grep -Fq "flagged \`suspicious=true\`" \
   && printf '%s' "$r402" | grep -Fq 'blocked target is never fetched'; then
  note "PASS  R-402 hop termination / suspicious=true / never fetched anchors present"
else
  note "FAIL  R-402 anchor missing"
  fail=1
fi

# 3. normative anchor: R-112 PERMANENT outcomes leave the counter unchanged
r112="$(grep -E '^- R-112:' "$DOC08" || true)"
if printf '%s' "$r112" | grep -Fq 'every PERMANENT outcome leave it unchanged'; then
  note "PASS  R-112 excludes PERMANENT outcomes from the increment"
else
  note "FAIL  R-112 PERMANENT-exclusion anchor missing"
  fail=1
fi

# 4. normative anchor: DOC-09 §4 SSRF hop row; R-133 redirect_chain SSRF entry
if grep -Fq '3xx hop target fails SSRF/egress policy' "$DOC09" \
   && grep -Fq 'SSRF [ERR-004]' "$DOC09"; then
  note "PASS  DOC-09 §4 SSRF hop row and R-133 redirect_chain SSRF entry present"
else
  note "FAIL  DOC-09 SSRF hop / R-133 anchors missing"
  fail=1
fi

# 5. normative anchor: R-405 CFG-042 relaxes R-400.2 and R-401
if grep -Fq '[CFG-042]=true relaxes **only** the following: (i) R-400.2 permits loopback and RFC 1918 private ranges (the local-fixture carve-out); (ii) R-401 permits non-default ports' "$DOC16" \
   && grep -Fq 'the fixture server need not bind the privileged port 80/443' "$DOC16"; then
  note "PASS  R-405 [CFG-042] fixture carve-out anchor present"
else
  note "FAIL  R-405 [CFG-042] anchor missing"
  fail=1
fi

# 6. the fix: DOC-13 §1 ERR-004 row must carry the full egress-block contract
row="$(grep -E '^\| ERR-004 \|' "$DOC13" || true)"
check() { # $1 = literal needle, $2 = label
  if printf '%s' "$row" | grep -Fq "$1"; then
    note "PASS  ERR-004 row states: $2"
  else
    note "FAIL  ERR-004 row missing: $2 (needle: $1)"
    fail=1
  fi
}
if [ -z "$row" ]; then
  note "FAIL  ERR-004 row not found in DOC-13 §1"
  fail=1
else
  check 'security egress-policy block [DOC-16 §2]'           'egress-policy producer [DOC-16 §2]'
  check 'Every resolved A/AAAA address MUST be global-unicast' 'R-400 global-unicast reject rule'
  check '[R-400]'                                            'R-400 citation'
  check 'any non-default port'                               'R-401 non-default-port producer'
  check '[R-401]'                                            'R-401 citation'
  check 'outcome PERMANENT'                                  'PERMANENT outcome'
  check "urls.last_error_class='ERR-004'"                    'last_error_class recorded on ST-180 landing'
  check 'urls.next_attempt_mono=NULL'                        'next_attempt_mono=NULL (no backoff timer)'
  check 'no connection to the blocked address'               'never connects to the blocked address [AC-025]'
  check '[AC-025]'                                           'AC-025 citation'
  check 'chain terminates at that hop'                       'redirect-hop chain termination [R-402]'
  check 'target is never fetched'                            'hop target never fetched'
  check 'redirect_chain'                                     'refused hop recorded in redirect_chain [R-133]'
  check '[R-133]'                                            'R-133 citation'
  check 'flagged `suspicious=true`'                          'referring Host flagged suspicious=true [R-402]'
  check '[R-402]'                                            'R-402 citation'
  check '[AC-069]'                                           'AC-069 citation for the hop landing'
  check 'consecutive_failures'                               'consecutive_failures treatment'
  check 'left unchanged'                                     'no increment for the PERMANENT outcome [R-112]'
  check '[R-112]'                                            'R-112 citation for the counter exclusion'
  check '[CFG-042]=true relaxes'                             'CFG-042 fixture carve-out [R-405]'
  check '[R-405]'                                            'R-405 citation'
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
