// Copyright 2018 ETH Zurich and University of Bologna.
// Copyright and related rights are licensed under the Solderpad Hardware
// License, Version 0.51 (the "License"); you may not use this file except in
// compliance with the License.  You may obtain a copy of the License at
// http://solderpad.org/licenses/SHL-0.51. Unless required by applicable law
// or agreed to in writing, software, hardware and materials distributed under
// this License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
// CONDITIONS OF ANY KIND, either express or implied. See the License for the
// specific language governing permissions and limitations under the License.
//
// Author: Florian Zaruba, ETH Zurich
// Date: 15.04.2017
// Description: Commits to the architectural state resulting from the scoreboard.

// VLSIT Modification History:
// 2026-11-15 - Quan Nguyen and Codex - VLSI Technology page:
//   Add external CMO retirement completion, precise cause-7 failure, and
//   deferred interrupt/debug exception entry while a command is outstanding.
//   ExternalCmo remains disabled until the cluster service path is connected.


// 2026-11-15 - Quan Nguyen and Codex - VLSI Technology page:
// Decouple CSR opcode and FP-flag payload from CSR access-fault retirement feedback.
// 2026-11-15 - Quan Nguyen and Codex - VLSI Technology page:
// Bound FP flag merging to its five-bit field before XLEN extension.
// 2026-11-15 - Quan Nguyen and Codex - VLSI Technology page:
// DEC-030/031: retain FENCE.I through coherent clean completion and precise fault.
// Change: Add whole-FENCE command/completion retention, precise cause 24 and physical fault address.
// 2026-11-15 - Quan Nguyen and Codex - VLSI Technology page:
// DEC-038/A-02: preserve cached atomic errors and precise retirement fault state.
module commit_stage
  import ariane_pkg::*;
#(
    parameter config_pkg::cva6_cfg_t CVA6Cfg = config_pkg::cva6_cfg_empty,
    parameter bit ExternalCmo = 1'b0,
    parameter type exception_t = logic,
    parameter type scoreboard_entry_t = logic
) (
    // Subsystem Clock - SUBSYSTEM
    input logic clk_i,
    // Asynchronous reset active low - SUBSYSTEM
    input logic rst_ni,
    // Request to halt the core - CONTROLLER
    input logic halt_i,
    // request to flush dcache, also flush the pipeline - CACHE
    input logic flush_dcache_i,
    // TO_BE_COMPLETED - EX_STAGE
    output exception_t exception_o,
    // Mark the F state as dirty - CSR_REGFILE
    output logic dirty_fp_state_o,
    // TO_BE_COMPLETED - CSR_REGFILE
    input logic single_step_i,
    // The instruction we want to commit - ISSUE_STAGE
    input scoreboard_entry_t [CVA6Cfg.NrCommitPorts-1:0] commit_instr_i,
    // The instruction is cancelled - ISSUE_STAGE
    input logic [CVA6Cfg.NrCommitPorts-1:0] commit_drop_i,
    // Acknowledge that we are indeed committing - ISSUE_STAGE
    output logic [CVA6Cfg.NrCommitPorts-1:0] commit_ack_o,
    // Acknowledge that we are indeed committing - CSR_REGFILE
    output logic [CVA6Cfg.NrCommitPorts-1:0] commit_macro_ack_o,
    // Register file write address - ISSUE_STAGE
    output logic [CVA6Cfg.NrCommitPorts-1:0][4:0] waddr_o,
    // Register file write data - ISSUE_STAGE
    output logic [CVA6Cfg.NrCommitPorts-1:0][CVA6Cfg.XLEN-1:0] wdata_o,
    // Register file write enable - ISSUE_STAGE
    output logic [CVA6Cfg.NrCommitPorts-1:0] we_gpr_o,
    // Floating point register enable - ISSUE_STAGE
    output logic [CVA6Cfg.NrCommitPorts-1:0] we_fpr_o,
    // Result of AMO operation - CACHE
    input amo_resp_t amo_resp_i,
    input logic amo_error_i,
    input logic amo_active_i,
    // TO_BE_COMPLETED - FRONTEND_CSR_REGFILE
    output logic [CVA6Cfg.VLEN-1:0] pc_o,
    // Decoded CSR operation - CSR_REGFILE
    output fu_op csr_op_o,
    // Data to write to CSR - CSR_REGFILE
    output logic [CVA6Cfg.XLEN-1:0] csr_wdata_o,
    // Data to read from CSR - CSR_REGFILE
    input logic [CVA6Cfg.XLEN-1:0] csr_rdata_i,
    // Write the fflags CSR - CSR_REGFILE
    output logic csr_write_fflags_o,
    // Exception or interrupt occurred in CSR stage (the same as commit) - CSR_REGFILE
    input exception_t csr_exception_i,
    // External CMO command/completion. Metadata comes from the oldest LSU entry.
    input logic cmo_entry_valid_i,
    input logic [7:0] cmo_entry_op_i,
    input logic [CVA6Cfg.PLEN-1:0] cmo_entry_paddr_i,
    input logic [CVA6Cfg.VLEN-1:0] cmo_entry_vaddr_i,
    output logic cmo_valid_o,
    input logic cmo_ready_i,
    output logic [1:0] cmo_op_o,
    output logic [CVA6Cfg.PLEN-5:0] cmo_pa_line_o,
    output logic [CVA6Cfg.VLEN-1:0] cmo_vaddr_o,
    output logic [CVA6Cfg.VLEN-1:0] cmo_pc_o,
    input logic cmo_done_i,
    input logic cmo_error_i,
    input logic [CVA6Cfg.PLEN-1:0] cmo_fault_paddr_i,
    output logic fence_sync_o,
    output logic fence_icache_req_o,
    input logic fence_icache_done_i,
    output logic cmo_active_o,
    // Commit the pending store - EX_STAGE
    output logic commit_lsu_o,
    // Commit buffer of LSU is ready - EX_STAGE
    input logic commit_lsu_ready_i,
    // Transaction id of first commit port - ID_STAGE
    output logic [CVA6Cfg.TRANS_ID_BITS-1:0] commit_tran_id_o,
    // Valid AMO in commit stage - EX_STAGE
    output logic amo_valid_commit_o,
    // No store is pending - EX_STAGE
    input logic no_st_pending_i,
    // Commit the pending CSR instruction - EX_STAGE
    output logic commit_csr_o,
    // Flush I$ and pipeline - CONTROLLER
    output logic fence_i_o,
    // Flush D$ and pipeline - CONTROLLER
    output logic fence_o,
    // Request a pipeline flush - CONTROLLER
    output logic flush_commit_o,
    // Flush TLBs and pipeline - CONTROLLER
    output logic sfence_vma_o,
    // TO_BE_COMPLETED - CONTROLLER
    output logic hfence_vvma_o,
    // TO_BE_COMPLETED - CONTROLLER
    output logic hfence_gvma_o,
    // Shared TLB is still processing a multi-cycle flush
    input logic shared_tlb_flush_busy_i,
    // Trigger module
    input logic sdtrig_commit_icount_valid_i,
    input logic [$clog2(CVA6Cfg.NrCommitPorts)-1:0] sdtrig_commit_icount_nr_instr_i,
    input logic [CVA6Cfg.XLEN-1:0] sdtrig_commit_action_i,
    input logic sdtrig_commit_std_exception_valid_i
);

  // ila_0 i_ila_commit (
  //     .clk(clk_i), // input wire clk
  //     .probe0(commit_instr_i[0].pc), // input wire [63:0]  probe0
  //     .probe1(commit_instr_i[1].pc), // input wire [63:0]  probe1
  //     .probe2(commit_instr_i[0].valid), // input wire [0:0]  probe2
  //     .probe3(commit_instr_i[1].valid), // input wire [0:0]  probe3
  //     .probe4(commit_ack_o[0]), // input wire [0:0]  probe4
  //     .probe5(commit_ack_o[0]), // input wire [0:0]  probe5
  //     .probe6(1'b0), // input wire [0:0]  probe6
  //     .probe7(1'b0), // input wire [0:0]  probe7
  //     .probe8(1'b0), // input wire [0:0]  probe8
  //     .probe9(1'b0) // input wire [0:0]  probe9
  // );

  for (genvar i = 0; i < CVA6Cfg.NrCommitPorts; i++) begin : gen_waddr
    assign waddr_o[i] = commit_instr_i[i].rd;
  end

  assign pc_o = commit_instr_i[0].pc;
  // Dirty the FP state if we are committing anything related to the FPU
  always_comb begin : dirty_fp_state
    dirty_fp_state_o = 1'b0;
    for (int i = 0; i < CVA6Cfg.NrCommitPorts; i++) begin
      dirty_fp_state_o |= commit_ack_o[i] & ((commit_instr_i[i].fu inside {FPU, FPU_VEC} & CVA6Cfg.FpPresent & ariane_pkg::fd_changes_rd_state(
          commit_instr_i[i].op
      )) || (CVA6Cfg.FpPresent && ariane_pkg::is_rd_fpr(
          commit_instr_i[i].op
          // Check if we issued a vector floating-point instruction to the accelerator
      ))) | (commit_instr_i[i].fu == ACCEL && commit_instr_i[i].vfp);
    end
  end

  assign commit_tran_id_o = commit_instr_i[0].trans_id;

  exception_t ex_next_instr_d, ex_next_instr_q;

  logic cmo_busy_q, cmo_complete_q, cmo_error_q, cmo_offer_q;
  logic cmo_eligible;
  logic fence_icache_issued_q, fence_icache_complete_q;
  assign fence_icache_req_o = fence_sync_o && cmo_complete_q && !cmo_error_q && !fence_icache_issued_q;
  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin fence_icache_issued_q <= 0; fence_icache_complete_q <= 0; end
    else begin
      if (cmo_eligible) begin fence_icache_issued_q <= 0; fence_icache_complete_q <= 0; end
      if (fence_icache_req_o) fence_icache_issued_q <= 1;
      if (fence_icache_issued_q && fence_icache_done_i) fence_icache_complete_q <= 1;
    end
  end
  logic cmo_head;
  logic [1:0] cmo_op_q;
  logic [CVA6Cfg.PLEN-5:0] cmo_line_q;
  logic [CVA6Cfg.VLEN-1:0] cmo_pc_q;
  logic [CVA6Cfg.VLEN-1:0] cmo_fault_vaddr_q;
  logic cmo_take;
  assign fence_sync_o = ExternalCmo && commit_instr_i[0].valid && commit_instr_i[0].op == FENCE_I;
  assign cmo_head = ExternalCmo && commit_instr_i[0].valid &&
      (fence_sync_o || (CVA6Cfg.RVZiCbom && (commit_instr_i[0].op inside {CBO_CLEAN,CBO_FLUSH,CBO_INVAL})));
  assign cmo_active_o = cmo_offer_q || cmo_busy_q || cmo_complete_q;
  assign cmo_eligible = cmo_head && !cmo_active_o && !halt_i
                       && !commit_drop_i[0] && !commit_instr_i[0].ex.valid
                       && !csr_exception_i.valid && no_st_pending_i
                       && (fence_sync_o || (cmo_entry_valid_i && (cmo_entry_op_i == commit_instr_i[0].op)));
  assign cmo_valid_o = cmo_offer_q;
  assign cmo_take = cmo_valid_o && cmo_ready_i;
  assign cmo_op_o = cmo_op_q;
  assign cmo_pa_line_o = cmo_line_q;
  assign cmo_vaddr_o = cmo_fault_vaddr_q;
  assign cmo_pc_o = cmo_pc_q;
  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      cmo_offer_q <= 1'b0;
      cmo_op_q <= '0;
      cmo_line_q <= '0;
      cmo_pc_q <= '0;
      cmo_busy_q <= 1'b0;
      cmo_complete_q <= 1'b0;
      cmo_error_q <= 1'b0;
      cmo_fault_vaddr_q <= '0;
    end else begin
      if (cmo_eligible) begin
        cmo_offer_q <= 1'b1;
        cmo_op_q <= fence_sync_o ? 2'd3 : (commit_instr_i[0].op == CBO_CLEAN) ? 2'd0
                    : (commit_instr_i[0].op == CBO_FLUSH) ? 2'd1 : 2'd2;
        cmo_line_q <= cmo_entry_paddr_i[CVA6Cfg.PLEN-1:4];
        cmo_pc_q <= commit_instr_i[0].pc;
        cmo_fault_vaddr_q <= cmo_entry_vaddr_i;
      end
      if (cmo_take) begin
        cmo_offer_q <= 1'b0;
        cmo_busy_q <= 1'b1;
      end
      if ((cmo_busy_q || cmo_take) && cmo_done_i) begin
        cmo_busy_q <= 1'b0;
        cmo_complete_q <= 1'b1;
        cmo_error_q <= cmo_error_i;
        if (cmo_op_q == 2'd3) cmo_fault_vaddr_q <= CVA6Cfg.VLEN'(cmo_fault_paddr_i);
      end
      if (cmo_complete_q && cmo_head && !halt_i && (cmo_error_q || !fence_sync_o || fence_icache_complete_q)) begin
        cmo_complete_q <= 1'b0;
        cmo_error_q <= 1'b0;
      end
    end
  end

  logic instr_0_is_amo;
  // BUG-010: an uncached store retires after its memory response. commit_lsu_o starts it, commit_lsu_ready_i
  // reports success; an error arrives as amo_error_i without amo_resp_i.ack and becomes a precise cause 7.
  localparam bit PreciseUcStore = CVA6Cfg.DCacheType inside {
      config_pkg::HPDCACHE_WT, config_pkg::HPDCACHE_WB, config_pkg::HPDCACHE_WT_WB};
  logic ucst_head, ucst_fault, ucst_busy_q, ucst_err_q;
  assign ucst_head = PreciseUcStore && commit_instr_i[0].valid && (commit_instr_i[0].fu == STORE)
      && !(CVA6Cfg.RVA && instr_0_is_amo) && !cmo_head
      && !(commit_instr_i[0].op inside {CBO_CLEAN, CBO_FLUSH, CBO_INVAL})
      && !config_pkg::is_inside_cacheable_regions(CVA6Cfg, 64'({
          cmo_entry_paddr_i[CVA6Cfg.PLEN-1:CVA6Cfg.DCACHE_INDEX_WIDTH], {CVA6Cfg.DCACHE_INDEX_WIDTH{1'b0}}}));
  assign ucst_fault = ucst_err_q && ucst_head && !halt_i;
  always_ff @(posedge clk_i or negedge rst_ni) begin : uc_store_ff
    if (!rst_ni) begin
      ucst_busy_q <= 1'b0;
      ucst_err_q  <= 1'b0;
    end else if (ucst_fault || (ucst_busy_q && commit_ack_o[0])) begin
      ucst_busy_q <= 1'b0;
      ucst_err_q  <= 1'b0;
    end else begin
      if (ucst_head && commit_lsu_o) ucst_busy_q <= 1'b1;
      if (ucst_busy_q && amo_error_i && !amo_resp_i.ack) ucst_err_q <= 1'b1;
    end
  end
  logic [CVA6Cfg.NrCommitPorts-1:0] commit_macro_ack;
  assign instr_0_is_amo = is_amo(commit_instr_i[0].op);
  // -------------------
  // Commit Instruction
  // -------------------
  logic tlb_flush_can_commit;
  assign tlb_flush_can_commit = no_st_pending_i && !shared_tlb_flush_busy_i;
  // write register file or commit instruction in LSU or CSR Buffer
  // CSR opcode and write payload must not depend on CSR access-fault feedback.
  // Compute the non-CSR head's eligibility separately for a second-port FP flag merge.
  logic payload_head_exception;
  logic payload_head_ack;
  logic payload_first_fp;
  assign payload_head_exception = commit_instr_i[0].ex.valid ||
      ((CVA6Cfg.SdtrigEtrigger || CVA6Cfg.SdtrigItrigger) && sdtrig_commit_std_exception_valid_i) ||
      (CVA6Cfg.SdtrigIcount && sdtrig_commit_icount_valid_i && sdtrig_commit_icount_nr_instr_i == 0);
  always_comb begin : csr_payload_head_eligibility
    payload_head_ack = 1'b0;
    if (commit_instr_i[0].valid && !halt_i && commit_instr_i[0].fu != CSR) begin
      if (payload_head_exception) payload_head_ack = commit_drop_i[0];
      else begin
        payload_head_ack = 1'b1;
        if (commit_instr_i[0].fu == STORE && !(CVA6Cfg.RVA && instr_0_is_amo))
          payload_head_ack = cmo_head
            ? (cmo_complete_q && !cmo_error_q && !commit_drop_i[0]) : commit_lsu_ready_i;
        if (!commit_drop_i[0]) begin
          if ((CVA6Cfg.RVS && commit_instr_i[0].op == SFENCE_VMA) ||
              (CVA6Cfg.RVH && (commit_instr_i[0].op inside {HFENCE_VVMA, HFENCE_GVMA})))
            payload_head_ack = tlb_flush_can_commit;
          if (commit_instr_i[0].op == FENCE_I ||
              (flush_dcache_i && CVA6Cfg.DCacheType == config_pkg::WB && commit_instr_i[0].fu != STORE))
            payload_head_ack = no_st_pending_i;
          if (commit_instr_i[0].op == FENCE) payload_head_ack = no_st_pending_i;
        end
        if (CVA6Cfg.RVA && instr_0_is_amo) payload_head_ack = amo_resp_i.ack && !amo_error_i;
      end
    end
  end
  always_comb begin : csr_payload
    csr_op_o = ADD;
    csr_wdata_o = '0;
    payload_first_fp = 1'b0;
    if (commit_instr_i[0].valid && !halt_i && !payload_head_exception) begin
      if (CVA6Cfg.FpPresent && (commit_instr_i[0].fu inside {FPU, FPU_VEC}) && !commit_drop_i[0]) begin
        csr_wdata_o = CVA6Cfg.XLEN'(commit_instr_i[0].ex.cause[4:0]);
        payload_first_fp = 1'b1;
      end
      if (commit_instr_i[0].fu == CSR) begin
        csr_op_o = commit_instr_i[0].op;
        csr_wdata_o = commit_instr_i[0].result;
      end
    end
    if (CVA6Cfg.NrCommitPorts > 1) begin
      if (payload_head_ack && commit_instr_i[1].valid && !halt_i &&
          !flush_dcache_i && !(CVA6Cfg.RVA && instr_0_is_amo) && !cmo_head && !single_step_i &&
          !(CVA6Cfg.Sdtrig && sdtrig_commit_icount_valid_i && int'(sdtrig_commit_icount_nr_instr_i) < CVA6Cfg.NrCommitPorts) &&
          (CVA6Cfg.SdtrigMcontrol6LoadData ? !commit_instr_i[0].ex.timing : !CVA6Cfg.SdtrigMcontrol6LoadData) &&
          !commit_instr_i[1].ex.valid && !commit_drop_i[1] && CVA6Cfg.FpPresent &&
          (commit_instr_i[1].fu inside {FPU, FPU_VEC})) begin
        csr_wdata_o = CVA6Cfg.XLEN'(5'(commit_instr_i[1].ex.cause[4:0] |
            (payload_first_fp ? commit_instr_i[0].ex.cause[4:0] : 5'b0)));
      end
    end
  end

  always_comb begin : commit
    // default assignments
    commit_ack_o[0] = 1'b0;
    commit_macro_ack[0] = 1'b0;

    amo_valid_commit_o = 1'b0;

    we_gpr_o[0] = 1'b0;
    we_fpr_o = '{default: 1'b0};
    commit_lsu_o = 1'b0;
    commit_csr_o = 1'b0;
    // amos will commit on port 0
    wdata_o[0] = (CVA6Cfg.RVA && amo_resp_i.ack) ? amo_resp_i.result[CVA6Cfg.XLEN-1:0] : commit_instr_i[0].result;
  // this corresponds to a CSR NOP

    fence_i_o = 1'b0;
    fence_o = 1'b0;
    sfence_vma_o = 1'b0;
    hfence_vvma_o = 1'b0;
    hfence_gvma_o = 1'b0;
    csr_write_fflags_o = 1'b0;
    flush_commit_o = 1'b0;

    // we do not commit the instruction yet if we requested a halt
    if (commit_instr_i[0].valid && !halt_i) begin
      // we will not commit the instruction if we took an exception
      if (commit_instr_i[0].ex.valid
      || ((CVA6Cfg.SdtrigEtrigger || CVA6Cfg.SdtrigItrigger) && sdtrig_commit_std_exception_valid_i || (CVA6Cfg.SdtrigIcount && sdtrig_commit_icount_valid_i && sdtrig_commit_icount_nr_instr_i == 0))) begin
        // However we can drop it (with its exception)
        if (commit_drop_i[0]) begin
          commit_ack_o[0] = 1'b1;
        end
      end else begin
        commit_ack_o[0] = 1'b1;

        if (CVA6Cfg.RVZCMP && commit_instr_i[0].is_macro_instr && commit_instr_i[0].is_last_macro_instr)
          commit_macro_ack[0] = 1'b1;
        else commit_macro_ack[0] = 1'b0;

        if (!commit_drop_i[0]) begin
          // we can definitely write the register file
          // if the instruction is not committing anything the destination
          if (CVA6Cfg.FpPresent && ariane_pkg::is_rd_fpr(commit_instr_i[0].op)) begin
            we_fpr_o[0] = 1'b1;
          end else begin
            we_gpr_o[0] = 1'b1;
          end
        end

        // check whether the instruction we retire was a store
        if (commit_instr_i[0].fu == STORE && !(CVA6Cfg.RVA && instr_0_is_amo)) begin
          // check if the LSU is ready to accept another commit entry (e.g.: a non-speculative store)
          if (cmo_head) begin
            commit_ack_o[0] = cmo_complete_q && !cmo_error_q && !commit_drop_i[0];
            commit_lsu_o = commit_ack_o[0];
            we_gpr_o[0] = 1'b0;
            we_fpr_o[0] = 1'b0;
          end else if (ucst_head && !commit_lsu_ready_i) begin
            commit_ack_o[0] = 1'b0;
            commit_lsu_o = no_st_pending_i && !ucst_err_q;
          end else if (commit_lsu_ready_i) begin
            commit_lsu_o = 1'b1;
            // stall in case the store buffer is not able to accept anymore instructions
          end else begin
            commit_ack_o[0] = 1'b0;
          end
        end
        // ---------
        // FPU Flags
        // ---------
        if (CVA6Cfg.FpPresent) begin
          if (commit_instr_i[0].fu inside {FPU, FPU_VEC}) begin
            if (!commit_drop_i[0]) begin
              // write the CSR with potential exception flags from retiring floating point instruction

              csr_write_fflags_o = 1'b1;
            end
          end
        end
        // ---------
        // CSR Logic
        // ---------
        // check whether the instruction we retire was a CSR instruction and it did not
        // throw an exception
        if (commit_instr_i[0].fu == CSR) begin
          // write the CSR file

          if (!commit_drop_i[0]) begin
            if (!csr_exception_i.valid) begin
              commit_csr_o = 1'b1;
              wdata_o[0]   = csr_rdata_i;
            end else begin
              commit_ack_o[0] = 1'b0;
              we_gpr_o[0] = 1'b0;
            end
          end
        end
        // ------------------
        // SFENCE.VMA Logic
        // ------------------
        // sfence.vma is idempotent so we can safely re-execute it after returning
        // from interrupt service routine
        // check if this instruction was a SFENCE_VMA
        if (CVA6Cfg.RVS && commit_instr_i[0].op == SFENCE_VMA) begin
          if (!commit_drop_i[0]) begin
            // no store pending so we can flush the TLBs and pipeline
            sfence_vma_o = tlb_flush_can_commit; //Only retire the fence when stores are drained and the shared TLB
            // wait for the store buffer to drain until flushing the pipeline
            commit_ack_o[0] = tlb_flush_can_commit;
          end
        end
        // ------------------
        // HFENCE.VVMA Logic
        // ------------------
        // hfence.vvma is idempotent so we can safely re-execute it after returning
        // from interrupt service routine
        // check if this instruction was a HFENCE_VVMA
        if (CVA6Cfg.RVH && commit_instr_i[0].op == HFENCE_VVMA) begin
          if (!commit_drop_i[0]) begin
            // no store pending so we can flush the TLBs and pipeline
            hfence_vvma_o   = tlb_flush_can_commit;
            // wait for the store buffer to drain until flushing the pipeline
            commit_ack_o[0] = tlb_flush_can_commit;
          end
        end
        // ------------------
        // HFENCE.GVMA Logic
        // ------------------
        // hfence.gvma is idempotent so we can safely re-execute it after returning
        // from interrupt service routine
        // check if this instruction was a HFENCE_GVMA
        if (CVA6Cfg.RVH && commit_instr_i[0].op == HFENCE_GVMA) begin
          if (!commit_drop_i[0]) begin
            // no store pending so we can flush the TLBs and pipeline
            hfence_gvma_o   = tlb_flush_can_commit;
            // wait for the store buffer to drain until flushing the pipeline
            commit_ack_o[0] = tlb_flush_can_commit;
          end
        end
        // ------------------
        // FENCE.I Logic
        // ------------------
        // fence.i is idempotent so we can safely re-execute it after returning
        // from interrupt service routine
        // Fence synchronizes data and instruction streams. That means that we need to flush the private icache
        // and the private dcache. This is the most expensive instruction.
        if (commit_instr_i[0].op == FENCE_I || (flush_dcache_i && CVA6Cfg.DCacheType == config_pkg::WB && commit_instr_i[0].fu != STORE)) begin
          if (!commit_drop_i[0]) begin
            commit_ack_o[0] = no_st_pending_i;
            // tell the controller to flush the I$
            fence_i_o = no_st_pending_i;
          end
        end
        // ------------------
        // FENCE Logic
        // ------------------
        // fence is idempotent so we can safely re-execute it after returning
        // from interrupt service routine
        if (commit_instr_i[0].op == FENCE) begin
          if (!commit_drop_i[0]) begin
            commit_ack_o[0] = no_st_pending_i;
            // tell the controller to flush the D$
            fence_o = no_st_pending_i;
          end
        end
        // ------------------
        // AMO
        // ------------------
        if (CVA6Cfg.RVA && instr_0_is_amo) begin
          // AMO finished
          commit_ack_o[0] = amo_resp_i.ack && !amo_error_i;
          // flush the pipeline
          flush_commit_o = amo_resp_i.ack;
          amo_valid_commit_o = 1'b1;
          we_gpr_o[0] = amo_resp_i.ack && !amo_error_i;
        end
      end
    end

    if (CVA6Cfg.NrCommitPorts > 1) begin
      commit_macro_ack[1] = 1'b0;
      commit_ack_o[1]     = 1'b0;
      we_gpr_o[1]         = 1'b0;
      wdata_o[1]          = commit_instr_i[1].result;

      // -----------------
      // Commit Port 2
      // -----------------
      // check if the second instruction can be committed as well and the first wasn't a CSR instruction
      // also if we are in single step mode don't retire the second instruction
      if (commit_ack_o[0] && commit_instr_i[1].valid
                                && !halt_i
                                && !(commit_instr_i[0].fu inside {CSR})
                                && !flush_dcache_i
                                && !(CVA6Cfg.RVA && instr_0_is_amo)
                                && !cmo_head
                                && !single_step_i
                                && !(CVA6Cfg.Sdtrig && sdtrig_commit_icount_valid_i && int'(sdtrig_commit_icount_nr_instr_i) < CVA6Cfg.NrCommitPorts)
                                && (CVA6Cfg.SdtrigMcontrol6LoadData ? !commit_instr_i[0].ex.timing : !CVA6Cfg.SdtrigMcontrol6LoadData)) begin
        // only if the first instruction didn't throw an exception and this instruction won't throw an exception
        // and the functional unit is of type ALU, LOAD, CTRL_FLOW, MULT, FPU or FPU_VEC
        if (!commit_instr_i[1].ex.valid && (commit_instr_i[1].fu inside {ALU, LOAD, CTRL_FLOW, MULT, FPU, FPU_VEC})) begin

          if (CVA6Cfg.RVZCMP && commit_instr_i[1].is_macro_instr && commit_instr_i[1].is_last_macro_instr)
            commit_macro_ack[1] = 1'b1;
          else commit_macro_ack[1] = 1'b0;

          commit_ack_o[1] = 1'b1;

          if (!commit_drop_i[1]) begin
            if (CVA6Cfg.FpPresent && ariane_pkg::is_rd_fpr(commit_instr_i[1].op))
              we_fpr_o[1] = 1'b1;
            else we_gpr_o[1] = 1'b1;

            // additionally check if we are retiring an FPU instruction because we need to make sure that we write all
            // exception flags
            if (CVA6Cfg.FpPresent) begin
              if (commit_instr_i[1].fu inside {FPU, FPU_VEC}) begin
                csr_write_fflags_o = 1'b1;
              end
            end
          end
        end
      end
    end
    if (fence_sync_o) begin
      commit_ack_o = '0;
      commit_lsu_o = 1'b0;
      we_gpr_o = '0;
      we_fpr_o = '0;
      commit_csr_o = 1'b0;
      fence_i_o = 1'b0;
      if (cmo_complete_q && !cmo_error_q && fence_icache_complete_q && !halt_i && !commit_drop_i[0]) begin
        commit_ack_o[0] = 1'b1;
        commit_csr_o = 1'b1;
        fence_i_o = 1'b1;
      end
    end
    if (CVA6Cfg.RVA && instr_0_is_amo && amo_resp_i.ack && amo_error_i) begin
      // A failed atomic is a synchronous exception, not a retired writeback.
      commit_ack_o = '0;
      we_gpr_o = '0;
      we_fpr_o = '0;
      commit_macro_ack = '0;
    end
    if (CVA6Cfg.RVZCMP) begin
      for (int i = 0; i < CVA6Cfg.NrCommitPorts; i++) begin
        commit_macro_ack_o[i] = commit_instr_i[i].is_macro_instr ? commit_macro_ack[i] : commit_ack_o[i];
      end
    end else commit_macro_ack_o = commit_ack_o;
  end

  // -----------------------------
  // Exception & Interrupt Logic
  // -----------------------------
  // here we know for sure that we are taking the exception
  always_comb begin : exception_handling
    // Multiple simultaneous interrupts and traps at the same privilege level are handled in the following decreasing
    // priority order: external interrupts, software interrupts, timer interrupts, then finally any synchronous traps. (1.10 p.30)
    // interrupts are correctly prioritized in the CSR reg file, exceptions are prioritized here
    exception_o.valid = 1'b0;
    exception_o.cause = '0;
    exception_o.tval = '0;
    exception_o.tval2 = '0;
    exception_o.tinst = '0;
    exception_o.gva = 1'b0;
    exception_o.timing = 1'b0;

    if (CVA6Cfg.SdtrigMcontrol6LoadData) begin
      if (commit_ack_o[0]) begin
        if(commit_instr_i[0].ex.timing && commit_ack_o[0]) begin //save exception if timing is set, with priority to port 0
          ex_next_instr_d = commit_instr_i[0].ex;
        end else if (CVA6Cfg.NrCommitPorts > 1 && commit_instr_i[1].ex.timing && commit_ack_o[1]) begin
          ex_next_instr_d = commit_instr_i[1].ex;
        end else begin
          ex_next_instr_d = ex_next_instr_q;
        end
      end
    end else begin
      ex_next_instr_d = '0;
    end

    // we need a valid instruction in the commit stage
    if (commit_instr_i[0].valid && !commit_drop_i[0]) begin
      // ------------------------
      // check for CSR exception
      // ------------------------
      if (csr_exception_i.valid) begin
        exception_o      = csr_exception_i;
        // if no earlier exception happened the commit instruction will still contain
        // the instruction bits from the ID stage. If a earlier exception happened we don't care
        // as we will overwrite it anyway in the next IF bl
        exception_o.tval = (CVA6Cfg.TvalEn) ? commit_instr_i[0].ex.tval : '0;
        if (CVA6Cfg.RVH) begin
          exception_o.tinst = commit_instr_i[0].ex.tinst;
          exception_o.tval2 = commit_instr_i[0].ex.tval2;
          exception_o.gva   = commit_instr_i[0].ex.gva;
        end
      end
      // ------------------------
      // Earlier Exceptions
      // ------------------------
      // but we give precedence to exceptions which happened earlier e.g.: instruction page
      // faults for example
      if (commit_instr_i[0].ex.valid) begin
        exception_o = commit_instr_i[0].ex;
      end
    end
    // Don't take any exceptions iff:
    // - If we halted the processor
    if (halt_i) begin
      exception_o.valid = 1'b0;
    end

    if ((CVA6Cfg.SdtrigIcount && sdtrig_commit_icount_valid_i && sdtrig_commit_icount_nr_instr_i == 'd0)
    || ((CVA6Cfg.SdtrigEtrigger || CVA6Cfg.SdtrigItrigger) && sdtrig_commit_std_exception_valid_i && commit_instr_i[0].valid)) begin
      exception_o.valid = 1'b1;
      exception_o.cause = sdtrig_commit_action_i;
      exception_o.tval  = (CVA6Cfg.TvalEn) ? commit_instr_i[0].pc : '0;
    end

    if(CVA6Cfg.SdtrigMcontrol6LoadData && ex_next_instr_q.timing && !commit_instr_i[0].ex.timing) begin
      //there should never be 2 timing bits set one after the other (port 1 and 2) because LSU can only make one mem access at a time
      exception_o = ex_next_instr_q;
      exception_o.timing = 1'b0;
      exception_o.valid = 1'b1;
      ex_next_instr_d = '0;
    end
    // An issued atomic cannot be flushed by interrupt/debug before completion.
    if (CVA6Cfg.RVA && amo_active_i) exception_o.valid = 1'b0;
    if (CVA6Cfg.RVA && commit_instr_i[0].valid && instr_0_is_amo &&
        amo_resp_i.ack && amo_error_i && !halt_i) begin
      exception_o = '0;
      exception_o.valid = 1'b1;
      exception_o.cause = (commit_instr_i[0].op inside {AMO_LRW, AMO_LRD})
                          ? CVA6Cfg.XLEN'(5) : CVA6Cfg.XLEN'(7);
      // Store-unit AMO completion retained the original virtual address.
      exception_o.tval = commit_instr_i[0].result;
    end
    // BUG-010: an issued uncached store cannot be flushed before its response either.
    if (ucst_busy_q) exception_o.valid = 1'b0;
    if (ucst_fault) begin
      exception_o = '0;
      exception_o.valid = 1'b1;
      exception_o.cause = riscv::ST_ACCESS_FAULT;
      exception_o.tval = (CVA6Cfg.TvalEn) ? CVA6Cfg.XLEN'($signed(cmo_entry_vaddr_i)) : '0;
    end
    // Policy A: once accepted, the maintenance instruction cannot be preempted
    // by an interrupt/debug exception. Its terminal writeback fault takes priority.
    if (cmo_active_o) begin
      exception_o.valid = 1'b0;
      if (cmo_complete_q && cmo_error_q && cmo_head && !halt_i) begin
        exception_o = '0;
        exception_o.valid = 1'b1;
        exception_o.cause = (cmo_op_q == 2'd3) ? CVA6Cfg.XLEN'(24) : CVA6Cfg.XLEN'(7);
        exception_o.tval = (cmo_op_q == 2'd3) ? CVA6Cfg.XLEN'(cmo_fault_vaddr_q) : CVA6Cfg.XLEN'($signed(cmo_fault_vaddr_q));
      end
    end
  end

  if (CVA6Cfg.SdtrigMcontrol6LoadData) begin
    always_ff @(posedge clk_i, negedge rst_ni) begin
      if (!rst_ni) begin
        ex_next_instr_q.valid  <= 1'b0;
        ex_next_instr_q.cause  <= '0;
        ex_next_instr_q.tval   <= '0;
        ex_next_instr_q.tval2  <= '0;
        ex_next_instr_q.tinst  <= '0;
        ex_next_instr_q.gva    <= 1'b0;
        ex_next_instr_q.timing <= 1'b0;
      end else begin
        ex_next_instr_q <= ex_next_instr_d;
      end
    end
  end else begin
    assign ex_next_instr_q = '0;
  end
endmodule
