#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-028: checks store_commit_flush_only_in_step (cva6.sv) with the rv32_dual testbench.
# Builds go to a scratch folder, the product RTL is only read. The mutant holds a scratch copy of csr_regfile.sv whose
# step flag stays 0 with +MUTSTEP, so a stepped store commits in the clock of a flush without the flag.
# Usage (from verification/rv32_dual): python docs/bug_fix/BUG-028/assert_check.py <scratch> <rv32|pipe32> <good|mut> build|<run-id> [tests] [+plusargs]
import re
import sys
from pathlib import Path
W = Path(__file__).resolve().parent
sys.path.insert(0, str(W.parents[2] / 'scripts'))
import run_dut as R                                    # noqa: E402
S, core, kind, act = Path(sys.argv[1]).resolve(), *sys.argv[2:5]
O = S / (core + '_' + kind)
O.mkdir(parents=True, exist_ok=True)
TOP = {'rv32': 'rtl/rv32_profile/filelist_rv32.f', 'pipe32': 'rtl/pipe_profile/filelist_pipe_rv32.f'}[core]
VLT = {'rv32': R.WAIVERS, 'pipe32': R.ROOT / 'rtl/pipe_profile/lint/rv32_upstream_waivers_pipe.vlt'}[core]
CSR = {'rv32': 'rtl/common/modified/cva6/core/csr_regfile.sv',
       'pipe32': 'rtl/pipe_profile/common/modified/cva6/core/csr_regfile.sv'}[core]
A = "assign single_step_o = CVA6Cfg.DebugEn ? dcsr_q.step : 1'b0;"
B = "assign single_step_o = CVA6Cfg.DebugEn ? dcsr_q.step & ($test$plusargs(\"MUTSTEP\") == 0) : 1'b0;"
R.build_dir = lambda p: O
R.WAIVERS = VLT


def filelist():
    if kind == 'good':
        return R.ROOT / TOP
    t = (R.ROOT / CSR).read_text(encoding='utf-8')
    assert t.count(A) == 1
    m = S / (core + '_csr') / 'csr_regfile.sv'
    m.parent.mkdir(exist_ok=True)
    m.write_text(t.replace(A, B), encoding='utf-8')
    seen, hit = {}, []

    def go(r):
        if r not in seen:
            seen[r] = o = S / (core + '_csr') / r.replace('/', '_')
            x = (R.ROOT / r).read_text(encoding='utf-8')
            n = x.replace('${VLSIT_RISCV_ROOT}/' + CSR, m.as_posix())
            hit.append(n != x)
            o.write_text(re.sub(r'(-[fF]\s+)\$\{VLSIT_RISCV_ROOT\}/(\S+)', lambda k: k.group(1) + go(k.group(2)), n), encoding='utf-8')
        return seen[r].as_posix()
    top = go(TOP)
    assert any(hit), 'csr_regfile.sv not replaced'
    return Path(top)


if act == 'build':
    F, popen = filelist().as_posix(), R.subprocess.Popen

    def P(cmd, *a, **k):
        return popen([F if x == '${VLSIT_RISCV_ROOT}/rtl/rv32_profile/filelist_rv32.f' else x for x in cmd], *a, **k)
    R.subprocess.Popen = P
    sys.exit(R.build(0, 4))
plus = [x for x in sys.argv[5:] if x.startswith('+')]
if plus:
    popen2 = R.subprocess.Popen
    R.subprocess.Popen = lambda cmd, *a, **k: popen2(cmd + plus, *a, **k)
    print('extra plusargs', plus)
for t in [x for x in sys.argv[5:] if not x.startswith('+')]:
    R.run_test(t, 0, None, False, 3600, act)
