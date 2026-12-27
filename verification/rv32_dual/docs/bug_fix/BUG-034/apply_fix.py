#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). Proposed change for BUG-034 in the HPDcache fixed-priority arbiter (shared by all profiles).
# apply(read) returns {path: new text}; run as a script it edits the product RTL (only after the plan is approved, once).
from pathlib import Path
R = Path(__file__).resolve().parents[5]
F = 'rtl/common/modified/hpdcache/rtl/src/common/hpdcache_fxarb.sv'
EDITS = [
    ("    logic               wait_q;\n", "    logic               wait_q;\n    logic               hold;\n"),
    ("    assign gnt_o = wait_q ? (gnt_q & req_i) : gnt;\n",
     "    // BUG-034: the arbiter then chooses again. ready_i can depend on a granted request, so waiting for ready_i\n"
     "    // without a grant never ends (FENCE.I masks the waiting load and needs the grant for its own request).\n"
     "    assign hold  = wait_q & (|(gnt_q & req_i));\n"
     "    assign gnt_o = hold ? gnt_q : gnt;\n"),
    ("            wait_q <= ~ready_i & (wait_q | (|req_i));\n            if (!ready_i && !wait_q && (|req_i)) begin\n",
     "            wait_q <= ~ready_i & (|req_i);\n            if (!ready_i && !hold && (|req_i)) begin\n"),
]


def apply(read):
    s = read(F); nl = '\r\n' if '\r\n' in s else '\n'; s = s.replace('\r\n', '\n')
    for a, b in EDITS:
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    return {F: s.replace('\n', nl)}


if __name__ == '__main__':
    for f, s in apply(lambda f: (R / f).read_bytes().decode()).items():
        (R / f).write_bytes(s.encode()); print('edited', f)
