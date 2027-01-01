---
id: DOC-15
title: Observability
version: 1.59.0
---

# Observability

## 1. Metrics (expose via health endpoint and/or push; exact wire format free)

Counters:

| Metric | Labels | Meaning |
|---|---|---|
| urls_discovered_total | outcome{ingested,duplicate,excluded,dropped} | [FR-003..FR-004]; partitions every **discovery-accounting event** exactly into four buckets — the partitioned event set is: every candidate presented for ingestion (config seed, runtime-injected seed [FR-006], discovered link [FR-042]) **plus** every redirect final-target upsert [R-062] (completion-path record creations/overwrites, which are not [FR-003]/[FR-004] ingestions but are accounted here because they create or re-sight a record) — each event increments exactly one bucket, and no event increments more than one bucket or zero buckets: (a) `ingested`: events resulting in a newly created URL Record — [FR-003] creations and redirect final-target upsert creations [R-062] (the latter are completion-path events, not [FR-003]/[FR-004] ingestions, but they are in the partitioned event set above) — excluding events that result in a `duplicate` or `excluded`/`dropped` bucket assignment; an idempotent `is_seed` update on a pre-existing record (seed re-injection [FR-006], config-seed re-ingestion [NFR-012]) is NOT `ingested` but `duplicate` [AC-032], [AC-058], [AC-090]; (b) `duplicate`: ingestion events finding a pre-existing record — rediscoveries ([FR-051], [INV-5], including seed re-injection [FR-006]) and redirect final-target upserts onto pre-existing records [R-062] — **including** upserts onto in-flight {ST-110, ST-120} target records (which record only `last_seen_at` and any `pages` row [R-062]): they are pre-existing records, so they count here, never as `ingested`; (c) `excluded`: ingestion events resulting in an audit ST-190 record with a reason code — out-of-scope with [CFG-038]=true, trap-filter rejections ([TRAP_PARAM] [CFG-029] / [TRAP_PATH_BUDGET] [CFG-030] / [BLOCKLIST] [CFG-037]), depth-limit exceedance ([DEPTH_LIMIT] [CFG-004]), enqueue-time cap ([CAP_REACHED] [FR-005]) — URLs excluded from fetching via an audit ST-190 record, not silently dropped. `excluded` and `dropped` are disjoint buckets: `excluded` captures URLs producing ST-190 with a reason code, while `dropped` captures URLs producing no-record discards. Because the four buckets partition *ingestion* events, only ST-190 outcomes decided during ingestion belong here; ST-190 transitions taken later by an already-recorded URL — gate-time robots DISALLOW [FR-031], dispatch-time cap [FR-011(e)], the robots-unknown sweep [R-103] — are not ingestion events and increment `exclusions_total` only, never `urls_discovered_total` [AC-098]. (d) `dropped`: no-record discards — unacceptable URLs ([R-001]/[R-002], runtime-seed rejects included [FR-006]: they have no URL Identity to store but are counted here identically to discovery-time discards), OUT_OF_SCOPE with [CFG-038]=false [FR-004], per-page candidate-cap overflow [R-159]. |
| state_transitions_total | from,to | every legal transition pair [ST-*]; `from=creation` labels the three record-creating **classes** (five concrete `to` values) — creation→ST-100 [FR-003] (new URL Record ingress), creation→ST-190 [FR-004] (ingestion filter outcomes only: out-of-scope, trap filters, depth limit, enqueue-time cap [DOC-06 §5], [FR-005]), and creation→ST-130 / ST-150 / ST-180 [R-062] (redirect final-target upsert creations) — all other transitions bear their own `from` label per [DOC-07 §2] (e.g. dispatch, robots re-check, reset, operator actions). Robots exclusions are never creation transitions: a gate-time DISALLOW is ST-100→ST-190 [FR-031], [R-054], and a robots-unknown sweep is ST-100→ST-190 or ST-150→ST-190 [R-103] [AC-098]. |
| fetch_attempts_total | outcome,error_class | FetchResult outcomes |
| bytes_downloaded_total | content_type_class | post-decode bytes of every response body received, whatever its later disposition — robots.txt bodies included ([DOC-08 §2.2]: the same fetch machinery, classed by its Content-Type like any body); bodies discarded by type ([ERR-008]) still measure full ingress; a body aborted by size ([ERR-007]) measures the **wire bytes received up to the abort** (a partially-decoded stream has no defined post-decode count — the counter increments on the wire-received side for aborted bodies, and on the post-decode side for completed ones; for bodies transferred with `Content-Encoding` the wire size and the post-decode size differ, so the two sub-counts are **not** comparable for encoded bodies and MUST NOT be reconciled); a `304` body contributes nothing; class ∈ {html, xml, image, pdf, text, other} (html = text/html + xhtml; xml = application/xml + text/xml + rss + atom) |
| content_length_mismatch_total | — | counted when received body size ≠ the `Content-Length` header value [R-141]; a `304` response is exempt — its `Content-Length` describes the selected representation, not a received body, and is never counted as a mismatch [R-141] |
| robots_queries_total | verdict{allow,disallow,unknown} | one increment per committed robots.txt acquisition verdict (exchange outcome) [DOC-08 §2.2]–§2.3, [R-104], [R-105] — ALLOW for an authoritative 2xx rule set or 4xx allow-all, DISALLOW for a matching Disallow rule, UNKNOWN for a network/5xx/body-decode/cap/SSRF deferral; matches the C4 verdict enum. It counts exchanges, **not** individual gate queries (which single-flight coalesces onto one exchange [R-105], or are answered from stale cached rules during revalidation [R-104]), and never page fetches — it is the visibility channel for robots exchanges, which create no `fetch_events` rows [AC-233] |
| exclusions_total | reason | cumulative entries into ST-190, by reason code — creations ([DOC-07 §2]) and later transitions in alike; monotonic, not the live count (that is the `excluded_count` gauge); the series is exposed regardless of [CFG-038]; only ingestion-time creations have a counterpart in `urls_discovered_total{excluded}`, since that bucket partitions ingestion events, so reason codes that arise solely from later transitions (`ROBOTS_DISALLOW` at the gate [FR-031], `ROBOTS_UNKNOWN_TIMEOUT` via the sweep [R-103], dispatch-time `CAP_REACHED` [FR-011(e)]) increment `exclusions_total` alone [AC-098]; entries for OUT_OF_SCOPE under [CFG-038]=false create no ST-190 record and are counted only by `urls_discovered_total{dropped}` [FR-004] |

Gauges:

| Metric | Meaning |
|---|---|
| frontier_size | count of due dispatch candidates — ST-100 records with `due_at_mono ≤ now` [DOC-12 §1], [FR-010] (a NULL or future `due_at_mono` ST-100 record is pending, not frontier — awaiting-scheduling ST-100 records whose due time has not arrived are exactly the records [DOC-12 §1]'s candidacy rule excludes) |
| inflight_global / inflight_per_host{host} | live concurrency |
| host_next_allowed_ms{host} | ms until host eligible |
| dead_count, excluded_count | lifecycle totals |
| suspicious_hosts | count of hosts ever flagged `suspicious=true` in this crawl lineage [R-402] — the flag is permanent until manually cleared by the operator, so (per [R-402]) this counts every ever-flagged Host, not merely currently-flagged ones |

Histograms: `fetch_duration_ms` (by outcome), `payload_size_bytes`.

- R-240: Counters are monotonic within a Run (process-level counters reset on
  restart, §4); gauges reflect current truth; all labeled
  values come from closed enums in this KB, except the per-host series'
  `host` label — a host key, unbounded in value but bounded in cardinality
  by the set of Hosts the crawl has contacted.

## 2. Structured logs

One JSON line per event on stdout. Required fields: `ts`, `level`, `component`
(C1–C9), `event`. Fetch logs add: `url_identity`, `attempt`, `outcome`,
`error_class`, `http_status`, `final_url_identity`, `timings_ms`. Exactly one fetch log line is emitted
per attempt that reaches a classified outcome [DOC-09 §6], [AC-133]: redirect
hops [R-131] and the same-attempt [R-144] refetch are folded into that one line
[R-133], never emitted as extra log lines. An attempt interrupted by a crash
[R-060] or a send-time robots abort [R-054], [T-5] emits NO fetch log line —
no `outcome`/`error_class`/`http_status`/`timings_ms` exist for it and they MUST
NOT be synthesized [DOC-09 §6], [AC-131], [AC-132]. A robots.txt exchange yields
a gate verdict, not a page fetch, and creates no fetch log line [DOC-08 §2.2].

- R-241: No payload bodies in logs [NFR-016]; userinfo redacted [R-002].
- R-242: Log level from [CFG-032]; `debug` MAY add scheduler decision traces.

## 3. Health endpoint (optional, [CFG-034])

`GET /healthz` → 200 with JSON: `{state:"running|draining", uptime_s,
frontier_size, inflight_global, version, config_hash}`.
`GET /metrics` → metrics above. Bound to [CFG-034]. The mutating operator
actions of [DOC-16 §5] are additionally served by this listener **only**
when it is bound to a loopback address ([CFG-034], [R-406]); their exact
routes are implementation-defined and MUST be documented by the
implementation in its operator documentation.

## 4. Run summary

On graceful shutdown or every [CFG-045] completions, emit a `run_summary` event:
counts by final state, by error class, elapsed time, bytes total. This event is
the operator's primary progress signal. Process-level counters are
monotonic within a Run and reset on restart. `run_summary` events are emitted to the log stream only — no counts are persisted: the `runs` table [DOC-11 §1] stores `run_id`, timestamps, `config_hash`, and `config_json` only, and carries no aggregate columns, so the durable per-Run record is the configuration and lifecycle timestamps, not the summary counts.
