#!/usr/bin/env python3
"""Regression: [DOC-17]'s hop-gate criteria must state their ST-180 field landing.

The four per-hop gates of [R-131] — DNS+SSRF (ERR-004), Scope
[R-030] (ERR-015), robots (ERR-017) and URL blocklist (ERR-019) —
each terminate a redirect chain PERMANENT with the source URL
landing in ST-180. Every normative representation of that landing
carries the field pair `urls.last_error_class='<class>'` and
`urls.next_attempt_mono=NULL`: [R-131] itself, [R-030], [R-402],
[FR-004], [FR-021]'s generic hop-gate landing, [FR-031], the
[DOC-09 §4] hop rows, the [DOC-13 §1] ERR-004/015/017/019 taxonomy
rows, and the later acceptance criteria that pin the same landings
([AC-017], [AC-055], [AC-147], [AC-148], [AC-149]).

The primary [DOC-17] criteria for those gates state the landing
bare, as "source URL -> ST-180" with no field pair at all:

- AC-015 (robots DISALLOW hop, ERR-017);
- AC-056(c) and AC-067's hop sentence (blocklist hop, ERR-019);
- AC-068 (out-of-scope hop, ERR-015);
- AC-069 (SSRF hop, ERR-004);
- AC-070's DISALLOW half (pre-send robots flip, ERR-017) — whose
  own UNKNOWN half in the same criterion states the full pair for
  its ST-180 landing, so the two halves of one criterion disagree
  on what the DEAD landing records.

[DOC-13 §4] requires ST-180 records to retain the error class of
the outcome that entered them, and the "non-NULL
`next_attempt_mono` only in ST-150" hygiene [DOC-11 §1], [AC-085]
requires the timer cleared. An implementer (or conformance suite)
following these criteria alone passes them with the class
unrecorded on the DEAD record and a stale backoff timer still
armed on it — the same residual-summary defect the preceding bug
hunts corrected in [DOC-13 §1], [DOC-09 §4], [R-131], [R-402],
[DOC-13 §3] and [R-030], left in the acceptance criteria those
rules are cited against ([FR-021] and [FR-031] both cite
[AC-015]/[AC-068]/[AC-069] for exactly these landings).

The check scopes each assertion to its own statement within its
criterion — AC-056(c), AC-067's hop sentence, and AC-070's
DISALLOW half are segmented so a pair stated for a neighbouring
case (notably AC-070's ERR-010 pair) cannot satisfy them — and
requires the adjacent pair plus the core classification
(PERMANENT, the gate's ERR class, no-fetch) to survive. Paths
resolve from __file__ so the suite runs from any cwd.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC17 = ROOT / "spec" / "18-acceptance-criteria.md"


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


# (label, criterion, segment start, segment end, ERR class, core tokens)
STATEMENTS = [
    ("AC-015 robots DISALLOW hop", "AC-015", "- AC-015:", None,
     "ERR-017", ("outcome=PERMANENT", "error_class=ERR-017",
                 "target is never fetched")),
    ("AC-056(c) blocklist hop", "AC-056", "(c)", None,
     "ERR-019", ("outcome=PERMANENT", "error_class=ERR-019",
                 "target never fetched")),
    ("AC-067 blocklist hop sentence", "AC-067",
     "A redirect hop target matching the blocklist", None,
     "ERR-019", ("PERMANENT/ERR-019", "target never fetched")),
    ("AC-068 out-of-scope hop", "AC-068", "- AC-068:", None,
     "ERR-015", ("outcome=PERMANENT", "error_class=ERR-015",
                 "target is never fetched")),
    ("AC-069 SSRF hop", "AC-069", "- AC-069:", None,
     "ERR-004", ("outcome=PERMANENT", "error_class=ERR-004",
                 "target is never fetched")),
    ("AC-070 DISALLOW (pre-send flip) half", "AC-070", "- AC-070:",
     "A change to UNKNOWN", "ERR-017",
     ("outcome=PERMANENT", "error_class=ERR-017", "no request sent")),
]


def main():
    bad = []
    blocks = {}
    for label, ac, start, end, err, core in STATEMENTS:
        if ac not in blocks:
            blocks[ac] = _ac_block(ac)
        segment = _segment(blocks[ac], start, end)
        landing = re.compile(
            rf"`urls\.last_error_class='{err}'` and "
            rf"`(?:urls\.)?next_attempt_mono=NULL`")
        if not landing.search(segment):
            bad.append(
                f"{label}: no field landing "
                f"`urls.last_error_class='{err}'` and "
                "`next_attempt_mono=NULL` in the [DOC-17] statement")
        if "ST-180" not in segment:
            bad.append(f"{label}: no ST-180 destination stated")
        for required in core:
            if required not in segment:
                bad.append(
                    f"{label}: core classification lost: "
                    f"'{required}' is missing from the statement")
    assert not bad, "[DOC-17] hop-gate landings missing field pair:\n  " + \
        "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_doc17_hop_gate_landings_carry_fields():
    assert main() == 0
