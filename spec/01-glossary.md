---
id: DOC-00
title: Glossary and Controlled Vocabulary
version: 1.37.0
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
| **Frontier** | The ordered collection of discovered URLs pending fetch. |
| **Host** | A `(scheme, hostname, port)` triple. The port component is the *effective* port: the URL's explicit port if present, else the scheme default (80 for `http`, 443 for `https`) — so two spellings of one Host (`http://h/` and `http://h:80/`) share a single Host key ([DOC-06 §2] strips only default ports from identities). `host_key` is formed from a normalized identity by re-inserting the scheme default port when the identity carries none. |
| **Registrable Domain** | The effective top-level domain plus one label (eTLD+1), computed with the Public Suffix List. For a Host that is an IP literal, the Registrable Domain is the canonical literal string itself [R-003]. |
| **Page** | One successfully transferred response body of a URL, persisted per Run in the `pages` table; payloads are content-deduplicated by SHA-256 [DOC-11]. |
| **Fetch** | One attempt to retrieve the representation of a URL over HTTP(S). |
| **Crawl Session** | A period during which the crawler runs continuously; may span process restarts. Concretely: the maximal sequence of Runs against one Metadata Store without an intervening store reset — every process start appends a Run to the current Session, and the first Run against a store with no `runs` rows begins a new Session [DOC-03 Deployment model]. A store whose URL Records were all retention-deleted is *not* fresh (its `runs` rows remain) and continues the Session. |

## Processing stages

| Term | Definition |
|------|------------|
| **Discovery** | Producing new candidate URLs by extracting links from fetched pages or accepting seeds. |
| **Normalization** | Deterministically rewriting a URL string into canonical form per [DOC-06]. |
| **Filtering (exclusion)** | Deciding a URL must never be crawled (scope, robots, blocklist, traps). |
| **Scheduling** | Choosing which queued URL to fetch next and when, per [DOC-12]. |
| **Fetching** | Performing the HTTP exchange per [DOC-09]. |
| **Parsing** | Decoding and structurally analyzing a fetched body per [DOC-10]. |
| **Extraction** | Deriving outbound links and content artifacts from a parsed page. |
| **Deduplication** | Detecting byte-identical bodies already stored, keyed by SHA-256. |

## Policies and limits

| Term | Definition |
|------|------------|
| **Politeness Delay** | Minimum interval between two consecutive fetches to the same Host. |
| **Effective Delay (per host)** | `max(politeness_delay_cfg, robots crawl_delay, dynamic_backoff)` for that Host; the backoff term participates only when [CFG-011]=true [DOC-08 §4]. |
| **Global Concurrency** | Max simultaneous in-flight HTTP tasks across all Hosts. A *fetch task* is one dispatched URL Record's entire attempt — initial request, redirect hops [R-131], and any [R-144] refetch continuation — holding one unit from [T-1] until completion ([T-2], or the [T-5] send-time robots abort); each in-flight robots.txt exchange [DOC-08 §2.2] holds one unit. |
| **Per-Host Concurrency** | Max simultaneous in-flight HTTP tasks (units) held against one Host — a dispatched fetch task's single per-Host unit [R-051], which a redirect-hop chain moves sequentially from the source Host to each following Host (the source Host's unit is released when its response arrives [R-131], so a multi-hop task holds at most one Host unit at any time), plus one unit per in-flight robots.txt exchange [DOC-08 §2.2]; it counts tasks/units, not individual HTTP requests [AC-011], [AC-035], [R-212]. MUST be ≥1. |
| **Retry Budget** | Max fetch attempts per URL identity (initial attempt included). |
| **Backoff** | Exponentially increasing delay applied after failed fetches to a Host [DOC-08 §4]. Distinct from the per-URL retry delay [DOC-13 §3]; both MAY apply simultaneously [R-230]. |
| **Trap** | URL pattern generating unbounded distinct URLs within one site (e.g., calendar pagination, session IDs in paths). |
| **Crawl Scope** | The predicate deciding whether a URL is in scope. Default: URL's Registrable Domain ∈ set of seed Registrable Domains. |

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
| **Robots Group** | A `User-agent:` group in robots.txt applicable to UA Token, per [RFC 9309]. |
| **Run** | One execution of the crawl job, identified by monotonic `run_id`. Survives restart as a record. |
| **Downstream Consumer** | The external reader of the crawl output: read-only SQL over the Metadata Store plus file reads over the Content Store [DOC-11 §4]. |
| **Operator** | The human who configures, starts/stops, and administers the Crawler Instance (seed injection, DEAD reset, drain) [DOC-01]. |
| **Ingestion** | Accepting candidate URLs (seeds and discoveries) into URL Records: normalization, scope/trap filtering, and record creation (ST-100/ST-190) at the ingest boundary [DOC-03 C1]. Distinct from *Discovery* (producing candidates): ingestion also creates the ST-190 audit records. |

[RFC 3986]: https://www.rfc-editor.org/rfc/rfc3986
[RFC 9309]: https://www.rfc-editor.org/rfc/rfc9309
