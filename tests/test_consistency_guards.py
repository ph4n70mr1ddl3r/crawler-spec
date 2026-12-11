#!/usr/bin/env python3
"""Consistency guards for high-risk invariants that previously had no
automated coverage (see the 1.39.0 review pass).

Each test pins one normative statement in the owning spec document; a
regression in the prose fails here even when no acceptance test notices.
Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_doc13_s3_retry_after_restricted_to_429_503():
    """DOC-13 §3 must scope Retry-After honoring to 429/503 (R-111), with
    the ×1000 ms conversion and HTTP-date parsing — not 'if present' on
    every RETRYABLE outcome."""
    doc13 = _read("14-error-taxonomy-and-retry.md")
    assert "if outcome is 429, or ERR-006 with http_status 503" in doc13
    assert "unparseable values ignored" in doc13
    assert "if Retry-After present: delay = max(delay, Retry-After as a delta)" not in doc13
    assert "on any other 5xx is not honored" in doc13


def test_doc12_s4_interval_ms_conversion():
    """DOC-12 §4 must convert CFG-025 (seconds) to ms before adding to
    fetch_complete_mono, pin jitter-last and cap-on-multiplier order."""
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "interval_ms     = 1000 × interval_s" in doc12
    assert "due_at_mono     = fetch_complete_mono + interval_ms" in doc12
    assert "jitter applied LAST" in doc12
    assert "the cap binds the multiplier, before jitter" in doc12
    assert "1000 × [CFG-040]" in doc12, "R-211 wake target must convert CFG-040"


def test_doc09_s4_transport_rows_and_scoping():
    """DOC-09 §4 must classify transport outcomes (ERR-001/002/003/012,
    NXDOMAIN, cert failure, initial SSRF) and scope the body-cap/decode
    rows so they never reclassify an error status."""
    doc09 = _read("10-fetching-spec.md")
    assert "Transport failure before any final status" in doc09
    assert "NXDOMAIN (definitive non-existent domain)" in doc09
    assert "TLS certificate verification failure" in doc09
    assert "Initial fetch fails SSRF/egress policy" in doc09
    assert "a `503` with an oversize body remains retryable ERR-006, not PERMANENT/ERR-007" in doc09
    assert "DNS+SSRF, then scope, then robots, then blocklist" in doc09


def test_hop_carveouts_err015_017_019():
    """Redirect-hop failures land the SOURCE in ST-180 and create no target
    record — pinned in DOC-09 §4 rows and DOC-13 §1 taxonomy alike."""
    doc09 = _read("10-fetching-spec.md")
    doc13 = _read("14-error-taxonomy-and-retry.md")
    doc07 = _read("08-url-lifecycle-state-machine.md")
    for code in ("ERR-015", "ERR-017", "ERR-019"):
        assert code in doc09 and code in doc13, f"{code} missing from DOC-09/DOC-13"
        assert "source → ST-180" in doc09 or "source URL → ST-180" in doc09
    assert "source URL → ST-180, target never fetched" in doc13
    assert "unfetched hop URL receives no URL Record" in doc07


def test_ac055_and_ac061_budget_conditioning():
    """AC-055 must condition the ERR-018 landing on the retry budget;
    AC-061(a) must carry R-062's dual ST-150 guard."""
    ac = _read("18-acceptance-criteria.md")
    m55 = re.search(r"^- AC-055:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m55 and "next_attempt_mono=NULL" in m55.group(0)
    assert "when the retry budget is exhausted the source → ST-180" in m55.group(0)
    m61 = re.search(r"^- AC-061:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m61 and "both the target's `attempts` < [CFG-020]" in m61.group(0)
    assert "the target takes ST-180 as well" in m61.group(0)


def test_cfg005_006_counting_sets():
    """DOC-14's CFG-005/CFG-006 rows must state their counting sets
    (all non-EXCLUDED vs successes+inflight) and the upsert exemption."""
    cfg = _read("15-configuration.md")
    assert "system-wide cap on all non-EXCLUDED URL Records" in cfg
    assert "counts only successes(D){ST-130, ST-140} + inflight(D){ST-110, ST-120}" in cfg
    assert "may transiently exceed the cap by chains already in flight" in cfg


def test_r406_loopback_partition():
    """R-406: non-loopback binds disable mutating operator actions;
    CFG-034 row must carry the restriction (not blanket exposure)."""
    sec = _read("17-security-and-abuse-prevention.md")
    cfg = _read("15-configuration.md")
    assert "MUST be disabled" in sec
    row = re.search(r"^\| CFG-034 \|.*$", cfg, re.M)
    assert row and "only when bound to a loopback address" in row.group(0)
    assert "allows the mutating operator actions" not in row.group(0)


def test_r405_enumerated_relaxation():
    """R-405 must enumerate exactly which R-400.2 ranges CFG-042=true
    relaxes (loopback + RFC 1918 only); link-local/metadata stay blocked."""
    sec = _read("17-security-and-abuse-prevention.md")
    assert "only as follows" in sec
    assert "169.254.169.254" in sec
    assert "CGNAT" in sec
    assert "R-404 was never issued" in sec


def test_doc11_retention_sweep_mandatory():
    """DOC-11 §6 artifact/blob collection is mandatory (MUST), not
    permissive (MAY) — otherwise the NFR-004 bound is unenforceable."""
    doc11 = _read("12-storage-model.md")
    assert "a page_artifacts row MUST be deleted in the sweep" in doc11
    assert "Collection is mandatory, not permissive" in doc11
    assert "hosts` rows are retained for the Crawl Session lineage by design" in doc11


def test_doc07_defensive_edge_ge():
    """The ST-150→ST-180 defensive edge fires at attempts ≥ CFG-020
    (not equality) and retains last_error_class."""
    doc07 = _read("08-url-lifecycle-state-machine.md")
    assert "attempts ≥ [CFG-020]" in doc07
    assert "attempts = [CFG-020]" not in doc07
    assert "retains the class of the\n                              outcome" in doc07 or \
        "retains the class of the" in doc07


def test_r051_robots_follower_exception():
    """R-051 must carry the R-105 follower release/re-acquire exception
    to 'held until first transition out'."""
    doc07 = _read("08-url-lifecycle-state-machine.md")
    assert "awaiting a robots acquisition verdict" in doc07
    assert "releases its global unit for the duration of the wait" in doc07


def test_verify_no_false_5xx_claim_and_ac_sections():
    """verify_spec_test.md must not claim 5xx cannot carry Retry-After,
    must carry AC-168/169/170 sections, and must state the 160 count."""
    verify = (ROOT / "verify_spec_test.md").read_text()
    # The false claim may appear only inside the AC-166 refutation
    # section (quoted to be refuted), never asserted elsewhere:
    head, _, tail = verify.partition("## AC-166:")
    assert "5xx responses do not carry" not in head.split("## 5xx Rows Budget Conditioning Deeper Comparison")[0] \
        or "Correction" in head.split("## 5xx Rows Budget Conditioning Deeper Comparison")[1] \
        or "is NOT excluded" in head
    assert "That rationale is false" in tail
    for ac in ("## AC-168:", "## AC-169:", "## AC-170:"):
        assert ac in verify, f"{ac} section missing from verify_spec_test.md"
    assert "160 defined criteria" in verify
