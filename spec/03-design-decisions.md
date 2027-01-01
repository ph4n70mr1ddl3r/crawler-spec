---
id: DOC-02
title: Binding Design Decisions
version: 1.58.0
---

# Design Decisions

Each decision is binding unless explicitly revised. Revision requires updating
this document and bumping the KB version.

| ID | Decision | Rationale / Consequences |
|----|----------|--------------------------|
| DEC-001 | The crawler is specified behaviorally; implementation language and frameworks are free choices, provided all FR/NFR/R rules are met. | Keeps spec durable. Implementations must map each requirement to code/tests. |
| DEC-002 | Single-node process, modular components communicating through well-defined internal interfaces (the Frontier/Metadata Store and Content Store contracts, [DOC-11]). No cross-network RPC between components in v1. | Simplicity now; interfaces are shaped so Scheduler/Fetcher/Extractor can be split into services later without changing persisted formats. |
| DEC-003 | All persistent state lives in exactly two stores: Metadata Store (relational, SQLite-class acceptable) and Content Store (content-addressed blobs on disk). No other durable state. | Guarantees restart safety [G-2]; makes backup trivial (two directories). |
| DEC-004 | URL Identity = normalized URL string per [DOC-06]. It is the sole primary key for scheduling. Redirect final targets **that were actually sent to** create their own URL Records linked to the source [R-062]; a chain aborted before sending (ERR-015/017/019/004/010/018/011) creates no target record — the outcome is recorded on the source only. Intermediate hops are recorded only in the source attempt's `redirect_chain` [R-133]. | Deterministic dedup of URLs independent of fetch outcomes. |
| DEC-005 | Content dedup is exact-byte (SHA-256), never fuzzy. Near-duplicate detection is out of scope. | Unambiguous, cheap, testable. |
| DEC-006 | v1 fetches server-rendered HTML only; a non-HTML type is stored only when [CFG-028]=true and the type is in the effective allowed list [R-143] (the fixed set) and under [CFG-016]; it is then **not parsed** — only Content-Type and length metadata are recorded [FR-041], and no `page_artifacts` row is written [T-4]. A non-HTML type outside the effective allowed list (e.g. any non-HTML type when [CFG-028]=false) is classified PERMANENT/`ERR-008` with the payload discarded [FR-041], never stored [AC-117]. `text/html` and `application/xhtml+xml` get full parsing. | Bounded complexity; clear extension point for JS rendering later. |
| DEC-007 | robots.txt is authoritative per Host. Unreachable/broken robots.txt ⇒ temporarily treat the entire Host as deferred (fail closed — no page fetches, **except** the initial `/robots.txt` exact-path exemption of [DOC-08 §3(a)], [FR-011(d)] and [FR-030]) and retry robots.txt with backoff (see [DOC-08 §2]) — **except** a `4xx` robots.txt response, which is authoritative allow-all for the Host ([DOC-08 §2.3], [R-106]). | Conservative, defensible etiquette. |
| DEC-008 | Scheduling uses one monotonic scheduler clock [DOC-12 §1] (per-Host windows derived from it) and a global due-queue; no wall-clock timers per URL. Persisted monotonic columns are rebased at startup by a single per-store epoch offset [DOC-11 §1], [DOC-03 Deployment model]. | Enables deterministic simulation and testing. |
| DEC-009 | Redirect hops do NOT count toward the depth limit; only extraction depth (link distance from seeds, seeds = 0) counts. | Prevents surprising interactions between redirect chains and scope rules. |
| DEC-010 | The crawler identifies itself honestly: fixed UA Token, no rotation of fingerprints, honors `From` if configured. | Ethical baseline; simplifies webmaster contact. |
| DEC-011 | Configuration is a single validated document (JSON/YAML) conforming to [DOC-14] (unknown keys error [DOC-14]); invalid config aborts startup before any network activity. The document carries no schema-version field — [DOC-14]'s parameter set *is* the version; evolution adds parameters or validates-and-rejects unknown keys. | Fail-fast; no partial-crawl surprises. |
| DEC-012 | Time inside the scheduler is monotonic; wall-clock time appears only in records/logs — except the startup epoch rebase, whose per-store offset is anchored to wall-clock elapsed time across the restart gap [DOC-03 Deployment model], [DOC-11 §1]. | Restart-safe delays; immune to clock jumps *within* a Run. |
