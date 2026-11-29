// Diagnostic probe for BUG-001b (read-only: it is bound into hpdcache_ctrl and changes no RTL).
// It prints the request that violates prop_core_req_size_max (2**size <= reqDataBytes) and the next 8 requests
// before it, so that the requester (sid, tid), the operation, the offset and the byte enables can be read.
// Used only with the diagnostic build of verification/pipe_profile/run.py (VLSIT_PIPE_EXTRA_SV).
`timescale 1ns/1ps
module hpdcache_bug001b_probe (
    input logic        clk_i,
    input logic        rst_ni,
    input logic        valid_i,
    input logic        ready_i,
    input logic [7:0]  op_i,
    input logic [3:0]  size_i,
    input logic [15:0] be_i,
    input logic [31:0] addr_offset_i,
    input logic [7:0]  sid_i,
    input logic [7:0]  tid_i,
    input logic [31:0] req_bytes_i
);
  int unsigned n_req;
  // sampled at the falling edge so that the violating request is printed before the assertion stops the run
  always @(negedge clk_i) begin
    if (rst_ni === 1'b1 && valid_i && ready_i) begin
      n_req <= n_req + 1;
      if ((32'd1 << size_i) > req_bytes_i)
        $display("PROBE-BUG001B t=%0t: request #%0d sid=%0d tid=%0d op=%0h size=%0d (%0d bytes > reqDataBytes %0d) be=%h addr_offset=%h",
                 $time, n_req, sid_i, tid_i, op_i, size_i, 32'd1 << size_i, req_bytes_i, be_i, addr_offset_i);
      else if ($time > 64'd10300 && $time < 64'd10700)
        $display("PROBE-REQ t=%0t: request #%0d sid=%0d tid=%0d op=%0h size=%0d be=%h addr_offset=%h",
                 $time, n_req, sid_i, tid_i, op_i, size_i, be_i, addr_offset_i);
    end
    if (rst_ni !== 1'b1) n_req <= 0;
  end
endmodule

bind hpdcache_ctrl hpdcache_bug001b_probe u_bug001b_probe (
    .clk_i(clk_i), .rst_ni(rst_ni),
    .valid_i(core_req_valid_i), .ready_i(core_req_ready_o),
    .op_i(core_req_i.op), .size_i(core_req_i.size), .be_i(core_req_i.be),
    .addr_offset_i(core_req_i.addr_offset), .sid_i(core_req_i.sid), .tid_i(core_req_i.tid),
    .req_bytes_i(32'(HPDcacheCfg.reqDataBytes))
);

// Second probe: the load unit at every cycle where it drives a data request with size 3 and no byte enable.
module cva6_bug001b_load_probe (
    input logic        clk_i,
    input logic        rst_ni,
    input logic        valid_i,
    input logic [3:0]  state_i,
    input logic [7:0]  op_i,
    input logic [7:0]  be_i,
    input logic        data_req_i,
    input logic        kill_i,
    input logic        tag_valid_i,
    input logic [3:0]  trans_id_i,
    input logic        flush_i
);
  always @(negedge clk_i) begin
    if (rst_ni === 1'b1 && $time > 64'd10590 && $time < 64'd10660)
      $display("PROBE-LOAD t=%0t: valid_i=%b state=%0d op=%0d be=%h data_req=%b kill=%b tag_valid=%b trans_id=%0d flush=%b",
               $time, valid_i, state_i, op_i, be_i, data_req_i, kill_i, tag_valid_i, trans_id_i, flush_i);
  end
endmodule

bind load_unit cva6_bug001b_load_probe u_bug001b_load_probe (
    .clk_i(clk_i), .rst_ni(rst_ni), .valid_i(valid_i), .state_i(4'(state_q)),
    .op_i(8'(lsu_ctrl_i.operation)), .be_i(8'(lsu_ctrl_i.be)),
    .data_req_i(req_port_o.data_req), .kill_i(req_port_o.kill_req), .tag_valid_i(req_port_o.tag_valid),
    .trans_id_i(4'(lsu_ctrl_i.trans_id)), .flush_i(flush_i)
);


// Third probe: the per-requester request view at the HPDcache core interface, every cycle of the window.
module hpdcache_bug001b_ifprobe (
    input logic        clk_i,
    input logic        rst_ni,
    input logic        v0, v1, v2, v3,
    input logic        r0, r1, r2, r3,
    input logic [3:0]  size1_i,
    input logic [15:0] be1_i,
    input logic [3:0]  size0_i,
    input logic        abort1_i,
    input logic        fence_sync_i
);
  always @(negedge clk_i) begin
    if (rst_ni === 1'b1 && $time > 64'd10590 && $time < 64'd10660)
      $display("PROBE-IF t=%0t: valid[3:0]=%b%b%b%b ready[3:0]=%b%b%b%b req1.size=%0d req1.be=%h abort1=%b fence_sync=%b",
               $time, v3, v2, v1, v0, r3, r2, r1, r0, size1_i, be1_i, abort1_i, fence_sync_i);
  end
endmodule

bind hpdcache hpdcache_bug001b_ifprobe u_bug001b_ifprobe (
    .clk_i(clk_i), .rst_ni(rst_ni),
    .v0(core_req_valid_i[0]), .v1(core_req_valid_i[1]), .v2(core_req_valid_i[2]), .v3(core_req_valid_i[3]),
    .r0(core_req_ready_o[0]), .r1(core_req_ready_o[1]), .r2(core_req_ready_o[2]), .r3(core_req_ready_o[3]),
    .size1_i(core_req_i[1].size), .be1_i(core_req_i[1].be), .size0_i(core_req_i[0].size),
    .abort1_i(core_req_abort_i[1]), .fence_sync_i(fence_sync_i)
);
