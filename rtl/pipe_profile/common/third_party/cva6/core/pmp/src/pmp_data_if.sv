//-----------------------------------------------------------------------------
// Copyright 2024 Robert Bosch GmbH
//
// SPDX-License-Identifier: SHL-0.51
//
// Original Author: Coralie Allioux - Robert Bosch France SAS
//-----------------------------------------------------------------------------

// 2026-11-28 - Modified by Quan Nguyen and Codex - VLSI Technology page:
// Pipeline-profile copy: pass VlsitPipe and the precomputed NAPOT mask/base to both PMP checks.
// 2026-11-30 - Modified by Quan Nguyen and Claude - VLSI Technology page:
// Timing option VlsitG11d: the data access fault uses the MMU's registered allow bit (lsu_pmp_allow_i); the full
// check of the data access is kept only for the simulation-only G11D-EQ comparison.
// Timing option VlsitG11f: the fetch access fault uses the MMU's cached X decision (fetch_pmp_x_i); the full PMP and
// execute-region checks of the fetch are kept only for the simulation-only G11F-EQ comparison.
// 2026-12-02 - Modified by Quan Nguyen and Claude - VLSI Technology page:
// BUG-003 F1 (report C.25): the data access fault applies only to an access without an MMU exception (a page fault
// or a walker access fault keeps its cause; a translation fault has no physical access to check).
module pmp_data_if
  import ariane_pkg::*;
#(
    parameter int unsigned           VlsitPipe     = 0,
    // G11d: 1 = data access fault from lsu_pmp_allow_i
    parameter int unsigned           VlsitG11d     = 0,
    // G11f: 1 = fetch access fault from fetch_pmp_x_i
    parameter int unsigned           VlsitG11f     = 0,
    parameter config_pkg::cva6_cfg_t CVA6Cfg       = config_pkg::cva6_cfg_empty,
    parameter type                   icache_areq_t = logic,
    parameter type                   exception_t   = logic
) (
    input logic clk_i,
    input logic rst_ni,
    // IF interface
    input icache_areq_t icache_areq_i,
    output icache_areq_t icache_areq_o,
    input [CVA6Cfg.VLEN-1:0] icache_fetch_vaddr_i,  // virtual address for tval only
    input logic fetch_pmp_x_i,  // G11f: cached X decision (PMP and execute region) of this fetch
    input logic fetch_pmp_cached_i,  // G11f: the decision comes from the caches (else a page-table-walk error clock)
    // LSU interface
    // this is a more minimalistic interface because the actual addressing logic is handled
    // in the LSU as we distinguish load and stores, what we do here is simple address translation
    input logic lsu_valid_i,  // request lsu access
    input logic [CVA6Cfg.PLEN-1:0] lsu_paddr_i,  // physical address in
    input logic [CVA6Cfg.VLEN-1:0] lsu_vaddr_i,  // virtual address in, for tval only
    input exception_t lsu_exception_i,  // lsu exception coming from MMU, or misaligned exception
    input logic lsu_is_store_i,  // the translation is requested by a store
    input logic lsu_hlvx_inst_i,
    input logic lsu_pmp_allow_i,  // G11d: registered PMP decision of this access (from the MMU)
    input logic lsu_pmp_eq_skip_i,  // G11d: PMP values changed this clock (G11D-EQ compares the clock-1 decision)
    output logic lsu_valid_o,  // translation is valid
    output logic [CVA6Cfg.PLEN-1:0] lsu_paddr_o,  // translated address
    output exception_t lsu_exception_o,  // address translation threw an exception
    // General control signals
    input riscv::priv_lvl_t priv_lvl_i,
    input logic v_i,
    input riscv::priv_lvl_t ld_st_priv_lvl_i,
    input logic ld_st_v_i,
    // PMP
    input riscv::pmpcfg_t [avoid_neg(CVA6Cfg.NrPMPEntries-1):0] pmpcfg_i,
    input logic [avoid_neg(CVA6Cfg.NrPMPEntries-1):0][CVA6Cfg.PLEN-3:0] pmpaddr_i,
    input logic [avoid_neg(CVA6Cfg.NrPMPEntries-1):0][CVA6Cfg.PLEN-1:0] pmp_napot_mask_i,
    input logic [avoid_neg(CVA6Cfg.NrPMPEntries-1):0][CVA6Cfg.PLEN-1:0] pmp_napot_base_i
);
  // virtual address causing the exception
  logic [CVA6Cfg.XLEN-1:0] fetch_vaddr_xlen, lsu_vaddr_xlen;

  logic pmp_if_allow;
  logic match_any_execute_region;
  logic data_allow_o;
  logic data_allow;  // decision used for the data access fault

  // Wires to PMP checks
  riscv::pmp_access_t pmp_access_type;

  logic no_locked_data, no_locked_if;
  logic fetch_fault;  // fetch access fault from the PMP or the execute regions

  assign fetch_fault = (VlsitG11f != 0) ? (fetch_pmp_cached_i && !fetch_pmp_x_i) :
                                         (!match_any_execute_region || !pmp_if_allow);

  // For exception tval reporting, use the virtual address and resize it
  if (CVA6Cfg.VLEN >= CVA6Cfg.XLEN) begin
    assign lsu_vaddr_xlen   = lsu_vaddr_i[CVA6Cfg.XLEN-1:0];
    assign fetch_vaddr_xlen = icache_fetch_vaddr_i[CVA6Cfg.XLEN-1:0];
  end else begin
    assign lsu_vaddr_xlen   = CVA6Cfg.XLEN'(lsu_vaddr_i);
    assign fetch_vaddr_xlen = CVA6Cfg.XLEN'(icache_fetch_vaddr_i);
  end

  //-----------------------
  // Instruction Interface
  //-----------------------

  // check for execute flag on memory
  assign match_any_execute_region = config_pkg::is_inside_execute_regions(
      CVA6Cfg, {{64 - CVA6Cfg.PLEN{1'b0}}, icache_areq_i.fetch_paddr}
  );

  // As the PMP check is combinatorial, pass the icache_areq directly if no
  // exception
  always_comb begin : instr_interface
    icache_areq_o.fetch_valid     = icache_areq_i.fetch_valid;
    icache_areq_o.fetch_paddr     = icache_areq_i.fetch_paddr;
    icache_areq_o.fetch_exception = icache_areq_i.fetch_exception;

    // if it didn't match any execute region throw an `Instruction Access Fault` (PMA)
    // or if PMP reject the access
    // Per RISCV privilege spec, a page fault has higher priority than access
    // fault, therefore do not change the exception type in case of double
    // exception
    if (icache_areq_i.fetch_valid) begin
      if (icache_areq_o.fetch_exception.cause != riscv::INSTR_PAGE_FAULT) begin
        if (fetch_fault) begin
          icache_areq_o.fetch_exception.cause = riscv::INSTR_ACCESS_FAULT;
          icache_areq_o.fetch_exception.valid = 1'b1;
          // For exception, the virtual address is required for tval, if no MMU is
          // instantiated then it will be equal to physical address
          if (CVA6Cfg.TvalEn) begin
            icache_areq_o.fetch_exception.tval = fetch_vaddr_xlen;
          end
          if (CVA6Cfg.RVH) begin
            icache_areq_o.fetch_exception.tval2 = '0;
            icache_areq_o.fetch_exception.tinst = '0;
            icache_areq_o.fetch_exception.gva   = v_i;
          end
        end
      end
    end
  end

  // Instruction fetch
  pmp #(
      .VlsitPipe(VlsitPipe),
      .CVA6Cfg(CVA6Cfg)
  ) i_pmp_if (
      .addr_i       (icache_areq_i.fetch_paddr),
      .priv_lvl_i   (priv_lvl_i),
      // we will always execute on the instruction fetch port
      .access_type_i(riscv::ACCESS_EXEC),
      // Configuration
      .conf_addr_i  (pmpaddr_i),
      .conf_i       (pmpcfg_i),
      .napot_mask_i (pmp_napot_mask_i),
      .napot_base_i (pmp_napot_base_i),
      .allow_o      (pmp_if_allow)
  );

  //-----------------------
  // Data Interface
  //-----------------------
  always_comb begin : data_interface
    // save request and DTLB response
    lsu_valid_o     = lsu_valid_i;
    lsu_paddr_o     = lsu_paddr_i;
    lsu_exception_o = lsu_exception_i;
    if (lsu_is_store_i) begin
      pmp_access_type = riscv::ACCESS_WRITE;
    end else if (lsu_hlvx_inst_i) begin
      pmp_access_type = riscv::pmp_access_t'(riscv::ACCESS_READ | riscv::ACCESS_EXEC);
    end else begin
      pmp_access_type = riscv::ACCESS_READ;
    end

    // If translation is not enabled, check the paddr immediately against PMPs
    // A misaligned exception has higher priority than an access fault, so don't
    // overwrite it (RISC-V privilege spec, simultaneous trap cause priority).
    if (lsu_valid_i && !data_allow && !lsu_exception_i.valid) begin
      lsu_exception_o.valid = 1'b1;

      if (CVA6Cfg.TvalEn) begin
        lsu_exception_o.tval = lsu_vaddr_xlen;
      end

      if (lsu_is_store_i) begin
        lsu_exception_o.cause = riscv::ST_ACCESS_FAULT;
      end else begin
        lsu_exception_o.cause = riscv::LD_ACCESS_FAULT;
      end
      if (CVA6Cfg.RVH) begin
        lsu_exception_o.tval2 = '0;
        lsu_exception_o.tinst = '0;
        lsu_exception_o.gva   = ld_st_v_i;
      end
    end
  end

  // Load/store PMP check
  pmp #(
      .VlsitPipe(VlsitPipe),
      .CVA6Cfg(CVA6Cfg)
  ) i_pmp_data (
      .addr_i       (lsu_paddr_i),
      .priv_lvl_i   (ld_st_priv_lvl_i),
      .access_type_i(pmp_access_type),
      // Configuration
      .conf_addr_i  (pmpaddr_i),
      .conf_i       (pmpcfg_i),
      .napot_mask_i (pmp_napot_mask_i),
      .napot_base_i (pmp_napot_base_i),
      .allow_o      (data_allow_o)
  );

  assign data_allow = (VlsitG11d != 0) ? lsu_pmp_allow_i : data_allow_o;

  //pragma translate_off
  // G11D-EQ: for every data access that reaches this interface without a misaligned exception, the cached decision
  // equals the full PMP check of the same access.
  int unsigned g11d_eq_errors = 0, g11d_eq_checks = 0, g11d_eq_skips = 0;
  always_ff @(posedge clk_i) begin : p_g11d_eq
    if ((VlsitG11d != 0) && rst_ni && lsu_valid_i && lsu_pmp_eq_skip_i) begin
      g11d_eq_skips <= g11d_eq_skips + 1;
    end else if ((VlsitG11d != 0) && rst_ni && lsu_valid_i && !lsu_exception_i.valid) begin
      g11d_eq_checks <= g11d_eq_checks + 1;
      if (lsu_pmp_allow_i !== data_allow_o) begin
        g11d_eq_errors <= g11d_eq_errors + 1;
        if (g11d_eq_errors < 5)
          $display("G11D-EQ MISMATCH t=%0t paddr=%h store=%0d priv=%0d cached=%0d full=%0d", $time, lsu_paddr_i,
                   lsu_is_store_i, ld_st_priv_lvl_i, lsu_pmp_allow_i, data_allow_o);
      end
    end
  end
  final if (VlsitG11d != 0) $display("G11D-EQ mismatches %0d (checks %0d, skipped %0d)", g11d_eq_errors, g11d_eq_checks, g11d_eq_skips);
  // G11F-EQ: for every fetch whose decision comes from the caches, it equals the full PMP and execute-region checks.
  int unsigned g11f_eq_errors = 0, g11f_eq_checks = 0;
  always_ff @(posedge clk_i) begin : p_g11f_eq
    if ((VlsitG11f != 0) && rst_ni && icache_areq_i.fetch_valid && fetch_pmp_cached_i) begin
      g11f_eq_checks <= g11f_eq_checks + 1;
      if (fetch_pmp_x_i !== (match_any_execute_region && pmp_if_allow)) begin
        g11f_eq_errors <= g11f_eq_errors + 1;
        if (g11f_eq_errors < 5)
          $display("G11F-EQ MISMATCH t=%0t paddr=%h priv=%0d cached=%0d pmp=%0d region=%0d", $time,
                   icache_areq_i.fetch_paddr, priv_lvl_i, fetch_pmp_x_i, pmp_if_allow, match_any_execute_region);
      end
    end
  end
  final if (VlsitG11f != 0) $display("G11F-EQ mismatches %0d (checks %0d)", g11f_eq_errors, g11f_eq_checks);
  //pragma translate_on

  // ----------------
  // Assert for PMPs
  // ----------------

  // synthesis translate_off
  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (~rst_ni) begin
      no_locked_data <= 1'b0;
    end else begin
      if (ld_st_priv_lvl_i == riscv::PRIV_LVL_M) begin
        no_locked_data <= 1'b1;
        for (int i = 0; i < CVA6Cfg.NrPMPEntries; i++) begin
          if (pmpcfg_i[i].locked && pmpcfg_i[i].addr_mode != riscv::OFF) begin
            no_locked_data <= no_locked_data & 1'b0;
          end else no_locked_data <= no_locked_data & 1'b1;
        end
        if (no_locked_data == 1'b1) assert (data_allow_o == 1'b1);
      end
    end
  end

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (~rst_ni) begin
      no_locked_if <= 1'b0;
    end else begin
      if (priv_lvl_i == riscv::PRIV_LVL_M) begin
        no_locked_if <= 1'b1;
        for (int i = 0; i < CVA6Cfg.NrPMPEntries; i++) begin
          if (pmpcfg_i[i].locked && pmpcfg_i[i].addr_mode != riscv::OFF) begin
            no_locked_if <= no_locked_if & 1'b0;
          end else no_locked_if <= no_locked_if & 1'b1;
        end
        if (no_locked_if == 1'b1) assert (pmp_if_allow == 1'b1);
      end
    end
  end
  // synthesis translate_on
endmodule
