#!/usr/bin/env python3
"""Regression guards for the v1.53.0 review pass.

Defects pinned here (consistency / unambiguity / completeness):

1. [DOC-09 §4] `304` row omitted the [R-144] cache-miss refetch's
   ERR-018 abort (over-[CFG-035] politeness wait) — it stated only
   UNCHANGED-success and double-304 PERMANENT/ERR-014. [DOC-13 §3]'s
   floor clause also never defined `target_host` for the refetch
   producer. [AC-195] pins the partition.
2. [DOC-09 §4] loop/cap row was the only classification row silent on
   host-counter treatment. [AC-196] pins the unchanged-counter,
   no-target-Record and redirect_chain dispositions.
3. `frontier_size` gauge [DOC-15 §1] and `v_frontier` view [DOC-11 §4]
   counted all ST-100 instead of the [DOC-12 §1] due-candidate set.
   [AC-197] pins the partition.
4. [DOC-16 §3] caps table labelled the [R-159] bound "1000 extracted"
   though extraction is uncapped (only ingestion proceeding is capped).

Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def _row(text, prefix):
    """Return the table row starting with `prefix` (single physical line)."""
    for line in text.splitlines():
        if line.startswith(prefix):
            return line
    raise AssertionError(f"row not found: {prefix!r}")


def test_doc09_304_row_states_refetch_err018_abort():
    doc09 = _read("10-fetching-spec.md")
    row304 = _row(doc09, "| 304 |")
    assert "ERR-018" in row304
    assert "refetched URL's own Host window" in row304
    assert "attempts < CFG-020" in row304
    assert "urls.last_error_class='ERR-018'" in row304
    assert "urls.next_attempt_mono=NULL" in row304
    assert "[R-144]" in row304 and "[DOC-13 §3]" in row304


def test_doc13_s3_floor_defines_target_host_for_refetch():
    doc13 = _read("14-error-taxonomy-and-retry.md")
    assert "304-cache-miss refetch abort" in doc13
    assert "that URL's own Host [R-144]" in doc13
    assert "target_host.next_allowed_fetch_at_mono" in doc13


def test_doc09_loop_row_states_counter_and_chain():
    doc09 = _read("10-fetching-spec.md")
    row = _row(doc09, "| 3xx non-followable")
    assert "consecutive_failures` left unchanged (the PERMANENT outcome) [R-112]" in row
    assert "no URL Record created for the unfetched target [R-062]" in row
    assert "refused hop recorded in `redirect_chain` [R-133]" in row
    # every §4 classification row now states its counter treatment
    in_s4 = doc09.split("## 4. Response classification")[1].split("## 5.")[0]
    for line in in_s4.splitlines():
        if (line.startswith("|") and "---" not in line
                and "Status | Class" not in line and "1xx (interim)" not in line):  # interim row: never an outcome, no counter
            assert "consecutive_failures" in line, f"§4 row lacks counter treatment: {line[:80]}"


def test_frontier_counts_are_due_candidates():
    doc15 = _read("16-observability.md")
    doc11 = _read("12-storage-model.md")
    assert "| frontier_size | count ST-100 |" not in doc15
    assert "due_at_mono ≤ now" in doc15
    assert "`v_frontier`: urls where state=ST-100." not in doc11
    assert "`due_at_mono` IS NOT NULL AND `due_at_mono ≤ now`" in doc11
    doc00 = _read("01-glossary.md")
    assert "dispatch-candidate set" in doc00


def test_doc16_caps_row_labels_ingestion_not_extraction():
    doc16 = _read("17-security-and-abuse-prevention.md")
    assert "1000 extracted" not in doc16
    assert "1000 proceeding to ingestion" in doc16
    assert "extraction itself is uncapped" in doc16


def test_ac195_196_197_present_and_counts():
    ac = _read("18-acceptance-criteria.md")
    for n in (195, 196, 197):
        assert re.search(rf"^- AC-{n}:", ac, re.M), f"AC-{n} missing"
    # 188 defined lines: 001-197 minus retired-absent 037-039, 044-049
    defined = re.findall(r"^- AC-\d+:", ac, re.M)
    assert len(defined) == 188
    assert "all 188 defined criteria (001–197 minus the nine retired-and-absent numbers" in ac
    assert "AC-195–AC-197 were added in v1.53.0" in ac


def test_version_153_and_readme_band():
    for name in ("README.md", "01-glossary.md", "10-fetching-spec.md",
                 "14-error-taxonomy-and-retry.md", "18-acceptance-criteria.md",
                 "19-changelog.md"):
        assert "version: 1.53.0" in _read(name), name
    readme = _read("README.md")
    assert "(61 files;" in readme
    assert "AC-050–AC-197 except AC-062" in readme
    changelog = _read("19-changelog.md")
    assert "## 1.53.0 — 2026-12-14" in changelog
