#!/usr/bin/env python3
"""Regression: every Markdown table row has the header's cell count.

History: two rows in verify_spec_test.md's AC-096 normalization tables
carried a surplus fifth cell against a four-column header (a trailing note
rendered as an unnamed column). Multi-line cells that continue a row on
following plain lines (e.g. DOC-05 NFR-004's list) are legitimate and are
not flagged: only rows that begin a table row are checked, and a
continuation line is any line that does not start with '|' following a row.

This checks the strict single-line tables in every spec/*.md file. (The
extended sweep is what now guards the two unterminated rows the v1.49.0
single-line fix missed — [DOC-00]'s terminal-success row and [DOC-15]'s
state_transitions_total row both lacked the closing `|`; the DOC-17-only
check could not see them.)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _check(path: str) -> list[str]:
    lines = Path(path).read_text().splitlines()
    bad = []
    for i in range(len(lines) - 1):
        if re.match(r"^\s*\|.*\|\s*$", lines[i]) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            expect = lines[i].count("|") - lines[i].count("\\|")
            j = i + 2
            while j < len(lines) and re.match(r"^\s*\|", lines[j]):
                got = lines[j].count("|") - lines[j].count("\\|")
                if got != expect:
                    bad.append(f"{path}:{j + 1}: {got} pipes, expected {expect}: {lines[j].strip()[:120]}")
                j += 1
    return bad


def main() -> int:
    bad = []
    for p in sorted((ROOT / "spec").glob("*.md")):
        bad += _check(str(p))
    if bad:
        print("FAIL: table rows with wrong cell counts:")
        for b in bad:
            print(f"  {b}")
        return 1
    print("PASS: every checked table row matches its header cell count")
    return 0


def test_table_cell_counts():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
