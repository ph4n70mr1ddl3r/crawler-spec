#!/usr/bin/env python3
"""Regression guards for the v1.50.0 review pass.

Defects pinned here (consistency / unambiguity / correctness / completeness):

1. [R-111] assigned `next_allowed_fetch_at_mono = max(computed, now + RA)`
   — with [CFG-009]>1 a later dispatch can advance the window past this
   request's dispatch-anchored `computed`, so the bare assignment moved
   the window backward under that dispatch's spacing. The current window
   is now an operand.
2. [DOC-12 §1] ST-150 promotion asserted `attempts < [CFG-020]` "which
   always holds" — false after [CFG-020] is lowered between Runs; the
   else-branch lands ST-180 via the defensive edge.
3. [DOC-07 §1] ST-150 gloss blanket `attempts ≥ 1` ignored [R-062]-landed
   ST-150 records (attempts=0); now qualified, sweep covers them.
4. Deterministic jitter: `hash(url_identity, …)` was undefined (function,
   encoding, extraction) against the [NFR-006]/[V-3] reproducibility
   claim. The draw is pinned in [DOC-12 §4]; [V-3] numbers render per
   ECMAScript `Number::toString`.
5. [DOC-10]: [R-154] dedup keeper, meta_refresh first-parsable rule,
   serialization-cap truncation unit/minimality/token rules.
6. [DOC-09 §6]: FetchResult `validators`/`payload_size` absent values.
7. [DOC-11]: `urls.updated_at` writer (retention basis).
8. [DOC-06 §2] step 3: embedded-IPv4 IPv6 tails expand to hex fields.
9. Coverage: [AC-022] cites [FR-023] (not [FR-024]); [AC-189] pins
   [FR-012]; [AC-190] pins [NFR-008]/[009]/[010]; counts 183 defined /
   181 live (001–192).
10. Hygiene: README test count 59 + no dead verify_spec_test.md reference;
    [DOC-15] suspicious_hosts ever-flagged; two unterminated table rows
    closed (and test_table_cell_counts now sweeps every spec file).

Paths resolve from __file__ so the suite runs from any cwd.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_r111_window_monotonic():
    doc08 = _read("09-politeness-and-robots.md")
    assert "max(current next_allowed_fetch_at_mono(h), computed, now + 1000 × Retry-After)" in doc08
    assert "= max(computed, now + 1000 × Retry-After)`" not in doc08


def test_doc12_promotion_else_branch():
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "which always holds" not in doc12
    assert "lands ST-180 via the\n  defensive ST-150→ST-180 edge" in doc12 or \
        "defensive ST-150→ST-180 edge [DOC-07 §2] at promotion time" in doc12


def test_doc07_st150_gloss_qualified():
    doc07 = _read("08-url-lifecycle-state-machine.md")
    assert "attempts=0" in doc07
    assert "each already fetched at least once, with\n`attempts ≥ 1`" not in doc07


def test_jitter_draw_pinned_and_number_rendering():
    doc12 = _read("13-scheduling-and-recrawl.md")
    for frag in ("SHA-256(S)", "seed1 || 0x00 || seed2", "2·(v / 2⁶⁴) − 1",
                 "first 8\nbytes", "Deterministic jitter draw (normative)"):
        assert frag in doc12, frag
    for name in ("14-error-taxonomy-and-retry.md", "08-url-lifecycle-state-machine.md",
                 "15-configuration.md"):
        assert "hash(url_identity" not in _read(name), name
    cfg = _read("15-configuration.md")
    assert "ECMAScript `Number::toString` rendering" in cfg
    assert "shortest round-trip decimal form (integers without a decimal point)" not in cfg


def test_doc10_extraction_determinism():
    doc10 = _read("11-parsing-and-extraction.md")
    assert "**first occurrence in\n  document order** is kept" in doc10 or \
        "first occurrence in\ndocument order" in doc10 or "document order** is kept" in doc10
    assert "first directive with a parsable `url=`" in doc10
    assert "Truncation is **minimal**" in doc10
    assert "drops whole comma-joined tokens" in doc10
    assert "code points for strings" in doc10


def test_fetchresult_absent_values():
    doc09 = _read("10-fetching-spec.md")
    assert '"validators": {"etag": "...|null", "last_modified": "...|null"}' in doc09
    assert "0 whenever no payload was stored" in doc09
    assert '// 0 when no payload was received' not in doc09


def test_updated_at_writer():
    doc11 = _read("12-storage-model.md")
    row = [ln for ln in doc11.splitlines() if "updated_at        TEXT NOT NULL," in ln][0]
    assert "EVERY write to this row" in row
    assert "retention basis when last_seen_at is NULL" in row


def test_ipv6_embedded_tail_expands():
    doc06 = _read("07-url-model-and-normalization.md")
    assert "embedded dotted-quad IPv4 tail" in doc06
    assert "never\n   retained in a canonical identity" in doc06 or \
        "never retained in a canonical identity" in doc06


def test_coverage_criteria():
    ac = _read("18-acceptance-criteria.md")
    assert "ERR-007 recorded [FR-023]" in ac
    assert "ERR-007 recorded [FR-024]" not in ac
    assert "SHA-256 of decoded bytes [FR-024]" in ac
    m189 = ac.split("- AC-189:")[1].split("- AC-190:")[0]
    assert "[FR-012]" in m189
    m190 = ac.split("- AC-190:")[1]
    for n in ("[NFR-008]", "[NFR-009]", "[NFR-010]"):
        assert n in m190, n
    assert "all 183 defined criteria (001–192 minus" in ac
    assert "all 181 defined criteria (001–190 minus" not in ac


def test_readme_hygiene_and_suspicious_gauge():
    readme = _read("README.md")
    assert "(59 files;" in readme
    assert "66 files" not in readme
    assert "verify_spec_test.md" not in readme.split("## Document map")[0]
    assert "AC-050–AC-192 except AC-062" in readme
    obs = _read("16-observability.md")
    row = [ln for ln in obs.splitlines() if ln.startswith("| suspicious_hosts")][0]
    assert "ever flagged" in row


def test_no_unterminated_table_rows():
    for p in sorted(SPEC.glob("*.md")):
        for i, ln in enumerate(p.read_text().splitlines(), 1):
            if ln.startswith("|"):
                assert ln.rstrip().endswith("|"), f"{p.name}:{i}: {ln[:80]}"


def main():
    test_r111_window_monotonic()
    test_doc12_promotion_else_branch()
    test_doc07_st150_gloss_qualified()
    test_jitter_draw_pinned_and_number_rendering()
    test_doc10_extraction_determinism()
    test_fetchresult_absent_values()
    test_updated_at_writer()
    test_ipv6_embedded_tail_expands()
    test_coverage_criteria()
    test_readme_hygiene_and_suspicious_gauge()
    test_no_unterminated_table_rows()
    print("v150 review guards: OK")


if __name__ == "__main__":
    sys.exit(main())
