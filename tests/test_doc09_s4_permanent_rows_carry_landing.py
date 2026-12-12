#!/usr/bin/env python3
"""Regression: every PERMANENT row in DOC-09 §4 must state its field landing.

The §4 response-classification row for a redirect hop target that fails
SSRF/egress policy read only "source → ST-180, ERR-004, referring Host
flagged `suspicious=true`" — the one permanent row in the table carrying
neither `urls.last_error_class='ERR-004'` nor `urls.next_attempt_mono=NULL`.
Every sibling permanent row (header cap, body cap, NXDOMAIN, certificate
failure, initial-fetch SSRF, unsupported type, the 4xx rows, the other
3xx hop refusals) states both fields, as do the normative [DOC-13 §1]
ERR-004 row and [R-402] ("marked ST-180 with
`urls.last_error_class='ERR-004'` and `urls.next_attempt_mono=NULL`"). An
implementation following the terse row could leave a backoff timer armed
on the DEAD record, violating the "non-NULL `next_attempt_mono` only in
ST-150" field-hygiene invariant [DOC-11 §1], [AC-085] — the same defect
AC-172 corrected in the [DOC-13 §1] taxonomy table, left in the [DOC-09 §4]
classification table.

This test sweeps every §4 row whose Class cell is PERMANENT and requires
both field assignments, pinning the SSRF hop row's exact ERR-004 landing.
Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC09 = ROOT / "spec" / "10-fetching-spec.md"

SSRF_HOP = "3xx hop target fails SSRF/egress policy"


def _data_rows():
    """DOC-09 §4 table rows (header and separator excluded)."""
    lines = DOC09.read_text().splitlines()
    start = next(i for i, l in enumerate(lines)
                 if re.match(r"^#{1,6}\s+4\b", l))
    rows = []
    for line in lines[start:]:
        if line.strip().startswith("|"):
            rows.append(line)
        elif rows:
            break
    return rows[2:]


def main():
    rows = _data_rows()
    bad = []
    for n, row in enumerate(rows, 1):
        cells = row.split("|")
        status, klass = cells[1].strip(), cells[2].strip()
        if not klass.lower().startswith("permanent"):
            continue
        if "last_error_class='" not in row:
            bad.append(f"row {n} ({status}): no urls.last_error_class='...' landing")
        if "next_attempt_mono=NULL" not in row:
            bad.append(f"row {n} ({status}): no next_attempt_mono=NULL landing")
    ssrf = next(r for r in rows
                if r.split("|")[1].strip().startswith(SSRF_HOP))
    assert "urls.last_error_class='ERR-004'" in ssrf, \
        "SSRF hop row must state urls.last_error_class='ERR-004' [DOC-13 §1], [R-402]"
    assert "urls.next_attempt_mono=NULL" in ssrf, \
        "SSRF hop row must state urls.next_attempt_mono=NULL [AC-085]"
    assert not bad, "PERMANENT §4 rows missing field landings:\n  " + "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc09_s4_permanent_rows_carry_landing():
    assert main() == 0
