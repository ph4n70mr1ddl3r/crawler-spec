---
id: DOC-14
title: Configuration Reference
version: 1.59.0
---

# Configuration

Single validated document [DEC-011]. Unknown keys ⇒ startup error.
Every parameter is referenced elsewhere only by its CFG id.

## General

| ID | Name | Type | Default | Range / notes |
|----|------|------|---------|---------------|
| CFG-001 | seeds | URL list | — required, ≥1 | normalized per [DOC-06 §2] and filtered at load: ingestion trap filters ([CFG-029] param blocklist, [CFG-037] URL blocklist, [CFG-030] path-shape guard, [CFG-004] depth [DOC-06 §5]) and enqueue-time caps ([CFG-005]/[CFG-006] [FR-005]) apply, recording ST-190 reasons per [DOC-06 §5]/[FR-003]/[FR-005] when recorded; out-of-scope seeds abort startup under [V-4] for [CFG-002]=`PREFIX_LIST`, and under the other modes a config seed is always IN_SCOPE [R-032] (a config seed is never recorded ST-190/`OUT_OF_SCOPE`; a runtime seed violating [V-4] is handled per [FR-006]); re-ingested idempotently on every start ([FR-006], [NFR-012]) |
| CFG-002 | scope_mode | enum | `SEED_DOMAINS` | `SEED_DOMAINS \| SEED_HOSTS \| PREFIX_LIST` [DOC-06 §4]; referenced by ID ([CFG-002]) at every use site |
| CFG-003 | allowed_schemes | list | `[https, http]` | non-empty subset of {http, https} [V-6] |
| CFG-039 | scope_prefix_list | list | `[]` | required iff [CFG-002]=PREFIX_LIST; entries are absolute http(s) URLs — only scheme, host, and path participate in matching (query/fragment ignored); scheme/host compare case-insensitively **by effective port** (an entry's explicit default port is equivalent to its absence, [DOC-06 §4]), path verbatim and case-sensitively; a candidate path matches an entry iff it equals the entry path or begins with it followed by `/` (segment-boundary prefix — `/foo` does not match `/foobar`); an empty entry path matches every path on its host, an entry path of `/` matches the root path and any path beginning with `//` (the segment-boundary clause applied literally) [DOC-06 §4] |
| CFG-004 | max_depth | int | 5 | 0–50 |
| CFG-005 | max_urls_total | int | 100000 | >0; system-wide cap on all non-EXCLUDED URL Records (any state except ST-190 — ST-100/ST-110/ST-120/ST-130/ST-140/ST-150/ST-180 all count) [FR-005(1)]; the cap is enforced at enqueue time on the candidate — a redirect final-target upsert [R-062] creating a record at chain completion is exempt from this enqueue check (bounded by in-flight chains [FR-005(1)(A)]) and may transiently push the non-EXCLUDED total above [CFG-005]; the created record thereafter counts like any other non-EXCLUDED record toward subsequent enqueue checks |
| CFG-006 | max_pages_per_registrable_domain | int | 10000 | >0; per Registrable Domain [FR-005]: counts only successes(D){ST-130, ST-140} + inflight(D){ST-110, ST-120} on that domain (ST-100/ST-150 do not count), enforced at enqueue and at the dispatch gate [FR-011(e)]; a redirect final-target upsert [R-062] is exempt only from those enqueue/dispatch checks at its creation point (bounded by in-flight chains [FR-005]), counts toward successes(D) upon successful chain completion, and may transiently exceed the cap by chains already in flight [FR-005] — the name's "pages" misleads: in-flight records count before any page exists |

## Politeness & concurrency

| ID | Name | Type | Default | Range |
|----|------|------|---------|-------|
| CFG-007 | politeness_delay_ms | int | 5000 | 0–600000; millisecond-valued base start-to-start spacing term [DOC-00]; Effective Delay = max([CFG-007], 1000×`crawl_delay_s`, dynamic backoff if [CFG-011]=true) [DOC-08 §4] — a sub-1000 value under-waits 1000× against seconds-valued terms [DOC-08 §2.1] |
| CFG-008 | robots_cache_ttl_s | int | 3600 | 60–86400 |
| CFG-009 | per_host_concurrency | int | 2 | 1–16 |
| CFG-010 | global_concurrency | int | 64 | 1–1024 |
| CFG-011 | dynamic_backoff_enabled | bool | true | gates the host-level dynamic-backoff term of Effective Delay ([DOC-08 §4]): when true, a Host's `consecutive_failures` adds `backoff_ms(h)` = 0 when `consecutive_failures(h)=0`, else min([CFG-022] × [CFG-023]^(cf−1), [CFG-035]) (no jitter) to the spacing [DOC-08 §4]; when false, the term is 0 |
| CFG-040 | robots_defer_max_s | int | 86400 (24 h) | 60–604800; cap for robots-deferral exponential backoff [DOC-08 §2], and the continuous-deferral duration after which gated URLs go ST-190/`ROBOTS_UNKNOWN_TIMEOUT` [R-103]; [V-7] requires [CFG-044] ≤ this value |
| CFG-044 | robots_defer_backoff_start_s | int | 60 | 1–3600; initial robots-deferral backoff [DOC-08 §2] (the ×2 doubling factor is fixed) |

## Fetching

| ID | Name | Type | Default | Range |
|----|------|------|---------|-------|
| CFG-012 | connect_timeout_ms | int | 10000 | 1000–60000 |
| CFG-036 | dns_timeout_ms | int | 10000 | 1000–60000 [DOC-09 §2] |
| CFG-013 | tls_handshake_timeout_ms | int | 10000 | 1000–60000 |
| CFG-014 | response_header_timeout_ms | int | 30000 | 1000–120000 |
| CFG-015 | total_transfer_timeout_ms | int | 300000 | [CFG-014]..86400000 (the range maximum 86400000 is the upper bound; must be ≥ header timeout [V-2]); per-hop enforcement timer that resets at each redirect hop and does NOT span the whole chain [DOC-09 §2] — inter-hop politeness waits ≤ [CFG-035] are legal [R-131], so a chain of sub-limit hops may exceed [CFG-015] wall-clock without an ERR-012 abort; the reported `timings_ms.total` [R-145] DOES span the entire chain (including per-hop politeness waits) for observability only, never enforcement [AC-050], [DOC-03 Deployment model] |
| CFG-016 | max_payload_bytes | int | 5242880 (5 MiB) | 1–20971520 (20 MiB hard cap); the cap applies to the decoded Payload as well as the wire body: [R-310] decompression-bomb defense — decoded size counts toward [CFG-016] and decoding streams MUST abort as soon as the running decoded byte count exceeds it, classified identically to [FR-023] (outcome PERMANENT, error_class ERR-007, no partial payload persisted) [AC-022] |
| CFG-017 | max_redirects | int | 5 | 0–10 |
| CFG-018 | user_agent_token | string | — required | pattern: `name/version (+url)` |
| CFG-019 | from_header_email | string | null | valid email if set |

## Retry

| ID | Name | Type | Default | Range |
|----|------|------|---------|-------|
| CFG-020 | retry_budget | int | 3 | 1–10 (total attempts); evaluated at failure time [DOC-13 §3]: a RETRYABLE outcome with `attempts ≥ [CFG-020]` lands ST-180 (`urls.last_error_class` recorded, `urls.next_attempt_mono`=NULL), otherwise ST-150 with backoff; a repeat yes-once class (ERR-003/ERR-013) lands ST-180 below budget per the [R-232] gate, which is evaluated first. Lowering [CFG-020] between Runs makes the defensive ST-150→ST-180 edge live [DOC-07 §2] |
| CFG-022 | retry_backoff_base_ms | int | 2000 | 100–60000; per-URL retry backoff base ([DOC-13 §3]: `delay = [CFG-022] × [CFG-023]^(attempts−1)`, jittered by [CFG-024], clamped by [CFG-035]); the same base also seeds per-host dynamic backoff ([CFG-011]) |
| CFG-023 | retry_backoff_factor | float | 2.0 | 1.0–10.0; exponential factor for [CFG-022] in both per-URL retry backoff ([DOC-13 §3]) and per-host dynamic backoff ([CFG-011]) |
| CFG-024 | retry_backoff_jitter | float | 0.25 | 0–0.5 (fraction); multiplies the computed per-URL retry backoff by `(1 + U(−1,+1)×[CFG-024])` [DOC-13 §3] (full band ±fraction, seeded by (url_identity, attempt) per the deterministic draw [DOC-12 §4] for replay determinism [NFR-006]); applied before the [CFG-035] clamp, which caps the *computed* (jittered) backoff — a `Retry-After` floor on 429/503 is applied after the clamp and is never clamped [R-111] |
| CFG-035 | max_backoff_delay_ms | int | 3600000 (1 h) | 1000–86400000; cap for the computed per-URL retry backoff [DOC-13 §3] and per-host dynamic backoff [DOC-08 §4], and the redirect-hop politeness-wait threshold ([ERR-018] [R-131]); the cap applies to the computed backoff only — an HTTP `Retry-After` larger than [CFG-035] is honored unclamped, applied last as a never-clamped floor [R-111], [AC-024], [DOC-13 §3] |

## Recrawl & refresh

| ID | Name | Type | Default | Range |
|----|------|------|---------|-------|
| CFG-021 | refresh_on_rediscovery | bool | false | when enabled, rediscovery of an ST-140 URL Record re-admits it to ST-100 with `due_at_mono := now`, `attempts := 0`, and priority recomputed [FR-051], [R-052] — including a no-store record suppressed by the one-shot rule [R-221], [FR-050], [AC-072], [AC-135]; when disabled, rediscovery updates `last_seen_at` only (never changes state), and a no-store record remains terminal ST-140 and is never re-crawled |
| CFG-025 | recrawl_interval_s | int | 604800 (7 d) | ≥0; 0 = never recrawl (one-shot fetch: no recrawl due time is installed, `urls.due_at_mono`=NULL [DOC-12 §4]); a successful completion carrying `Cache-Control: no-store` is one-shot for recrawl purposes even when [CFG-025]>0 — [T-2] leaves `urls.due_at_mono` NULL, suppressing the ST-140→ST-100 due-time promotion until a rediscovery refresh ([CFG-021]=true) re-admits it [R-221], [FR-050], [AC-072], [AC-135] |
| CFG-026 | recrawl_jitter_fraction | float | 0.2 | 0–0.9 |

## Storage & traps

| ID | Name | Type | Default | Range |
|----|------|------|---------|-------|
| CFG-027 | retention_days | int | 90 | ≥0; 0 = keep forever; age limit on **pages rows** only ([DOC-11 §6]): the oldest pages rows are deleted first — content blobs and page_artifacts rows left unreferenced by those deletions are collected in the same sweep ([DOC-11 §6], [R-502]), URL Records are governed by [CFG-043] and fetch_events by [CFG-033] |
| CFG-028 | store_non_html | bool | true | allowed types [R-143]; when false the effective allowed list is empty and every non-HTML 2xx classifies PERMANENT/ERR-008 with the payload discarded → ST-180 [FR-041]; when true, the fixed set's types are stored (never parsed) [DEC-006] |
| CFG-029 | url_param_blocklist | list | `["sid","sessionid","phpsessid","jsessionid"]` | glob patterns on param names, matched per [R-043] (names extracted per [DOC-06 §5] filter 2) |
| CFG-030 | max_similar_paths_per_host | int | 500 | >0; trap guard [DOC-06 §5] — at most [CFG-030] non-excluded URLs per Host may be admitted with a given path shape; the excluded ST-190/`TRAP_PATH_BUDGET` records sharing that shape also count toward the counter [R-042] |
| CFG-031 | manual_boosts | list | `[]` | `{prefix, boost}` pairs, boost 0–300; a prefix matches as a case-sensitive string prefix of the URL identity; multiple matches ⇒ largest single boost [DOC-12 §2] |
| CFG-043 | url_record_retention_days | int | 180 | ≥0; 0 = keep forever; DEAD/EXCLUDED record retention basis [DOC-11 §6] (using `last_seen_at` when set, else `updated_at`); records with `is_seed=true` are exempt from the DEAD/EXCLUDED deletion step however stale — the Crawl Scope set is derived from all URL Records carrying that flag [FR-006], so deleting one would silently shrink the scope, permanently for runtime-injected seeds which are not re-ingested at startup [AC-043] |

## Operations

| ID | Name | Type | Default | Notes |
|----|------|------|---------|-------|
| CFG-032 | log_level | enum | `info` | debug/info/warn/error |
| CFG-033 | fetch_event_retention_days | int | 7 | ≥0; 0 = keep forever [DOC-11 §6] |
| CFG-034 | health_listen_addr | string | null | optional HTTP endpoint for metrics/health [DOC-15]; it exposes the mutating operator actions [DOC-16 §5] only when bound to a loopback address — a non-loopback bind disables seed injection, DEAD reset and drain trigger entirely, leaves only `/healthz` and `/metrics`, and logs a startup WARN [R-406], [AC-054] |
| CFG-045 | run_summary_every | int | 1000 | ≥1; completions between `run_summary` events [DOC-15 §4] |
| CFG-046 | retention_sweep_interval_s | int | 3600 | 60–86400; retention job cadence [DOC-11 §6] |
| CFG-037 | url_blocklist | list | `[]` | glob patterns matched per [R-043] against normalized URLs → ST-190/`BLOCKLIST` [DOC-06 §5] — this governs only the ingestion-time URL-blocklist trap filter applied to a new identity (config seed, runtime-injected seed [FR-006], discovered link [FR-042]); a URL matching a [CFG-037] pattern as a redirect hop target is not an ST-190 exclusion: [R-131] terminates the chain PERMANENT with `error_class='ERR-019'`, lands the source URL in ST-180 with `urls.last_error_class='ERR-019'` and `urls.next_attempt_mono=NULL`, records the refused hop in the source's `redirect_chain` [R-133], and creates no URL Record for the unfetched target [R-062] — the blocklist MUST NOT be bypassable by redirects [AC-056], [AC-067] |
| CFG-038 | record_out_of_scope | bool | true | record ST-190 rows for out-of-scope URLs instead of dropping silently [FR-004] — this governs only the ingestion-time Scope predicate applied to a new identity (config seed, runtime-injected seed [FR-006], discovered link [FR-042]); a URL failing the scope check as a redirect hop target is not an ST-190 exclusion: [R-030] terminates the chain PERMANENT with `error_class='ERR-015'`, lands the source URL in ST-180 with `urls.last_error_class='ERR-015'` and `urls.next_attempt_mono=NULL`, and creates no URL Record for the unfetched target [R-062], regardless of this setting [AC-143], [AC-068] (renamed from `log_exclusions`: it governs audit rows, not logging — the exclusions_total series [DOC-15 §1] is exposed regardless of this setting, and drops are counted in `urls_discovered_total{dropped}`) |

## Security

| ID | Name | Type | Default | Range / notes |
|----|------|------|---------|---------------|
| CFG-041 | egress_deny_ips | list | `[]` | IPs/CIDRs appended to the SSRF block set [R-400] |
| CFG-042 | egress_allow_private_ranges | bool | false | test-harness escape hatch: relaxes [R-400].2 **only** for loopback + RFC 1918 private ranges, and [R-401] non-default ports [R-405] — link-local/metadata, CGNAT, ULA, multicast, documentation, benchmarking, reserved ranges and [CFG-041] entries remain blocked even when true; MUST NOT be enabled in production; startup logs WARN when true |

## Validation rules

- V-1: All ranges above are inclusive; violation ⇒ abort before any I/O except reading the config file itself.
- V-2: `total_transfer_timeout_ms ≥ response_header_timeout_ms` required.
- V-3: Config hash (SHA-256 of canonical serialization) recorded in every `runs` row. Canonical serialization: the validated configuration object serialized as UTF-8 JSON with object keys sorted lexicographically at every level, no insignificant whitespace (separators `,` and `:`), list order preserved as configured, numbers in ECMAScript `Number::toString` rendering (shortest round-trip form: `1e-7` not `0.0000001` for 10⁻⁷ — ECMAScript uses exponential notation only below 10⁻⁶ and at or above 10²¹, e.g. `1e-7`, `1e+21` — and an integer-valued float such as [CFG-023]=2.0 renders without a decimal point), strings escaped per ECMAScript `JSON.stringify` (non-ASCII characters emitted literally as UTF-8; only quote, backslash, and control characters escaped), and `null` for absent optionals — so one validated value has exactly one byte form in every implementation; the SHA-256 is taken over those bytes. This fixed form is what makes `config_hash` — and every hash-seeded deterministic choice keyed on it ([DOC-12 §4] recrawl jitter) — reproducible across implementations and restarts [NFR-006].
- V-4: If [CFG-002]=`PREFIX_LIST`, every seed MUST match ≥1 entry of [CFG-039]; violation aborts startup [DEC-011] (a seed that is out of scope would otherwise silently crawl nothing).
- V-5: [CFG-018] MUST match the UA Token pattern `name/version (+url)` [R-120], and [CFG-019], when set, MUST be a valid email address; violation ⇒ abort per [V-1].
- V-6: [CFG-003] MUST be a non-empty subset of {http, https} (an empty set would make every URL unacceptable and the crawl a no-op); violation ⇒ abort per [V-1].
- V-7: [CFG-044] MUST be ≤ [CFG-040] (the initial robots-deferral backoff must not exceed its cap); violation ⇒ abort per [V-1].
