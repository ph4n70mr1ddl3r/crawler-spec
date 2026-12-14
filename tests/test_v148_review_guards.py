#!/usr/bin/env python3
"""Regression guards for the v1.48.0 review pass.

Twenty-five residual defects across DOC-06..DOC-17 and the verification
mirror, all in the established classes (residual-summary drift,
undefined boundary, precedence gap, stale count, fixture arithmetic):

Normative-formula / boundary:
1. [R-111] *computed* re-advanced the host window at completion time
   (a small Retry-After doubled the window) — now anchored at dispatch.
2. [DOC-12 §4] `interval_ms` had no rounding rule for an INT ms
   timestamp; [DOC-13 §3] `now + delay` likewise — both now `ceil`.
3. [DOC-14 CFG-011] closed form undefined at `consecutive_failures=0`
   — the 0-branch is now stated.
4. [DOC-12 §1] candidacy omitted the ST-150 promotion and the
   NULL-`due_at_mono` boundary.

Residual summaries / omitted landings:
5. [DOC-07 §1] ST-140 gloss blanket-claimed "artifacts stored".
6. [DOC-13 §1] ERR-003 row dropped the second-occurrence
   `consecutive_failures` carve-out its ERR-013 sibling carries.
7. [DOC-13 §1] ERR-009 was the only row with no landing contract.
8. [DOC-13 §1] ERR-004 row + AC-173 truncated [R-400]'s reject list
   (198.18.0.0/15, 240.0.0.0/4, 192.0.0.0/24) and dropped unwrapping.
9. [DOC-11] T-2 + `due_at_mono` comment omitted the ST-180 NULL;
   T-2's charset parenthetical omitted the XML-declaration step.
10. [DOC-10 §3] title/description/canonical_url/lang had no
    absent-element shape (byte-identical artifact JSON [R-157]).
11. [DOC-09 §4] row 19's position contradicted first-match vs scope
    rule (2) for co-firing loop+gate hops — annotated in-cell.
12. [DOC-09 §6] `payload_sha256` "stored/discarded" slash ambiguity.
13. [DOC-06 §4]/[CFG-039] PREFIX_LIST root-entry gloss contradicted
    its own predicate for `//` paths.
14. [DOC-08 §2.1] ms-unit inventory omitted [CFG-036].
15. [DOC-08 §3] `/robots.txt` exemption boundary (exact path? query?
    hops?) was undefined.

Precedence / recognition:
16. Trap filters vs enqueue-time caps: both-fire precedence unstated
    — caps now evaluated after filters 1–4 [DOC-06 §5].
17. IPv4-literal spellings (`2130706433`, `127.1`) asserted but the
    WHATWG recognition/out-of-range rules were undefined [DOC-06 §2].

Acceptance-criteria defects:
18. AC-093/AC-120(b) omitted [R-062]'s source-landing guard.
19. AC-079/AC-126 moved ST-150→ST-190 directly (no such edge) —
    now promotion-then-exclude.
20. AC-126(c) "global cap decrements when records complete" —
    completions stay non-EXCLUDED.
21. AC-127 fixture [CFG-020]=2 made its ERR-002 contrast unreachable
    — now 3.
22. AC-128 fixture `attempts=3` unreachable under [R-232] — now 2.
23. AC-139 invented an [R-144] UNCHANGED sub-case that cannot occur.
24. AC-165 tombstone rationale contradicted [DOC-15 §1] (upserts DO
    move the partition); AC-122 chain duplicated ST-130.
25. AC-182 + verify mirror named `next_allowed_fetch_at` (no `_mono`);
    verify's AC-144 section still counted 173 through AC-182; the
    304-multiplier "stays at 4×base" phrasings survived the v1.46.0
    "capped at" ban in the verification tables.

Paths resolve from __file__ so the suite runs from any cwd.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_r111_computed_anchored_at_dispatch():
    """[R-111]'s *computed* must be anchored at the dispatch-time
    window (applied once), never a second advance at completion."""
    doc08 = _read("09-politeness-and-robots.md")
    assert "max(window_before_dispatch, dispatch_now)" in doc08
    assert "applied exactly **once** at dispatch" in doc08
    assert "never a second advance applied to the current window" in doc08
    assert "recomputed at completion time" not in doc08


def test_st140_gloss_conditioned():
    """[DOC-07 §1]'s ST-140 gloss must not blanket-claim artifacts:
    stored non-HTML completes with no artifacts [T-4]."""
    doc07 = _read("08-url-lifecycle-state-machine.md")
    assert "artifacts stored for parseable pages" in doc07
    assert "completes with no artifacts [T-4]" in doc07
    assert "Parsed, extracted, artifacts stored." not in doc07


def test_ceil_on_int_ms_timestamps():
    """[DOC-12 §4] interval_ms and [DOC-13 §3] backoff landing must
    `ceil` into INT millisecond timestamps (DOC-08 §4's rule)."""
    doc12 = _read("13-scheduling-and-recrawl.md")
    doc13 = _read("14-error-taxonomy-and-retry.md")
    assert "interval_ms     = ceil(1000 × interval_s)" in doc12
    assert "next_attempt_mono = now + ceil(delay)" in doc13
    assert "next_attempt_mono = now + delay  " not in doc13


def test_doc12_candidacy_null_and_promotion():
    """[DOC-12 §1] candidacy must state the non-NULL boundary and fold
    the ST-150 promotion into the candidacy definition."""
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "only ST-100 records with non-NULL" in doc12
    assert "never compares due" in doc12
    assert "ST-150 records\nbecome candidates only via the promotion" in doc12


def test_cfg011_zero_branch():
    """[CFG-011]'s closed form must define the cf=0 case as 0
    ([DOC-08 §4]'s ternary), not [CFG-023]^-1."""
    cfg = _read("15-configuration.md")
    assert "0 when `consecutive_failures(h)=0`" in cfg


def test_err003_counter_carveout():
    """[DOC-13 §1] ERR-003 must exclude the second (PERMANENT-
    converted) occurrence from the increment, like ERR-013."""
    doc13 = _read("14-error-taxonomy-and-retry.md")
    assert ("not for the second occurrence converted to PERMANENT "
            "nor for a cert verification failure") in doc13
    ac = _read("18-acceptance-criteria.md")
    assert "NOT incremented for the second occurrence converted to PERMANENT" in ac


def test_err009_landing_contract():
    """[DOC-13 §1] ERR-009 must state its landing (SUCCESS outcome,
    ST-130→ST-140, no artifacts, never a FetchResult class)."""
    doc13 = _read("14-error-taxonomy-and-retry.md")
    row = [ln for ln in doc13.splitlines() if ln.startswith("| ERR-009")][0]
    for frag in ("parse_ok=false", "outcome remains SUCCESS",
                 "no `page_artifacts` row", "ST-130→ST-140",
                 "never `fetch_events.error_class`"):
        assert frag in row, frag


def test_err004_full_reject_list_everywhere():
    """ERR-004's row, AC-173 and its verify mirror must carry the
    full [R-400] enumeration incl. unwrapping (fail-closed)."""
    doc13 = _read("14-error-taxonomy-and-retry.md")
    ac = _read("18-acceptance-criteria.md")
    verify = (ROOT / "verify_spec_test.md").read_text()
    for name, text in (("DOC-13", doc13), ("DOC-17", ac), ("verify", verify)):
        for frag in ("198.18.0.0/15", "240.0.0.0/4", "192.0.0.0/24",
                     "6to4", "NAT64", "::ffff:0:0/96"):
            assert frag in text, f"{name} missing {frag}"
    assert "a documentation range, or a [CFG-041] entry" not in doc13


def test_t2_st180_due_and_charset_xml_step():
    """[T-2] must state the ST-180 `due_at_mono` := NULL disposition
    and the XML-declaration step of [R-142] detection."""
    doc11 = _read("12-storage-model.md")
    t2_start = doc11.index("- T-2:")
    t2 = doc11[t2_start:doc11.index("- T-3:", t2_start)]
    assert "on an ST-180 landing `due_at_mono` := NULL" in t2
    assert "XML declaration (`application/xhtml+xml` only)" in t2
    assert "NULL on every ST-180 landing" in doc11


def test_doc10_absent_shapes():
    """[DOC-10 §3] title/description/canonical_url/lang must define
    the absent-element shape (byte-identical artifact JSON)."""
    doc10 = _read("11-parsing-and-extraction.md")
    for field in ("| title |", "| description |", "| canonical_url |",
                  "| lang |"):
        row = [ln for ln in doc10.splitlines() if ln.startswith(field)][0]
        assert "absent when" in row, field


def test_doc09_row19_post_gate_annotation():
    """[DOC-09 §4] row 19 must carry its post-gate caveat in-cell so
    a top-down reader cannot classify a doubly-failing hop ERR-011."""
    doc09 = _read("10-fetching-spec.md")
    row19 = [ln for ln in doc09.splitlines()
             if ln.startswith("| 3xx non-followable")][0]
    assert "per scope rule (2)" in row19
    assert "a hop failing a gate classifies by that gate" in row19
    assert ("null when no payload was stored (a received-but-discarded "
            "body") in doc09
    assert "stored/discarded" not in doc09


def test_prefix_list_root_gloss():
    """[DOC-06 §4] and [CFG-039]: a `/` entry matches the root and
    `//`-prefixed paths (the predicate applied literally)."""
    for name in ("07-url-model-and-normalization.md",
                 "15-configuration.md"):
        text = _read(name)
        assert "matches the root path and any path beginning with `//`" in text, name
        assert "matches only the root" not in text, name


def test_doc08_units_inventory_and_robots_exemption():
    """[DOC-08 §2.1] lists [CFG-036] among ms durations; §3 scopes
    the /robots.txt exemption to exact path, (a) only."""
    doc08 = _read("09-politeness-and-robots.md")
    assert "[CFG-035], [CFG-036])" in doc08
    assert "path is exactly `/robots.txt`" in doc08
    assert "this exemption applies at (a) only" in doc08
    assert "the `/robots.txt` URI itself" not in doc08


def test_trap_caps_precedence_and_ipv4_recognition():
    """[DOC-06 §5] caps run after filters 1–4; §2 step 3 defines
    WHATWG IPv4 recognition and the out-of-range disposition."""
    doc06 = _read("07-url-model-and-normalization.md")
    assert "evaluated **after** filters 1–4" in doc06
    assert "failing both a\ntrap filter and a cap" in doc06
    assert "Recognition follows WHATWG URL" in doc06
    assert "is not kept as a reg-name" in doc06


def test_ac093_ac120_source_guard():
    """AC-093/AC-120(b) must condition the RETRYABLE upsert ST-150
    landing on the source landing ST-150 with a timer [R-062]."""
    ac = _read("18-acceptance-criteria.md")
    frag = "the source itself landed ST-150 with a non-NULL `next_attempt_mono` to mirror"
    assert ac.count(frag) >= 2, ac.count(frag)


def test_ac079_ac126_promotion_then_exclude():
    """AC-079/AC-126 must not move ST-150 directly to ST-190 (no such
    edge): promotion ST-150→ST-100 first, then the dispatch gate."""
    ac = _read("18-acceptance-criteria.md")
    assert "first promoted ST-150→ST-100 on backoff elapsed" in ac
    assert "moves the ST-150 record to ST-190" not in ac
    assert "moves the remaining ST-150 record to ST-190" not in ac
    assert "decrements when ST-100/ST-150 records complete" not in ac
    verify = (ROOT / "verify_spec_test.md").read_text()
    assert "decrements when ST-100/ST-150 records complete" not in verify


def test_ac127_ac128_fixture_arithmetic():
    """AC-127's ERR-002 contrast needs [CFG-020]=3 (at 2 the budget
    lands ST-180); AC-128's attempts=3 is unreachable under [R-232]."""
    ac = _read("18-acceptance-criteria.md")
    assert "With [CFG-020]=3, a URL in ST-150 bearing" in ac
    assert "would land ST-150 by budget" in ac
    assert "`attempts=2` from two prior ERR-003 outcomes" in ac
    assert "`attempts=3` from prior RETRYABLE ERR-003" not in ac


def test_ac139_no_r144_unchanged_subcase():
    """AC-139 must not invent an [R-144] UNCHANGED sub-case: the
    refetch completes SUCCESS or PERMANENT/ERR-014 only."""
    ac = _read("18-acceptance-criteria.md")
    assert "UNCHANGED sub-case of the [R-144]" not in ac
    assert "has no UNCHANGED branch (fresh 2xx → SUCCESS" in ac


def test_ac165_tombstone_and_ac122_chain():
    """AC-165's rationale must not claim upserts never move the
    partition ([DOC-15 §1] says they do); AC-122's chain must not
    duplicate ST-130."""
    ac = _read("18-acceptance-criteria.md")
    assert "which upsert landings never move" not in ac
    assert "upsert creations/overwrites are in [DOC-15 §1]'s partitioned" in ac
    assert "ST-180→ST-130→ST-130" not in ac


def test_verify_count_and_multiplier_phrasing():
    """verify's AC-144 section must state 174 through AC-183; no live
    text may cap the interval at 4×base (multiplier, before jitter)."""
    verify = (ROOT / "verify_spec_test.md").read_text()
    ac = _read("18-acceptance-criteria.md")
    assert "174 defined criteria" in verify
    assert "173 defined criteria" not in verify
    for name, text in (("DOC-17", ac), ("verify", verify)):
        assert "stays at 4×base" not in text, name
        assert "up to 4 × base" not in text, name
        assert "doubles the interval up to 4 × [CFG-025]" not in text, name
    assert "next_allowed_fetch_at)" not in ac
    assert "next_allowed_fetch_at)" not in verify


def main():
    test_r111_computed_anchored_at_dispatch()
    test_st140_gloss_conditioned()
    test_ceil_on_int_ms_timestamps()
    test_doc12_candidacy_null_and_promotion()
    test_cfg011_zero_branch()
    test_err003_counter_carveout()
    test_err009_landing_contract()
    test_err004_full_reject_list_everywhere()
    test_t2_st180_due_and_charset_xml_step()
    test_doc10_absent_shapes()
    test_doc09_row19_post_gate_annotation()
    test_prefix_list_root_gloss()
    test_doc08_units_inventory_and_robots_exemption()
    test_trap_caps_precedence_and_ipv4_recognition()
    test_ac093_ac120_source_guard()
    test_ac079_ac126_promotion_then_exclude()
    test_ac127_ac128_fixture_arithmetic()
    test_ac139_no_r144_unchanged_subcase()
    test_ac165_tombstone_and_ac122_chain()
    test_verify_count_and_multiplier_phrasing()
    print("v148 review guards: OK")


if __name__ == "__main__":
    sys.exit(main())
