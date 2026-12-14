#!/usr/bin/env python3
"""Regression: every ST-180 landing in [DOC-13 §3] must clear the timer.

[FR-052] requires retryable failures to follow [DOC-13 §3] "exactly,
in order", and [AC-095]/[AC-106] pin its landings field-for-field.
But the §3 pseudocode states all three of its ST-180 branches with
the class half of the landing only:

- the yes-once gate (repeat ERR-003/013): "→ ST-180 (DEAD) — outcome
  is PERMANENT, error_class := class" — no timer clear;
- the budget check: "→ ST-180 (DEAD), error_class := class" — no
  timer clear, although [AC-106] pins exactly that landing ("ST-180
  with `urls.last_error_class` recorded and
  `urls.next_attempt_mono=NULL`") and [CFG-020] cites §3 for it;
- the PERMANENT branch: "→ ST-180 immediately
  (`urls.last_error_class` recorded)" — again no timer clear.

[R-232], restating the once-gate landing in the same section, has
the same omission ("PERMANENT (ST-180, `last_error_class` := that
class)").

Every sibling representation of these landings carries the pair —
the [DOC-09 §4] rows, the [DOC-13 §1] taxonomy rows, [FR-021],
[FR-052]'s budget clause, and [CFG-020] — and the "non-NULL
`next_attempt_mono` only in ST-150" hygiene [DOC-11 §1], [AC-085]
requires the timer cleared on every DEAD landing. An implementer
coding the §3 pseudocode literally could leave a stale backoff
timer armed on a DEAD record — the same residual-summary defect
the preceding bug hunts corrected in [DOC-09 §4], the [DOC-13 §1]
table, [R-131] and [R-402], left in the normative retry procedure
itself.

The check scopes each assertion to its own branch of the §3 code
block (and to the [R-232] block), so a timer clear stated for one
landing cannot satisfy another. Paths resolve from __file__ so the
suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC13 = ROOT / "spec" / "14-error-taxonomy-and-retry.md"

TIMER_NULL = re.compile(r"(?:urls\.)?`?next_attempt_mono`?\s*(?::=|=)\s*NULL")


def _section3():
    """[DOC-13 §3] text, whitespace-normalized (prose wraps lines)."""
    text = DOC13.read_text()
    start = text.index("## 3. Retry decision procedure")
    end = text.index("## 4. Dead-letter semantics")
    return " ".join(text[start:end].split())


def _segment(block, start_marker, end_marker):
    start = block.index(start_marker)
    end = block.index(end_marker, start)
    return block[start:end]


def main():
    section = _section3()
    # The normative pseudocode is the first fenced block in §3.
    code = section[section.index("```") + 3:section.index("```", section.index("```") + 3)]
    bad = []

    branches = [
        ("yes-once gate (repeat ERR-003/ERR-013)",
         _segment(code, "if class ∈ urls.once_retried_classes:",
                  "append class to urls.once_retried_classes"),
         ("ST-180", "error_class := class")),
        ("budget check (attempts ≥ CFG-020)",
         _segment(code, "if attempts ≥ CFG-020:", "else:"),
         ("ST-180", "error_class := class")),
        ("PERMANENT outcome",
         code[code.index("on PERMANENT outcome:"):],
         ("ST-180", "urls.last_error_class")),
    ]
    for name, segment, required in branches:
        for req in required:
            if req not in segment:
                bad.append(f"{name}: §3 pseudocode branch lost its "
                           f"'{req}' landing text")
        if not TIMER_NULL.search(segment):
            bad.append(f"{name}: no `next_attempt_mono=NULL` timer clear "
                       "in the [DOC-13 §3] pseudocode branch")

    r232 = _segment(section, "- R-232:", "- R-231:")
    if not TIMER_NULL.search(r232):
        bad.append("[R-232]: no `next_attempt_mono=NULL` timer clear in "
                   "its PERMANENT/ST-180 landing")

    assert not bad, "[DOC-13 §3] ST-180 landings missing timer clear:\n  " + \
        "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc13_s3_pseudocode_landings_carry_timer():
    assert main() == 0
