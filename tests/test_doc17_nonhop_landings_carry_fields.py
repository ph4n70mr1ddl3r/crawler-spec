#!/usr/bin/env python3
"""Regression: [DOC-17]'s non-hop ST-180 criteria must state their field landing.

Every normative representation of a PERMANENT / budget-exhausted landing
in ST-180 carries the field pair: the DEAD record retains the outcome's
error class in `urls.last_error_class` ([DOC-13 §4]) and its backoff
timer is cleared, `urls.next_attempt_mono=NULL` — the column is
non-NULL only in ST-150 ([DOC-11 §1], [AC-085]). The governing rows
state it for each case pinned here:

- ERR-008 (non-HTML type outside the effective allowed list):
  [DOC-09 §4] and the [DOC-13 §1] ERR-008 row both land ST-180 with
  `urls.last_error_class='ERR-008'` and `urls.next_attempt_mono=NULL`.
- ERR-016 (header block over 64 KiB): [DOC-09 §4] and the [DOC-13 §1]
  ERR-016 row both land ST-180 with
  `urls.last_error_class='ERR-016'` and `urls.next_attempt_mono=NULL`.
- The [R-232] yes-once gate (ERR-003/ERR-013 repeat, and the [R-062]
  redirect final-target upsert path): the [DOC-13 §3] procedure's
  once-listed branch lands ST-180 PERMANENT with the class recorded
  and `next_attempt_mono = NULL`, as does its budget-exhausted branch;
  [R-232] states the same pair (`last_error_class` := that class,
  `next_attempt_mono` := NULL).

The primary [DOC-17] criteria for those landings state the destination
bare — "the URL → ST-180", "moves to ST-180", "lands the target in
ST-180" — with no field pair at all, except AC-095, which records the
class on its second-ERR-003 landing but omits the timer clear (its
own first-occurrence half states a backoff timer for ST-150, so the
two halves of one criterion imply different field hygiene):

- AC-029 (ERR-008): no class, no timer clear.
- AC-063 (ERR-016): no class, no timer clear.
- AC-093 ([R-062] upsert): neither ST-180 branch — the once-listed
  PERMANENT landing nor the budget-exhausted "else ST-180" landing —
  records the outcome's class or clears the timer.
- AC-095 (ordinary path, second ERR-003): class recorded, timer
  clear omitted.
- AC-127 (first re-dispatch after ST-150→ST-100, ERR-003 class
  already listed): no class, no timer clear — although its sibling
  fixture AC-095 pins the identical second-occurrence landing with
  the class recorded.

An implementer (or conformance suite) following these criteria alone
passes them with the class unrecorded on the DEAD record (violating
[DOC-13 §4]'s retain-the-class rule) and a stale backoff timer still
armed on it (violating the non-NULL-only-in-ST-150 hygiene [AC-085])
— the same residual-summary defect the preceding bug hunts corrected
in [DOC-13 §1], [DOC-09 §4], [R-131], [R-402], [DOC-13 §3], [R-030]
and the [DOC-17] hop-gate criteria, left in the criteria that pin
the ERR-008, ERR-016 and yes-once-gate landings.

Citation-carrying summaries outside [DOC-17] (e.g. [FR-041], which
classifies ERR-008 and defers to [DOC-13 §1]) are out of scope: this
test pins the conformance fixtures themselves, segmented per
statement within AC-093/AC-095/AC-127 so a pair stated for a
neighbouring case (AC-095's first-occurrence ST-150 timer, AC-127's
ST-150 contrast) cannot satisfy another. For AC-093's branches the
pair is generic ("set to the outcome's class") because the upsert
outcome class varies by fixture. Paths resolve from __file__ so the
suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC17 = ROOT / "spec" / "18-acceptance-criteria.md"

GENERIC_PAIR = re.compile(
    r"`urls\.last_error_class` set to the outcome's class and "
    r"`urls\.next_attempt_mono=NULL`")


def _ac_block(ac):
    """One `- AC-nnn:` criterion body, whitespace-normalized."""
    text = DOC17.read_text()
    m = re.search(rf"^- {ac}:.*?(?=^- AC-\d+:|\Z)", text, re.M | re.S)
    assert m, f"{ac} not found in [DOC-17]"
    return " ".join(m.group(0).split())


def _segment(block, start_marker, end_marker=None):
    start = block.index(start_marker)
    if end_marker is None:
        return block[start:]
    return block[start:block.index(end_marker, start)]


def _literal_pair(err):
    return re.compile(
        rf"`urls\.last_error_class='{err}'` and "
        rf"`(?:urls\.)?next_attempt_mono=NULL`")


# (label, criterion, segment start, segment end, pair regex, pair
#  description, core tokens that must survive)
STATEMENTS = [
    ("AC-029 ERR-008 landing", "AC-029", "- AC-029:", "## State machine",
     _literal_pair("ERR-008"),
     "`urls.last_error_class='ERR-008'` and `urls.next_attempt_mono=NULL`",
     ("stores no blob", "error_class=ERR-008",
      "with [CFG-028]=true the payload is stored")),
    ("AC-063 ERR-016 landing", "AC-063", "- AC-063:", None,
     _literal_pair("ERR-016"),
     "`urls.last_error_class='ERR-016'` and `urls.next_attempt_mono=NULL`",
     ("outcome=PERMANENT", "error_class=ERR-016", "no payload is persisted",
      "no fetch_worker is held")),
    ("AC-093 upsert once-listed landing", "AC-093", "- AC-093:",
     "; the once-retried-classes check takes precedence",
     GENERIC_PAIR,
     "`urls.last_error_class` set to the outcome's class and "
     "`urls.next_attempt_mono=NULL`",
     ("lands the target in ST-180 (PERMANENT)", "not ST-150",
      "already listed in the target's `once_retried_classes`")),
    ("AC-093 upsert budget-exhausted landing", "AC-093",
     "and the budget check applies **as conditioned by [R-062]**",
     "A literal implementation",
     GENERIC_PAIR,
     "`urls.last_error_class` set to the outcome's class and "
     "`urls.next_attempt_mono=NULL`",
     ("the landing is ST-150", "ST-180 with `urls.last_error_class`")),
    ("AC-095 second ERR-003 landing", "AC-095",
     "A second retryable ERR-003", "A plain retryable class",
     _literal_pair("ERR-003"),
     "`urls.last_error_class='ERR-003'` and `urls.next_attempt_mono=NULL`",
     ("is PERMANENT", "no further retry")),
    ("AC-127 re-dispatch ERR-003 landing", "AC-127",
     "a subsequent RETRYABLE ERR-003 outcome",
     "whereas a different retryable class",
     _literal_pair("ERR-003"),
     "`urls.last_error_class='ERR-003'` and `urls.next_attempt_mono=NULL`",
     ("lands ST-180 (PERMANENT)", "already listed")),
]


def main():
    bad = []
    blocks = {}
    for label, ac, start, end, pair, pair_desc, core in STATEMENTS:
        if ac not in blocks:
            blocks[ac] = _ac_block(ac)
        segment = _segment(blocks[ac], start, end)
        if not pair.search(segment):
            bad.append(
                f"{label}: no field landing {pair_desc} in the "
                f"[DOC-17] statement")
        if "ST-180" not in segment:
            bad.append(f"{label}: no ST-180 destination stated")
        for required in core:
            if required not in segment:
                bad.append(
                    f"{label}: core classification lost: "
                    f"'{required}' is missing from the statement")
    assert not bad, "[DOC-17] non-hop landings missing field pair:\n  " + \
        "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc17_nonhop_landings_carry_fields():
    assert main() == 0
