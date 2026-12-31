#!/usr/bin/env python3
"""Regression guards for the v1.49.0 review pass.

Defects pinned here (consistency / unambiguity / correctness / completeness):

1. [DOC-13 §1] ERR-009's Retryable cell read `no` (the PERMANENT value)
   while its Notes state SUCCESS — now `n/a — post-fetch; outcome SUCCESS`.
2. Day-valued retention knobs [CFG-027]/[CFG-033]/[CFG-043] were listed as
   seconds-valued (×1000) in [DOC-08 §2.1] and the [DOC-11] intro — a literal
   conversion retains for 90 s, not 90 days. Both inventories now split.
3. Retention sweep comparisons mixed a TEXT timestamp with a raw day count;
   all three steps now use `< now − [CFG-0xx]×86400s`.
4. The 304-multiplier reset "0/1" could be read as multiplier = 0; now
   spelled "(k=0, multiplier=1)" at all three sites.
5. "ST-190 is terminal" ([DOC-12 §3], [AC-009]) contradicted [DOC-07 §2]/
   [R-062]; now "scheduling-terminal, [R-062] excepted".
6. ERR-012 had no criterion — [AC-184] pins it. [CFG-015] had no upper bound.
7. [AC-006]'s "exactly two" contradicted the sanctioned [R-062] transient
   exceedance; [AC-051] omitted [NFR-005]'s sweep-interval parenthetical.
8. Landing completeness: [DOC-13 §1] standing `due_at_mono` rule; robots-
   exchange carve-outs on ERR-004/007/008/011/016/018; [DOC-09 §4] scope
   rule (4); §4 rows carry consecutive_failures / redirect_chain dispositions;
   rows 142–143 carry the post-gate caveat; [R-111]'s `now` is defined.
9. Broken multi-line table rows ([DOC-05] NFR-004, [DOC-15]
   urls_discovered_total) collapsed to single-line rows.
10. [AC-078] retired as a duplicate of [AC-008]; [AC-144] counts 179.

Paths resolve from __file__ so the suite runs from any cwd.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_err009_cell_split():
    doc13 = _read("14-error-taxonomy-and-retry.md")
    row = [ln for ln in doc13.splitlines() if ln.startswith("| ERR-009")][0]
    assert "n/a — post-fetch; outcome SUCCESS" in row
    assert "| ERR-009 | PARSE_FAILED | no |" not in doc13


def test_day_configs_not_seconds_valued():
    """[CFG-027]/[CFG-033]/[CFG-043] are days; neither unit inventory may
    list them among the ×1000 seconds-valued knobs."""
    doc08 = _read("09-politeness-and-robots.md")
    doc11 = _read("12-storage-model.md")
    for text, label in ((doc08, "DOC-08"), (doc11, "DOC-11")):
        assert "Day-valued retention configuration" in text, label
        # the seconds-valued parenthetical must not contain the day knobs
        for frag in ("[CFG-008], [CFG-025], [CFG-040], [CFG-044], [CFG-046]",
                     ):
            assert frag in text, f"{label} missing seconds list"
        assert "[CFG-008], [CFG-025], [CFG-027]" not in text, label


def test_retention_sweep_formulas():
    doc11 = _read("12-storage-model.md")
    assert "`fetch_ts` < now − [CFG-027]×86400s" in doc11
    assert "`ts` < now − [CFG-033]×86400s" in doc11
    assert "< now − [CFG-043]×86400s" in doc11
    assert "`fetch_ts` < now − [CFG-027] deleted" not in doc11


def test_multiplier_reset_spelled():
    for name in ("12-storage-model.md", "13-scheduling-and-recrawl.md",
                 "18-acceptance-criteria.md"):
        text = _read(name)
        assert ("(k=0, multiplier=1)" in text or "multiplier back to base_interval" in text), name
        assert "base_interval (0/1)" not in text, name
        assert "base_interval, 0/1" not in text, name


def test_st190_scheduling_terminal_wording():
    for name in ("13-scheduling-and-recrawl.md",
                 "18-acceptance-criteria.md"):
        text = _read(name)
        assert "ST-190 is terminal" not in text, name
        assert "scheduling-terminal" in text, name


def test_err012_criterion_and_cfg015_max():
    ac = _read("18-acceptance-criteria.md")
    assert "- AC-184:" in ac and "ERR-012" in ac.split("- AC-184:")[1][:400]
    cfg = _read("15-configuration.md")
    row15 = [ln for ln in cfg.splitlines() if ln.startswith("| CFG-015")][0]
    assert "86400000" in row15


def test_ac006_ac051_qualified():
    ac = _read("18-acceptance-criteria.md")
    assert "absent [R-062] redirect final-target upserts" in ac
    assert "may add at most one sweep interval [CFG-046]" in ac
    assert "follows 5 hops and refuses the 6th `Location`" in ac


def test_standing_due_rule_and_robots_carveouts():
    doc13 = _read("14-error-taxonomy-and-retry.md")
    assert "Standing landings rule" in doc13
    assert "sets `urls.due_at_mono=NULL`" in doc13
    for frag in ("never classified ERR-007", "never yields ERR-008",
                 "instead aborts the exchange, moving the Host to UNKNOWN/deferral "
                 "with no FetchResult and no URL landing"):
        assert frag in doc13, frag
    doc09 = _read("10-fetching-spec.md")
    assert "(4) robots.txt exchanges are not page fetches" in doc09
    assert "Four scope rules govern row order" in doc09


def test_doc09_carry_fields_and_row_caveats():
    doc09 = _read("10-fetching-spec.md")
    row300 = [ln for ln in doc09.splitlines()
              if ln.startswith("| 3xx outside the followable set")][0]
    assert "gates classify first [AC-183]" in row300
    assert "consecutive_failures` reset to 0" in doc09  # success rows
    assert "no URL Record created for the unfetched target [R-062]" in doc09


def test_r111_now_defined():
    doc08 = _read("09-politeness-and-robots.md")
    assert "response-receipt instant" in doc08


def test_single_line_table_rows():
    """NFR-004 and urls_discovered_total must be single-line table rows
    (a bare `- ` continuation terminates the Markdown table)."""
    nfr = _read("06-nonfunctional-requirements.md")
    row = [ln for ln in nfr.splitlines() if ln.startswith("| NFR-004")][0]
    assert row.rstrip().endswith("|") and "(d) When [CFG-027]=0" in row
    obs = _read("16-observability.md")
    orow = [ln for ln in obs.splitlines()
            if ln.startswith("| urls_discovered_total")][0]
    assert orow.rstrip().endswith("|") and "(d) `dropped`" in orow


def test_ac078_retired_and_counts():
    ac = _read("18-acceptance-criteria.md")
    assert "- AC-078: RETIRED" in ac
    assert "all 224 defined criteria (001–233 minus" in ac
    assert "- AC-188:" in ac


def main():
    test_err009_cell_split()
    test_day_configs_not_seconds_valued()
    test_retention_sweep_formulas()
    test_multiplier_reset_spelled()
    test_st190_scheduling_terminal_wording()
    test_err012_criterion_and_cfg015_max()
    test_ac006_ac051_qualified()
    test_standing_due_rule_and_robots_carveouts()
    test_doc09_carry_fields_and_row_caveats()
    test_r111_now_defined()
    test_single_line_table_rows()
    test_ac078_retired_and_counts()
    print("v149 review guards: OK")


if __name__ == "__main__":
    sys.exit(main())
