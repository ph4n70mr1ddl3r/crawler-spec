#!/usr/bin/env python3
"""Regression: [R-030]'s ERR-015 landing must state its field-level landing.

[R-030] ([DOC-06 §4]) is the normative topic rule for the per-hop
Scope predicate — the rule [R-131] defers the scope gate's landing
to and the rule [FR-021] cites for the ERR-015 hop refusal. But it
states that landing in full as: "A redirect leaving scope
terminates the chain at that hop with outcome PERMANENT and
error_class ERR-015; no fetch of the target occurs." It never says
where the source record lands at all — no ST-180 destination, no
`urls.last_error_class='ERR-015'`, and no `next_attempt_mono=NULL`
timer clear.

Every sibling representation of this landing carries the full
pair: [FR-004] ("lands the source URL in ST-180 with
`urls.last_error_class='ERR-015'` and `urls.next_attempt_mono=NULL`")
— the same sentence that carves the hop case out of the
ingestion-time ST-190/`OUT_OF_SCOPE` landing — [FR-021]'s generic
hop-gate landing, the [DOC-13 §1] ERR-015 taxonomy row, the
[DOC-09 §4] out-of-scope row, and [AC-147]. [DOC-13 §4] requires
ST-180 records to retain the error class of the outcome that
entered them, and the "non-NULL `next_attempt_mono` only in ST-150"
hygiene [DOC-11 §1], [AC-085] requires the timer cleared. An
implementer following [R-030] alone could leave the source's
class unrecorded, keep a stale backoff timer armed on the DEAD
record, or misapply the ingestion-time ST-190 landing — the same
residual-summary defect the preceding bug hunts corrected in
[DOC-13 §1], [DOC-09 §4], [R-131] and [R-402], left in the
normative scope-hop rule itself.

The check requires the adjacent pair
`` `urls.last_error_class='ERR-015'` and `next_attempt_mono=NULL` ``
plus the ST-180 destination within the [R-030] block only, so the
sibling rows cannot satisfy it; it also requires the core
classification ("outcome PERMANENT", "error_class ERR-015", "no
fetch of the target occurs") to survive, so both halves of the
rule stay pinned. Paths resolve from __file__ so the suite runs
from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC06 = ROOT / "spec" / "07-url-model-and-normalization.md"


def _r030_block():
    """The [R-030] rule text, whitespace-normalized (it is one line)."""
    text = DOC06.read_text()
    start = next(i for i, l in enumerate(text.splitlines())
                 if l.startswith("- R-030:"))
    lines = text.splitlines()[start:]
    # The rule ends at the next top-level "- R-031:" bullet.
    end = next(i for i, l in enumerate(lines[1:], 1)
               if l.startswith("- R-031:"))
    return " ".join(" ".join(lines[:end]).split())


def main():
    block = _r030_block()
    bad = []
    landing = re.compile(
        r"`urls\.last_error_class='ERR-015'` and "
        r"`(?:urls\.)?next_attempt_mono=NULL`")
    if not landing.search(block):
        bad.append(
            "ERR-015: no field landing "
            "`urls.last_error_class='ERR-015'` and "
            "`next_attempt_mono=NULL` in the [R-030] scope-hop rule")
    if "ST-180" not in block:
        bad.append(
            "[R-030]: no ST-180 destination stated for the source "
            "URL on the out-of-scope hop termination")
    for required in ("outcome PERMANENT", "error_class ERR-015",
                     "no fetch of the target occurs"):
        if required not in block:
            bad.append(
                f"[R-030]: core classification lost: '{required}' "
                "is missing from the rule")
    assert not bad, "[R-030] ERR-015 landing missing field pair:\n  " + \
        "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc06_r030_scope_hop_landing_carry_fields():
    assert main() == 0
