#!/usr/bin/env python3
"""Consistency guards for high-risk invariants that previously had no
automated coverage (see the 1.39.0 review pass).

Each test pins one normative statement in the owning spec document; a
regression in the prose fails here even when no acceptance test notices.
Paths resolve from __file__ so the suite runs from any cwd.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def test_doc13_s3_retry_after_restricted_to_429_503():
    """DOC-13 §3 must scope Retry-After honoring to 429/503 (R-111), with
    the ×1000 ms conversion and HTTP-date parsing — not 'if present' on
    every RETRYABLE outcome."""
    doc13 = _read("14-error-taxonomy-and-retry.md")
    assert "if outcome is 429, or ERR-006 with http_status 503" in doc13
    assert "unparseable values ignored" in doc13
    assert "if Retry-After present: delay = max(delay, Retry-After as a delta)" not in doc13
    assert "on any other 5xx is not honored" in doc13


def test_doc12_s4_interval_ms_conversion():
    """DOC-12 §4 must convert CFG-025 (seconds) to ms before adding to
    fetch_complete_mono, pin jitter-last and cap-on-multiplier order."""
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "interval_ms     = ceil(1000 × interval_s)" in doc12
    assert "due_at_mono     = fetch_complete_mono + interval_ms" in doc12
    assert "jitter applied LAST" in doc12
    assert "the cap binds the multiplier, before jitter" in doc12
    assert "1000 × [CFG-040]" in doc12, "R-211 wake target must convert CFG-040"


def test_doc09_s4_transport_rows_and_scoping():
    """DOC-09 §4 must classify transport outcomes (ERR-001/002/003/012,
    NXDOMAIN, cert failure, initial SSRF) and scope the body-cap/decode
    rows so they never reclassify an error status."""
    doc09 = _read("10-fetching-spec.md")
    assert "Transport failure before any final status" in doc09
    assert "NXDOMAIN (definitive non-existent domain)" in doc09
    assert "TLS certificate verification failure" in doc09
    assert "Initial fetch fails SSRF/egress policy" in doc09
    assert "a `503` with an oversize body remains retryable ERR-006, not PERMANENT/ERR-007" in doc09
    assert "DNS+SSRF, then scope, then robots, then blocklist" in doc09


def test_hop_carveouts_err015_017_019():
    """Redirect-hop failures land the SOURCE in ST-180 and create no target
    record — pinned in DOC-09 §4 rows and DOC-13 §1 taxonomy alike."""
    doc09 = _read("10-fetching-spec.md")
    doc13 = _read("14-error-taxonomy-and-retry.md")
    doc07 = _read("08-url-lifecycle-state-machine.md")
    for code in ("ERR-015", "ERR-017", "ERR-019"):
        assert code in doc09 and code in doc13, f"{code} missing from DOC-09/DOC-13"
        assert "source → ST-180" in doc09 or "source URL → ST-180" in doc09
    assert "source URL → ST-180 with `urls.last_error_class='ERR-015'`" in doc13
    assert "source URL → ST-180 with `urls.last_error_class='ERR-017'`" in doc13
    assert "source URL → ST-180 with `urls.last_error_class='ERR-019'`" in doc13
    assert "unfetched hop URL receives no URL Record" in doc07


def test_ac055_and_ac061_budget_conditioning():
    """AC-055 must condition the ERR-018 landing on the retry budget;
    AC-061(a) must carry R-062's dual ST-150 guard."""
    ac = _read("18-acceptance-criteria.md")
    m55 = re.search(r"^- AC-055:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m55 and "next_attempt_mono=NULL" in m55.group(0)
    assert "when the retry budget is exhausted the source → ST-180" in m55.group(0)
    m61 = re.search(r"^- AC-061:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m61 and "both the target's `attempts` < [CFG-020]" in m61.group(0)
    assert "the target takes ST-180 as well" in m61.group(0)


def test_cfg005_006_counting_sets():
    """DOC-14's CFG-005/CFG-006 rows must state their counting sets
    (all non-EXCLUDED vs successes+inflight) and the upsert exemption."""
    cfg = _read("15-configuration.md")
    assert "system-wide cap on all non-EXCLUDED URL Records" in cfg
    assert "counts only successes(D){ST-130, ST-140} + inflight(D){ST-110, ST-120}" in cfg
    assert "may transiently exceed the cap by chains already in flight" in cfg


def test_r406_loopback_partition():
    """R-406: non-loopback binds disable mutating operator actions;
    CFG-034 row must carry the restriction (not blanket exposure)."""
    sec = _read("17-security-and-abuse-prevention.md")
    cfg = _read("15-configuration.md")
    assert "MUST be disabled" in sec
    row = re.search(r"^\| CFG-034 \|.*$", cfg, re.M)
    assert row and "only when bound to a loopback address" in row.group(0)
    assert "allows the mutating operator actions" not in row.group(0)


def test_r405_enumerated_relaxation():
    """R-405 must enumerate exactly which R-400.2 ranges CFG-042=true
    relaxes (loopback + RFC 1918 only); link-local/metadata stay blocked."""
    sec = _read("17-security-and-abuse-prevention.md")
    assert "relaxes **only** the following:" in sec
    assert "(ii) R-401 permits non-default ports" in sec
    assert "169.254.169.254" in sec
    assert "CGNAT" in sec
    assert "R-404 was never issued" in sec


def test_doc11_retention_sweep_mandatory():
    """DOC-11 §6 artifact/blob collection is mandatory (MUST), not
    permissive (MAY) — otherwise the NFR-004 bound is unenforceable."""
    doc11 = _read("12-storage-model.md")
    assert "a page_artifacts row MUST be deleted in the sweep" in doc11
    assert "Collection is mandatory, not permissive" in doc11
    assert "hosts` rows are retained for the Crawl Session lineage by design" in doc11


def test_doc07_defensive_edge_ge():
    """The ST-150→ST-180 defensive edge fires at attempts ≥ CFG-020
    (not equality) and retains last_error_class."""
    doc07 = _read("08-url-lifecycle-state-machine.md")
    assert "attempts ≥ [CFG-020]" in doc07
    assert "attempts = [CFG-020]" not in doc07
    assert "retains the class of the\n                              outcome" in doc07 or \
        "retains the class of the" in doc07


def test_r051_robots_follower_exception():
    """R-051 must carry the R-105 follower release/re-acquire exception
    to 'held until first transition out'."""
    doc07 = _read("08-url-lifecycle-state-machine.md")
    assert "awaiting a robots acquisition verdict" in doc07
    assert "releases its global unit — and any Host unit it still" in doc07
    assert "for the duration of the wait" in doc07


def test_verify_no_false_5xx_claim_and_ac_sections():
    """verify_spec_test.md must not claim 5xx cannot carry Retry-After,
    must carry AC-168/169/170/171 sections, and must state the 174 count."""
    verify = (ROOT / "verify_spec_test.md").read_text()
    # The false claim may appear only inside the AC-166 refutation
    # section (quoted to be refuted), never asserted elsewhere:
    head, _, tail = verify.partition("## AC-166:")
    assert "5xx responses do not carry" not in head.split("## 5xx Rows Budget Conditioning Deeper Comparison")[0] \
        or "Correction" in head.split("## 5xx Rows Budget Conditioning Deeper Comparison")[1] \
        or "is NOT excluded" in head
    assert "That rationale is false" in tail
    for ac in ("## AC-168:", "## AC-169:", "## AC-170:", "## AC-171:"):
        assert ac in verify, f"{ac} section missing from verify_spec_test.md"
    assert "174 defined criteria" in verify
    assert "173 defined criteria" not in verify


def test_glossary_store_reset_and_fetch_cycle_defined():
    """[DOC-00] must define 'store reset' and 'fetch cycle' — both used
    normatively ([DOC-03]/[DOC-11 §6] and [FR-050]/[NFR-004]) with no
    controlled-vocabulary meaning until 1.40.0."""
    doc00 = _read("01-glossary.md")
    assert "**store reset**" in doc00
    assert "operator deleting or reinitializing" in doc00
    assert "**Fetch cycle**" in doc00
    assert "Synonym for **Attempt cycle**" in doc00
    assert "fetched once per attempt cycle" in doc00


def test_determinism_precondition_includes_initial_store_state():
    """G-5 and [DOC-12 §6] must carry [NFR-006]'s identical-initial-store
    precondition, not config+fixture alone."""
    doc01 = _read("02-scope-and-goals.md")
    doc12 = _read("13-scheduling-and-recrawl.md")
    assert "identical initial Metadata Store state" in doc01
    assert "identical initial Metadata Store state" in doc12


def test_doc13_s3_http_date_anchors_on_response_date():
    """[DOC-13 §3]'s HTTP-date conversion must anchor on the response's
    Date header (else local receive time) per [R-111], not the vague
    'minus response time'."""
    doc13 = _read("14-error-taxonomy-and-retry.md")
    assert "minus the response's" in doc13
    assert "Date header, else local receive time" in doc13
    assert "(minus response time)" not in doc13


def test_fetch_log_line_carries_final_url_identity():
    """[DOC-15 §2] fetch logs, [NFR-007] and AC-133(d) must name
    `final_url_identity` — the field that folds redirect hops into the
    one log line [R-133] — not the prose 'the final URL'."""
    doc15 = _read("16-observability.md")
    nfr = _read("06-nonfunctional-requirements.md")
    ac17 = _read("18-acceptance-criteria.md")
    verify = (ROOT / "verify_spec_test.md").read_text()
    for text, label in [(doc15, "DOC-15"), (nfr, "NFR-007"), (ac17, "DOC-17"), (verify, "verify")]:
        assert "`final_url_identity`" in text, f"{label} missing final_url_identity log field"
    assert "and the final URL [R-133]" not in ac17
    assert "and the final URL [R-133]" not in verify


def test_r405_ports_carveout_scoped():
    """[CFG-042]=true relaxes R-400.2 (loopback+RFC1918) and R-401 (ports)
    only; the ports sentence must not read as part of the R-400.2
    enumeration ('Every other R-400.2 rejection remains blocked' must not
    follow a ports permission, which would license reading non-default
    ports as blocked under [CFG-042]=true)."""
    sec = _read("17-security-and-abuse-prevention.md")
    assert "relaxes **only** the following: (i) R-400.2 permits loopback" in sec
    assert "(ii) R-401 permits non-default ports" in sec
    assert "It also relaxes R-401" not in sec


def test_initial_ssrf_no_suspicious_flag():
    """[DOC-09 §4]'s initial-fetch SSRF row and ERR-004 must not flag any
    Host suspicious on an initial fetch (no referring hop exists [R-402]);
    only redirect-hop blocks flag the referring Host."""
    doc09 = _read("10-fetching-spec.md")
    doc13 = _read("14-error-taxonomy-and-retry.md")
    sec = _read("17-security-and-abuse-prevention.md")
    row = re.search(r"^\| Initial fetch fails SSRF.*$", doc09, re.M)
    assert row and "no Host is flagged" in row.group(0)
    assert "on an initial fetch no Host is flagged" in doc13
    assert "On an initial fetch (no redirecting hop)" in sec
    # the redirect-hop flagging must remain
    assert "the Host of the redirecting hop that supplied the offending `Location`" in doc13
    assert "is flagged `suspicious=true`" in doc13


def test_cfg005_upsert_exemption_is_creation_only():
    """[FR-005]/AC-076/AC-081 must state the [R-062] upsert exemption as
    covering only the upsert's own enqueue check (record counts thereafter,
    may transiently exceed) — not permanent exemption from the count, and
    FR-005 must not blanket-claim the total 'never exceeds' [CFG-005]."""
    fr = _read("05-functional-requirements.md")
    ac = _read("18-acceptance-criteria.md")
    assert "never exceeds [CFG-005]" not in fr.split("- FR-006:")[0]
    m76 = re.search(r"^- AC-076:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m76 and "thereafter counts like any other non-EXCLUDED record" in m76.group(0)
    assert "do not count toward [CFG-005] at enqueue time" not in m76.group(0)
    m81 = re.search(r"^- AC-081:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m81 and "exempt only from the enqueue check at their own creation" in m81.group(0)


def test_ac161_no_false_scope_rationale():
    """AC-161/verify must not claim [CFG-021] preserves scope: scope derives
    from retained is_seed records [FR-006], and seed records are
    [CFG-043]-exempt [AC-043] — the flag governs only refresh re-admission."""
    ac = _read("18-acceptance-criteria.md")
    verify = (ROOT / "verify_spec_test.md").read_text()
    for text, label in [(ac, "DOC-17"), (verify, "verify")]:
        assert "scope-preservation contract" not in text, label
        assert "so deleting or never re-crawling" not in text, label
        assert "defeating the scope-preservation" not in text, label
    assert "scope set unaffected" in verify


def test_ac043_blob_collection_unreferenced_only():
    """AC-043 must qualify blob deletion with [DOC-11 §6]/[R-502]
    (unreferenced only, no attempt in flight), not blanket 'including blobs'."""
    ac = _read("18-acceptance-criteria.md")
    m43 = re.search(r"^- AC-043:.*?(?=^- AC-|\Z)", ac, re.M | re.S)
    assert m43 and "left unreferenced by those deletions" in m43.group(0)
    assert "including blobs," not in m43.group(0)


def test_verify_r144_no_unchanged_branch():
    """verify must not claim an [R-144] 'UNCHANGED branch' (the refetch
    completes SUCCESS or PERMANENT/ERR-014 [DOC-12 §4]), and its AC-166/167
    sections must be in numeric order."""
    verify = (ROOT / "verify_spec_test.md").read_text()
    assert "including the UNCHANGED branch of the [R-144] cache-miss refetch" not in verify
    assert verify.index("## AC-166:") < verify.index("## AC-167:")


def test_doc03_diagram_boxes_closed():
    """[DOC-03]'s component diagram must not carry the stray duplicated
    EXTRACTOR-box tail ('back to INGESTOR path' + orphaned box edges)
    left by the 1.37.0 diagram patch."""
    doc03 = _read("04-architecture.md")
    assert "back to INGESTOR path" not in doc03
    assert doc03.count("back to INGESTOR") == 1


def test_cfg005_row_enumerates_upsert_exemption_scope():
    """[CFG-005]'s row must scope the [R-062] exemption to the enqueue
    check (transient excess; created record counts thereafter), matching
    [FR-005(1)(A)] — not advertise an unconditional cap."""
    doc14 = _read("15-configuration.md")
    assert "exempt from this enqueue check" in doc14
    assert "may transiently push the non-EXCLUDED total above [CFG-005]" in doc14
    assert "thereafter counts like any other non-EXCLUDED record" in doc14


def test_doc09_preresponse_rows_precede_transport():
    """[DOC-09 §4]'s NXDOMAIN and certificate-verification rows must
    precede the transport-failure row: the transport row's 'DNS failure'/
    'TLS handshake failure' wording matches both PERMANENT subcases, so
    first-match order would otherwise swallow them as RETRYABLE
    [AC-171]. The transport Status cell must carry both carve-outs."""
    doc09 = _read("10-fetching-spec.md")
    i_nx = doc09.index("| NXDOMAIN (definitive non-existent domain)")
    i_cert = doc09.index("| TLS certificate verification failure")
    i_tr = doc09.index("| Transport failure before any final status")
    assert i_nx < i_tr, "NXDOMAIN row must precede transport row"
    assert i_cert < i_tr, "certificate row must precede transport row"
    assert "other than NXDOMAIN" in doc09
    assert "other than certificate verification failure" in doc09
    # The former opaque Class cell must not return as a cell value
    # (the cert row's Action cell quotes it only to record its removal):
    assert "| permanent (once-class excepted) |" not in doc09


def test_nfr001_cfg007_ms_notation():
    """[NFR-001] must restate the [CFG-007] default in milliseconds
    (5000 ms), not '=5 s' — [CFG-007] is ms-valued and a bare '=5 s'
    restatement invites a literal 5 ms config value (DOC-08 §2.1's
    1000× under-wait)."""
    doc05 = _read("06-nonfunctional-requirements.md")
    assert "[CFG-007]=5000 ms" in doc05
    assert "[CFG-007]=5 s" not in doc05


def test_glossary_cycle_terms_canonical():
    """[DOC-00] must state Attempt cycle is canonical over its Fetch
    cycle synonym, and must not underclaim fetch-cycle usages."""
    doc00 = _read("01-glossary.md")
    assert "**Attempt cycle is canonical**" in doc00
    assert '"Fetch cycle complete"' in doc00


def test_doc09_header_row_receipt_qualifier():
    """[DOC-09 §4]'s header-cap row must state its receipt-stage
    qualifier (unreceivable block preempts; within-cap error status
    keeps its classification), matching scope rule (1)."""
    doc09 = _read("10-fetching-spec.md")
    assert "an unreceivable header block has no knowable status" in doc09
    assert "Three scope rules govern row order" in doc09


def test_ac144_count_matches_defined_set():
    """[AC-144]'s stated count must match the mechanical extraction:
    174 defined criteria (001–183 minus retired gaps, AC-165 tombstone
    counted as defined), with no line beginning '+'."""
    ac = _read("18-acceptance-criteria.md")
    assert "all 174 defined criteria (001–183 minus" in ac
    assert "all 174 criteria parse" in ac


def test_taxonomy_permanent_rows_carry_landings():
    """DOC-13 §1 PERMANENT rows (ERR-007/008/011/014/015/016/017/019) must
    state the field-level landing like the RETRYABLE siblings and [DOC-09 §4]:
    ST-180 with last_error_class set and next_attempt_mono=NULL (AC-172)."""
    doc13 = _read("14-error-taxonomy-and-retry.md")
    for code in ("ERR-007", "ERR-008", "ERR-011", "ERR-014",
                 "ERR-015", "ERR-016", "ERR-017", "ERR-019"):
        row = next(ln for ln in doc13.splitlines() if ln.startswith(f"| {code}"))
        assert "ST-180" in row, f"{code} row names no landing"
        assert f"urls.last_error_class='{code}'" in row, f"{code} row omits class"
        assert "next_attempt_mono=NULL" in row, f"{code} row omits timer clear"


def test_doc07_st150_gloss_budget_conditioned():
    """DOC-07 §1 ST-150 gloss must condition on attempts < [CFG-020] and
    name the timer hygiene — not the unconditional former gloss (AC-172)."""
    doc07 = _read("08-url-lifecycle-state-machine.md")
    row = next(ln for ln in doc07.splitlines() if ln.startswith("| ST-150"))
    assert "within budget" in row and "attempts < [CFG-020]" in row
    assert "non-NULL only here" in row
    assert "Retryable failure; backoff timer running." not in doc07


def test_cfg020_024_007_rows_carry_rules():
    """DOC-14 CFG-020/024/007 rows must carry their normative rules
    (budget evaluation, jitter-before-clamp, ms unit), not bare ranges."""
    doc14 = _read("15-configuration.md")
    assert "evaluated at failure time [DOC-13 §3]" in doc14
    assert "applied before the [CFG-035] clamp" in doc14
    assert "1000×`crawl_delay_s`" in doc14


def test_doc11_monos_are_milliseconds():
    """DOC-11 must state the monotonic unit is milliseconds on the single
    counter, with seconds-valued config converted — not a bare 'integers'."""
    doc11 = _read("12-storage-model.md")
    assert "are **milliseconds** on the single counter" in doc11
    assert "All monotonic values\nare integers" not in doc11


def test_r232_cfg033_claim_qualified():
    """[R-232] must not claim the once-gate 'cannot be affected by [CFG-033]
    retention' without scoping: [CFG-033] deletes fetch_events only."""
    doc13 = _read("14-error-taxonomy-and-retry.md")
    assert "cannot be affected" not in doc13
    assert "unaffected by [CFG-033] fetch-event retention" in doc13


def test_ac_ids_consecutive_except_documented_retirements():
    """DOC-17 AC numbers must be consecutive 1..max except the documented
    retirements (037/038/039/044–049/165) — no silent gap or duplicate."""
    ac = _read("18-acceptance-criteria.md")
    ids = [int(m.group(1)) for m in re.finditer(r"^- AC-(\d+):", ac, re.M)]
    assert len(ids) == len(set(ids)), "duplicate AC definition"
    retired = {37, 38, 39, 165} | set(range(44, 50))
    assert set(range(1, max(ids) + 1)) - set(ids) == retired - {165} or \
        set(range(1, max(ids) + 1)) - set(ids) == retired, \
        f"undocumented AC gap: {sorted(set(range(1, max(ids)+1)) - set(ids))}"


def test_verify_missing_section_detector():
    """verify_spec_test.md mirrors the defect-family ACs (spec-text pins,
    AC-094+). Its coverage is historical and partial — 58 of the 90
    defect-family ACs carry a heading (the rest are covered by the
    tests/ suite directly) — so this pins the exact current set: every
    listed AC must keep its section, and any NEW defect-family AC
    (numbered above 183, the current maximum) must add one. The detector
    that would have caught the missing AC-146 section (1.43.0): AC-146,
    the scheme-default-port pin, had been defined in DOC-17 with no
    verify mirror since 1.35.0."""
    ac = _read("18-acceptance-criteria.md")
    verify = (ROOT / "verify_spec_test.md").read_text()
    heads = set()
    for m in re.finditer(r"^## (.+)$", verify, re.M):
        heads |= {int(n) for n in re.findall(r"AC-(\d+)", m.group(1))}
    covered = {
        94, 95, 96, 97, 109, 110, 124, 130, 131, 133, 134, 135, 138, 139,
        140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152,
        153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165,
        166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178,
        179, 180, 181, 182, 183}
    assert covered <= heads, \
        f"verify sections lost: {sorted(covered - heads)}"
    defined = [int(m.group(1)) for m in re.finditer(r"^- AC-(\d+):", ac, re.M)]
    new_family = {n for n in defined if n > 183}
    assert new_family <= heads, \
        f"new defect-family ACs lack verify sections: {sorted(new_family - heads)}"
