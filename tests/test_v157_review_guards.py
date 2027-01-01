#!/usr/bin/env python3
"""Regression guards for the v1.57.0 review pass.

Defects pinned here (consistency / unambiguity / correctness / completeness /
efficiency / effectiveness):

1. [DOC-08 §2.3], [DOC-02] DEC-007 and [AC-110] said "No page fetches to that
   Host while deferred" without the initial exact-path /robots.txt exemption
   of [DOC-08 §3(a)], [FR-011(d)] and [FR-030]. [AC-226] pins it.
2. [DOC-08 §2.3]'s 2xx bullet pointed a Content-Encoding decode failure at
   "the next bullet ⇒ UNKNOWN" — the next bullet is 4xx allow-all; the
   UNKNOWN verdict lives in the later 5xx/network-error bullet. [AC-227] pins it.
3. [AC-186] attributed [CFG-024] to host-level dynamic backoff, which has no
   jitter [DOC-08 §4]. [AC-228] pins it.
4. [DOC-12 §3]'s normative dispatch-loop pseudocode omitted the due-time
   promotions [DOC-12 §1], the [R-103] sweep and the [R-212] global-unit
   check, and mislabeled gate (b) as per-Host. [AC-229] pins it.
5. [DOC-11 §1] urls.last_error_class narrowed the RETRYABLE-upsert ST-150
   class to "onto a pre-existing record", omitting newly created targets
   [R-062], [DOC-07 §2]. [AC-230] pins it.
6. [DOC-16 §3]'s "URLs per page" caps row claimed "every candidate is
   extracted and recorded" beside the 1000-entry outlinks cap [DOC-10 §3].
   [AC-231] pins it.
7. [DOC-08 §2.3] [R-103] and [AC-027]'s "are excluded by the next evaluation"
   was ambiguous (one-shot vs continuous sweep; "excluded from" vs "moved to
   ST-190"). [AC-232] pins it.
8. [DOC-15 §1] robots_queries_total did not state what it counts; pinned to
   one increment per committed robots acquisition verdict [AC-233].
9. Hygiene: [DOC-08 §2.3] 2xx parse citation, 1xx interim stream wording,
   [DOC-12 §3] selection-time UNKNOWN citation, [DOC-07 §2] typo.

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


def _ac(ac_id):
    ac = _read("18-acceptance-criteria.md")
    m = re.search(rf"^- {ac_id}:.*?(?=^- AC-\d+:|\Z)", ac, re.M | re.S)
    assert m, f"{ac_id} not found"
    return _norm(m.group(0))


def test_doc08_deferral_no_page_fetches_carveout():
    doc08 = _norm(_read("09-politeness-and-robots.md"))
    assert ("No page fetches to that Host\n     while deferred [DEC-007] — **except** an initial fetch whose normalized" in
            _read("09-politeness-and-robots.md"))
    assert "which §3(a),\n     [FR-011(d)] and [FR-030] implicitly allow even while the Host is INITIAL" in _read("09-politeness-and-robots.md")
    assert "a recrawl eligibility re-check under §3(c)" in doc08
    dec = _norm(_read("03-design-decisions.md"))
    assert "no page fetches, **except** the initial `/robots.txt` exact-path exemption of [DOC-08 §3(a)], [FR-011(d)] and [FR-030]" in dec
    a110 = _ac("AC-110")
    assert "except the initial exact-path `/robots.txt` fetch exempted by [DOC-08 §3(a)]/[FR-011(d)]/[AC-226]" in a110
    assert "other than the exempt initial `/robots.txt` fetch [AC-226]" in a110


def test_doc08_2xx_decode_failure_bullet_pointer():
    doc08 = _norm(_read("09-politeness-and-robots.md"))
    assert ("body-decode\n     failure handled by the later `5xx` / network-error / body-decode-failure\n     bullet ⇒ UNKNOWN and Host deferral" in
            _read("09-politeness-and-robots.md"))
    assert "NOT by the `4xx` allow-all bullet" in doc08
    assert "handled by the next bullet ⇒ UNKNOWN" not in doc08
    assert "Parsing is error-tolerant (RFC 9309 §2.2.2;" in _read("09-politeness-and-robots.md")


def test_ac186_cfg024_not_host_level():
    a186 = _ac("AC-186")
    assert "parameterised by [CFG-022]/[CFG-023] (capped by [CFG-035]), with **no [CFG-024] jitter**" in a186
    assert "while per-URL retry backoff is parameterised by [CFG-022]/[CFG-023]/[CFG-024]" in a186
    assert "applies [CFG-024] jitter to host-level dynamic backoff" in a186
    assert "Host-level dynamic backoff is gated by [CFG-011] and parameterised by [CFG-022]/[CFG-023]/[CFG-024] [DOC-08 §4]" not in a186


def test_doc12_dispatch_pseudocode_completeness():
    doc12 = _read("13-scheduling-and-recrawl.md")
    block = doc12.split("## 3. Dispatch loop (normative pseudocode)", 1)[1].split("```", 2)[1]
    assert "perform due-time promotions [DOC-12 §1]" in block
    assert "perform robots-unknown timeout sweep [R-103]" in block
    assert "if global-unit pool is full at commit time:    // [R-212]" in block
    assert "(a) per-Host inflight < [CFG-009]" in block
    assert "(b) global inflight < [CFG-010] is the global-unit" in block
    assert "a–c are per-Host gates" not in block
    assert "from candidacy until the verdict changes ([FR-030], [R-103], [R-105];" in doc12


def test_doc11_last_error_class_upsert_created_target():
    doc11 = _norm(_read("12-storage-model.md"))
    assert ("last_error_class TEXT NULL, -- error class of the outcome that entered ST-180 [DOC-13 §3], "
            "or of a RETRYABLE outcome that landed ST-150 via a redirect-chain upsert [R-062] — on either a "
            "newly created target record or a pre-existing one [AC-061(a)], [AC-061(d)], [AC-084], [AC-089], [AC-230]") in doc11
    assert "landed ST-150 via a redirect-chain upsert onto a pre-existing record" not in doc11


def test_doc16_caps_row_extraction_vs_outlinks():
    cfg = _read("17-security-and-abuse-prevention.md")
    row = next(ln for ln in cfg.splitlines() if ln.startswith("| URLs per page |"))
    assert "extraction itself is uncapped — every candidate is extracted, but the recorded `outlinks` artifact list is capped at 1000/page" in row
    assert "every candidate is extracted and recorded" not in row
    assert "1000 proceeding to ingestion" in row


def test_r103_continuous_sweep_unambiguous():
    doc08 = _norm(_read("09-politeness-and-robots.md"))
    assert "the sweep is not a one-shot pass at the\n  threshold expiry" in _read("09-politeness-and-robots.md")
    assert "every gated ST-100/ST-150 record on the Host is moved to\n  ST-190/`ROBOTS_UNKNOWN_TIMEOUT`" in _read("09-politeness-and-robots.md")
    assert "are excluded by the next evaluation, not only those already gated at the" not in doc08
    a027 = _ac("AC-027")
    assert "the sweep is not a one-shot pass at the threshold expiry" in a027
    assert "are moved to ST-190/`ROBOTS_UNKNOWN_TIMEOUT` by the next sweep evaluation" in a027
    assert "excluded by the next sweep evaluation [R-103];" not in a027


def test_doc15_robots_queries_total_counting_unit():
    doc15 = _read("16-observability.md")
    row = next(ln for ln in doc15.splitlines() if ln.startswith("| robots_queries_total |"))
    assert "one increment per committed robots.txt acquisition verdict (exchange outcome)" in row
    assert "It counts exchanges, **not** individual gate queries" in row
    assert "and never page fetches" in row


def test_doc08_interim_1xx_and_doc07_typo():
    doc08 = _read("09-politeness-and-robots.md")
    assert "an interim-only `1xx` stream with no final status before the" in doc08
    assert "followable redirect (`1xx`, or a `3xx`" not in doc08
    doc07 = _read("08-url-lifecycle-state-machine.md")
    assert "next_attempt_mono := NULL); the `once_retried_classes`" in doc07
    assert "next_attempt_mono := NULL); The `once_retried_classes`" not in doc07


def test_ac226_233_and_counts_and_versions():
    ac = _read("18-acceptance-criteria.md")
    for n in range(226, 234):
        assert re.search(rf"^- AC-{n}:", ac, re.M), f"AC-{n} missing"
    assert "AC-226–AC-233 were added in v1.57.0" in ac
    defined = re.findall(r"^- AC-\d+:", ac, re.M)
    assert len(defined) == 224, f"expected 224 defined criteria, found {len(defined)}"
    assert "all 224 defined criteria (001–233 minus the nine retired-and-absent numbers" in ac
    live = [m.group(1) for m in re.finditer(r"^- (AC-\d+):", ac, re.M)
            if m.group(1) not in ("AC-165", "AC-078")]
    assert len(live) == 222, f"expected 222 live ACs, found {len(live)}"
    for p in sorted(SPEC.glob("*.md")):
        assert "version: 1.58.0" in p.read_text(), p.name
    readme = _read("README.md")
    assert "(66 files;" in readme
    assert "AC-050–AC-233 except AC-062" in readme
    assert "## 1.57.0 — 2026-12-31" in _read("19-changelog.md")
    summary = (ROOT / "SUMMARY.md").read_text()
    assert "224 defined criteria" in summary
    assert "all 212 guard tests pass" in summary


def main():
    test_doc08_deferral_no_page_fetches_carveout()
    test_doc08_2xx_decode_failure_bullet_pointer()
    test_ac186_cfg024_not_host_level()
    test_doc12_dispatch_pseudocode_completeness()
    test_doc11_last_error_class_upsert_created_target()
    test_doc16_caps_row_extraction_vs_outlinks()
    test_r103_continuous_sweep_unambiguous()
    test_doc15_robots_queries_total_counting_unit()
    test_doc08_interim_1xx_and_doc07_typo()
    test_ac226_233_and_counts_and_versions()
    print("PASS: v1.57.0 review guards")


if __name__ == "__main__":
    main()
