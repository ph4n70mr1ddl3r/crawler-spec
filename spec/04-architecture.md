---
id: DOC-03
title: System Architecture
version: 1.56.0
---

# Architecture

## Component overview

```
                 ┌────────────────────────────────────────────────────┐
 Seeds ─────────►│  INGESTOR                                          │
                 │  accepts seeds, normalizes, filters, enqueues      │
                 └───────────────┬────────────────────────────────────┘
                                 ▼
                 ┌───────────────────────────┐
   Metadata ◄───►│  FRONTIER (priority due-   │
   Store         │  queue over URL Records)  │
                 └───────────────┬───────────┘
                                 │ next due URL(s)
                                 ▼
                 ┌───────────────────────────┐     ┌────────────────┐
                 │  SCHEDULER                │◄───►│ HOST REGISTRY  │
                 │  politeness windows,      │     │ per-host state │
                 │  priority, backoff        │     └────────────────┘
                 └───────────────┬───────────┘
                                 ▼
                 ┌───────────────────────────┐     ┌────────────────┐
                 │  FETCHER (worker pool)    │◄────│ ROBOTS MANAGER │
                 │  HTTP client, redirects,  │     │ cache per Host │
                 │  timeouts, SSRF guard     │     └────────────────┘
                 └───────┬───────────────┬───┘
                         ▼               ▼
                 ┌───────────────────────────┐     ┌────────────────┐
                 │  EXTRACTOR                │     │ CONTENT STORE  │
                 │  parse, extract links &   │◄────│ SHA-256 blobs  │
                 │  content, emit discoveries│     │ (written by the │
                 │                           │blob │ fetch/completion│
                 └───────────────┬───────────┘pre- │ path [T-3])     │
                                 ▼            T-2  └────────────────┘
                          back to INGESTOR

                 ┌───────────────────────────┐
                 │  OBSERVABILITY            │
                 │  metrics, logs, health    │
                 └───────────────────────────┘
```

## Components and contracts

### C1 INGESTOR
- Input: Seed URLs (config + runtime API) and discovered URLs from EXTRACTOR.
- Responsibilities: normalization ([DOC-06 §2]), scope filtering ([DOC-06 §4]),
  URL Record creation at ingestion in Metadata Store, enqueue into Frontier.
- MUST be the only component that creates URL Records at ingestion: ST-100
  when the filters pass [FR-003], ST-190 on scope-filter/trap/enqueue-cap
  failure [FR-004], [DOC-06 §5], [FR-005] — with the out-of-scope outcome
  recorded as ST-190/`OUT_OF_SCOPE` only when [CFG-038]=true, otherwise
  silently dropped with no record [FR-004]. Records created by redirect
  final-target upserts [R-062] are *not* ingestion creations: the completion
  path writes them directly in their fetch-outcome state (ST-130/ST-150/ST-180)
  via [T-2] [DOC-07 §2].

### C2 FRONTIER
- A persistent, ordered collection of URL Records awaiting scheduling.
- Candidacy: `state = ST-100` with non-NULL `due_at_mono ≤ now` [DOC-12 §1];
  selection order among due candidates:
  `(priority DESC, url_identity ASC)` [FR-010].
- Backed by the Metadata Store; MAY keep in-memory indexes for speed, but the
  store is authoritative at all times [G-2].

### C3 SCHEDULER
- Repeatedly selects due URLs from Frontier respecting Effective Delay per Host
  and concurrency limits [DOC-12 §3], [DOC-08 §4].
- Owns HOST REGISTRY: per-host monotonic `next_allowed_fetch_at_mono`, inflight count,
  consecutive failure count (the per-host dynamic backoff is computed from
  it on demand — `backoff_ms(h)` [DOC-08 §4]; there is no stored multiplier).
- Emits fetch tasks to FETCHER workers; executes the dispatch transaction
  [T-1] itself, serially (the single scheduling loop, [R-212]); the
  completion transaction [T-2] commits concurrently on FetchResult
  classification (fetch workers evaluate robots/DNS gates per hop
  [DOC-08 §2.2], [R-131]) — only [T-1] is loop-serialized.

### C4 ROBOTS MANAGER
- Fetches/caches/parses robots.txt per Host [DOC-08 §2].
- Answers `allowed(url, ua_token) -> {ALLOW, DISALLOW, UNKNOWN}` (+ group
  crawl-delay) as a function of the Host's `robots_state` [R-106] — UNKNOWN
  whenever the state is INITIAL/DEFERRED, regardless of URL. During TTL
  revalidation the stale verdict remains authoritative and is replaced
  atomically on success [R-104]; concurrent queries single-flight on the
  in-flight exchange [R-105].

### C5 FETCHER
- Worker pool; its size is an implementation choice decoupled from the
  [CFG-010] global-unit counter: robots.txt exchanges hold global units
  [DOC-08 §2.2] and run outside page fetch tasks (C4, and worker-initiated
  acquisitions for hop gates [R-131]), and a fetch task awaiting a robots
  verdict releases its global unit for the wait and re-acquires it before
  the next hop send ([R-105], [R-212]) — so units held never simply equals
  pool occupancy, and a pool sized exactly to [CFG-010] must still leave an
  acquisition path runnable when every worker waits (the [R-105] release
  rule is what guarantees this).
- Performs DNS resolution + SSRF checks [DOC-16 §2], HTTP exchange with all
  timeout/retry rules [DOC-09], redirect following within caps.
- Returns a FetchResult with exactly the fields defined in [DOC-09 §6] for every
  attempt that reaches a classified outcome [FR-025]; a crash mid-fetch or a
  send-time robots abort [R-054], [T-5] produces no FetchResult (and no
  `fetch_events` row), and startup recovery [R-060] MUST NOT synthesize one
  [AC-132]. Never parses bodies as HTML; performs only transport duties: Content-Encoding
  decode with the decoded-size cap [R-310], payload hashing, and
  Content-Type/charset detection for caps and classification [DOC-09 §5].

### C6 EXTRACTOR
- For each successful fetch of a parseable type: decode charset, parse HTML,
  extract outbound links and content artifacts [DOC-10].
- Emits discovered URLs into INGESTOR; commits extraction via [T-4]
  (`page_artifacts` upsert, `pages` extraction-owned columns, ST-130→ST-140).
  Never writes blobs: the blob write precedes [T-2] on the fetch/completion
  path [T-3], [R-501].

### C7 METADATA STORE
- Relational store holding tables: `urls`, `pages`, `page_artifacts`, `hosts`,
  `fetch_events` (time-bounded), `runs`. Schemas in [DOC-11].

### C8 CONTENT STORE
- Immutable, content-addressed blob files: `blobs/<sha256[0:2]>/<sha256>`.
- Keyed by SHA-256 hex of payload bytes. Writes are atomic (temp+rename) [R-500].

### C9 OBSERVABILITY
- Metrics counters/gauges, structured JSON logs on stdout, optional HTTP health
  endpoint [DOC-15].

## Data flow invariants

- INV-1: Every URL identity dispatched from the Frontier exists as a URL Record
  before fetching begins. Redirect-hop targets are the sole exception: they are
  authorized in-flight by [R-131] and persisted on the source record's
  attempt row (`fetch_events.redirect_chain`)
  [R-133]; the chain's final target receives its own URL Record
  at completion per [R-062] **only when the chain actually sent to it** —
  a chain aborted before sending (scope/robots/blocklist/SSRF/deferral/
  politeness/loop/cap) creates no target record, and `final_url_identity`
  is then the redirecting hop's URL [R-062], [R-133], [DOC-07 §4].
- INV-2: A payload in the Content Store is written before any metadata row that
  references its hash is committed (referential safety after crash).
- INV-3: The number of per-Host units held against a Host never exceeds
  Per-Host Concurrency [CFG-009] at any instant — a task holds at most one
  Host unit at a time (released per hop when the responding Host's
  response arrives and re-acquired on the next Host before that hop is
  sent [R-051]/[R-131] step 1/4 — so a record still in ST-120 mid-chain
  may momentarily hold **no** Host unit between hops, and a chain aborted
  at a hop gate holds none at [T-2]) — host
  state persisted across restarts (rebuilt exact-zero [R-060]). The metered
  quantity is units held by tasks, not HTTP requests [DOC-00], [AC-137].
- INV-4: Successive request send-times to a Host (page requests, redirect
  hops, [R-144] refetches, and robots.txt exchanges alike) are separated
  start-to-start by ≥ Effective Delay, measured via HOST REGISTRY
  (`next_allowed_fetch_at_mono` [DOC-11 §1]) — further delayed where a
  `Retry-After` floor applies [R-111] [DOC-08 §4].
- INV-5: Discovery of a URL already present as a URL Record never duplicates
  it; it updates `last_seen_at` ([FR-051] mandates the update in every
  rediscovery branch) and — only for a record in ST-140 and only if
  [CFG-021]=true — moves it to ST-100 with `attempts` reset [FR-051],
  [R-052]; in every other state `last_seen_at` is the sole rediscovery
  effect. (Seed ingestion is the named exception: [FR-006] also sets
  `is_seed=true` — and recomputes priority — on a pre-existing record in
  any state.) A redirect final-target upsert [R-062] onto a pre-existing
  record is not a rediscovery: it updates `last_seen_at`, and its state and
  scheduling effects are exactly those [R-062] names. For a record in
  {ST-110, ST-120} it changes neither state, `attempts`, nor scheduling
  (on chain success the transaction still commits the target's `pages`
  row).

## Deployment model

Single OS process; graceful shutdown on SIGINT/SIGTERM (stop issuing fetches,
finish in-flight fetch tasks within their bounded timers — per-hop
[CFG-015], inter-hop waits ≤ [CFG-035] [DOC-09 §2], [R-131] — commit all
state, exit code 0 [AC-050]).
Each process start opens a new Run record (after config validation succeeds
[DEC-011]); graceful shutdown closes it (`finished_at`); a Run whose process
died is finalized by the next startup (`finished_at` := the finalizing
process's startup wall-clock time — an honest approximation; no heartbeat
mechanism is specified [DOC-11 §1]). A Crawl Session [DOC-00] spans all
Runs against one Metadata Store without an intervening store reset.
Persisted monotonic columns (`due_at_mono`, `next_attempt_mono`,
`last_fetch_mono`, `next_allowed_fetch_at_mono`, `robots_*_mono`) are rebased at startup by one
per-store epoch offset (a single wall-clock-anchored shift applied uniformly
to every monotonic column, so all cross-column comparisons are preserved);
a backward wall-clock jump between runs shifts the anchor by the same delta
for every column [DEC-008], [DEC-012], [DOC-11 §1]. Crash recovery on
startup: rebuild HOST REGISTRY and in-memory indexes from Metadata Store;
any URL Record left in {ST-110 (SCHEDULED), ST-120 (FETCHING)} is
reclassified per the crash rule [DOC-13 §5] — ST-150 (RETRY_WAIT) with
backoff, or ST-180 (DEAD) when the retry budget was exhausted [R-060] —
keeping its attempt count [DOC-07 §4].
