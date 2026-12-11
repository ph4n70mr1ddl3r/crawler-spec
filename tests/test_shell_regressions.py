"""Run every tests/*.sh regression script under pytest.

The shell tests are fast grep-based checks against spec/ and
verify_spec_test.md. Collecting them here means a single
`python3 -m pytest tests/` run exercises the whole suite — the .sh files
remain runnable standalone (`bash tests/test_foo.sh`) as before.
"""
import subprocess
from pathlib import Path

try:
    import pytest
except ImportError:  # standalone run without pytest installed
    pytest = None

ROOT = Path(__file__).resolve().parent.parent
SHELL_TESTS = sorted((ROOT / "tests").glob("test_*.sh"))


def _parametrize(func):
    if pytest is not None:
        return pytest.mark.parametrize(
            "script", SHELL_TESTS, ids=[p.name for p in SHELL_TESTS]
        )(func)
    return func


@_parametrize
def test_shell_regression(script):
    result = subprocess.run(
        ["bash", str(script)], cwd=ROOT, capture_output=True, text=True, timeout=120
    )
    assert result.returncode == 0, (
        f"{script.name} failed (exit {result.returncode}):\n"
        f"--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}"
    )


if __name__ == "__main__":
    import sys

    failures = 0
    for script in SHELL_TESTS:
        result = subprocess.run(
            ["bash", str(script)], cwd=ROOT, capture_output=True, text=True, timeout=120
        )
        status = "PASS" if result.returncode == 0 else "FAIL"
        print(f"{status}: {script.name}")
        if result.returncode != 0:
            failures += 1
            print(result.stdout)
            print(result.stderr, file=sys.stderr)
    sys.exit(1 if failures else 0)
