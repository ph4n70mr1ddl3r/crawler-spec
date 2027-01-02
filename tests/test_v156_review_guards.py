#!/usr/bin/env python3
"""Regression guards for the v1.56.0 review pass.

Defects pinned here (consistency / unambiguity / correctness / completeness):

1. [DOC-12 §3] dispatch-loop prose restated the /robots.txt exemption without
   the initial-fetch scope of [DOC-08] §3(a)/(c), [FR-011(d)] and [AC-212].
   A recrawl re-check is gated. [AC-216] pins it.
2. [AC-036] cited [R-103]/[R-062]/DEAD-reset (a mis-pasted next_attempt_mono
   clearing list) as unit-releasing exits from {ST-110, ST-120}, none of which
   touches those states; correct exits and the [R-051] await exception now
   stated. [AC-217] pins it.
3. [AC-126]'s 2×ST-100 + 1×ST-150 fixture said the remaining (ST-100) record
   was "first promoted ST-150→ST-100" and compressed a retry as an illegal
   ST-150→ST-130→ST-140 path. [AC-218] pins it.
4. [DOC-09 §4] transport-failure row claimed `content_type` is null on the
   "FetchResult/fetch_events row" — fetch_events has no content_type column.
   [AC-219] pins it.
5. [DOC-06 §1] [R-001] accepted scheme ∈ {http, https} regardless of the
   configured allowed_schemes [CFG-003]. [AC-220] pins it.
6. [DOC-14] [CFG-006]'s bare upsert "is exempt" read as permanent exemption
   from the per-domain count, contradicting [FR-005]. [AC-221] pins it.
7. [DOC-15 §1] [R-240] "Counters are monotonic" contradicted §4's reset on
   restart. [AC-222] pins it.
8. [DOC-09 §4]/[DOC-13 §1] ERR-010 and ERR-018 hop rows omitted the refused-hop
   `redirect_chain` and/or no-URL-Record clauses their siblings carry; [AC-017],
   [AC-070], [AC-123(b)] aligned. [AC-223] pins it.
9. [DOC-07 §4] [R-062] left new-target `attempts`/`priority` defaults implicit
   ([FR-013] called DEFAULT 500 only defensive). [AC-224] pins it.
10. [DOC-11 §1]/[FR-042] `raw_first_seen` had no ingestion writer rule.
    [AC-225] pins it.
11. Hygiene: [DOC-01] retired-tombstone wording, [DOC-06] R-0xx block listing,
    glossary Fetch-cycle usage list, [CFG-015] `[DOC-03 §Deployment]` notation
    and range wording.

Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def _norm(text):
    return " ".join(text.split())


def _ac(ac_id):
    ac = _read("18-acceptance-criteria.md")
    m = re.search(rf"^- {ac_id}:.*?(?=^- AC-\d+:|\Z)", ac, re.M | re.S)
    assert m, f"{ac_id} not found"
    return _norm(m.group(0))


def test_doc12_prose_robots_exemption_initial_scope():
    doc12 = _norm(_read("13-scheduling-and-recrawl.md"))
    assert ("gate-passing at selection regardless of verdict [FR-011(d)] — "
            "an **initial** fetch only; a recrawl of that URL is gated under "
            "[DOC-08] §3(c)") in doc12
    assert "a due record whose normalized path is exactly `/robots.txt` is gate-passing at selection regardless of verdict [FR-011(d)]):" not in doc12


def test_ac036_unit_release_exits():
    block = _ac("AC-036")
    for s in ("to ST-100 via [T-5]'s UNKNOWN compensation [R-054]",
              "to ST-130 on a successful [T-2] completion",
              "to ST-150 on a retryable failure [DOC-13 §3] or crash-recovery reclassification [R-060]",
              "to ST-190 on the send-time robots DISALLOW [T-5]/[R-054]",
              "robots-acquisition await exception",
              "the [R-103] robots-unknown sweep of ST-100/ST-150",
              "release no units"):
        assert s in block, f"AC-036 missing: {s}"
    assert "ST-110/ST-120→ST-150 promotion [DOC-07 §1]" not in block
    assert "[R-103] robots-unknown sweep [AC-027]" not in block


def test_ac126_fixture_remaining_record_is_st100():
    block = _ac("AC-126")
    assert "the single ST-150 record is retried" in block
    assert "progressing ST-150→ST-130→ST-140" not in block
    assert "one of the two original ST-100 records" in block
    assert "from ST-100 to ST-190/`CAP_REACHED` at dispatch selection [FR-011(e)]" in block
    assert "remaining record — first promoted ST-150→ST-100" not in block


def test_doc09_transport_content_type_not_on_fetch_events():
    doc09 = _norm(_read("10-fetching-spec.md"))
    assert ("`http_status` is null on the FetchResult and its `fetch_events` row "
            "for pre-response failures, and `content_type` is null on the "
            "FetchResult [§6] (the `fetch_events` schema carries no `content_type` "
            "column [DOC-11 §1])") in doc09
    assert "`http_status`/`content_type` are null on the FetchResult/fetch_events row" not in doc09
    schema = _read("12-storage-model.md")
    fe = schema.split("fetch_events (", 1)[1].split("runs (", 1)[0]
    assert "content_type" not in fe


def test_r001_allowed_schemes():
    doc06 = _norm(_read("07-url-model-and-normalization.md"))
    assert ("Only absolute URLs whose scheme is in the allowed schemes [CFG-003] "
            "(a non-empty subset of {`http`, `https`} [V-6]; the default admits both) "
            "**and that have a non-empty host** are acceptable") in doc06
    assert "Only absolute URLs with scheme ∈ {`http`, `https`} [CFG-003]" not in doc06


def test_cfg006_upsert_exemption_scope():
    cfg = _read("15-configuration.md")
    row = next(ln for ln in cfg.splitlines() if ln.startswith("| CFG-006"))
    assert "exempt only from those enqueue/dispatch checks at its creation point" in row
    assert "counts toward successes(D) upon successful chain completion" in row
    assert "may transiently exceed the cap by chains already in flight" in row
    assert "is exempt and may transiently exceed" not in row


def test_r240_counters_within_a_run():
    doc15 = _norm(_read("16-observability.md"))
    assert "Counters are monotonic within a Run (process-level counters reset on restart, §4)" in doc15
    assert "R-240: Counters are monotonic;" not in doc15


def test_err010_err018_hop_rows_recording():
    doc09 = _read("10-fetching-spec.md")
    r10 = next(ln for ln in doc09.splitlines()
               if ln.startswith("| 3xx hop whose target Host robots verdict is UNKNOWN"))
    assert "no request is sent to the target Host during deferral" in r10
    assert "the refused hop is recorded in `redirect_chain` [R-133]" in r10
    assert "no URL Record is created for the unfetched target [R-062]" in r10
    r18 = next(ln for ln in doc09.splitlines()
               if ln.startswith("| 3xx hop delayed > [CFG-035]"))
    assert "no request is sent to the target Host" in r18
    assert "no URL Record is created for the unfetched target [R-062]" in r18
    assert "the refused hop is recorded in `redirect_chain` [R-133]" in r18
    doc13 = _read("14-error-taxonomy-and-retry.md")
    t10 = next(ln for ln in doc13.splitlines() if ln.startswith("| ERR-010"))
    assert "the refused hop is recorded in the source's `redirect_chain` [R-133]" in t10
    assert "no URL Record is created for the unfetched target [R-062]" in t10
    t18 = next(ln for ln in doc13.splitlines() if ln.startswith("| ERR-018"))
    assert "no URL Record is created for the unfetched target [R-062]" in t18
    assert "the refused hop is recorded in the source's `redirect_chain` [R-133]" in t18
    for acn in ("AC-017", "AC-070", "AC-123"):
        block = _ac(acn)
        assert "`redirect_chain` [R-133]" in block, acn
        assert "no URL Record is created for the unfetched target [R-062]" in block, acn


def test_r062_creation_defaults_and_fr013():
    doc07 = _norm(_read("08-url-lifecycle-state-machine.md"))
    assert ("`attempts` = 0 (the schema default; the upsert never modifies the "
            "target's `attempts`)") in doc07
    assert "`priority` = 500 (the schema default" in doc07
    fr = _norm(_read("05-functional-requirements.md"))
    assert ("fallback only for rows created without a formula evaluation point — "
            "a newly created [R-062] target record [DOC-07 §4]") in fr
    assert "which is only a defensive fallback" not in fr


def test_raw_first_seen_writer():
    doc11 = _norm(_read("12-storage-model.md"))
    assert "first raw form observed: the pre-normalization absolute input that yielded the identity" in doc11
    assert "creation-time only (never rewritten by an upsert onto a pre-existing record [R-062])" in doc11
    fr = _norm(_read("05-functional-requirements.md"))
    assert "`raw_first_seen` = the resolved absolute reference before normalization" in fr


def test_doc01_retired_tombstone_wording():
    doc01 = _norm(_read("02-scope-and-goals.md"))
    assert "retired numbers are documented in [DOC-17]'s numbering note" in doc01
    assert "AC-078 and AC-165 are retained as tombstone lines so citations resolve" in doc01
    assert "retired criteria are retained as tombstones" not in doc01


def test_doc06_r0xx_block_listing():
    doc06 = _norm(_read("07-url-model-and-normalization.md"))
    assert ("R-001–R-003, R-010–R-011, R-020–R-021, R-030–R-032, and R-040–R-043"
            ) in doc06


def test_glossary_fetch_cycle_usages():
    row = next(ln for ln in _read("01-glossary.md").splitlines()
               if ln.startswith("| **Fetch cycle**"))
    assert "[T-4]'s stored non-HTML completion" in row
    assert "[AC-141]" in row


def test_cfg015_deployment_notation_and_range():
    cfg = _read("15-configuration.md")
    row = next(ln for ln in cfg.splitlines() if ln.startswith("| CFG-015"))
    assert "[DOC-03 Deployment model]" in row
    assert "[DOC-03 §Deployment]" not in cfg
    assert "the range maximum 86400000 is the upper bound" in row
    assert "no upper bound beyond the range maximum" not in cfg


def test_ac216_225_and_counts_and_versions():
    ac = _read("18-acceptance-criteria.md")
    for n in range(216, 226):
        assert re.search(rf"^- AC-{n}:", ac, re.M), f"AC-{n} missing"
    assert "AC-216–AC-225 were added in v1.56.0" in ac
    defined = re.findall(r"^- AC-\d+:", ac, re.M)
    assert len(defined) == 224, f"expected 224 defined criteria, found {len(defined)}"
    assert "all 224 defined criteria (001–233 minus the nine retired-and-absent numbers" in ac
    live = [m.group(1) for m in re.finditer(r"^- (AC-\d+):", ac, re.M)
            if m.group(1) not in ("AC-165", "AC-078")]
    assert len(live) == 222, f"expected 222 live ACs, found {len(live)}"
    for p in sorted(SPEC.glob("*.md")):
        assert "version: 1.59.0" in p.read_text(), p.name
    readme = _read("README.md")
    assert "(67 files;" in readme
    assert "AC-050–AC-233 except AC-062" in readme
    assert "## 1.56.0 — 2026-12-30" in _read("19-changelog.md")
    summary = (ROOT / "SUMMARY.md").read_text()
    assert "224 defined criteria" in summary
    assert "all 213 guard tests pass" in summary


def main():
    test_doc12_prose_robots_exemption_initial_scope()
    test_ac036_unit_release_exits()
    test_ac126_fixture_remaining_record_is_st100()
    test_doc09_transport_content_type_not_on_fetch_events()
    test_r001_allowed_schemes()
    test_cfg006_upsert_exemption_scope()
    test_r240_counters_within_a_run()
    test_err010_err018_hop_rows_recording()
    test_r062_creation_defaults_and_fr013()
    test_raw_first_seen_writer()
    test_doc01_retired_tombstone_wording()
    test_doc06_r0xx_block_listing()
    test_glossary_fetch_cycle_usages()
    test_cfg015_deployment_notation_and_range()
    test_ac216_225_and_counts_and_versions()
    print("PASS: v1.56.0 review guards")


if __name__ == "__main__":
    main()
