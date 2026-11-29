// Diagnostic probe for BUG-002 (read-only: bound into hpdcache_memctrl, no RTL change).
// Prints every clock in which a requester uses the HPDcache data array, with the request set and way when known,
// so that the two requesters that collide (concurrent_data_access_assert) can be named.
`timescale 1ns/1ps
module hpdcache_bug002_probe (
    input logic clk_i,
    input logic rst_ni,
    input logic rd_i, wr_i, amo_i, refill_i, flush_i, err_rd_i, err_wr_i
);
  always @(negedge clk_i) begin
    if (rst_ni === 1'b1 && (rd_i | wr_i | amo_i | refill_i | flush_i | err_rd_i | err_wr_i)
        && $time > 64'd11800 && $time < 64'd12440)
      $display("PROBE-DATA t=%0t %m rd=%b wr=%b amo=%b refill=%b flush=%b errrd=%b errwr=%b%s",
               $time, rd_i, wr_i, amo_i, refill_i, flush_i, err_rd_i, err_wr_i,
               ($countones({rd_i | wr_i, amo_i, refill_i, flush_i, err_rd_i, err_wr_i}) > 1) ? "  <== COLLISION" : "");
  end
endmodule

bind hpdcache_memctrl hpdcache_bug002_probe u_bug002_probe (
    .clk_i(clk_i), .rst_ni(rst_ni),
    .rd_i(data_req_read_i), .wr_i(data_req_write_i), .amo_i(data_amo_write_i), .refill_i(data_refill_i),
    .flush_i(data_flush_read_i), .err_rd_i(data_err_read_i), .err_wr_i(data_err_write_i)
);

// Second probe: the flush allocation arbiter and the refill engine at the top of the HPDcache.
module hpdcache_bug002_top_probe (
    input logic clk_i, rst_ni,
    input logic flush_alloc_i, ctrl_flush_alloc_i, probe_flush_alloc_i, probe_grant_i, ctrl_empty_i,
    input logic [1:0] origin_i,
    input logic flush_busy_i, flush_data_read_i,
    input logic refill_req_valid_i, refill_req_ready_i, refill_busy_i, refill_write_data_i
);
  always @(negedge clk_i) begin
    if (rst_ni === 1'b1 && $time > 64'd12300 && $time < 64'd12440)
      $display("PROBE-TOP t=%0t %m flush_alloc=%b origin=%0d ctrl=%b probe=%b grant=%b ctrl_empty=%b flush_busy=%b flush_rd=%b | refill_req v/r=%b/%b refill_busy=%b refill_wr=%b",
               $time, flush_alloc_i, origin_i, ctrl_flush_alloc_i, probe_flush_alloc_i, probe_grant_i, ctrl_empty_i,
               flush_busy_i, flush_data_read_i, refill_req_valid_i, refill_req_ready_i, refill_busy_i, refill_write_data_i);
  end
endmodule

bind hpdcache hpdcache_bug002_top_probe u_bug002_top_probe (
    .clk_i(clk_i), .rst_ni(rst_ni),
    .flush_alloc_i(flush_alloc), .ctrl_flush_alloc_i(ctrl_flush_alloc), .probe_flush_alloc_i(probe_flush_alloc),
    .probe_grant_i(probe_flush_array_grant), .ctrl_empty_i(ctrl_empty), .origin_i(flush_alloc_origin),
    .flush_busy_i(flush_busy), .flush_data_read_i(flush_data_read),
    .refill_req_valid_i(refill_req_valid), .refill_req_ready_i(refill_req_ready), .refill_busy_i(refill_busy),
    .refill_write_data_i(refill_write_data)
);
