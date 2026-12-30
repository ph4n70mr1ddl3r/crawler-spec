#!/usr/bin/env python3
"""Regression guards for the v1.52.0 review pass.

Defects pinned here (consistency / unambiguity / correctness):

1. [DOC-08 §4] EffectiveDelay pseudocode comment was spliced: the
   NULL-crawl_delay clause ended "... floor governs" immediately
   followed by the fragment "would under-wait (5 ≠ 5000)" whose
   subject sat lines above. The comment now reads as two complete
   sentences.
2. [DOC-15 §1] `urls_discovered_total` cell stated the
   excluded/dropped disjointness sentence twice and carried a stray
   "[AC-098].;". The duplicate is gone; punctuation is clean.
3. [AC-138](b) restated the [R-112]/[T-2] attribution rule with
   "the source Host when no response arrived" instead of "the
   requesting Host" — divergent for multi-hop timeouts. Aligned;
   [AC-193] pins the partition.
4. [NFR-002]'s "selection already implies due-and-gated" parenthetical
   contradicted [DOC-12 §3] (gate (e) is evaluated after selection).
5. [CFG-027] row's "referenced content blobs are retained" omitted
   [DOC-11 §6]'s mandatory same-sweep collection; [AC-194] pins it.
6. [DOC-11 §1] `pages` PK comment's "at most once per recrawl cycle"
   lacked the same-run rediscovery-refresh qualifier.
7. Coverage: [AC-193]/[AC-194] added; counts 206 defined / 204 live
   (001–215).

Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_doc08_s4_comment_unspliced():
    doc08 = _read("09-politeness-and-robots.md")
    assert "// [CFG-007] floor governs.\n" in doc08
    assert "// would under-wait (5 ≠ 5000)" not in doc08
    assert "would under-wait 1000×" in doc08


def test_doc15_disjoint_sentence_once_and_no_stray_punct():
    doc15 = _read("16-observability.md")
    assert doc15.count("`excluded` and `dropped` are disjoint buckets") == 1
    assert "[AC-098].;" not in doc15


def test_ac138b_attribution_requesting_host():
    ac = _read("18-acceptance-criteria.md")
    m138 = ac.split("- AC-138:")[1].split("- AC-139:")[0]
    assert "or the requesting Host when no response arrived (a timeout)" in m138
    assert "or the source Host when no response arrived" not in m138


def test_nfr002_selection_parenthetical():
    doc05 = _read("06-nonfunctional-requirements.md")
    assert "selection already implies due-and-gated" not in doc05
    row = next(ln for ln in doc05.splitlines() if ln.startswith("| NFR-002"))
    assert "including gate (e) evaluation" in row


def test_cfg027_row_carries_collection_contract():
    doc14 = _read("15-configuration.md")
    row = next(ln for ln in doc14.splitlines() if ln.startswith("| CFG-027"))
    assert "left unreferenced by those deletions are collected in the same sweep" in row
    assert "referenced content blobs are retained" not in row


def test_doc11_pages_pk_comment_attempt_cycle():
    doc11 = _read("12-storage-model.md")
    assert "produces at most one pages row per attempt cycle" in doc11
    assert "fetched at most once per attempt cycle" not in doc11
    assert "fetched at most once per recrawl cycle" not in doc11


def test_ac193_ac194_and_counts():
    ac = _read("18-acceptance-criteria.md")
    m193 = ac.split("- AC-193:")[1].split("- AC-194:")[0]
    assert "requesting" in m193 and "[R-112]" in m193
    m194 = ac.split("- AC-194:")[1]
    assert "[CFG-027]" in m194 and "collected in the same sweep" in m194
    assert "all 206 defined criteria (001–215 minus" in ac
    assert "all 183 defined criteria (001–192 minus" not in ac
    live = [m.group(1) for m in re.finditer(r"^- (AC-\d+):", ac, re.M)
            if m.group(1) not in ("AC-165", "AC-078")]
    assert len(live) == 204, f"expected 204 live ACs, found {len(live)}"


def test_versions_and_readme():
    for p in sorted(SPEC.glob("*.md")):
        assert "version: 1.55.0" in p.read_text(), p.name
    readme = _read("README.md")
    assert "AC-050–AC-215" in readme
    assert "AC-050–AC-194" not in readme
    assert "(63 files;" in readme


def main():
    test_doc08_s4_comment_unspliced()
    test_doc15_disjoint_sentence_once_and_no_stray_punct()
    test_ac138b_attribution_requesting_host()
    test_nfr002_selection_parenthetical()
    test_cfg027_row_carries_collection_contract()
    test_doc11_pages_pk_comment_attempt_cycle()
    test_ac193_ac194_and_counts()
    test_versions_and_readme()
    print("PASS: v1.52.0 review guards")


if __name__ == "__main__":
    sys.exit(main())
