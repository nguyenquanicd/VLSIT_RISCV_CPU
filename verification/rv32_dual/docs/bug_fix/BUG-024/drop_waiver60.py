#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-025: removes the row of waiver 60 (csr_regfile.sv:1676, the MBE compare no longer
# exists) from the .md and renumbers rows 61-79 to 60-78. The .vlt line was removed with the fix. Run once.
from pathlib import Path
m = Path(__file__).resolve().parents[5] / 'rtl/rv32_profile/lint/rv32_upstream_waivers.md'
M, out = m.read_bytes().splitlines(keepends=True), []
for x in M:
    c = x.split(b' | ')
    k = c[0].strip(b'| ')
    if k.isdigit() and len(c) >= 5:
        if int(k) == 60:
            assert b'csr_regfile.sv | 1676' in x
            continue
        if int(k) > 60:
            x = x.replace(b'| %s |' % k, b'| %d |' % (int(k) - 1), 1)
    out.append(x)
assert len(out) == len(M) - 1
m.write_bytes(b''.join(out))
