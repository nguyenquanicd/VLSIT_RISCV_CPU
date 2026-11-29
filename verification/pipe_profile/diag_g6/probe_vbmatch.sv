// Checking probe for the options G6 and G7 (read-only: bound into the design, changes no RTL).
// G6: in every clock, w_victim_line_busy must equal the original expression (victim line of a context equal to the
// line of another valid context), and, when the G6 matrix exists, every bit of reg_vb_match must equal the compare of
// its two lines. G7: every R beat that leaves the LLC must reach the memory multiplexer once, unchanged and in order.
// Results are printed at the end of the simulation as VBCHK and LLCRCHK lines. Used only with the diagnostic build of
// run.py that sets VLSIT_PIPE_EXTRA_SV.
`timescale 1ns/1ps
module vb_probe #(
    parameter int N = 8,
    parameter int G6 = 0
) (
    input logic                    clk_i,
    input logic                    rst_ni,
    input logic [N-1:0]            valid_i,
    input logic [N-1:0][51:0]      pa_line_i,
    input logic [N-1:0][51:0]      victim_line_i,
    input logic [N-1:0]            busy_i,
    input logic [N-1:0][N-1:0]     match_i
);
  longint unsigned n_cyc, n_busy, n_bad_busy, n_bad_match;
  logic [N-1:0] exp_busy;
  always_comb begin
    exp_busy = '0;
    for (int s = 0; s < N; s++)
      for (int o = 0; o < N; o++)
        if ((s != o) && valid_i[o] && (victim_line_i[s] == pa_line_i[o])) exp_busy[s] = 1'b1;
  end
  always @(posedge clk_i) begin
    if (rst_ni === 1'b1) begin
      n_cyc <= n_cyc + 1;
      if (|busy_i) n_busy <= n_busy + 1;
      if (busy_i !== exp_busy) begin
        n_bad_busy <= n_bad_busy + 1;
        if (n_bad_busy < 5) $display("VBCHK MISMATCH busy t=%0t got=%b exp=%b", $time, busy_i, exp_busy);
      end
      if (G6 != 0)
        for (int s = 0; s < N; s++)
          for (int o = 0; o < N; o++)
            if (match_i[s][o] !== (victim_line_i[s] == pa_line_i[o])) begin
              n_bad_match <= n_bad_match + 1;
              if (n_bad_match < 5) $display("VBCHK MISMATCH matrix t=%0t s=%0d o=%0d", $time, s, o);
            end
    end
  end
  initial begin n_cyc = 0; n_busy = 0; n_bad_busy = 0; n_bad_match = 0; end
  final $display("VBCHK G6=%0d cycles=%0d busy_cycles=%0d busy_mismatch=%0d matrix_mismatch=%0d",
                 G6, n_cyc, n_busy, n_bad_busy, n_bad_match);
endmodule

module llcr_probe (
    input logic        clk_i,
    input logic        rst_ni,
    input logic        in_valid_i,
    input logic        in_ready_i,
    input logic [72:0] in_beat_i,
    input logic        out_valid_i,
    input logic        out_ready_i,
    input logic [72:0] out_beat_i
);
  logic [72:0] q[$];
  longint unsigned n_in, n_out, n_bad, n_held;
  always @(posedge clk_i) begin
    if (rst_ni === 1'b1) begin
      if (in_valid_i && in_ready_i) begin q.push_back(in_beat_i); n_in <= n_in + 1; end
      if (out_valid_i && out_ready_i) begin
        n_out <= n_out + 1;
        if (q.size() == 0) begin
          n_bad <= n_bad + 1; $display("LLCRCHK MISMATCH beat without source t=%0t", $time);
        end else begin
          logic [72:0] e;
          e = q.pop_front();
          if (e !== out_beat_i) begin
            n_bad <= n_bad + 1;
            if (n_bad < 5) $display("LLCRCHK MISMATCH beat t=%0t got=%h exp=%h", $time, out_beat_i, e);
          end
        end
      end
      if (out_valid_i && !out_ready_i) n_held <= n_held + 1;
    end
  end
  initial begin n_in = 0; n_out = 0; n_bad = 0; n_held = 0; end
  final $display("LLCRCHK in=%0d out=%0d left=%0d mismatch=%0d stall_cycles=%0d", n_in, n_out, q.size(), n_bad, n_held);
endmodule
