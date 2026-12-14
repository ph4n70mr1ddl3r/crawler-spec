#!/usr/bin/env python3
"""Regression: the normalization vector set is eight cases, not fifty.

History: the vector set was long described as a "50-case" set although
[DOC-06 §2] enumerates eight cases (a)–(h). The 1.34.0 pass corrected the
spec ([DOC-06 §2], [AC-001]) but left five present-tense "50-case" claims
in verify_spec_test.md. Historical narration of the former wording is
permitted only when qualified with "former". This test pins that no
present-tense "50-case" assertion survives in the spec or the verification
document.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    bad = []
    for path in [ROOT / "verify_spec_test.md", ROOT / "spec" / "07-url-model-and-normalization.md",
                 ROOT / "spec" / "18-acceptance-criteria.md"]:
        for i, line in enumerate(Path(path).read_text().splitlines(), 1):
            for m in re.finditer(r"50-case", line):
                window = line[max(0, m.start() - 20):m.start()]
                if "former" not in window.lower():
                    bad.append(f"{path}:{i}: {line.strip()[:140]}")
    if bad:
        print("FAIL: unqualified '50-case' claims remain:")
        for b in bad:
            print(f"  {b}")
        return 1
    # The eight-case claim must be present where the vector set is defined.
    doc06 = Path(ROOT / "spec/07-url-model-and-normalization.md").read_text()
    doc06 = " ".join(doc06.replace("\u2011", "-").split())  # NB hyphen + line wrap
    if "eight-case vector set" not in doc06:
        print("FAIL: [DOC-06 §2] no longer names the eight-case vector set")
        return 1
    print("PASS: no present-tense '50-case' claim survives")
    return 0


def test_no_false_50case_claim():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
