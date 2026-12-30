#!/usr/bin/env python3
"""Regression guards for the v1.55.0 review pass.

Defects pinned here (consistency / unambiguity / correctness / completeness):

1. [DOC-09 §5] [R-141] compared Content-Length against the received body on a
   304: RFC 9110 §8.6 permits a 304 Content-Length describing the selected
   representation, so every validator-carrying 304 incremented
   content_length_mismatch_total. 304 is now exempt ([DOC-15 §1] row too).
   [AC-205] pins it.
2. [DOC-09 §3] [R-133] / [DOC-13 §1] ERR-011 / [AC-056(b)] recorded the
   resolved-URL-string fallback for an unacceptable userinfo target verbatim
   into redirect_chain, contradicting [R-002]/[R-320] ("credentials MUST
   never be logged or stored"). The userinfo component is now stripped.
   [AC-206] pins it.
3. [DOC-06 §2] step 4 did not canonicalize a retained non-default port's
   decimal text (:0444 vs :444), splitting one resource across identities.
   [AC-207] pins the canonical-decimal rule.
4. [DOC-06 §2] step 8 left an empty query (trailing "?") undefined; it is
   now removed from the identity. [AC-208] pins it.
5. [DOC-07 §4] [R-062] / [AC-061(b)] said "no ST-150 record ever holds
   attempts >= [CFG-020]" — false when [CFG-020] is lowered between Runs
   [DOC-12 §1]. Scoped to the landings the upsert rule produces.
   [AC-209] pins it.
6. [DOC-14] CFG-021 row described only no-store re-admission; [FR-051]
   re-admits any rediscovered ST-140 record when enabled. [AC-210] pins it.
7. [DOC-11 §1] pages PK comment claimed "fetched at most once per attempt
   cycle" and named only a rediscovery refresh among same-run upserts;
   rewrote for the pages row and all same-run upsert paths ([AC-211]).
8. /robots.txt exemption scope drift: [DOC-08] §3(a) is initial-fetch only,
   yet [FR-011(d)] / [FR-030] / [DOC-12 §3] / [AC-192] said "a fetch"; the
   recrawl re-check gates and [R-054] has no applicable verdict on the
   exempt fetch. [AC-212] pins it.
9. [DOC-16 §2] [R-402] / ERR-004 / [DOC-08 §2.2] claimed a source URL Record
   ST-180 landing for a robots-exchange hop SSRF block (impossible — no URL
   Record) and never stated the suspicious flag. [AC-213] pins the carve-out.
10. [DOC-16 §3] caps-table payload-size/header-size rows omitted the
    robots.txt truncation/deferral carve-outs. [AC-214] pins both rows.
11. [DOC-14] CFG-001 row omitted [CFG-029] from the seed trap-filter list
    and cited [FR-004] for trap-filter ST-190 reasons. [AC-215] pins it.
12. [AC-125] cited [DOC-06 §2] step 3 for the path-shape counter (it is
    §5 filter 3 / [R-042]); SUMMARY.md said "32 error classes
    (ERR-001→ERR-019)" (19 classes); DOC-07 §2's ST-150 edge parenthetical
    called itself both "defensive" and "live, not defensive" and left an
    open parenthesis.
13. Coverage/counts: 206 defined / 204 live (001–215); README 63 files and
    band AC-050–AC-215; all docs 1.55.0.

Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def _norm(text):
    return " ".join(text.split())


def test_r141_content_length_304_exempt():
    doc09 = _read("10-fetching-spec.md")
    assert "A `304` response is **exempt** from that comparison" in doc09
    assert "RFC 9110 §8.6" in doc09
    assert "no mismatch is counted on a `304`" in doc09
    obs = _read("16-observability.md")
    row = next(ln for ln in obs.splitlines()
               if ln.startswith("| content_length_mismatch_total"))
    assert "a `304` response is exempt" in row
    assert "never counted as a mismatch [R-141]" in row


def test_r133_userinfo_stripped_from_redirect_chain():
    doc09 = _read("10-fetching-spec.md")
    assert "resolved absolute URL *string* is recorded in its place" in doc09
    assert "any userinfo component in such a recorded string is stripped per [R-320]" in doc09
    assert "is recorded as `https://host/x`" in doc09
    doc13 = _read("14-error-taxonomy-and-retry.md")
    row = next(ln for ln in doc13.splitlines() if ln.startswith("| ERR-011"))
    assert "with any userinfo component stripped per [R-320]" in row
    sec = _read("17-security-and-abuse-prevention.md")
    assert "resolved-URL-string fallback recorded in `redirect_chain`" in sec
    ac = _read("18-acceptance-criteria.md")
    m = re.search(r"^- AC-056:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m and "userinfo component stripped per [R-320]" in m.group(0)


def test_doc06_step4_retained_port_canonical_decimal():
    doc06 = _read("07-url-model-and-normalization.md")
    assert "rendered in canonical" in doc06
    assert "decimal form — leading zeros stripped by the same numeric parse" in doc06
    assert "`https://h:0444/` normalizes to `https://h:444/`" in doc06
    assert "shares one identity" in doc06


def test_doc06_step8_empty_query_removed():
    doc06 = _norm(_read("07-url-model-and-normalization.md"))
    assert "An empty query — a trailing `?` with no query characters after it — is removed" in doc06
    assert "`https://example.com/p?` normalizes to `https://example.com/p`" in doc06
    assert "carries a `?query` suffix only when the query is non-empty" in doc06


def test_r062_st150_invariant_scoped():
    doc07 = _norm(_read("08-url-lifecycle-state-machine.md"))
    assert "no ST-150 record ever holds" not in doc07
    assert "no ST-150 landing this rule produces holds `attempts` ≥ [CFG-020] or a NULL timer" in doc07
    assert "preserving within a Run the invariant asserted by [DOC-12 §1]" in doc07
    assert "lowered between Runs is handled by the promotion-time ST-150→ST-180 edge" in doc07
    ac = _read("18-acceptance-criteria.md")
    m = re.search(r"^- AC-061:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m
    b = m.group(0)
    assert "no ST-150 landing the upsert makes holds `attempts` ≥ [CFG-020]" in b
    assert "between-Run [CFG-020]-lowering case is handled at promotion" in b


def test_cfg021_general_rediscovery_refresh():
    cfg = _read("15-configuration.md")
    row = next(ln for ln in cfg.splitlines() if ln.startswith("| CFG-021"))
    assert "rediscovery of an ST-140 URL Record re-admits it to ST-100" in row
    assert "including a no-store record suppressed by the one-shot rule" in row
    assert "when disabled, rediscovery updates `last_seen_at` only" in row


def test_doc11_pages_pk_comment_all_same_run_upserts():
    doc11 = _read("12-storage-model.md")
    assert "fetched at most once per attempt cycle" not in doc11
    assert "produces at most one pages row per attempt cycle" in doc11
    assert "a recrawl-due promotion [FR-050]" in doc11
    assert "an operator DEAD reset [DOC-13 §4]" in doc11
    assert "a redirect final-target completion" in doc11
    assert "UPSERTS (replaces)" in doc11


def test_robots_txt_exemption_initial_fetch_scope():
    doc08 = _norm(_read("09-politeness-and-robots.md"))
    assert "this exemption applies at (a) only" in doc08
    assert "a recrawl eligibility re-check under (c) is gated" in doc08
    assert "the [R-054] send-time re-check has no applicable verdict and does not abort it" in doc08
    fr = _read("05-functional-requirements.md")
    fr011 = next(ln for ln in fr.splitlines() if ln.startswith("- FR-011:")) + \
        next(ln for ln in fr.splitlines() if ln.strip().startswith("(c) monotonic now"))
    assert "does not apply to an **initial** fetch whose normalized path is exactly `/robots.txt`" in fr011
    assert "a recrawl of such a URL is gated under [DOC-08] §3(c)" in fr011
    assert "never to a redirect hop target" in fr011
    fr030 = next(ln for ln in fr.splitlines() if ln.startswith("- FR-030:"))
    assert "except an initial fetch whose normalized path is exactly `/robots.txt`" in fr030
    assert "the [R-054] send-time re-check has no applicable verdict to change" in fr030
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "an initial fetch only; a recrawl of that URL is" in doc12
    ac = _read("18-acceptance-criteria.md")
    m192 = re.search(r"^- AC-192:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m192 and "an **initial** fetch whose normalized path is exactly `/robots.txt`" in m192.group(0)
    assert "recrawl eligibility re-check" in m192.group(0)


def test_r402_robots_exchange_hop_ssrf():
    sec = _read("17-security-and-abuse-prevention.md")
    assert "For a robots.txt exchange [DOC-08 §2.2] there is no URL Record and hence no ST-180 landing" in sec
    assert "while the referring Host is still flagged `suspicious=true`" in sec
    assert "an initial-hop block flags no Host" in sec
    doc08 = _norm(_read("09-politeness-and-robots.md"))
    assert "When the SSRF/egress refusal is on a redirect hop" in doc08
    assert "is flagged `suspicious=true` per [R-402]" in doc08
    doc13 = _read("14-error-taxonomy-and-retry.md")
    row = next(ln for ln in doc13.splitlines() if ln.startswith("| ERR-004"))
    assert "a hop block also flags the referring Host `suspicious=true`" in row


def test_doc16_caps_table_robots_carveouts():
    sec = _read("17-security-and-abuse-prevention.md")
    assert ("| payload size | [CFG-016] | abort mid-stream, discard partial [FR-023]; "
            "a robots.txt body over the cap is truncated to min([CFG-016], 500 KiB) "
            "and processed, never ERR-007 (no FetchResult or URL landing) [DOC-08 §2.2] |") in sec
    assert ("| header size | 64 KiB fixed | reject beyond, ERR-016 [DOC-09 §4]; "
            "a robots.txt exchange failing here is UNKNOWN/deferral with no FetchResult "
            "or URL landing [DOC-08 §2.3] |") in sec


def test_cfg001_seed_trap_filters():
    cfg = _read("15-configuration.md")
    row = next(ln for ln in cfg.splitlines() if ln.startswith("| CFG-001"))
    assert "[CFG-029] param blocklist" in row
    assert "recording ST-190 reasons per [DOC-06 §5]/[FR-003]/[FR-005]" in row
    assert "a config seed is never recorded ST-190/`OUT_OF_SCOPE`" in row


def test_ac125_citation_and_summary_error_classes():
    ac = _read("18-acceptance-criteria.md")
    assert "The [DOC-06 §5] filter-3 path-shape counter rebuild" in ac
    assert "[DOC-06 §2] step-3 path-shape" not in ac
    summary = (ROOT / "SUMMARY.md").read_text()
    assert "All 19 error classes (ERR-001→ERR-019)" in summary
    assert "32 error classes" not in summary


def test_ac205_215_and_counts_and_versions():
    ac = _read("18-acceptance-criteria.md")
    for n in range(205, 216):
        assert re.search(rf"^- AC-{n}:", ac, re.M), f"AC-{n} missing"
    assert "AC-205–AC-215 were added in v1.55.0" in ac
    defined = re.findall(r"^- AC-\d+:", ac, re.M)
    assert len(defined) == 206, f"expected 206 defined criteria, found {len(defined)}"
    assert "all 206 defined criteria (001–215 minus the nine retired-and-absent numbers" in ac
    live = [m.group(1) for m in re.finditer(r"^- (AC-\d+):", ac, re.M)
            if m.group(1) not in ("AC-165", "AC-078")]
    assert len(live) == 204, f"expected 204 live ACs, found {len(live)}"
    for p in sorted(SPEC.glob("*.md")):
        assert "version: 1.55.0" in p.read_text(), p.name
    readme = _read("README.md")
    assert "(63 files;" in readme
    assert "AC-050–AC-215 except AC-062" in readme
    assert "## 1.55.0 — 2026-12-30" in _read("19-changelog.md")
    summary = (ROOT / "SUMMARY.md").read_text()
    assert "206 defined criteria" in summary
    assert "all 182 guard tests pass" in summary
    assert "37-39, 44-49, 78, 165" not in summary


def main():
    test_r141_content_length_304_exempt()
    test_r133_userinfo_stripped_from_redirect_chain()
    test_doc06_step4_retained_port_canonical_decimal()
    test_doc06_step8_empty_query_removed()
    test_r062_st150_invariant_scoped()
    test_cfg021_general_rediscovery_refresh()
    test_doc11_pages_pk_comment_all_same_run_upserts()
    test_robots_txt_exemption_initial_fetch_scope()
    test_r402_robots_exchange_hop_ssrf()
    test_doc16_caps_table_robots_carveouts()
    test_cfg001_seed_trap_filters()
    test_ac125_citation_and_summary_error_classes()
    test_ac205_215_and_counts_and_versions()
    print("PASS: v1.55.0 review guards")


if __name__ == "__main__":
    main()
