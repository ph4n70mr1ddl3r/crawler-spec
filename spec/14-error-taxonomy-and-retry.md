---
id: DOC-13
title: Error Taxonomy and Retry Policy
version: 1.59.0
---

# Errors and Retry

## 1. Error classes

| ID | Name | Retryable | Notes |
|----|------|-----------|-------|
| ERR-001 | DNS_FAILURE | yes, except NXDOMAIN | transient DNS resolution failures (timeouts [CFG-036], SERVFAIL, etc. — mapped from DNS timeouts [DOC-09 §2]) are RETRYABLE under the ordinary [§3] procedure: ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]`, or ST-180 with `urls.last_error_class='ERR-001'` and `next_attempt_mono=NULL` when the budget is exhausted; an NXDOMAIN (definitive non-existent domain) is PERMANENT — outcome PERMANENT, error_class ERR-001, source → ST-180 immediately with `urls.last_error_class='ERR-001'`, no retry and no backoff timer — per the security-level rule [R-403] (highest precedence [R-000]); the Host's `consecutive_failures` is incremented only for the transient retryable case, not for NXDOMAIN [R-112] |
| ERR-002 | CONNECT_TIMEOUT / CONN_REFUSED / NET_UNREACH | yes | RETRYABLE under the ordinary [§3] procedure (a plain retryable class, not a yes-once class [R-232]): connect-phase failures — a connect timeout [CFG-012] and connection-refused / network-unreachable failures, timeout violations classifying ERR-002 [DOC-09 §2] — land ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]`; at budget exhaustion (`attempts ≥ [CFG-020]`) → ST-180 with `urls.last_error_class='ERR-002'` and `next_attempt_mono=NULL` [§3], [AC-085]; increments `hosts.consecutive_failures` [R-112] on either landing |
| ERR-003 | TLS_ERROR | yes (once), except cert verification failure | a transient TLS handshake failure (e.g. a handshake timeout [CFG-013], mapped from TLS timeouts [DOC-09 §2]) is RETRYABLE at most once per attempt cycle under the yes-once gate [R-232] and the ordinary [§3] procedure: the first occurrence appends ERR-003 to `urls.once_retried_classes` and lands ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]` (ST-180 with `urls.last_error_class='ERR-003'` and `next_attempt_mono=NULL` at budget exhaustion), and a second occurrence is PERMANENT/ST-180 with `urls.last_error_class='ERR-003'` even below budget [AC-095]; a certificate verification failure (untrusted, expired, or wrong-host certificate — verification is mandatory and fail-closed [DOC-09 §1], [DOC-16 §2]) is PERMANENT immediately — outcome PERMANENT, error_class ERR-003, source → ST-180 with `urls.last_error_class='ERR-003'`, no retry and no backoff timer [§4], no `once_retried_classes` append (a PERMANENT outcome never enters the [§3] RETRYABLE branch) — since a deterministically invalid certificate cannot be repaired by retrying; the Host's `consecutive_failures` is incremented for the first transient occurrence on either landing (ST-150 within budget, or ST-180 at budget exhaustion) and not for the second occurrence converted to PERMANENT nor for a cert verification failure [R-112], [R-231] |
| ERR-004 | SSRF_BLOCKED | no | security egress-policy block [DOC-16 §2] (highest precedence, fail-closed [R-000]; logged at WARN): before every TCP connection (initial fetch and each redirect hop [R-131]): Every resolved A/AAAA address MUST be global-unicast — reject if any address is loopback, RFC1918, CGNAT 100.64/10, link-local (v4/v6), ULA fc00::/7, multicast, 0.0.0.0/8, ::1, ::, documentation ranges, 198.18.0.0/15 (benchmarking), 240.0.0.0/4 (reserved, incl. 255.255.255.255), 192.0.0.0/24 (IETF protocol assignments), or a [CFG-041] entry [R-400], after unwrapping address encodings — an IPv4-mapped IPv6 address (`::ffff:0:0/96`), a 6to4 address (`2002::/16`) or a NAT64 well-known-prefix address (`64:ff9b::/96`) embedding a non-global IPv4 address is checked as that embedded address [R-400] — and any non-default port (not 80 for `http`, not 443 for `https`) ⇒ ERR-004 [R-401]; outcome PERMANENT → ST-180 immediately with `urls.last_error_class='ERR-004'` and `urls.next_attempt_mono=NULL`, no retry and no connection to the blocked address [§3], [AC-025]; a robots.txt exchange blocked here yields no FetchResult and no URL landing — the Host moves to UNKNOWN/deferral [DOC-08 §2.2] (a hop block also flags the referring Host `suspicious=true` [R-402]; an initial-hop block flags none); on a redirect hop the chain terminates at that hop [R-402], the source → ST-180, the target is never fetched and the refused hop is recorded in `redirect_chain` [R-133], and the Host of the redirecting hop that supplied the offending `Location` (which may be an intermediate hop) is flagged `suspicious=true` [R-402], [AC-069]; `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]); on an initial fetch no Host is flagged `suspicious=true` (no referring hop exists, and the blocked Host itself is not flagged) [DOC-09 §4]; [CFG-042]=true relaxes [R-400] step 2 and [R-401] for the test fixture only [R-405], so loopback/private addresses and non-default ports under [CFG-042] are not ERR-004 |
| ERR-005 | HTTP_429 | yes | honor Retry-After [R-111] within budget only: → ST-150 with a never-clamped ([CFG-035]) Retry-After-floored `next_attempt_mono` when `attempts < [CFG-020]`; at budget exhaustion (`attempts ≥ [CFG-020]`) → ST-180 with `urls.last_error_class='ERR-005'` and `next_attempt_mono=NULL` (no per-URL Retry-After timer is installed on the DEAD landing) [§3], [AC-085]; increments `hosts.consecutive_failures` [R-112] on either landing |
| ERR-006 | HTTP_5XX | yes | RETRYABLE under the ordinary [§3] procedure: → ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]`; at budget exhaustion (`attempts ≥ [CFG-020]`) → ST-180 with `urls.last_error_class='ERR-006'` and `next_attempt_mono=NULL` [§3], [AC-085]; increments `hosts.consecutive_failures` [R-112] on either landing; a `503` response carrying `Retry-After` honors it per [R-111]/[§3] within budget (applied last, overrides computed backoff when larger, never clamped [CFG-035]) — only `429`/`503`, not every `5xx`, carry the [R-111] honoring |
| ERR-007 | PAYLOAD_TOO_LARGE | no | [FR-023] wire-size cap: abort and discard a body exceeding [CFG-016] mid-stream, classifying the outcome PERMANENT with `error_class='ERR-007'` [FR-023], [AC-022]; **also** the [R-310] decompression-bomb case — decoded size counts toward [CFG-016] and decoding streams MUST abort as soon as the running byte count exceeds it, classified identically to [FR-023] (outcome PERMANENT, error_class ERR-007, no partial payload persisted) [AC-022]; [R-310] is a DOC-16 security rule with highest precedence [R-000]: for either producer the URL → ST-180 immediately with `urls.last_error_class='ERR-007'` and `urls.next_attempt_mono=NULL`, no retry [§3] — a robots.txt body over the cap is truncated and processed, never classified ERR-007, and yields no FetchResult or URL landing [DOC-08 §2.2]; no partial payload persisted [FR-023] and the over-cap payload never reaches parsing [R-158]; `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]); an unknown `Content-Encoding` is `ERR-013`, not `ERR-007` [R-140] |
| ERR-008 | UNSUPPORTED_TYPE | no | a `200`–`299` response whose non-HTML content type is outside the effective allowed list [R-143] — the fixed set {`image/*`, `application/pdf`, `text/plain`, `application/xml`, `text/xml`, `application/rss+xml`, `application/atom+xml`} when [CFG-028]=true, empty when [CFG-028]=false (a missing `Content-Type` is treated as `application/octet-stream` [R-143]) [DOC-09 §4]: outcome PERMANENT, `error_class='ERR-008'`, URL → ST-180 immediately with `urls.last_error_class='ERR-008'` and `urls.next_attempt_mono=NULL`, no retry [§3], [AC-029], [AC-109]; payload discarded [FR-041] — no blob persisted and no `pages` row [AC-109], never stored or parsed and never success/ST-130 [DOC-09 §4]; a robots.txt exchange is exempt from the content-type gate and never yields ERR-008 [DOC-08 §2.2]; the specific status is recorded in `fetch_events.http_status` [AC-109]; `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]); an HTML type (`text/html`, `application/xhtml+xml` [DEC-006]) or a non-HTML type in the effective allowed list is not this case — payload stored [FR-043] → ST-130 [DOC-09 §4] |
| ERR-009 | PARSE_FAILED | n/a — post-fetch; outcome SUCCESS | recorded on the `pages` row only (`pages.parse_ok=false`, `pages.parse_reason` carrying the ERR-009 detail [DOC-10 §4]); the fetch outcome remains SUCCESS — blob and `pages` row retained, no `page_artifacts` row written, `urls.state` still advances ST-130→ST-140 [T-4], [AC-168]; never a FetchResult `error_class`, never `fetch_events.error_class` or `urls.last_error_class`, and no retry/DEAD landing applies — parsing is post-fetch [DOC-10 §4] |
| ERR-010 | ROBOTS_DEFERRED | host-level: n/a; URL-level: yes | host-level for page dispatches: no URL state change, the Host defers [DOC-08 §2.3] — no URL-level retry decision applies (hence `n/a` for that case). URL-level only as the redirect-hop abort class [R-131]: the abort is a RETRYABLE outcome governed by the ordinary [§3] retry procedure — source → ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]`, or ST-180 with `urls.last_error_class='ERR-010'` and `next_attempt_mono=NULL` when the budget is exhausted; no request is sent to the target Host during deferral, the refused hop is recorded in the source's `redirect_chain` [R-133], no URL Record is created for the unfetched target [R-062], and the next attempt re-runs the chain [AC-017], [AC-070]; no Host `consecutive_failures` increment applies on either landing — neither the source Host (the exchange segment that produced the outcome) nor the target Host is incremented for a robots-deferral abort [R-112] |
| ERR-011 | REDIRECT_LOOP / TOO_MANY_REDIRECTS | no | loop (a hop target whose identity equals the original identity or repeats any earlier hop target's identity within the chain ⇒ stop at the first such repetition [R-132], [AC-021]), redirect-cap exhaustion (following 301/302/303/307/308 up to [CFG-017] hops [R-130], [AC-020]), a `3xx` with a missing or unparsable `Location` [AC-028], an unacceptable resolved target — not an acceptable absolute http(s) URL after RFC 3986 §5 resolution (disallowed/non-http(s) scheme, e.g. `ftp:`/`data:`, or userinfo [R-001], [R-002]) [R-130], [AC-056(b)] — or a `3xx` outside the followable set (e.g. `300`, with or without a `Location`) [R-130], [DOC-09 §4]: outcome PERMANENT, `error_class='ERR-011'`, source URL → ST-180 with `urls.last_error_class='ERR-011'` and `urls.next_attempt_mono=NULL`, no retry [§3]; no follow — the unfollowed/unfetched hop target receives no URL Record and the outcome is recorded on the source only [R-062], [AC-061(c)]; a parsable `Location` that yields an identity is recorded in the source's `redirect_chain` [R-133] (including a loop-refused hop target that happens to equal the original identity is still recorded [R-132]; a non-http(s) or userinfo target has no URL Identity, so the resolved absolute URL *string* is recorded in its place [R-133], [AC-056(b)] — with any userinfo component stripped per [R-320], credentials never stored or logged), while a `Location` missing or too broken to resolve to an absolute URL leaves nothing to record [R-133]; `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]); an out-of-scope hop target is `ERR-015`, not `ERR-011` [DOC-09 §4] — and the loop/cap/unacceptable-target checks are evaluated only **after** all four [R-131] gates (DNS+SSRF `ERR-004`, scope `ERR-015`, robots `ERR-017`/`ERR-010`, blocklist `ERR-019`) pass and **before** the step-3 politeness wait: a doubly-failing hop classifies by its first failing gate, not ERR-011 [R-132], [AC-183]; a robots.txt exchange that exhausts the cap, loops, or has no parsable `Location` is a network-class failure ⇒ UNKNOWN/deferral with no FetchResult or URL landing [DOC-08 §2.2], and a `304` is not this case — success-unchanged with a usable stored payload, else PERMANENT/`ERR-014` on the double-304 cache miss [R-130], [R-144] |
| ERR-012 | TIMEOUT_HEADERS / TIMEOUT_TOTAL | yes | RETRYABLE under the ordinary [§3] procedure (a plain retryable class, not a yes-once class [R-232]): header/total timeout violations classifying ERR-012 [DOC-09 §2] — the response-header timer [CFG-014] (until the final status line's full header block is received; interim `1xx` blocks do not satisfy it) or the total-transfer timer [CFG-015] (a per-hop enforcement timer that resets at each redirect hop and does NOT span the whole chain [DOC-09 §2]) — land ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]`; at budget exhaustion (`attempts ≥ [CFG-020]`) → ST-180 with `urls.last_error_class='ERR-012'` and `next_attempt_mono=NULL` [§3], [AC-085]; increments `hosts.consecutive_failures` [R-112] on either landing |
| ERR-013 | DECODE_FAILED | yes (once) | an unknown `Content-Encoding`, or a known encoding whose decode fails (corrupt/truncated body) (payloads decode before hashing [FR-024]; unknown encodings ⇒ ERR-013 [R-140]) is RETRYABLE at most once per attempt cycle under the yes-once gate [R-232] and the ordinary [§3] procedure, evaluated first, before the budget check: the first occurrence appends ERR-013 to `urls.once_retried_classes` and lands ST-150 with a backoff `next_attempt_mono` when `attempts < [CFG-020]` (ST-180 with `urls.last_error_class='ERR-013'` and `next_attempt_mono=NULL` at budget exhaustion [§3], [AC-085]), and a second occurrence in the same attempt cycle is PERMANENT/ST-180 with `urls.last_error_class='ERR-013'` and `next_attempt_mono=NULL` even below budget [AC-095]; the Host's `consecutive_failures` is incremented for the first, RETRYABLE occurrence on either landing (ST-150 or budget-exhausted ST-180) and not for the second occurrence converted to PERMANENT [R-112]; a decoded-size overflow of [CFG-016] remains ERR-007 [R-310], not ERR-013 |
| ERR-014 | HTTP_PERMANENT | no | non-retryable permanent HTTP responses (a status-neutral class, not a 4xx-only class [AC-101]): 4xx client errors (401/403/404/410/418/451/other 4xx) [DOC-09 §4] and the double-304 case [R-144] — a `304` with no usable stored payload (blob removed by retention, or none ever stored — a first-fetch `304`) is a cache miss refetched with exactly one unconditional refetch in the same attempt (no extra `attempts` increment) [AC-059], and if that refetch also returns `304` it is ERR-014 [R-144]: for every producer outcome PERMANENT, `error_class='ERR-014'`, source → ST-180 immediately with `urls.last_error_class='ERR-014'` and `urls.next_attempt_mono=NULL`, no retry [§3], [DOC-09 §4], [AC-101]; the specific status (including `304`) is recorded in `fetch_events.http_status` [DOC-09 §4] (`fetch_events.http_status=304` on the double-304 [AC-101]); `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]); a `304` with a usable stored payload is not this case — it is UNCHANGED/success-unchanged reusing the old payload hash, and resets `consecutive_failures` [R-121], [R-112], [R-231]; `429`/`5xx` are ERR-005/ERR-006, not ERR-014 [DOC-09 §4] |
| ERR-015 | REDIRECT_OUT_OF_SCOPE | no | redirect target failed the Scope predicate [R-030]; terminates the chain at that hop with outcome PERMANENT and `error_class='ERR-015'` — this is not an ST-190/`OUT_OF_SCOPE` exclusion (the [CFG-038]-governed ingestion-time scope landing [FR-004]), regardless of [CFG-038]; the source URL → ST-180 with `urls.last_error_class='ERR-015'` and `urls.next_attempt_mono=NULL`, no retry [§3], [AC-068], [DOC-09 §4]; target never fetched, no URL Record created for the unfetched target [R-062], refused hop recorded in the source's `redirect_chain` [R-133]; `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]) |
| ERR-016 | HEADER_TOO_LARGE | no | response header block exceeds the fixed 64 KiB cap — reject beyond the cap [DOC-16 §3], [DOC-09 §4]; outcome PERMANENT → ST-180 immediately with `urls.last_error_class='ERR-016'` and `urls.next_attempt_mono=NULL`, no retry [§3], [AC-063]; a robots.txt exchange failing here is UNKNOWN/deferral with no FetchResult or URL landing [DOC-08 §2.3]; no payload is persisted and no fetch worker is held [DOC-09 §4], [AC-063]; `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]) |
| ERR-017 | REDIRECT_ROBOTS_DISALLOWED | no | redirect hop target failed the target Host's robots gate with a DISALLOW verdict [R-131]; terminates the chain at that hop with outcome PERMANENT and `error_class='ERR-017'` — this is not an ST-190/`ROBOTS_DISALLOW` exclusion (the initial-fetch/recrawl/send-time-re-check landing [FR-031]); the source URL → ST-180 with `urls.last_error_class='ERR-017'` and `urls.next_attempt_mono=NULL`, no retry [§3], [AC-015], [DOC-09 §4]; target never fetched, no URL Record created for the unfetched target [R-062], refused hop recorded in the source's `redirect_chain` [R-133]; `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]); an UNKNOWN robots verdict (target Host deferred) is not ERR-017 — it aborts RETRYABLE/`ERR-010` under the ordinary [§3] procedure [R-131], [AC-123] |
| ERR-018 | HOP_RATE_LIMITED | yes | redirect hop whose target Host politeness window would delay the send beyond [CFG-035] (e.g. adversarial Crawl-delay [R-102]); chain aborts with outcome RETRYABLE and `error_class='ERR-018'` [R-131], [AC-055] — also a politeness wait that would exceed [CFG-035] on the [R-144] `304` cache-miss unconditional refetch aborts the attempt RETRYABLE/ERR-018 exactly like a redirect hop [R-144]; no request is sent to the target Host, no URL Record is created for the unfetched target [R-062], no Host unit is held [R-051], and no fetch worker is held for the over-threshold wait [AC-055] — the over-[CFG-035] abort applies only to redirect-hop sends (including a redirect hop of a robots.txt exchange [DOC-08 §2.2]) and [R-144] refetches; an initial or revalidation robots.txt send simply waits for its window holding no units, so no page-fetch ERR-018 outcome arises from it — a robots exchange's own redirect hop that exceeds [CFG-035] instead aborts the exchange, moving the Host to UNKNOWN/deferral with no FetchResult and no URL landing [DOC-08 §2.2], [DOC-08 §2.3]; on a redirect hop the refused hop is recorded in the source's `redirect_chain` [R-133]; the source URL is RETRYABLE under the ordinary [§3] procedure: → ST-150 with a backoff `next_attempt_mono` floored at the target Host's window opening — `max(next_attempt_mono, target_host.next_allowed_fetch_at_mono)` — **only when `attempts < [CFG-020]`**; at budget exhaustion (`attempts ≥ [CFG-020]`) → ST-180 with `urls.last_error_class='ERR-018'` and `next_attempt_mono=NULL` (`urls.next_attempt_mono=NULL` — the floor never applies to a DEAD record) [§3], [AC-085], [AC-102]; `consecutive_failures` is left unchanged on either Host — the wait reflects the target Host's own Crawl-delay, and the last exchange ran against the redirecting Host, whose behavior caused no failure; penalizing either Host's failure history would be wrong [R-112] (ERR-018 is RETRYABLE yet absent from the [R-112] increment set, unlike ERR-005/ERR-006 which increment on either landing); a capacity wait (all [CFG-009] target-Host units in use) is not ERR-018 — it needs no threshold and holds no Host unit [R-131] |
| ERR-019 | REDIRECT_BLOCKLISTED | no | redirect hop target matches a [CFG-037] URL blocklist glob pattern [R-131], [R-043]; terminates the chain at that hop with outcome PERMANENT and `error_class='ERR-019'` — this is not an ST-190/`BLOCKLIST` exclusion (the ingestion-time URL-blocklist trap filter applied to a new identity [DOC-06 §5], [CFG-037]); the source URL → ST-180 with `urls.last_error_class='ERR-019'` and `urls.next_attempt_mono=NULL`, no retry [§3], [AC-056(c)], [AC-067], [DOC-09 §4]; target never fetched, no URL Record created for the unfetched target [R-062], refused hop recorded in the source's `redirect_chain` [R-133]; `consecutive_failures` is left unchanged (a PERMANENT outcome [R-112]); the blocklist MUST NOT be bypassable by redirects [R-131] |

Standing landings rule for §1 and [DOC-09 §4]: every ST-180 landing in this table (and in §3's procedure) also sets `urls.due_at_mono=NULL` ([DOC-07 §2] exception (2), [DOC-11 §1]) — stated once here rather than per row; every ST-190 landing likewise clears both timers ([DOC-07 §2] exception (1)).

## 2. Retry state

Per URL Record: `attempts` (count of started fetch attempts — incremented
inside the dispatch transaction [T-1], so an attempt interrupted by a crash
still counts [R-053]), `next_attempt_mono`.
Attempt counting includes the initial attempt. Retry budget [CFG-020] = total
attempts allowed.

## 3. Retry decision procedure (normative)

```
on RETRYABLE outcome:
  if outcome class ∈ {ERR-003, ERR-013}:   // "yes (once)" classes [R-232] —
                                          // evaluated FIRST, before the budget check
      if class ∈ urls.once_retried_classes: // already retried once this attempt cycle
          → ST-180 (DEAD) — outcome is PERMANENT, error_class := class,
            next_attempt_mono = NULL
      else:
          append class to urls.once_retried_classes  // persisted by [T-2]; fall through
  if attempts ≥ CFG-020:            → ST-180 (DEAD), error_class := class,
                                       next_attempt_mono = NULL
  else:
    delay = CFG-022 × CFG-023^(attempts−1)
    delay = delay × (1 + U(−1, +1)×CFG-024)     // full jitter band; U is the
                                                 // deterministic draw of [DOC-12 §4]
                                                 // seeded by (url_identity,
                                                 // attempt) [NFR-006]
    delay = min(delay, CFG-035)                 // clamp applies to the computed backoff only
    if outcome is 429, or ERR-006 with http_status 503, and a Retry-After
    header is present on the response: delay = max(delay, Retry-After)  // [R-111]:
                                                 // parsed as delta-seconds (×1000 to ms)
                                                 // or HTTP-date (minus the response's
                                                 // Date header, else local receive time,
                                                 // per [R-111]);
                                                 // unparseable values ignored; only 429/503
                                                 // responses carry the honoring — a Retry-After
                                                 // on any other 5xx is not honored. Never clamped.
    state → ST-150, next_attempt_mono = now + ceil(delay)  // INT ms timestamp;
                                                 // ceil mirrors DOC-08 §4
    if outcome is ERR-018:                  // hop-abort (or the [R-144]
        // 304-cache-miss refetch abort): target_host is the redirect-hop
        // target Host, or — for a refetch of the same identity, where no
        // hop target exists — that URL's own Host [R-144]
        next_attempt_mono = max(next_attempt_mono, target_host.next_allowed_fetch_at_mono)
                                                  // monotonic instant floor; the
                                                  // politeness window opening acts as
                                                  // an absolute floor on the ST-150
                                                  // landing only — never on a
                                                  // budget-exhausted ST-180 landing
on PERMANENT outcome:               → ST-180 immediately
                                     (`urls.last_error_class` recorded,
                                      next_attempt_mono = NULL)
```

The yes-once-classes gate [R-232] is evaluated before the [CFG-020] budget
check, identically to the redirect final-target upsert path [R-062], [AC-093]:
a repeat ERR-003/ERR-013 is PERMANENT/ST-180 even when `attempts` < [CFG-020],
and a first occurrence appends the class and then falls through to the ordinary
budget/backoff path. The append and the class written on the DEAD landing are
persisted by [T-2]; the list is cleared exactly when `attempts` resets to 0
[R-232]. This procedure governs every ordinary retry landing (FR-052); the
upsert path applies the same precedence via [R-062].

- R-230: Backoff is per-URL; host-level dynamic backoff ([DOC-08 §4]) applies
  additionally and independently at scheduling time.
- R-232: Classes marked "yes (once)" (ERR-003, ERR-013) are retryable at
  most once per attempt cycle and per class: when such an outcome occurs and
  its class is already listed in `urls.once_retried_classes` [DOC-11 §1], the
  outcome is PERMANENT (ST-180, `last_error_class` := that class,
  `next_attempt_mono` := NULL); otherwise
  the class is appended to the list and the normal §3 retry procedure
  applies. This check is the first gate of the §3 procedure, evaluated before
  the [CFG-020] budget check on both ordinary retry landings [§3] and
  redirect final-target upserts [R-062], [AC-093]; the general budget still
  applies independently once the class check passes. The list is cleared
  exactly when `attempts` is reset to 0 (ST-140→ST-100 [R-052]; operator
  reset §4), so the rule needs no fetch_events history; it is therefore
  unaffected by [CFG-033] fetch-event retention (which deletes `fetch_events`
  rows only, never `urls` rows [DOC-11 §6]) — but a [CFG-043] URL-record
  retention deletion of the record itself ends the cycle with it [DOC-11 §6].
- R-231: Any successful page fetch resets host `consecutive_failures` to 0; the full increment/reset semantics are defined by [R-112] (robots.txt exchanges never modify it). The URL `attempts` counter resets to 0 only when the record leaves ST-140 for ST-100 (recrawl [R-052] or rediscovery refresh [FR-051]) or is operator-reset to ST-100 from ST-180 [DOC-13 §4]; it is never reset by a retry-path success.

## 4. Dead-letter semantics

ST-180 records retain the error class of the outcome that entered them
(except crash-exhausted records, which carry `last_error_class` = NULL because
the crash wrote no fetch_event and no ERR-nnn class is fabricated [R-060], [§5],
[DOC-11 §1], [AC-089]) and are excluded from scheduling, with exactly two exits.
(1) An operator MAY reset a URL to ST-100 via the
runtime API (explicit, audited action; the reset clears `attempts` to 0 (and with
it `once_retried_classes`, [R-232]), sets `due_at_mono` := now (the reset URL is
immediately due), clears the last error class and any stale `next_attempt_mono`
(a backoff timer must not survive outside ST-150 — the hygiene [R-062]
establishes for upsert landings), and recomputes priority per [DOC-12 §2]).
(2) The redirect final-target completion upsert [R-062] overwrites a pre-existing
terminal record (ST-180 or ST-190) with the fetch-outcome state (ST-130, ST-150,
or ST-180) once the chain reached that target and scope, robots, SSRF and the
blocklist were re-checked per hop [R-131]; this is not "forever" because the
ST-150 landing is a schedulable retry state (bounded by the target's own
[CFG-020] budget [DOC-07 §4]) and the ST-130 landing progresses to ST-140 and is
re-admitted to ST-100 only by the ordinary recrawl/rediscovery paths [FR-050],
[FR-051]. Such an upsert is not the forbidden automated re-activation: it
records a completed, gate-verified fetch of the final target and never resets
`attempts` (the attempt is accounted on the source [T-1]), and a plain
rediscovery of a DEAD record still updates `last_seen_at` only [FR-051], [R-052].
Apart from these two exits, automated re-activation of DEAD URLs is forbidden.

## 5. Crash classification

Any crash mid-fetch is equivalent to a RETRYABLE outcome for that URL
(attempt already counted at dispatch [T-1]); the reclassification is
applied at startup by [R-060]: attempts ≥ [CFG-020] ⇒ ST-180 (with
`last_error_class` = NULL — the crash wrote no fetch_event, and no class is
fabricated), else ST-150 with backoff per §3 computed as of restart time.
