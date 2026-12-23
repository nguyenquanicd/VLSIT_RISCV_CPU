#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6, 2026-12-23). BUG-006 fix (approved plan fix_plan.md rows 1-4).
# Checks the original hash of the snapshot and every anchor before the first write. Line endings are preserved.
# Usage (from any folder): python verification/rv32_dual/docs/bug_fix/BUG-006/apply_fix.py
import hashlib
from pathlib import Path

CF = Path(__file__).resolve().parents[5] / 'rtl' / 'coherence_fix'
OLD = '4589e227c8fc05e3fbf7e4300a576a7975bd23c0b29267afb6220c5c8945e8bf'
DECL = b'hpdcache_nline_t         st2_flush_alloc_nline_q;'
PRE = CF / 'pre_merge/hpdcache/hpdcache_ctrl.sv'
MOVES = [(CF / 'hpdcache/hpdcache_ctrl.sv', 404, 381), (PRE, 400, 377)]


def main():
    out = {}
    assert hashlib.sha256(PRE.read_bytes()).hexdigest() == OLD, 'snapshot is not the original'
    for p, decl, before in MOVES:
        lines = p.read_bytes().split(b'\n')
        assert lines[decl - 1].strip() == DECL, (p, lines[decl - 1])
        assert b'logic ordinary_flush_sent_q' in lines[before - 1], (p, lines[before - 1])
        lines.insert(before - 1, lines.pop(decl - 1))
        out[p] = b'\n'.join(lines)
    new = hashlib.sha256(out[PRE]).hexdigest()
    man = CF / 'pre_merge/pre_merge_sha256.txt'
    raw = man.read_bytes()
    assert raw.count(OLD.encode()) == 1
    out[man] = raw.replace(OLD.encode(), new.encode())
    readme = CF / 'README.md'
    raw = readme.read_bytes()
    nl = b'\r\n' if b'\r\n' in raw else b'\n'
    anchor = '- The folder can be removed once'.encode()
    assert raw.count(anchor) == 1
    note = ('- `pre_merge/hpdcache/hpdcache_ctrl.sv` differs from the original snapshot by one moved line: the declaration of '
            '`st2_flush_alloc_nline_q` is now above its first use (BUG-006, 2026-12-23; no logic change). Original SHA-256: `%s`. / '
            'File này khác snapshot gốc đúng một dòng được dời: khai báo `st2_flush_alloc_nline_q` nay nằm trước chỗ dùng đầu tiên '
            '(BUG-006, không đổi logic).' % OLD).encode('utf-8')
    out[readme] = raw.replace(anchor, note + nl + anchor)
    for p, data in out.items():
        p.write_bytes(data)
        print('written', p.relative_to(CF).as_posix())
    print('snapshot hash', OLD, '->', new)


if __name__ == '__main__':
    main()
