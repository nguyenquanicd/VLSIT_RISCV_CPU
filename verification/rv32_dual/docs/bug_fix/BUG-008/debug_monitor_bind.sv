// Debug-only monitors (not part of the project): who marks an LLC line dirty, and what state L1 reports to a probe.
module dbg_tag #(parameter int IW=1, parameter int TW=1) (input logic clk, rst_n, load_req, dirty_in, hs, hit, evict,
  input logic [IW-1:0] idx, input logic [TW-1:0] tag, input logic [31:0] mode, input logic [31:0] we, input logic [IW-1:0] ridx, input logic [TW+1:0] wd);
  always @(posedge clk) if (rst_n) begin
    if (hs) $display("DBG-TAG t=%0t mode=%0d idx=%h tag=%h dirty_in=%b hit=%b evict=%b", $time, mode, idx, tag, dirty_in, hit, evict);
    if (|we && mode != 1) $display("DBG-TWR t=%0t we=%h idx=%h val=%b dit=%b tag=%h", $time, we, ridx, wd[TW+1], wd[TW], wd[TW-1:0]);
  end
endmodule
bind axi_llc_tag_store dbg_tag #(.IW(Cfg.IndexLength), .TW(Cfg.TagLength)) i_dbg_tag (.clk(clk_i), .rst_n(rst_ni), .load_req(load_req),
  .dirty_in(req_q.dirty), .hs(busy_q && res_valid && res_ready && req_q.mode != axi_llc_pkg::Bist), .hit(res.hit), .evict(res.evict), .idx(req_q.index), .tag(req_q.tag),
  .mode(32'(req_q.mode)), .we(32'(ram_we)), .ridx(ram_index), .wd(ram_wdata));
module dbg_probe (input logic clk, rv, rr, hit, wb, fv, fr, input logic [1:0] st, tgt, input logic [51:0] nl);
  always @(posedge clk) begin
    if (rv && rr) $display("DBG-PRB t=%0t %m nline=%h hit=%b state=%0d wback_en=%b", $time, nl, hit, st, wb);
    if (fv && fr) $display("DBG-FLU t=%0t %m nline=%h", $time, nl);
  end
endmodule
bind m_vlsit_riscv_hpd_probe_engine dbg_probe i_dbg_probe (.clk(i_clk_cache), .rv(i_lookup_rsp_valid), .rr(o_lookup_rsp_ready), .hit(i_lookup_rsp_hit),
  .wb(reg_probe_wback_en), .fv(o_flush_valid), .fr(i_flush_ready), .st(i_lookup_rsp_state), .tgt(2'b0), .nl(o_lookup_nline));
