// AI-GENERATED (Claude Opus 5.6, 2026-12-26). Formal harness of hpdcache_fxarb for BUG-001b and BUG-034. No constraint on req_i or ready_i.
module fv_fxarb #(parameter int unsigned N = 5) (input logic clk_i, input logic [N-1:0] req_i, input logic ready_i);
    logic rst_ni = 1'b0; logic [N-1:0] gnt_o, gnt_p, req_p; logic ready_p, past = 1'b0;
    always_ff @(posedge clk_i) begin rst_ni <= 1'b1; past <= rst_ni; gnt_p <= gnt_o; req_p <= req_i; ready_p <= ready_i; end
    hpdcache_fxarb #(.N(N)) dut (.*);
    always_ff @(posedge clk_i) if (rst_ni) begin
`ifdef P_NO_PHANTOM   // BUG-001b: only an active request is granted
        assert ((gnt_o & ~req_i) == '0);
`endif
`ifdef P_NO_STALL     // BUG-034: while any request is active, one of them is granted
        assert (req_i == '0 || gnt_o != '0);
`endif
`ifdef P_ONEHOT
        assert ((gnt_o & (gnt_o - 1'b1)) == '0);
`endif
`ifdef P_STABLE       // a grant that was not accepted stays while its request stays
        if (past && !ready_p && (gnt_p & req_p & req_i) != '0) assert (gnt_o == gnt_p);
`endif
`ifdef C_WITHDRAW     // the situation of both bugs is reachable
        cover (past && !ready_p && gnt_p != '0 && (gnt_p & req_i) == '0 && req_i != '0);
`endif
    end
endmodule
