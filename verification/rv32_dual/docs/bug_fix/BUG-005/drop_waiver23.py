#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-005: removes waiver 23 (cva6_icache.sv:167, no warning under Verilator 5.055 on any
# of the six configurations) from the .vlt and the .md, and renumbers rows 24-80 to 23-79. Run once.
from pathlib import Path
D = Path(__file__).resolve().parents[5] / 'rtl/rv32_profile/lint'
v = D / 'rv32_upstream_waivers.vlt'
L = v.read_bytes().splitlines(keepends=True)
i = [k for k, x in enumerate(L) if b'lint_off' in x and b'cva6_icache.sv" -lines 167' in x]
assert len(i) == 1 and sum(b'lint_off' in x for x in L) == 80
del L[i[0]]
m = D / 'rv32_upstream_waivers.md'
M, out = m.read_bytes().splitlines(keepends=True), []
for x in M:
    c = x.split(b' | ')
    k = c[0].strip(b'| ')
    if k.isdigit() and len(c) >= 5:
        if int(k) == 23:
            assert b'cva6_icache.sv' in x
            continue
        if int(k) > 23:
            x = x.replace(b'| %s |' % k, b'| %d |' % (int(k) - 1), 1)
    out.append(x)
assert len(out) == len(M) - 1
v.write_bytes(b''.join(L))
m.write_bytes(b''.join(out))
