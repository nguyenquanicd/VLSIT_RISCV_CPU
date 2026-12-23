# AI-GENERATED (Claude Opus 5.6, 2026-12-23). Applies fix_plan.md section 2 (approved by the project owner, chat, 2026-12-23).
from pathlib import Path
R = Path(__file__).resolve().parents[5]
def edit(rel, a, b, n):
    p = R / rel; s = p.read_bytes().decode()
    nl = '\r\n' if '\r\n' in s else '\n'; a, b = a.replace('\n', nl), b.replace('\n', nl)
    assert s.count(a) == n, (rel, s.count(a)); p.write_bytes(s.replace(a, b).encode()); print('edited', rel)
i = ' ' * 32
edit('rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl_pe.sv', i + "st2_mshr_alloc_dirty_o = 1'b0;\n" + i + "if (st1_req_is_amo_i) begin",
     i + "st2_mshr_alloc_dirty_o = 1'b0;\n" + i + "st2_mshr_alloc_exclusive_o = 1'b0;\n" + i + "if (st1_req_is_amo_i) begin", 1)
edit('rtl/common/modified/cva6/core/load_unit.sv', 'riscv::HARDWARE_ERROR', 'riscv::LD_ACCESS_FAULT', 2)
