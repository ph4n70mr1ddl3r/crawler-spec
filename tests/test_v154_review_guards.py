#!/usr/bin/env python3
"""Regression guards for the v1.54.0 review pass.

Defects pinned here (consistency / unambiguity / correctness):

1. [DOC-13 §1] ERR-018 row claimed "no ERR-018 arises from a robots
   exchange" while [DOC-08 §2.2] lists an "[ERR-018] hop-wait abort" as
   a robots-fetch terminal outcome (the exchange's own redirect hop)
   and [DOC-09 §4] scope rule (4) lists an "ERR-018-terminated chain".
   [AC-198] pins the partition.
2. [DOC-06 §1] [R-003] called the ß->`ss` mapping "non-transitional
   processing"; UTS-46 non-transitional retains ß (punycode xn--zca) —
   the ß->ss mapping is the transitional deviation-character mapping.
   [AC-199] pins it.
3. [DOC-14] [V-3] cited "1e-06 not 0.000001 for 10⁻⁶" as ECMAScript
   Number::toString — ECMAScript renders 1e-6 as 0.000001 and switches
   to exponential only below 10⁻⁶ (1e-7) and at/above 10²¹ (1e+21);
   string escaping was unpinned (literal UTF-8 vs \\uXXXX).
   [AC-200] pins both.
4. [DOC-16 §2] [R-400] cited RFC 9204 (QPACK) instead of RFC 8190
   (the special-purpose registry update). [AC-201] pins it.
5. [DOC-06 §2] step 3 attributed the all-hex IPv4-tail expansion to
   "RFC 5952 §5's recommendation against mixed notation"; §5 permits,
   and for IPv4-mapped well-known prefixes recommends, mixed notation.
   [AC-202] pins it.
6. [DOC-07 §3] [R-050] ("Only ST-100 records are visible to the
   Scheduler") and [DOC-03] C2 (bare `due_at_mono ≤ now` candidacy)
   conflicted with [DOC-12 §1] ST-140/ST-150 promotions and wake reads.
   [AC-203] pins both.
7. [DOC-07 §4] [R-062] yes-once budget parenthetical omitted its own
   source-side dual guard. [AC-204] pins it.
8. Coverage/counts: 224 defined / 222 live (001–233); README 65 files
   and band AC-050–AC-233; SUMMARY.md AC-count parenthetical corrected.

Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_doc13_err018_row_robots_redirect_hop_abort():
    doc13 = _read("14-error-taxonomy-and-retry.md")
    row = next(ln for ln in doc13.splitlines() if ln.startswith("| ERR-018"))
    assert "no ERR-018 arises from a robots exchange" not in row
    assert "including a redirect hop of a robots.txt exchange" in row
    assert ("instead aborts the exchange, moving the Host to "
            "UNKNOWN/deferral with no FetchResult and no URL landing") in row
    # the normative homes still list the robots-exchange ERR-018 outcome
    assert "[ERR-018] hop-wait abort" in _read("09-politeness-and-robots.md")
    assert "ERR-018-terminated chain" in _read("10-fetching-spec.md")


def test_r003_transitional_processing():
    doc06 = _read("07-url-model-and-normalization.md")
    assert "**non-transitional** processing — U+00DF ß maps to `ss`" not in doc06
    r003 = next(ln for ln in doc06.splitlines() if ln.startswith("- R-003:"))
    assert "**transitional** mapping flag" in r003
    assert "IDNA2008 label validation" in r003
    assert "U+00DF ß maps to `ss`, never to `xn--zca`" in r003
    assert "non-transitional processing would retain ß" in r003


def test_v3_ecmascript_rendering_and_string_escaping():
    cfg = _read("15-configuration.md")
    v3 = next(ln for ln in cfg.splitlines() if ln.startswith("- V-3:"))
    assert "`1e-06` not `0.000001`" not in v3
    assert "`1e-7` not `0.0000001` for 10⁻⁷" in v3
    assert "below 10⁻⁶ and at or above 10²¹" in v3
    assert "ECMAScript `Number::toString` rendering" in v3
    assert "strings escaped per ECMAScript `JSON.stringify`" in v3


def test_r400_rfc8190():
    sec = _read("17-security-and-abuse-prevention.md")
    assert "RFC 6890/9204" not in sec
    assert "RFC 6890 as updated by RFC 8190" in sec


def test_doc06_step3_rfc5952_citation():
    doc06 = _read("07-url-model-and-normalization.md")
    assert "recommendation against" not in doc06
    assert "RFC 5952 §5 permits, and for well-known" in doc06
    assert "this KB's canonicalization choice" in doc06


def test_r050_and_c2_candidacy():
    doc07 = _read("08-url-lifecycle-state-machine.md")
    r050 = next(ln for ln in doc07.splitlines() if ln.startswith("- R-050:"))
    assert "Only ST-100 records are visible to the Scheduler." not in r050
    assert "dispatch candidates" in r050 and "ST-140 and ST-150" in r050
    doc03 = _read("04-architecture.md")
    assert "Candidacy: `state = ST-100` with non-NULL `due_at_mono ≤ now`" in doc03


def test_r062_yes_once_dual_guard():
    doc07 = _read("08-url-lifecycle-state-machine.md")
    r062 = doc07.split("- R-062:")[1]
    assert ("(budget check: if `attempts` < [CFG-020] → ST-150 with backoff, else\n"
            "  ST-180)") not in r062
    assert "as conditioned by the dual guard above" in r062
    assert "source itself landed ST-150" in r062


def test_ac198_204_and_counts():
    ac = _read("18-acceptance-criteria.md")
    for n in range(198, 205):
        assert re.search(rf"^- AC-{n}:", ac, re.M), f"AC-{n} missing"
    assert "AC-198–AC-204 were added in v1.54.0" in ac
    defined = re.findall(r"^- AC-\d+:", ac, re.M)
    assert len(defined) == 224
    assert "all 224 defined criteria (001–233 minus the nine retired-and-absent numbers" in ac
    live = [m.group(1) for m in re.finditer(r"^- (AC-\d+):", ac, re.M)
            if m.group(1) not in ("AC-165", "AC-078")]
    assert len(live) == 222


def test_versions_readme_and_summary():
    for p in sorted(SPEC.glob("*.md")):
        assert "version: 1.57.0" in p.read_text(), p.name
    readme = _read("README.md")
    assert "(65 files;" in readme
    assert "AC-050–AC-233 except AC-062" in readme
    assert "## 1.54.0 — 2026-12-30" in _read("19-changelog.md")
    summary = (ROOT / "SUMMARY.md").read_text()
    assert "224 defined criteria" in summary
    assert "37-39, 44-49, 78, 165" not in summary
    assert "all 207 guard tests pass" in summary


def main():
    test_doc13_err018_row_robots_redirect_hop_abort()
    test_r003_transitional_processing()
    test_v3_ecmascript_rendering_and_string_escaping()
    test_r400_rfc8190()
    test_doc06_step3_rfc5952_citation()
    test_r050_and_c2_candidacy()
    test_r062_yes_once_dual_guard()
    test_ac198_204_and_counts()
    test_versions_readme_and_summary()
    print("PASS: v1.54.0 review guards")


if __name__ == "__main__":
    main()
