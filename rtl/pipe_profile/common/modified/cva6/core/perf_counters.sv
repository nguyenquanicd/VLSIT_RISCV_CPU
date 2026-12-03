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
// Date: 06.10.2017
// Description: Performance counters
// VLSIT Modification History:
// 2026-11-08 - Modified by Quan Nguyen and Codex - VLSI Technology page:
//   Exported the 22 raw event indicators for the cluster PMU; native CSR counters are unchanged.


// 2026-11-15 - Quan Nguyen and Codex - VLSI Technology page:
// Explicitly size CSR counter words, event selectors and register-range arithmetic.
// 2026-11-28 - Modified by Quan Nguyen and Codex - VLSI Technology page:
// Pipeline-profile copy: PIPE_FULL counts the selected event one clock later (event register in front of the counters).
// 2026-12-03 - Modified by Quan Nguyen and Claude - VLSI Technology page:
// Timing option VlsitG20 (report C.28): counters as two 32-bit halves with a registered carry and a registered increment,
// read through an exact view (G20a); with PIPE_FULL the raw events and the selectors are registered before the selector
// instead of after it, with the same value in every clock (G20b). VlsitG20Pmu exports the registered raw events.
module perf_counters
  import ariane_pkg::*;
#(
    parameter int unsigned VlsitPipe = 0,
    // G20: 1 = split counters with an exact view and the event register before the selector (requires VlsitPipe >= 3)
    parameter int unsigned VlsitG20 = 0,
    // G20 PMU part: 1 = perf_event_o is the registered raw event vector (the PMU then does not sample it again)
    parameter int unsigned VlsitG20Pmu = 0,
    parameter config_pkg::cva6_cfg_t CVA6Cfg = config_pkg::cva6_cfg_empty,
    parameter type bp_resolve_t = logic,
    parameter type dcache_req_i_t = logic,
    parameter type dcache_req_o_t = logic,
    parameter type exception_t = logic,
    parameter type icache_dreq_t = logic,
    parameter type scoreboard_entry_t = logic,
    parameter int unsigned NumPorts = 3  // number of miss ports
) (
    input logic clk_i,
    input logic rst_ni,
    input logic debug_mode_i,  // debug mode
    // SRAM like interface
    input logic [11:0] addr_i,  // read/write address (up to ariane_pkg::MHPMCounterNum counters possible)
    input logic we_i,  // write enable
    input logic [CVA6Cfg.XLEN-1:0] data_i,  // data to write
    output logic [CVA6Cfg.XLEN-1:0] data_o,  // data to read
    output logic [21:0] perf_event_o,  // raw CVA6 performance events for the cluster PMU
    // from commit stage
    input  scoreboard_entry_t [CVA6Cfg.NrCommitPorts-1:0] commit_instr_i,     // the instruction we want to commit
    input  logic [CVA6Cfg.NrCommitPorts-1:0]              commit_ack_i,       // acknowledge that we are indeed committing
    // from L1 caches
    input logic l1_icache_miss_i,
    input logic l1_dcache_miss_i,
    // from MMU
    input logic itlb_miss_i,
    input logic dtlb_miss_i,
    // from issue stage
    input logic sb_full_i,
    // from frontend
    input logic if_empty_i,
    // from PC Gen
    input exception_t ex_i,
    input logic eret_i,
    input bp_resolve_t resolved_branch_i,
    // for newly added events
    input exception_t branch_exceptions_i,  //Branch exceptions->execute unit-> branch_exception_o
    input icache_dreq_t l1_icache_access_i,
    input dcache_req_i_t [2:0] l1_dcache_access_i,
    input  logic [NumPorts-1:0][CVA6Cfg.DCACHE_SET_ASSOC-1:0]miss_vld_bits_i,  //For Cache eviction (3ports-LOAD,STORE,PTW)
    input logic i_tlb_flush_i,
    input logic stall_issue_i,  //stall-read operands
    input logic [31:0] mcountinhibit_i
);

  typedef logic [11:0] csr_addr_t;

  logic [63:0] generic_counter_d[MHPMCounterNum:1];
  logic [63:0] generic_counter_q[MHPMCounterNum:1];

  //internal signal to keep track of exception
  logic read_access_exception, update_access_exception;

  logic events[MHPMCounterNum:1];
  logic events_cnt[MHPMCounterNum:1];  // event seen by the counters
  //internal signal for  MUX select line input
  logic [4:0] mhpmevent_d[MHPMCounterNum:1];
  logic [4:0] mhpmevent_q[MHPMCounterNum:1];
  // internal signal to detect event on multiple commit ports
  logic [CVA6Cfg.NrCommitPorts-1:0] load_event;
  logic [CVA6Cfg.NrCommitPorts-1:0] store_event;
  logic [CVA6Cfg.NrCommitPorts-1:0] branch_event;
  logic [CVA6Cfg.NrCommitPorts-1:0] call_event;
  logic [CVA6Cfg.NrCommitPorts-1:0] return_event;
  logic [CVA6Cfg.NrCommitPorts-1:0] int_event;
  logic [CVA6Cfg.NrCommitPorts-1:0] fp_event;
  // raw event vector, in the order of perf_event_o; the selector code k (1 to 22) picks raw[k-1]
  logic [21:0] raw_evt;
  // value of a counter as seen by CSR reads (G20: the exact view)
  logic [63:0] cnt_rd[MHPMCounterNum:1];

  //Multiplexer
  always_comb begin : Mux
    events[MHPMCounterNum:1] = '{default: 0};
    load_event = '{default: 0};
    store_event = '{default: 0};
    branch_event = '{default: 0};
    call_event = '{default: 0};
    return_event = '{default: 0};
    int_event = '{default: 0};
    fp_event = '{default: 0};

    for (int unsigned j = 0; j < CVA6Cfg.NrCommitPorts; j++) begin
      load_event[j] = commit_ack_i[j] & (commit_instr_i[j].fu == LOAD);
      store_event[j] = commit_ack_i[j] & (commit_instr_i[j].fu == STORE);
      branch_event[j] = commit_ack_i[j] & (commit_instr_i[j].fu == CTRL_FLOW);
      call_event[j] = commit_ack_i[j] & (commit_instr_i[j].fu == CTRL_FLOW && (commit_instr_i[j].op == ADD || commit_instr_i[j].op == JALR) && (commit_instr_i[j].rd == 'd1 || commit_instr_i[j].rd == 'd5));
      return_event[j] = commit_ack_i[j] & (commit_instr_i[j].op == JALR && commit_instr_i[j].rd == 'd0);
      int_event[j] = commit_ack_i[j] & (commit_instr_i[j].fu == ALU || commit_instr_i[j].fu == MULT);
      fp_event[j] = commit_ack_i[j] & (commit_instr_i[j].fu == FPU || commit_instr_i[j].fu == FPU_VEC);
    end

    // Export the same source expressions used by the native HPM event selector.
    raw_evt[0] = l1_icache_miss_i;
    raw_evt[1] = l1_dcache_miss_i;
    raw_evt[2] = itlb_miss_i;
    raw_evt[3] = dtlb_miss_i;
    raw_evt[4] = |load_event;
    raw_evt[5] = |store_event;
    raw_evt[6] = ex_i.valid;
    raw_evt[7] = eret_i;
    raw_evt[8] = |branch_event;
    raw_evt[9] = resolved_branch_i.valid && resolved_branch_i.is_mispredict;
    raw_evt[10] = branch_exceptions_i.valid;
    raw_evt[11] = |call_event;
    raw_evt[12] = |return_event;
    raw_evt[13] = sb_full_i;
    raw_evt[14] = if_empty_i;
    raw_evt[15] = l1_icache_access_i.req;
    raw_evt[16] = l1_dcache_access_i[0].data_req || l1_dcache_access_i[1].data_req
                     || l1_dcache_access_i[2].data_req;
    raw_evt[17] = (l1_dcache_miss_i && miss_vld_bits_i[0] == 8'hFF)
                     || (l1_dcache_miss_i && miss_vld_bits_i[1] == 8'hFF)
                     || (l1_dcache_miss_i && miss_vld_bits_i[2] == 8'hFF);
    raw_evt[18] = i_tlb_flush_i;
    raw_evt[19] = |int_event;
    raw_evt[20] = |fp_event;
    raw_evt[21] = stall_issue_i;

    for (int unsigned i = 1; i <= MHPMCounterNum; i++) begin
      case (mhpmevent_q[i])
        5'b00000: events[i] = 0;
        5'b00001: events[i] = l1_icache_miss_i;  //L1 I-Cache misses
        5'b00010: events[i] = l1_dcache_miss_i;  //L1 D-Cache misses
        5'b00011: events[i] = itlb_miss_i;  //ITLB misses
        5'b00100: events[i] = dtlb_miss_i;  //DTLB misses
        5'b00101: events[i] = |load_event;  //Load accesses
        5'b00110: events[i] = |store_event;  //Store accesses
        5'b00111: events[i] = ex_i.valid;  //Exceptions
        5'b01000: events[i] = eret_i;  //Exception handler returns
        5'b01001: events[i] = |branch_event;  // Branch instructions
        5'b01010:
        events[i] = resolved_branch_i.valid && resolved_branch_i.is_mispredict;//Branch mispredicts
        5'b01011: events[i] = branch_exceptions_i.valid;  //Branch exceptions
        // The standard software calling convention uses register x1 to hold the return address on a call
        // the unconditional jump is decoded as ADD op
        5'b01100: events[i] = |call_event;  //Call
        5'b01101: events[i] = |return_event;  //Return
        5'b01110: events[i] = sb_full_i;  //MSB Full
        5'b01111: events[i] = if_empty_i;  //Instruction fetch Empty
        5'b10000: events[i] = l1_icache_access_i.req;  //L1 I-Cache accesses
        5'b10001:
        events[i] = l1_dcache_access_i[0].data_req || l1_dcache_access_i[1].data_req || l1_dcache_access_i[2].data_req;//L1 D-Cache accesses
        5'b10010:
        events[i] = (l1_dcache_miss_i && miss_vld_bits_i[0] == 8'hFF) || (l1_dcache_miss_i && miss_vld_bits_i[1] == 8'hFF) || (l1_dcache_miss_i && miss_vld_bits_i[2] == 8'hFF);//eviction
        5'b10011: events[i] = i_tlb_flush_i;  //I-TLB flush
        5'b10100: events[i] = |int_event;  //Integer instructions
        5'b10101: events[i] = |fp_event;  //Floating Point Instructions
        5'b10110: events[i] = stall_issue_i;  //Pipeline bubbles
        default: events[i] = 0;
      endcase
    end

  end

  always_comb begin : generic_counter
    generic_counter_d = generic_counter_q;
    data_o = CVA6Cfg.XLEN'('b0);
    mhpmevent_d = mhpmevent_q;
    read_access_exception = 1'b0;
    update_access_exception = 1'b0;

    // Increment the non-inhibited counters with active events
    for (int unsigned i = 1; i <= MHPMCounterNum; i++) begin
      if ((!debug_mode_i) && (!we_i)) begin
        if ((events_cnt[i]) == 1 && (!mcountinhibit_i[i+2])) begin
          generic_counter_d[i] = generic_counter_q[i] + 1'b1;
        end
      end
    end

    //Read
    if( (addr_i >= csr_addr_t'(riscv::CSR_MHPM_COUNTER_3)) && (addr_i < ( csr_addr_t'(riscv::CSR_MHPM_COUNTER_3) + csr_addr_t'(MHPMCounterNum))) ) begin
      if (riscv::XLEN == 32) begin
        data_o = CVA6Cfg.XLEN'(cnt_rd[addr_i-riscv::CSR_MHPM_COUNTER_3+1][31:0]);
      end else begin
        data_o = CVA6Cfg.XLEN'(cnt_rd[addr_i-riscv::CSR_MHPM_COUNTER_3+1]);
      end
    end else if( (addr_i >= csr_addr_t'(riscv::CSR_MHPM_COUNTER_3H)) && (addr_i < ( csr_addr_t'(riscv::CSR_MHPM_COUNTER_3H) + csr_addr_t'(MHPMCounterNum))) ) begin
      if (riscv::XLEN == 32) begin
        data_o = CVA6Cfg.XLEN'(cnt_rd[addr_i-riscv::CSR_MHPM_COUNTER_3H+1][63:32]);
      end else begin
        read_access_exception = 1'b1;
      end
    end else if( (addr_i >= csr_addr_t'(riscv::CSR_MHPM_EVENT_3)) && (addr_i < (csr_addr_t'(riscv::CSR_MHPM_EVENT_3) + csr_addr_t'(MHPMCounterNum))) ) begin
      data_o = CVA6Cfg.XLEN'(mhpmevent_q[addr_i-riscv::CSR_MHPM_EVENT_3+1]);
    end else if( (addr_i >= csr_addr_t'(riscv::CSR_HPM_COUNTER_3)) && (addr_i < (csr_addr_t'(riscv::CSR_HPM_COUNTER_3) + csr_addr_t'(MHPMCounterNum))) ) begin
      if (riscv::XLEN == 32) begin
        data_o = CVA6Cfg.XLEN'(cnt_rd[addr_i-riscv::CSR_HPM_COUNTER_3+1][31:0]);
      end else begin
        data_o = CVA6Cfg.XLEN'(cnt_rd[addr_i-riscv::CSR_HPM_COUNTER_3+1]);
      end
    end else if( (addr_i > csr_addr_t'(riscv::CSR_HPM_COUNTER_3H)) && (addr_i < (csr_addr_t'(riscv::CSR_HPM_COUNTER_3H) + csr_addr_t'(MHPMCounterNum))) ) begin
      if (riscv::XLEN == 32) begin
        data_o = CVA6Cfg.XLEN'(cnt_rd[addr_i-riscv::CSR_MHPM_COUNTER_3H+1][63:32]);
      end else begin
        read_access_exception = 1'b1;
      end
    end

    //Write
    if (we_i) begin
      if( (addr_i >= csr_addr_t'(riscv::CSR_MHPM_COUNTER_3)) && (addr_i < (csr_addr_t'(riscv::CSR_MHPM_COUNTER_3) + csr_addr_t'(MHPMCounterNum))) ) begin
        if (riscv::XLEN == 32) begin
          generic_counter_d[addr_i-riscv::CSR_MHPM_COUNTER_3+1][31:0] = data_i[31:0];
        end else begin
          generic_counter_d[addr_i-riscv::CSR_MHPM_COUNTER_3+1] = data_i;
        end
      end else if( (addr_i >= csr_addr_t'(riscv::CSR_MHPM_COUNTER_3H)) && (addr_i < (csr_addr_t'(riscv::CSR_MHPM_COUNTER_3H) + csr_addr_t'(MHPMCounterNum))) ) begin
        if (riscv::XLEN == 32) begin
          generic_counter_d[addr_i-riscv::CSR_MHPM_COUNTER_3H+1][63:32] = data_i[31:0];
        end else begin
          update_access_exception = 1'b1;
        end
      end else if( (addr_i >= csr_addr_t'(riscv::CSR_MHPM_EVENT_3)) && (addr_i < csr_addr_t'(riscv::CSR_MHPM_EVENT_3) + csr_addr_t'(MHPMCounterNum)) ) begin
        mhpmevent_d[addr_i-riscv::CSR_MHPM_EVENT_3+1] = $bits(mhpmevent_d[1])'(data_i);
      end
    end
  end

  //Registers
  if ((VlsitG20 > 1) || (VlsitG20Pmu > 1) || ((VlsitG20 != 0) && (VlsitPipe < 3)) ||
      ((VlsitG20Pmu != 0) && (VlsitG20 == 0))) begin : gen_bad_g20
    $error("VlsitG20 and VlsitG20Pmu must be 0 or 1; VlsitG20 requires VlsitPipe >= 3; VlsitG20Pmu requires VlsitG20");
  end
  // PIPE_FULL: register the selected events; the counters then count one clock later.
  if (VlsitPipe >= 3) begin : gen_event_reg
    logic reg_events[MHPMCounterNum:1];
    always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_events
      if (!rst_ni) reg_events <= '{default: 0};
      else reg_events <= events;
    end
    if (VlsitG20 != 0) begin : gen_g20b
      // G20b: register the raw events and the selectors, select afterwards: mux(raw(t-1), sel(t-1)) = reg_events
      logic [21:0] raw_evt_q;
      logic [4:0] sel_q[MHPMCounterNum:1];
      logic evt_g20b[MHPMCounterNum:1];
      always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_g20b
        if (!rst_ni) begin
          raw_evt_q <= '0;
          sel_q     <= '{default: 0};
        end else begin
          raw_evt_q <= raw_evt;
          sel_q     <= mhpmevent_q;
        end
      end
      for (genvar i = 1; i <= MHPMCounterNum; i++) begin : gen_cnt
        assign evt_g20b[i] = ((sel_q[i] >= 5'd1) && (sel_q[i] <= 5'd22)) ? raw_evt_q[sel_q[i]-5'd1] : 1'b0;
        assign events_cnt[i] = evt_g20b[i];
      end
      assign perf_event_o = (VlsitG20Pmu != 0) ? raw_evt_q : raw_evt;
      //pragma translate_off
      // G20B-EQ: the selected registered event equals the event register of S11 in every clock.
      int unsigned g20b_eq_errors = 0;
      always @(posedge clk_i) begin
        for (int i = 1; i <= MHPMCounterNum; i++) begin
          if (rst_ni && (evt_g20b[i] !== reg_events[i])) begin
            g20b_eq_errors <= g20b_eq_errors + 1;
            if (g20b_eq_errors < 5) $display("G20B-EQ MISMATCH t=%0t counter %0d", $time, i);
          end
        end
      end
      final $display("G20B-EQ mismatches %0d", g20b_eq_errors);
      //pragma translate_on
    end else begin : gen_s11
      for (genvar i = 1; i <= MHPMCounterNum; i++) begin : gen_cnt
        assign events_cnt[i] = reg_events[i];
      end
      assign perf_event_o = raw_evt;
    end
  end else begin : gen_event_direct
    assign perf_event_o = raw_evt;
    for (genvar i = 1; i <= MHPMCounterNum; i++) begin : gen_cnt
      assign events_cnt[i] = events[i];
    end
  end

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      generic_counter_q <= '{default: 0};
      mhpmevent_q       <= '{default: 0};
    end else begin
      generic_counter_q <= generic_counter_d;
      mhpmevent_q       <= mhpmevent_d;
    end
  end

  if (VlsitG20 != 0) begin : gen_g20a
    // G20a: each counter is {hi_q, lo_q} with a carry c_q pending into the high half and an increment i_q pending into
    // the low half; view = {hi_q, lo_q} + (c_q << 32) + i_q equals generic_counter_q (today's register) in every clock.
    // A write clock counts nothing (!we_i, as today) and replaces one half of the view. At most 1 is counted per
    // clock, so c_q and the carry of the low sum are never 1 together.
    logic [31:0] lo_q[MHPMCounterNum:1], hi_q[MHPMCounterNum:1], lo_n[MHPMCounterNum:1], hi_n[MHPMCounterNum:1];
    logic c_q[MHPMCounterNum:1], i_q[MHPMCounterNum:1], c_n[MHPMCounterNum:1], i_n[MHPMCounterNum:1];
    logic [32:0] sum[MHPMCounterNum:1];
    logic [63:0] view[MHPMCounterNum:1];
    logic [63:0] wdata64;
    assign wdata64 = 64'(data_i);
    for (genvar i = 1; i <= MHPMCounterNum; i++) begin : gen_cnt
      logic wr_lo, wr_hi;
      assign wr_lo = we_i && (addr_i == csr_addr_t'(riscv::CSR_MHPM_COUNTER_3) + csr_addr_t'(i - 1));
      assign wr_hi = we_i && (riscv::XLEN == 32) && (addr_i == csr_addr_t'(riscv::CSR_MHPM_COUNTER_3H) + csr_addr_t'(i - 1));
      assign sum[i] = {1'b0, lo_q[i]} + 33'(i_q[i]);
      assign view[i] = {hi_q[i] + 32'(c_q[i] | sum[i][32]), sum[i][31:0]};
      assign cnt_rd[i] = view[i];
      always_comb begin : p_next
        i_n[i]  = (!debug_mode_i) && (!we_i) && events_cnt[i] && (!mcountinhibit_i[i+2]);
        lo_n[i] = sum[i][31:0];
        c_n[i]  = sum[i][32];
        hi_n[i] = hi_q[i] + 32'(c_q[i]);
        if (wr_lo) begin
          lo_n[i] = data_i[31:0];
          c_n[i]  = 1'b0;
          hi_n[i] = (riscv::XLEN == 32) ? view[i][63:32] : wdata64[63:32];
        end
        if (wr_hi) begin
          hi_n[i] = data_i[31:0];
          lo_n[i] = view[i][31:0];
          c_n[i]  = 1'b0;
        end
      end
      always_ff @(posedge clk_i or negedge rst_ni) begin : p_ff_cnt
        if (!rst_ni) begin
          lo_q[i] <= '0;
          hi_q[i] <= '0;
          c_q[i]  <= 1'b0;
          i_q[i]  <= 1'b0;
        end else begin
          lo_q[i] <= lo_n[i];
          hi_q[i] <= hi_n[i];
          c_q[i]  <= c_n[i];
          i_q[i]  <= i_n[i];
        end
      end
    end
    //pragma translate_off
    // G20-EQ: every view equals today's counter register (still computed, unused by the outputs) in every clock.
    int unsigned g20_eq_errors = 0;
    always @(posedge clk_i) begin
      for (int i = 1; i <= MHPMCounterNum; i++) begin
        if (rst_ni && (view[i] !== generic_counter_q[i])) begin
          g20_eq_errors <= g20_eq_errors + 1;
          if (g20_eq_errors < 5)
            $display("G20-EQ MISMATCH perf t=%0t counter %0d view %h ref %h", $time, i, view[i], generic_counter_q[i]);
        end
      end
    end
    final $display("G20-EQ perf mismatches %0d", g20_eq_errors);
    //pragma translate_on
  end else begin : gen_cnt_ref
    for (genvar i = 1; i <= MHPMCounterNum; i++) begin : gen_cnt
      assign cnt_rd[i] = generic_counter_q[i];
    end
  end

endmodule
