#!/usr/bin/env python3
"""Regression: AC-163 must attribute robots_deferred_until_mono to the hosts table."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def hosts_columns():
    schema = Path(ROOT / 'spec/12-storage-model.md').read_text()
    block = re.search(r'^hosts \((.*?)^\)', schema, re.M | re.S)
    assert block, 'hosts table not found in spec/12-storage-model.md'
    cols = set()
    for line in block.group(1).splitlines():
        m = re.match(r'\s{2}([a-z_0-9]+)\s+[A-Z]', line)
        if m:
            cols.add(m.group(1))
    return cols


def main():
    cols = hosts_columns()
    assert 'robots_deferred_until_mono' in cols

    verify = Path(ROOT / 'verify_spec_test.md').read_text()
    headings = [l for l in verify.splitlines() if l.startswith('## AC-163:')]
    if not headings:
        print('FAIL: no AC-163 heading in verify_spec_test.md')
        return 1
    for heading in headings:
        if 'urls.robots_deferred_until_mono' in heading:
            print(f'FAIL: AC-163 heading attributes the hosts column to urls: {heading}')
            return 1
        if 'hosts.robots_deferred_until_mono' not in heading:
            print(f'FAIL: AC-163 heading does not name hosts.robots_deferred_until_mono: {heading}')
            return 1
    print('PASS: AC-163 attributes robots_deferred_until_mono to the hosts table')
    return 0


if __name__ == '__main__':
    sys.exit(main())


def test_ac163_hosts_table_column():
    assert main() == 0
