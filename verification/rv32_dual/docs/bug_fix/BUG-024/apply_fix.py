#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). Proposed change for BUG-024 to BUG-029 in the shared and the pipe RTL.
# apply(read) returns {path: new text}; run as a script it edits the product RTL (only after the plan is approved, once).
from pathlib import Path
R = Path(__file__).resolve().parents[5]
CORE = 'common/modified/cva6/core/'
DEC, CSR, SB = CORE + 'decoder.sv', CORE + 'csr_regfile.sv', CORE + 'store_buffer.sv'


def dec_edits():
    e = []
    for op in ('AES64ES', 'AES64ESM', 'AES64KS2', 'AES64DS', 'AES64DSM'):        # BUG-024, OP group
        t = "                  if (%s) begin\n                    instruction_o.op = ariane_pkg::" + op + ";"
        e.append((t % 'CVA6Cfg.ZKN', t % 'CVA6Cfg.ZKN && CVA6Cfg.IS_XLEN64'))
    for c in ("instr.instr[31:24] == 8'b00110001",) + tuple("instr.instr[31:20] == 12'b" + x for x in (
            '001100000000', '000100000110', '000100000111', '000100000100', '000100000101')):   # BUG-024, OP-IMM group
        e.append(("else if (CVA6Cfg.ZKN && " + c + ") begin", "else if (CVA6Cfg.ZKN && CVA6Cfg.IS_XLEN64 && " + c + ") begin"))
    return e


CSR_EDITS = [
    # BUG-025: MBE is read-only 0
    ("          // Mirror MBE\n          mstatus_d.sbe   = mstatus_d.mbe;\n",
     "          // BUG-025: big-endian data accesses are not supported (AMOs compute in memory order): MBE is read-only 0\n"
     "          mstatus_d.mbe   = 1'b0;\n          // Mirror MBE\n          mstatus_d.sbe   = mstatus_d.mbe;\n"),
    ("            mstatus_d.mbe = ((csr_wdata & riscv::MSTATUSH_MBE) != 0);\n",
     "            mstatus_d.mbe = 1'b0;  // BUG-025: read-only 0\n"),
    # BUG-026: with G = 1 no bit of a NAPOT entry is read-only one
    ("          // NA4, NAPOT: 1\n", "          // NA4, NAPOT: the stored bit (BUG-026: read-only ones start at G = 2)\n"),
    ("            csr_rdata = CVA6Cfg.XLEN'({pmpaddr_q[index][CVA6Cfg.PLEN-3:1], 1'b1});\n",
     "            csr_rdata = CVA6Cfg.XLEN'(pmpaddr_q[index]);\n"),
    # BUG-027: a breakpoint that enters Debug Mode is not a trap; BUG-029: a trap ends a single step
    # (declared below mstatus_extended, so that the line-based lint waiver of that line stays valid)
    ("\n  assign mstatush = {", "\n  logic ebreak_to_debug;  // the breakpoint enters Debug Mode, no trap is taken\n"
     "  logic trap_taken;  // a trap is taken in this clock\n  logic step_done;  // the stepped instruction retired or trapped\n"
     "  assign mstatush = {"),
    ("    trap_to_v = 1'b0;\n    // Exception is taken and we are not in debug mode\n",
     "    trap_to_v = 1'b0;\n    step_done = 1'b0;\n    ebreak_to_debug = 1'b0;\n"
     "    if (CVA6Cfg.DebugEn && !debug_mode_q && ex_i.valid && ex_i.cause == riscv::BREAKPOINT) begin\n"
     "      unique case (priv_lvl_o)\n        riscv::PRIV_LVL_M: ebreak_to_debug = dcsr_q.ebreakm;\n"
     "        riscv::PRIV_LVL_S: ebreak_to_debug = CVA6Cfg.RVS && ((CVA6Cfg.RVH && v_q) ? dcsr_q.ebreakvs : dcsr_q.ebreaks);\n"
     "        riscv::PRIV_LVL_U: ebreak_to_debug = CVA6Cfg.RVU && ((CVA6Cfg.RVH && v_q) ? dcsr_q.ebreakvu : dcsr_q.ebreaku);\n"
     "        default: ;\n      endcase\n    end\n"
     "    trap_taken = ex_i.valid && !ebreak_to_debug &&\n"
     "                 (!CVA6Cfg.DebugEn || (!debug_mode_q && (ex_i.cause != riscv::DEBUG_REQUEST || maintenance_fault_i)));\n"
     "    // Exception is taken and we are not in debug mode\n"),
    ("    if ((CVA6Cfg.DebugEn && !debug_mode_q && (ex_i.cause != riscv::DEBUG_REQUEST || maintenance_fault_i) && ex_i.valid) || (!CVA6Cfg.DebugEn && ex_i.valid)) begin\n",
     "    if (trap_taken) begin\n"),
    ("      // single step enable and we just retired an instruction\n      if (dcsr_q.step && commit_ack_i[0]) begin\n",
     "      // single step enable and we just retired an instruction or took its trap (BUG-029)\n"
     "      if (dcsr_q.step && (commit_ack_i[0] || trap_taken)) begin\n        step_done = 1'b1;\n"),
    ("        // valid CTRL flow change\n        if (commit_instr_i.fu == CTRL_FLOW) begin\n",
     "        // exception valid\n        if (trap_taken) begin\n"
     "          dpc_d = {{CVA6Cfg.XLEN - CVA6Cfg.VLEN{trap_vector_base_o[CVA6Cfg.VLEN-1]}}, trap_vector_base_o};\n"
     "          // valid CTRL flow change\n        end else if (commit_instr_i.fu == CTRL_FLOW) begin\n"),
    ("          // exception valid\n        end else if (ex_i.valid) begin\n"
     "          dpc_d = {{CVA6Cfg.XLEN - CVA6Cfg.VLEN{1'b0}}, trap_vector_base_o};\n", ""),
    # BUG-029: dcsr.prv is the mode in which the next instruction runs (after a trap or an xRET)
    ("    // return from debug mode\n    if (CVA6Cfg.DebugEn) begin\n",
     "    // BUG-029: a step over a trap or an xRET stops in the new mode\n    if (step_done) begin\n"
     "      dcsr_d.prv = priv_lvl_d;\n      dcsr_d.v   = (!CVA6Cfg.RVH) ? 1'b0 : v_d;\n    end\n\n"
     "    // return from debug mode\n    if (CVA6Cfg.DebugEn) begin\n"),
]
SB_EDITS = [
    ("  // assert that commit is never set when we are flushing this would be counter intuitive\n"
     "  // as flush and commit is decided in the same stage\n",
     "  // A flush in the clock of a commit is legal only for the Debug Mode entry after a single-stepped store (BUG-028).\n"
     "  // The committed store must then be in the commit queue, or be a completed uncached store.\n"),
    ("  assert property (@(posedge clk_i) rst_ni && flush_i && !(ExternalCmo && cmo_entry_valid_o) |-> !commit_i)\n"
     "  else $error(\"[Commit Queue] You are trying to commit and flush in the same cycle\");\n",
     "  assert property (@(posedge clk_i) disable iff (!rst_ni)\n"
     "                   flush_i && commit_i && !(ExternalCmo && cmo_entry_valid_o) |->\n"
     "                   spec_pop && (head_uncached || commit_queue_n[commit_write_pointer_q].valid))\n"
     "  else $error(\"[Commit Queue] A store committed in the clock of a flush is lost\");\n"),
    ("(uc_state_q inside {UC_REQ, UC_WAIT, UC_OK}) |-> !flush_i)\n",
     "(uc_state_q inside {UC_REQ, UC_WAIT, UC_OK}) |->\n                   !flush_i || (uc_state_q == UC_OK && commit_i))\n"),
]


def apply(read):
    out = {}
    for f, e in (('rtl/' + DEC, dec_edits()), ('rtl/' + CSR, CSR_EDITS), ('rtl/pipe_profile/' + CSR, CSR_EDITS), ('rtl/' + SB, SB_EDITS)):
        s = read(f)
        nl = '\r\n' if '\r\n' in s else '\n'
        for a, b in e:
            a, b = a.replace('\n', nl), b.replace('\n', nl)
            assert s.count(a) == 1, (f, s.count(a), a)
            s = s.replace(a, b)
        out[f] = s
    return out


if __name__ == '__main__':
    new = apply(lambda f: (R / f).read_bytes().decode('utf-8'))
    for f, s in new.items():
        (R / f).write_bytes(s.encode('utf-8'))
        print('edited', f)
