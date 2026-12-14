#!/usr/bin/env python3
"""Regression guards for the v1.47.0 review pass.

Four defects the v1.46.0 guards did not reach:

1. [README]'s AC band summary listed "Operations (AC-050–AC-182)" while
   AC-062 sits under Extraction & storage — the stated bands overlapped,
   so a reader could not tell which section owns AC-062. The band now
   excludes AC-062 explicitly (and extends to AC-183).
2. [R-000] defined topic documents as [DOC-06]–[DOC-17], excluding
   [DOC-18] — yet DOC-18's normative entries (e.g. the v1.44.0
   canonicalization of AC-173–AC-182) carry binding force. The range now
   carves DOC-18 in.
3. [R-132]'s loop check sat nowhere relative to the four [R-131] gates:
   a hop failing both a gate and the loop/cap check had no defined class.
   The gates now precede loop/cap/unacceptable-target, which precede the
   step-3 wait and step-4 re-read ([AC-183]).
4. [DOC-06 §4]'s PREFIX_LIST host comparison said "case-insensitively by
   effective port" but never stated that entry hosts are normalized
   (IDN punycode, IPv6 RFC 5952 with brackets) — a raw-string comparison
   would miss `[2001:0DB8::1]` and `münchen.de` entries.

Plus: [DOC-04]'s FR bands are now documented as never-issued gaps
(mirroring the AC/R-404 tombstones), so an implementer does not hunt for
"missing" FR-007..FR-009.

Paths resolve from __file__ so the suite runs from any cwd.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_readme_ac_bands_disjoint():
    """[README]'s Operations band must exclude AC-062 (Extraction &
    storage owns it) — the former AC-050–AC-182 range overlapped."""
    readme = _read("README.md")
    assert "Operations (AC-050–AC-183 except AC-062" in readme
    assert "Operations (AC-050–AC-182," not in readme


def test_r000_topic_range_includes_doc18():
    """[R-000] must carve [DOC-18]'s normative entries into the topic
    tier — the bare [DOC-06]–[DOC-17] range excluded them."""
    readme = _read("README.md")
    assert "plus [DOC-18]'s normative entries" in readme
    assert "([DOC-06]–[DOC-17]) overrides" not in readme


def test_r132_loop_cap_after_gates():
    """[R-132] and [DOC-09 §4] scope rule (2) must place loop/cap/
    unacceptable-target after the four gates, before the step-3 wait."""
    doc09 = _read("10-fetching-spec.md")
    assert "evaluated **after**" in doc09 and "the four [R-131] gates" in doc09
    assert "ERR-011` is the landing only when every gate" in doc09
    assert "sit between the gate sequence and the politeness-wait rule" in doc09
    assert "[AC-183]" in doc09


def test_fr_numbering_gaps_documented():
    """[DOC-04] must document the FR bands and that out-of-band numbers
    were never issued (mirroring the AC/R-404 tombstones)."""
    fr = _read("05-functional-requirements.md")
    assert "FR numbers are allocated in bands by area" in fr
    assert "never issued and MUST NOT be reused" in fr


def test_prefix_list_entry_host_normalized():
    """[DOC-06 §4] must state entry hosts are normalized like candidate
    identities (punycode, RFC 5952 IPv6 with brackets) before comparison."""
    doc06 = _read("07-url-model-and-normalization.md")
    assert "Entry hosts are normalized like candidate identities" in doc06
    assert "never a raw-string comparison" in doc06
    assert "[2001:0DB8::1]/foo" in doc06


def test_ac183_defined_and_mirrored():
    """AC-183 must exist in DOC-17 and carry a verify mirror section."""
    ac = _read("18-acceptance-criteria.md")
    verify = (ROOT / "verify_spec_test.md").read_text()
    assert "- AC-183:" in ac
    assert "## AC-183:" in verify


def main():
    test_readme_ac_bands_disjoint()
    test_r000_topic_range_includes_doc18()
    test_r132_loop_cap_after_gates()
    test_fr_numbering_gaps_documented()
    test_prefix_list_entry_host_normalized()
    test_ac183_defined_and_mirrored()
    print("v147 review guards: OK")


if __name__ == "__main__":
    sys.exit(main())
