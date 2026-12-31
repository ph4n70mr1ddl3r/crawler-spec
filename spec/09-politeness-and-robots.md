---
id: DOC-08
title: Politeness, robots.txt, and Rate Limiting
version: 1.57.0
---

# Politeness and robots.txt

## 1. Principles

- P-1: Politeness rules are enforced in the dispatch path (fail-closed), not by monitoring after the fact.
- P-2: The crawler's interests never override a target site's expressed wishes.

## 2. robots.txt acquisition and caching

Per Host `(scheme, host, port)`:

### 2.1 Cache lookup
Monotonic unit: every `*_mono` timestamp and duration in this specification is in **milliseconds** on the single monotonic counter [DEC-012] — `now`, `due_at_mono`, `next_attempt_mono`, `next_allowed_fetch_at_mono`, `robots_*_mono`, and timeout/backoff durations expressed in ms ([CFG-007], [CFG-012]–[CFG-015], [CFG-022], [CFG-035], [CFG-036]). Seconds-valued configuration ([CFG-008], [CFG-025], [CFG-040], [CFG-044], [CFG-046]) and HTTP `Retry-After` delta-seconds are converted (×1000) at each use site below; comparing raw seconds against a ms timestamp would under-wait by 1000×. Day-valued retention configuration ([CFG-027], [CFG-033], [CFG-043]) never enters a monotonic computation — it is consumed as wall-clock days by the retention sweep [DOC-11 §6].

Cache lookup: valid cached entry within TTL [CFG-008] (valid iff elapsed
monotonic time since `robots_fetched_at_mono` is **strictly less than**
`1000 × [CFG-008]` ms; at exactly the TTL the entry is expired and
revalidation fires [R-104]) [DOC-11 §1], so TTL expiry
is replay-deterministic like every other scheduler-consumed expiry
[DEC-012], [NFR-006] — ⇒ use it.

### 2.2 Fetch

Else fetch `scheme://host:port/robots.txt` with UA Token, using the same
fetch/timeout machinery as pages, with one exception (below): a robots body
exceeding [CFG-016] does **not** abort the exchange as ERR-007 — only the
first `min([CFG-016], 500 KiB)` of the body is processed (§2.3), so the size
cap is satisfied by truncation (bytes beyond the processing limit are
discarded unprocessed, never classified), and no page outcome exists to
classify (a robots exchange is not a page fetch and never yields a
FetchResult [DOC-09 §6]). The exchange's initial send obeys the Host
politeness window [§4] like any request to the Host, but the over-[CFG-035]
ERR-018 abort applies only to redirect-hop sends and [R-144] refetches —
an initial (or revalidation) robots send waits for its window while holding
no units, so no worker is held for the wait and no threshold applies;
gate-query followers awaiting the exchange are bounded by the exchange's
own timeouts [R-105]. Robots responses are **exempt from the [R-143]
content-type gate**: a decoded final `2xx`/`4xx` response is processed per
its status whatever its `Content-Type` (including a missing one), the body
being decoded as UTF-8 text with replacement characters on error
([R-142] ordering minus the meta-charset step, which does not apply to a
robots body) and parsed as rules — a robots exchange therefore never
yields [ERR-008]. Acquisition is
single-flight per Host [R-105]: while an exchange is in flight, concurrent
gate queries never initiate another; they **await** the in-flight verdict
only when the Host has no usable cached entry (INITIAL/DEFERRED) — during
TTL revalidation an expired-but-present entry keeps gating from its stale
rules without awaiting ([R-104]). The robots fetch is exempt only from
page-success caps [CFG-006] and from Content Store storage; every transport
safety cap [DOC-16 §3] still applies (security precedence [R-000]). It obeys
the host politeness window, advances `next_allowed_fetch_at_mono` identically to
a page dispatch [FR-012], and holds one per-Host and one global unit
while in flight. Redirect responses for the robots request itself are
followed per [DOC-09 §3] hop rules — SSRF [R-400], the [CFG-037] URL
blocklist [R-131], politeness, caps, and [R-131]'s hop dispatch protocol
(unit release-before-acquire: the responding Host's unit is released when
its response is received and the next hop's unit acquired immediately
before the send, so politeness and capacity waits hold no Host unit)
apply — but scope [R-030] and
robots gates are not applied recursively
(there is no robots-for-robots); the verdict is taken from the final
response. A robots fetch that terminates without a final response —
redirect cap exhausted [R-130], redirect loop [R-132], a `Location`
that is missing, unparsable, or not an acceptable absolute http(s) URL
[R-130], hop SSRF block [R-400], a hop target matching the [CFG-037]
URL blocklist (the blocklist MUST NOT be bypassable by redirects —
robots fetches included), or an [ERR-018] hop-wait abort — is a
network-class failure: the Host moves to
UNKNOWN/deferral per §2.3 (fail closed [DEC-007]). When the SSRF/egress
refusal is on a redirect hop, the Host of the redirecting hop that supplied
the offending `Location` is flagged `suspicious=true` per [R-402] — the
exchange has no URL Record, so no ST-180 landing exists; an initial-hop
block flags no Host. robots.txt exchanges
are not page fetches: they create no
fetch_events rows (visibility is via robots_queries_total [DOC-15 §1])
and never modify consecutive_failures or pages_crawled [R-112]. Their
politeness advance and unit acquisition/release mirror the host-side
effects of [T-1]/[T-2] — the window advances before the robots request is
sent, and the units are released when the exchange completes and its
verdict/cache update commits — but no URL Record participates: robots
exchanges commit neither [T-1] nor [T-2]. The one global and one
per-Host unit are acquired atomically before the robots request is sent
(mirroring [T-1]'s single-commit acquisition): while waiting for
capacity the exchange holds no units. A fetch task awaiting an in-flight
acquisition ([R-105] follower) likewise holds no units of its own while it
waits — a hop task that awaited a target-Host verdict while holding its
[T-1] global unit [R-131] would deadlock against an unstarted acquisition when the pool is saturated (its own unit is the one the exchange needs, and no exchange timeout ever runs): the await therefore releases the task's global unit for the wait and re-acquires it atomically before the next hop request is sent, exactly as the exchange itself acquires before sending. With both waits unit-free, a saturated pool cannot deadlock against robots acquisition — in-flight tasks release their units within their timeouts, and bounded awaits expire with the exchange's own timeouts.

### 2.3 Status interpretation

Interpret the HTTP status of the robots request per RFC 9309:
   - `2xx` → parse per RFC 9309. Parsing is error-tolerant (RFC 9309 §2.2.2;
     [NFR-014] enumerates the deliberate deviations): unrecognized or
     malformed lines are ignored, so a 2xx body that decodes successfully
     always yields a rule set, possibly empty — an empty rule set ⇒ ALLOW
     everything, exactly like `4xx`. A 2xx body that fails to decode (e.g. a
     `Content-Encoding` failure) yields no rule set and is a body-decode
     failure handled by the later `5xx` / network-error / body-decode-failure
     bullet ⇒ UNKNOWN and Host deferral (NOT by the `4xx` allow-all bullet,
     which applies only to a decoded `4xx` response), so "never yields
     UNKNOWN" holds only of bodies that actually decode [AC-110], [AC-227].
     Group selection per [R-100]. Only the first
     `min([CFG-016], 500 KiB)` of the body is processed (§2.2; the 500 KiB
     term is the RFC 9309 size cap), excess bytes are ignored.
   - `4xx` (incl. 404) → treat as "allow everything" for this Host.
   - **Catch-all for non-status outcomes:** every other terminal outcome of
     the exchange machinery (§2.2) — initial-hop SSRF block [ERR-004], header
     block > 64 KiB [ERR-016], certificate
     verification failure [ERR-003 permanent], premature EOF/short body — is
     a network-class failure ⇒ UNKNOWN/deferral exactly like the `5xx` bullet
     below. (Security rules keep precedence [R-000]: an SSRF-blocked robots
     target is still never connected to; the catch-all governs only the
     verdict, which is UNKNOWN.) Only a decoded final `2xx`/`4xx` response
     yields an authoritative verdict.
   - `5xx` / network error / body that fails to decode (e.g. `Content-Encoding`
     failure) / an interim-only `1xx` stream with no final status before the
     header timer [DOC-09 §4] / a final status in none of the categories above
     and not a followable redirect (a `3xx` outside the [R-130] follow set —
     e.g. a spurious `304`: the robots request carries no validators, and
     servers MUST NOT send `304` to an unconditional request, but MUST NOT
     is not a guarantee [R-144]) → **UNKNOWN**: mark Host
     `robots_deferred_until_mono = now + 1000 × backoff_s` with
     `backoff_s = min([CFG-044] × 2^(n−1), [CFG-040])`, where n is the
     consecutive-failure streak count **after** incrementing
     `hosts.robots_defer_failures` for this failure (so the first failure of
     a streak defers by exactly [CFG-044], the second by [CFG-044]×2, and
     so on, capped at [CFG-040]; seconds-valued configuration converted
     ×1000 to the monotonic ms unit, above; the failure streak is persisted
     as `hosts.robots_defer_failures` [DOC-11 §1] so escalation survives
     restarts and is cleared when an authoritative verdict is obtained);
     `robots_deferred_since_mono` is set on the first
     deferral of the streak; both deferral timestamps
     (`robots_deferred_until_mono`, `robots_deferred_since_mono`) are cleared
     when an authoritative verdict is obtained. No page fetches to that Host
     while deferred [DEC-007] — **except** an initial fetch whose normalized
     path is exactly `/robots.txt` (query disregarded), which §3(a),
     [FR-011(d)] and [FR-030] implicitly allow even while the Host is INITIAL
     or DEFERRED, with no applicable robots verdict at [R-054] send-time
     re-check [AC-212], [AC-226]; a recrawl eligibility re-check under §3(c)
     and a redirect hop target under §3(b)/[R-131] remain gated.

### 2.4 Cache stores

Cache stores: verdict function inputs + crawl_delay (seconds, from the applicable group) + fetched_at — the monotonic TTL basis `robots_fetched_at_mono` plus the wall-clock audit timestamp `robots_fetched_at`; persisted on the Host row (`robots_rules`) [DOC-11 §1].

- R-100: Group selection (a deliberate deviation from RFC 9309 §2.2.1, which
  *combines* rules from all matching groups — see [NFR-014]): a group matches
  the crawler when its `User-agent` value is a case-insensitive substring of
  the UA Token's product name (the part before `/`). If more than one non-`*`
  group matches, only the most specific one (longest `User-agent` value)
  applies; equal-length distinct matching groups (e.g. two different 4-char
  substrings of the product name) resolve to the **first such group in file
  order** — a total, deterministic tie-break. In particular, the `*` group
  MUST be ignored entirely whenever any matching specific group exists. If
  no group matches and no `*` group exists, the rule set is empty ⇒ ALLOW
  everything.
- R-101: Rule matching is byte-wise and case-sensitive against the URL's
  path concatenated, when a query is present, with `?` followed by the query
  string (so `Disallow: /*?` can match query-bearing URLs). **Percent rule
  (a documented deviation from RFC 9309 §2.2.2, which requires
  percent-encoded octets to be unencoded before comparison):** matching runs
  against the URL Identity's path/query *as normalized* ([DOC-06 §2] decodes
  unreserved octets and `%2F` to `/`, and lowercases surviving hex digits).
  Rule values are matched literally against that form and are NOT
  percent-decoded: a rule `Disallow: /a%2fb` consequently never matches (the
  identity carries `/a/b`), and a rule `Disallow: /a%41` never matches an
  identity carrying `/aA` — site owners author rules against the decoded
  identity form. (This keeps matching a pure function of the identity, which
  is what the gate consults.) Exactly two
  special characters are recognized in rule values: `*` (matches any
  sequence of characters, including the empty sequence) and a terminal `$`
  (anchors the end of the match target; no other `$` position is special);
  no other character is special. Precedence between a matching `Allow` and
  a matching `Disallow` is by longest rule value in characters (wildcards
  counting as one); tie ⇒ `Allow`. An empty `Disallow` value ⇒ ALLOW
  everything.
- R-102: `Crawl-delay` is honored exactly as received — no clamping, including values > 60 s; a missing `Crawl-delay` ⇒ use [CFG-007]. If the applicable group contains multiple `Crawl-delay` lines, the first one applies (error-tolerant parsing ignores the rest).
- R-103: If a Host remains continuously in the UNKNOWN/deferred state for ≥
  [CFG-040] — measured from `robots_deferred_since_mono` [DOC-11 §1] — every
  URL Record on that Host in a gated state (ST-100 or ST-150) MUST be moved
  to ST-190/`ROBOTS_UNKNOWN_TIMEOUT` with `next_attempt_mono` **and**
  `due_at_mono` cleared (timers must not survive outside their states
  [DOC-13 §4], [R-062], [DOC-07 §2] standing exception (1);
  bounded resource use under permanent robots failure [G-4]); until that
  threshold is reached, gated URLs stay in
  their current state and are reconsidered after each deferral expiry. In-flight
  records (ST-110/ST-120) are never affected; ST-130 records complete normally.
  The threshold expiry (`robots_deferred_since_mono + 1000 × [CFG-040]`, seconds-valued configuration converted ×1000 to the monotonic ms unit, above) is a
  scheduler wake source [R-211], and the scheduling loop performs the sweep.
  The sweep condition is re-evaluated on every scheduler iteration (its wake
  sources — discovery, deferral-expiry retries, due-time promotions — recur
  while the Host stays deferred): the sweep is not a one-shot pass at the
  threshold expiry — every gated ST-100/ST-150 record on the Host is moved to
  ST-190/`ROBOTS_UNKNOWN_TIMEOUT` (clearing both timers [DOC-07 §2]),
  including records that enter a gated state after the threshold first passed
  (new discoveries, ST-140→ST-100 recrawl promotions) [AC-232].
- R-104: Revalidation (stale-while-revalidate): when the cached entry has
  expired ([CFG-008] TTL) but exists, the refetch is triggered by the first
  gate query needing a verdict and performed per §2.2–§2.3 above
  (single-flight [R-105]); while it is in flight, the previous entry's rules remain authoritative
  for gate queries. A terminal 2xx/4xx response replaces the cached verdict
  atomically; a failure moves the Host to deferral per §2.3 (the stale rules
  are retained for the next successful parse but do not gate during
  deferral).
- R-105: Robots acquisition is single-flight per Host and lazily initiated:
  at most one robots.txt exchange per Host is in flight at any time. A gate
  query arriving while an acquisition is in flight **awaits** that exchange's
  verdict (committed atomically per [R-104]) instead of starting another —
  **except** during TTL revalidation, where an expired-but-present cached
  entry remains authoritative and gate queries are answered from its stale
  rules without awaiting ([R-104]). The await therefore applies exactly when
  the Host is INITIAL or DEFERRED (no usable cached entry); under OK with an
  expired entry the stale-while-revalidate path governs. The exchange is initiated by the first event needing a verdict:
  a gate query against a Host with `robots_state` = INITIAL [FR-030], the
  first gate query after cache TTL expiry ([R-104] revalidation), or the
  first gate query after a deferral expires (the §2.3 deferral-expiry
  retry). While no
  authoritative verdict exists, the gate returns UNKNOWN [DEC-007]; an
  acquisition's completion is a scheduler wake source [R-211].
- R-106: `robots_state` lifecycle (the column is the single authoritative
  gate input [DOC-11 §1]): INITIAL from Host-row creation until the first
  authoritative verdict; a parsed 2xx response ⇒ OK (rules cached, the
  applicable group's `crawl_delay_s` stored); a 4xx response ⇒ ALLOW_ALL
  (empty rule set — allow everything); entering deferral (§2.3, including a
  failed revalidation [R-104]) ⇒ DEFERRED; obtaining an authoritative
  verdict ⇒ OK or ALLOW_ALL with all three deferral columns cleared
  (§2.3). The gate verdict is UNKNOWN iff `robots_state` ∈ {INITIAL,
  DEFERRED} — including after a deferral expires while the retry [R-105]
  is still in flight — and is otherwise computed from the cached rules:
  ALLOW/DISALLOW under OK, ALLOW under ALLOW_ALL. `robots_fetched_at_mono`
  is (re)set exactly when an authoritative verdict is stored (§2.4).

## 3. Enforcement points

The robots verdict gates:
(a) every initial fetch of a URL identity — evaluated during dispatch
    selection, while the record is ST-100 [FR-011(d)] — **except** a fetch
    whose normalized **path is exactly `/robots.txt`** (the query string, if
    any, is disregarded for this exemption only), which RFC 9309 §2.2.2
    declares implicitly allowed: a discovered link to a Host's `/robots.txt`
    is fetched without a robots verdict (it is ordinary page content if the
    server serves it as data; fetching it cannot bootstrap its own rules);
    this exemption applies at (a) only — a recrawl eligibility re-check
    under (c) is gated like any other URL, and a redirect hop target under
    (b) is gated even when its path is `/robots.txt`; because the exempt
    fetch is dispatched without a robots verdict, the [R-054] send-time
    re-check has no applicable verdict and does not abort it;
(b) every redirect hop target [FR-021];
(c) recrawl eligibility re-check at dispatch time (verdicts can change between runs).
A verdict that changes after [T-1] but before the request is sent is handled
by [R-054]: DISALLOW ⇒ ST-110→ST-190 with unit release; UNKNOWN (Host
deferred) ⇒ compensated back to ST-100 and reconsidered after deferral
expiry.

## 4. Rate limiting math

For each Host h, HOST REGISTRY maintains monotonic `next_allowed_fetch_at_mono(h)`.

```
EffectiveDelay(h) = max( CFG-007,                  // ms [CFG-007]
                         1000 × crawl_delay_s(h),  // Crawl-delay is stored in
                                                  // seconds [DOC-11 §1]; ×1000
                                                  // converts to ms — comparing
                                                  // raw seconds against ms terms;
                                                  // NULL crawl_delay_s (no
                                                  // applicable group / ALLOW_ALL)
                                                  // contributes 0, so the
                                                  // [CFG-007] floor governs.
                                                  // Comparing raw seconds
                                                  // against ms terms (5 ≠ 5000)
                                                  // would under-wait 1000×
                         backoff_ms(h) )           // backoff term applies only
                                                  // if [CFG-011]=true; ALL THREE
                                                  // TERMS ARE MILLISECONDS
backoff_ms(h)     = consecutive_failures(h) = 0
                    ? 0
                    : min(CFG-022 * CFG-023^(consecutive_failures(h) - 1),
                          CFG-035)
                    // reset to 0 on any success; exponent aligned with the
                    // per-URL retry formula [DOC-13 §3]
```

Dispatch of a task for h atomically: verify `now ≥ next_allowed_fetch_at_mono(h)`
and inflight < CFG-009, then set
`next_allowed_fetch_at_mono(h) = max(next_allowed_fetch_at_mono(h), now) + ceil(EffectiveDelay(h))`.
(EffectiveDelay can be fractional — `1000 × crawl_delay_s` is REAL [DOC-11 §1] — while `next_allowed_fetch_at_mono` is an INT millisecond timestamp; the advance is rounded **up** to the next whole millisecond, never down, so two conformant implementations cannot differ by 1 ms per dispatch.)

- R-110: Start-to-start spacing between two requests to one Host ≥ EffectiveDelay — guaranteed by construction above. The request for a dispatched URL MUST be sent immediately after [T-1] commits; the only permitted pre-send step is the [R-054] re-check (which, when it fires, sends nothing), so dispatch-to-send latency cannot erode the guarantee.
- R-111: HTTP `Retry-After` on 429/503 responses overrides computed backoff when larger: `next_allowed_fetch_at_mono = max(current next_allowed_fetch_at_mono(h), computed, now + 1000 × Retry-After)` (delta-seconds converted ×1000 to the monotonic ms unit; the current-window operand keeps the window monotonic — with [CFG-009]>1 a later dispatch may already have advanced it past this request's `computed` before the 429/503 completes, and the bare assignment would move `next_allowed_fetch_at_mono` backward under that later dispatch's start-to-start spacing, violating [R-110]). Here *computed* is defined: it is the timestamp the [FR-012] dispatch-time advance would have produced for that Host had the post-increment `consecutive_failures` been in effect at dispatch — `max(window_before_dispatch, dispatch_now) + ceil(EffectiveDelay)` evaluated with the post-increment counter (so a just-incremented host's dynamic backoff is already in the operand), applied exactly **once** at dispatch; the bare `now` in the formula is the response-receipt instant (the same `now` [DOC-13 §3] uses for `now + ceil(delay)`), so the host window and the per-URL timer cannot diverge by a fetch duration; it is never a second advance applied to the current window at completion time (a smaller `Retry-After` therefore leaves the window the no-`Retry-After` dispatch installed, rather than advancing it a second time). `Retry-After` is parsed as delta-seconds or HTTP-date (RFC 9110); an HTTP-date converts to a delta against the response's own `Date` header when present, else the local receive wall-clock, then ×1000; unparseable values are ignored (computed backoff applies).
- R-112: `consecutive_failures(h)` is incremented exactly by retryable page-fetch failures completed against Host h — outcome RETRYABLE with error_class ∈ {ERR-001 (transient resolution failure; permanent NXDOMAIN excluded), ERR-002, ERR-003, ERR-005, ERR-006, ERR-012, ERR-013}. ERR-010 (deferral), ERR-018 (hop politeness abort — the wait reflects the target Host's own Crawl-delay, and the last exchange ran against the redirecting Host, whose behavior caused no failure; penalizing either Host's failure history would be wrong), and every PERMANENT outcome leave it unchanged; any SUCCESS/UNCHANGED page fetch resets it to 0 [R-231]. robots.txt exchanges never modify it (their failure semantics are the deferral streak, §2.3). For redirect chains crossing Hosts, all host-counter effects (`consecutive_failures`, `pages_crawled`) attribute to the Host of the final hop — the exchange that produced the outcome; the source Host's counters are unaffected ([T-2]).

## 5. Honesty

- R-120: UA Token format: `[ProductName]/[version] (+[contact-url])`; constant across all requests [CFG-018]. Compression/fingerprint variation is forbidden.
- R-121: Conditional requests (`If-None-Match`/`If-Modified-Since`) SHOULD be sent on refetches when validators are known. A `304` received when a usable stored payload exists is classified as success-unchanged: freshness metadata is refreshed and the old payload hash is reused [DOC-09 §4]. A `304` with no usable stored payload is a cache miss governed by [R-144], not a success: the crawler performs exactly one unconditional refetch in the same attempt, and if that refetch also returns `304` the outcome is PERMANENT with `error_class='ERR-014'` [DOC-09 §4], [DOC-13 §1], [AC-059], [AC-101]. Only the first sub-case resets host `consecutive_failures` [R-112], [R-231].
