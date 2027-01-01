---
id: DOC-07
title: URL Lifecycle State Machine
version: 1.59.0
---

# URL Lifecycle State Machine

## 1. States

| ID | Name | Meaning |
|----|------|---------|
| ST-100 | QUEUED | Passed filters; awaiting scheduling. |
| ST-110 | SCHEDULED | Dispatched; holding its global unit (except during a robots-acquisition await [R-105]) and at most one Host unit [R-051]. |
| ST-120 | FETCHING | HTTP request in flight. |
| ST-130 | FETCHED | Payload stored; extraction pending. |
| ST-140 | DONE | Parsed and extracted (artifacts stored for parseable pages; a stored non-HTML payload completes with no artifacts [T-4]). Fetch cycle complete; may re-enter ST-100 via recrawl [FR-050] or rediscovery refresh [FR-051], or be overwritten by [R-062] upsert. |
| ST-150 | RETRY_WAIT | Retryable failure within budget (`attempts < [CFG-020]` [DOC-13 §3]); backoff timer running (`next_attempt_mono` non-NULL only here [DOC-12 §1]). A RETRYABLE outcome at or beyond budget lands ST-180 directly — never ST-150 with a timer [AC-085]. |
| ST-180 | DEAD | Retries exhausted or permanent error. |
| ST-190 | EXCLUDED | Not eligible for crawling; reason code required. Not a statement about fetch history: creation-time exclusions have never been fetched, but gate-time exclusions fire after dispatch selection and [R-103] sweeps already-fetched ST-150 records (with a counted attempt [R-053]) here, and a terminal ST-190 record may later be overwritten by the redirect final-target upsert [R-062]. |

Reason codes for ST-190: `OUT_OF_SCOPE`, `ROBOTS_DISALLOW`, `ROBOTS_UNKNOWN_TIMEOUT`,
`TRAP_PARAM`, `TRAP_PATH_BUDGET`, `DEPTH_LIMIT`, `CAP_REACHED`, `BLOCKLIST`.

The former "Never crawled" gloss was inaccurate: it held only for records
created directly in ST-190 by the scope/trap/cap filters ([DOC-06 §5], [FR-005]).
The gate-time exclusions fire on an ST-100 candidate ([FR-031] at dispatch
selection, [R-054] at send time with the [T-1] attempt increment rolled back
because no request was sent), so they send no request in the current cycle;
but [R-103] sweeps ST-150 records — ordinarily each already fetched at least
once, with `attempts ≥ 1` [R-053], **except** a record landed in ST-150 by a
redirect final-target upsert [R-062] (which never modifies the target's
`attempts`, so a newly created or never-dispatched target may sit in ST-150
with `attempts=0`) — into ST-190/`ROBOTS_UNKNOWN_TIMEOUT`; the sweep covers
upsert-landed ST-150 records identically. Such a swept
record keeps its fetch_events and may even carry a stored page from an earlier
completed cycle (ST-140 → ST-100 recrawl [FR-050] → retryable failure → ST-150
→ sweep). ST-190 is also not a permanent landing: [R-062] overwrites a
pre-existing ST-190 record with a fetch-outcome state (ST-130/ST-150/ST-180),
clearing its `exclude_reason`. The §2 transition table is authoritative for
the full set of entry and exit edges [R-000].

State-dependent rules reference specific states by ID; their authoritative definitions are collected in [§3].

## 2. Transitions

```
(creation)          ─► ST-100   filters passed [FR-003]
(creation)          ─► ST-190   scope/trap/blocklist filter failed [FR-004]
                                (OUT_OF_SCOPE only when [CFG-038]=true; with
                                [CFG-038]=false an out-of-scope candidate is
                                dropped with no record [FR-004], [R-040]),
                                [DOC-06 §5], or enqueue-time cap reached [FR-005]
(creation)          ─► ST-130/ST-150/ST-180
                                redirect final-target upsert [R-062]: the target
                                record is created at chain completion directly
                                in the fetch-outcome state (no ST-100 phase —
                                every per-hop gate was verified in flight [R-131])
ST-100 ─► ST-110                scheduler dispatch [FR-012], atomic
ST-100 ─► ST-190                robots DISALLOW at gate time [FR-031],
                                dispatch-time domain cap [FR-011(e)]
                                (`CAP_REACHED`), or robots-unknown
                                threshold [R-103] (`ROBOTS_UNKNOWN_TIMEOUT`)
ST-110 ─► ST-120                robots ALLOW confirmed, request sent
ST-110 ─► ST-190                robots DISALLOW at send-time re-check [R-054], [T-5]
ST-110 ─► ST-100                send-time robots UNKNOWN (deferral) compensation [R-054], [T-5]
ST-120 ─► ST-130                success — 2xx with payload stored [FR-043],
                                or a 304 with a usable stored payload classified
                                UNCHANGED, reusing that payload hash [R-121],
                                [DOC-09 §4]; a 304 with no usable stored payload
                                is an [R-144] cache miss refetched once in the
                                same attempt, and a second 304 is PERMANENT/
                                ERR-014 → ST-180 via the permanent-failure edge
                                below [AC-059], [AC-101], [AC-104]
ST-110 ─► ST-150                crash recovery reclassification [R-060],
                                [DOC-13 §5] (applies from ST-120
                                identically; request-sent status unknown,
                                conservatively retryable)
ST-110 ─► ST-180                crash recovery reclassification with the
                                retry budget exhausted [R-060], [DOC-13 §5]
                                (likewise applies from ST-120 identically;
                                subsumed there by the edge below)
ST-120 ─► ST-150                retryable failure [DOC-13 §3]
ST-120 ─► ST-180                permanent failure or retry budget exhausted
ST-150 ─► ST-100                backoff elapsed, attempts < [CFG-020]
                                   (due_at_mono := next_attempt_mono,
                                   next_attempt_mono := NULL); the `once_retried_classes`
                                   field is preserved across this transition since `attempts` is
                                   preserved [R-053]; the "yes (once)" gate of [R-232] and
                                   [DOC-13 §3] therefore applies to a subsequent same-class
                                   RETRYABLE outcome on the next attempt after the backoff
                                   elapses, consistent with [R-060]: the field is not cleared,
                                   reordered, or modified by this transition, and any
                                   subsequently encountered same-class RETRYABLE outcome is
                                   subject to the once-retried-classes gate before the budget
                                   check, potentially resulting in PERMANENT/ST-180.
ST-150 ─► ST-180                attempts ≥ [CFG-020]
                              (unreachable within a single Run's config —
                              the retry budget [CFG-020] is evaluated at
                              failure time [DOC-13 §3], and the invariant
                              [DOC-12 §1] ensures every ST-150 record holds
                              attempts < [CFG-020] within a Run; a record
                              can only reach this edge with attempts ≥
                              [CFG-020] if [CFG-020] was *lowered* between
                              Runs — where this edge is the live path the
                              promotion takes [DOC-12 §1], [CFG-020] row).
                              `last_error_class` retains the class of the
                              outcome that landed the record in ST-150
                              (never fabricated here); `next_attempt_mono`
                              cleared (field hygiene — a backoff timer
                              must not survive outside ST-150 [DOC-12 §1])
ST-150 ─► ST-190                host robots-unknown timeout [R-103]
                                (`ROBOTS_UNKNOWN_TIMEOUT` after ≥ [CFG-040]
                                continuous deferral of the Host), with
                                `next_attempt_mono` cleared — a backoff timer
                                must not survive outside ST-150 [DOC-12 §1],
                                [AC-085]; [AC-027] sweeps gated ST-100/ST-150
                                records to ST-190, and the [DOC-11 §1] schema
                                comment lists this sweep among the exits that
                                clear the timer
ST-130 ─► ST-140                extraction complete
ST-140 ─► ST-100                recrawl due [FR-050], or rediscovery refresh
                                 [FR-051] (attempts reset to 0); the
                                 recrawl-due path is suppressed for
                                 one-shot records ([R-221] no-store,
                                 [CFG-025]=0) — the edge still fires for a
                                 rediscovery refresh ([CFG-021]=true),
                                 independently of recrawl eligibility
                                 [R-221], [R-222], [AC-072]
ST-180 ─► ST-100                operator reset via runtime API [DOC-13 §4]
                                 (audited; attempts := 0, due_at_mono := now,
                                 `once_retried_classes` cleared per
                                 [R-232], last error class and any stale
                                 next_attempt_mono cleared, priority
                                 recomputed per [DOC-12 §2])
{ST-100, ST-130, ST-140, ST-150,
  ST-180, ST-190} ─► ST-130/ST-150/ST-180
                                 redirect final-target upsert onto a
                                 pre-existing record [R-062]: the fetch-outcome
                                 state replaces the record's current state (the
                                 same rule that creates new records directly in
                                 the outcome states above). Never from
                                 {ST-110, ST-120} — an independent fetch in
                                 flight is untouched by the upsert. Same-state
                                 landings — a fetch outcome equal to the record's
                                 current state (ST-130→ST-130, ST-150→ST-150,
                                 ST-180→ST-180) — are not transitions: no metric
                                 is emitted, and the URL-record completion fields
                                 of [T-2] still apply (the transaction's host-side
                                 effects belong to the source attempt only). No
                                 upsert lands in ST-190: the fetch-outcome states
                                 are exactly ST-130, ST-150, and ST-180, so an
                                 existing ST-190 record is always overwritten
                                 (ST-190→ST-130/ST-150/ST-180) and its
                                 `exclude_reason` cleared [R-062]. The upsert's
                                 field effects are: `last_seen_at` updated;
                                 on landings outside ST-150,
                                 `next_attempt_mono` cleared; `last_error_class`
                                 set to the outcome's class on **failure**
                                 upserts — including a RETRYABLE upsert
                                 landing in ST-150, an explicit exception to
                                 [T-2]'s "ordinary RETRYABLE outcomes leave
                                 it unchanged" ([DOC-11 §1]) — and cleared on
                                 success upserts [§4], [T-2], [AC-061(d)];
                                 `once_retried_classes` evaluated per [R-232].
                                 (The {ST-110, ST-120} in-flight exemption —
                                 state, `attempts` and `last_error_class`
                                 untouched, only `last_seen_at` and any
                                 `pages` row recorded — is stated in [R-062]
                                 and §4 and applies to that case only.)
```

No other transitions exist. Any observed other transition is a defect.

**Field disposition on edges that do not name changes (retained-by-default rule):** every transition below changes exactly the fields it names and retains all others — with three standing exceptions that complete the hygiene story: (1) entering ST-190 (any edge) sets `exclude_reason` and clears `next_attempt_mono` (already stated per edge), and additionally clears `due_at_mono` := NULL, so an EXCLUDED record never carries a stale scheduler key; its `last_error_class` is retained (it describes the last classified outcome, if any — NULL for a creation-time exclusion that was never fetched). (2) A crash-exhausted ST-180 landing [R-060] clears `due_at_mono` := NULL and leaves `last_error_class` NULL (no class is fabricated); ordinary ST-180 landings retain `last_error_class` as set by the outcome and clear both timers. (3) `once_retried_classes` is cleared exactly where [R-232] says (ST-140→ST-100 via recrawl or refresh, operator reset) and retained everywhere else — notably across ST-150→ST-100 and on entering ST-190.

Note on the robots paths: the robots gate [FR-011(d)] is normally evaluated
during dispatch selection, while the record is ST-100 (ST-100→ST-190). The
ST-110 paths cover verdicts that change after the dispatch transaction [T-1]
but before the request is sent (e.g. a robots cache refresh between commit
and send): DISALLOW ⇒ ST-110→ST-190; UNKNOWN (Host deferred) ⇒ compensated
back to ST-100 [R-054]. In every one of these ST-110 cases the held units
are released exactly once [R-051]; the gate-time ST-100→ST-190 exclusion
holds no units and releases none [R-051].

## 3. State-dependent rules

- R-050: Only ST-100 records are dispatch candidates (visible to dispatch selection [DOC-12 §1]); the Scheduler's due-time promotions also read ST-140 and ST-150 records to promote them to ST-100 [DOC-12 §1], [R-211].
- R-051: ST-110/ST-120 records own one global unit each, held from [T-1]
  until the first transition out of {ST-110, ST-120} — **with one
  exception**: a fetch task awaiting a robots acquisition verdict
  ([R-105] follower) releases its global unit — and any Host unit it still
  holds — for the duration of the wait and re-acquires them atomically
  before the next hop send (an unstarted acquisition must never wait on a
  unit its awaiter holds [DOC-08 §2.2]; for a redirect-hop task the Host
  unit was already released at [R-131] step 1, so only the global unit is
  actually held at that wait);
  the "released exactly once" rule below is suspended for that wait and
  the units are then held again until the first transition out — plus at most one
  per-Host unit: the Host of their most recent request (initially the
  identity's Host via [T-1]). Host units transfer at redirect hops per
  [R-131]: the previous Host's unit is released when its response is
  received, and the next Host's unit is acquired immediately before the next
  request is sent — so a task never holds two Host units and holds none
  while waiting (politeness or capacity waits therefore cannot deadlock
  [G-4]). All units the record still holds are released exactly once, on
  the first transition out of {ST-110, ST-120} (to ST-100, ST-130, ST-150,
  ST-180, or ST-190 — including the send-time robots re-check path [R-054];
  the gate-time robots exclusion [FR-031] fires on an ST-100 candidate and is
  covered by the no-unit clause below — and same-state upsert landings on
  pre-existing records [R-062] carry no units and release nothing).
  Exclusions that fire on an ST-100 candidate before [T-1] — the
  dispatch-time cap gate [FR-011(e)], selection-time robots exclusions
  ([FR-031] at gate time, [R-103]) — release nothing: the record holds no
  units before [T-1] (decrementing there would corrupt the counters
  [R-212], [INV-3]).
- R-052: Rediscovery of a terminal-success URL (ST-140) sets `last_seen_at`;
  if [CFG-021]=true it also moves the record back to ST-100 (due_at_mono := now,
  attempts := 0, priority recomputed per [R-201], [DOC-12 §2]). Rediscovery of a
  record in any non-terminal-success state updates `last_seen_at` only and MUST
  NOT change its state: DEAD and EXCLUDED records are never re-activated
  automatically [DOC-13 §4], and scope/trap verdicts are final [R-031], [R-041].
  The redirect final-target completion upsert [R-062] is not a rediscovery: its
  effects on a pre-existing target record are governed by [R-062] — in
  particular it never resets `attempts`, so the reset below applies only to
  actual ST-140→ST-100 transitions. Those transitions (recrawl due [FR-050] and
  rediscovery refresh [FR-051]) reset `attempts=0` and set `due_at_mono` per their
  trigger (recrawl due sets it to the recrawl time; a rediscovery refresh
  under [CFG-021]=true sets it to now); priority is recomputed on those
  transitions per [DOC-12 §2], [R-201]. A rediscovery refresh is still an edge for one-shot
  records ([CFG-025]=0, [R-221] no-store) — only the recrawl-due path is
  suppressed for them [DOC-12 §4], [AC-072].
- R-053: `attempts` is incremented exactly once per fetch attempt, inside the
  dispatch transaction [FR-012], [T-1]; it is therefore already counted when a
  crash mid-fetch is classified as retryable [DOC-13 §5]. Exception: the
  send-time robots re-check aborts [R-054] roll the increment back — no
  request was sent, so no attempt occurred.
- R-054: Send-time robots re-check [DOC-08 §3]: if the applicable robots
  verdict for a dispatched URL changed after [T-1] and before the request is
  sent, the dispatch is aborted in a single [T-5] commit — no request is
  sent, hence no fetch_event [FR-025] and no attempt ([R-053]; the [T-1]
  increment is rolled back in both cases below):
  - changed to DISALLOW ⇒ the record moves ST-110→ST-190/`ROBOTS_DISALLOW`
    with unit release [R-051];
  - changed to UNKNOWN (Host deferred) ⇒ the dispatch is compensated: the
    record returns to ST-100 with `due_at_mono` := now (immediately due;
    the UNKNOWN verdict suppresses candidacy until the verdict changes),
    the units are released [R-051], and the
    record is reconsidered after deferral expiry [R-103] — at the
    [CFG-040] threshold it is excluded `ROBOTS_UNKNOWN_TIMEOUT` like any
    gated record.
  The politeness advance of [T-1] is never rolled back in either case (the
  robots exchange consumed the window).

## 4. Recovery and redirect completion

- R-060: On startup, every record in {ST-110, ST-120} is reclassified per
  the crash rule [DOC-13 §5]: the attempt was already counted at dispatch
  [T-1] and whether the request was sent is unknowable, so the outcome is
  conservatively RETRYABLE — attempts ≥ [CFG-020] ⇒ ST-180 (DEAD,
  `last_error_class` := NULL: the crash wrote no fetch_event and no ERR-nnn
  class is fabricated); otherwise ST-150 with `next_attempt_mono` =
  restart time + backoff computed per [DOC-13 §3] (jitter seeded by
  (url_identity, attempt) per the deterministic draw [DOC-12 §4], as for
  any retry). Resetting directly to
  ST-100 would (a) exceed the Retry Budget — a record whose final allowed
  attempt was in flight at crash time would be re-dispatched — and (b)
  retry immediately with no per-URL backoff, contradicting [DOC-13 §5].
  Because dispatch advanced `next_allowed_fetch_at_mono` transactionally
  [FR-012], politeness cannot be violated by this reclassification.
  The `once_retried_classes` field is preserved across crash recovery since
  `attempts` is preserved [R-053]; the "yes (once)" gate of [R-232] and
  [DOC-13 §3] therefore applies to a subsequent same-class RETRYABLE outcome
  on the first retry after restart.
  Host rows are rebuilt in the same recovery pass: `inflight` is reset to 0
  for every Host — exact, not merely conservative: every {ST-110, ST-120}
  record has just been reclassified out of the unit-owning states [R-051],
  and robots exchanges in flight at crash died with the process; under
  [R-051] unit transfers a crashed record's Host unit sat on the Host of its
  most recent request, which is not recoverable from persisted state, so 0
  (the count of unit-owning records) is the only sound rebuild — restoring
  INV-3 [NFR-011].
- R-061: ST-130 records at startup resume extraction (idempotent: re-running
  extraction overwrites artifacts deterministically).
- R-062: On completion of a redirect chain, the system MUST upsert a URL Record
  for the chain's final target identity, with depth equal to the source record's
  depth (redirects do not count toward depth [DEC-009]),
  `discovered_from` = source identity, and state per the fetch outcome
  (ST-130 on success, then normal progression; ST-150/ST-180 on failure).
  The upsert applies only when the chain reached its final target — the
  final request was actually sent (a final response arrived, or a
  transport failure was classified against it). A chain aborted before
  sending to its would-be next hop (scope [ERR-015], robots [ERR-017],
  URL blocklist [ERR-019], SSRF [ERR-004], robots deferral [ERR-010], an
  over-threshold politeness wait [ERR-018], or loop/cap exhaustion
  [ERR-011]) has no fetched final target: the outcome is recorded on the
  source record only, and the unfetched hop URL receives no URL Record
  (each hop rule's "target never fetched"). The upsert never modifies
  the target's `attempts` (the attempt is accounted on the source record
  [T-1]). Intermediate hops are persisted on
  the source's `redirect_chain` [R-133] and receive no URL Records. A
  newly created target record takes `source_run_id` = the Run performing
  the chain, `raw_first_seen` = the final `Location` value after RFC 3986
  §5 resolution against the redirecting hop (the raw absolute form that
  yielded the identity), `is_seed` = false, `attempts` = 0 (the schema
  default; the upsert never modifies the target's `attempts`), and
  `priority` = 500 (the schema default — the [DOC-12 §2] formula is
  evaluated only at initial ST-100 creation and its [R-201] recomputation
  points, and the ST-150→ST-100 promotion preserves priority). The
  final target is exempt from the trap filters ([DOC-06 §5] items 2–4) at
  this creation point (it was already fetched); scope, robots, SSRF, and
  the URL blocklist were verified per hop [R-030], [R-131].

  On chain success, [T-2] commits two `pages` rows in the same transaction:
  the source's (with `final_url_identity` = the target identity [FR-044]) and
  the target's (with `final_url_identity` = itself); both records move to
  ST-130 and progress to ST-140 via their own extraction passes — except a
  target record independently in {ST-110, ST-120}, whose state and
  `attempts` are preserved as stated below and whose own completion governs
  it. Identical payload and resolution base ⇒ identical artifacts ([R-157]);
  the upsert is idempotent by this rule: creation-time fields are never
  rewritten.

  If a URL Record for the target identity already exists, the creation-time
  fields — `depth`, `discovered_from`, `source_run_id`, `raw_first_seen`,
  `is_seed` — are NOT rewritten: a pre-existing record keeps its own
  provenance and seed fields, and the upsert's field effects are exactly
  those this rule and [T-2] name (state, `last_seen_at`,
  `last_error_class`, the `exclude_reason`/`next_attempt_mono` clearing,
  `once_retried_classes`, and the completion-time fields [T-2] owns).
  The upsert's state effect depends on that record's state. Terminal
  records (ST-180, ST-190) are overwritten with the fetch outcome: this
  records a completed, gate-verified fetch (scope, robots, SSRF, and
  blocklist were re-checked per hop [R-131]) and is neither the forbidden
  automated re-activation of [DOC-13 §4] nor a rediscovery under
  [FR-051]. A record in {ST-110, ST-120} — an independent fetch in flight
  — MUST NOT have its state or `attempts` modified (overwriting it would
  corrupt its unit accounting [R-051]): the chain records `last_seen_at`
  and, on chain success, its `pages` row only; its state, `attempts`, and
  `last_error_class` are left untouched, and the concurrent attempt's own
  [T-2] governs the record. Any other pre-existing record (ST-100, ST-130,
  ST-140, ST-150) takes the fetch-outcome state as above. An upsert that
  moves a record out of ST-190 clears `exclude_reason` (the exclusion no
  longer applies — the column is defined only for ST-190 [DOC-11 §1]); a
  landing outside ST-150 clears `next_attempt_mono` (a stale backoff timer
  must not survive into ST-130/ST-180). No upsert lands in ST-190: the
  fetch-outcome states are exactly ST-130, ST-150, and ST-180, so every
  existing ST-190 record is overwritten and never receives a same-state
  landing (`exclude_reason` therefore always clears). Same-state landings
  (ST-130→ST-130, ST-150→ST-150, ST-180→ST-180) apply [T-2]'s URL-record
  completion fields, but no host-side effects — the transaction's host
  accounting belongs to the source attempt.

  Failure upserts set `last_error_class` to the outcome's class; success
  upserts clear it (mirroring [DOC-13 §3]'s accounting, where only DEAD and
  PERMANENT outcomes leave a durable class). A class set by a RETRYABLE
  upsert is transient: the target's own next successful completion clears it
  [T-2], so a record recovered by its own fetch never carries a stale failure
  class. A RETRYABLE-outcome upsert
  lands in ST-150 — with `next_attempt_mono` mirroring the source's (one
  chain, one retry schedule: the source's next attempt re-runs the chain
  [R-131] and re-upserts) — only when **both** the record's `attempts` <
  [CFG-020] **and** the source itself landed ST-150 with a non-NULL
  `next_attempt_mono` to mirror. When the source's own budget is exhausted
  by this attempt (source → ST-180, source timer NULL [DOC-13 §3]) there is
  no next source attempt to re-run the chain and no timer to mirror, so the
  target takes ST-180 as well (with `last_error_class` set per above),
  whatever the target's own `attempts`; a record whose own budget is already
  exhausted (e.g. a budget-exhausted DEAD record overwritten by the chain)
  likewise takes ST-180 instead of ST-150. Without both guards the upsert
  could strand a record in ST-150 with no (or a NULL) timer forever: the
  ST-150→ST-100 promotion requires `attempts` < [CFG-020] and a non-NULL
  `next_attempt_mono` [DOC-12 §1], and the defensive ST-150→ST-180 edge is
  otherwise unreachable [§2] — so no ST-150 landing this rule produces
  holds `attempts` ≥ [CFG-020] or a NULL timer, preserving within a Run the
  invariant asserted by [DOC-12 §1] (a [CFG-020] lowered between Runs is
  handled by the promotion-time ST-150→ST-180 edge [DOC-12 §1], [DOC-07 §2]).

  Yes-once classes ([R-232]) are accounted on the target exactly as on the
  source — one chain, one schedule: a RETRYABLE outcome whose class is
  ERR-003 or ERR-013 is evaluated against the target's own
  `once_retried_classes`; the once-retried-classes check takes precedence:
  if the class is already listed the outcome is PERMANENT (ST-180,
  `last_error_class` := that class), independently of the retry budget
  [CFG-020]; if the class is not yet listed it is appended (mirroring the
  source's bookkeeping), and the normal [DOC-13 §3] retry procedure applies
  **as conditioned by the dual guard above**: ST-150 with the mirrored timer
  only when `attempts` < [CFG-020] **and** the source itself landed ST-150
  with a non-NULL `next_attempt_mono` to mirror; otherwise ST-180. Success
  upserts leave the list to the normal clearing rule
  ([R-232]: cleared when `attempts` resets to 0).
