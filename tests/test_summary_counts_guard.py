#!/usr/bin/env python3
"""Guard: the factual counts in SUMMARY.md and spec/README.md stay true.

History: document-level counts drifted twice (a former "50-case" claim, and
stale test/file counts fixed in an editorial pass). This guard pins the
countable claims to reality so they cannot silently rot again:

  1. spec/ holds exactly the 20 documents (DOC-00..DOC-18 + README) that
     SUMMARY.md states, every one at the version SUMMARY.md states.
  2. SUMMARY.md's stated guard-test total equals the number of tests the
     suite actually collects, and its test-file count equals the number of
     tests/test_*.py + tests/test_*.sh files.
  3. spec/README.md's stated test-file count matches the same reality.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"
TESTS = ROOT / "tests"


def _actual_test_files() -> int:
    return len(list(TESTS.glob("test_*.py"))) + len(list(TESTS.glob("test_*.sh")))


def _actual_collected_tests() -> int:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "tests/"],
        cwd=ROOT, capture_output=True, text=True, timeout=300,
    )
    match = None
    for line in result.stdout.splitlines():
        m = re.search(r"(\d+) tests? collected", line)
        if m:
            match = int(m.group(1))
    if match is None:
        raise AssertionError(
            f"could not parse a collected-test count from pytest output:\n{result.stdout[-500:]}"
        )
    return match


def main() -> int:
    bad = []

    spec_files = sorted(SPEC.glob("*.md"))
    versions = {}
    for path in spec_files:
        m = re.search(r"^version: (\S+)$", path.read_text(), re.MULTILINE)
        versions[path.name] = m.group(1) if m else None

    summary = (ROOT / "SUMMARY.md").read_text()
    readme = (SPEC / "README.md").read_text()

    # 1. document count + version claims
    doc_count = len(spec_files)
    m = re.search(r"All (\d+) documents \(DOC-00 through DOC-18 \+ README\) at version (\S+)", summary)
    if not m:
        bad.append("SUMMARY.md no longer states the document count/version claim")
    else:
        stated_docs, stated_version = int(m.group(1)), m.group(2)
        if stated_docs != doc_count:
            bad.append(f"SUMMARY claims {stated_docs} documents, spec/ holds {doc_count}")
        distinct = set(versions.values())
        if len(distinct) != 1 or stated_version not in distinct:
            bad.append(
                f"SUMMARY claims version {stated_version!r}; documents carry {sorted(distinct)!r}"
            )

    # 2. SUMMARY's guard-test counts vs reality
    file_count = _actual_test_files()
    collected = _actual_collected_tests()
    stated_totals = set()
    for m in re.finditer(r"(?:all|All) (\d+) (?:guard )?tests pass", summary):
        stated_totals.add(int(m.group(1)))
    if len(stated_totals) != 1:
        bad.append(f"SUMMARY states inconsistent test totals: {sorted(stated_totals)}")
    elif stated_totals and next(iter(stated_totals)) != collected:
        bad.append(f"SUMMARY claims {next(iter(stated_totals))} guard tests; the suite collects {collected}")
    m = re.search(r"\((\d+) test files", summary)
    if not m:
        bad.append("SUMMARY no longer states a test-file count")
    elif int(m.group(1)) != file_count:
        bad.append(f"SUMMARY claims {m.group(1)} test files; tests/ holds {file_count}")

    # 3. spec/README file count
    m = re.search(r"\((\d+) files; run with", readme)
    if not m:
        bad.append("spec/README.md no longer states a test-file count")
    elif int(m.group(1)) != file_count:
        bad.append(f"spec/README claims {m.group(1)} test files; tests/ holds {file_count}")

    if bad:
        print("FAIL: stale document counts:")
        for b in bad:
            print(f"  - {b}")
        return 1
    print(
        f"PASS: document counts true ({doc_count} docs at version "
        f"{next(iter(set(versions.values())))}, {file_count} test files, "
        f"{collected} collected tests)"
    )
    return 0


def test_summary_counts_are_true():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
