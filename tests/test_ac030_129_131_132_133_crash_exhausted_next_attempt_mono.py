#!/usr/bin/env python3
"""AC-030/AC-129/AC-131/AC-132/AC-133 must require next_attempt_mono=NULL on crash-exhausted ST-180 landing.

R-060, DOC-13 §4/§5, DOC-11 §1 (next_attempt_mono field), AC-085, AC-106, and
AC-121 all require that no backoff timer survives outside ST-150. A crash that
exhausts the retry budget lands the record in ST-180 with last_error_class=NULL
and next_attempt_mono=NULL (no timer was ever installed). AC-030/131/132/133
describe this landing but must not omit next_attempt_mono=NULL.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import re
import sys

text = Path(ROOT / "spec/18-acceptance-criteria.md").read_text()


def get_block(ac_num: str) -> str:
    m = re.search(rf"^- AC-{ac_num}:.*?(?=^- AC-|\Z)", text, re.M | re.S)
    assert m, f"AC-{ac_num} not found"
    return m.group(0)


def main() -> int:
    failures = []
    for ac in ("030", "129", "131", "132", "133"):
        block = get_block(ac)
        # The crash-exhausted ST-180 landing must explicitly clear next_attempt_mono.
        has_null = ("next_attempt_mono=NULL" in block) or ("next_attempt_mono = NULL" in block)
        if not has_null:
            failures.append(f"AC-{ac} omits next_attempt_mono=NULL for crash-exhausted ST-180 landing")
            continue
        # Guard: NULL must appear in the same context as the crash-exhausted ST-180 landing.
        if not re.search(r"ST-180[^\n]*next_attempt_mono\s*=\s*NULL|next_attempt_mono\s*=\s*NULL[^\n]*ST-180", block):
            failures.append(f"AC-{ac} mentions next_attempt_mono=NULL but not tied to ST-180 crash-exhausted landing")

    if failures:
        for f in failures:
            print(f"FAIL: {f}")
        return 1

    print("PASS: AC-030/129/131/132/133 require next_attempt_mono=NULL on crash-exhausted ST-180 landing")
    return 0


def test_crash_exhausted_next_attempt_mono():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
