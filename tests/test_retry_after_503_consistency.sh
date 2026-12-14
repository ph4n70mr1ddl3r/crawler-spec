#!/usr/bin/env bash
# Regression test for bug-hunt finding:
#   verify_spec_test.md's "5xx Rows Budget Conditioning Deeper Comparison"
#   claimed a 5xx response "does not carry a `Retry-After` header per [R-111]",
#   contradicting normative rule R-111 (DOC-08 §4, politeness precedence [R-000])
#   which honors `Retry-After` on 429/**503** responses (`503` is a `5xx`),
#   contradicting DOC-13 §3's `if Retry-After present: delay = max(...)`, and
#   contradicting verify_spec_test.md's own [R-111]/[AC-024] compliance check.
#
# What this test checks (all must hold; the test fails if any does not):
#   1. R-111 honors `Retry-After` on 429/503.                         [normative anchor]
#   2. DOC-13 §3 applies `Retry-After` when present.                  [normative anchor]
#   3. The DOC-09 §4 `5xx` row honors `Retry-After` on `503`.         [fix]
#   4. The false claim "5xx responses do not carry a `Retry-After`
#      header per [R-111]" is gone.                                   [fix]
set -u

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC08="$root/spec/09-politeness-and-robots.md"
DOC09="$root/spec/10-fetching-spec.md"
DOC13="$root/spec/14-error-taxonomy-and-retry.md"
VERIFY="$root/verify_spec_test.md"

fail=0
note() { printf '  %s\n' "$1"; }

echo "== Retry-After on 503 / 5xx consistency regression test =="

# 1. normative anchor: R-111 says Retry-After on 429/503
if grep -Eq 'R-111:.*Retry-After.*429/503' "$DOC08"; then
  note "PASS  R-111 honors Retry-After on 429/503"
else
  note "FAIL  R-111 no longer states Retry-After on 429/503"
  fail=1
fi

# 2. normative anchor: DOC-13 §3 scopes Retry-After honoring to 429/503
#    (the 1.39.0 restriction; the former blanket 'if Retry-After present'
#    clause honored it on every RETRYABLE outcome with no unit conversion)
if grep -Fq 'if outcome is 429, or ERR-006 with http_status 503' "$DOC13"; then
  note "PASS  DOC-13 §3 scopes Retry-After to 429/503 per R-111"
else
  note "FAIL  DOC-13 §3 Retry-After 429/503 scoping missing"
  fail=1
fi

# 3. the DOC-09 §4 5xx row must honor Retry-After on 503
row="$(grep -E '^\| 5xx \|' "$DOC09" || true)"
if [ -n "$row" ] && printf '%s' "$row" | grep -Fq '503' \
   && printf '%s' "$row" | grep -Fq 'Retry-After' \
   && printf '%s' "$row" | grep -Eq 'R-111|DOC-13 §3'; then
  note "PASS  DOC-09 §4 5xx row honors Retry-After on 503 per R-111/DOC-13 §3"
else
  note "FAIL  DOC-09 §4 5xx row does not honor Retry-After on 503"
  note "      row seen: ${row:-<none>}"
  fail=1
fi

# 4. the false "5xx responses do not carry a Retry-After header" claim is gone
if grep -Fq '5xx responses do not carry a `Retry-After` header per [R-111]' "$VERIFY"; then
  note "FAIL  false claim still present in verify_spec_test.md"
  fail=1
else
  note "PASS  false '5xx responses do not carry a Retry-After header per [R-111]' claim removed"
fi

# 4b. corroboration in verify doc agrees with R-111 on 429/503
if grep -Fq 'Retry-After` on 429/503' "$VERIFY"; then
  note "PASS  verify doc cites R-111 as Retry-After on 429/503"
else
  note "FAIL  verify doc no longer cites Retry-After on 429/503"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
