// =============================================================================
// Include     : llc_ord_mon.svh - LLC-ORD monitor of tb_rv32_cluster (report C.29)
// Description : Shadow model at the CPU-side AXI port of the LLC (before the G7/G23R register).
//               * Writes are applied to the shadow at their B response (OKAY only); W beats follow the AW order.
//               * Reads take a snapshot (value and write version) of every DRAM word at the AR handshake; the
//                 R beats of an ID follow the AR order of that ID (AXI A5.3.1).
//               * A beat is compared when the word was known at AR time, no write to it was in flight and no write
//                 completed while the read was outstanding; otherwise the returned value is learned.
//               A reordered same-ID response or corrupted data shows as a mismatch. Only DRAM (>= 0x8000_0000),
//               INCR bursts without ATOP or exclusive access are modelled; other writes make their words unknown.
// =============================================================================
`define LLCC dut.u_vlsit_riscv_cluster_core
  typedef struct {
    logic [63:0] addr; int len; int size; bit incr; bit skip;
    logic [63:0] data [$]; logic [7:0] strb [$];
  } llc_aw_t;
  typedef struct {
    logic [63:0] addr; int len; int size; bit incr; int beat;
    logic [63:0] val [$]; bit ok [$]; int ver [$];
  } llc_ar_t;
  logic [63:0] llc_sh   [longint];          // shadow value per 8-byte DRAM word
  int          llc_ver  [longint];          // completed-write version per word
  int          llc_wip  [longint];          // writes in flight per word
  llc_aw_t     llc_awq_w [$];               // AWs still receiving W beats (AW order)
  logic [73:0] llc_wq [$];                  // W beats not yet given to an AW: {pad, last, strb, data}
  llc_aw_t     llc_awq_b [64][$];           // AWs with all W beats, waiting for B, per ID
  llc_ar_t     llc_arq   [64][$];           // ARs waiting for R, per ID
  int          llc_ord_beats = 0, llc_ord_err = 0, llc_ord_learn = 0;

  function automatic longint llc_word(input logic [63:0] a);
    return longint'(a >> 3);
  endfunction
  function automatic logic [63:0] llc_beat_addr(input logic [63:0] a, input int size, input int i);
    return (a & ~((64'd1 << size) - 64'd1)) + 64'(i) * (64'd1 << size);
  endfunction
  function automatic logic [63:0] llc_lane_mask(input logic [63:0] a, input int size);
    logic [63:0] m;
    m = (size >= 3) ? '1 : (((64'd1 << (8 << size)) - 64'd1) << (8 * a[2:0]));
    return m;
  endfunction

  always @(posedge i_clk_cluster) begin : p_llc_ord
    if (i_rst_n_cluster) begin
      // AW handshake
      if (`LLCC.w_llc_axi_req_awvalid && `LLCC.w_llc_axi_rsp_awready) begin
        llc_aw_t e;
        e.addr = 64'(`LLCC.w_llc_axi_req_awaddr); e.len = int'(`LLCC.w_llc_axi_req_awlen);
        e.size = int'(`LLCC.w_llc_axi_req_awsize); e.incr = (`LLCC.w_llc_axi_req_awburst == 2'b01);
        e.skip = (`LLCC.w_llc_axi_req_awatop != '0) || `LLCC.w_llc_axi_req_awlock || !e.incr;
        e.data = {}; e.strb = {};
        for (int i = 0; i <= e.len; i++) begin
          logic [63:0] ba; ba = llc_beat_addr(e.addr, e.size, i);
          if (ba >= 64'h8000_0000) begin
            if (!llc_wip.exists(llc_word(ba))) llc_wip[llc_word(ba)] = 0;
            llc_wip[llc_word(ba)]++;
          end
        end
        e.data.push_back(64'(`LLCC.w_llc_axi_req_awid));   // element 0 carries the ID
        e.strb.push_back(8'h00);
        llc_awq_w.push_back(e);
      end
      // W beats (they may precede their AW) are queued and given to the oldest AW still receiving data
      if (`LLCC.w_llc_axi_req_wvalid && `LLCC.w_llc_axi_rsp_wready)
        llc_wq.push_back({1'b0, 1'(`LLCC.w_llc_axi_req_wlast), 8'(`LLCC.w_llc_axi_req_wstrb),
                          64'(`LLCC.w_llc_axi_req_wdata)});
      while (llc_awq_w.size() > 0 && llc_wq.size() > 0) begin
        logic [73:0] wb; wb = llc_wq.pop_front();
        llc_awq_w[0].data.push_back(wb[63:0]);
        llc_awq_w[0].strb.push_back(wb[71:64]);
        if (wb[72]) begin
          llc_aw_t e; int id;
          e = llc_awq_w.pop_front(); id = int'(e.data[0]);
          llc_awq_b[id].push_back(e);
        end
      end
      // B handshake: apply the oldest write of that ID
      if (`LLCC.w_llc_axi_rsp_bvalid && `LLCC.w_llc_axi_req_bready) begin
        int id; id = int'(`LLCC.w_llc_axi_rsp_bid);
        if (llc_awq_b[id].size() > 0) begin
          llc_aw_t e; e = llc_awq_b[id].pop_front();
          for (int i = 0; i <= e.len; i++) begin
            logic [63:0] ba; longint w; ba = llc_beat_addr(e.addr, e.size, i); w = llc_word(ba);
            if (ba >= 64'h8000_0000) begin
              llc_wip[w]--;
              if (!llc_ver.exists(w)) llc_ver[w] = 0;
              llc_ver[w]++;
              if (e.skip || (`LLCC.w_llc_axi_rsp_bresp != 2'b00) || (i + 1 >= e.data.size())) begin
                if (llc_sh.exists(w)) llc_sh.delete(w);
              end else begin
                logic [63:0] d, o; logic [7:0] s;
                d = e.data[i + 1]; s = e.strb[i + 1];
                if (s == 8'hFF) llc_sh[w] = d;
                else if (llc_sh.exists(w)) begin
                  o = llc_sh[w];
                  for (int b = 0; b < 8; b++) if (s[b]) o[8*b +: 8] = d[8*b +: 8];
                  llc_sh[w] = o;
                end
              end
            end
          end
        end
      end
      // AR handshake: snapshot
      if (`LLCC.w_llc_axi_req_arvalid && `LLCC.w_llc_axi_rsp_arready) begin
        llc_ar_t r; int id;
        id = int'(`LLCC.w_llc_axi_req_arid);
        r.addr = 64'(`LLCC.w_llc_axi_req_araddr); r.len = int'(`LLCC.w_llc_axi_req_arlen);
        r.size = int'(`LLCC.w_llc_axi_req_arsize); r.incr = (`LLCC.w_llc_axi_req_arburst == 2'b01) &&
                                                          !`LLCC.w_llc_axi_req_arlock;
        r.beat = 0; r.val = {}; r.ok = {}; r.ver = {};
        for (int i = 0; i <= r.len; i++) begin
          logic [63:0] ba; longint w; ba = llc_beat_addr(r.addr, r.size, i); w = llc_word(ba);
          r.val.push_back(llc_sh.exists(w) ? llc_sh[w] : 64'h0);
          r.ok.push_back(r.incr && (ba >= 64'h8000_0000) && llc_sh.exists(w) &&
                         !(llc_wip.exists(w) && llc_wip[w] != 0));
          r.ver.push_back(llc_ver.exists(w) ? llc_ver[w] : 0);
        end
        llc_arq[id].push_back(r);
      end
      // R beat: compare with the snapshot of the oldest AR of that ID
      if (`LLCC.w_llc_r_raw_valid && `LLCC.w_llc_r_raw_ready) begin
        int id, i; id = int'(`LLCC.w_llc_r_raw_id);
        if (llc_arq[id].size() == 0) begin
          llc_ord_err++;
          if (llc_ord_err <= 5) $display("LLC-ORD MISMATCH t=%0t R beat with ID %0d and no outstanding AR", $time, id);
        end else begin
          logic [63:0] ba, m, d; longint w; bit cur;
          i = llc_arq[id][0].beat;
          ba = llc_beat_addr(llc_arq[id][0].addr, llc_arq[id][0].size, i); w = llc_word(ba);
          m = llc_lane_mask(ba, llc_arq[id][0].size); d = 64'(`LLCC.w_llc_r_raw_data);
          cur = (llc_ver.exists(w) ? llc_ver[w] : 0) == llc_arq[id][0].ver[i];
          if (`LLCC.w_llc_r_raw_resp == 2'b00 && i <= llc_arq[id][0].len) begin
            if (llc_arq[id][0].ok[i] && cur) begin
              llc_ord_beats++;
              if ((d & m) !== (llc_arq[id][0].val[i] & m)) begin
                llc_ord_err++;
                if (llc_ord_err <= 5)
                  $display("LLC-ORD MISMATCH t=%0t id %0d addr %h beat %0d got %h expected %h", $time, id, ba, i, d,
                           llc_arq[id][0].val[i]);
              end
            end else if (llc_arq[id][0].incr && ba >= 64'h8000_0000 && cur && llc_arq[id][0].size >= 3 &&
                         !(llc_wip.exists(w) && llc_wip[w] != 0) && !llc_sh.exists(w)) begin
              llc_sh[w] = d; llc_ord_learn++;
            end
          end
          if (`LLCC.w_llc_r_raw_last != (i == llc_arq[id][0].len)) begin
            llc_ord_err++;
            if (llc_ord_err <= 5) $display("LLC-ORD MISMATCH t=%0t id %0d RLAST at beat %0d of %0d", $time, id, i,
                                           llc_arq[id][0].len + 1);
          end
          llc_arq[id][0].beat++;
          if (`LLCC.w_llc_r_raw_last) void'(llc_arq[id].pop_front());
        end
      end
    end
  end

  // +LLCLAT: print the handshake times of the LLC CPU-side AR/R and memory-side AR/R (latency analysis, report C.29)
  bit llc_lat_en = $test$plusargs("LLCLAT");
  always @(posedge i_clk_cluster) begin : p_llc_lat
    if (llc_lat_en && i_rst_n_cluster) begin
      if (`LLCC.w_llc_axi_req_arvalid && `LLCC.w_llc_axi_rsp_arready)
        $display("LLCLAT t=%0t cpu AR id %0d addr %h", $time, `LLCC.w_llc_axi_req_arid, `LLCC.w_llc_axi_req_araddr);
      if (`LLCC.w_llc_r_raw_valid && `LLCC.w_llc_r_raw_ready)
        $display("LLCLAT t=%0t cpu R  id %0d last %0d", $time, `LLCC.w_llc_r_raw_id, `LLCC.w_llc_r_raw_last);
      if (`LLCC.o_axi_mem_arvalid && `LLCC.i_axi_mem_arready)
        $display("LLCLAT t=%0t mem AR addr %h", $time, `LLCC.o_axi_mem_araddr);
      if (`LLCC.i_axi_mem_rvalid && `LLCC.o_axi_mem_rready)
        $display("LLCLAT t=%0t mem R  last %0d", $time, `LLCC.i_axi_mem_rlast);
    end
  end
  `define LLCT `LLCC.u_vlsit_axi_llc.u_dont_touch_axi_llc_reg_wrap.i_axi_llc_top_raw
  always @(posedge i_clk_cluster) begin : p_llc_lat_int
    if (llc_lat_en && i_rst_n_cluster &&
        (`LLCT.miss_valid || `LLCT.evict_desc_valid || `LLCT.refill_u_valid || `LLCT.refill_desc_valid ||
         `LLCT.from_llc_req.ar_valid || `LLCT.from_llc_resp.r_valid))
      $display("LLCINT t=%0t miss %b%b evin %b%b evd %b%b ar %b%b r %b%b way %b%b refu %b%b refd %b%b", $time,
               `LLCT.miss_valid, `LLCT.miss_ready, `LLCT.evict_in_valid, `LLCT.evict_in_ready,
               `LLCT.evict_desc_valid, `LLCT.evict_desc_ready, `LLCT.from_llc_req.ar_valid, `LLCT.from_llc_resp.ar_ready,
               `LLCT.from_llc_resp.r_valid, `LLCT.from_llc_req.r_ready,
               `LLCT.to_way_valid[axi_llc_pkg::RefilUnit], `LLCT.to_way_ready[axi_llc_pkg::RefilUnit],
               `LLCT.refill_u_valid, `LLCT.refill_u_ready, `LLCT.refill_desc_valid, `LLCT.refill_desc_ready);
  end
  `undef LLCT
`undef LLCC
