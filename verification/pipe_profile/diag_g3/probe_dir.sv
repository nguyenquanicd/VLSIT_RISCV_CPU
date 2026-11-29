// Coverage probe for the option G3 (read-only: it is bound into the sharer directory and changes no RTL).
// It counts the accepted lookup, update and cancel operations of every bank and prints the totals when the simulation
// ends, so that the report can state whether the cancel stage was exercised by a test. Used only with the build of
// verification/pipe_profile/run.py that sets VLSIT_PIPE_EXTRA_SV (diagnostic build, VLSIT_PIPE_TAG).
`timescale 1ns/1ps
module dir_cov_probe (
    input logic       clk_i,
    input logic       rst_ni,
    input logic [3:0] lkp_hs_i,
    input logic [3:0] upd_hs_i,
    input logic [3:0] can_hs_i
);
  int unsigned n_lkp [4];
  int unsigned n_upd [4];
  int unsigned n_can [4];
  always @(posedge clk_i) begin
    for (int b = 0; b < 4; b++) begin
      if (rst_ni === 1'b1) begin
        if (lkp_hs_i[b]) n_lkp[b] <= n_lkp[b] + 1;
        if (upd_hs_i[b]) n_upd[b] <= n_upd[b] + 1;
        if (can_hs_i[b]) n_can[b] <= n_can[b] + 1;
      end
    end
  end
  initial for (int b = 0; b < 4; b++) begin n_lkp[b] = 0; n_upd[b] = 0; n_can[b] = 0; end
  final $display("DIRCOV lookup=%0d,%0d,%0d,%0d update=%0d,%0d,%0d,%0d cancel=%0d,%0d,%0d,%0d",
                 n_lkp[0], n_lkp[1], n_lkp[2], n_lkp[3], n_upd[0], n_upd[1], n_upd[2], n_upd[3],
                 n_can[0], n_can[1], n_can[2], n_can[3]);
endmodule

bind m_vlsit_riscv_sharer_directory dir_cov_probe u_dir_cov_probe (
    .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
    .lkp_hs_i(w_lookup_hs), .upd_hs_i(w_update_hs), .can_hs_i(w_cancel_hs)
);
