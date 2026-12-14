#!/usr/bin/env python3
"""Regression guards for the v1.46.0 review pass.

Two summary-drift defects remained after v1.45.0 (the guard for the
first already existed for [FR-005]'s own text but did not cover the
acceptance criteria that restate it):

1. [AC-124] closed by asserting its invariant was "that the system-wide
   total of non-EXCLUDED records never exceeds [CFG-005]" — the blanket
   claim [FR-005] dropped in v1.41.0 because a redirect final-target
   upsert [R-062] is exempt from the enqueue check and may transiently
   push the total above the cap (bounded by in-flight chains), after
   which the created record counts like any other [AC-076]. [AC-124]
   (and its `verify_spec_test.md` mirror) now state the enqueue-check
   formulation instead.

2. The 304 recrawl multiplier was restated as "capped at 4 × base" /
   "capped at 4 × [CFG-025]" in [AC-139], [AC-155] and the verification
   tables, although [DOC-12 §4] caps the *multiplier* at 4 before the
   ±jitter factor, so the interval can exceed 4 × base_interval — the
   same correction v1.45.0 made in the [DOC-11 §1] schema comment
   ("multiplier capped at 4, before jitter"). Live text now says
   "multiplier capped at 4, before jitter" everywhere.

Paths resolve from __file__ so the suite runs from any cwd.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_ac124_no_blanket_never_exceeds_cfg005():
    """AC-124 must not restate the dropped 'never exceeds [CFG-005]'
    blanket: upserts may transiently exceed the cap [FR-005(1)(A)]."""
    ac = _read("18-acceptance-criteria.md")
    verify = (ROOT / "verify_spec_test.md").read_text()
    for name, text in (("DOC-17", ac), ("verify_spec_test.md", verify)):
        assert "never exceeds [CFG-005]" not in text, name
    # the corrected formulation is present in both texts
    frag = "may transiently push the total above [CFG-005]"
    assert frag in ac and frag in verify
    assert "counts like any other non-EXCLUDED record toward subsequent enqueue checks" in ac


def test_multiplier_cap_is_before_jitter_everywhere():
    """The 304 multiplier cap binds the multiplier before jitter
    ([DOC-12 §4]); no live text may cap the interval at 4 × base."""
    ac = _read("18-acceptance-criteria.md")
    verify = (ROOT / "verify_spec_test.md").read_text()
    storage = _read("12-storage-model.md")
    for name, text in (("DOC-17", ac), ("verify_spec_test.md", verify)):
        assert "capped at 4 × base" not in text, name
        assert "capped at 4 × [CFG-025]" not in text, name
        assert "capped at 4×base" not in text, name
    assert "multiplier capped at 4, before jitter" in ac
    assert "multiplier capped at 4, before jitter" in verify
    assert "multiplier capped at 4, before jitter" in storage


def main():
    test_ac124_no_blanket_never_exceeds_cfg005()
    test_multiplier_cap_is_before_jitter_everywhere()
    print("v146 review guards: OK")


if __name__ == "__main__":
    sys.exit(main())
