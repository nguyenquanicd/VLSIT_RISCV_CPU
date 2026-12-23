# BUG-010: edits of the three RTL files. Usage: trial3_edit.py <output folder>  (or --in-place, only after approval)
import sys
from pathlib import Path
ROOT = Path('C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU'); C = 'rtl/common/modified/cva6/core/'
E = {}
E[C + 'store_buffer.sv'] = [
("""  assign store_buffer_empty_o = (""", """  // BUG-010: an uncached store stays in the speculative queue until the memory answers, so that an
  // error is a precise trap. commit_i starts it, commit_ready_o reports its error-free completion.
  localparam bit PreciseUcStore = CVA6Cfg.DCacheType inside {
      config_pkg::HPDCACHE_WT, config_pkg::HPDCACHE_WB, config_pkg::HPDCACHE_WT_WB};
  typedef enum logic [2:0] {UC_IDLE, UC_REQ, UC_WAIT, UC_OK, UC_ERR} uc_state_t;
  uc_state_t uc_state_q, uc_state_d;
  logic head_uncached, spec_pop;
  assign head_uncached = PreciseUcStore && speculative_queue_q[speculative_read_pointer_q].valid
                         && (speculative_queue_q[speculative_read_pointer_q].cbo_op == CBO_NONE)
                         && !config_pkg::is_inside_cacheable_regions(CVA6Cfg, 64'({
      speculative_queue_q[speculative_read_pointer_q].address[CVA6Cfg.PLEN-1:CVA6Cfg.DCACHE_INDEX_WIDTH],
      {CVA6Cfg.DCACHE_INDEX_WIDTH{1'b0}}}));
  assign spec_pop = commit_i && (!head_uncached || (uc_state_q == UC_OK));

  always_comb begin : uc_store_fsm
    uc_state_d = uc_state_q;
    unique case (uc_state_q)
      UC_IDLE: if (commit_i && head_uncached) uc_state_d = UC_REQ;
      UC_REQ:  if (req_port_o.data_req && req_port_i.data_gnt) uc_state_d = UC_WAIT;
      UC_WAIT: if (req_port_i.data_rvalid) uc_state_d = req_port_i.data_error ? UC_ERR : UC_OK;
      UC_OK:   if (commit_i) uc_state_d = UC_IDLE;
      UC_ERR:  if (flush_i) uc_state_d = UC_IDLE;  // the store access fault flushes the queue
      default: uc_state_d = UC_IDLE;
    endcase
  end

  always_ff @(posedge clk_i or negedge rst_ni) begin : uc_store_ff
    if (!rst_ni) uc_state_q <= UC_IDLE;
    else uc_state_q <= uc_state_d;
  end

  assign store_buffer_empty_o = ("""),
("""    if (commit_i) begin
      // invalidate""", """    if (spec_pop) begin
      // invalidate"""),
("(speculative_status_cnt_n < (DEPTH_SPEC)) || commit_i;", "(speculative_status_cnt_n < (DEPTH_SPEC)) || spec_pop;"),
("  assign req_port_o.address_index = commit_queue_q[commit_read_pointer_q].address[", "  assign req_port_o.address_index = req_address["),
("""  assign req_port_o.address_tag   = commit_queue_q[commit_read_pointer_q].address[""", """  assign req_port_o.address_tag   = req_address["""),
("  // those signals can directly be output to the memory\n", """  // BUG-010: an uncached store is sent from the speculative queue; the commit queue is empty then
  logic uc_req;
  logic [CVA6Cfg.PLEN-1:0] req_address;
  assign uc_req = (uc_state_q == UC_REQ);
  assign req_address = uc_req ? speculative_queue_q[speculative_read_pointer_q].address
                              : commit_queue_q[commit_read_pointer_q].address;
  // those signals can directly be output to the memory
"""),
("  assign req_port_o.data_wdata = commit_queue_q[commit_read_pointer_q].data;", "  assign req_port_o.data_wdata = uc_req ? speculative_queue_q[speculative_read_pointer_q].data : commit_queue_q[commit_read_pointer_q].data;"),
("  assign req_port_o.data_be = commit_queue_q[commit_read_pointer_q].be;", "  assign req_port_o.data_be = uc_req ? speculative_queue_q[speculative_read_pointer_q].be : commit_queue_q[commit_read_pointer_q].be;"),
("  assign req_port_o.data_size = commit_queue_q[commit_read_pointer_q].data_size;", "  assign req_port_o.data_size = uc_req ? speculative_queue_q[speculative_read_pointer_q].data_size : commit_queue_q[commit_read_pointer_q].data_size;"),
("    commit_ready_o         = (commit_status_cnt_q < DEPTH_COMMIT);", "    commit_ready_o         = head_uncached ? (uc_state_q == UC_OK) : (commit_status_cnt_q < DEPTH_COMMIT);"),
("""    req_port_o.data_req    = 1'b0;
    req_port_o.cbo_op      = commit_queue_q[commit_read_pointer_q].cbo_op;""", """    req_port_o.data_req    = uc_req && !stall_st_pending_i;
    req_port_o.cbo_op      = uc_req ? CBO_NONE : commit_queue_q[commit_read_pointer_q].cbo_op;"""),
("    if (commit_i && (!ExternalCmo ||", "    if (commit_i && !head_uncached && (!ExternalCmo ||"),
("  speculative_buffer_overflow :", """  uc_store_not_flushed :
  assert property (@(posedge clk_i) disable iff (!rst_ni) (uc_state_q inside {UC_REQ, UC_WAIT, UC_OK}) |-> !flush_i)
  else $error("[Speculative Queue] An issued uncached store is flushed before it retires");

  uc_store_after_commit_queue :
  assert property (@(posedge clk_i) disable iff (!rst_ni) (uc_state_q != UC_IDLE) |-> (commit_status_cnt_q == 0))
  else $error("[Speculative Queue] An uncached store is issued before older stores");

  speculative_buffer_overflow :"""),
]
E[C + 'commit_stage.sv'] = [
("""  logic instr_0_is_amo;
""", """  logic instr_0_is_amo;
  // BUG-010: an uncached store retires after its memory response. commit_lsu_o starts it, commit_lsu_ready_i
  // reports success; an error arrives as amo_error_i without amo_resp_i.ack and becomes a precise cause 7.
  localparam bit PreciseUcStore = CVA6Cfg.DCacheType inside {
      config_pkg::HPDCACHE_WT, config_pkg::HPDCACHE_WB, config_pkg::HPDCACHE_WT_WB};
  logic ucst_head, ucst_fault, ucst_busy_q, ucst_err_q;
  assign ucst_head = PreciseUcStore && commit_instr_i[0].valid && (commit_instr_i[0].fu == STORE)
      && !(CVA6Cfg.RVA && instr_0_is_amo) && !cmo_head
      && !(commit_instr_i[0].op inside {CBO_CLEAN, CBO_FLUSH, CBO_INVAL})
      && !config_pkg::is_inside_cacheable_regions(CVA6Cfg, 64'({
          cmo_entry_paddr_i[CVA6Cfg.PLEN-1:CVA6Cfg.DCACHE_INDEX_WIDTH], {CVA6Cfg.DCACHE_INDEX_WIDTH{1'b0}}}));
  assign ucst_fault = ucst_err_q && ucst_head && !halt_i;
  always_ff @(posedge clk_i or negedge rst_ni) begin : uc_store_ff
    if (!rst_ni) begin
      ucst_busy_q <= 1'b0;
      ucst_err_q  <= 1'b0;
    end else if (ucst_fault || (ucst_busy_q && commit_ack_o[0])) begin
      ucst_busy_q <= 1'b0;
      ucst_err_q  <= 1'b0;
    end else begin
      if (ucst_head && commit_lsu_o) ucst_busy_q <= 1'b1;
      if (ucst_busy_q && amo_error_i && !amo_resp_i.ack) ucst_err_q <= 1'b1;
    end
  end
"""),
("""          end else if (commit_lsu_ready_i) begin
            commit_lsu_o = 1'b1;""", """          end else if (ucst_head && !commit_lsu_ready_i) begin
            commit_ack_o[0] = 1'b0;
            commit_lsu_o = no_st_pending_i && !ucst_err_q;
          end else if (commit_lsu_ready_i) begin
            commit_lsu_o = 1'b1;"""),
("""    // Policy A: once accepted, the maintenance""", """    // BUG-010: an issued uncached store cannot be flushed before its response either.
    if (ucst_busy_q) exception_o.valid = 1'b0;
    if (ucst_fault) begin
      exception_o = '0;
      exception_o.valid = 1'b1;
      exception_o.cause = riscv::ST_ACCESS_FAULT;
      exception_o.tval = (CVA6Cfg.TvalEn) ? CVA6Cfg.XLEN'($signed(cmo_entry_vaddr_i)) : '0;
    end
    // Policy A: once accepted, the maintenance"""),
]
E[C + 'cache_subsystem/cva6_hpdcache_if_adapter.sv'] = [
("""              need_rsp:
              store_op
              !=
              hpdcache_pkg::HPDCACHE_REQ_STORE,  // CMO requests need a response
""", """              need_rsp:  // CMO requests need a response; BUG-010: uncached stores too, for a precise error
              hpdcache_req_is_uncacheable ||
              store_op !=
              hpdcache_pkg::HPDCACHE_REQ_STORE,
"""),
("""            cva6_amo_error_o <= hpdcache_rsp_i.error;
          end
""", """            cva6_amo_error_o <= hpdcache_rsp_i.error;
          end else begin  // BUG-010: error of an uncached store, reported without ack
            cva6_amo_error_o <= hpdcache_rsp_valid_i && (hpdcache_rsp_i.tid != '1) && hpdcache_rsp_i.error;
          end
"""),
("""      assign cva6_req_o.data_gnt = hpdcache_req_ready_i;

      assign cva6_amo_resp.ack""", """      assign cva6_req_o.data_gnt = hpdcache_req_ready_i;
      assign cva6_req_o.data_error = hpdcache_rsp_i.error;  // BUG-010
      assign cva6_amo_resp.ack"""),
]
def main(out):
    r = {}
    for rel, pairs in E.items():
        b = (ROOT / rel).read_bytes().decode('utf-8'); assert '\r\n' in b
        s = b.replace('\r\n', '\n')
        for a, n in pairs:
            assert s.count(a) == 1, (rel, s.count(a), a[:80]); s = s.replace(a, n)
        o = (ROOT / rel) if out is None else Path(out) / Path(rel).name
        o.write_bytes(s.replace('\n', '\r\n').encode('utf-8')); r[rel] = o.as_posix()
    return r
if __name__ == '__main__':
    print(main(None if sys.argv[1] == '--in-place' else sys.argv[1]))
