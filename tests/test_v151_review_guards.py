#!/usr/bin/env python3
"""Regression guards for the v1.51.0 review pass.

Defects pinned here (consistency / unambiguity / correctness):

1. [DOC-09 §4] scope-rule numbering was out of order: the preamble
   presented its four scope rules as (1), (4), (2), (3) — the
   robots-exchange rule (4) spliced between rules (1) and (2). The
   rules now appear in numeric order; rule (4)'s text is unchanged.
2. [FR-011(d)] / [FR-030] dropped the exact-path `/robots.txt`
   exemption of [DOC-08 §3](a): the dispatch-time robots gate and the
   INITIAL-state defer rule now carry the carve-out (dispatch
   selection only; a redirect hop target remains gated [R-131]), and
   the [DOC-12 §3] dispatch loop carries it too.
3. Coverage: [AC-191] pins the §4 rule order; [AC-192] pins the
   exemption partition; counts 185 defined / 183 live (001–194).

Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_doc09_s4_scope_rules_numeric_order():
    doc09 = _read("10-fetching-spec.md")
    assert "Four scope rules govern row order" in doc09
    i1 = doc09.index("(1) the transfer rows")
    i2 = doc09.index("(2) the `3xx` hop rows")
    i3 = doc09.index("(3) the pre-response rows")
    i4 = doc09.index("(4) robots.txt exchanges are not page fetches")
    assert i1 < i2 < i3 < i4, "DOC-09 §4 scope rules must appear in numeric order"


def test_fr011d_fr030_robots_txt_exemption():
    doc04 = _read("05-functional-requirements.md")
    fr011 = doc04.split("- FR-011:")[1].split("- FR-012:")[0]
    assert "path is exactly `/robots.txt`" in fr011
    assert "never to a redirect hop target" in fr011
    fr030 = doc04.split("- FR-030:")[1].split("- FR-031:")[0]
    assert "path is exactly `/robots.txt`" in fr030
    assert "never applies to a redirect hop target" in fr030


def test_doc12_dispatch_loop_robots_txt_exemption():
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "path is exactly `/robots.txt`" in doc12
    assert "[FR-011(d)]" in doc12


def test_ac191_ac192_and_counts():
    ac = _read("18-acceptance-criteria.md")
    m191 = ac.split("- AC-191:")[1].split("- AC-192:")[0]
    assert "[DOC-09 §4]" in m191
    m192 = ac.split("- AC-192:")[1]
    assert "[FR-011(d)]" in m192 and "[FR-030]" in m192
    assert "all 185 defined criteria (001–194 minus" in ac
    assert "all 183 defined criteria (001–192 minus" not in ac
    live = [m.group(1) for m in re.finditer(r"^- (AC-\d+):", ac, re.M)
            if m.group(1) not in ("AC-165", "AC-078")]
    assert len(live) == 183, f"expected 183 live ACs, found {len(live)}"


def test_versions_and_readme_band():
    for p in sorted(SPEC.glob("*.md")):
        assert "version: 1.52.0" in p.read_text(), p.name
    readme = _read("README.md")
    assert "AC-050–AC-194" in readme
    assert "AC-050–AC-192" not in readme


def main():
    test_doc09_s4_scope_rules_numeric_order()
    test_fr011d_fr030_robots_txt_exemption()
    test_doc12_dispatch_loop_robots_txt_exemption()
    test_ac191_ac192_and_counts()
    test_versions_and_readme_band()
    print("PASS: v1.51.0 review guards")


if __name__ == "__main__":
    sys.exit(main())
