#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.5, 2026-12-23). BUG-002 fix (approved plan fix_plan.md rows 1-11).
# Each move takes lines [src_first, src_last] (1-based, original numbering, content asserted) and inserts them
# before line `before` (original numbering). Line endings of each file are preserved.
# Usage (from the repository root): python verification/rv32_dual/docs/bug_fix/BUG-002/apply_fix.py
from pathlib import Path

M = 'rtl/common/modified/'
P = 'rtl/pipe_profile/common/modified/cva6/core/'
MOVES = {  # file: [(src_first, src_last, before, expected first source line stripped)]
    M + 'cva6/core/cva6.sv': [(742, 742, 494, 'logic debug_mode;'),
                              (802, 802, 649, 'logic dcache_flush_ack_cache_ctrl;')],
    M + 'cva6/core/commit_stage.sv': [(183, 184, 172, 'logic cmo_busy_q, cmo_complete_q, cmo_error_q, cmo_offer_q;')],
    M + 'cva6/core/store_unit.sv': [(140, 144, 167, "// it doesn't matter what we are writing back as stores don't return anything")],
    M + 'hpdcache/rtl/src/hpdcache_ctrl.sv': [(426, 426, 402, 'hpdcache_nline_t         st2_flush_alloc_nline_q;')],
    M + 'axi_llc/src/axi_llc_top.sv': [(735, 736, 688, 'logic wb_tag_commit;')],
    M + 'axi_llc/src/hit_miss_detect/axi_llc_tag_store.sv': [(312, 317, 196, 'logic maint_pending_q, maint_result_q, maint_error_q;')],
    M + 'axi_llc_locked/axi/src/axi_demux_simple.sv': [(289, 289, 269, 'logic selected_b_valid;'),
                                                       (410, 410, 390, 'logic selected_r_valid;')],
    P + 'cva6.sv': [(800, 800, 552, 'logic debug_mode;'),
                    (865, 865, 707, 'logic dcache_flush_ack_cache_ctrl;')],
    P + 'cva6_mmu/cva6_mmu.sv': [(980, 980, 934, 'logic [CVA6Cfg.VLEN-3:0] w_va_q;')],
}
LAST = {M + 'cva6/core/commit_stage.sv': 'logic cmo_eligible;', M + 'cva6/core/store_unit.sv':
        '? CVA6Cfg.XLEN\'($signed(st_vaddr_q)) : lsu_ctrl_i.data;', M + 'axi_llc/src/axi_llc_top.sv': 'logic wb_tag_error;',
        M + 'axi_llc/src/hit_miss_detect/axi_llc_tag_store.sv': 'logic maint_finish;'}


def main():
    root = Path(__file__).resolve().parents[5]
    for rel, moves in MOVES.items():
        p = root / rel
        raw = p.read_bytes()
        nl = b'\r\n' if b'\r\n' in raw else b'\n'
        lines = raw.split(nl)
        tagged = list(enumerate(lines, 1))            # keep original numbers while moving
        for first, last, before, expect in moves:
            assert lines[first - 1].decode().strip() == expect, (rel, first, lines[first - 1])
            if rel in LAST:
                assert lines[last - 1].decode().strip() == LAST[rel], (rel, last, lines[last - 1])
            block = [t for t in tagged if first <= t[0] <= last]
            tagged = [t for t in tagged if not first <= t[0] <= last]
            pos = next(i for i, t in enumerate(tagged) if t[0] == before)
            tagged[pos:pos] = block
        p.write_bytes(nl.join(l for _, l in tagged))
        print('fixed %s (%d move(s), %s)' % (rel, len(moves), 'CRLF' if nl == b'\r\n' else 'LF'))


if __name__ == '__main__':
    main()
