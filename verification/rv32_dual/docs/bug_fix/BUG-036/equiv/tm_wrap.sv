// AI-GENERATED (Claude Opus 5.6, 2027-01-01). BUG-036: trigger_module in the RV32 configuration, all ports free, for the
// equivalence proof. tdata3_o is left out: the old module does not drive it (SdtrigSupportTextra = 0).
module tm_wrap
  import ariane_pkg::*;
#(
    parameter config_pkg::cva6_cfg_t C = build_config_pkg::build_config(cva6_config_pkg::cva6_cfg)
) (
    input logic clk_i, rst_ni,
    input logic [C.NrCommitPorts-1:0] commit_ack_i,
    input logic [C.XLEN-1:0] ex_cause, ex_tval,
    input logic ex_valid, ex_timing,
    input logic [1:0] priv_lvl_i,
    input logic debug_mode_i, mret_i, sret_i,
    input logic [13:0] instr_count_d, instr_count_q,
    input logic [C.VLEN-1:0] lsu_vaddr_i,
    input logic [C.XLEN-1:0] lsu_data_i,
    input logic lsu_fu_i, lsu_valid_i,
    input logic [C.XLEN-1:0] load_data_i,
    input logic load_valid_i,
    input logic [C.XLEN-1:0] scontext_i, tdata1_i, tdata2_i, tdata3_i, tselect_i,
    input logic tselect_we, tdata1_we, tdata2_we, tdata3_we,
    input logic [C.XLEN-1:0] mepc_i, mcause_i, mtval_i,
    input logic [C.NrIssuePorts-1:0][C.VLEN-1:0] pc_i,
    input logic [C.NrIssuePorts-1:0][C.XLEN-1:0] instr_i,
    output logic [C.XLEN-1:0] tselect_o, tdata1_o, tdata2_o,
    output logic flush_o, etrig_valid_o,
    output logic [C.XLEN-1:0] etrig_mepc_o, etrig_mcause_o, etrig_mtval_o,
    output logic [C.NrIssuePorts-1:0][C.XLEN-1:0] decoder_action_o,
    output logic load_stall_o, load_cancel_o, store_stall_o,
    output logic [C.XLEN-1:0] load_action_o, store_action_o, commit_action_o,
    output logic commit_exc_o, commit_icount_valid_o,
    output logic [$clog2(C.NrCommitPorts)-1:0] commit_icount_nr_o
);
  typedef struct packed {
    logic [C.XLEN-1:0]  cause;
    logic [C.XLEN-1:0]  tval;
    logic [C.GPLEN-1:0] tval2;
    logic [31:0]        tinst;
    logic               gva;
    logic               valid;
    logic               timing;
  } exception_t;
  exception_t ex;
  assign ex = '{cause: ex_cause, tval: ex_tval, tval2: '0, tinst: '0, gva: 1'b0, valid: ex_valid, timing: ex_timing};
  logic [C.XLEN-1:0] act[C.NrIssuePorts];
  for (genvar i = 0; i < C.NrIssuePorts; i++) assign decoder_action_o[i] = act[i];
  trigger_module #(.CVA6Cfg(C), .exception_t(exception_t)) dut (
      .clk_i, .rst_ni, .commit_ack_i, .ex_i(ex), .priv_lvl_i(riscv::priv_lvl_t'(priv_lvl_i)), .debug_mode_i, .mret_i, .sret_i,
      .instr_count_d, .instr_count_q, .sdtrig_lsu_inputs_vaddr_i(lsu_vaddr_i), .sdtrig_lsu_inputs_data_i(lsu_data_i),
      .sdtrig_lsu_inputs_fu_i(lsu_fu_i), .sdtrig_lsu_inputs_valid_i(lsu_valid_i), .sdtrig_load_data_i(load_data_i),
      .sdtrig_load_valid_i(load_valid_i), .scontext_i, .tdata1_i, .tdata2_i, .tdata3_i, .tselect_i, .tselect_we, .tdata1_we,
      .tdata2_we, .tdata3_we, .tselect_o, .tdata1_o, .tdata2_o, .tdata3_o(), .flush_o, .mepc_i, .mcause_i, .mtval_i,
      .etrigger_context_saved_valid_o(etrig_valid_o), .etrigger_context_mepc_o(etrig_mepc_o),
      .etrigger_context_mcause_o(etrig_mcause_o), .etrigger_context_mtval_o(etrig_mtval_o), .fetch_sdtrig_pc_i(pc_i),
      .fetch_sdtrig_instr_i(instr_i), .sdtrig_decoder_action_o(act), .sdtrig_load_stall_o(load_stall_o),
      .sdtrig_load_cancel_o(load_cancel_o), .sdtrig_load_action_o(load_action_o), .sdtrig_store_stall_o(store_stall_o),
      .sdtrig_store_action_o(store_action_o), .sdtrig_commit_std_exception_valid_o(commit_exc_o),
      .sdtrig_commit_icount_valid_o(commit_icount_valid_o), .sdtrig_commit_action_o(commit_action_o),
      .sdtrig_commit_icount_nr_instr_o(commit_icount_nr_o));
endmodule
