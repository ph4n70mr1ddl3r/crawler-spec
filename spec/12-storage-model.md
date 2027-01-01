---
id: DOC-11
title: Storage Model
version: 1.58.0
---

# Storage Model

Two stores only [DEC-003]. All timestamps UTC RFC 3339. All monotonic values
are **milliseconds** on the single counter [DEC-012], [DOC-08 §2.1] (stored as
integers; an implementation may map to wall-clock offsets at rest). Seconds-
valued configuration ([CFG-008], [CFG-025], [CFG-040], [CFG-044], [CFG-046])
and `Retry-After` delta-seconds are converted ×1000 at each use site — never
compared raw against a `*_mono` column. Day-valued retention configuration
([CFG-027], [CFG-033], [CFG-043]) is consumed as wall-clock days (§6), never
converted to a monotonic duration.

## 1. Metadata Store schema (logical)

```sql
urls (
  url_identity      TEXT PRIMARY KEY,     -- normalized URL [DOC-06]
  host_key          TEXT NOT NULL,        -- Host key (scheme, hostname, effective port) of the identity; scheme default port re-inserted when the identity carries none [DOC-00 Host]; host queries, trap-shape rebuild [R-042]
  registrable_domain TEXT NOT NULL,       -- eTLD+1 via the Public Suffix List for a name-based Host [DOC-00]; for an IP-literal Host, the canonical literal string itself [R-003], [DOC-00]; per-domain success cap key [FR-005]
  raw_first_seen    TEXT NOT NULL,        -- first raw form observed: the pre-normalization absolute input that yielded the identity — the seed string as supplied, or a discovered link's resolved absolute reference after [R-020]/[R-021] resolution and before [DOC-06 §2] normalization [FR-042]; for a [R-062] upsert-created target, the final Location after RFC 3986 §5 resolution [R-062]; creation-time only (never rewritten by an upsert onto a pre-existing record [R-062])
  state             TEXT NOT NULL,        -- ST-nnn code
  exclude_reason    TEXT NULL,            -- ST-190 exclusion reason code [DOC-06 §5], [FR-005], [R-040]; non-NULL ONLY in ST-190 — the column is defined only for ST-190 [R-062], so it MUST be NULL in every other state: an upsert that moves a record out of ST-190 clears the reason because the exclusion no longer applies, and since no upsert lands in ST-190 every existing ST-190 record is overwritten by a redirect final-target completion upsert landing in ST-130/ST-150/ST-180 with `exclude_reason` cleared [R-062], [DOC-07 §1], [DOC-07 §2], [AC-061(e)], [AC-134]; a stale reason surviving on a recovered/fetched record would re-exclude it
  priority          INT  NOT NULL DEFAULT 500,
  depth             INT  NOT NULL,
  is_seed           BOOL NOT NULL DEFAULT FALSE,  -- priority input [DOC-12 §2] AND seed-set membership for the Scope predicate [DOC-06 §4]: the set is derived from all URL Records carrying this flag [FR-006] (config seeds re-ingested idempotently on every start [NFR-012], runtime-injected seeds persisting as seed records); ingestion sets the flag idempotently on a pre-existing record without re-activating DEAD/EXCLUDED records [DOC-13 §4]; records with this flag are exempt from the DEAD/EXCLUDED deletion step however stale [DOC-11 §6], [CFG-043], [AC-043] — deleting one silently shrinks the Crawl Scope set, permanently for runtime-injected seeds which are not re-ingested at startup
  source_run_id     INT  NOT NULL,
  discovered_from   TEXT NULL,            -- parent url_identity
  attempts          INT  NOT NULL DEFAULT 0,
  last_error_class TEXT NULL,          -- error class of the outcome that entered ST-180 [DOC-13 §3], or of a RETRYABLE outcome that landed ST-150 via a redirect-chain upsert [R-062] — on either a newly created target record or a pre-existing one [AC-061(a)], [AC-061(d)], [AC-084], [AC-089], [AC-230]; cleared by every subsequent successful completion [T-2] (except a [R-062] upsert onto an in-flight {ST-110, ST-120} target record, whose class is left untouched per [R-062]) and by operator reset [DOC-13 §4]; NULL for crash-exhausted ST-180 records [R-060]
  consecutive_unchanged INT NOT NULL DEFAULT 0,  -- consecutive UNCHANGED 304s [R-121]; the authoritative, restart-enduring tally that drives the [DOC-12 §4] recrawl-interval doubling (multiplier capped at 4, before jitter) [AC-139]; MUST be reset to 0 (and the multiplier back to base_interval — k=0, multiplier=1) by any full (non-304) 2xx SUCCESS completion [DOC-12 §4], [T-2], [AC-139] — without that reset a single 304 leaves the interval doubled for the URL's remaining life
  next_attempt_mono INT NULL,             -- ST-150 backoff timer: non-NULL ONLY in ST-150 — a backoff timer must not survive outside ST-150 [DOC-12 §1], [AC-085]; NULL in every other state: a budget-exhausted RETRYABLE landing lands ST-180 with next_attempt_mono=NULL [DOC-13 §3], [AC-106] (the ERR-018 hop-abort window floor never lands on a DEAD record [AC-102]), and a crash-exhausted ST-180 carries NULL because no timer was ever installed [R-060], [AC-121]; cleared whenever a record leaves ST-150 — the ST-150→ST-100 promotion [DOC-12 §1], the [R-103] robots-unknown sweep [AC-027], an [R-062] upsert landing outside ST-150 [AC-061(e)], and operator DEAD reset [DOC-13 §4], [AC-053]
  once_retried_classes TEXT NOT NULL DEFAULT '[]', -- JSON array: yes-once error classes [R-232] already retried in the current attempt cycle; cleared when attempts resets to 0. The [R-232] "yes (once)" class check is evaluated FIRST, before the retry budget check [CFG-020] — per [DOC-13 §3] the gate takes absolute precedence: if the class is already listed the outcome is PERMANENT/ST-180 regardless of budget, otherwise the class is appended and the normal budget/backoff path applies.
  due_at_mono       INT NULL,             -- scheduler key component; set to now on ST-100 creation [FR-003], rediscovery refresh [FR-051], and operator DEAD reset [DOC-13 §4]; set to the computed recrawl due time on a recrawl promotion [DOC-12 §4]; set to `next_attempt_mono` on ST-150→ST-100 promotion [DOC-12 §1]; NULL for one-shot records ([CFG-025]=0, [R-221] no-store) that have no recrawl due time; NULL on every ST-180 landing and on entering ST-190; retained unchanged on an ST-150 landing until promotion overwrites it
  last_fetch_mono   INT NULL,             -- completion time of the most recent fetch attempt (set in [T-2])
  last_seen_at      TEXT NULL,            -- most recent sighting: updated by every rediscovery [FR-051], [INV-5] AND by a redirect final-target completion upsert [R-062] onto a pre-existing record, which is not a rediscovery but still updates this column [INV-5], [DOC-07 §4], [AC-134]; NOT a statement that a rediscovery occurred; retention basis when set, else updated_at [§6]
  created_at        TEXT NOT NULL,
  updated_at        TEXT NOT NULL,         -- set to the current wall-clock time by EVERY write to this row (creation, and every state/field update in [T-1]/[T-2]/[T-4]/[T-5], [R-062] upserts, rediscovery, retention-relevant transitions): the [CFG-043] retention basis when last_seen_at is NULL (§6) is only well-defined if this column advances on every write
)

pages (
  url_identity      TEXT NOT NULL,
  run_id            INT  NOT NULL,
  fetch_ts          TEXT NOT NULL,
  final_url_identity TEXT NOT NULL,
  payload_sha256    TEXT NOT NULL,        -- FK → blobs (Content Store)
  http_status       INT  NOT NULL,
  content_type      TEXT NOT NULL,
  charset           TEXT NULL,
  payload_size      INT  NOT NULL,
  etag              TEXT NULL,
  last_modified     TEXT NULL,
  title             TEXT NULL,            -- final artifact title, filled by [T-4] [DOC-10 §3]
  noindex           BOOL NOT NULL DEFAULT FALSE, -- from meta_robots, filled by [T-4] [FR-045]
  parse_ok          BOOL NOT NULL DEFAULT TRUE,  -- updated by [T-4] [DOC-10 §4]
  parse_reason      TEXT NULL,            -- ERR-009 detail when parse_ok=false [DOC-10 §4]
  PRIMARY KEY (url_identity, run_id)
)

-- Within a single Run a URL produces at most one pages row per attempt cycle
-- (a pages row is written only on a SUCCESS/UNCHANGED completion); any
-- same-run new attempt cycle that completes successfully — a rediscovery
-- refresh under [CFG-021]=true [FR-051], a recrawl-due promotion [FR-050], or
-- an operator DEAD reset [DOC-13 §4] — and a redirect final-target completion
-- upsert [R-062] onto a target with a same-run pages row UPSERTS (replaces)
-- the prior row for that (url_identity, run_id) key.

page_artifacts (
  payload_sha256    TEXT NOT NULL,
  final_url_identity TEXT NOT NULL,        -- page's final URL identity; with the
                                            -- payload's own <base href> it determines
                                            -- the link-resolution base [R-020]/[R-021];
                                            -- artifacts are a function of bytes AND
                                            -- base [DOC-10 §3]
  json              TEXT NOT NULL,         -- [DOC-10 §3], deterministic
  PRIMARY KEY (payload_sha256, final_url_identity)
)

hosts (
  host_key          TEXT PRIMARY KEY,      -- (scheme, hostname, port) [glossary]; same key as urls.host_key
  robots_state      TEXT NOT NULL,        -- INITIAL|OK|ALLOW_ALL|DEFERRED
  crawl_delay_s     REAL NULL,           -- group Crawl-delay, seconds, exactly as received [R-102] (fractional values preserved)
  robots_rules      TEXT NULL,            -- parsed robots.txt rules JSON [DOC-08 §2.4]
  robots_fetched_at TEXT NULL,        -- wall-clock audit timestamp only
  robots_fetched_at_mono INT NULL,    -- robots TTL basis [CFG-008]; monotonic per [DEC-012] [DOC-08 §2.1]
  robots_deferred_until_mono INT NULL,    -- deferral expiry: robot retry at or after this monotonic time [CFG-044]; per [R-103] cleared on authoritative verdict [DOC-08 §2.3], [DOC-11 §1]; its value is computed from the failure streak [DOC-08 §2.3] (see `robots_defer_failures` below)
  robots_deferred_since_mono INT NULL,    -- first deferral of the current streak [R-103];
  -- reset to NULL on authoritative verdict [DOC-08 §2.3], [DOC-11 §1];
  -- persists across restarts as the streak anchor; set to `now` when
  -- `robots_deferred_until_mono` is first set, backoff starts at [CFG-044]
  -- and doubles (×2, capped at [CFG-040]) per consecutive failure, streak
  -- persisted as `hosts.robots_defer_failures` [DOC-11 §1]
  robots_defer_failures INT NOT NULL DEFAULT 0, -- consecutive robots-acquisition failures; deferral-backoff exponent [DOC-08 §2.3]; cleared on an authoritative verdict
  next_allowed_fetch_at_mono INT NOT NULL DEFAULT 0,
  inflight          INT  NOT NULL DEFAULT 0,
  consecutive_failures INT NOT NULL DEFAULT 0,   -- consecutive retryable page-fetch failures attributed to this Host per [R-112], [R-231]: incremented on either retry landing (ST-150 within budget, ST-180 at budget exhaustion [AC-138]) for RETRYABLE outcomes with error_class ∈ {ERR-001 transient resolution failure (NXDOMAIN excluded [R-403]), ERR-002, ERR-003, ERR-005, ERR-006, ERR-012, ERR-013}; ERR-010 deferral, ERR-018 hop-politeness abort, every PERMANENT outcome and robots.txt exchanges leave it unchanged; reset to 0 by any SUCCESS/UNCHANGED page fetch [R-231]. Like `pages_crawled`, it attributes to the Host of the exchange that produced the outcome — the final hop's Host for a cross-host redirect chain, or the requesting Host when no response arrived (a timeout) — the source Host's counters are unaffected [T-2], [AC-116]; dynamic-backoff exponent [DOC-08 §4], priority input [DOC-12 §2]
  pages_crawled     INT  NOT NULL DEFAULT 0,   -- lifetime successful page fetches (SUCCESS|UNCHANGED) attributed to this Host per [R-112]: the final hop's Host for a cross-host redirect chain — the source Host's counters are unaffected by that chain's source page row [T-2]; priority input [DOC-12 §2]. Per [AC-116], this column MUST NOT be read as "lifetime successful page fetches on this host" attributing page rows to the row's own Host identity; counter effects attribute solely to the Host of the exchange that produced the outcome: the final hop's Host for a redirect chain, or the requesting Host when no response arrived (a timeout).
  suspicious        BOOL NOT NULL DEFAULT FALSE   -- set by R-402 [DOC-16 §2]
)

fetch_events (                       -- time-bounded per §6
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  url_identity      TEXT NOT NULL,
  run_id            INT  NOT NULL,
  ts                TEXT NOT NULL,
  attempt           INT  NOT NULL,
  outcome           TEXT NOT NULL,
  error_class       TEXT NULL,
  http_status       INT NULL,
  final_url_identity TEXT NULL,
  payload_sha256    TEXT NULL,
  redirect_chain    TEXT NULL,        -- JSON array of hop identities (resolved absolute strings for unacceptable targets [R-133])
  timings_ms        TEXT NULL         -- JSON
)

runs (
  run_id    INTEGER PRIMARY KEY AUTOINCREMENT,
  started_at TEXT NOT NULL, finished_at TEXT NULL,
  config_hash TEXT NOT NULL, config_json TEXT NOT NULL
)
-- Run lifecycle [DOC-03 Deployment model]: one Run per process start, created after
-- config validation succeeds [DEC-011]; finished_at is set at graceful
-- shutdown; a Run whose process died is finalized by the next startup
-- (finished_at := the finalizing process's startup wall-clock time
-- [DOC-03 Deployment model] — an honest approximation; no heartbeat
-- mechanism is specified). A Crawl Session [DOC-00] spans all
-- Runs of one crawl lineage.
```

## 2. Content Store layout

```
blobs/ab/abcdef1234...   (SHA-256 hex; sharded on first two hex chars)
tmp/                     staging dir; atomic rename into place [R-500]
```

- R-500: Blob writes: write `tmp/<random>` → fsync → rename to final path. A blob file, once visible under its hash name, is immutable and complete.
- R-501: Before inserting a `pages` row referencing a hash, the blob MUST already exist on disk [INV-2].
- R-502: Orphan blobs (no referencing pages row) are garbage after retention sweep [§6]; deletion allowed only then — and only while no fetch attempt is in flight (no URL Record in {ST-110, ST-120}): an in-flight attempt may be about to commit a pages row referencing an apparently-orphaned blob — a freshly staged write sitting between [R-500] and [T-2] ([T-3]'s crash window), or a 304 completion [R-144] re-affirming a hash whose last referencing row the same sweep just deleted. Deleting either way manufactures the dangling reference [INV-2] forbids. The condition is re-evaluated every sweep ([CFG-046]), so collection merely waits out the in-flight attempts (bounded by their timeouts); crash-orphaned blobs remain collectible at the first post-restart sweep, when nothing is in flight.

## 3. Transactions & consistency

- T-1: Dispatch transaction = {urls.state→ST-110, urls.attempts+1 [FR-012], hosts.inflight+1, hosts.next_allowed_fetch_at_mono advance} — single commit.
- T-2: Completion transaction = {urls.state update — together with the
  completion-time URL fields it owns: `last_fetch_mono` := attempt
  completion time, the recrawl `due_at_mono` and `consecutive_unchanged`
  [DOC-12 §4] (a successful completion leaves `due_at_mono` NULL when it
  carries `Cache-Control: no-store` [R-221] or when [CFG-025]=0 — one-shot,
  no recrawl scheduled; an UNCHANGED outcome increments
  `consecutive_unchanged` by 1 and a full (non-304) 2xx SUCCESS outcome
  resets it to 0 [DOC-12 §4]), `last_error_class` on both branches — PERMANENT outcomes set
  it, successful outcomes (SUCCESS|UNCHANGED) clear it (a stale class must
  not outlive recovery: a record can carry one set by a RETRYABLE
   redirect-chain upsert [R-062]) — **except** the [R-062] upsert onto a
   pre-existing {ST-110, ST-120} final-target record, whose
   `last_error_class` (and state and `attempts`) MUST be left untouched
   ([R-062]); only its `last_seen_at` and any `pages` row are recorded,
   ordinary RETRYABLE outcomes leave it
   unchanged, while a RETRYABLE outcome that exhausts the budget enters
   ST-180 and sets it ([DOC-13 §3]'s DEAD branch — the class of the outcome
   that entered ST-180 is durable [DOC-13 §4]) — and
   `next_attempt_mono` set to the [DOC-13 §3] backoff (`now + delay`,
   the [ERR-018] floor applied per [DOC-13 §3]) on an ST-150 landing
   and `next_attempt_mono=NULL` on every other landing (ST-130 on
   SUCCESS|UNCHANGED, ST-180 on PERMANENT, once-gate and
   budget-exhausted outcomes — a stale backoff timer must not survive
   outside ST-150 [§1], [AC-085]; the [R-062] upsert onto a
   pre-existing {ST-110, ST-120} record makes no landing and leaves
   it untouched, as with `last_error_class` above) — and, on failures,
   `once_retried_classes` [R-232] — pages insert(s),
  fetch_event insert, hosts.inflight−1 for the single Host unit the attempt
  still holds, hosts counters} — single commit. Under [R-051]/[R-131] unit accounting an attempt holds at most one Host unit at any time; at completion it is the unit of the Host of the attempt's most recent request — the source Host when the chain never left it, otherwise the final hop's Host (intermediate Hosts' units were released when their responses arrived). A chain aborted before sending its next hop request — hop-gate refusal ([ERR-004]/[ERR-015]/[ERR-017]/[ERR-019]), loop or redirect-cap exhaustion ([ERR-011]), target-Host robots deferral ([ERR-010]), or an over-threshold politeness wait ([ERR-018]) — holds NO Host unit at completion: the responding Host's unit was already released when its response arrived, and the hop gate checks run after that release and before any wait [R-131]; T-2 decrements none (decrementing "the Host whose response carried the unfollowable redirect" would double-release a unit already released). Host counters (`pages_crawled`, `consecutive_failures`) attribute to the Host of the exchange that produced the outcome [R-112] — the final hop's Host for a chain, the requesting Host when no response arrived (timeouts), and for a pre-send hop abort the **responding** Host (the Host whose redirect response carried the refused hop): attribution is independent of unit-holding, so a pre-send abort attributes to the responding Host even though no unit is decremented at completion. The `pages` insert(s) apply to SUCCESS/UNCHANGED outcomes only; failure completions commit the same set minus the `pages` insert(s). A redirect-chain success commits two `pages` rows in this one transaction — the source's (`final_url_identity` = target identity) and the final target's [R-062]. The insert writes `charset` from the fetch-time charset detection [R-142] (HTTP `charset` parameter → XML declaration (`application/xhtml+xml` only) → BOM → meta → default, as applicable to the stored type) when the inserted row is a stored payload, and leaves it NULL for payloads of types that are not charset-decoded [R-142]; it may leave the extraction-owned columns (`title`, `noindex`, `parse_ok`, `parse_reason`) at their defaults; [T-4] fills them. On an ST-150 landing `due_at_mono` is retained unchanged (whatever the record held at dispatch) until the ST-150→ST-100 promotion overwrites it with `next_attempt_mono` [DOC-12 §1]; on an ST-180 landing `due_at_mono` := NULL (both timers cleared — no stale scheduler key survives on a DEAD record) [AC-139].
- T-3: Blob write happens BEFORE T-2 commits [R-501]; a crash between them leaves an orphan blob, cleaned by §6.
- Hop transfers: the mid-chain per-Host `inflight` release/acquire and the politeness-window advance ([R-131] steps 1 and 4) are **not** part of [T-1]/[T-2]; each is an immediate single-Host-row update, atomic with the window advance it accompanies. Crash-safety of a mid-chain transfer rests on the same [R-060] rebuild as everything else (inflight rebuilt exact-zero at restart; a crashed record's Host unit sat on its most recent request and is not recoverable — 0 is the only sound rebuild).
- T-4: Extraction-completion transaction (ST-130→ST-140) = {for a parseable HTML/XHTML page, `page_artifacts` upsert for the page's `(payload_sha256, final_url_identity)` [DOC-10 §3], `pages.title` := the final artifact title **as stored** (post-truncation, like `word_count` — the title column holds the stored artifact's title, not the parsed original; truncation-independent fields are exactly those [DOC-10 §3] names, `noindex` among them), `pages.noindex` := (`noindex` was present in the parsed meta directives, independent of any artifact-JSON truncation), `pages.parse_ok`/`pages.parse_reason` := the parse result; for other content types, no page_artifacts write and no parse fields are written (extraction is a no-op for a stored non-HTML payload [FR-041]); in **both** branches `urls.state` → ST-140 **only if the record is still ST-130** — so a stored non-HTML record completes ST-130→ST-140 without artifacts (the ST-140 gloss "artifacts stored" applies to parseable pages; for other types ST-140 simply means the fetch cycle is complete with no artifacts to store) (a concurrent [R-062] failure upsert may have moved it to ST-150/ST-180 while extraction was pending — extraction artifacts are keyed by the `pages` row, so they commit regardless, but the unconditional `→ ST-140` write MUST NOT resurrect a table-forbidden transition [DOC-07 §2])} — single commit. A parse failure commits `parse_ok=false` with the ERR-009 detail and writes no artifacts [DOC-10 §4]. T-4 is idempotent: re-running extraction on resume overwrites the same rows deterministically [R-061], [R-157]; discovered URL ingestions are separate transactions [C1].
- T-5: Send-time robots abort transaction [R-054] = {urls.state → ST-190 with `exclude_reason` := `ROBOTS_DISALLOW` (DISALLOW branch), or urls.state → ST-100 with `due_at_mono` := now (UNKNOWN compensation); `urls.attempts−1` (undoing [T-1]'s increment [R-053]); `hosts.inflight−1` for the source Host} — single commit; no `fetch_event` and no `pages` row. The dispatch's in-memory global unit is released atomically with the commit [R-212]. The source Host is the Host of the URL's identity (a send-time abort happens before any hop). The [T-1] politeness advance is retained [R-054].

## 4. Interfaces for the Downstream Consumer

Read-only access via SQL over Metadata Store + direct file reads over Content Store. No writes permitted. Documented views:
- `v_latest_pages`: latest successful fetch per URL identity.
- `v_frontier`: due dispatch candidates — urls where state=ST-100 AND `due_at_mono` IS NOT NULL AND `due_at_mono ≤ now` (the [DOC-12 §1] candidacy set the scheduler selects from [FR-010]; every current ST-100 entry path installs `due_at_mono ≤ now`, so this coincides with a bare ST-100 count today and cannot silently diverge if a future staging state appears).

## 5. Scale assumptions

Design point: 10M URL records, 5M blobs, single host. All queries above must use indexes on (state), (due_at_mono), (url_identity), (host_key), (registrable_domain), plus composites (state, priority DESC, url_identity ASC) for dispatch selection [FR-010], [NFR-002] and (registrable_domain, state) for the cap gates [FR-005], [FR-011(e)]. The retention sweeps [§6] additionally require indexes on (fetch_events.ts), (pages.fetch_ts), (pages.payload_sha256), (pages.final_url_identity, payload_sha256) for the blob/artifact reference checks, and on (state, updated_at) plus (state, last_seen_at) for the DEAD/EXCLUDED url-record scan (retention basis: `last_seen_at` when set, else `updated_at` [§6]).

## 6. Retention

- The retention job — an in-process maintenance task of the single crawler
  process [DEC-002] — runs every [CFG-046] seconds:
  - fetch_events rows whose `ts` < now − [CFG-033]×86400s deleted (aggregate
    metrics preserved separately); [CFG-033]=0 disables this deletion — keep
    forever [DOC-14];
  - pages rows whose `fetch_ts` < now − [CFG-027]×86400s deleted oldest-first;
    [CFG-027]=0 disables page expiry — keep forever ([DOC-14], [NFR-004]);
  - a page_artifacts row MUST be deleted in the sweep once NO remaining
    `pages` row references its `(payload_sha256, final_url_identity)` pair,
    and a blob file MUST likewise be collected in the sweep once NO
    remaining `pages` row references its payload_sha256 (payloads are
    shared across URL identities via dedup [AC-042] — age alone never
    justifies deletion) and no fetch attempt is in flight ([R-502]: an
    in-flight attempt may still commit a pages row referencing the blob).
    Collection is mandatory, not permissive: a conforming implementation
    may not leave unreferenced artifacts/blobs uncollected past the sweep,
    or the [NFR-004] disk bound is unenforceable. (The no-in-flight
    condition may defer collection to a later sweep; it never cancels it.)
  - `hosts` rows are retained for the Crawl Session lineage by design: no
    sweep deletes them (their count is bounded by distinct Hosts ever seen
    in the Session, and deleting one would forfeit its robots cache,
    deferral streak and `consecutive_failures` history — [NFR-011]). A
    store reset is the only thing that clears them — by definition, not by
    retention.
  - DEAD/EXCLUDED url records whose retention basis (`last_seen_at` when
    set, else `updated_at`) is < now − [CFG-043]×86400s deleted; [CFG-043]=0
    disables this deletion — keep forever [DOC-14]. Records with
    `is_seed=true` are exempt: the Crawl Scope set is derived from all URL
    Records carrying that flag [FR-006], so deleting one would silently
    shrink the scope (runtime-injected seeds are not re-ingested at
    startup). A deleted record
    MAY be re-created by later discovery; that bounded re-evaluation
    (≤ [CFG-020] attempts per [CFG-043]-day cycle) is not automated
    re-activation [DOC-13 §4].
- Deletion order within each sweep: pages rows → page_artifacts rows and blobs
  left with no remaining `pages`-row reference after those deletions —
  including crash-orphaned blobs from [T-3] [AC-031] — → url records. Each step commits before
  the next begins, so the Consumer never sees dangling references. (Deleting
  artifacts or blobs before the pages rows that reference them would contradict
  the unreferenced-only rule above.)
