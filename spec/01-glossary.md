---
id: DOC-00
title: Glossary and Controlled Vocabulary
version: 1.58.0
---

# Glossary

All specification documents MUST use these terms with exactly these meanings.
If a term needs a different meaning in context, the document MUST define a
qualified term (e.g., "fetch-timeout" vs "total-timeout").

## Core entities

| Term | Definition |
|------|------------|
| **Crawler** | The overall system specified by this KB. |
| **Crawler Instance** | One running process instance of the Crawler (one Run). Where a rule says "the process", it means the Crawler Instance. |
| **URL** | An absolute URI with scheme `http` or `https` ([RFC 3986]). |
| **Seed URL** | A URL injected at start or runtime as a crawl origin. |
| **URL Record** | The persistent database row representing one unique URL identity and its crawl state. See [DOC-07]. |
| **URL Identity** | The normalized form of a URL used as its primary key. Defined in [DOC-06]. |
| **Frontier** | The scheduler's dispatch-candidate set: ST-100 URL Records with non-NULL `due_at_mono ≤ now` [DOC-12 §1] — discovered URLs whose due time has arrived, pending fetch. (A not-yet-due ST-100 record is queued in the Metadata Store but is not yet a Frontier candidate.) |
| **Host** | A `(scheme, hostname, port)` triple. The port component is the *effective* port: the URL's explicit port if present, else the scheme default (80 for `http`, 443 for `https`) — so two spellings of one Host (`http://h/` and `http://h:80/`) share a single Host key ([DOC-06 §2] strips only default ports from identities). `host_key` is formed from a normalized identity by re-inserting the scheme default port when the identity carries none; its serialized form (the `hosts.host_key` primary key, [DOC-11 §1]) is `scheme://hostname:port` — lowercase scheme and hostname, the effective port in decimal, and IPv6 literals bracketed (e.g. `https://[2001:db8::1]:443`). |
| **Referring Host** | For a redirect hop refused for SSRF/egress reasons ([ERR-004], [R-402]): the Host of the redirecting hop that supplied the offending `Location` — which may be an intermediate hop, not necessarily the chain's source identity. On an initial fetch (no redirecting hop) no referring Host exists. |
| **Suspicious Host (flag)** | The boolean `hosts.suspicious` flag ([DOC-11 §1]): set to `true` on the referring Host of an [ERR-004] redirect-hop refusal [R-402]; never set on an initial-fetch block (no referring host exists, and the blocked Host itself is not flagged); permanent until manually cleared by the operator — no success, reset, or retention rule clears it [R-402]. A Host with the flag set is a *suspicious host*. |
| **Page-level Nofollow** | A `nofollow` directive in the page's `meta[name=robots]` content ([FR-045]): it applies to the whole page and suppresses ingestion of all anchor-derived candidates from that page. Distinct from anchor `rel=nofollow` ([R-155]), which suppresses only that anchor's candidate. |
| **Registrable Domain** | The effective top-level domain plus one label (eTLD+1), computed with the Public Suffix List. For a Host that is an IP literal, the Registrable Domain is the canonical literal string itself [R-003]. |
| **Page** | One `pages` row: a successfully transferred response body persisted per Run, content-deduplicated by SHA-256 [DOC-11]. A redirect chain that completes at a final target transferred one body but persists **two** Page rows — one for the source identity and one for the final target [R-062], [T-2]; a `304` UNCHANGED outcome transfers no body and reuses the stored payload's hash for its Page row [R-121]. |
| **Fetch** | One attempt to retrieve the representation of a URL over HTTP(S). |
| **Crawl Session** | A period during which the crawler runs continuously; may span process restarts. Concretely: the maximal sequence of Runs against one Metadata Store without an intervening store reset — every process start that passes configuration validation appends a Run to the current Session (a start aborted by invalid config [DEC-011] appends none, [DOC-03 Deployment model]), and the first Run against a store with no `runs` rows begins a new Session [DOC-03 Deployment model]. A store whose URL Records were all retention-deleted is *not* fresh (its `runs` rows remain) and continues the Session. A **store reset** is the operator deleting or reinitializing the Metadata Store (and Content Store) so the next Run starts against an empty store with no `runs` rows; it is an operator action outside the crawler process, not a retention step. |

## Processing stages

| Term | Definition |
|------|------------|
| **Discovery** | Producing new candidate URLs by extracting links from fetched pages or accepting seeds. |
| **Normalization** | Deterministically rewriting a URL string into canonical form per [DOC-06]. |
| **Filtering (exclusion)** | Deciding a candidate URL is excluded from enqueue/dispatch (scope, robots, blocklist, traps) — normally without any fetch. Exclusion is not a statement about fetch history: ST-190 admits already-fetched records ([R-103] sweep), and an ST-190 record may later be overwritten by a redirect final-target upsert [R-062]. |
| **Scheduling** | Choosing which queued URL to fetch next and when, per [DOC-12]. |
| **Fetching** | Performing the HTTP exchange per [DOC-09]. |
| **Parsing** | Decoding and structurally analyzing a fetched body per [DOC-10]. |
| **Extraction** | Deriving outbound links and content artifacts from a parsed page. |
| **Deduplication** | Detecting byte-identical bodies already stored, keyed by SHA-256. |

## Policies and limits

| Term | Definition |
|------|------------|
| **Politeness Delay** | The base start-to-start spacing term [CFG-007] (`politeness_delay_ms`) — one input to Effective Delay (`max(...)`, [DOC-08 §4]), not the binding spacing itself. The binding spacing between consecutive requests to a Host (page requests, redirect hops, [R-144] refetches and robots.txt exchanges alike) is Effective Delay [INV-4], [R-110]. |
| **Effective Delay (per host)** | `max(politeness_delay_cfg, robots crawl_delay, dynamic_backoff)` for that Host; the backoff term participates only when [CFG-011]=true [DOC-08 §4]. The advance of `next_allowed_fetch_at_mono` per dispatch is rounded **up** to the next whole millisecond (ceil — never less than the computed delay) [DOC-08 §4]. |
| **Global Concurrency** | Max simultaneous in-flight HTTP tasks across all Hosts. A *fetch task* is one dispatched URL Record's entire attempt — initial request, redirect hops [R-131], and any [R-144] refetch continuation — holding one global unit from [T-1] until completion ([T-2], or the [T-5] send-time robots abort), **except** while awaiting a robots acquisition verdict ([R-105] follower), where the unit is released for the wait and re-acquired atomically before the next hop send [DOC-08 §2.2]. A fetch task is executed by a *fetch worker* (a worker-pool thread); waits that hold no unit may still hold the worker where the spec says so (politeness waits ≤ [CFG-035]) — a task awaiting a robots verdict holds neither. Each in-flight robots.txt exchange [DOC-08 §2.2] holds one unit. |
| **Per-Host Concurrency** | Max simultaneous in-flight HTTP tasks (units) held against one Host — a dispatched fetch task's single per-Host unit [R-051], which a redirect-hop chain moves sequentially from the source Host to each following Host (the source Host's unit is released when its response arrives [R-131], so a multi-hop task holds at most one Host unit at any time), plus one unit per in-flight robots.txt exchange [DOC-08 §2.2]; it counts tasks/units, not individual HTTP requests [AC-011], [AC-035], [R-212]. MUST be ≥1. |
| **Retry Budget** | Max fetch attempts per **attempt cycle** of a URL identity (initial attempt included) — not per identity lifetime: `attempts` resets to 0 when the record leaves ST-140 for ST-100 (recrawl or rediscovery refresh [R-052]) or is operator-reset from ST-180 [DOC-13 §4], and a redirect final-target upsert's fetch does not consume the target's own `attempts` [R-062]. |
| **Attempt cycle** | The span from `attempts`=0 at ST-100 admission (creation, recrawl/rediscovery promotion, operator reset) through the dispatches and retries until the record completes (ST-130/ST-140), dies (ST-180) or is excluded (ST-190). The once-retried gate [R-232] and the recrawl generation bound [NFR-004] are scoped per attempt cycle. **Canonical term**: where a rule could be read per attempt cycle or per fetch cycle, the attempt-cycle reading governs — **Fetch cycle** (below) is a synonym, never a second scope. |
| **HTML type** | A response media type of `text/html` or `application/xhtml+xml` [R-143] — stored and parsed as HTML regardless of [CFG-028]; all other types are non-HTML (stored iff in the effective allowed list, never parsed) [DEC-006]. |
| **terminal-success** | Synonym for the ST-140 (DONE) state — the fetch cycle's successful completion ([FR-051], [R-052]); the record may later be re-admitted to ST-100 by recrawl or rediscovery refresh, which is a new attempt cycle, not a continuation. |
| **One-shot record** | A URL Record in ST-140 with `due_at_mono`=NULL — fetched once per attempt cycle because [CFG-025]=0 or its last success carried `Cache-Control: no-store` [R-221]; it re-enters ST-100 only via a rediscovery refresh ([CFG-021]=true) [FR-051], never via a recrawl due time. ("Fetch cycle" in [FR-050]/[NFR-004] means this attempt cycle.) |
| **Fetch cycle** | Synonym for **Attempt cycle** (above): the span from `attempts`=0 at ST-100 admission through completion (ST-130/ST-140), death (ST-180) or exclusion (ST-190). Used in [FR-050] and [NFR-004]'s one-shot bound ("at most once per fetch cycle"), in the ST-140 gloss [DOC-07 §1] ("Fetch cycle complete"), in [T-4]'s stored non-HTML completion ("the fetch cycle is complete"), and in the one-shot acceptance criteria [AC-072], [AC-086], [AC-135], [AC-141]. Where the two terms could diverge, **Attempt cycle is canonical** (the [R-232] gate and the [NFR-004] generation bound are stated per attempt cycle); "fetch cycle" never denotes a different span. |
| **Backoff** | Exponentially increasing delay applied after failed fetches to a Host [DOC-08 §4]. Distinct from the per-URL retry delay [DOC-13 §3]; both MAY apply simultaneously [R-230]. |
| **Trap** | URL pattern generating unbounded distinct URLs within one site (e.g., calendar pagination, session IDs in paths). |
| **Crawl Scope** | The predicate deciding whether a URL is in scope, per [CFG-002] `scope_mode` (default `SEED_DOMAINS`: URL's Registrable Domain ∈ set of seed Registrable Domains; also `SEED_HOSTS` and `PREFIX_LIST`) [DOC-06 §4]. |

## Storage

| Term | Definition |
|------|------------|
| **Metadata Store** | Persistent store of URL records, crawl state, host state, run history. |
| **Content Store** | Content-addressed blob store; key = SHA-256(body bytes). Immutable once written. |
| **Payload** | Raw response body bytes exactly as received (post content-encoding decode). |

## Miscellaneous

| Term | Definition |
|------|------------|
| **UA Token** | The crawler's product token sent in `User-Agent`, e.g. `SpecBot/1.0 (+https://example.com/bot)`. |
| **Robots Group (UA group)** | A `User-agent:` group in robots.txt applicable to UA Token, per [RFC 9309]. |
| **Run** | One execution of the crawl job, identified by monotonic `run_id`. Survives restart as a record. |
| **Downstream Consumer** | The external reader of the crawl output: read-only SQL over the Metadata Store plus file reads over the Content Store [DOC-11 §4]. |
| **Operator** | The human who configures, starts/stops, and administers the Crawler Instance (seed injection, DEAD reset, drain) [DOC-01]. |
| **Ingestion** | Accepting candidate URLs (seeds and discoveries) into URL Records: normalization, scope/trap filtering, and record creation (ST-100/ST-190) at the ingest boundary [DOC-03 C1]. Distinct from *Discovery* (producing candidates): ingestion also creates the ST-190 audit records. |

[RFC 3986]: https://www.rfc-editor.org/rfc/rfc3986
[RFC 9309]: https://www.rfc-editor.org/rfc/rfc9309
