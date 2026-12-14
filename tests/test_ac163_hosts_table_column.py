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

    ac = Path(ROOT / 'spec' / '18-acceptance-criteria.md').read_text()
    assert 'AC-163' in ac and '`hosts` table' in ac and 'robots_deferred_until_mono' in ac
    print('PASS: AC-163 attributes robots_deferred_until_mono to the hosts table')
    return 0


if __name__ == '__main__':
    sys.exit(main())


def test_ac163_hosts_table_column():
    assert main() == 0
