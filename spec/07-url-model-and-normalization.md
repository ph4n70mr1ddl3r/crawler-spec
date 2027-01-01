---
id: DOC-06
title: URL Model, Normalization, Identity, Filtering
version: 1.59.0
---

# URL Model and Normalization

## 1. Acceptance

- R-001: Only absolute URLs whose scheme is in the allowed schemes [CFG-003] (a non-empty subset of {`http`, `https`} [V-6]; the default admits both) **and that have a non-empty host** are acceptable. All others (relative without base, any scheme outside [CFG-003] — by default `ftp:`, `javascript:`, `data:`, `mailto:` — `https:///path`, `https://:443/path`) MUST be discarded at discovery time with no record — an empty host has no `host_key`/Registrable Domain [DOC-11 §1], so it is discarded identically to a scheme failure.
- R-002: URLs containing userinfo (`user:pass@host`) MUST be rejected entirely [NFR-016]: at discovery time they are discarded with no record, identically to [R-001]; credentials MUST never be logged or stored [R-320].
- R-003: IDN hostnames MUST be converted to punycode (UTS-46 processing with the **transitional** mapping flag, followed by IDNA2008 label validation — deviation characters map to their non-deviation forms per the UTS-46 mapping table, so U+00DF ß maps to `ss`, never to `xn--zca`, whereas non-transitional processing would retain ß; a name that fails IDNA conversion is discarded as unparseable [R-001]) before any use; the original unicode form MAY be kept as display metadata only. IP-literal hostnames are lowercased, and IPv6 literals are canonicalized to their RFC 5952 compressed form by step 3 of the normative normalization algorithm [§2] — which lowercases hex digits, suppresses leading zeros within each 16-bit field, and compresses the longest zero run — so `[2001:0DB8::1]`, `[2001:db8::1]`, and `[2001:0db8:0000:0000:0000:0000:0000:0001]` share one URL Identity. IPv4 literals are canonicalized to dotted-quad decimal by step 3 as well (`0177.0.0.1`, `2130706433`, and `127.1` all become `127.0.0.1`), so one address cannot split into several identities/Hosts; IPvFuture literals and IPv6 zone identifiers (`[fe80::1%25eth0]`) are NOT acceptable — discarded identically to [R-001]. The Registrable Domain of an IP-literal Host is the canonical literal string itself [DOC-00].

- R-004–R-009: never issued (the R-0xx block in this document runs R-001–R-003, R-010–R-011, R-020–R-021, R-030–R-032, and R-040–R-043); the gap is deliberate and permanent — no rule is missing.

## 2. Normalization algorithm (normative)

Given an accepted URL, produce the **Normalized URL** by applying, in order:

1. Parse per RFC 3986; percent-normalize the path and query components per
   RFC 3986 §6.2.2: (a) lowercase the two hex digits of every `%XX`
   (so `%AB` normalizes to `%ab`);
   (b) decode `%XX` only when it encodes a character in the unreserved set
   ALPHA / DIGIT / `-._~`, or when `%XX` is `%2F` (decodes to `/`);
   (c) leave percent-encoded reserved octets (`%3F`, `%26`) encoded and leave
   literal reserved delimiters (`/`, `=`, `&`, …) as they appear. The `%2F`→`/`
   decode of (b) applies to the **path and the query alike** (`?q=a%2Fb` and
   `?q=a/b` share one identity — step 1 runs before query preservation [step 8],
   which preserves the *order* of the resulting parameters, not their encoding).
   Raw non-ASCII path/query bytes (valid IRIs, invalid URIs — `/café`, `/日本`)
   are **not** a parse failure: they are UTF-8 percent-encoded (uppercase hex,
   then step 1(a) lowercases) and accepted, so `/café` normalizes to
   `/caf%C3%A9`→`/caf%c3%a9`; C0 controls and raw whitespace are a parse
   failure. URLs that
   fail to parse (e.g. a stray `%`) are discarded at discovery time identically
   to [R-001]; as seeds they abort startup [FR-002]. Per the normalization vector
   set [§2‑50], `%2F` decodes to `/`, and step 9 preserves that decoded slash
   alongside any adjacent literal slash — no collapsing.
2. Lowercase scheme.
3. Lowercase hostname (after punycode conversion). Reg-name host rules: a
   trailing root dot is stripped (`example.com.` ⇒ `example.com` — one root,
   one identity); a host containing an empty label (`example..com`), an
   underscore, or a literal `%` (percent-encoded hosts are NOT decoded —
   `%65xample.com` is a parse failure, discarded per [R-001]) is a parse
   failure, discarded identically. An IPv4 literal in any spelling
   (dotted decimal, octal/hex-looking labels, single-integer or short form)
   is canonicalized to dotted-quad decimal. Recognition follows WHATWG URL
   IPv4 parsing (1–4 numeric parts; decimal, octal (leading `0`), or hex
   (`0x`) per part; the last part fills the remaining bytes). A host that ends
   in a numeric part but is out of range under those rules (e.g. `999.1.1.1`,
   a part ≥ 256 outside the last position) is a parse failure, discarded per
   [R-001] — it is not kept as a reg-name. For a bracketed IPv6
   literal (RFC 3986 §3.2.2), additionally canonicalize the address to its
   RFC 5952 compressed lowercase form: lowercase every hex digit, suppress
   leading zeros within each 16-bit field (so `0DB8` becomes `db8` and
   `0011` becomes `11`; a field of all zeros becomes `0` before compression),
   replace the longest run of zero 16-bit fields with `::` (leftmost run on
   ties, never a single field), and retain the enclosing brackets [R-003].
   An IPv6 literal carrying an embedded dotted-quad IPv4 tail (RFC 3986
   IPv6address `ls32` form, e.g. `[::ffff:127.0.0.1]`) is first expanded to
   its two 16-bit hex fields (the tail's four decimal octets become two hex
   groups — `127.0.0.1` ⇒ `7f00:1`; RFC 5952 §5 permits, and for well-known
   prefixes recommends, mixed notation for IPv4-mapped addresses, so this
   all-hex expansion is this KB's canonicalization choice, not an RFC 5952
   requirement) and only then subject to the
   suppression/compression rules above, so `[::ffff:127.0.0.1]` and
   `[::ffff:7f00:1]` share one URL Identity; the dotted-quad tail is never
   retained in a canonical identity.
   RFC 3986 parsing alone neither compresses IPv6 literals nor suppresses
   leading zeros, so this step is required for equivalent spellings to share
   one identity. The canonical literal is the hostname component of the URL
   Identity and of the Host key, and is the Registrable Domain of an
   IP-literal Host [DOC-00].
4. Remove port if it equals the scheme default (80 for http, 443 for https).
   The comparison is **numeric**: `:0443` equals 443 and is removed for
   `https`. An empty port (`https://h:/`) is a parse failure (discarded per
   [R-001]); a numeric port > 65535 is a parse failure likewise. A retained
   non-default port stays in the identity and is rendered in canonical
   decimal form — leading zeros stripped by the same numeric parse, so
   `https://h:0444/` normalizes to `https://h:444/` and shares one identity
   with the bare `:444` spelling (and one Host key); the [R-401] egress rejection
   happens at fetch time (ERR-004, §4 of [DOC-09]) — the record is created
   and classified, not discarded at ingestion.
5. Remove fragment (`#...`) — fragments never participate in URL Identity.
6. Resolve path dot-segments per RFC 3986 §5.2.4.
7. Empty path ⇒ `/`.
8. Query parameters MUST NOT be sorted and MUST NOT be deduplicated: the
   original parameter order is preserved verbatim (order can be semantically
   significant). An empty query — a trailing `?` with no query characters
   after it — is removed: `https://example.com/p?` normalizes to
   `https://example.com/p`, so the identity carries a `?query` suffix only
   when the query is non-empty (this is what [R-101]'s "when a query is
   present" means, and [§5] filter 2 operates only on a non-empty query
   string).
9. Consecutive slashes in the path MUST NOT be collapsed (they may denote
   distinct resources); the path is preserved verbatim.

The output string is the **URL Identity** (primary key, DEC-004).

### Normalization vector set (normative) [§2‑50]

The URL normalization function operates through the following eight-case vector
set, ensuring the output identity exactly matches the expected canonical form. The
function is pure: repeated calls with the same input always produce the same
output. Each vector case must produce the exact expected output:

- **(a) Percent-encoding preservation/lowercase hex**: `https://example.com/%2F/path`
  normalizes to `https://example.com///path` (step 1(b) decodes `%2F` to `/`,
  and step 9 preserves that decoded slash alongside the two adjacent literal
  slashes) and `https://example.com/%2f/path` normalizes to the same
  `https://example.com///path` (hex digits lowercased before decoding, so both
  spellings share one identity [R-011]).
- **(b) Uppercase hex**: `https://example.com/%AB/CD/` normalizes to
  `https://example.com/%ab/CD/` (lowercase only).
- **(c) Default port**: `https://example.com:443/` normalizes to
  `https://example.com/`, and `http://example.com:80/` normalizes to
  `http://example.com/`. A non-default port such as `https://example.com:80/`
  is retained in the identity — port 80 is the default for `http`, not for
  `https` — and is rejected by the egress policy [R-401].
- **(d) Dot-segments**: `https://example.com/./path` normalizes to
  `https://example.com/path` (RFC 3986).
- **(e) Fragment**: `https://example.com/page#section` normalizes to
  `https://example.com/page` (fragment removed, as fragments never
  participate in URL Identity).
- **(f) IDN**: `https://münchen.de/` normalizes to `https://xn--mnchen-3ya.de/`
  (ACE prefix).
- **(g) Uppercase host**: `https://EXAMPLE.COM/` normalizes to
  `https://example.com/`.
- **(h) Empty path**: `https://example.com` normalizes to
  `https://example.com/`.

An implementation missing any of these normalizations produces URL Identities
that diverge from the canonical form, violating [R-003] and failing [AC-001]'s
normalization-vector check.

- R-010: Normalization MUST be a pure function: same **resolved absolute** input string ⇒ same identity, always. (For discovered references the identity additionally depends on the resolution base [R-020]/[R-021]; R-010 purity is a claim about the §2 algorithm applied to an absolute input, not about a raw candidate string.)
- R-011: Two raw URLs normalize equal ⇒ same resource for all crawl purposes.

## 3. Cross-host resolution

- R-020: Links found in a page MUST be resolved against the **final URL** of that page's fetch chain (after redirects), not the originally requested identity.
- R-021: `<base href>` in HTML overrides the final URL as resolution base when present and valid. A `<base href>` value that is itself relative is first resolved against the final URL per RFC 3986 §5; the resulting absolute URL is the effective resolution base and is valid only if it is an acceptable absolute http(s) URL ([R-001], [R-002]). Every relative link `href` on the page is resolved against that effective base — the valid `<base href>` when present, otherwise the final URL — never against the final URL while a valid base is present [R-020], [FR-042], [AC-040]. An invalid `<base href>` (including one that resolves to a non-http(s) scheme) is ignored, so the final URL remains the resolution base.

## 4. Scope predicate

Evaluated after normalization, before enqueueing. Exactly one of:

| Verdict | Condition |
|---|---|
| IN_SCOPE | [CFG-002]=SEED_DOMAINS: URL's Registrable Domain ∈ seed Registrable Domains set |
| IN_SCOPE | [CFG-002]=SEED_HOSTS: URL's Host ∈ seed Hosts set |
| IN_SCOPE | [CFG-002]=PREFIX_LIST: URL's (scheme, host, path) matches ≥1 entry of [CFG-039]: identical scheme+host — both compared case-insensitively (candidate identities are lowercase after §2; entry scheme/host are lowercased before comparison) — and a path equal to the entry's path or beginning with it followed by `/` (segment-boundary prefix; the path itself compares verbatim, case-sensitively; query string ignored). The entry's host is compared as a glossary Host — by effective port: an entry carrying an explicit default port (`https://h:443/foo`) matches the same Host as the port-stripped candidate identity (`https://h/foo`), and a non-default entry port matches only that port. Entry hosts are normalized like candidate identities before comparison ([§2] step 3: IDN names punycode-encoded per [R-003], IPv6 literals canonicalized to RFC 5952 compressed lowercase form with brackets retained), so an entry `https://[2001:0DB8::1]/foo` matches candidate identity `https://[2001:db8::1]/foo/bar` and an entry on `münchen.de` matches the punycode identity — never a raw-string comparison. Entry paths are used verbatim: an entry with an empty path matches every path on its host, while an entry whose path is `/` matches the root path and any path beginning with `//` (the segment-boundary clause applied literally) |
| OUT_OF_SCOPE | otherwise |

- R-030: Redirect targets are subject to the identical predicate. A redirect leaving scope terminates the chain at that hop with outcome PERMANENT and error_class ERR-015; the source URL → ST-180 with `urls.last_error_class='ERR-015'` and `urls.next_attempt_mono=NULL`; no fetch of the target occurs.
- R-031: The Scope predicate is evaluated exactly once per new identity, at ingestion; the verdict is reflected in the record's state (ST-190/`OUT_OF_SCOPE` vs. queued) and is never re-evaluated for that **same raw URL identity**. Redirect targets are evaluated per hop [R-030] as new identities (each hop's `Location` resolution yields a new URL identity to which the predicate is applied independently). Consequently, a URL already recorded with a scope verdict retains that verdict; only newly-discovered or redirect-hop-target identities are subject to fresh scope evaluation. **One exception:** the redirect final-target completion upsert [R-062] overwrites a pre-existing ST-190/`OUT_OF_SCOPE` record with the fetch-outcome state once the chain reached that target and all hop gates (scope included) were re-checked per hop [R-131] — that is a gate-verified fetch of the identity, not a scope re-evaluation, and it is the only path by which a recorded OUT_OF_SCOPE verdict leaves ST-190 [DOC-07 §4], [DOC-13 §4].
- R-032: A seed is evaluated against a scope set that already contains the seed itself. In SEED_DOMAINS, the seed's Registrable Domain is added to the seed Registrable Domains set before the predicate runs; in SEED_HOSTS, its Host is added to the seed Hosts set. Consequently a seed is always IN_SCOPE in those modes, whether supplied at startup [CFG-001] or injected at runtime [FR-006], and a seed can introduce a new domain or Host. PREFIX_LIST is fixed by [CFG-039]: a seed that matches no entry is OUT_OF_SCOPE and is rejected/recorded per [V-4] and [FR-006]. **Pre-existing-record carve-out:** injecting a seed whose identity already has a record sets `is_seed=true` and recomputes priority but does NOT re-evaluate scope or re-activate the record [FR-006] — a pre-existing ST-190/`OUT_OF_SCOPE` record keeps its verdict and state (its `is_seed` flag joins the scope set for *other* URLs); "always IN_SCOPE" governs the seed's own admission verdict at creation, not retention of a prior exclusion.

**Scope is evaluated before trap filters:** URLs failing the scope predicate ([DOC-06 §4]) are handled per [FR-004] and are not subject to trap filter (R-040) evaluation. Only IN_SCOPE URLs have trap filters applied per section 5.

## 5. Trap mitigation (pre-scheduling filters)

Applied to IN_SCOPE URLs in order; first match wins. Enqueue-time caps
([FR-005]) are evaluated **after** filters 1–4: a candidate failing both a
trap filter and a cap is recorded with the trap filter's reason code, not
`CAP_REACHED`:

1. **URL blocklist**: URL matches any [CFG-037] glob pattern → ST-190/`BLOCKLIST`.
2. **Param blocklist**: exclude URLs whose query contains a parameter name
   matching [CFG-029] patterns → ST-190/`TRAP_PARAM`. Parameter names are
   extracted by splitting the query string on `&`; a name is the substring
   before the first `=` of a token, or the whole token when it contains no `=`.
3. **Path budget**: per Host + path shape (each maximal digit run in the normalized path replaced by a single `N`; query string excluded), if the number of existing URL Records on that Host sharing the shape — each identity counted once, any state [R-042]; the candidate itself is not yet a record, since filters run before insertion [R-040] — is ≥ [CFG-030] → ST-190/`TRAP_PATH_BUDGET` (at most [CFG-030] non-excluded URLs may be admitted per shape per Host; the excluded ST-190/`TRAP_PATH_BUDGET` records themselves carry that shape and, as records on the Host in any state, also count toward the shape counter [R-042], so the total number of URL Records sharing a shape is unbounded — only admissions are capped). The shape-admission counter and the [CFG-005] global cap operate on disjoint ST-190 sets: the shape counter [R-042] includes ST-190 records as participants shape-sharing the Host, while the global cap [FR-005(1)(A)] explicitly excludes ST-190 audit records from the non-EXCLUDED count, reflecting that the path-shape guard limits admissions per-shape while the global cap is a system-wide resource bound excluding ST-190 records.
4. **Depth**: depth > [CFG-004] → ST-190/`DEPTH_LIMIT`. Seeds have depth 0.

- R-043: The glob language used by [CFG-037] (URL blocklist) and
  [CFG-029] (parameter blocklist) is defined as follows. A pattern is matched
  against the whole target string — the URL Identity for [CFG-037], the
  extracted parameter name for [CFG-029] — with both ends implicitly anchored,
  case-sensitively. `*` matches any sequence of characters, including the
  empty sequence; `?` matches exactly one character; `\` escapes the next
  character (`\*` and `\?` match literals; a trailing `\` matches a literal
  backslash). No other character is special: there are no character classes,
  alternation, or implicit wildcards. An empty pattern matches only the empty
  string.
- R-040: Filters MUST run before Frontier insertion so that trap categories (blocklist, param blocklist, path budget, depth limit) never consume fetch capacity for excluded URLs. URLs failing the scope predicate ([DOC-06 §4]) are handled per [FR-004] and are not subject to trap filter evaluation — only IN_SCOPE URLs proceed to trap filter assessment per section 5. OUT_OF_SCOPE URLs when [CFG-038]=false are dropped with no record; when [CFG-038]=true they receive an ST-190 record with the appropriate reason code.
- R-041: Excluded URLs keep records (state ST-190) so re-discovery is O(1) and
  auditable — except OUT_OF_SCOPE URLs when [CFG-038]=false, which are dropped
  with no record per [FR-004].
- R-042: Path-shape counters (filter 3) are maintained in memory and rebuilt
  at startup from URL Records via the `host_key` index [DOC-11 §1]; every
  record on the Host — including excluded ones — contributes its shape, so
  the rebuild is deterministic and re-discovery stays O(1).
