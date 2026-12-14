#!/usr/bin/env python3
"""Regression: verify_spec_test.md's DOC-09 §4 row citations must resolve.

verify cites the robots-UNKNOWN row as "Row 16" and the hop-politeness row
as "Row 19" in the DOC-09 §4 response-classification table. Row numbers
count data rows from 1 (header and separator excluded) -- the convention
under which the original citations (Row 14 / Row 17) were correct when
written. Six rows were later inserted above both rows (body-cap,
body-decode, NXDOMAIN, certificate-verification, transport, initial-SSRF),
putting the robots-UNKNOWN row at 20 and the politeness row at 23. The
1.42.0 renumbering to 16/19 credited a +2 shift to reordering the
NXDOMAIN/certificate rows above the transport row [AC-171], but a reorder
of rows already above these rows cannot move them; the inserted rows can
and did. A reader following Row 16/19 lands on the other-4xx and
3xx-non-followable rows respectively.

This test computes both rows' positions from the table itself, so any
future insertion above them forces the verify citations to be updated.
Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC09 = ROOT / "spec" / "10-fetching-spec.md"
VERIFY = ROOT / "verify_spec_test.md"

UNKNOWN = "3xx hop whose target Host robots verdict is UNKNOWN"
POLITENESS = "3xx hop delayed > [CFG-035] by target Host politeness"


def _data_row_number(prefix):
    """1-based data-row position of the §4 row whose Status cell starts
    with prefix (header and separator rows excluded)."""
    lines = DOC09.read_text().splitlines()
    start = next(i for i, l in enumerate(lines)
                 if re.match(r"^#{1,6}\s+4\b", l))
    rows = []
    for line in lines[start:]:
        if line.strip().startswith("|"):
            rows.append(line)
        elif rows:
            break
    data_rows = rows[2:]  # drop header + separator
    for n, row in enumerate(data_rows, 1):
        if row.split("|")[1].strip().startswith(prefix):
            return n
    raise AssertionError(f"DOC-09 §4 row not found: {prefix}")


def _section(heading_prefix):
    text = VERIFY.read_text()
    m = re.search(rf"^## {re.escape(heading_prefix)}.*?(?=^## |\Z)",
                  text, re.M | re.S)
    assert m, f"verify section not found: {heading_prefix}"
    return m.group(0)


def main():
    unknown_n = _data_row_number(UNKNOWN)
    politeness_n = _data_row_number(POLITENESS)
    robots_section = _section("3xx Hop Robots Rows")
    politeness_section = _section("3xx Hop Politeness Delay Row")
    assert f"Row {unknown_n} in the DOC-09 §4 table" in robots_section, \
        f"robots-UNKNOWN row is data row {unknown_n}, verify cites another"
    assert f"Row {politeness_n} in the DOC-09 §4 table" in politeness_section, \
        f"hop-politeness row is data row {politeness_n}, verify cites another"
    # No other "Row N in the DOC-09 §4 table" citation may claim a
    # different row: the two citations are exactly these two rows.
    cited = [int(n) for n in re.findall(
        r"Row (\d+) in the DOC-09 §4 table", VERIFY.read_text())]
    assert cited == [unknown_n, politeness_n], \
        f"verify DOC-09 §4 row citations {cited} != {[unknown_n, politeness_n]}"
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_verify_doc09_s4_row_numbers():
    assert main() == 0
