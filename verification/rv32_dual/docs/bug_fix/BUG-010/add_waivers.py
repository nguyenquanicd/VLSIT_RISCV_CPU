#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6, 2026-12-23). BUG-004: adds the 12 approved waiver lines and their justification rows (run once).
import re
from pathlib import Path
L = Path(__file__).resolve().parents[5] / 'rtl/rv32_profile/lint'
SS = 'Inside if (SuperscalarEn); this configuration sets SuperscalarEn = 0, so the branch is not selected (upstream).'
N = [('SELRANGE', 'modified/cva6/core/cva6_mmu/cva6_shared_tlb.sv', (229, 231, 232, 233), 'First-level or hypervisor arm of the page match; constants (x_gen==0, HYP_EXT==0) do not select it (upstream).'),
     ('SELRANGE', 'modified/cva6/core/cva6_mmu/cva6_tlb.sv', (161,), 'First-level term replaced by the constant 1 when x_gen==0 (upstream).'),
     ('SELRANGE', 'third_party/cva6/core/frontend/instr_queue.sv', (393, 458), SS),
     ('SELRANGE', 'modified/cva6/core/ex_stage.sv', (338, 339, 554), SS),
     ('MISINDENT', 'modified/cvfpu/src/fpnew_pkg.sv', (484, 502), 'Indentation only: the return after the for loop is the intended default (upstream).')]
def add(f, make):
    b = f.read_bytes(); nl = '\r\n' if b'\r\n' in b else '\n'; s = b.decode('utf-8').replace('\r\n', '\n')
    f.write_bytes(make(s).replace('\n', nl).encode('utf-8'))
def vlt(s):
    assert 'MISINDENT' not in s, 'already applied'
    return s.rstrip('\n') + '\n' + ''.join('lint_off -rule %s -file "*%s" -lines %d\n' % (r, f.split('/')[-1], n) for r, f, ls, _ in N for n in ls)
def md(s):
    rows = [m for m in re.finditer(r'^\| (\d+) \|.*$', s, re.M)]; k = int(rows[-1][1]); out = []
    for r, f, ls, why in N:
        for n in ls: k += 1; out.append('| %d | %s | %s | %d | %s Added for BUG-004, 2026-12-23. |' % (k, r, f, n, why))
    return s[:rows[-1].end()] + '\n' + '\n'.join(out) + s[rows[-1].end():]
add(L / 'rv32_upstream_waivers.vlt', vlt); add(L / 'rv32_upstream_waivers.md', md)
