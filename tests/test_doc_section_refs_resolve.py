#!/usr/bin/env python3
"""Regression: every [DOC-nn §k] reference must resolve to a real section.

AC-074 cited [DOC-05 §6] for the NFR-004 retention bound, but DOC-05
(spec/06-nonfunctional-requirements.md) contains no numbered sections at
all -- it never did, in any revision. A fully-qualified section reference
that resolves to nothing sends a reader looking for a section that does
not exist; the retention bound it meant lives in NFR-004's own row.

The changelog is excluded: its entries quote historical documents as they
were at the time and legitimately cite old section numbers (e.g. a fixed
[DOC-07 §5]).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC_MAP = {k: ROOT / v for k, v in {
    'DOC-00': 'spec/01-glossary.md',
    'DOC-01': 'spec/02-scope-and-goals.md',
    'DOC-02': 'spec/03-design-decisions.md',
    'DOC-03': 'spec/04-architecture.md',
    'DOC-04': 'spec/05-functional-requirements.md',
    'DOC-05': 'spec/06-nonfunctional-requirements.md',
    'DOC-06': 'spec/07-url-model-and-normalization.md',
    'DOC-07': 'spec/08-url-lifecycle-state-machine.md',
    'DOC-08': 'spec/09-politeness-and-robots.md',
    'DOC-09': 'spec/10-fetching-spec.md',
    'DOC-10': 'spec/11-parsing-and-extraction.md',
    'DOC-11': 'spec/12-storage-model.md',
    'DOC-12': 'spec/13-scheduling-and-recrawl.md',
    'DOC-13': 'spec/14-error-taxonomy-and-retry.md',
    'DOC-14': 'spec/15-configuration.md',
    'DOC-15': 'spec/16-observability.md',
    'DOC-16': 'spec/17-security-and-abuse-prevention.md',
    'DOC-17': 'spec/18-acceptance-criteria.md',
    'DOC-18': 'spec/19-changelog.md',
}.items()}

CHANGELOG = ROOT / 'spec' / '19-changelog.md'


def sections(path):
    text = Path(path).read_text()
    return {m.group(1) for m in re.finditer(r'^#{1,6}\s+(\d+(?:\.\d+)*)\b', text, re.M)}


def main():
    secs = {doc: sections(path) for doc, path in DOC_MAP.items()}
    bad = []
    for path in sorted(set(DOC_MAP.values())):
        if path == CHANGELOG:
            continue
        text = Path(path).read_text()
        for doc, sec in sorted(set(re.findall(r'\[(DOC-\d\d)\s*§([\d.]+)\]', text))):
            known = secs.get(doc, set())
            if not any(s == sec or s.startswith(sec + '.') for s in known):
                bad.append(f'{path}: [{doc} §{sec}] does not resolve')
    if bad:
        print('FAIL: dangling DOC section references:')
        for b in bad:
            print(f'  {b}')
        return 1
    print('PASS: every [DOC-nn §k] reference resolves to a real section')
    return 0


if __name__ == '__main__':
    sys.exit(main())


def test_doc_section_refs_resolve():
    assert main() == 0
