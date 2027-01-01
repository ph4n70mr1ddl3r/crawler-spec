---
id: DOC-12
title: Scheduling, Priority, and Recrawl
version: 1.58.0
---

# Scheduling and Recrawl

## 1. Model

Time in the scheduler is a single monotonic counter [DEC-012]. The Frontier is
a persistent index on `due_at_mono`; only ST-100 records with non-NULL
`due_at_mono ≤ now` are dispatch candidates (a NULL `due_at_mono` — one-shot
ST-140 records, ST-190 entries — never compares due), and ST-150 records
become candidates only via the promotion below. Among due candidates, selection
order is `(priority DESC, url_identity ASC)` [FR-010], [§3] — `due_at_mono`
governs when a record becomes due, never the ordering of already-due work.
A newly created ST-100 record is immediately due: `due_at_mono` is set to its
enqueue time (later transitions overwrite it: backoff [DOC-07 §2], recrawl [§4]).

Before candidacy, the scheduling loop performs the due-time promotions
(R-050 makes only ST-100 records dispatch candidates, so the promotions are
part of the loop, not fetch dispatches):

- ST-150 → ST-100 when `now ≥ next_attempt_mono` and `attempts <
  [CFG-020]` (which holds within a Run — [DOC-13 §3] evaluates the budget
  at failure time — but need not after [CFG-020] was lowered between Runs:
  a record then holding `attempts ≥ [CFG-020]` lands ST-180 via the
  defensive ST-150→ST-180 edge [DOC-07 §2] at promotion time, retaining
  `last_error_class` and clearing `next_attempt_mono`), setting
  `due_at_mono := next_attempt_mono` and clearing
  `next_attempt_mono` [DOC-07 §2] (field hygiene — a backoff timer must not
  survive outside ST-150 [DOC-13 §4], [R-062]; with the [R-103] sweep
  clearing likewise, `next_attempt_mono` is non-NULL only in ST-150);
- ST-140 → ST-100 when `now ≥ due_at_mono` (the recrawl due time computed
  at fetch completion [§4]) [FR-050] — suppressed for one-shot records
  ([CFG-025]=0, [R-221] no-store): no recrawl due time is installed, so
  the promotion has no trigger; a rediscovery refresh ([CFG-021]=true
  [FR-051]) still promotes such a record, independently of recrawl
  eligibility [R-221], [AC-072].

Both promotions are wake sources for the loop [R-211]; a promoted record is
dispatchable in the same iteration. The retry promotion (ST-150 → ST-100)
preserves the record's priority: priority is recomputed only on the
[R-052] transitions (recrawl due, rediscovery refresh), the operator
reset [DOC-13 §4], and when ingestion sets `is_seed=true` on a
pre-existing record [FR-006] — never mid-cycle.

## 2. Priority computation (0–1000, default 500)

```
priority = clamp(500
           − 40 × depth                                  // deeper = lower
           + 100 if URL is a seed
           + boost from [CFG-031] manual per-prefix boosts  // optional, 0–300
           − 100 × min(consecutive_failures(host),3)     // deprioritize flaky hosts
           + 50 if host.pages_crawled > 0                // host has prior success [DOC-11 §1]
         , 0, 1000)
```

Manual boosts [CFG-031]: a prefix matches when it is a case-sensitive string
prefix of the URL identity; if several prefixes match, the largest single
boost applies (matches are never summed); the boost term remains within 0–300.

- R-200: Priority never affects politeness or caps; it only reorders due work.
- R-201: The formula is evaluated at initial ST-100 creation ([FR-003] —
  a fresh seed is therefore 500+100=600 before clamp, not the schema
  `DEFAULT 500` in [DOC-11 §1], which is only a defensive fallback for rows
  created without a computed value) and recomputed on each ST-140→ST-100
  transition (recrawl due and rediscovery refresh [R-052]), on the operator
  DEAD reset [DOC-13 §4], and when ingestion sets `is_seed=true` on a
  pre-existing record [FR-006] — the same recomputation points [DOC-12 §1]
  assigns; it is never recomputed mid-cycle.

## 3. Dispatch loop (normative pseudocode)

```
loop:
  perform due-time promotions [DOC-12 §1]       // ST-150→ST-100 (or defensive
                                                 // ST-150→ST-180 when attempts ≥ [CFG-020]
                                                 // after a between-Run budget lowering),
                                                 // ST-140→ST-100 on recrawl due;
                                                 // promoted records are dispatchable
                                                 // in this same iteration
  perform robots-unknown timeout sweep [R-103]   // move gated ST-100/ST-150 records
                                                 // on a Host continuously deferred for
                                                 // ≥ [CFG-040] to ST-190/`ROBOTS_UNKNOWN_TIMEOUT`
                                                 // (clearing both timers [DOC-07 §2])
  wait until ∃ candidate c ∈ frontier where due(c) and gates [FR-011] a–d pass
      // (a) per-Host inflight < [CFG-009] and (c) now ≥ host.next_allowed_fetch_at_mono
      // are per-Host gates; (b) global inflight < [CFG-010] is the global-unit
      // cap [R-212]; (d) is the robots gate; during the scan, candidates whose
      // robots verdict is DISALLOW are immediately moved
      // to ST-190/`ROBOTS_DISALLOW` [FR-031] and excluded from this wait,
      // so only candidates with ALLOW robots verdict are considered — plus
      // a candidate whose normalized path is exactly `/robots.txt` (query
      // disregarded), which gate (d) does not apply to [FR-011(d)],
      // [DOC-08] §3(a) — an initial fetch only; a recrawl of that URL is
      // gated under [DOC-08] §3(c);
      // (e) is not a wait condition — see below
  pick c = highest-priority gate-passing (a–d) candidate (ties: lexicographically smallest identity)
  if gate [FR-011] (e) fails for c:              // registrable-domain cap [FR-005]
      move c → ST-190/CAP_REACHED               // exclusion, not deferral;
                                            // clears due_at_mono and next_attempt_mono
                                            // ([DOC-07 §2] exception (1))
      continue                                  // re-select without waiting;
                                                 // terminates — ST-190 leaves candidacy
                                                 // (scheduling-terminal; the [R-062] upsert
                                                 // overwrite excepted [DOC-07 §2]), so each
                                                 // exclusion shrinks the candidate set
  if global-unit pool is full at commit time:    // [R-212]
      continue                                  // commit nothing; c stays ST-100,
                                                 // re-selected on the next wake [R-211]
  execute dispatch transaction [T-1]
  hand to fetcher worker pool
```

Robots verdicts evaluated while scanning for a gate-passing candidate are
acted on immediately (a due record whose normalized path is exactly
`/robots.txt` is gate-passing at selection regardless of verdict
[FR-011(d)] — an **initial** fetch only; a recrawl of that URL is gated
under [DOC-08] §3(c) like any other URL): a due record whose verdict is
DISALLOW moves ST-100→ST-190/`ROBOTS_DISALLOW` [FR-031] — exclusion, not deferral (same
termination argument as gate (e): ST-190 leaves candidacy (scheduling-terminal;
the [R-062] upsert overwrite excepted [DOC-07 §2]), so each exclusion shrinks
the candidate set); an UNKNOWN verdict merely removes the record
from candidacy until the verdict changes ([FR-030], [R-103], [R-105]; [R-054]
governs the distinct send-time re-check after [T-1]). The DISALLOW
exclusion must happen at verdict-evaluation time: the pseudocode above
picks only gate-passing candidates, so a never-selected DISALLOW record
would otherwise linger in ST-100 forever — never dispatched, never
excluded, and not covered by the [R-103] sweep (which handles only
UNKNOWN timeouts).

- R-210: Starvation freedom [NFR-015]: if a candidate is due and its gates pass,
  it MUST be dispatched within one loop iteration **provided the global-unit pool
  is not full**; subject to that proviso, gates are the ONLY reason a due candidate
  is deferred. (If the global pool is full at commit time, the record stays ST-100
  and is re-selected on the next wake [R-212], but the starvation guarantee applies
  between candidate evaluation and [T-1] commit when the pool has available units.)
- R-211: The loop MUST NOT busy-poll; it sleeps until the earliest of
  (next `due_at_mono` over ST-100, next `next_attempt_mono` over ST-150,
  next recrawl `due_at_mono` over ST-140 [FR-050], next politeness expiry,
  next robots-deferral expiry, next robots-unknown threshold expiry
  (`robots_deferred_since_mono + 1000 × [CFG-040]` — CFG-040 is
  seconds-valued, the timestamp is ms [R-103])), and is woken
  immediately by any event that creates a candidate, makes a record due, or
  changes a sleep-list key or a gate verdict — discovery/ingestion
  [C1], operator
  actions (seed injection [FR-006], DEAD reset [DOC-13 §4]), fetch
  completion ([T-2] persists the recrawl due time computed at fetch
  completion [§4], which may precede the current sleep target), extraction
  completion (ST-130→ST-140 can make a record due immediately — its due
  time may already have passed while extraction was pending), and robots
  acquisition/revalidation completion ([R-104], [R-105] — a verdict change
  can gate or un-gate candidates) — so an empty frontier
  never causes an unbounded sleep and no scheduler-relevant time is slept
  past.
- R-212: Dispatch serialization and the global-unit pool. The scheduling
  loop is the sole executor of [T-1], and dispatch transactions are strictly
  serialized (the single loop of §3), so gates (a)–(c) cannot be raced by
  another dispatch between selection and commit — [T-1] itself re-verifies
  (c) and per-Host capacity atomically [DOC-08 §4]. The global-unit counter
  is in-memory only (a crash clears it: every holder died with the process
  [R-060]) and is mutated only atomically: acquisitions are
  check-and-increments — [T-1]'s global unit and every robots-exchange
  acquisition [DOC-08 §2.2], which can be initiated from fetch workers
  evaluating hop gates [R-131] — and releases are decrements. A dispatch
  that finds the global pool full at commit time commits nothing: the
  record stays ST-100 and is re-selected on the next wake [R-211]
  (unit-releasing events — fetch completion [T-2], robots-exchange
  completion — are wake sources), so [FR-011(b)] can never be overshot.
  Gate (e) cannot be overshot either. Ingestion is serialized in C1 [FR-005],
   and the [R-103] sweep is performed by the loop itself — but the load-bearing
   fact is that a concurrent [T-2] completion never raises
   successes(D) + inflight(D): a successful completion converts the record's
   own inflight unit into a success (net 0), a failure completion lowers the
   sum, and dispatches — the only other movers — are loop-serialized. The sum
   can therefore rise between a candidate's evaluation and its [T-1] commit
   only via [R-062] redirect-final-target upserts landing on the domain from
   chains already in flight — exactly the excess [FR-005] sanctions ("a domain
   can exceed the cap only by chains already in flight when it was reached").
   No in-transaction re-verification of (e) is required, and adding one would
   wrongly convert that sanctioned transient excess into ST-190 exclusions.

## 4. Freshness & recrawl

On a successful completion — outcome SUCCESS (2xx) or UNCHANGED (a `304`
with a usable stored payload [R-121]) — a page's next recrawl time: (the
[R-144] cache-miss refetch completes as SUCCESS with a fresh payload, or as
PERMANENT/ERR-014 on a double-304 — it has no UNCHANGED branch; the first
case installs the due time below, the second installs none)

If [CFG-025]=0 the URL is never scheduled for recrawl (one-shot fetch).
Likewise a `Cache-Control: no-store` success installs no recrawl due time
(`due_at_mono` = NULL) even when [CFG-025]>0 — it is one-shot for recrawl
purposes [R-221], [AC-072], [AC-135].
Otherwise:

```
base_interval_s = CFG-025               // seconds (recrawl_interval_s)
if outcome is UNCHANGED (304 with a usable stored payload [R-121]):
                  // increment first (committed by [T-2]); k is the post-increment value
                  urls.consecutive_unchanged = urls.consecutive_unchanged + 1
                  k = urls.consecutive_unchanged
                  multiplier = min(2^k, 4)   // the cap binds the multiplier, before jitter
else:             // full (non-304) 2xx SUCCESS (the only other successful outcome here)
                  urls.consecutive_unchanged = 0   // reset (committed by [T-2]); multiplier back to base_interval (k=0, multiplier=1)
                  k = 0
                  multiplier = 1                    // base_interval (k=0, multiplier=1)
interval_s      = base_interval_s × multiplier
                  × (1 + U(−1, +1) × CFG-026)   // jitter applied LAST, seeded by
                  // (url_identity, config_hash) — the draw defined below:
                  // same config ⇒ same offset
                  // (uniform draw U over [−1, +1], cf. DOC-13 §3's draw).
                  // Deterministic: config_hash (not run_id) is the seed so
                  // restarts/replays reproduce identical schedules [NFR-006], [AC-033]
interval_ms     = ceil(1000 × interval_s)  // *_mono timestamps are INT milliseconds
                                        // (DOC-08 §2.1); CFG-025 is seconds-valued
                                        // and MUST be converted here; ceil mirrors
                                        // DOC-08 §4's never-round-down rule so two
                                        // conformant builds cannot differ by 1 ms
                  // consecutive-304 count persists as urls.consecutive_unchanged
                  // [DOC-11 §1]; this count is the authoritative, restart-enduring
                  // tally that drives the 304-interval doubling [AC-139]
                  // Retry-After never affects recrawl intervals
due_at_mono     = fetch_complete_mono + interval_ms
```

**Deterministic jitter draw (normative).** Every `U(−1, +1)` draw in this
KB — recrawl jitter here, seeded by (`url_identity`, `config_hash`), and
per-URL retry jitter [DOC-13 §3], seeded by (`url_identity`, `attempt`) — is
computed identically: let `S` be the UTF-8 bytes of
`seed1 || 0x00 || seed2`, where `seed2` is the decimal form of the attempt
number for retry jitter or the 64-char lowercase hex `config_hash` for
recrawl jitter; let `v` be the unsigned big-endian integer of the first 8
bytes of `SHA-256(S)`; then `U = 2·(v / 2⁶⁴) − 1` ∈ [−1, +1) (the −1
endpoint is attainable at `v=0`, +1 is not; the band is closed at −1 and
open at +1 by construction). The hash function, input encoding (field
separator and order), integer width/endianness, and scaling are fixed here
so that two conformant implementations derive the identical offset — the
cross-implementation reproducibility [NFR-006] and [V-3] claim.

- R-220: Recrawl respects caps [FR-005] and robots at dispatch time [DOC-08 §3].
- R-221: `Cache-Control: no-store` responses are not refetched automatically
  (treated as one-shot). In v1 this affects recrawl eligibility only: the
  payload is fetched, stored [FR-043], and extracted normally. Mechanically:
  a T-2 completion that stores a no-store success sets `due_at_mono` = NULL
  (no recrawl due time is installed), suppressing the ST-140→ST-100 due-time
  promotion [DOC-12 §1] — the record stays ST-140 (terminal for its fetch
  cycle [DOC-07 §2]) until a rediscovery refresh [FR-051] (when [CFG-021]=true)
  re-admits it; the no-store header does not gate rediscovery, only the
  recrawl schedule. (The operator DEAD reset [DOC-13 §4] applies only to
  ST-180 records, not to an ST-140 one-shot.)
- R-222: Recrawl of a page whose URL Record was deleted by retention does not happen (records are the source of truth): a retention sweep [DOC-11 §6] that deletes a URL Record removes its `due_at_mono` with it, so no ST-140→ST-100 promotion can fire for a non-existent record — recrawl resumes only if a later rediscovery re-creates the record.

## 5. Backoff interplay

Host backoff [DOC-08 §4] applies to all scheduling for that host, including
recrawls and robots re-fetching. Backoff state is per-host, persisted, and
survives restart [NFR-011].

## 6. Determinism requirement

Given identical config, identical initial Metadata Store state, and a
recorded network fixture, the sequence of `(url_identity, attempt, outcome)`
triples MUST be reproducible [NFR-006], because: monotonic scheduling,
deterministic jitter, deterministic tie-breaks.
