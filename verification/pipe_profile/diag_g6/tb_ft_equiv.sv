// Stand-alone check of the G7 register (fall_through_register, 73-bit payload) under random stalls.
// Two identical producers present beat k from cycle avail[k] on (AXI rule: hold until accepted). Producer A drives
// the consumer through the register, producer B drives a second consumer directly. Both consumers use the same random
// READY sequence. Checks: same data, same order, and every beat delivered in the same clock on both paths (no added
// cycle). Prints FTEQ PASS/FAIL with the number of beats and of clocks where the register held a beat.
`timescale 1ns/1ps
module tb_ft_equiv;
  localparam int NB = 20000;
  logic clk = 0, rst_n = 0;
  always #1 clk = ~clk;
  int unsigned avail [NB];
  logic [72:0] beat [NB];
  int ka, kb, da, db, bad, held;
  logic rdy, hs_out, hs_b, hs_in;
  logic a_valid, a_ready, o_valid, b_valid;
  logic [72:0] a_data, o_data, b_data;
  int unsigned t;
  int unsigned del_a [NB];
  int unsigned del_b [NB];
  fall_through_register #(.T(logic [72:0])) dut (
    .clk_i(clk), .rst_ni(rst_n), .clr_i(1'b0), .testmode_i(1'b0),
    .valid_i(a_valid), .ready_o(a_ready), .data_i(a_data),
    .valid_o(o_valid), .ready_i(rdy), .data_o(o_data));
  assign a_valid = (ka < NB) && (t >= avail[ka]);
  assign a_data  = beat[ka < NB ? ka : 0];
  assign b_valid = (kb < NB) && (t >= avail[kb]);
  assign b_data  = beat[kb < NB ? kb : 0];
  initial begin
    int unsigned c;
    c = 0;
    for (int i = 0; i < NB; i++) begin
      c += ($urandom % 4 == 0) ? ($urandom % 5) : 0;     // gaps between beats
      avail[i] = c;
      beat[i] = {$urandom, $urandom, $urandom};
    end
    ka = 0; kb = 0; da = 0; db = 0; bad = 0; held = 0; t = 0; rdy = 0;
    repeat (3) @(posedge clk);
    rst_n = 1;
    while ((da < NB || db < NB) && t < 20 * NB) begin
      @(negedge clk);
      rdy = ($urandom % 3) != 0;                          // random READY, same for both consumers
      #0.5;                                               // sample the stable handshakes before the edge
      hs_out = o_valid && rdy;
      hs_b = b_valid && rdy;
      hs_in = a_valid && a_ready;
      if (hs_out && o_data !== beat[da]) bad++;
      if (o_valid && !rdy) held++;
      @(posedge clk);
      #0.1;                                               // producers and consumers advance after the edge
      if (hs_out) begin del_a[da] = t; da++; end
      if (hs_b) begin del_b[db] = t; db++; kb++; end
      if (hs_in) ka++;
      t++;
    end
    for (int i = 0; i < NB; i++) if (del_a[i] != del_b[i]) bad++;
    $display("FTEQ %s beats=%0d/%0d mismatch=%0d stall_clocks=%0d", (bad == 0 && da == NB && db == NB) ? "PASS" : "FAIL",
             da, db, bad, held);
    $finish;
  end
endmodule
