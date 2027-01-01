---
id: DOC-16
title: Security, Safety, and Abuse Prevention
version: 1.58.0
---

# Security and Abuse Prevention

Precedence: this document overrides all others [R-000]. All guards fail closed.

## 1. Threat model (v1)

| Threat | Vector | Mitigation |
|---|---|---|
| SSRF into private networks | malicious page links to internal IPs / DNS rebinding | §2 |
| Resource exhaustion | huge payloads, infinite redirects, link farms, traps | §3 + caps everywhere |
| Crawling against site wishes | ignoring robots/rate limits | fail-closed gates [DOC-08] |
| Legal/privacy exposure | storing credentials in URLs, sensitive paths | §4 |

## 2. Network egress policy

- R-400: Before every TCP connection (initial AND each redirect hop):
  1. Resolve all A/AAAA records.
  2. Every resolved address MUST be global-unicast in the sense of the IANA special-purpose address registries (both registries: RFC 6890 as updated by RFC 8190): an address is global-unicast iff it is allocated for global unicast routing and appears in no special-purpose range. Unwrap address encodings before checking — an IPv4-mapped IPv6 address (`::ffff:0:0/96`, e.g. `::ffff:127.0.0.1`, `::ffff:a9fe:a9fe`) is checked as its embedded IPv4 address; a 6to4 address (`2002::/16`) or NAT64 well-known-prefix address (`64:ff9b::/96`) embedding a non-global IPv4 address is checked as that embedded address — so every embedding of a non-global address is rejected exactly as the plain address would be. Reject if any address (after unwrapping) is: loopback, RFC1918, CGNAT 100.64/10, link-local (v4/v6), ULA fc00::/7, multicast, 0.0.0.0/8, ::1, ::, documentation ranges, 198.18.0.0/15 (benchmarking), 240.0.0.0/4 (reserved, incl. 255.255.255.255), 192.0.0.0/24 (IETF protocol assignments), or any entry of [CFG-041].
  3. Pin the validated IP for the connection (defeats TOCTOU rebinding between
     check and connect); TLS SNI/cert still checked against hostname. If
     several validated addresses remain, the selection is deterministic and
     uses a fixed total order — sorted ascending, IPv4 before IPv6, numeric
     order within each family — preserving replay determinism [NFR-006].
- R-401: Ports restricted to the scheme defaults (80 for `http`, 443 for `https`); any other port ⇒ ERR-004.
- R-402: A redirect hop target blocked by the egress policy terminates the chain with ERR-004. The source URL Record is marked ST-180 with `urls.last_error_class='ERR-004'` and `urls.next_attempt_mono=NULL`; the Host of the redirecting hop that supplied the offending `Location` (the referring hop, which may be an intermediate hop) is flagged `suspicious=true` (operator-visible metric only; the flag is permanent until manually cleared by the operator — no success, reset, or retention rule clears it, so `suspicious_hosts` counts every Host ever flagged in this crawl lineage, not currently-suspect Hosts). The blocked target is never fetched. On an initial fetch (no redirecting hop), the same ERR-004/ST-180 landing applies and no Host is flagged: there is no referring hop whose `Location` supplied the blocked target, and the blocked Host itself is not flagged — `suspicious=true` marks only the Host that *referred* the crawler to a blocked egress target ([DOC-09 §4] initial-fetch row). When a chain has multiple hops and the egress block occurs at hop N, the `suspicious` flag is set on the Host of hop N's `Location` provider — not on earlier hops whose responses were already received and whose units were released per [R-051]/[R-131]. For a robots.txt exchange [DOC-08 §2.2] there is no URL Record and hence no ST-180 landing: a hop block aborts the exchange to UNKNOWN/deferral for the Host [DOC-08 §2.3], while the referring Host is still flagged `suspicious=true` (it supplied the offending `Location`); an initial-hop block flags no Host.
- R-403: Non-resolving hostnames ⇒ ERR-001 permanent if NXDOMAIN.
- R-404 was never issued (the R-40x block runs R-400, R-401, R-402, R-403, R-405, R-406); the gap is deliberate and permanent — no rule is missing.
- R-405: [CFG-042]=true relaxes **only** the following: (i) R-400.2 permits loopback and RFC 1918 private ranges (the local-fixture carve-out); (ii) R-401 permits non-default ports (the fixture server need not bind the privileged port 80/443). Every other R-400.2 rejection **remains blocked** even under [CFG-042]=true: link-local (incl. cloud metadata `169.254.169.254`), CGNAT `100.64.0.0/10`, ULA, multicast, documentation, benchmarking, reserved ranges, and [CFG-041] deny entries. (An implementation that reads the relaxation as "all of R-400.2 is off" and connects to `169.254.169.254` in a test harness violates this rule.) The escape hatch exists solely so the acceptance-test fixture server [DOC-17] is reachable; it defaults to false, MUST log a WARN at startup when enabled, and MUST NOT be enabled in production deployments.
- R-406: [CFG-034] defaults to null (no listener). When it is set to a
  non-loopback address, the mutating operator actions of §5 (seed injection,
  DEAD reset, drain trigger) MUST be disabled — only the read-only `/healthz`
  and `/metrics` endpoints are served — and startup MUST log a WARN. Mutating
  actions are reachable over the network only in violation of this rule
  (fail closed [NFR-013]).

## 3. Resource caps (all enforced pre-allocation)

| Cap | Value | Rule |
|---|---|---|
| payload size | [CFG-016] | abort mid-stream, discard partial [FR-023]; a robots.txt body over the cap is truncated to min([CFG-016], 500 KiB) and processed, never ERR-007 (no FetchResult or URL landing) [DOC-08 §2.2] |
| redirects | [CFG-017] | [R-130] |
| header size | 64 KiB fixed | reject beyond, ERR-016 [DOC-09 §4]; a robots.txt exchange failing here is UNKNOWN/deferral with no FetchResult or URL landing [DOC-08 §2.3] |
| URLs per page | 1000 proceeding to ingestion + overflow flag | ingestion cap [DOC-10 §2 R-159] (extraction itself is uncapped — every candidate is extracted, but the recorded `outlinks` artifact list is capped at 1000/page [DOC-10 §3]; the ingestion cap bounds only how many proceed to ingestion, overflow dropped unrecorded and `truncated` set) [AC-231] |
| path shapes per host | [CFG-030] | trap guard [DOC-06 §5] |
| URL param names | [CFG-029] | trap guard [DOC-06 §5 filter 2] |
| URL blocklist | [CFG-037] | trap guard [DOC-06 §5 filter 1]; hop carve-out ERR-019 [R-131] |
| crawl depth | [CFG-004] | trap guard [DOC-06 §5 filter 4] |
| total records | [CFG-005] | [FR-005] |
| metadata row size | artifacts JSON ≤ 2 MiB | tail-truncate per the fixed order in [DOC-10 §3] (headings → main_text → outlinks → the remaining variable-length strings), flag `truncated` |

- R-310: Decompression bomb defense: decoded size counts toward [CFG-016];
  decoding streams MUST abort as soon as the running byte count exceeds it.
  The abort is classified identically to [FR-023]: outcome PERMANENT,
  error_class ERR-007, and no partial payload is persisted.

## 4. Content hygiene

- R-320: Never send URL userinfo anywhere [R-002]; strip credentials before logging or storage — including the resolved-URL-string fallback recorded in `redirect_chain` for an unacceptable userinfo target [R-133], whose userinfo component is removed before the string is stored or logged. (Security rules own the R-3xx and R-4xx ID blocks; DOC-11 storage rules own R-5xx — no collisions with other documents.)
- R-330: Do not special-case crawl-sensitive paths (`/admin`, `.git`, etc.) — scope and robots govern access; but robots DISALLOW is always final [P-2].
- R-340: No execution of content: no JS evaluation, no macro/document conversion — parsing is structural only [DOC-10].

## 5. Operator API surface

Runtime API (local only): inject seeds [FR-006], reset DEAD URL [DOC-13 §4],
trigger graceful drain. When [CFG-034] is null, the actions are exposed over
an implementation-defined local channel (e.g., Unix-domain socket or stdin)
that accepts no network connections; when [CFG-034] is set to a loopback
address, they are additionally served by the HTTP listener (a non-loopback
bind disables the mutating actions entirely per [R-406]). Actions are logged
with operator identity when available.
