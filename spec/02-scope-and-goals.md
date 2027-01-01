---
id: DOC-01
title: Scope, Goals, Non-Goals
version: 1.58.0
---

# Scope and Goals

## Purpose

A general-purpose, polite, resumable web crawler that:

1. Starts from a set of Seed URLs.
2. Systematically discovers and fetches pages within the configured Crawl Scope.
3. Stores page payloads and extracted metadata for later consumption by
   search/indexing or analysis systems (the **Downstream Consumer**, an
   out-of-scope system reading the Content Store and Metadata Store).

## Stakeholders

| Stakeholder | Interest |
|---|---|
| Operator | Configures, starts/stops, monitors the crawler; reads metrics/logs. |
| Downstream Consumer | Reads stored pages/metadata via documented interfaces [DOC-11]. |
| Target site owners | Must not be disturbed: robots.txt honored, bounded load [DOC-08]. |
| Implementing engineer / AI agent | Needs unambiguous, testable requirements. |

## Goals (v1)

- G-1: Correctness over speed; every rule below is verifiable.
- G-2: Crash-safe and resumable: killing the process at any instant never loses
  *committed* discoveries (in-flight extraction work is redone idempotently
  [R-061]) nor causes policy violations on restart (see NFR-010..NFR-012).
- G-3: Politeness is guaranteed, not best-effort: hard caps enforced in code paths,
  not advisory ([DOC-08]).
- G-4: Bounded resource use under all inputs, including adversarial ones
  (traps, huge files, infinite redirects) [DOC-16].
- G-5: Deterministic re-runs: identical config + captured network fixture +
  identical initial Metadata Store state ⇒ identical fetch-decision sequences
  [NFR-006] (live-web determinism is not claimed: timeouts and
  wall-clock-dependent headers make outcomes clock-dependent).

## In scope (v1)

- HTTP/1.1 mandatory; HTTP/2 optional via ALPN where offered (no h2c upgrade; HTTP/2 server push, if negotiated, disabled) [DOC-09 §1]; `http` and `https` schemes only.
- HTML/XHTML parsing, link extraction, basic content extraction [DOC-10].
- robots.txt (RFC 9309) fetching, caching, enforcement [DOC-08].
- URL normalization, scope filtering, trap mitigation [DOC-06], [DOC-16].
- Content-addressed storage, exact dedup, retention [DOC-11].
- Recrawl/refresh scheduling [DOC-12].
- Metrics, structured logs, health endpoint [DOC-15].
- Configuration validation [DOC-14].

## Out of scope (v1, explicit non-goals)

- NG-1: JavaScript execution / headless-browser rendering.
- NG-2: Near-duplicate detection, ML-based content understanding.
- NG-3: Distributed multi-node crawling.
- NG-4: Authenticated crawling (cookies, logins); v1 sends no cookies received
  from sites back to any site (see R-160).
- NG-5: Media analysis beyond storing bytes of allowed types.
- NG-6: Building a search index or ranker (Downstream Consumer's job).
- NG-7: Sitemap-driven discovery (reserved extension point EXT-SITEMAP — the ingestion hook point where a future sitemap source would be admitted; no API, config key, or record shape is frozen by this reservation; MAY be
  added in a minor revision without changing any requirement in this KB).

## Success criteria

The crawler v1 is complete when every non-retired AC-### criterion in [DOC-17] passes (retired numbers are documented in [DOC-17]'s numbering note; AC-078 and AC-165 are retained as tombstone lines so citations resolve, and no retired number can pass or fail).
