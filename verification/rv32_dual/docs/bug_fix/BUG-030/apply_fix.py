#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-030 and BUG-031: the approved change in the shared and the pipe RTL. Run once.
from pathlib import Path
R = Path(__file__).resolve().parents[5]
FAB = 'common/vlsit/coherence/m_vlsit_riscv_coh_fabric.sv'
MMU = 'common/modified/cva6/core/cva6_mmu/cva6_mmu.sv'
G = "              reg_ctx_gnt_state[w_dir_lookup_rsp_tag[bank_idx]] <= w_dir_lookup_state[bank_idx];\n"
H = "              reg_ctx_new_holders[w_dir_lookup_rsp_tag[bank_idx]] <= w_dir_lookup_holders[bank_idx];\n"
EDITS = {
    FAB: [(G + H,
           "              // BUG-030: the requester missed, so its recorded M copy was evicted and the LLC is current; grant E\n"
           "              reg_ctx_gnt_state[w_dir_lookup_rsp_tag[bank_idx]] <=\n"
           "                (w_dir_lookup_state[bank_idx] == 2'(LPARA_MESI_M)) ? 2'(LPARA_MESI_E) : w_dir_lookup_state[bank_idx];\n" + H)],
    MMU: [("  logic g_load_access_ok;\n",      # after the lines that carry line-based lint waivers
           "  logic g_load_access_ok;\n"
           "  logic load_access_ok;  // the page is readable: R, or X with MXR\n"),
          ("    if (CVA6Cfg.RVH) begin\n      lsu_tinst_n = lsu_tinst_i;\n",
           "    // BUG-031: MXR takes effect at once, so a TLB hit repeats the read check of the page table walk\n"
           "    load_access_ok = (dtlb_pte_q.r && !(CVA6Cfg.RVH && hlvx_inst_q)) ||\n"
           "                     (dtlb_pte_q.x && (mxr_i || (CVA6Cfg.RVH && (hlvx_inst_q || (vmxr_i && ld_st_v_i)))));\n\n"
           "    if (CVA6Cfg.RVH) begin\n      lsu_tinst_n = lsu_tinst_i;\n"),
          ("          end else if (daccess_err || canonical_addr_check) begin\n",
           "          end else if (daccess_err || canonical_addr_check || (en_ld_st_translation_i && !load_access_ok)) begin\n")]}
out = {}
for top in ('rtl', 'rtl/pipe_profile'):
    for f, e in EDITS.items():
        p = R / top / f
        s = p.read_bytes()
        nl = b'\r\n' if b'\r\n' in s else b'\n'
        for a, b in e:
            a, b = (x.encode().replace(b'\n', nl) for x in (a, b))
            assert s.count(a) == 1, (p, s.count(a), a)
            s = s.replace(a, b)
        out[p] = s
for p, s in out.items():
    p.write_bytes(s)
    print('edited', p.relative_to(R))
