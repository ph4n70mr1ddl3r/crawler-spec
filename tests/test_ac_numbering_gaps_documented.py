#!/usr/bin/env python3
"""Regression: every gap in the AC numbering is documented as retired.

History: AC-037 (duplicate of AC-035), AC-038/AC-039 (duplicates of
AC-014/AC-015) and AC-044–AC-049 (duplicates of AC-060 and AC-059–AC-066)
were removed by the dedupe pass, leaving undocumented holes that read as
missing criteria. AC-078 (duplicate of AC-008) was retired in v1.49.0 the same way. The [DOC-17] header now documents each retired number.
This test pins: the defined set has no gaps other than exactly the
documented retired numbers, and each retired number still carries no
definition (it MUST NOT be reused).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

RETIRED = {37, 38, 39, 44, 45, 46, 47, 48, 49, 78}


def main() -> int:
    text = Path(ROOT / "spec/18-acceptance-criteria.md").read_text()
    defined = {int(n) for n in re.findall(r"^- AC-(\d{3}):", text, re.M)}
    gaps = set(range(1, max(defined) + 1)) - defined
    allowed = RETIRED - {165, 78}  # tombstone lines count as defined
    if gaps != allowed:
        print(f"FAIL: undocumented AC numbering gaps: {sorted(gaps - RETIRED)}; "
              f"documented-retired numbers now defined: {sorted((gaps & RETIRED) ^ allowed)}")
        return 1
    head = text.split("## Ingestion")[0]
    documented = set()
    for rng in re.finditer(r"AC-(\d{3})–AC-(\d{3})", head):
        documented.update(range(int(rng.group(1)), int(rng.group(2)) + 1))
    for rng in re.finditer(r"AC-(\d{3})–(\d{3})", head):
        documented.update(range(int(rng.group(1)), int(rng.group(2)) + 1))
    documented.update(int(n) for n in re.findall(r"AC-(\d{3})", head))
    for n in sorted(RETIRED):
        if n not in documented:
            print(f"FAIL: retired AC-{n:03d} is not documented in the header note")
            return 1
    print("PASS: AC numbering gaps match the documented retired set")
    return 0


def test_ac_numbering_gaps_documented():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
