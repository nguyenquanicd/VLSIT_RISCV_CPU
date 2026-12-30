"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvc_debug_xret - Single step over mret and sret whose target is not the next address |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-DBG-001; RISC-V Debug 0.13.2 sections 4.4, 4.5, 4.8.1; Privileged ISA 3.3.2 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; halt request enables the ebreak entries; each xRET is stepped once; the program continues in the new mode and returns by ecall |
| Stimulus | mret to M, S and U, sret to S and U, compressed and 32-bit targets |
| Expected outcome | the step stops at the xRET target (dpc) with prv = new mode and cause 4; resume continues in that mode |
| Defect/fault targeted | dpc = xRET + 4, stale privilege in dcsr.prv, resume in the old mode |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvc_debug_xret/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-CDX-01 | REQ-DBG-001 | halt request entry |
| CK-CDX-02 | REQ-DBG-001 | ebreak entry before each step: cause 1, dpc, prv |
| CK-CDX-03 | REQ-DBG-001 | step over mret: cause 4, dpc = mepc, prv = MPP |
| CK-CDX-04 | REQ-DBG-001 | step over sret: cause 4, dpc = sepc, prv = SPP |
| CK-CDX-05 | REQ-DBG-001 | after dret the hart runs in the new mode (cause of the environment call) |
"""
TEST = 't_rv32d_cvc_debug_xret'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, ECALL_M, ECALL_S, ECALL_U
from rv32d_lib import L


def build(p):
    R = "REQ-DBG-001"
    p.plusargs.update({"TIMEOUT_CYCLES": 300000})              # a lost step waits in the debug ROM for ever
    p.plusargs["DBG_SW_ENTRIES"] = 14              # entries without a halt request: 7 ebreaks, 7 steps (a_dbg_mode)
    s = Sweep(p)
    s.pmp_open()
    dbg = []
    def arm(label):
        return ["la t5, %s" % label, "lui t6, 0x10000", "sw t5, 0x300(t6)"]
    def dprog(label, addr, lines, clear_req=False):
        dbg.extend([".align 2", "%s:" % label, "li t1, 0x%x" % addr, "csrr t0, dcsr", "srli t0, t0, 6", "andi t0, t0, 7", "sw t0, 0(t1)",
                    "csrr t0, dcsr", "andi t0, t0, 3", "sw t0, 4(t1)", "csrr t0, dpc", "sw t0, 8(t1)", "lw t0, 12(t1)", "addi t0, t0, 1", "sw t0, 12(t1)"])
        if clear_req:
            dbg.extend(["lui t0, 0x10000", "sw zero, 0x104(t0)", "dbg_clr_wait:", "lw t0, 0x104(t0)"])
        dbg.extend(list(lines) + ["csrr t1, dscratch1", "csrr t0, dscratch0", "dret"])
    def exp(cid, a, cause, prv, dpc):
        s.expect(cid, R, a, cause); s.expect(cid, R, a + 4, prv); s.expect(cid, R, a + 12, 1)
        if dpc is not None:
            s.expect(cid, R, a + 8, dpc)
    a = s.item(); exp("CK-CDX-01", a, 3, 3, None)
    s.a("li a2, 0", *arm("dp_halt"))
    s.a("lui t6, 0x10000", "li t5, 1", "sw t5, 0x104(t6)", "hr_wait:", "beqz a2, hr_wait")
    dprog("dp_halt", a, ["li t0, 0xb000", "csrs dcsr, t0", "li a2, 1"], clear_req=True)
    # (instruction, mode that executes it, target mode, compressed instruction in front of the target)
    for i, (ins, frm, to, odd) in enumerate((("mret", 3, 0, 0), ("mret", 3, 1, 0), ("mret", 3, 3, 1), ("sret", 1, 0, 0), ("sret", 1, 1, 1), ("mret", 3, 0, 1), ("sret", 3, 1, 0))):
        eb, xr, tg = "xeb%d" % i, "xr%d" % i, "xt%d" % i
        if ins == "mret":
            s.a("la t0, %s" % tg, "csrw mepc, t0", "li t0, 0x1800", "csrc mstatus, t0", "li t0, 0x%x" % (to << 11), "csrs mstatus, t0")
        else:
            s.a("la t0, %s" % tg, "csrw sepc, t0", "li t0, 0x100", "csrc mstatus, t0", "li t0, 0x%x" % (to << 8), "csrs mstatus, t0")
        if frm == 1:
            s.enter(1)
        b = s.item(); exp("CK-CDX-02", b, 1, frm, L(eb))
        c = s.item(); exp("CK-CDX-03" if ins == "mret" else "CK-CDX-04", c, 4, to, L(tg))
        s.a(*arm("dpx%d_on" % i))
        s.a("li a3, 0", ".align 2", "%s:" % eb, "ebreak", "%s:" % xr, ins, "li a3, 1", "li a3, 2", ".align 2", *(["c.nop"] if odd else []), "%s:" % tg, "addi a3, a3, 16", *(["c.nop"] if odd else []), ".align 2")
        dprog("dpx%d_on" % i, b, ["la t0, %s" % xr, "csrw dpc, t0", "csrsi dcsr, 4", "la t0, dpx%d_st" % i, "lui t1, 0x10000", "sw t0, 0x300(t1)"])
        dprog("dpx%d_st" % i, c, ["csrci dcsr, 4"])
        s.trap("CK-CDX-05", R, {0: ECALL_U, 1: ECALL_S, 3: ECALL_M}[to], ["ecall"], tval=0)
        s.rec("CK-CDX-05", R, "a3", 16)
    s.a("j dbg_skip"); s.a(*dbg); s.a(".align 2", "dbg_skip:", "nop")
    s.finish(); p.end(1)
