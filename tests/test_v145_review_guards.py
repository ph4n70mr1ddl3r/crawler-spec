#!/usr/bin/env python3
"""Regression guards for the v1.45.0 review pass (consistency,
unambiguity, correctness, completeness, efficiency, effectiveness).

Each check pins a textual invariant the pass changed, in the repo's
established style: a summary that restates a normative rule elsewhere
must carry the same contract (the drift class behind most of these
defects), and previously-undefined boundary cases stay defined.

Checks:
1. [NFR-014] enumerates three deliberate deviations ([R-100]/[R-101]/
   [R-102]) — the former "two" omitted [R-101].
2. [FR-020]'s closed header set includes conditional validators on
   refetches ([R-121]).
3. [DEC-007] carries the 4xx allow-all exception ([DOC-08 §2.3]).
4. [DOC-09 §4] transport row states the ERR-003 yes-once carve-out and
   the no-increment on once-gate conversion ([DOC-13 §3]/[R-112]).
5. [DOC-13 §1] ERR-011 records the resolved-string case ([R-133]).
6. All three dispatch-advance restatements carry `ceil(`: [FR-012],
   [R-111], [R-131] step 4.
7. Robots processing limit is `min([CFG-016], 500 KiB)` in both
   [DOC-08 §2.2] and §2.3; robots responses are exempt from the [R-143]
   gate (no ERR-008 from a robots exchange; ERR-008 absent from the
   §2.3 catch-all list).
8. Deferral backoff is the closed form
   `min([CFG-044] × 2^(n−1), [CFG-040])`; the TTL boundary is strict
   (`elapsed < 1000 × [CFG-008]`); the NULL crawl-delay term
   contributes 0.
9. [R-103]'s landing clears `due_at_mono` as well as
   `next_attempt_mono` ([DOC-07 §2] standing exception (1)).
10. [T-2] writes `pages.charset` from [R-142]; counter attribution is
    independent of unit-holding (responding Host for pre-send aborts).
11. [R-144]'s ERR-018 floor host is the refetched URL's own Host; no
    hop gates are re-applied to a refetch.
12. [DOC-00] defines Referring Host, the suspicious flag, and
    page-level nofollow; the Host row fixes the `host_key` serialized
    form; Crawl Session is qualified to config-passing starts.
13. [PREFIX_LIST] entries compare hosts by effective port ([DOC-06 §4]
    + [CFG-039] row).
14. [DOC-10 §3] defines the `meta_refresh` object and the
    `meta_robots` string rendering.
15. [bytes_downloaded_total] no longer claims wire/post-decode
    agreement; [urls_discovered_total] counts in-flight upserts as
    `duplicate`.
16. [R-201] evaluates the priority formula at creation; the
    `consecutive_unchanged` comment says "multiplier capped at 4,
    before jitter".
17. [DOC-15 §3] states mutating-endpoint routes are
    implementation-defined (loopback only).
18. [DOC-07 §1] ST-150→ST-180 edge note uses `attempts ≥ [CFG-020]`.
19. [FR-051] names ST-140, not the undefined "terminal-success URL";
    [C1] carries the [CFG-038] conditionality.

Paths resolve from __file__ so the suite runs from any cwd.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec"


def _read(name):
    return (SPEC / name).read_text()


def main():
    bad = []

    def check(cond, label):
        if not cond:
            bad.append(label)

    nfr = _read("06-nonfunctional-requirements.md")
    check("the three deliberate deviations" in nfr
          and "([R-100])" in nfr and "([R-101])" in nfr and "([R-102])" in nfr,
          "[NFR-014] must enumerate the three deviations [R-100]/[R-101]/[R-102]")
    check("the two deliberate deviations" not in nfr,
          "[NFR-014] stale 'two deliberate deviations' count")

    fr = _read("05-functional-requirements.md")
    fr020 = next(ln for ln in fr.splitlines() if ln.startswith("- FR-020:"))
    check("conditional validators" in fr020 and "If-None-Match" in fr020,
          "[FR-020] closed set must include conditional validators on refetches")
    check("+ ceil(Effective Delay)" in fr,
          "[FR-012] advance formula must carry ceil(Effective Delay)")
    fr051 = next(ln for ln in fr.splitlines() if ln.startswith("- FR-051:"))
    check("URL Record in ST-140" in fr051,
          "[FR-051] must name ST-140, not the undefined 'terminal-success URL'")

    dec = _read("03-design-decisions.md")
    dec007 = next(ln for ln in dec.splitlines() if ln.startswith("| DEC-007"))
    check("4xx" in dec007 and "allow-all" in dec007,
          "[DEC-007] must carry the 4xx allow-all exception")

    arch = _read("04-architecture.md")
    check("only when [CFG-038]=true, otherwise" in arch,
          "[C1] must carry the [CFG-038] conditionality on ST-190/OUT_OF_SCOPE")

    doc08 = _read("09-politeness-and-robots.md")   # DOC-08 politeness/robots
    doc09 = _read("10-fetching-spec.md")           # DOC-09 fetching
    check("min([CFG-016], 500 KiB)" in doc08,
          "[DOC-08 §2.2/§2.3] robots processing limit must be min([CFG-016], 500 KiB)")
    check("exempt from the [R-143]" in doc08
          and "never\nyields [ERR-008]" in doc08,
          "[DOC-08 §2.2] robots responses must be exempt from the [R-143] gate")
    catchall = doc08.split("**Catch-all for non-status outcomes:**")[1] \
        .split("⇒ UNKNOWN/deferral")[0]
    check("[ERR-008]" not in catchall,
          "[DOC-08 §2.3] catch-all must not list ERR-008 (robots exempt from [R-143])")
    check("min([CFG-044] × 2^(n−1), [CFG-040])" in doc08,
          "[DOC-08 §2.3] deferral backoff must be the closed form")
    check("**strictly less than**" in doc08 and "1000 × [CFG-008]" in doc08,
          "[DOC-08 §2.1] TTL validity boundary must be strict (< TTL)")
    check("contributes 0, so the" in doc08,
          "EffectiveDelay NULL crawl-delay term must contribute 0")
    check("+ ceil(EffectiveDelay)" in doc08,
          "[R-111] restated advance must carry ceil(EffectiveDelay)")
    r103 = doc08.split("- R-103:")[1].split("- R-104:")[0]
    check("`due_at_mono` cleared" in r103,
          "[R-103] landing must clear due_at_mono as well as next_attempt_mono")

    check("ceil(EffectiveDelay)`), atomically" in doc09,
          "[R-131] step-4 window advance must carry ceil(EffectiveDelay)")
    transport = next(ln for ln in doc09.splitlines()
                     if ln.startswith("| Transport failure"))
    check("yes-once [R-232]" in transport and "PERMANENT/ST-180 even below budget"
          in transport and "not** on a yes-once PERMANENT conversion" in transport,
          "[DOC-09 §4] transport row must state the ERR-003 yes-once carve-out")
    decode = next(ln for ln in doc09.splitlines()
                  if ln.startswith("| Body decode failure"))
    check("either first-occurrence landing" in decode,
          "[DOC-09 §4] decode row must increment on either first-occurrence landing")
    check("evaluated **after** the step-3 politeness-wait check" in doc09,
          "[DOC-09 §4] scope rule (2) must state the step-4 re-read ordering exception")
    r144 = doc09.split("- R-144:")[1].split("## 6.")[0]
    check("refetched URL's own Host" in r144 and "no hop gates are re-applied" in r144,
          "[R-144] must define the ERR-018 floor host and the gate set")

    doc13 = _read("14-error-taxonomy-and-retry.md")
    err011 = next(ln for ln in doc13.splitlines() if ln.startswith("| ERR-011"))
    check("resolved absolute URL *string* is recorded in its place" in err011,
          "[DOC-13 §1] ERR-011 must record the resolved-string case ([R-133])")

    storage = _read("12-storage-model.md")
    check("writes `charset` from the fetch-time charset detection [R-142]"
          in storage,
          "[T-2] insert must write pages.charset from [R-142]")
    check("attribution is independent of unit-holding" in storage
          and "responding** Host" in storage,
          "[T-2] counter attribution must be defined independently of unit-holding")
    check("multiplier capped at 4, before jitter" in storage,
          "consecutive_unchanged comment must say the multiplier is capped before jitter")
    check("in **both** branches `urls.state` → ST-140" in storage,
          "[T-4] must state the ST-140 transition applies in both branches")

    sched = _read("13-scheduling-and-recrawl.md")
    r201 = sched.split("- R-201:")[1].split("## 3.")[0]
    check("evaluated at initial ST-100 creation" in r201,
          "[R-201] must evaluate the priority formula at creation")

    obs = _read("16-observability.md")
    check("the two agree for completed bodies" not in obs
          and "not** comparable for encoded bodies" in obs,
          "[bytes_downloaded_total] must not claim wire/post-decode agreement")
    check("upserts onto in-flight {ST-110, ST-120} target records" in obs,
          "[urls_discovered_total] must bucket in-flight upserts as duplicate")
    check("implementation-defined and MUST be documented" in obs,
          "[DOC-15 §3] must state mutating-endpoint routes are implementation-defined")

    gloss = _read("01-glossary.md")
    for term in ("**Referring Host**", "**Suspicious Host (flag)**",
                 "**Page-level Nofollow**"):
        check(term in gloss, f"[DOC-00] must define {term}")
    check("`scheme://hostname:port`" in gloss,
          "[DOC-00] Host row must fix the host_key serialized form")
    check("every process start that passes configuration validation" in gloss,
          "[DOC-00] Crawl Session must be qualified to config-passing starts")

    urlmodel = _read("07-url-model-and-normalization.md")
    check("by effective port: an entry carrying an explicit default port"
          in urlmodel,
          "[DOC-06 §4] PREFIX_LIST must compare entry hosts by effective port")
    cfg = _read("15-configuration.md")
    cfg039 = next(ln for ln in cfg.splitlines() if ln.startswith("| CFG-039"))
    check("by effective port" in cfg039,
          "[CFG-039] row must state effective-port comparison")

    parsing = _read("11-parsing-and-extraction.md")
    check('"delay_s"' in parsing and "comma-joined (no spaces) tokens" in parsing,
          "[DOC-10 §3] must define meta_refresh object and meta_robots rendering")

    lifecycle = _read("08-url-lifecycle-state-machine.md")
    check("attempts ≥\n                              [CFG-020] if [CFG-020] was *lowered*"
          in lifecycle,
          "[DOC-07 §1] ST-150→ST-180 edge note must use attempts ≥ [CFG-020]")
    check("releases its global unit — and any Host unit it still" in lifecycle,
          "[R-051] follower exception must release any held Host unit too")

    scope = _read("02-scope-and-goals.md")
    check("no h2c upgrade; HTTP/2 server push, if negotiated, disabled" in scope,
          "[DOC-01] in-scope bullet must carry the no-h2c/push contracts")
    check("no API, config key, or record shape is frozen" in scope,
          "[NG-7] EXT-SITEMAP reserved surface must be defined")

    assert not bad, "v1.45.0 review guards failed:\n  " + "\n  ".join(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_v145_review_guards():
    assert main() == 0
