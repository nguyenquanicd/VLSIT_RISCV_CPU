#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). Proposed change for BUG-033 in the shared and the pipe RTL.
# apply(read) returns {path: new text}; run as a script it edits the product RTL (only after the plan is approved, once).
from pathlib import Path
R = Path(__file__).resolve().parents[5]
CSR = 'common/modified/cva6/core/csr_regfile.sv'
# eret_o gets its value later in the same always_comb block, so it always read 0 here; mret and sret come from csr_op_logic
EDIT = ("        end else if (eret_o) begin\n          dpc_d = {{CVA6Cfg.XLEN - CVA6Cfg.VLEN{1'b0}}, epc_o};\n",
        "        end else if (mret || sret) begin  // BUG-033: eret_o is assigned further below\n"
        "          dpc_d = {{CVA6Cfg.XLEN - CVA6Cfg.VLEN{epc_o[CVA6Cfg.VLEN-1]}}, epc_o};\n")


def apply(read):
    out = {}
    for f in ('rtl/' + CSR, 'rtl/pipe_profile/' + CSR):
        s = read(f); nl = '\r\n' if '\r\n' in s else '\n'; s = s.replace('\r\n', '\n')
        assert s.count(EDIT[0]) == 1, f
        out[f] = s.replace(*EDIT).replace('\n', nl)
    return out


if __name__ == '__main__':
    for f, s in apply(lambda f: (R / f).read_bytes().decode()).items():
        (R / f).write_bytes(s.encode()); print('edited', f)
