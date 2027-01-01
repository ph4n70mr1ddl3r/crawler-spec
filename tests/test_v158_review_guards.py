#!/usr/bin/env python3
"""v1.58.0 review guards: initial ST-100 due_at_mono, consecutive_unchanged
increment/reset normativity, and dispatch gate-pass scope wording."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_fr003_sets_due_at_mono_on_creation():
    fr = _read("05-functional-requirements.md")
    assert "create a URL Record in state ST-100 with `due_at_mono := now` (immediately due;" in fr
    assert "the initial fetch is not suppressed by [CFG-025]=0, which governs recrawl only [DOC-12 §4])" in fr
    assert "and priority computed per [DOC-12 §2], [R-201]" in fr


def test_due_at_mono_schema_comment_lists_creation():
    doc11 = _read("12-storage-model.md")
    assert "set to now on ST-100 creation [FR-003], rediscovery refresh [FR-051], and operator DEAD reset [DOC-13 §4]" in doc11
    assert "set to the computed recrawl due time on a recrawl promotion [DOC-12 §4]" in doc11
    assert "set to `next_attempt_mono` on ST-150→ST-100 promotion [DOC-12 §1]" in doc11


def test_consecutive_unchanged_increment_reset_normative():
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "increment first (committed by [T-2]); k is the post-increment value" in doc12
    assert "urls.consecutive_unchanged = urls.consecutive_unchanged + 1" in doc12
    assert "urls.consecutive_unchanged = 0   // reset (committed by [T-2]); multiplier back to base_interval (k=0, multiplier=1)" in doc12
    t2 = _read("12-storage-model.md")
    assert "an UNCHANGED outcome increments\n  `consecutive_unchanged` by 1 and a full (non-304) 2xx SUCCESS outcome\n  resets it to 0 [DOC-12 §4]" in t2


def test_dispatch_pick_gate_scope():
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "pick c = highest-priority gate-passing (a–d) candidate (ties: lexicographically smallest identity)" in doc12


def test_versions_and_summary():
    for p in sorted(SPEC.glob("*.md")):
        assert "version: 1.58.0" in p.read_text(), p.name
    summary = (ROOT / "SUMMARY.md").read_text()
    assert "Version**: All 20 documents (DOC-00 through DOC-18 + README) at version 1.58.0" in summary or "version 1.58.0" in summary.lower()
    changelog = _read("19-changelog.md")
    assert "## 1.58.0 — 2027-01-01" in changelog
