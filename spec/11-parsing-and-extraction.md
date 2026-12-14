---
id: DOC-10
title: Parsing and Extraction
version: 1.52.0
---

# Parsing and Extraction

Applies to `text/html` and `application/xhtml+xml` payloads [FR-040].

## 1. Parsing

- R-150: Parse with an HTML5-conformant parser (error-recovering, per WHATWG HTML). Parse errors MUST NOT abort extraction.
- R-151: XHTML served as `application/xhtml+xml` MAY be parsed with an XML parser; on XML failure, fall back to the HTML5 parser.
- R-152: Scripts and styles are not executed or fetched; `<noscript>` content is parsed.

## 2. Link extraction (discovery)

Candidate sources, in order of processing:

| Source | Attribute | Notes |
|---|---|---|
| anchors | `href` of `<a>` | primary discovery |
| area | `href` of `<area>` | image-map links; discovered like anchors |
| images | `src`, `srcset` entries | discovered like anchors (same filters; typically stored-not-parsed under [R-143]); `srcset` is parsed per the WHATWG HTML "parse a srcset attribute" algorithm — comma-separated candidates with width/density descriptors, `data:` URLs kept intact (commas inside data URLs are not separators), invalid candidates skipped (one bad candidate never aborts the attribute) — so extraction is deterministic for every grammar input |
| iframes | `src` | treated as pages |
| link elements | `href` where rel ∈ {canonical, alternate} | canonical → metadata; alternate → discovery |
| meta refresh | `content="N; url=..."` | treat as redirect hint (discovery + metadata). The delay `N` is **metadata only**: it is recorded in the `meta_refresh` artifact and plays no role in scheduling (the target is ingested immediately like any discovered link); a missing/unparseable `url=` part yields no candidate from that directive. Discovery uses the **first directive with a parsable `url=`** — the same directive the `meta_refresh` artifact records (§3) — and later refresh directives yield no candidates (one refresh target per page, matching the artifact's single-object shape) |

Rules:

- R-153: Resolve each candidate against base URL ([R-020]/[R-021]), normalize, then apply scope/trap filters identically to seeds.
- R-154: Deduplicate candidates within one page before ingestion: when the
  same normalized identity appears more than once, the **first occurrence in
  document order** is kept (so its `anchor_text` [R-156] and `nofollow` flag
  are the ones recorded and ingested) and later duplicates are dropped —
  without the keeper rule, byte-identical artifacts [R-157] would depend on
  which occurrence an implementation happened to keep.
- R-155: `rel=nofollow` on an anchor ⇒ that candidate is NOT ingested. Page-level `nofollow` ([FR-045]) suppresses all anchor-derived candidates from that page.
- R-156: Extracted links record anchor text (first 256 chars, whitespace-collapsed) as metadata on the discovery edge.
- R-159: Per-page candidate cap: after resolution, normalization, and filtering
  ([R-153], [R-155]) and within-page deduplication ([R-154]), at most 1000
  candidates per page proceed to ingestion — the first 1000 kept in document
  order, the overflow dropped (no record; counted in urls_discovered_total{dropped}
  [DOC-15 §1]) and the page's `truncated` flag set ([§3]). This enforces the
  declared per-page resource cap [DOC-16 §3], bounding discovery work under
  link-farm and trap inputs [G-4]; the outlinks artifact cap ([§3]) bounds only
  the recorded list, not ingestion.

## 3. Content artifacts (per page)

Stored in the Metadata Store as JSON documents keyed by
`(payload_sha256, final_url_identity)` [DOC-11 §1] — artifacts are a function
of the payload bytes AND the link-resolution base ([R-020]/[R-021]):
byte-identical payloads fetched under different final URLs (mirrors) share a
blob [FR-043] but hold distinct artifacts when their resolved outlinks differ:

| Artifact | Definition |
|---|---|
| title | text of first `<title>` in head, trimmed; absent when no `<title>` in head |
| description | `meta[name=description]` content; absent when no such meta element |
| canonical_url | normalized `link[rel=canonical]` href (informational only — does NOT change URL Identity [DEC-004]); absent when no canonical link is present |
| meta_refresh | object `{"target": <normalized target URL string>, "delay_s": <non-negative number, seconds>}` from the first `http-equiv=refresh` directive **with a parsable `url=`**, if any; the field is absent when no such directive is present, and `delay_s` defaults to 0 when the directive carries no delay or an unparseable one |
| lang | `lang` attribute of `<html>`, lowercased; absent when the attribute is not present |
| meta_robots | string: the recognized directives from all `meta[name=robots]` content values, rendered as comma-joined (no spaces) tokens in alphabetical order (`nofollow` before `noindex`) — tokens are split on commas and whitespace; `none` ≡ `noindex,nofollow`; unknown tokens are ignored (only `noindex` and `nofollow` are recognized, and they drive [FR-045]); the empty string when no recognized directive is present |
| headings | ordered list of `{level, text}` for h1–h3 (capped at 1000 entries; overflow sets `truncated`) |
| main_text | text content of `<body>` after removing script/style/nav/footer/aside/template/noscript, whitespace-normalized, capped at 1 MiB of UTF-8 bytes (the cap is measured in bytes of the stored UTF-8 encoding, not code points — non-ASCII text caps earlier) |
| word_count | count of whitespace-separated tokens in `main_text` |
| outlinks | ordered list of `{url_identity, anchor_text, nofollow}` for anchor-derived candidates surviving resolution, normalization, and within-page deduplication ([R-154]), in document order — including `nofollow` candidates and candidates later excluded by scope/trap filters or ingestion [R-155] (capped 1000/page; overflow sets `truncated`). `anchor_text` is the [R-156] value, empty for candidates without anchor text |
| truncated | `true` iff any per-page cap (extracted-candidate overflow [R-159], headings, outlinks, main_text, artifacts JSON size [DOC-16 §3]) was applied |

`outlinks` records anchor-derived candidates regardless of ingestion [R-155];
a page-level `nofollow` page [FR-045] stores its full flagged outlink list
while ingesting none. Non-anchor discovery sources ([§2] area, images,
iframes, link, meta refresh) are not part of `outlinks`.

Serialization cap: when the serialized artifacts JSON would exceed the
2 MiB row cap [DOC-16 §3], fields are tail-truncated in a fixed order —
`headings` first, then `main_text`, then `outlinks` (each dropping from its
end — entries for the lists, code points for strings), then the remaining
variable-length strings: `description`, `title`, `meta_refresh.target`,
`canonical_url`, `meta_robots`, `lang` — until the document fits, and
`truncated=true`. Truncation is **minimal**: only as much is removed from
each field as needed to fit (never whole-field removal while a shorter
truncation fits), and `meta_robots` drops whole comma-joined tokens from the
end rather than cutting a token mid-word, so the stored value remains a
valid recognized-directive rendering (§3 `meta_robots` row). `word_count`
is then recomputed from the final stored `main_text`, so it always describes
that string. The order, the unit, and the tail-truncation are normative so
that [R-157]'s byte-identical guarantee extends to capped pages.

- R-157: Extraction is deterministic: same input bytes and same resolution base (final URL) ⇒ byte-identical artifact JSON (stable key ordering).
- R-158: Pages > [CFG-016] never reach parsing [FR-023].

## 4. Failure handling

Parse failures (should be rare given error recovery) mark the page
`parse_ok=false` with reason string (error class ERR-009 plus detail;
recorded on the `pages` row only — never a FetchResult error_class, since
parsing is post-fetch); payload is retained; state still advances
ST-130→ST-140 (extraction "complete" includes failed-parse recording). The
page metadata writes and the ST-130→ST-140 transition commit in the
extraction-completion transaction [T-4] [DOC-11 §3].
