// Copyright (c) 2018 ETH Zurich and University of Bologna.
// Copyright (c) 2021 Thales.
// Copyright (c) 2022 Bruno Sá and Zero-Day Labs.
// Copyright (c) 2024 PlanV Technology
// SPDX-License-Identifier: Apache-2.0 WITH SHL-2.1
// Copyright and related rights are licensed under the Solderpad Hardware
// License, Version 0.51 (the "License"); you may not use this file except in
// compliance with the License.  You may obtain a copy of the License at
// http://solderpad.org/licenses/SHL-0.51. Unless required by applicable law
// or agreed to in writing, software, hardware and materials distributed under
// this License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
// CONDITIONS OF ANY KIND, either express or implied. See the License for the
// specific language governing permissions and limitations under the License.
//
// Author: Angela Gonzalez, PlanV Technology
// Date: 26/02/2024
//
// Description: Memory Management Unit for CVA6, contains TLB and
//              address translation unit. SV32 SV39 and SV39x4 as defined in RISC-V
//              privilege specification 1.11-WIP.
//              This module is a merge of the MMU Sv39 developed
//              by Florian Zaruba, the MMU Sv32 developed by Sebastien Jacq and the MMU Sv39x4 developed by Bruno Sá.


// 2026-11-15 - Quan Nguyen and Codex - VLSI Technology page:
// Default combinational temporaries to remove inferred storage in ASIC configuration.
// 2026-11-28 - Modified by Quan Nguyen and Codex - VLSI Technology page:
// Pipeline-profile copy: add VlsitPipe and the next-ASID input, and pass both to the instruction and data TLBs.
// 2026-11-30 - Modified by Quan Nguyen and Claude - VLSI Technology page:
// Timing option VlsitG11d: the PMP decision of a load or store is taken in clock 1 from cached page summaries
// (DTLB bits, page cache, exact-access entry) and registered (lsu_pmp_allow_o); a missing summary makes the access
// miss like a DTLB miss while the summary unit or the exact check fills it. See the RV32 HDS, Section 8.4.13.
// Timing option VlsitG11f (requires VlsitG11d): the PMP and execute-region decision of an instruction fetch is taken
// from cached summaries (ITLB bits, fetch page cache, line and exact entries); fetch_valid stays low while one is
// filled. See the RV32 HDS, Section 8.4.14.
// 2026-12-01 - Modified by Quan Nguyen and Claude - VLSI Technology page:
// Timing option VlsitG18: the DTLB and the G11d page-cache and exact-entry compares use a sum-addressed compare of
// the two addends of the address (lsu_va_a_i + lsu_va_b_i == lsu_vaddr_i) instead of the sum.
// 2026-12-02 - Modified by Quan Nguyen and Claude - VLSI Technology page:
// Timing option VlsitG24: pass VlsitPipe, the NAPOT mask/base and pmp_wr_i to the page-table walker (registered PMP
// result with replay). Timing option VlsitG25: passed to the walker; simulation-only G25-USE checks that no G11d/G11f
// decision or fill is taken in a clock with pmp_written_i (the NAPOT cache is stale in that clock).
// 2026-12-02 - Modified by Quan Nguyen and Claude - VLSI Technology page:
// BUG-003 F2 (report C.25): the walker's PMP access fault of a store/AMO is a store/AMO access fault for every PtLevels.
module cva6_mmu
  import ariane_pkg::*;
#(
    parameter int unsigned           VlsitPipe      = 0,
    // G11d: 1 = PMP result cached per page for loads and stores; identity and sub-page entries of the page cache
    parameter int unsigned           VlsitG11d      = 0,
    parameter int unsigned           VlsitG11dIdEntries = 4,
    parameter int unsigned           VlsitG11dSubEntries = 2,
    // G11f: 1 = PMP result cached per page for instruction fetches (requires VlsitG11d); fetch page-cache sizes
    parameter int unsigned           VlsitG11f      = 0,
    parameter int unsigned           VlsitG11fIdEntries = 2,
    parameter int unsigned           VlsitG11fSubEntries = 1,
    // G18: 1 = sum-addressed compares on lsu_va_a_i + lsu_va_b_i
    parameter int unsigned           VlsitG18       = 0,
    // G24: 1 = registered PMP result of the page-table walker; G25: 1 = NAPOT cache one clock after the write
    parameter int unsigned           VlsitG24       = 0,
    parameter int unsigned           VlsitG25       = 0,
    parameter config_pkg::cva6_cfg_t CVA6Cfg        = config_pkg::cva6_cfg_empty,
    parameter type                   icache_areq_t  = logic,
    parameter type                   icache_arsp_t  = logic,
    parameter type                   icache_dreq_t  = logic,
    parameter type                   icache_drsp_t  = logic,
    parameter type                   dcache_req_i_t = logic,
    parameter type                   dcache_req_o_t = logic,
    parameter type                   exception_t    = logic,
    parameter int unsigned           HYP_EXT        = 0

) (
    input logic clk_i,
    input logic rst_ni,
    input logic flush_i,
    input logic enable_translation_i,
    input logic enable_g_translation_i,
    input logic en_ld_st_translation_i,  // enable virtual memory translation for load/stores
    input logic en_ld_st_g_translation_i,  // enable G-Stage translation for load/stores
    // IF interface
    input icache_arsp_t icache_areq_i,
    output icache_areq_t icache_areq_o,
    // LSU interface
    // this is a more minimalistic interface because the actual addressing logic is handled
    // in the LSU as we distinguish load and stores, what we do here is simple address translation
    input exception_t misaligned_ex_i,
    input logic lsu_req_i,  // request address translation
    input logic [CVA6Cfg.VLEN-1:0] lsu_vaddr_i,  // virtual address in
    input logic [CVA6Cfg.VLEN-1:0] lsu_va_a_i,  // G18: addends of lsu_vaddr_i
    input logic [CVA6Cfg.VLEN-1:0] lsu_va_b_i,
    input logic [31:0] lsu_tinst_i,  // transformed instruction in
    input logic lsu_is_store_i,  // the translation is requested by a store
    output logic csr_hs_ld_st_inst_o,  // hyp load store instruction
    // if we need to walk the page table we can't grant in the same cycle
    // Cycle 0
    output logic lsu_dtlb_hit_o,  // sent in same cycle as the request if translation hits in DTLB
    output logic [CVA6Cfg.PPNW-1:0] lsu_dtlb_ppn_o,  // ppn (send same cycle as hit)
    // Cycle 1 response
    output logic lsu_valid_o,  // translation is valid
    output logic [CVA6Cfg.PLEN-1:0] lsu_paddr_o,  // translated address
    // Metadata for the same response transaction as lsu_valid_o, lsu_paddr_o,
    // and lsu_exception_o.
    output logic [CVA6Cfg.VLEN-1:0] lsu_vaddr_o,
    output logic lsu_is_store_o,
    output logic lsu_hlvx_inst_o,
    output exception_t lsu_exception_o,  // address translation threw an exception
    // General control signals
    input riscv::priv_lvl_t priv_lvl_i,
    input logic v_i,
    input riscv::priv_lvl_t ld_st_priv_lvl_i,
    input logic ld_st_v_i,
    input logic sum_i,
    input logic vs_sum_i,
    input logic mxr_i,
    input logic vmxr_i,
    input logic mbe_i,
    input logic hlvx_inst_i,
    input logic hs_ld_st_inst_i,
    // input logic flag_mprv_i,
    input logic [CVA6Cfg.PPNW-1:0] satp_ppn_i,
    input logic [CVA6Cfg.PPNW-1:0] vsatp_ppn_i,
    input logic [CVA6Cfg.PPNW-1:0] hgatp_ppn_i,

    input logic [CVA6Cfg.ASID_WIDTH-1:0] asid_i,
    input logic [CVA6Cfg.ASID_WIDTH-1:0] vs_asid_i,
    input logic [CVA6Cfg.ASID_WIDTH-1:0] asid_next_i,
    input logic [CVA6Cfg.ASID_WIDTH-1:0] asid_to_be_flushed_i,
    input logic [CVA6Cfg.VMID_WIDTH-1:0] vmid_i,
    input logic [CVA6Cfg.VMID_WIDTH-1:0] vmid_to_be_flushed_i,
    input logic [CVA6Cfg.VLEN-1:0] vaddr_to_be_flushed_i,
    input logic [CVA6Cfg.GPLEN-1:0] gpaddr_to_be_flushed_i,

    input logic flush_tlb_i,
    input logic flush_tlb_vvma_i,
    input logic flush_tlb_gvma_i,

    // Shared TLB is busy processing a multi-cycle flush
    output logic shared_tlb_flush_busy_o,

    // Performance counters
    output logic itlb_miss_o,
    output logic dtlb_miss_o,
    // PTW memory interface
    input dcache_req_o_t req_port_i,
    output dcache_req_i_t req_port_o,

    // PMP

    input riscv::pmpcfg_t [avoid_neg(CVA6Cfg.NrPMPEntries-1):0]                   pmpcfg_i,
    input logic           [avoid_neg(CVA6Cfg.NrPMPEntries-1):0][CVA6Cfg.PLEN-3:0] pmpaddr_i,
    // G11d: precomputed NAPOT mask and base (exact check), PMP value changed, registered PMP decision (clock 2)
    input logic [avoid_neg(CVA6Cfg.NrPMPEntries-1):0][CVA6Cfg.PLEN-1:0] pmp_napot_mask_i,
    input logic [avoid_neg(CVA6Cfg.NrPMPEntries-1):0][CVA6Cfg.PLEN-1:0] pmp_napot_base_i,
    input logic pmp_written_i,
    // G24: a PMP CSR write committed at the last clock edge [0] / at the edge before [1]
    input logic [1:0] pmp_wr_i,
    output logic lsu_pmp_allow_o,
    // G11f: X decision (PMP and execute region) of the fetch of this clock; it comes from the caches (else 1)
    output logic fetch_pmp_x_o,
    output logic fetch_pmp_cached_o
);

  // memory management, pte for cva6
  localparam type pte_cva6_t = struct packed {
    logic n;
    logic [8:0] reserved;
    logic [CVA6Cfg.PPNW-1:0] ppn;  // PPN length for
    logic [1:0] rsw;
    logic d;
    logic a;
    logic g;
    logic u;
    logic x;
    logic w;
    logic r;
    logic v;
  };

  localparam type tlb_update_cva6_t = struct packed {
    logic valid;
    logic is_napot_64k;  // Svnapot: Flag indicating a 64KiB NAPOT page
    logic [CVA6Cfg.PtLevels-2:0][HYP_EXT:0] is_page;
    logic [CVA6Cfg.VpnLen-1:0] vpn;
    logic [CVA6Cfg.ASID_WIDTH-1:0] asid;
    logic [CVA6Cfg.VMID_WIDTH-1:0] vmid;
    logic [HYP_EXT*2:0] v_st_enbl;  // v_i,g-stage enabled, s-stage enabled
    pte_cva6_t content;
    pte_cva6_t g_content;
  };

  logic iaccess_err;  // insufficient privilege to access this instruction page
  logic i_g_st_access_err;  // insufficient privilege at g stage to access this instruction page
  logic daccess_err;  // insufficient privilege to access this data page
  logic canonical_addr_check;  // canonical check on the virtual address for SV39
  logic d_g_st_access_err;  // insufficient privilege to access this data page
  logic ptw_active;  // PTW is currently walking a page table
  logic walking_instr;  // PTW is walking because of an ITLB miss
  logic ptw_error;  // PTW threw an exception
  logic ptw_error_at_g_st;  // PTW threw an exception at the G-Stage
  logic ptw_err_at_g_int_st;  // PTW threw an exception at the G-Stage during S-Stage translation
  logic ptw_access_exception;  // PTW threw an access exception (PMPs)
  logic [CVA6Cfg.PLEN-1:0] ptw_bad_paddr;  // PTW page fault bad physical addr
  logic [CVA6Cfg.GPLEN-1:0] ptw_bad_gpaddr;  // PTW guest page fault bad guest physical addr
  logic [CVA6Cfg.PPNW-1:0] final_fetch_ppn;

  logic [CVA6Cfg.VLEN-1:0] update_vaddr, shared_tlb_vaddr;

  tlb_update_cva6_t update_itlb, update_dtlb, update_shared_tlb;

  logic                               itlb_lu_access;
  pte_cva6_t                          itlb_content;
  pte_cva6_t                          itlb_g_content;
  logic      [  CVA6Cfg.PtLevels-2:0] itlb_is_page;
  logic                               itlb_lu_hit;
  logic      [     CVA6Cfg.GPLEN-1:0] itlb_gpaddr;
  logic      [CVA6Cfg.ASID_WIDTH-1:0] itlb_lu_asid;

  logic                               dtlb_lu_access;
  pte_cva6_t                          dtlb_content;
  pte_cva6_t                          dtlb_g_content;
  logic      [  CVA6Cfg.PtLevels-2:0] dtlb_is_page;
  logic      [CVA6Cfg.ASID_WIDTH-1:0] dtlb_lu_asid;
  logic      [CVA6Cfg.ASID_WIDTH-1:0] itlb_lu_asid_next;
  logic      [CVA6Cfg.ASID_WIDTH-1:0] dtlb_lu_asid_next;
  logic                               dtlb_lu_hit;
  logic      [     CVA6Cfg.GPLEN-1:0] dtlb_gpaddr;

  logic shared_tlb_access, shared_tlb_miss;
  logic shared_tlb_hit, itlb_req;

  // G11d
  tlb_update_cva6_t        update_dtlb_in;  // update written into the DTLB (held two clocks with G11d)
  logic             [ 2:0] dtlb_upd_pmp;  // PMP summary {uni, w, r} written with update_dtlb_in
  logic             [ 2:0] dtlb_lu_pmp;  // PMP summary {uni, w, r} of the DTLB hit entry
  logic                    g11d_dtlb_busy;  // a DTLB update is held in the summary unit
  logic                    g11d_ready;  // clock 1: the PMP decision of the access is available
  logic                    g11d_ready_q;  // clock 2: the access had its decision in clock 1
  // G11f
  tlb_update_cva6_t        update_itlb_in;  // update written into the ITLB (held two clocks with G11f)
  logic             [ 2:0] itlb_upd_pmp;  // fetch summary {uni, x, 0} written with update_itlb_in
  logic             [ 2:0] itlb_lu_pmp;  // fetch summary of the ITLB hit entry
  logic                    g11f_itlb_busy;  // an ITLB update is held in the summary unit
  logic                    g11f_fready;  // the X decision of the fetch of this clock is available

  // Assignments

  assign itlb_lu_access = icache_areq_i.fetch_req;
  assign dtlb_lu_access = lsu_req_i & !misaligned_ex_i.valid;
  assign itlb_lu_asid   = v_i ? vs_asid_i : asid_i;
  assign dtlb_lu_asid   = (ld_st_v_i || flush_tlb_vvma_i) ? vs_asid_i : asid_i;
  // Next-cycle ASID for the per-entry match flags (used only without the hypervisor extension).
  assign itlb_lu_asid_next = v_i ? vs_asid_i : asid_next_i;
  assign dtlb_lu_asid_next = (ld_st_v_i || flush_tlb_vvma_i) ? vs_asid_i : asid_next_i;


  cva6_tlb #(
      .CVA6Cfg          (CVA6Cfg),
      .pte_cva6_t       (pte_cva6_t),
      .tlb_update_cva6_t(tlb_update_cva6_t),
      .TLB_ENTRIES      (CVA6Cfg.InstrTlbEntries),
      .HYP_EXT          (HYP_EXT),
      .VlsitPipe        (VlsitPipe),
      .VlsitG11d        (((VlsitG11d != 0) && (VlsitG11f != 0)) ? 1 : 0)
  ) i_itlb (
      .clk_i         (clk_i),
      .rst_ni        (rst_ni),
      .flush_i       (flush_tlb_i),
      .flush_vvma_i  (flush_tlb_vvma_i),
      .flush_gvma_i  (flush_tlb_gvma_i),
      .s_st_enbl_i   (enable_translation_i),
      .g_st_enbl_i   (enable_g_translation_i),
      .v_i           (v_i),
      .flush_all_i   ((VlsitG11f != 0) && pmp_written_i),
      .update_i      (update_itlb_in),
      .update_pmp_i  (itlb_upd_pmp),
      .lu_pmp_o      (itlb_lu_pmp),
      .lu_access_i   (itlb_lu_access),
      .lu_asid_i     (itlb_lu_asid),
      .lu_asid_next_i(itlb_lu_asid_next),
      .lu_vmid_i     (vmid_i),
      .lu_vaddr_i    (icache_areq_i.fetch_vaddr),
      .lu_gpaddr_o   (itlb_gpaddr),
      .lu_content_o  (itlb_content),
      .lu_g_content_o(itlb_g_content),
      .asid_to_be_flushed_i,
      .vmid_to_be_flushed_i,
      .vaddr_to_be_flushed_i,
      .gpaddr_to_be_flushed_i,
      .lu_is_page_o  (itlb_is_page),
      .lu_hit_o      (itlb_lu_hit)
  );

  cva6_tlb #(
      .CVA6Cfg          (CVA6Cfg),
      .pte_cva6_t       (pte_cva6_t),
      .tlb_update_cva6_t(tlb_update_cva6_t),
      .TLB_ENTRIES      (CVA6Cfg.DataTlbEntries),
      .HYP_EXT          (HYP_EXT),
      .VlsitPipe        (VlsitPipe),
      .VlsitG11d        (VlsitG11d),
      .VlsitG18         (VlsitG18)
  ) i_dtlb (
      .clk_i         (clk_i),
      .rst_ni        (rst_ni),
      .flush_i       (flush_tlb_i),
      .flush_all_i   ((VlsitG11d != 0) && pmp_written_i),
      .flush_vvma_i  (flush_tlb_vvma_i),
      .flush_gvma_i  (flush_tlb_gvma_i),
      .s_st_enbl_i   (en_ld_st_translation_i),
      .g_st_enbl_i   (en_ld_st_g_translation_i),
      .v_i           (ld_st_v_i),
      .update_i      (update_dtlb_in),
      .update_pmp_i  (dtlb_upd_pmp),
      .lu_access_i   (dtlb_lu_access),
      .lu_asid_i     (dtlb_lu_asid),
      .lu_asid_next_i(dtlb_lu_asid_next),
      .lu_vmid_i     (vmid_i),
      .lu_vaddr_i    (lsu_vaddr_i),
      .lu_va_a_i     (lsu_va_a_i),
      .lu_va_b_i     (lsu_va_b_i),
      .lu_gpaddr_o   (dtlb_gpaddr),
      .lu_content_o  (dtlb_content),
      .lu_g_content_o(dtlb_g_content),
      .asid_to_be_flushed_i,
      .vmid_to_be_flushed_i,
      .vaddr_to_be_flushed_i,
      .gpaddr_to_be_flushed_i,
      .lu_is_page_o  (dtlb_is_page),
      .lu_hit_o      (dtlb_lu_hit),
      .lu_pmp_o      (dtlb_lu_pmp)
  );


  cva6_shared_tlb #(
      .CVA6Cfg          (CVA6Cfg),
      .SHARED_TLB_WAYS  (2),
      .HYP_EXT          (HYP_EXT),
      .pte_cva6_t       (pte_cva6_t),
      .tlb_update_cva6_t(tlb_update_cva6_t)
  ) i_shared_tlb (
      .clk_i         (clk_i),
      .rst_ni        (rst_ni),
      .flush_i       (flush_tlb_i),
      .flush_vvma_i  (flush_tlb_vvma_i),
      .flush_gvma_i  (flush_tlb_gvma_i),
      .s_st_enbl_i   (enable_translation_i),
      .g_st_enbl_i   (enable_g_translation_i),
      .v_i           (v_i),
      .s_ld_st_enbl_i(en_ld_st_translation_i),
      .g_ld_st_enbl_i(en_ld_st_g_translation_i),
      .ld_st_v_i     (ld_st_v_i),

      .dtlb_asid_i  (dtlb_lu_asid),
      .itlb_asid_i  (itlb_lu_asid),
      .lu_vmid_i    (vmid_i),
      // from TLBs
      // did we miss?
      // G11f: no new ITLB request while an ITLB update is held in the summary unit
      .itlb_access_i(itlb_lu_access & !g11f_itlb_busy),
      .itlb_hit_i   (itlb_lu_hit),
      .itlb_vaddr_i (icache_areq_i.fetch_vaddr),

      // G11d: no new DTLB request while a DTLB update is held in the summary unit (no duplicate refill)
      .dtlb_access_i(dtlb_lu_access & !g11d_dtlb_busy),
      .dtlb_hit_i   (dtlb_lu_hit),
      .dtlb_vaddr_i (lsu_vaddr_i),

      .asid_to_be_flushed_i(asid_to_be_flushed_i),
      .vaddr_to_be_flushed_i(vaddr_to_be_flushed_i),
      .vmid_to_be_flushed_i(vmid_to_be_flushed_i),
      .gpaddr_to_be_flushed_i(gpaddr_to_be_flushed_i),
      // to TLBs, update logic
      .itlb_update_o(update_itlb),
      .dtlb_update_o(update_dtlb),
      .flush_busy_o(shared_tlb_flush_busy_o),
      // Performance counters
      .itlb_miss_o(itlb_miss_o),
      .dtlb_miss_o(dtlb_miss_o),
      .shared_tlb_miss_i(shared_tlb_miss),

      .shared_tlb_access_o(shared_tlb_access),
      .shared_tlb_hit_o   (shared_tlb_hit),
      .shared_tlb_vaddr_o (shared_tlb_vaddr),

      .itlb_req_o         (itlb_req),
      // to update shared tlb
      .shared_tlb_update_i(update_shared_tlb)
  );

  cva6_ptw #(
      .VlsitPipe        (VlsitPipe),
      .VlsitG24         (VlsitG24),
      .VlsitG25         (VlsitG25),
      .CVA6Cfg          (CVA6Cfg),
      .pte_cva6_t       (pte_cva6_t),
      .tlb_update_cva6_t(tlb_update_cva6_t),
      .dcache_req_i_t   (dcache_req_i_t),
      .dcache_req_o_t   (dcache_req_o_t),
      .HYP_EXT          (HYP_EXT)
  ) i_ptw (
      .clk_i (clk_i),
      .rst_ni(rst_ni),
      .flush_i,

      .ptw_active_o          (ptw_active),
      .walking_instr_o       (walking_instr),
      .ptw_error_o           (ptw_error),
      .ptw_error_at_g_st_o   (ptw_error_at_g_st),
      .ptw_err_at_g_int_st_o (ptw_err_at_g_int_st),
      .ptw_access_exception_o(ptw_access_exception),
      .enable_translation_i,
      .enable_g_translation_i,
      .en_ld_st_translation_i,
      .en_ld_st_g_translation_i,
      .v_i,
      .ld_st_v_i,
      .hlvx_inst_i           (hlvx_inst_i),

      .lsu_is_store_i(lsu_is_store_i),
      // PTW memory interface
      .req_port_i    (req_port_i),
      .req_port_o    (req_port_o),

      // to Shared TLB, update logic
      .shared_tlb_update_o(update_shared_tlb),

      .update_vaddr_o(update_vaddr),

      .asid_i,
      .vs_asid_i,
      .vmid_i,

      // from shared TLB
      // did we miss?
      .shared_tlb_access_i(shared_tlb_access),
      .shared_tlb_hit_i   (shared_tlb_hit),
      .shared_tlb_vaddr_i (shared_tlb_vaddr),

      .itlb_req_i(itlb_req),

      .satp_ppn_i,
      .vsatp_ppn_i,
      .hgatp_ppn_i,
      .mxr_i,
      .vmxr_i,
      .mbe_i(mbe_i),
      // Performance counters
      .shared_tlb_miss_o(shared_tlb_miss),  //open for now

      // PMP
      .pmpcfg_i   (pmpcfg_i),
      .pmpaddr_i  (pmpaddr_i),
      .pmp_napot_mask_i(pmp_napot_mask_i),
      .pmp_napot_base_i(pmp_napot_base_i),
      .pmp_wr_i        (pmp_wr_i),
      .bad_paddr_o(ptw_bad_paddr),
      .bad_gpaddr_o(ptw_bad_gpaddr)
  );

  //-----------------------
  // Instruction Interface
  //-----------------------
  localparam int PPNWMin = (CVA6Cfg.PPNW - 1 > 29) ? 29 : CVA6Cfg.PPNW - 1;
  // Width of the mid-level (2M) superpage PPN substitution for PtLevels == 3.
  // Evaluates to 9 for Sv39 and (unused but elaboration-legal) 1 for Sv32.
  localparam int unsigned MegaPageSubstWidth = PPNWMin - (CVA6Cfg.VpnLen / CVA6Cfg.PtLevels) - 8 - CVA6Cfg.PtLevels;

  // The instruction interface is a simple request response interface
  always_comb begin : instr_interface
    final_fetch_ppn = '0;
    // MMU disabled: just pass through (G11f: once the X decision is available)
    icache_areq_o.fetch_valid = icache_areq_i.fetch_req & g11f_fready;
    icache_areq_o.fetch_paddr = CVA6Cfg.PLEN'(icache_areq_i.fetch_vaddr[((CVA6Cfg.PLEN > CVA6Cfg.VLEN) ? CVA6Cfg.VLEN -1: CVA6Cfg.PLEN -1 ):0]);
    // two potential exception sources:
    // 1. HPTW threw an exception -> signal with a page fault exception
    // 2. We got an access error because of insufficient permissions -> throw an access exception
    icache_areq_o.fetch_exception = '0;
    // Check whether we are allowed to access this memory region from a fetch perspective
    iaccess_err = icache_areq_i.fetch_req && enable_translation_i &&  //
    (((priv_lvl_i == riscv::PRIV_LVL_U) && ~itlb_content.u)  //
    || ((priv_lvl_i == riscv::PRIV_LVL_S) && itlb_content.u));

    if (CVA6Cfg.RVH)
      i_g_st_access_err = icache_areq_i.fetch_req && enable_g_translation_i && !itlb_g_content.u;
    // MMU enabled: address from TLB, request delayed until hit. Error when TLB
    // hit and no access right or TLB hit and translated address not valid (e.g.
    // AXI decode error), or when PTW performs walk due to ITLB miss and raises
    // an error.
    if ((enable_translation_i || enable_g_translation_i)) begin
      // If second-level address translation is enabled:
      // - in VS stage, check that all bits [CVA6Cfg.VLEN-1:CVA6Cfg.SV-1] are equal
      // - in pure G stage (SV39x4 mode), [CVA6Cfg.VLEN-1:CVA6Cfg.GPLEN] must be zero.
      // - in pure G stage (SV32x4 mode), no check is needed.
      if ((enable_translation_i && (icache_areq_i.fetch_req && !((&icache_areq_i.fetch_vaddr[CVA6Cfg.VLEN-1:CVA6Cfg.SV-1]) == 1'b1 || (|icache_areq_i.fetch_vaddr[CVA6Cfg.VLEN-1:CVA6Cfg.SV-1]) == 1'b0)))
          || (enable_g_translation_i && !enable_translation_i && CVA6Cfg.IS_XLEN64 && (|icache_areq_i.fetch_vaddr[CVA6Cfg.VLEN-1:CVA6Cfg.GPLEN] != 1'b0))) begin
        icache_areq_o.fetch_exception.cause = riscv::INSTR_PAGE_FAULT;
        icache_areq_o.fetch_exception.valid = 1'b1;
        if (CVA6Cfg.TvalEn)
          icache_areq_o.fetch_exception.tval = CVA6Cfg.XLEN'(icache_areq_i.fetch_vaddr);
        if (CVA6Cfg.RVH) begin
          icache_areq_o.fetch_exception.tval2 = '0;
          icache_areq_o.fetch_exception.tinst = '0;
          icache_areq_o.fetch_exception.gva   = v_i;
        end
      end

      icache_areq_o.fetch_valid = 1'b0;

      final_fetch_ppn = (enable_g_translation_i && CVA6Cfg.RVH)? itlb_g_content.ppn : itlb_content.ppn;
      icache_areq_o.fetch_paddr = {final_fetch_ppn, icache_areq_i.fetch_vaddr[11:0]};

      if (CVA6Cfg.PtLevels == 3 && itlb_is_page[CVA6Cfg.PtLevels-2]) begin

        // strange 9+PtLevels to avoid CI errors on (purely syntactic) checks on Sv32, where
        // `PPNWMin-(CVA6Cfg.VpnLen/CVA6Cfg.PtLevels)` equals `11` and would lead to `icache_areq_i.fetch_vaddr[11:12]`
        icache_areq_o.fetch_paddr[PPNWMin-(CVA6Cfg.VpnLen/CVA6Cfg.PtLevels):9+CVA6Cfg.PtLevels] = icache_areq_i.fetch_vaddr[PPNWMin-(CVA6Cfg.VpnLen/CVA6Cfg.PtLevels):9+CVA6Cfg.PtLevels];

      end

      if (itlb_is_page[0]) begin

        icache_areq_o.fetch_paddr[PPNWMin:12] = icache_areq_i.fetch_vaddr[PPNWMin:12];

      end
      // ---------//
      // ITLB Hit
      // --------//
      // if we hit the ITLB output the request signal immediately
      if (itlb_lu_hit) begin
        icache_areq_o.fetch_valid = icache_areq_i.fetch_req & g11f_fready;
        if (CVA6Cfg.RVH && i_g_st_access_err) begin
          icache_areq_o.fetch_exception.cause = riscv::INSTR_GUEST_PAGE_FAULT;
          icache_areq_o.fetch_exception.valid = 1'b1;
          if (CVA6Cfg.TvalEn)
            icache_areq_o.fetch_exception.tval = CVA6Cfg.XLEN'(icache_areq_i.fetch_vaddr);
          if (CVA6Cfg.RVH) begin
            icache_areq_o.fetch_exception.tval2 = itlb_gpaddr[CVA6Cfg.GPLEN-1:0];
            icache_areq_o.fetch_exception.tinst = '0;
            icache_areq_o.fetch_exception.gva   = v_i;
          end

          // we got an access error
        end else if (iaccess_err) begin
          // throw a page fault
          icache_areq_o.fetch_exception.cause = riscv::INSTR_PAGE_FAULT;
          icache_areq_o.fetch_exception.valid = 1'b1;
          if (CVA6Cfg.TvalEn)
            icache_areq_o.fetch_exception.tval = CVA6Cfg.XLEN'(icache_areq_i.fetch_vaddr);
          if (CVA6Cfg.RVH) begin
            icache_areq_o.fetch_exception.tval2 = '0;
            icache_areq_o.fetch_exception.tinst = '0;
            icache_areq_o.fetch_exception.gva   = v_i;
          end
        end
      end else if (ptw_active && walking_instr) begin
        // ---------//
        // ITLB Miss
        // ---------//
        // watch out for exceptions happening during walking the page table
        icache_areq_o.fetch_valid = ptw_error | ptw_access_exception;
        if (ptw_error) begin
          if (CVA6Cfg.RVH && ptw_error_at_g_st) begin
            icache_areq_o.fetch_exception.cause = riscv::INSTR_GUEST_PAGE_FAULT;
            icache_areq_o.fetch_exception.valid = 1'b1;
            if (CVA6Cfg.TvalEn) icache_areq_o.fetch_exception.tval = CVA6Cfg.XLEN'(update_vaddr);
            if (CVA6Cfg.RVH) begin
              icache_areq_o.fetch_exception.tval2 = ptw_bad_gpaddr[CVA6Cfg.GPLEN-1:0];
              icache_areq_o.fetch_exception.tinst = (ptw_err_at_g_int_st ? (CVA6Cfg.IS_XLEN64 ? riscv::READ_64_PSEUDOINSTRUCTION : riscv::READ_32_PSEUDOINSTRUCTION) : '0);
              icache_areq_o.fetch_exception.gva = v_i;
            end
          end else begin
            icache_areq_o.fetch_exception.cause = riscv::INSTR_PAGE_FAULT;
            icache_areq_o.fetch_exception.valid = 1'b1;
            if (CVA6Cfg.TvalEn) icache_areq_o.fetch_exception.tval = CVA6Cfg.XLEN'(update_vaddr);
            if (CVA6Cfg.RVH) begin
              icache_areq_o.fetch_exception.tval2 = '0;
              icache_areq_o.fetch_exception.tinst = '0;
              icache_areq_o.fetch_exception.gva   = v_i;
            end
          end
        end else begin
          icache_areq_o.fetch_exception.cause = riscv::INSTR_ACCESS_FAULT;
          icache_areq_o.fetch_exception.valid = 1'b1;
          if (CVA6Cfg.TvalEn)  // To confirm this is the right TVAL
            icache_areq_o.fetch_exception.tval = CVA6Cfg.XLEN'(update_vaddr);
          if (CVA6Cfg.RVH) begin
            icache_areq_o.fetch_exception.tval2 = '0;
            icache_areq_o.fetch_exception.tinst = '0;
            icache_areq_o.fetch_exception.gva   = v_i;
          end
        end
      end
    end
  end


  //-----------------------
  // Data Interface
  //-----------------------
  logic [CVA6Cfg.VLEN-1:0] lsu_vaddr_n, lsu_vaddr_q;
  logic [CVA6Cfg.GPLEN-1:0] lsu_gpaddr_n, lsu_gpaddr_q;
  logic [31:0] lsu_tinst_n, lsu_tinst_q;
  logic hs_ld_st_inst_n, hs_ld_st_inst_q;
  logic hlvx_inst_n, hlvx_inst_q;
  logic g_load_exec_as_read_ok;
  logic g_load_access_ok;
  logic load_access_ok;  // the page is readable: R, or X with MXR
  pte_cva6_t dtlb_pte_n, dtlb_pte_q;
  pte_cva6_t dtlb_gpte_n, dtlb_gpte_q;
  logic lsu_req_n, lsu_req_q;
  logic lsu_is_store_n, lsu_is_store_q;
  logic dtlb_hit_n, dtlb_hit_q;
  logic [CVA6Cfg.PtLevels-2:0] dtlb_is_page_n, dtlb_is_page_q;
  exception_t misaligned_ex_n, misaligned_ex_q;

  assign lsu_vaddr_o = lsu_vaddr_q;
  assign lsu_is_store_o = lsu_is_store_q;
  assign lsu_hlvx_inst_o = CVA6Cfg.RVH ? hlvx_inst_q : 1'b0;

  // check if we need to do translation or if we are always ready (e.g.: we are not translating anything)
  // G11d: also wait for the PMP decision (a missing decision is seen as a DTLB miss)
  assign lsu_dtlb_hit_o = ((en_ld_st_translation_i || en_ld_st_g_translation_i) ? dtlb_lu_hit : 1'b1) & g11d_ready;


  // The data interface is simpler and only consists of a request/response interface
  always_comb begin : data_interface
    // save request and DTLB response
    lsu_vaddr_n = lsu_vaddr_i;
    lsu_req_n = lsu_req_i;
    dtlb_pte_n = dtlb_content;
    dtlb_hit_n = dtlb_lu_hit;
    lsu_is_store_n = lsu_is_store_i;
    dtlb_is_page_n = dtlb_is_page;
    misaligned_ex_n = misaligned_ex_i;

    // G11d: an access that had no PMP decision in clock 1 is not valid (it retries)
    lsu_valid_o = lsu_req_q & g11d_ready_q;
    lsu_exception_o = misaligned_ex_q;

    // mute misaligned exceptions if there is no request otherwise they will throw accidental exceptions
    misaligned_ex_n.valid = misaligned_ex_i.valid & lsu_req_i;

    // we work with SV39 or SV32, so if VM is enabled, check that all bits [CVA6Cfg.VLEN-1:CVA6Cfg.SV-1] are equal to bit [CVA6Cfg.SV]
    canonical_addr_check = (lsu_req_q && en_ld_st_translation_i &&
           !((&lsu_vaddr_q[CVA6Cfg.VLEN-1:CVA6Cfg.SV-1]) == 1'b1 || (|lsu_vaddr_q[CVA6Cfg.VLEN-1:CVA6Cfg.SV-1]) == 1'b0));

    // Check if the User flag is set, then we may only access it in supervisor mode
    // if SUM is enabled
    daccess_err = en_ld_st_translation_i &&
              ((ld_st_priv_lvl_i == riscv::PRIV_LVL_S && (ld_st_v_i ? !vs_sum_i : !sum_i ) && dtlb_pte_q.u) || // SUM is not set and we are trying to access a user page in supervisor mode
    (ld_st_priv_lvl_i == riscv::PRIV_LVL_U && !dtlb_pte_q.u));

    // BUG-031: MXR takes effect at once, so a TLB hit repeats the read check of the page table walk
    load_access_ok = (dtlb_pte_q.r && !(CVA6Cfg.RVH && hlvx_inst_q)) ||
                     (dtlb_pte_q.x && (mxr_i || (CVA6Cfg.RVH && (hlvx_inst_q || (vmxr_i && ld_st_v_i)))));

    if (CVA6Cfg.RVH) begin
      lsu_tinst_n = lsu_tinst_i;
      hs_ld_st_inst_n = hs_ld_st_inst_i;
      hlvx_inst_n = hlvx_inst_i;
      lsu_gpaddr_n[(CVA6Cfg.IS_XLEN32 ? CVA6Cfg.VLEN: CVA6Cfg.GPLEN)-1:0] = dtlb_gpaddr[(CVA6Cfg.IS_XLEN32 ? CVA6Cfg.VLEN: CVA6Cfg.GPLEN)-1:0];
      csr_hs_ld_st_inst_o = hs_ld_st_inst_i || hs_ld_st_inst_q;
      // The PTW path has its own permission checks while populating translation
      // state. Once a G-stage translation is cached and a later LSU access hits in
      // the DTLB, the hit path still has to re-check permissions against the
      // current access type. In particular, a prior HLVX hit must not cause a
      // later plain HLV load to inherit execute-only permission.
      g_load_exec_as_read_ok = dtlb_gpte_q.x && (mxr_i || hlvx_inst_q);
      g_load_access_ok = dtlb_gpte_q.r || g_load_exec_as_read_ok;
      d_g_st_access_err = en_ld_st_g_translation_i && (
                          !dtlb_gpte_q.u ||
                          !dtlb_gpte_q.a ||
                          (!lsu_is_store_q && !g_load_access_ok)
      );
      dtlb_gpte_n = dtlb_g_content;
    end

    lsu_paddr_o = (CVA6Cfg.PLEN)'(lsu_vaddr_q[((CVA6Cfg.PLEN > CVA6Cfg.VLEN) ? CVA6Cfg.VLEN -1: CVA6Cfg.PLEN -1 ):0]);
    lsu_dtlb_ppn_o        = (CVA6Cfg.PPNW)'(lsu_vaddr_n[((CVA6Cfg.PLEN > CVA6Cfg.VLEN) ? CVA6Cfg.VLEN -1: CVA6Cfg.PLEN -1 ):12]);

    // translation is enabled and no misaligned exception occurred
    if ((en_ld_st_translation_i || en_ld_st_g_translation_i) && !misaligned_ex_q.valid) begin
      lsu_valid_o = 1'b0;

      lsu_dtlb_ppn_o = (en_ld_st_g_translation_i && CVA6Cfg.RVH) ? dtlb_g_content.ppn : dtlb_content.ppn;
      lsu_paddr_o = {
        (en_ld_st_g_translation_i && CVA6Cfg.RVH) ? dtlb_gpte_q.ppn : dtlb_pte_q.ppn,
        lsu_vaddr_q[11:0]
      };

      if (CVA6Cfg.PtLevels == 3 && dtlb_is_page_q[CVA6Cfg.PtLevels-2]) begin
        // Strange 9+PtLevels to avoid CI errors on (purely syntactic) checks on Sv32, where
        // `PPNWMin-(CVA6Cfg.VpnLen/CVA6Cfg.PtLevels)` equals `11` and would lead to `lsu_paddr_o[11:12]`
        lsu_paddr_o[PPNWMin-(CVA6Cfg.VpnLen/CVA6Cfg.PtLevels):9+CVA6Cfg.PtLevels] = lsu_vaddr_q[PPNWMin-(CVA6Cfg.VpnLen/CVA6Cfg.PtLevels):9+CVA6Cfg.PtLevels];
      end
      if (CVA6Cfg.PtLevels == 3 && dtlb_is_page_n[CVA6Cfg.PtLevels-2]) begin
        lsu_dtlb_ppn_o[0+:MegaPageSubstWidth] = lsu_vaddr_n[(9+CVA6Cfg.PtLevels)+:MegaPageSubstWidth];
      end


      if (dtlb_is_page_q[0]) begin
        lsu_paddr_o[PPNWMin:12] = lsu_vaddr_q[PPNWMin:12];
      end

      if (dtlb_is_page_n[0]) begin
        lsu_dtlb_ppn_o[PPNWMin-12:0] = lsu_vaddr_n[PPNWMin:12];
      end


      // ---------
      // DTLB Hit
      // --------
      if (dtlb_hit_q && lsu_req_q && !g11d_ready_q) begin
        // G11d: DTLB hit without a PMP decision in clock 1: not valid, no exception (the access retries)
        lsu_valid_o = 1'b0;
      end else if (dtlb_hit_q && lsu_req_q) begin
        lsu_valid_o = 1'b1;
        // exception priority:
        // PAGE_FAULTS have higher priority than ACCESS_FAULTS
        // virtual memory based exceptions are PAGE_FAULTS
        // physical memory based exceptions are ACCESS_FAULTS (PMA/PMP)

        // this is a store
        if (lsu_is_store_q) begin
          // check if the page is write-able and we are not violating privileges
          // also check if the dirty flag is set
          if(CVA6Cfg.RVH && en_ld_st_g_translation_i && (!dtlb_gpte_q.w || d_g_st_access_err || !dtlb_gpte_q.d)) begin
            lsu_exception_o.cause = riscv::STORE_GUEST_PAGE_FAULT;
            lsu_exception_o.valid = 1'b1;
            if (CVA6Cfg.TvalEn)
              lsu_exception_o.tval = {
                {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, lsu_vaddr_q
              };
            if (CVA6Cfg.RVH) begin
              lsu_exception_o.tval2 = CVA6Cfg.GPLEN'(lsu_gpaddr_q[(CVA6Cfg.IS_XLEN32 ? CVA6Cfg.VLEN : CVA6Cfg.GPLEN)-1:0]);
              lsu_exception_o.tinst = '0;
              lsu_exception_o.gva = ld_st_v_i;
            end
          end else if ((en_ld_st_translation_i || !CVA6Cfg.RVH) && (!dtlb_pte_q.w || daccess_err || canonical_addr_check || !dtlb_pte_q.d)) begin
            lsu_exception_o.cause = riscv::STORE_PAGE_FAULT;
            lsu_exception_o.valid = 1'b1;
            if (CVA6Cfg.TvalEn)
              lsu_exception_o.tval = {
                {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, lsu_vaddr_q
              };
            if (CVA6Cfg.RVH) begin
              lsu_exception_o.tval2 = '0;
              lsu_exception_o.tinst = lsu_tinst_q;
              lsu_exception_o.gva   = ld_st_v_i;
            end
          end
          // this is a load
        end else begin
          if (CVA6Cfg.RVH && d_g_st_access_err) begin
            lsu_exception_o.cause = riscv::LOAD_GUEST_PAGE_FAULT;
            lsu_exception_o.valid = 1'b1;
            if (CVA6Cfg.TvalEn)
              lsu_exception_o.tval = {
                {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, lsu_vaddr_q
              };
            if (CVA6Cfg.RVH) begin
              lsu_exception_o.tval2 = CVA6Cfg.GPLEN'(lsu_gpaddr_q[(CVA6Cfg.IS_XLEN32 ? CVA6Cfg.VLEN : CVA6Cfg.GPLEN)-1:0]);
              lsu_exception_o.tinst = '0;
              lsu_exception_o.gva = ld_st_v_i;
            end
            // check for sufficient access privileges - throw a page fault if necessary
          end else if (daccess_err || canonical_addr_check || (en_ld_st_translation_i && !load_access_ok)) begin
            lsu_exception_o.cause = riscv::LOAD_PAGE_FAULT;
            lsu_exception_o.valid = 1'b1;
            if (CVA6Cfg.TvalEn)
              lsu_exception_o.tval = {
                {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, lsu_vaddr_q
              };
            if (CVA6Cfg.RVH) begin
              lsu_exception_o.tval2 = '0;
              lsu_exception_o.tinst = lsu_tinst_q;
              lsu_exception_o.gva   = ld_st_v_i;
            end
          end
        end
      end else

      // ---------
      // DTLB Miss
      // ---------
      // watch out for exceptions
      if (ptw_active && !walking_instr) begin
        // page table walker threw an exception
        if (ptw_error) begin
          // an error makes the translation valid
          lsu_valid_o = 1'b1;
          // the page table walker can only throw page faults
          if (lsu_is_store_q) begin
            if (CVA6Cfg.RVH && ptw_error_at_g_st) begin
              lsu_exception_o.cause = riscv::STORE_GUEST_PAGE_FAULT;
              lsu_exception_o.valid = 1'b1;
              if (CVA6Cfg.TvalEn)
                lsu_exception_o.tval = {
                  {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, update_vaddr
                };
              if (CVA6Cfg.RVH) begin
                lsu_exception_o.tval2 = ptw_bad_gpaddr[CVA6Cfg.GPLEN-1:0];
                lsu_exception_o.tinst = (ptw_err_at_g_int_st ? (CVA6Cfg.IS_XLEN64 ? riscv::READ_64_PSEUDOINSTRUCTION : riscv::READ_32_PSEUDOINSTRUCTION) : '0);
                lsu_exception_o.gva = ld_st_v_i;
              end
            end else begin
              lsu_exception_o.cause = riscv::STORE_PAGE_FAULT;
              lsu_exception_o.valid = 1'b1;
              if (CVA6Cfg.TvalEn)
                lsu_exception_o.tval = {
                  {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, update_vaddr
                };
              if (CVA6Cfg.RVH) begin
                lsu_exception_o.tval2 = '0;
                lsu_exception_o.tinst = lsu_tinst_q;
                lsu_exception_o.gva   = ld_st_v_i;
              end
            end
          end else begin
            if (CVA6Cfg.RVH && ptw_error_at_g_st) begin
              lsu_exception_o.cause = riscv::LOAD_GUEST_PAGE_FAULT;
              lsu_exception_o.valid = 1'b1;
              if (CVA6Cfg.TvalEn)
                lsu_exception_o.tval = {
                  {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, update_vaddr
                };
              if (CVA6Cfg.RVH) begin
                lsu_exception_o.tval2 = ptw_bad_gpaddr[CVA6Cfg.GPLEN-1:0];
                lsu_exception_o.tinst = (ptw_err_at_g_int_st ? (CVA6Cfg.IS_XLEN64 ? riscv::READ_64_PSEUDOINSTRUCTION : riscv::READ_32_PSEUDOINSTRUCTION) : '0);
                lsu_exception_o.gva = ld_st_v_i;
              end
            end else begin
              lsu_exception_o.cause = riscv::LOAD_PAGE_FAULT;
              lsu_exception_o.valid = 1'b1;
              if (CVA6Cfg.TvalEn)
                lsu_exception_o.tval = {
                  {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, update_vaddr
                };
              if (CVA6Cfg.RVH) begin
                lsu_exception_o.tval2 = '0;
                lsu_exception_o.tinst = lsu_tinst_q;
                lsu_exception_o.gva   = ld_st_v_i;
              end
            end
          end
        end
        if (ptw_access_exception) begin
          // an error makes the translation valid
          lsu_valid_o = 1'b1;
          // Any fault of the page table walk should be based of the original access type
          if (lsu_is_store_q && !CVA6Cfg.RVH) begin
            lsu_exception_o.cause = riscv::ST_ACCESS_FAULT;
            lsu_exception_o.valid = 1'b1;
            if (CVA6Cfg.TvalEn)
              lsu_exception_o.tval = {
                {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, update_vaddr
              };
          end else begin
            // the page table walker can only throw page faults
            lsu_exception_o.cause = riscv::LD_ACCESS_FAULT;
            lsu_exception_o.valid = 1'b1;
            if (CVA6Cfg.TvalEn)
              lsu_exception_o.tval = {
                {CVA6Cfg.XLEN - CVA6Cfg.VLEN{lsu_vaddr_q[CVA6Cfg.VLEN-1]}}, update_vaddr
              };
            if (CVA6Cfg.RVH) begin
              lsu_exception_o.tval2 = '0;
              lsu_exception_o.tinst = lsu_tinst_q;
              lsu_exception_o.gva   = ld_st_v_i;
            end
          end
        end
      end
    end
  end


  // ------------------------------------------------------------------------------------------------------------------
  // G11d: PMP result cached per page for loads and stores (RV32 HDS Section 8.4.13)
  // Clock 1: the decision comes from the DTLB summary bits {uni, w, r} (translated, uniform page), the page cache
  // (identity entries: untranslated; sub-page entries: 4 KiB page of a non-uniform DTLB page) or the exact-access entry
  // (one word of a non-uniform 4 KiB page). It is registered into clock 2 (lsu_pmp_allow_o). No decision: the access
  // misses (lsu_dtlb_hit_o low) and the summary unit (two clocks after its request register) or the exact check (one
  // clock) fills the missing information; the load or store unit retries as after a DTLB miss.
  // G11f (VlsitG11f = 1, requires G11d): the same for instruction fetches (RV32 HDS Section 8.4.14). The fetch decision
  // {uni, x} (PMP X and "inside one execute region") comes, in the I-cache READ clock, from the ITLB bits, the fetch page
  // cache, the fetch line entry (64 B) or the exact fetch entry (8 B granule); without it fetch_valid stays low and the
  // I-cache repeats the request (as on an ITLB miss) while the shared summary unit or the exact fetch check fills it.
  // ------------------------------------------------------------------------------------------------------------------
  if (VlsitG11d != 0) begin : gen_g11d
    localparam int unsigned NId = VlsitG11dIdEntries;
    localparam int unsigned NSub = VlsitG11dSubEntries;
    localparam int unsigned NPc = NId + NSub;
    localparam int unsigned NFId = VlsitG11fIdEntries;
    localparam int unsigned NFSub = VlsitG11fSubEntries;
    localparam int unsigned NFpc = NFId + NFSub;
    localparam int unsigned NPmp = CVA6Cfg.NrPMPEntries;
    localparam int unsigned PNW = CVA6Cfg.PLEN - 12;  // physical page number width
    localparam int unsigned VPW = CVA6Cfg.VLEN - 12;  // virtual page number width
    localparam int unsigned AW = CVA6Cfg.ASID_WIDTH;
    localparam int unsigned IdPtrW = (NId > 1) ? $clog2(NId) : 1;
    localparam int unsigned SubPtrW = (NSub > 1) ? $clog2(NSub) : 1;
    localparam int unsigned PcIdxW = (NPc > 1) ? $clog2(NPc) : 1;
    localparam int unsigned FIdPtrW = (NFId > 1) ? $clog2(NFId) : 1;
    localparam int unsigned FSubPtrW = (NFSub > 1) ? $clog2(NFSub) : 1;
    localparam int unsigned FpcIdxW = (NFpc > 1) ? $clog2(NFpc) : 1;
    // summary-unit targets and range sizes
    localparam logic [2:0] T_DTLB = 3'd0, T_ITLB = 3'd1, T_PC = 3'd2, T_FPC = 3'd3, T_FL = 3'd4;
    localparam logic [1:0] SZ_4K = 2'd0, SZ_4M = 2'd1, SZ_64B = 2'd2;

    // ---- parameter checks (scope: RV32, Sv32, no hypervisor, no Svnapot)
    if ((VlsitG11d > 1) || !(NId inside {1, 2, 4, 8}) || !(NSub inside {1, 2, 4})) begin : gen_bad_g11d_param
      $error("VlsitG11d must be 0 or 1, VlsitG11dIdEntries 1/2/4/8, VlsitG11dSubEntries 1/2/4");
    end
    if ((VlsitG11f > 1) || !(NFId inside {1, 2, 4}) || !(NFSub inside {1, 2})) begin : gen_bad_g11f_param
      $error("VlsitG11f must be 0 or 1, VlsitG11fIdEntries 1/2/4, VlsitG11fSubEntries 1/2");
    end
    if (CVA6Cfg.RVH || (CVA6Cfg.PtLevels != 2) || CVA6Cfg.SvnapotEn || (NPmp == 0)) begin : gen_bad_g11d_cfg
      $error("VlsitG11d requires Sv32 (PtLevels = 2), no hypervisor, no Svnapot and at least one PMP entry");
    end

    logic flush;  // clear every cached PMP result and every fill in flight
    logic cls_m;  // clock 1: access class M (only locked entries apply, no match = allow)
    logic tr;  // clock 1: the access is translated
    assign flush = pmp_written_i | flush_tlb_i;
    assign cls_m = (ld_st_priv_lvl_i == riscv::PRIV_LVL_M);
    assign tr    = en_ld_st_translation_i;

    // ---- page cache: entries [0, NId) identity (key: page, class), [NId, NPc) sub-page (key: virtual page, ASID)
    logic [NPc-1:0] pc_v_q;
    logic [NPc-1:0][VPW-1:0] pc_vpn_q;
    logic [NPc-1:0] pc_cls_q;
    logic [NPc-1:0][AW-1:0] pc_asid_q;
    logic [NPc-1:0][2:0] pc_sum_q;  // {uni, w, r}
    logic [IdPtrW-1:0] id_rr_q;
    logic [SubPtrW-1:0] sub_rr_q;
    logic pc_hit;
    logic [2:0] pc_sum;
    logic [CVA6Cfg.VLEN-3:0] w_va_q;

    // G18: page and word compares on the address, or sum-addressed on its two addends
    logic [NPc-1:0] g18_pc_match;
    logic g18_w_match;
    if (VlsitG18 != 0) begin : gen_g18_cmp
      logic c12, c2;  // carries into bit 12 and bit 2 of the address
      logic [12:0] s12;
      logic [2:0] s2;
      assign s12 = {1'b0, lsu_va_a_i[11:0]} + {1'b0, lsu_va_b_i[11:0]};
      assign s2  = {1'b0, lsu_va_a_i[1:0]} + {1'b0, lsu_va_b_i[1:0]};
      assign c12 = s12[12];
      assign c2  = s2[2];
      for (genvar i = 0; i < NPc; i++) begin : gen_pc
        logic [VPW-1:0] k, g;
        assign k = pc_vpn_q[i];
        assign g = (lsu_va_a_i[CVA6Cfg.VLEN-1:12] & lsu_va_b_i[CVA6Cfg.VLEN-1:12]) |
                   ((lsu_va_a_i[CVA6Cfg.VLEN-1:12] | lsu_va_b_i[CVA6Cfg.VLEN-1:12]) & ~k);
        assign g18_pc_match[i] = ((lsu_va_a_i[CVA6Cfg.VLEN-1:12] ^ lsu_va_b_i[CVA6Cfg.VLEN-1:12] ^ k) ==
                                  {g[VPW-2:0], c12});
      end
      logic [CVA6Cfg.VLEN-3:0] wg;
      assign wg = (lsu_va_a_i[CVA6Cfg.VLEN-1:2] & lsu_va_b_i[CVA6Cfg.VLEN-1:2]) |
                  ((lsu_va_a_i[CVA6Cfg.VLEN-1:2] | lsu_va_b_i[CVA6Cfg.VLEN-1:2]) & ~w_va_q);
      assign g18_w_match = ((lsu_va_a_i[CVA6Cfg.VLEN-1:2] ^ lsu_va_b_i[CVA6Cfg.VLEN-1:2] ^ w_va_q) ==
                            {wg[CVA6Cfg.VLEN-4:0], c2});
    end else begin : gen_g18_cmp_off
      for (genvar i = 0; i < NPc; i++) begin : gen_pc
        assign g18_pc_match[i] = (pc_vpn_q[i] == lsu_vaddr_i[CVA6Cfg.VLEN-1:12]);
      end
      assign g18_w_match = (w_va_q == lsu_vaddr_i[CVA6Cfg.VLEN-1:2]);
    end

    always_comb begin : p_pc_lookup
      pc_hit = 1'b0;
      pc_sum = '0;
      for (int unsigned i = 0; i < NPc; i++) begin
        if (pc_v_q[i] && g18_pc_match[i] &&
            ((i < NId) ? (!tr && (pc_cls_q[i] == cls_m)) : (tr && (pc_asid_q[i] == dtlb_lu_asid)))) begin
          pc_hit = 1'b1;
          pc_sum = pc_sum | pc_sum_q[i];  // at most one entry matches
        end
      end
    end

    // ---- exact-access entry (one word of a non-uniform 4 KiB page)
    logic w_v_q, w_st_q, w_tr_q, w_cls_q, w_allow_q;
    logic [AW-1:0] w_asid_q;
    logic w_hit;
    assign w_hit = w_v_q && g18_w_match && (w_st_q == lsu_is_store_i) &&
                   (w_tr_q == tr) && (w_cls_q == cls_m) && (!tr || (w_asid_q == dtlb_lu_asid));

    // ---- clock 1: decision
    logic dtlb_uni;  // translated access to a uniform DTLB page
    logic pc_uni;  // page-cache entry of a uniform page
    logic need;  // the access has a page but no decision
    logic allow_n, need_pc_n, need_w_n;
    assign dtlb_uni = tr && dtlb_lu_pmp[2];
    assign pc_uni = pc_hit && pc_sum[2];
    assign g11d_ready = misaligned_ex_i.valid || (!flush && (w_hit || dtlb_uni || pc_uni));
    assign allow_n = w_hit ? w_allow_q :
                     dtlb_uni ? (lsu_is_store_i ? dtlb_lu_pmp[1] : dtlb_lu_pmp[0]) :
                                (lsu_is_store_i ? pc_sum[1] : pc_sum[0]);
    assign need = lsu_req_i && !misaligned_ex_i.valid && !g11d_ready && !flush && (tr ? dtlb_lu_hit : 1'b1);
    assign need_pc_n = need && !pc_hit;  // no summary of this 4 KiB page yet
    assign need_w_n = need && pc_hit;  // the 4 KiB page is not uniform: exact check of this word

    logic allow_q, need_pc_q, need_w_q, cls_q, tr_q;
    logic [AW-1:0] asid_q;
    always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_c2
      if (~rst_ni) begin
        g11d_ready_q <= 1'b0;
        allow_q      <= 1'b0;
        need_pc_q    <= 1'b0;
        need_w_q     <= 1'b0;
        cls_q        <= 1'b0;
        tr_q         <= 1'b0;
        asid_q       <= '0;
      end else begin
        g11d_ready_q <= g11d_ready;
        allow_q      <= allow_n;
        need_pc_q    <= need_pc_n;
        need_w_q     <= need_w_n;
        cls_q        <= cls_m;
        tr_q         <= tr;
        asid_q       <= dtlb_lu_asid;
      end
    end
    assign lsu_pmp_allow_o = allow_q;

    // ---- G11f fetch-side requests to the summary unit (driven in gen_g11f, tied off without G11f)
    logic f_req;  // a fetch page (4 KiB) or line (64 B) summary is requested this clock
    logic f_line;  // the request is for a line
    logic [PNW-1:0] f_ppn;  // physical page of the fetch
    logic [5:0] f_lin;  // line inside the page
    logic f_cls;  // class of the fetch (M or S/U)
    logic f_take;  // the summary unit accepts the fetch request
    logic itlb_take;  // the summary unit accepts an ITLB update
    logic f_busy;  // a fetch page or line summary is in the summary unit

    // ---- summary unit, stage 0: request register
    // priority: DTLB update, ITLB update, data page-cache fill, fetch page or line fill
    logic s0_v_q, s0_cls_q;
    logic [2:0] s0_tgt_q;
    logic [1:0] s0_size_q;
    logic [PNW-1:0] s0_ppn_q;
    logic [5:0] s0_lin_q;
    logic s1_v_q, s1_cls_q, s1_rin_q, s1_rovl_q;
    logic [2:0] s1_tgt_q;
    logic [NPmp-1:0] s1_dis_q, s1_con_q;  // per PMP entry: disjoint from the range, contains the range
    tlb_update_cva6_t upd_q;  // DTLB update held during the summary
    tlb_update_cva6_t updi_q;  // ITLB update held during the summary (G11f)
    logic [VPW-1:0] pk_vpn_q;  // page-cache key and entry of the fill
    logic pk_cls_q;
    logic [AW-1:0] pk_asid_q;
    logic [PcIdxW-1:0] pk_idx_q;
    logic pc_busy, dtlb_take, pc_start;
    logic [PcIdxW-1:0] pc_idx_n;

    assign g11d_dtlb_busy = (s0_v_q && (s0_tgt_q == T_DTLB)) || (s1_v_q && (s1_tgt_q == T_DTLB));
    assign g11f_itlb_busy = (VlsitG11f != 0) && ((s0_v_q && (s0_tgt_q == T_ITLB)) || (s1_v_q && (s1_tgt_q == T_ITLB)));
    assign pc_busy = (s0_v_q && (s0_tgt_q == T_PC)) || (s1_v_q && (s1_tgt_q == T_PC));
    assign f_busy = (s0_v_q && (s0_tgt_q inside {T_FPC, T_FL})) || (s1_v_q && (s1_tgt_q inside {T_FPC, T_FL}));
    // an update that arrives while another one of the same TLB is held is dropped: the access misses again and is refilled
    assign dtlb_take = update_dtlb.valid && !g11d_dtlb_busy && !flush;
    assign itlb_take = (VlsitG11f != 0) && update_itlb.valid && !g11f_itlb_busy && !flush;
    assign pc_start = need_pc_q && lsu_req_q && !pc_busy && !update_dtlb.valid && !itlb_take && !flush;
    assign f_take = f_req && !f_busy && !update_dtlb.valid && !itlb_take && !pc_start && !flush;
    assign pc_idx_n = tr_q ? PcIdxW'(NId + sub_rr_q) : PcIdxW'(id_rr_q);

    always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_s0
      if (~rst_ni) begin
        s0_v_q    <= 1'b0;
        s0_tgt_q  <= T_DTLB;
        s0_size_q <= SZ_4K;
        s0_cls_q  <= 1'b0;
        s0_ppn_q  <= '0;
        s0_lin_q  <= '0;
        upd_q     <= '0;
        updi_q    <= '0;
        pk_vpn_q  <= '0;
        pk_cls_q  <= 1'b0;
        pk_asid_q <= '0;
        pk_idx_q  <= '0;
      end else begin
        s0_v_q <= dtlb_take || itlb_take || pc_start || f_take;
        if (dtlb_take) begin
          // translated pages are summarized for the S/U class (a translated access never runs in M-mode)
          s0_tgt_q  <= T_DTLB;
          s0_size_q <= update_dtlb.is_page[0][0] ? SZ_4M : SZ_4K;
          s0_cls_q  <= 1'b0;
          s0_ppn_q  <= update_dtlb.content.ppn[PNW-1:0];
          upd_q     <= update_dtlb;
        end else if (itlb_take) begin
          s0_tgt_q  <= T_ITLB;
          s0_size_q <= update_itlb.is_page[0][0] ? SZ_4M : SZ_4K;
          s0_cls_q  <= 1'b0;
          s0_ppn_q  <= update_itlb.content.ppn[PNW-1:0];
          updi_q    <= update_itlb;
        end else if (pc_start) begin
          // 4 KiB page of the access in clock 2 (the physical page: untranslated, or from the DTLB hit)
          s0_tgt_q  <= T_PC;
          s0_size_q <= SZ_4K;
          s0_cls_q  <= cls_q;
          s0_ppn_q  <= lsu_paddr_o[CVA6Cfg.PLEN-1:12];
          pk_vpn_q  <= lsu_vaddr_q[CVA6Cfg.VLEN-1:12];
          pk_cls_q  <= cls_q;
          pk_asid_q <= tr_q ? asid_q : '0;
          pk_idx_q  <= pc_idx_n;
        end else if (f_take) begin
          s0_tgt_q  <= f_line ? T_FL : T_FPC;
          s0_size_q <= f_line ? SZ_64B : SZ_4K;
          s0_cls_q  <= f_cls;
          s0_ppn_q  <= f_ppn;
          s0_lin_q  <= f_lin;
        end
      end
    end

    // ---- summary unit, stage 1: classify every PMP entry and the execute regions against the range [pb, pe)
    // (35-bit byte addresses; TOR bounds with bit 0 of pmpaddr cleared (G = 1); NAPOT mask from pmpaddr ^ (pmpaddr + 1);
    // NA4 never matches in this CVA6 and OFF never matches: both disjoint)
    logic [CVA6Cfg.PLEN-1:0] pbase, pmask;  // range base and range mask (ones above the range offset)
    logic [CVA6Cfg.PLEN:0] pb, pe, psize;
    logic [NPmp-1:0] le_pb, ge_pe, dis_n, con_n;
    logic rin_n, rovl_n;  // range inside one execute region, range overlaps an execute region
    always_comb begin : p_range
      case (s0_size_q)
        SZ_4M: begin
          pbase = {s0_ppn_q[PNW-1:10], 22'b0};
          pmask = {{(CVA6Cfg.PLEN - 22) {1'b1}}, 22'b0};
          psize = (CVA6Cfg.PLEN + 1)'(1 << 22);
        end
        SZ_64B: begin
          pbase = {s0_ppn_q, s0_lin_q, 6'b0};
          pmask = {{(CVA6Cfg.PLEN - 6) {1'b1}}, 6'b0};
          psize = (CVA6Cfg.PLEN + 1)'(1 << 6);
        end
        default: begin
          pbase = {s0_ppn_q, 12'b0};
          pmask = {{(CVA6Cfg.PLEN - 12) {1'b1}}, 12'b0};
          psize = (CVA6Cfg.PLEN + 1)'(1 << 12);
        end
      endcase
    end
    assign pb = {1'b0, pbase};
    assign pe = pb + psize;

    // execute regions (PMA, config_pkg::is_inside_execute_regions): constant bounds; no region = everything executable
    always_comb begin : p_region
      rin_n  = (CVA6Cfg.NrExecuteRegionRules == 0);
      rovl_n = 1'b0;
      for (int unsigned k = 0; k < CVA6Cfg.NrExecuteRegionRules; k++) begin
        if ((65'(pb) >= 65'(CVA6Cfg.ExecuteRegionAddrBase[k])) &&
            (65'(pe) <= 65'(CVA6Cfg.ExecuteRegionAddrBase[k]) + 65'(CVA6Cfg.ExecuteRegionLength[k])))
          rin_n = 1'b1;
        if ((65'(pb) < 65'(CVA6Cfg.ExecuteRegionAddrBase[k]) + 65'(CVA6Cfg.ExecuteRegionLength[k])) &&
            (65'(pe) > 65'(CVA6Cfg.ExecuteRegionAddrBase[k])))
          rovl_n = 1'b1;
      end
    end

    logic [NPmp-1:0][CVA6Cfg.PLEN:0] tor_a;  // TOR bound of each pmpaddr (bit 0 cleared), byte address
    for (genvar i = 0; i < NPmp; i++) begin : gen_cls
      logic [CVA6Cfg.PLEN-2:0] a_inc, low_ones;  // pmpaddr + 1, pmpaddr ^ (pmpaddr + 1) (one more bit)
      logic [CVA6Cfg.PLEN-1:0] nmask, nbase;
      logic nmatch, nge, tor_dis, tor_con;
      assign tor_a[i] = {1'b0, pmpaddr_i[i][CVA6Cfg.PLEN-3:1], 3'b000};
      assign le_pb[i] = (tor_a[i] <= pb);
      assign ge_pe[i] = (tor_a[i] >= pe);
      // TOR: [lo, hi) with lo = bound of entry i-1 (0 for entry 0) and hi = bound of entry i
      if (i == 0) begin : gen_first
        assign tor_dis = le_pb[i];
        assign tor_con = ge_pe[i];
      end else begin : gen_next
        assign tor_dis = le_pb[i] || ge_pe[i-1] || (tor_a[i-1] >= tor_a[i]);
        assign tor_con = le_pb[i-1] && ge_pe[i];
      end
      // NAPOT: region of 2^(t+3) bytes, t = trailing ones of pmpaddr (same mask and base as pmp_entry.sv)
      assign a_inc = {1'b0, pmpaddr_i[i]} + 1'b1;
      assign low_ones = {1'b0, pmpaddr_i[i]} ^ a_inc;
      assign nmask = {~low_ones[CVA6Cfg.PLEN-3:0], 2'b00};
      assign nbase = {pmpaddr_i[i], 2'b00} & nmask;
      assign nmatch = (((pbase ^ nbase) & nmask & pmask) == '0);  // the region and the range overlap
      assign nge = ((nmask & ~pmask) == '0);  // the region is at least as large as the range
      always_comb begin : p_cls
        case (pmpcfg_i[i].addr_mode)
          riscv::TOR: begin
            dis_n[i] = tor_dis;
            con_n[i] = tor_con;
          end
          riscv::NAPOT: begin
            dis_n[i] = !nmatch;
            con_n[i] = nmatch && nge;
          end
          default: begin
            dis_n[i] = 1'b1;
            con_n[i] = 1'b0;
          end
        endcase
      end
    end

    always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_s1
      if (~rst_ni) begin
        s1_v_q    <= 1'b0;
        s1_tgt_q  <= T_DTLB;
        s1_cls_q  <= 1'b0;
        s1_dis_q  <= '0;
        s1_con_q  <= '0;
        s1_rin_q  <= 1'b0;
        s1_rovl_q <= 1'b0;
      end else begin
        s1_v_q    <= s0_v_q && !flush;
        s1_tgt_q  <= s0_tgt_q;
        s1_cls_q  <= s0_cls_q;
        s1_dis_q  <= dis_n;
        s1_con_q  <= con_n;
        s1_rin_q  <= rin_n;
        s1_rovl_q <= rovl_n;
      end
    end

    // ---- summary unit, stage 2: the first applicable entry that is not disjoint decides (as pmp.sv)
    logic [3:0] sum4;  // {uni, x, w, r} of the PMP alone
    logic [2:0] sum;  // data summary {uni, w, r}
    logic [1:0] fsum;  // fetch summary {uni, x}: PMP X and inside one execute region
    logic wen;
    always_comb begin : p_prio
      logic found;
      found = 1'b0;
      sum4  = {1'b1, s1_cls_q, s1_cls_q, s1_cls_q};  // no entry intersects: allow in M, refuse in S/U
      for (int unsigned i = 0; i < NPmp; i++) begin
        if (!found && (!s1_cls_q || pmpcfg_i[i].locked) && !s1_dis_q[i]) begin
          found = 1'b1;
          sum4  = s1_con_q[i] ? {1'b1, pmpcfg_i[i].access_type.x, pmpcfg_i[i].access_type.w,
                                 pmpcfg_i[i].access_type.r} : 4'b0000;
        end
      end
    end
    assign sum  = {sum4[3], sum4[1:0]};
    assign fsum = {sum4[3] && (s1_rin_q || !s1_rovl_q), sum4[2] && s1_rin_q};
    assign wen  = s1_v_q && !flush;

    // DTLB and ITLB writes: the held update with its summary
    always_comb begin : p_tlb_upd
      update_dtlb_in       = upd_q;
      update_dtlb_in.valid = wen && (s1_tgt_q == T_DTLB);
      if (VlsitG11f != 0) begin
        update_itlb_in       = updi_q;
        update_itlb_in.valid = wen && (s1_tgt_q == T_ITLB);
      end else begin
        update_itlb_in = update_itlb;
      end
    end
    assign dtlb_upd_pmp = sum;
    assign itlb_upd_pmp = {fsum, 1'b0};

    // page-cache write and replacement
    always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_pc
      if (~rst_ni) begin
        pc_v_q    <= '0;
        pc_vpn_q  <= '0;
        pc_cls_q  <= '0;
        pc_asid_q <= '0;
        pc_sum_q  <= '0;
        id_rr_q   <= '0;
        sub_rr_q  <= '0;
      end else if (flush) begin
        pc_v_q <= '0;
      end else if (wen && (s1_tgt_q == T_PC)) begin
        pc_v_q[pk_idx_q]    <= 1'b1;
        pc_vpn_q[pk_idx_q]  <= pk_vpn_q;
        pc_cls_q[pk_idx_q]  <= pk_cls_q;
        pc_asid_q[pk_idx_q] <= pk_asid_q;
        pc_sum_q[pk_idx_q]  <= sum;
        if (pk_idx_q < PcIdxW'(NId)) id_rr_q <= (NId > 1) ? IdPtrW'(id_rr_q + 1'b1) : '0;
        else sub_rr_q <= (NSub > 1) ? SubPtrW'(sub_rr_q + 1'b1) : '0;
      end
    end

    // ---- exact check: request register (clock 2), full PMP check from registers, entry write (one clock later)
    logic x_v_q, x_st_q, x_tr_q, x_cls_q;
    logic [CVA6Cfg.PLEN-1:0] x_paddr_q;
    logic [CVA6Cfg.VLEN-3:0] x_va_q;
    logic [AW-1:0] x_asid_q;
    logic x_allow;
    always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_x
      if (~rst_ni) begin
        x_v_q     <= 1'b0;
        x_st_q    <= 1'b0;
        x_tr_q    <= 1'b0;
        x_cls_q   <= 1'b0;
        x_paddr_q <= '0;
        x_va_q    <= '0;
        x_asid_q  <= '0;
      end else begin
        x_v_q <= need_w_q && lsu_req_q && !x_v_q && !flush;
        if (need_w_q && lsu_req_q && !x_v_q) begin
          x_st_q    <= lsu_is_store_q;
          x_tr_q    <= tr_q;
          x_cls_q   <= cls_q;
          x_paddr_q <= lsu_paddr_o;
          x_va_q    <= lsu_vaddr_q[CVA6Cfg.VLEN-1:2];
          x_asid_q  <= tr_q ? asid_q : '0;
        end
      end
    end

    pmp #(
        .VlsitPipe(VlsitPipe),
        .CVA6Cfg  (CVA6Cfg)
    ) i_pmp_exact (
        .addr_i       (x_paddr_q),
        .priv_lvl_i   (x_cls_q ? riscv::PRIV_LVL_M : riscv::PRIV_LVL_S),
        .access_type_i(x_st_q ? riscv::ACCESS_WRITE : riscv::ACCESS_READ),
        .conf_addr_i  (pmpaddr_i),
        .conf_i       (pmpcfg_i),
        .napot_mask_i (pmp_napot_mask_i),
        .napot_base_i (pmp_napot_base_i),
        .allow_o      (x_allow)
    );

    always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_w
      if (~rst_ni) begin
        w_v_q     <= 1'b0;
        w_st_q    <= 1'b0;
        w_tr_q    <= 1'b0;
        w_cls_q   <= 1'b0;
        w_allow_q <= 1'b0;
        w_va_q    <= '0;
        w_asid_q  <= '0;
      end else if (flush) begin
        w_v_q <= 1'b0;
      end else if (x_v_q) begin
        w_v_q     <= 1'b1;
        w_st_q    <= x_st_q;
        w_tr_q    <= x_tr_q;
        w_cls_q   <= x_cls_q;
        w_allow_q <= x_allow;
        w_va_q    <= x_va_q;
        w_asid_q  <= x_asid_q;
      end
    end

    // ================================================================================================================
    // G11f: fetch side
    // ================================================================================================================
    if (VlsitG11f != 0) begin : gen_g11f
      logic fcls_m;  // class of the fetch (M: only locked entries apply)
      logic ftr;  // the fetch is translated
      logic [CVA6Cfg.VLEN-1:0] fva;
      assign fcls_m = (priv_lvl_i == riscv::PRIV_LVL_M);
      assign ftr    = enable_translation_i;
      assign fva    = icache_areq_i.fetch_vaddr;

      // fetch page cache: [0, NFId) identity (key: page, class), [NFId, NFpc) sub-page (key: virtual page, ASID)
      logic [NFpc-1:0] fpc_v_q;
      logic [NFpc-1:0][VPW-1:0] fpc_vpn_q;
      logic [NFpc-1:0] fpc_cls_q;
      logic [NFpc-1:0][AW-1:0] fpc_asid_q;
      logic [NFpc-1:0][1:0] fpc_sum_q;  // {uni, x}
      logic [FIdPtrW-1:0] fid_rr_q;
      logic [FSubPtrW-1:0] fsub_rr_q;
      logic fpc_hit;
      logic [1:0] fpc_sum;
      always_comb begin : p_fpc_lookup
        fpc_hit = 1'b0;
        fpc_sum = '0;
        for (int unsigned i = 0; i < NFpc; i++) begin
          if (fpc_v_q[i] && (fpc_vpn_q[i] == fva[CVA6Cfg.VLEN-1:12]) &&
              ((i < NFId) ? (!ftr && (fpc_cls_q[i] == fcls_m)) : (ftr && (fpc_asid_q[i] == itlb_lu_asid)))) begin
            fpc_hit = 1'b1;
            fpc_sum = fpc_sum | fpc_sum_q[i];  // at most one entry matches
          end
        end
      end

      // fetch line entry (64 B of a non-uniform 4 KiB page) and exact fetch entry (8 B granule of a non-uniform line)
      logic fl_v_q, fl_tr_q, fl_cls_q;
      logic [CVA6Cfg.VLEN-7:0] fl_va_q;
      logic [AW-1:0] fl_asid_q;
      logic [1:0] fl_sum_q;
      logic fx_v_q, fx_tr_q, fx_cls_q, fx_x_q;
      logic [CVA6Cfg.VLEN-4:0] fx_va_q;
      logic [AW-1:0] fx_asid_q;
      logic fl_hit, fx_hit;
      assign fl_hit = fl_v_q && (fl_va_q == fva[CVA6Cfg.VLEN-1:6]) && (fl_tr_q == ftr) && (fl_cls_q == fcls_m) &&
                      (!ftr || (fl_asid_q == itlb_lu_asid));
      assign fx_hit = fx_v_q && (fx_va_q == fva[CVA6Cfg.VLEN-1:3]) && (fx_tr_q == ftr) && (fx_cls_q == fcls_m) &&
                      (!ftr || (fx_asid_q == itlb_lu_asid));

      // decision in the I-cache READ clock
      logic itlb_uni, fpc_uni, fl_uni, fneed;
      assign itlb_uni = ftr && itlb_lu_pmp[2];
      assign fpc_uni  = fpc_hit && fpc_sum[1];
      assign fl_uni   = fl_hit && fl_sum_q[1];
      assign g11f_fready = !flush && (fx_hit || fl_uni || itlb_uni || fpc_uni);
      assign fetch_pmp_x_o = fx_hit ? fx_x_q : fl_uni ? fl_sum_q[0] : itlb_uni ? itlb_lu_pmp[1] : fpc_sum[0];
      assign fetch_pmp_cached_o = g11f_fready;
      assign fneed = icache_areq_i.fetch_req && !g11f_fready && !flush && (ftr ? itlb_lu_hit : 1'b1);

      // fill requests: registered one clock (the I-cache repeats the same request meanwhile)
      logic fneed_pc_q, fneed_line_q, fneed_x_q, ftr_q, fcls_q;
      logic [CVA6Cfg.VLEN-1:0] fva_q;
      logic [CVA6Cfg.PLEN-1:0] fpa_q;
      logic [AW-1:0] fasid_q;
      always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_freq
        if (~rst_ni) begin
          fneed_pc_q   <= 1'b0;
          fneed_line_q <= 1'b0;
          fneed_x_q    <= 1'b0;
          ftr_q        <= 1'b0;
          fcls_q       <= 1'b0;
          fva_q        <= '0;
          fpa_q        <= '0;
          fasid_q      <= '0;
        end else begin
          fneed_pc_q   <= fneed && !fpc_hit;  // no summary of this 4 KiB page yet
          fneed_line_q <= fneed && fpc_hit && !fl_hit;  // page not uniform: summary of this line
          fneed_x_q    <= fneed && fpc_hit && fl_hit;  // line not uniform: exact check of this granule
          ftr_q        <= ftr;
          fcls_q       <= fcls_m;
          fva_q        <= fva;
          fpa_q        <= icache_areq_o.fetch_paddr;
          fasid_q      <= itlb_lu_asid;
        end
      end
      assign f_req  = (fneed_pc_q || fneed_line_q) && !flush;
      assign f_line = fneed_line_q;
      assign f_ppn  = fpa_q[CVA6Cfg.PLEN-1:12];
      assign f_lin  = fpa_q[11:6];
      assign f_cls  = fcls_q;

      // key and entry of the fetch fill in the summary unit
      logic [VPW-1:0] fk_vpn_q;
      logic [CVA6Cfg.VLEN-7:0] fk_line_q;
      logic fk_tr_q, fk_cls_q;
      logic [AW-1:0] fk_asid_q;
      logic [FpcIdxW-1:0] fk_idx_q;
      always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_fk
        if (~rst_ni) begin
          fk_vpn_q  <= '0;
          fk_line_q <= '0;
          fk_tr_q   <= 1'b0;
          fk_cls_q  <= 1'b0;
          fk_asid_q <= '0;
          fk_idx_q  <= '0;
        end else if (f_take) begin
          fk_vpn_q  <= fva_q[CVA6Cfg.VLEN-1:12];
          fk_line_q <= fva_q[CVA6Cfg.VLEN-1:6];
          fk_tr_q   <= ftr_q;
          fk_cls_q  <= fcls_q;
          fk_asid_q <= ftr_q ? fasid_q : '0;
          fk_idx_q  <= ftr_q ? FpcIdxW'(NFId + fsub_rr_q) : FpcIdxW'(fid_rr_q);
        end
      end

      // fetch page-cache and line-entry writes
      always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_fpc
        if (~rst_ni) begin
          fpc_v_q    <= '0;
          fpc_vpn_q  <= '0;
          fpc_cls_q  <= '0;
          fpc_asid_q <= '0;
          fpc_sum_q  <= '0;
          fid_rr_q   <= '0;
          fsub_rr_q  <= '0;
          fl_v_q     <= 1'b0;
          fl_tr_q    <= 1'b0;
          fl_cls_q   <= 1'b0;
          fl_va_q    <= '0;
          fl_asid_q  <= '0;
          fl_sum_q   <= '0;
        end else if (flush) begin
          fpc_v_q <= '0;
          fl_v_q  <= 1'b0;
        end else if (wen && (s1_tgt_q == T_FPC)) begin
          fpc_v_q[fk_idx_q]    <= 1'b1;
          fpc_vpn_q[fk_idx_q]  <= fk_vpn_q;
          fpc_cls_q[fk_idx_q]  <= fk_cls_q;
          fpc_asid_q[fk_idx_q] <= fk_asid_q;
          fpc_sum_q[fk_idx_q]  <= fsum;
          if (fk_idx_q < FpcIdxW'(NFId)) fid_rr_q <= (NFId > 1) ? FIdPtrW'(fid_rr_q + 1'b1) : '0;
          else fsub_rr_q <= (NFSub > 1) ? FSubPtrW'(fsub_rr_q + 1'b1) : '0;
        end else if (wen && (s1_tgt_q == T_FL)) begin
          fl_v_q    <= 1'b1;
          fl_tr_q   <= fk_tr_q;
          fl_cls_q  <= fk_cls_q;
          fl_va_q   <= fk_line_q;
          fl_asid_q <= fk_asid_q;
          fl_sum_q  <= fsum;
        end
      end

      // exact fetch check: request register, full PMP check (X) and execute-region check from registers, entry write
      logic fxr_v_q, fxr_tr_q, fxr_cls_q;
      logic [CVA6Cfg.PLEN-1:0] fxr_paddr_q;
      logic [CVA6Cfg.VLEN-4:0] fxr_va_q;
      logic [AW-1:0] fxr_asid_q;
      logic fx_allow, fx_region;
      always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_fxr
        if (~rst_ni) begin
          fxr_v_q     <= 1'b0;
          fxr_tr_q    <= 1'b0;
          fxr_cls_q   <= 1'b0;
          fxr_paddr_q <= '0;
          fxr_va_q    <= '0;
          fxr_asid_q  <= '0;
        end else begin
          fxr_v_q <= fneed_x_q && !fxr_v_q && !flush;
          if (fneed_x_q && !fxr_v_q) begin
            fxr_tr_q    <= ftr_q;
            fxr_cls_q   <= fcls_q;
            fxr_paddr_q <= fpa_q;
            fxr_va_q    <= fva_q[CVA6Cfg.VLEN-1:3];
            fxr_asid_q  <= ftr_q ? fasid_q : '0;
          end
        end
      end

      pmp #(
          .VlsitPipe(VlsitPipe),
          .CVA6Cfg  (CVA6Cfg)
      ) i_pmp_fexact (
          .addr_i       (fxr_paddr_q),
          .priv_lvl_i   (fxr_cls_q ? riscv::PRIV_LVL_M : riscv::PRIV_LVL_S),
          .access_type_i(riscv::ACCESS_EXEC),
          .conf_addr_i  (pmpaddr_i),
          .conf_i       (pmpcfg_i),
          .napot_mask_i (pmp_napot_mask_i),
          .napot_base_i (pmp_napot_base_i),
          .allow_o      (fx_allow)
      );
      assign fx_region = config_pkg::is_inside_execute_regions(CVA6Cfg, {{64 - CVA6Cfg.PLEN{1'b0}}, fxr_paddr_q});

      always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_fx
        if (~rst_ni) begin
          fx_v_q    <= 1'b0;
          fx_tr_q   <= 1'b0;
          fx_cls_q  <= 1'b0;
          fx_x_q    <= 1'b0;
          fx_va_q   <= '0;
          fx_asid_q <= '0;
        end else if (flush) begin
          fx_v_q <= 1'b0;
        end else if (fxr_v_q) begin
          fx_v_q    <= 1'b1;
          fx_tr_q   <= fxr_tr_q;
          fx_cls_q  <= fxr_cls_q;
          fx_x_q    <= fx_allow && fx_region;
          fx_va_q   <= fxr_va_q;
          fx_asid_q <= fxr_asid_q;
        end
      end

      //pragma translate_off
      // G11F-COV: fills of each fetch source
      int unsigned fcov_miss = 0, fcov_itlb_uni = 0, fcov_itlb_part = 0, fcov_pc_id = 0, fcov_pc_sub = 0;
      int unsigned fcov_pc_part = 0, fcov_line = 0, fcov_line_part = 0, fcov_exact = 0, fcov_itlb_drop = 0;
      always_ff @(posedge clk_i) begin : p_g11f_cov
        if (rst_ni) begin
          if (icache_areq_i.fetch_req && !g11f_fready) fcov_miss <= fcov_miss + 1;
          if (wen && (s1_tgt_q == T_ITLB) && fsum[1]) fcov_itlb_uni <= fcov_itlb_uni + 1;
          if (wen && (s1_tgt_q == T_ITLB) && !fsum[1]) fcov_itlb_part <= fcov_itlb_part + 1;
          if (wen && (s1_tgt_q == T_FPC) && (fk_idx_q < FpcIdxW'(NFId))) fcov_pc_id <= fcov_pc_id + 1;
          if (wen && (s1_tgt_q == T_FPC) && (fk_idx_q >= FpcIdxW'(NFId))) fcov_pc_sub <= fcov_pc_sub + 1;
          if (wen && (s1_tgt_q == T_FPC) && !fsum[1]) fcov_pc_part <= fcov_pc_part + 1;
          if (wen && (s1_tgt_q == T_FL)) fcov_line <= fcov_line + 1;
          if (wen && (s1_tgt_q == T_FL) && !fsum[1]) fcov_line_part <= fcov_line_part + 1;
          if (fxr_v_q && !flush) fcov_exact <= fcov_exact + 1;
          if (update_itlb.valid && !itlb_take) fcov_itlb_drop <= fcov_itlb_drop + 1;
        end
      end
      final
        $display("G11F-COV miss %0d itlb_uniform %0d itlb_split %0d page_id %0d page_sub %0d page_split %0d line %0d line_split %0d exact %0d itlb_drop %0d",
                 fcov_miss, fcov_itlb_uni, fcov_itlb_part, fcov_pc_id, fcov_pc_sub, fcov_pc_part, fcov_line,
                 fcov_line_part, fcov_exact, fcov_itlb_drop);
      //pragma translate_on
    end else begin : gen_g11f_off
      assign g11f_fready        = 1'b1;
      assign fetch_pmp_x_o      = 1'b1;
      assign fetch_pmp_cached_o = 1'b0;
      assign f_req              = 1'b0;
      assign f_line             = 1'b0;
      assign f_ppn              = '0;
      assign f_lin              = '0;
      assign f_cls              = 1'b0;
    end

    //pragma translate_off
    // G11D-COV: how often each source filled a decision (evidence that every path of the option was exercised)
    int unsigned cov_miss = 0, cov_dtlb_uni = 0, cov_dtlb_part = 0, cov_pc_id = 0, cov_pc_sub = 0, cov_pc_part = 0;
    int unsigned cov_exact = 0, cov_flush = 0, cov_dtlb_drop = 0;
    always_ff @(posedge clk_i) begin : p_g11d_cov
      if (rst_ni) begin
        if (lsu_req_i && !g11d_ready) cov_miss <= cov_miss + 1;
        if (wen && (s1_tgt_q == T_DTLB) && sum[2]) cov_dtlb_uni <= cov_dtlb_uni + 1;
        if (wen && (s1_tgt_q == T_DTLB) && !sum[2]) cov_dtlb_part <= cov_dtlb_part + 1;
        if (wen && (s1_tgt_q == T_PC) && (pk_idx_q < PcIdxW'(NId))) cov_pc_id <= cov_pc_id + 1;
        if (wen && (s1_tgt_q == T_PC) && (pk_idx_q >= PcIdxW'(NId))) cov_pc_sub <= cov_pc_sub + 1;
        if (wen && (s1_tgt_q == T_PC) && !sum[2]) cov_pc_part <= cov_pc_part + 1;
        if (x_v_q && !flush) cov_exact <= cov_exact + 1;
        if (pmp_written_i) cov_flush <= cov_flush + 1;
        if (update_dtlb.valid && !dtlb_take) cov_dtlb_drop <= cov_dtlb_drop + 1;
      end
    end
    // G25-USE: with G25 the NAPOT cache is stale in a clock with pmp_written_i; no decision or fill may be taken then.
    int unsigned g25_use_errors = 0;
    always_ff @(posedge clk_i) begin : p_g25_use
      if ((VlsitG25 != 0) && rst_ni && pmp_written_i &&
          ((g11d_ready && !misaligned_ex_i.valid) || ((VlsitG11f != 0) && g11f_fready) || dtlb_take || itlb_take ||
           pc_start || f_take || wen)) begin
        g25_use_errors <= g25_use_errors + 1;
        if (g25_use_errors < 5) $display("G25-USE MISMATCH t=%0t decision or fill in a stale clock", $time);
      end
    end
    final if (VlsitG25 != 0) $display("G25-USE mismatches %0d", g25_use_errors);
    final
      $display("G11D-COV miss %0d dtlb_uniform %0d dtlb_split %0d page_id %0d page_sub %0d page_split %0d exact %0d pmp_flush %0d dtlb_drop %0d",
               cov_miss, cov_dtlb_uni, cov_dtlb_part, cov_pc_id, cov_pc_sub, cov_pc_part, cov_exact, cov_flush, cov_dtlb_drop);
    //pragma translate_on
  end else begin : gen_g11d_off
    if (VlsitG11f != 0) begin : gen_bad_g11f_without_g11d
      $error("VlsitG11f requires VlsitG11d = 1 (shared summary unit and flush)");
    end
    assign update_dtlb_in     = update_dtlb;
    assign update_itlb_in     = update_itlb;
    assign dtlb_upd_pmp       = '0;
    assign itlb_upd_pmp       = '0;
    assign g11d_dtlb_busy     = 1'b0;
    assign g11f_itlb_busy     = 1'b0;
    assign g11d_ready         = 1'b1;
    assign g11d_ready_q       = 1'b1;
    assign lsu_pmp_allow_o    = 1'b1;
    assign g11f_fready        = 1'b1;
    assign fetch_pmp_x_o      = 1'b1;
    assign fetch_pmp_cached_o = 1'b0;
  end

  //pragma translate_off
  // G18-EQ (MMU part): on every load/store translation request the two addends sum to the address
  int unsigned g18_eq_errors = 0;
  always @(posedge clk_i) begin : p_g18_eq_sum
    if ((VlsitG18 != 0) && rst_ni && lsu_req_i && ((lsu_va_a_i + lsu_va_b_i) !== lsu_vaddr_i)) begin
      g18_eq_errors <= g18_eq_errors + 1;
      if (g18_eq_errors < 5) $display("G18-EQ MISMATCH t=%0t a=%h b=%h vaddr=%h", $time, lsu_va_a_i, lsu_va_b_i, lsu_vaddr_i);
    end
  end
  final if (VlsitG18 != 0) $display("G18-EQ mismatches %0d (address sum)", g18_eq_errors);
  //pragma translate_on

  // ----------
  // Registers
  // ----------
  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (~rst_ni) begin
      lsu_vaddr_q     <= '0;
      lsu_gpaddr_q    <= '0;
      lsu_req_q       <= '0;
      dtlb_pte_q      <= '0;
      dtlb_gpte_q     <= '0;
      dtlb_hit_q      <= '0;
      lsu_is_store_q  <= '0;
      dtlb_is_page_q  <= '0;
      lsu_tinst_q     <= '0;
      hs_ld_st_inst_q <= '0;
      hlvx_inst_q     <= '0;
      misaligned_ex_q <= '0;
    end else begin
      lsu_vaddr_q     <= lsu_vaddr_n;
      lsu_req_q       <= lsu_req_n;
      dtlb_pte_q      <= dtlb_pte_n;
      dtlb_hit_q      <= dtlb_hit_n;
      lsu_is_store_q  <= lsu_is_store_n;
      dtlb_is_page_q  <= dtlb_is_page_n;
      misaligned_ex_q <= misaligned_ex_n;

      if (CVA6Cfg.RVH) begin
        lsu_tinst_q     <= lsu_tinst_n;
        hs_ld_st_inst_q <= hs_ld_st_inst_n;
        hlvx_inst_q     <= hlvx_inst_n;
        dtlb_gpte_q     <= dtlb_gpte_n;
        lsu_gpaddr_q    <= lsu_gpaddr_n;
      end
    end
  end
endmodule
