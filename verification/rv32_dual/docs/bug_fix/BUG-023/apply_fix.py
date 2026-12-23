#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-023: the approved change, two lines in each perf_counters.sv. Run once.
from pathlib import Path
R = Path(__file__).resolve().parents[5]
for f, arr in (('rtl/common/modified/cva6/core/perf_counters.sv', b'generic_counter_q'),
               ('rtl/pipe_profile/common/modified/cva6/core/perf_counters.sv', b'cnt_rd')):
    p = R / f
    s = p.read_bytes()
    a = b"(addr_i > csr_addr_t'(riscv::CSR_HPM_COUNTER_3H))"
    assert s.count(a) == 1, f
    i = s.index(a)
    t = s[i:]
    b = arr + b'[addr_i-riscv::CSR_MHPM_COUNTER_3H+1][63:32]'
    assert 0 < t.index(b) < 400, f
    p.write_bytes(s[:i] + t.replace(a, a.replace(b'>', b'>='), 1).replace(b, b.replace(b'CSR_MHPM_', b'CSR_HPM_'), 1))
