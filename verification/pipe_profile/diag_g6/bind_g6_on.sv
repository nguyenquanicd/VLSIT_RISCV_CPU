// Bind of the G6/G7 checking probes for a build with PARA_TIMING_G6 = 1 (the matrix exists).
`timescale 1ns/1ps
bind m_vlsit_riscv_coh_fabric vb_probe #(.N(PARA_COH_TXN_NUM), .G6(1)) u_vb_probe (
    .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster), .valid_i(w_ctx_valid), .pa_line_i(w_ctx_pa_line),
    .victim_line_i(reg_ctx_victim_line), .busy_i(w_victim_line_busy),
    .match_i(gen_victim_match_reg.reg_vb_match)
);
bind m_vlsit_riscv_cluster_core llcr_probe u_llcr_probe (
    .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
    .in_valid_i(w_llc_r_raw_valid), .in_ready_i(w_llc_r_raw_ready),
    .in_beat_i({w_llc_r_raw_id, w_llc_r_raw_data, w_llc_r_raw_resp, w_llc_r_raw_last}),
    .out_valid_i(w_llc_axi_rsp_rvalid), .out_ready_i(w_llc_axi_req_rready),
    .out_beat_i({w_llc_axi_rsp_rid, w_llc_axi_rsp_rdata, w_llc_axi_rsp_rresp, w_llc_axi_rsp_rlast})
);
